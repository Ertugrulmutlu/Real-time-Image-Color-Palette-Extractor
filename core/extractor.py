"""Bounded RGB clustering and palette prevalence estimation."""
from typing import Tuple
from threading import Lock
import numpy as np
from PIL import Image
import cv2

_KMEANS_LOCK = Lock()


def kmeans_colors(image: Image.Image, k: int = 6, sample: int = 400_000,
                  seed: int = 42, max_side: int = 1024) -> Tuple[np.ndarray, np.ndarray]:
    """Return up to k uint8 RGB centers and normalized pixel shares.

    Downscale before clustering, cap k to sampled unique colors, and assign
    pixels in bounded batches. Serialize OpenCV RNG seeding with clustering.
    """
    if min(k, sample, max_side) < 1:
        raise ValueError('k, sample and max_side must be positive')
    img = image.convert('RGB')
    arr = np.asarray(img)
    h, w = arr.shape[:2]
    if not h or not w:
        raise ValueError('Empty image')
    if max(h,w) > max_side:
        scale = max_side/max(h,w)
        arr = cv2.resize(arr, (max(1,int(w*scale)), max(1,int(h*scale))), interpolation=cv2.INTER_AREA)
    pixels = arr.reshape(-1,3)
    rng = np.random.default_rng(seed)
    data = pixels[rng.choice(len(pixels), sample, replace=False)] if len(pixels)>sample else pixels
    unique = np.unique(data, axis=0)
    count = min(k, len(unique))
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, .2)
    if len(unique) <= k:
        centers = unique
    else:
        with _KMEANS_LOCK:
            cv2.setRNGSeed(int(seed))
            _, _, centers = cv2.kmeans(data.astype(np.float32), count, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    centers = np.unique(np.rint(centers).clip(0,255).astype(np.uint8), axis=0)
    cf = centers.astype(np.float32)
    counts = np.zeros(len(cf), dtype=np.int64)
    for i in range(0,len(pixels),65536):
        diff = pixels[i:i+65536,None,:].astype(np.float32)-cf[None,:,:]
        counts += np.bincount(np.sum(diff*diff, axis=2).argmin(axis=1), minlength=len(cf))
    active = counts > 0
    centers, counts = centers[active], counts[active]
    weights = counts/counts.sum()
    order = np.argsort(-weights, kind='stable')
    return centers[order], weights[order]
