"""Overlay drawing for microscopy images and label images.

Colour scheme (colour-blind safe, high contrast on dark fluorescence images):
  cyan    = correctly detected (true positive prediction outline)
  magenta = false positive (prediction with no GT match)
  yellow  = false negative (missed GT nucleus, drawn filled-outline from the GT mask)
"""
from __future__ import annotations

import numpy as np
from skimage.segmentation import find_boundaries

from cytoquant.benchmarking.matching import match, overlap_table, relabel

TP_COLOUR = (0.0, 0.9, 0.9)
FP_COLOUR = (1.0, 0.2, 0.8)
FN_COLOUR = (1.0, 0.85, 0.1)
GT_COLOUR = (0.2, 0.9, 0.6)


def to_display(image: np.ndarray, lo_pct: float = 0.5, hi_pct: float = 99.8) -> np.ndarray:
    """Percentile contrast stretch to [0, 1] for DISPLAY ONLY (never used for analysis)."""
    img = image.astype(np.float32)
    lo, hi = np.percentile(img, [lo_pct, hi_pct])
    return np.clip((img - lo) / max(hi - lo, 1e-9), 0, 1)


def outline_overlay(image: np.ndarray, labels: np.ndarray, colour=GT_COLOUR) -> np.ndarray:
    g = to_display(image)
    rgb = np.dstack([g, g, g])
    rgb[find_boundaries(labels, mode="inner")] = colour
    return rgb


def error_overlay(image: np.ndarray, gt: np.ndarray, pred: np.ndarray, iou_threshold: float = 0.5) -> np.ndarray:
    """TP / FP / FN outlines using the same one-to-one matching as the benchmark."""
    g_rel, p_rel = relabel(gt), relabel(pred)
    m = match(overlap_table(gt, pred), iou_threshold)
    tp_ids = m.pred_idx + 1
    matched_gt = m.gt_idx + 1
    fp_mask = (p_rel > 0) & ~np.isin(p_rel, tp_ids)
    tp_mask = np.isin(p_rel, tp_ids)
    fn_mask = (g_rel > 0) & ~np.isin(g_rel, matched_gt)
    d = to_display(image)
    rgb = np.dstack([d, d, d])
    rgb[find_boundaries(np.where(fn_mask, g_rel, 0), mode="inner")] = FN_COLOUR
    rgb[find_boundaries(np.where(fp_mask, p_rel, 0), mode="inner")] = FP_COLOUR
    rgb[find_boundaries(np.where(tp_mask, p_rel, 0), mode="inner")] = TP_COLOUR
    return rgb
