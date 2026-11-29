"""Configurable preprocessing steps. Every function takes and returns float32 images on the raw
intensity scale (unless stated), so steps can be combined in any order and benchmarked one by one.

Nothing here is assumed to help. The ablation study (scripts/run_ablation.py) measures whether
each step actually improves results.
"""
from __future__ import annotations

import cv2
import numpy as np
from scipy import ndimage as ndi


def as_float(image: np.ndarray) -> np.ndarray:
    return image.astype(np.float32, copy=False)


def gaussian(image: np.ndarray, sigma: float) -> np.ndarray:
    """Blur with a Gaussian kernel. Reduces pixel noise; sigma is in pixels."""
    return ndi.gaussian_filter(as_float(image), sigma) if sigma > 0 else as_float(image)


def median(image: np.ndarray, size: int) -> np.ndarray:
    """Median filter: removes salt-and-pepper noise while keeping edges sharper than a Gaussian."""
    return ndi.median_filter(as_float(image), size=size) if size > 1 else as_float(image)


def _disk(radius: int) -> np.ndarray:
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))


def tophat_background(image: np.ndarray, radius: int) -> np.ndarray:
    """Background subtraction by white top-hat (image minus its morphological opening).

    An opening with a disk LARGER than any nucleus erases the nuclei and leaves only the slowly
    varying background, which we then subtract. The radius must exceed the largest nucleus radius
    (about 28 px in BBBC039 training data).

    Known limitation: within ~radius px of the image border, a background gradient is only partly
    removed (residual up to about radius x gradient slope), because the opening cannot see beyond
    the edge. Tested in tests/test_classical.py.
    """
    if radius <= 0:
        return as_float(image)
    img = as_float(image)
    # Speed-up: the background is smooth, so estimate it at 1/4 resolution (radius/4) and upsample.
    # Checked against the full-resolution opening on a training image: correlation 1.0000, ~10x faster.
    f = 4 if radius >= 12 else 1
    small = cv2.resize(img, None, fx=1 / f, fy=1 / f, interpolation=cv2.INTER_AREA) if f > 1 else img
    opened = cv2.morphologyEx(small, cv2.MORPH_OPEN, _disk(max(1, round(radius / f))))
    if f > 1:
        opened = cv2.resize(opened, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    return img - opened


def illumination_correct(image: np.ndarray, sigma: float) -> np.ndarray:
    """Retrospective flat-field correction: divide by a very smooth estimate of the illumination.

    The illumination field is estimated from the image's background (pixels below the median are
    used, so bright nuclei don't bias it), then smoothed with a large Gaussian.
    """
    if sigma <= 0:
        return as_float(image)
    img = as_float(image)
    bg = np.where(img <= np.median(img), img, np.median(img))
    # the field is extremely smooth: blur at 1/8 resolution (sigma/8) and upsample (speed-up)
    small = cv2.resize(bg, None, fx=1 / 8, fy=1 / 8, interpolation=cv2.INTER_AREA)
    field = cv2.resize(ndi.gaussian_filter(small, sigma / 8, mode="reflect"), (img.shape[1], img.shape[0]),
                       interpolation=cv2.INTER_LINEAR)
    field /= field.mean()
    return img / np.maximum(field, 1e-3)


def percentile_normalize(image: np.ndarray, lo: float = 1.0, hi: float = 99.8) -> np.ndarray:
    """Map the [lo, hi] percentile range to [0, 1] and clip. Robust to a few extreme pixels."""
    img = as_float(image)
    a, b = np.percentile(img, [lo, hi])
    return np.clip((img - a) / max(b - a, 1e-6), 0, 1)


def clahe(image01: np.ndarray, clip_limit: float = 2.0, tiles: int = 8) -> np.ndarray:
    """Contrast-limited adaptive histogram equalization on a [0, 1] image (returns [0, 1]).

    Boosts local contrast so dim nuclei next to bright ones become visible; the clip limit stops it
    from amplifying noise too much.
    """
    u16 = (np.clip(image01, 0, 1) * 65535).astype(np.uint16)
    eq = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(tiles, tiles)).apply(u16)
    return eq.astype(np.float32) / 65535


def noise_sigma(image: np.ndarray) -> float:
    """Robust background-noise estimate: 1.4826 x median absolute deviation (MAD).

    Valid here because nuclei cover at most ~31% of any BBBC039 training image, so the median and
    MAD are dominated by background pixels.
    """
    img = as_float(image)
    return float(1.4826 * np.median(np.abs(img - np.median(img))))
