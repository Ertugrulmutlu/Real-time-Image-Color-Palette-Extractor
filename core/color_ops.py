"""CIELAB, color differences, and sRGB contrast helpers."""
from dataclasses import dataclass
from typing import List, Tuple
import numpy as np
import cv2


def hex_to_rgb(hex_str: str) -> Tuple[int, int, int]:
    h = hex_str.lstrip('#')
    if len(h) != 6:
        raise ValueError('Expected six hex digits')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    return '#{:02x}{:02x}{:02x}'.format(*rgb)


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """Convert 0..255 RGB to conventional CIELAB (L* 0..100, signed a*, b*)."""
    rgb = np.asarray(rgb, dtype=np.float32)
    if rgb.ndim != 2 or rgb.shape[1] != 3 or not len(rgb):
        raise ValueError('Expected nonempty RGB array of shape (N, 3)')
    if not np.isfinite(rgb).all() or np.any((rgb < 0) | (rgb > 255)):
        raise ValueError('RGB values must be finite and in [0, 255]')
    return cv2.cvtColor((rgb / 255.0)[None, :, :], cv2.COLOR_RGB2LAB)[0]


def deltaE76(lab1: np.ndarray, lab2: np.ndarray) -> np.ndarray:
    a, b = np.asarray(lab1, dtype=float), np.asarray(lab2, dtype=float)
    return np.linalg.norm(a[:, None, :] - b[None, :, :], axis=2)


def deltaE2000(lab1: np.ndarray, lab2: np.ndarray) -> np.ndarray:
    """Pairwise CIEDE2000 with unit parametric factors and zero-chroma handling."""
    a, b = np.asarray(lab1, dtype=np.float64), np.asarray(lab2, dtype=np.float64)
    L1, a1, b1 = (a[:, i:i+1] for i in range(3))
    L2, a2, b2 = (b[None, :, i] for i in range(3))
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    Cbar = (C1 + C2) / 2
    G = .5 * (1 - np.sqrt(Cbar**7 / (Cbar**7 + 25.**7)))
    ap1, ap2 = (1 + G)*a1, (1 + G)*a2
    cp1, cp2 = np.hypot(ap1, b1), np.hypot(ap2, b2)
    h1 = np.mod(np.degrees(np.arctan2(b1, ap1)), 360)
    h2 = np.mod(np.degrees(np.arctan2(b2, ap2)), 360)
    zero = (cp1 * cp2 == 0)
    dh = h2 - h1
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(zero, 0, dh)
    dL, dC = L2-L1, cp2-cp1
    dH = 2*np.sqrt(cp1*cp2)*np.sin(np.radians(dh/2))
    Lbar, cpbar = (L1+L2)/2, (cp1+cp2)/2
    hsum = h1+h2
    hbar = np.where(np.abs(h1-h2) <= 180, hsum/2,
                    np.where(hsum < 360, (hsum+360)/2, (hsum-360)/2))
    hbar = np.where(zero, hsum, hbar)
    cos = lambda deg: np.cos(np.radians(deg))
    T = 1 - .17*cos(hbar-30) + .24*cos(2*hbar) + .32*cos(3*hbar+6) - .20*cos(4*hbar-63)
    SL = 1 + .015*(Lbar-50)**2/np.sqrt(20+(Lbar-50)**2)
    SC, SH = 1+.045*cpbar, 1+.015*cpbar*T
    theta = 30*np.exp(-((hbar-275)/25)**2)
    RC = 2*np.sqrt(cpbar**7/(cpbar**7+25.**7))
    RT = -np.sin(np.radians(2*theta))*RC
    x, y, z = dL/SL, dC/SC, dH/SH
    return np.sqrt(np.maximum(0, x*x+y*y+z*z+RT*y*z))


@dataclass
class TWMatch:
    name: str
    shade: int
    hex: str
    deltaE: float


def nearest_tailwind(rgb: Tuple[int,int,int], tw_entries: List, tw_lab: np.ndarray, method='DE76') -> TWMatch:
    lab = rgb_to_lab(np.array([rgb]))
    if method.upper() in ('DE2000', 'CIEDE2000', 'DE00'):
        distances = deltaE2000(lab, tw_lab)[0]
    elif method.upper() == 'DE76':
        distances = deltaE76(lab, tw_lab)[0]
    else:
        raise ValueError('Expected DE76 or DE2000')
    index = int(np.argmin(distances))
    entry = tw_entries[index]
    return TWMatch(entry.name, entry.shade, entry.hex, float(distances[index]))


def _srgb_to_lin(c: float) -> float:
    c = c / 255.0
    return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4


def relative_luminance(rgb: Tuple[int,int,int]) -> float:
    r,g,b = map(_srgb_to_lin, rgb)
    return .2126*r + .7152*g + .0722*b


def contrast_ratio(rgb1: Tuple[int,int,int], rgb2: Tuple[int,int,int]) -> float:
    a,b = sorted((relative_luminance(rgb1), relative_luminance(rgb2)))
    return (b+.05)/(a+.05)


def ideal_text_color(bg: Tuple[int,int,int]) -> Tuple[int,int,int]:
    black, white = (0,0,0), (255,255,255)
    return white if contrast_ratio(bg,white) >= contrast_ratio(bg,black) else black
