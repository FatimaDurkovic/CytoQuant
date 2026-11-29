"""Classical (non-deep-learning) blood-cell detector for TXL-PBC: WBC, RBC, platelets -> boxes + scores.

Biology behind the colour rules (Wright/Giemsa-type stains):
  * nuclei (WBC nuclei, platelet granules) stain purple/blue  -> blue >= red
  * RBCs have no nucleus and stain pink/red                 -> red > blue
  * background plasma/glass is near-white                    -> bright, all channels similar

Pipeline
  1. "Cell" mask: green channel below its Otsu threshold (cells absorb green; background doesn't).
  2. "Purple" mask: purple index (B - R) above a threshold, inside a slightly darkened region.
  3. Scale: typical RBC radius r estimated PER IMAGE from distance-transform peaks of the cell mask
     (images come from 4 sources with ~2x different magnification, so fixed pixel sizes would fail).
  4. Purple blobs larger than `wbc_area_r2 * r^2` -> WBC; box = blob box expanded by `wbc_expand`.
     Smaller purple blobs (above a minimum) -> platelets.
  5. RBC: cell mask minus (dilated) purple areas, holes filled (central pallor), distance transform,
     peaks at least `rbc_min_dist * r` apart, watershed -> one region per RBC; size filter relative to r.
  6. Confidence scores (needed for average precision): a plausibility score in [0, 1] from size and
     shape (and purple strength for WBC/platelets). These are heuristic rankings, not probabilities.

Why not deep learning? A YOLO-type detector would likely perform better, but training it on this
laptop (4-core CPU, no CUDA GPU, ~7 GB RAM that was already exhausted once during this project) would
take many hours per run and leave no room for honest tuning/validation. The classical detector gives an
interpretable, reproducible baseline; a trained detector is listed as future work.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import ndimage as ndi
from skimage.feature import peak_local_max
from skimage.filters import threshold_otsu
from skimage.measure import label, regionprops
from skimage.morphology import disk, binary_opening, remove_small_objects
from skimage.segmentation import watershed

NAME = "PBC_classical"
VERSION = "1.0.0"
DEFAULT_CONFIG = {
    "purple_thr": 0.06,     # (B - R) in [0,1] units above which a pixel is "purple"
    "purple_dark": 0.85,    # purple pixels must also be darker than this (mean RGB) -> excludes pale tint
    "wbc_area_r2": 2.0,     # purple blob area > this * r^2 -> WBC nucleus
    "plt_min_r2": 0.05,     # smaller purple blobs above this * r^2 -> platelet
    "wbc_expand": 1.5,      # WBC box = nucleus box scaled by this factor (adds cytoplasm)
    "plt_expand": 1.2,
    "rbc_min_dist": 1.0,    # peak spacing for RBC watershed, in units of r
    "rbc_min_area_r2": 0.8, # RBC regions smaller than this * r^2 are dropped
    "rbc_max_area_r2": 8.0, # ... larger than this are dropped (clumps)
    "purple_dilate_r": 0.3, # remove purple areas (dilated by this * r) from the RBC mask
}


def _boxes_from_regions(lab, cls, expand, shape, score_fn):
    h, w = shape
    out = []
    for r in regionprops(lab):
        y1, x1, y2, x2 = r.bbox
        cy, cx = (y1 + y2) / 2, (x1 + x2) / 2
        hh, ww = (y2 - y1) * expand / 2, (x2 - x1) * expand / 2
        out.append({"cls": cls, "x1": max(0.0, cx - ww), "y1": max(0.0, cy - hh),
                    "x2": min(float(w), cx + ww), "y2": min(float(h), cy + hh), "score": float(score_fn(r))})
    return out


def estimate_radius(cells: np.ndarray) -> float:
    """Typical cell radius = radius of a disc with the median area of the cell-mask components.

    Chosen over distance-transform peaks after comparing both against GT RBC box sizes on training
    images: ratio to GT radius 0.73 (IQR 0.59-0.82) vs 0.39 (IQR 0.27-0.57). The constant offset
    is absorbed by the relative size parameters, which are tuned on the training split.
    """
    areas = np.array([r.area for r in regionprops(label(cells)) if r.area > 0.0005 * cells.size])
    if len(areas) == 0:
        return 20.0
    return float(np.sqrt(np.median(areas) / np.pi))


def detect(rgb: np.ndarray, config: dict | None = None) -> pd.DataFrame:
    p = {**DEFAULT_CONFIG, **(config or {})}
    img = rgb[..., :3].astype(np.float32) / 255.0
    R, G, B = img[..., 0], img[..., 1], img[..., 2]
    shape = G.shape
    cells = G < threshold_otsu(G)
    cells = remove_small_objects(binary_opening(cells, disk(1)), max_size=20)
    r = estimate_radius(ndi.binary_fill_holes(cells))
    purple_idx = B - R
    purple = (purple_idx > p["purple_thr"]) & (img.mean(-1) < p["purple_dark"])
    purple = remove_small_objects(binary_opening(purple, disk(1)), max_size=max(2, int(p["plt_min_r2"] * r * r)))
    plab = label(purple)
    big = np.zeros_like(plab)
    small = np.zeros_like(plab)
    for reg in regionprops(plab):
        (big if reg.area > p["wbc_area_r2"] * r * r else small)[plab == reg.label] = reg.label
    mean_p = ndi.mean(purple_idx, plab, index=np.arange(1, plab.max() + 1)) if plab.max() else []

    def purple_score(reg):
        return float(np.clip(mean_p[reg.label - 1] / 0.3, 0, 1)) if len(mean_p) else 0.5

    dets = _boxes_from_regions(big, 0, p["wbc_expand"], shape,
                               lambda reg: 0.5 * purple_score(reg) + 0.5 * min(1.0, reg.area / (4 * r * r)))
    dets += _boxes_from_regions(small, 2, p["plt_expand"], shape,
                                lambda reg: 0.5 * purple_score(reg) + 0.5 * reg.solidity)
    excl = ndi.binary_dilation(purple, iterations=max(1, int(p["purple_dilate_r"] * r)))
    rbc = ndi.binary_fill_holes(cells & ~excl)
    dist = ndi.distance_transform_edt(rbc)
    pk = peak_local_max(dist, min_distance=max(2, int(p["rbc_min_dist"] * r)), threshold_abs=0.3 * r,
                        labels=label(rbc), exclude_border=False)
    markers = np.zeros(shape, np.int32)
    markers[tuple(pk.T)] = np.arange(1, len(pk) + 1)
    rlab = watershed(-dist, markers, mask=rbc)
    keep = np.zeros_like(rlab)
    for reg in regionprops(rlab):
        if p["rbc_min_area_r2"] * r * r <= reg.area <= p["rbc_max_area_r2"] * r * r:
            keep[rlab == reg.label] = reg.label
    expected = np.pi * r * r * 1.3

    def rbc_score(reg):
        size = np.exp(-abs(np.log(reg.area / expected)))
        return 0.5 * reg.solidity + 0.5 * size

    dets += _boxes_from_regions(keep, 1, 1.0, shape, rbc_score)
    out = pd.DataFrame(dets, columns=["cls", "x1", "y1", "x2", "y2", "score"])
    out.attrs["radius_px"] = r
    return out
