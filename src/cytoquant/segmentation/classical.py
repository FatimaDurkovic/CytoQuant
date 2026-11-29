"""Shared building blocks for the classical pipelines (Algorithms B and C).

Pipeline
--------
1. preprocess:   optional illumination correction -> background subtraction -> smoothing
2. threshold:    global threshold (Otsu / Otsu on log intensities / Li / triangle), with
                 a NOISE FLOOR so a threshold is never placed inside pure noise
3. clean mask:   fill holes, remove specks smaller than `min_size`
4. separate:     distance transform -> markers (h-maxima) -> marker-controlled watershed
5. filter:       remove objects outside [min_size, max_size] and with low solidity

Why watershed? Picture the distance transform as a landscape: each foreground pixel's height is its
distance to the nearest background pixel, so the centre of every nucleus is a peak. Two touching
nuclei make two peaks joined by a lower "saddle". Watershed floods the landscape from one marker per
peak; where the floods meet, it draws the boundary. That splits the merged blob.
h-maxima keeps only peaks that rise at least `h` pixels above their surroundings, which stops
one irregular nucleus from being cut into many pieces.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi
from skimage.filters import threshold_li, threshold_otsu, threshold_triangle
from skimage.measure import label, regionprops
from skimage.morphology import h_maxima, remove_small_objects
from skimage.segmentation import watershed

from cytoquant.preprocessing import filters as F


def preprocess(image: np.ndarray, p: dict) -> np.ndarray:
    img = F.as_float(image)
    if p.get("illum_sigma", 0) > 0:
        img = F.illumination_correct(img, p["illum_sigma"])
    if p.get("tophat_radius", 0) > 0:
        img = F.tophat_background(img, p["tophat_radius"])
    if p.get("median_size", 0) > 1:
        img = F.median(img, p["median_size"])
    if p.get("sigma", 0) > 0:
        img = F.gaussian(img, p["sigma"])
    if p.get("clahe", False):
        img = F.clahe(F.percentile_normalize(img, 0.5, 99.9), p.get("clahe_clip", 2.0))
    return img


def threshold(img: np.ndarray, p: dict) -> tuple[float, dict]:
    """Return threshold value plus diagnostics (which rule won)."""
    method = p.get("threshold", "otsu")
    clip = p.get("clip_percentile", 100.0)
    work = np.minimum(img, np.percentile(img, clip)) if clip < 100 else img
    if method == "otsu":
        t = threshold_otsu(work)
    elif method == "otsu_log":  # log compresses very bright outliers (e.g. a saturated clump)
        shift = work.min() - 1.0
        t = float(np.exp(threshold_otsu(np.log(work - shift))) + shift)
    elif method == "li":
        t = threshold_li(work)
    elif method == "triangle":
        t = threshold_triangle(work)
    else:
        raise ValueError(f"unknown threshold method {method!r}")
    floor = float(np.median(img) + p.get("noise_k", 0.0) * F.noise_sigma(img))
    used = max(float(t), floor)
    return used, {"t_method": float(t), "t_floor": floor, "floor_active": floor > t}


def separate(fg: np.ndarray, img: np.ndarray, p: dict) -> np.ndarray:
    dist = ndi.distance_transform_edt(fg)
    if p.get("dist_sigma", 0) > 0:
        dist = ndi.gaussian_filter(dist, p["dist_sigma"])
    surface = dist
    if p.get("marker_source", "distance") == "combined":
        # brighter + more central pixels -> better marker; intensity scaled to [0, 1] inside fg
        vals = img[fg]
        if vals.size:
            lo, hi = np.percentile(vals, [1, 99])
            inten = np.clip((img - lo) / max(hi - lo, 1e-6), 0, 1)
            surface = dist * (1 - p.get("intensity_weight", 0.5) + p.get("intensity_weight", 0.5) * inten)
    markers = label(h_maxima(surface, p.get("h", 2.0)) & fg)
    return watershed(-surface, markers, mask=fg, compactness=p.get("compactness", 0.0)).astype(np.int32)


def filter_objects(lab: np.ndarray, p: dict) -> np.ndarray:
    min_size, max_size = p.get("min_size", 0), p.get("max_size", 0)
    min_solidity = p.get("min_solidity", 0.0)
    if not (min_size or max_size or min_solidity):
        return lab
    bad = [r.label for r in regionprops(lab)
           if (min_size and r.area < min_size) or (max_size and r.area > max_size)
           or (min_solidity and r.solidity < min_solidity)]
    out = np.where(np.isin(lab, bad), 0, lab)
    return _relabel_keep(out)


def _relabel_keep(lab: np.ndarray) -> np.ndarray:
    vals, inv = np.unique(lab, return_inverse=True)
    inv = inv.reshape(lab.shape).astype(np.int32)
    return inv if vals[0] == 0 else inv + 1


def run_pipeline(image: np.ndarray, p: dict) -> np.ndarray:
    img = preprocess(image, p)
    t, _ = threshold(img, p)
    fg = img > t
    if p.get("fill_holes", True):
        fg = ndi.binary_fill_holes(fg)
    if p.get("min_size", 0) > 0:
        fg = remove_small_objects(fg, max_size=p["min_size"] - 1)
    if not fg.any():
        return np.zeros(image.shape, np.int32)
    lab = separate(fg, img, p) if p.get("watershed", True) else label(fg, connectivity=2).astype(np.int32)
    return filter_objects(lab, p)
