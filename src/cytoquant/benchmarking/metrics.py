"""Per-image segmentation, detection and counting metrics.

Definitions (also in LEARNING_LOG.md):
  precision = TP / (TP + FP)   "of what I found, how much was real?"
  recall    = TP / (TP + FN)   "of what was real, how much did I find?"
  F1        = 2TP / (2TP + FP + FN)
  Dice (foreground, pixel level) = 2|G ∩ P| / (|G| + |P|)
  IoU  (foreground, pixel level) = |G ∩ P| / |G ∪ P|
Undefined ratios (0/0) are NaN, never silently 0 or 1.

Split / merge errors (thresholds are named constants so they can be reported):
  - A prediction is a "fragment" of GT object g if >= PART_OF_PRED of the prediction lies inside g
    AND it covers >= MIN_COVER_OF_GT of g. A GT object with >= 2 fragments is SPLIT.
  - A GT object is "contained" in prediction p if >= CONTAINED_FRACTION of the GT object lies in p.
    A prediction containing >= 2 GT objects is a MERGE.
"""
from __future__ import annotations

import numpy as np

from .matching import OverlapTable, match, overlap_table, relabel

PART_OF_PRED = 0.5
MIN_COVER_OF_GT = 0.1
CONTAINED_FRACTION = 0.5
IOU_THRESHOLDS = tuple(np.round(np.arange(0.5, 0.96, 0.05), 2))


def _ratio(num: float, den: float) -> float:
    return float(num) / float(den) if den > 0 else float("nan")


def split_merge(table: OverlapTable) -> dict:
    inter = table.intersections.astype(float)
    if inter.size == 0:
        return {"n_split_gt": 0, "n_merge_pred": 0, "n_gt_in_merges": 0}
    frac_of_pred = inter / np.maximum(table.pred_areas[None, :], 1)
    frac_of_gt = inter / np.maximum(table.gt_areas[:, None], 1)
    fragment = (frac_of_pred >= PART_OF_PRED) & (frac_of_gt >= MIN_COVER_OF_GT)
    n_frag = fragment.sum(axis=1)
    contained = frac_of_gt >= CONTAINED_FRACTION
    n_contained = contained.sum(axis=0)
    merges = n_contained >= 2
    return {
        "n_split_gt": int((n_frag >= 2).sum()),
        "n_merge_pred": int(merges.sum()),
        "n_gt_in_merges": int(n_contained[merges].sum()),
    }


def foreground_metrics(gt_fg: np.ndarray, pred_fg: np.ndarray, care: np.ndarray | None = None) -> dict:
    """Pixel-level foreground agreement. `care` masks out "don't care" pixels."""
    if care is not None:
        gt_fg, pred_fg = gt_fg[care], pred_fg[care]
    inter = int(np.logical_and(gt_fg, pred_fg).sum())
    g, p = int(gt_fg.sum()), int(pred_fg.sum())
    return {
        "fg_dice": _ratio(2 * inter, g + p),
        "fg_iou": _ratio(inter, g + p - inter),
        "fg_precision": _ratio(inter, p),
        "fg_recall": _ratio(inter, g),
    }


def evaluate_image(gt: np.ndarray, pred: np.ndarray, gt_min_area: int = 0) -> dict:
    """All per-image metrics.

    gt_min_area > 0 runs the pre-registered sensitivity analysis: GT objects smaller than this
    are ignored, along with predictions that lie mostly (>= 50%) on an ignored GT object and are
    not matched to a kept GT object. Pixels of ignored GT objects become "don't care".
    """
    table = overlap_table(gt, pred)
    m = match(table, threshold=0.5)
    gt_areas, pred_areas = table.gt_areas, table.pred_areas

    ignored_gt = np.zeros(table.n_gt, bool)
    ignored_pred = np.zeros(table.n_pred, bool)
    if gt_min_area > 0 and table.n_gt:
        ignored_gt = gt_areas < gt_min_area
        matched_to_kept = np.zeros(table.n_pred, bool)
        matched_to_kept[m.pred_idx[~ignored_gt[m.gt_idx]]] = True
        if table.n_pred:
            frac_on_ignored = table.intersections[ignored_gt].sum(axis=0) / np.maximum(pred_areas, 1)
            ignored_pred = (frac_on_ignored >= 0.5) & ~matched_to_kept
        keep = ~ignored_gt[m.gt_idx]
        m.gt_idx, m.pred_idx, m.iou = m.gt_idx[keep], m.pred_idx[keep], m.iou[keep]
        m.n_gt = int((~ignored_gt).sum())
        m.n_pred = int((~ignored_pred).sum())
        # also drop ignored objects from the split/merge analysis
        sub = OverlapTable(table.counts[np.r_[True, ~ignored_gt]][:, np.r_[True, ~ignored_pred]])
    else:
        sub = table

    out = {"gt_count": m.n_gt, "pred_count": m.n_pred, "tp": m.tp, "fp": m.fp, "fn": m.fn}
    out["precision"] = _ratio(m.tp, m.tp + m.fp)
    out["recall"] = _ratio(m.tp, m.tp + m.fn)
    out["f1"] = _ratio(2 * m.tp, 2 * m.tp + m.fp + m.fn)
    out["mean_matched_iou"] = float(m.iou.mean()) if m.tp else float("nan")
    for t in IOU_THRESHOLDS:
        mt = m.at_threshold(t)
        out[f"tp@{t:.2f}"] = mt.tp
        out[f"f1@{t:.2f}"] = _ratio(2 * mt.tp, 2 * mt.tp + mt.fp + mt.fn)
    out.update(split_merge(sub))

    care = None
    if ignored_gt.any():
        g_rel = relabel(gt)  # same numbering as the overlap table
        ignored_ids = np.where(ignored_gt)[0] + 1
        care = ~np.isin(g_rel, ignored_ids)
    out.update(foreground_metrics(gt > 0, pred > 0, care))
    out["count_error"] = out["pred_count"] - out["gt_count"]  # signed: + means over-counting
    return out


def counting_summary(gt_counts: np.ndarray, pred_counts: np.ndarray) -> dict:
    """Image-level counting metrics. MAPE excludes images with a GT count of 0."""
    gt = np.asarray(gt_counts, float)
    pr = np.asarray(pred_counts, float)
    err = pr - gt
    nz = gt > 0
    r = float(np.corrcoef(gt, pr)[0, 1]) if len(gt) > 1 and gt.std() > 0 and pr.std() > 0 else float("nan")
    return {
        "count_mae": float(np.abs(err).mean()),
        "count_rmse": float(np.sqrt((err ** 2).mean())),
        "count_bias": float(err.mean()),
        "count_mape_pct": float((np.abs(err[nz]) / gt[nz]).mean() * 100) if nz.any() else float("nan"),
        "count_mape_n_images": int(nz.sum()),
        "count_mape_n_excluded_zero_gt": int((~nz).sum()),
        "count_pearson_r": r,
    }
