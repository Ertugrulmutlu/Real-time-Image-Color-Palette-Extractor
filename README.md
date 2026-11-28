<div align="center">

# Real-time Image Color Palette Extractor

**Turn image pixels into reusable design tokens.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-K--means-5C3EE8?logo=opencv&logoColor=white)](https://opencv.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Live%20app-FF4B4B?logo=streamlit&logoColor=white)](https://real-time-image-color-palette-extractor-apps.streamlit.app)
[![Tailwind](https://img.shields.io/badge/Tailwind-CIELAB%20matching-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)

Extract dominant colors from images, measure their prevalence, find perceptually similar Tailwind colors, and export a palette for web and visual design workflows.

[Live demo](https://real-time-image-color-palette-extractor-apps.streamlit.app) · [Quick start](#quick-start) · [Color science](#color-science) · [Validation](#validation) · [Technical article](https://dev.to/ertugrulmutlu/real-time-image-color-palette-extractor-a-deep-dive-into-k-means-lab-and-de2000-4eoi)

</div>

![Synthetic image and its actual extracted palette with pixel shares](docs/assets/palette-demo.png)

*Reproducible example: five known color regions passed through the project's extraction algorithm. This is an algorithm demonstration, not a screenshot of the Streamlit UI.*

## Overview

The application connects image processing with practical design-system workflows. Rather than manually sampling pixels, upload an image and let unsupervised RGB clustering identify representative colors. The app maps cluster centers to Tailwind tokens using a configurable perceptual distance, computes black/white contrast ratios, and generates copy-ready code. All image processing takes place in the Python process running the Streamlit app (on your computer for a local session, or on the hosting server for a hosted session).

| Capability | Implementation |
| --- | --- |
| Image input | PNG, JPEG, WebP via Pillow |
| Dominant colors | OpenCV k-means++, 3 attempts, up to 40 iterations |
| Cluster shares | Nearest-center assignment across all resized pixels |
| Image-size handling | Longest side capped at 1024 px; up to 400,000 sampled pixels for clustering |
| Palette size | UI requests 3–12 colors; fewer returned for low-diversity images |
| Perceptual matching | CIELAB with ΔE76 or CIEDE2000 |
| Tailwind reference | Remote v3.4.10 candidates and a compact local fallback |
| Contrast | Linearized sRGB relative luminance; black/white foreground suggestion |
| Outputs | HEX, RGB, Tailwind match, CSS variables, example Tailwind config and JSON |

## Architecture

```mermaid
flowchart LR
    A[Image upload] --> B[Pillow RGB conversion]
    B --> C[Resize and sample]
    C --> D[OpenCV k-means++]
    D --> E[Centroids and pixel shares]
    E --> F[CIELAB conversion]
    T[Tailwind palette: remote or fallback] --> G[Nearest color search]
    F --> G
    E --> H[sRGB contrast]
    E --> I[Streamlit palette grid]
    G --> I
    H --> I
    I --> J[CSS / JSON / Tailwind config]
```

The extraction step operates in RGB space; only the Tailwind matching step operates in CIELAB. This distinction matters: the palette is not the result of perceptual-space clustering.

## Quick start

Python 3.12 recommended. Run from the repository root.

```bash
git clone https://github.com/Ertugrulmutlu/Real-time-Image-Color-Palette-Extractor.git
cd Real-time-Image-Color-Palette-Extractor
python -m venv .venv
```

Activate with `source .venv/bin/activate` (Linux/macOS) or `.\.venv\Scripts\Activate.ps1` (Windows PowerShell).

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m streamlit run main.py --server.address 127.0.0.1
```

Upload [`docs/assets/demo-input.png`](docs/assets/demo-input.png) for a reproducible example. Select 5 colors to recover the five solid regions, or try your own image. Set the desired palette size and matching metric in the sidebar. Use the copy buttons or download the JSON output; clipboard permissions depend on the browser and iframe context.

## Color science

### Dominant colors and prevalence

K-means partitions the sampled RGB pixels by minimizing the within-cluster sum of squared Euclidean distances:

$$J=\sum_{i=1}^{n}\min_j\lVert x_i-\mu_j\rVert_2^2$$

After clustering, every pixel of the resized image is assigned to its nearest rounded RGB centroid. The weight of cluster $j$ is $w_j=n_j/N$. Assignment is batched to limit intermediate memory. The implementation seeds both NumPy sampling and the OpenCV clustering step. Exact reproducibility across different OpenCV builds is not guaranteed. If the sampled image has at most the requested number of distinct colors, those colors can be used directly without clustering.

### Perceptual color matching

OpenCV converts normalized floating-point sRGB to conventional CIELAB coordinates: $L^*$ in approximately 0–100, and signed $a^*,b^*$. This avoids applying CIEDE2000 to OpenCV's encoded 8-bit LAB channels.

- **ΔE76:** Euclidean distance in CIELAB.
- **CIEDE2000:** adjusts lightness, chroma and hue differences, including their interaction, to better approximate perceived color differences.

For each RGB centroid the closest available Tailwind palette entry is selected by minimum distance. The result is a design reference, not a guarantee of visual equivalence across displays. The remote palette can differ from the 66-entry local fallback (22 families × 3 shades). The app's remote retrieval may fall back on network or parsing errors, and its v3 colors are not a claim of full Tailwind v4 compatibility.

### Contrast analysis

Relative luminance is computed from linearized sRGB using the coefficients 0.2126, 0.7152 and 0.0722. The contrast ratio of two colors is:

$$CR=\frac{L_{lighter}+0.05}{L_{darker}+0.05}$$

The app compares a swatch against black and white and suggests whichever has higher contrast. WCAG normal-text reference thresholds are 4.5:1 (AA) and 7:1 (AAA); large text has different thresholds. These are pairwise color checks, not a complete accessibility audit or proof of UI compliance. The existing sidebar luminance sort uses a simple RGB-weighted heuristic, distinct from the linearized contrast calculation.

## Reusable design outputs

The app displays HEX/RGB values and Tailwind matches, generates CSS custom properties, an example Tailwind v3 configuration, and a downloadable JSON representation.

Example CSS for the synthetic input:

```css
:root {
  --color-1: #1a2a42;
  --color-2: #2d808b;
  --color-3: #e7b265;
  --color-4: #da695a;
  --color-5: #f0e9da;
}
```

| Color | Pixel share |
| --- | ---: |
| `#1a2a42` | 35% |
| `#2d808b` | 25% |
| `#e7b265` | 18% |
| `#da695a` | 12% |
| `#f0e9da` | 10% |

Generate the image and palette illustration again:

```bash
python scripts/generate_demo.py
```

## Validation

The offline regression suite covers:

- Conventional CIELAB units and RGB/HEX conversion.
- CIEDE2000 reference pairs, symmetry and identity; ΔE76 distance.
- Nearest Tailwind exact matches and contrast ratios.
- Known color proportions, single-pixel and thin images, repeated seeded extraction, invalid parameters.

```bash
python -m unittest discover -s tests -v
```

No network, Streamlit server or private images are needed for these core tests. The CIEDE2000 reference pairs are from Sharma, Wu and Dalal (2005), *The CIEDE2000 Color-Difference Formula: Implementation Notes, Supplementary Test Data, and Mathematical Observations*, DOI [10.1002/col.20070](https://doi.org/10.1002/col.20070). The synthetic example demonstrates exact cluster shares for known flat colors, not accuracy on photographic images. No measured latency/FPS benchmark is supplied; “real-time” refers to the interactive upload-and-extract workflow, not a guaranteed video frame rate.

## Repository structure

```text
.
├── main.py                    # Streamlit UI and exports
├── core/
│   ├── extractor.py           # RGB clustering and prevalence
│   ├── color_ops.py           # CIELAB, ΔE and contrast
│   ├── tailwind.py            # Remote palette and fallback
│   └── ui.py                  # HTML palette grid
├── docs/assets/               # Reproducible example input and visualization
├── scripts/generate_demo.py   # Generate the visual example
├── tests/test_core.py         # Offline regression suite
├── .github/workflows/test.yml
└── requirements.txt
```

## Scope and limitations

The palette is a statistical summary: resizing, sampling, illumination, compression and the requested cluster count can change the result. Alpha is discarded during RGB conversion; embedded color profiles are not explicitly transformed. Processing photographs does not infer semantic regions or aesthetic harmony. The application does not send images to the Tailwind CDNs, but the hosted Streamlit application necessarily receives uploads. Use the local workflow for private images. The live deployment, remote palette retrieval and browser clipboard behavior need separate integration checks.

## Further reading

- [Technical deep dive: k-means, LAB and ΔE2000](https://dev.to/ertugrulmutlu/real-time-image-color-palette-extractor-a-deep-dive-into-k-means-lab-and-de2000-4eoi)
- [OpenCV color conversions](https://docs.opencv.org/4.x/de/d25/imgproc_color_conversions.html)
- [WCAG contrast (minimum)](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
- Related project: [Face Landmark Tracker](https://github.com/Ertugrulmutlu/-Face-Landmark-Tracker)

Created by [Ertuğrul Mutlu](https://github.com/Ertugrulmutlu) · [LinkedIn]([https://www.linkedin.com/in/ertugrulmutlu/](https://www.linkedin.com/in/ertugrul-mutlu/))

No standalone license is currently included; confirm permission before redistribution.
