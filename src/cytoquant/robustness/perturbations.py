"""Controlled, documented image perturbations for robustness experiments.

These synthetic degradations are applied to real images and are kept SEPARATE from the unmodified
benchmark. All randomness uses a seed derived from (seed, image index) so experiments are
repeatable. Output stays on the 12-bit camera scale and is clipped to [0, 4095] like a real camera.

Severity levels (index 1-4) are defined relative to each image's own dynamic range
R = p99 - p1 of the raw image, so "level 2 noise" means the same thing on dim and bright images.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi

MAX_VALUE = 4095

LEVELS = {
    "gaussian_noise": [0.02, 0.05, 0.10, 0.20],        # noise SD as a fraction of R
    "blur": [1.0, 2.0, 3.0, 5.0],                      # Gaussian blur sigma in pixels
    "reduced_contrast": [0.75, 0.50, 0.25, 0.10],      # fraction of signal above background kept
    "uneven_illumination": [0.25, 0.50, 0.75, 0.90],   # intensity loss at the darkest corner
    "brightness_gain": [0.50, 0.75, 1.50, 2.50],       # multiplicative exposure change (clips at 4095)
}


def _range(img):
    lo, hi = np.percentile(img, [1, 99])
    return float(hi - lo)


def perturb(image: np.ndarray, kind: str, level: float, seed: int = 0) -> np.ndarray:
    img = image.astype(np.float64)
    bg = float(np.median(img))
    if kind == "gaussian_noise":
        rng = np.random.default_rng(seed)
        out = img + rng.normal(0, level * _range(img), img.shape)
    elif kind == "blur":
        out = ndi.gaussian_filter(img, level)
    elif kind == "reduced_contrast":
        # shrink signal toward background; camera noise is re-added so SNR really drops
        rng = np.random.default_rng(seed)
        noise_sd = 1.4826 * np.median(np.abs(img - bg))
        out = bg + level * (img - bg) + rng.normal(0, noise_sd * np.sqrt(max(1 - level ** 2, 0)), img.shape)
    elif kind == "uneven_illumination":
        h, w = img.shape
        yy, xx = np.mgrid[:h, :w]
        dist = np.hypot(yy / h, xx / w) / np.sqrt(2)     # 0 at top-left corner, 1 at bottom-right
        out = img * (1 - level * dist)
    elif kind == "brightness_gain":
        out = img * level
    else:
        raise ValueError(kind)
    return np.clip(np.round(out), 0, MAX_VALUE).astype(np.uint16)
