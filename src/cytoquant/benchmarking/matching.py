"""Object-level matching between a ground-truth and a predicted label image.

Key idea
--------
Every metric starts from one table: how many pixels each GT object shares with each predicted
object (the *overlap* or *contingency* table). From it we get

    IoU(g, p) = |g ∩ p| / |g ∪ p| = overlap / (area_g + area_p - overlap)

Matching rule (documented, one-to-one)
--------------------------------------
1. Compute IoU for every GT/prediction pair.
2. Find the one-to-one assignment that maximizes total IoU (Hungarian algorithm,
   `scipy.optimize.linear_sum_assignment`).
3. Keep an assigned pair as a true positive only if IoU >= threshold.

For thresholds >= 0.5 the result is unique and the Hungarian step is not even needed: in images
where objects don't overlap, a GT object can have IoU > 0.5 with at most one prediction. We
still use the Hungarian algorithm so the code is correct for any threshold.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linear_sum_assignment


@dataclass
class OverlapTable:
    """Pixel overlap counts. Row/column 0 is background; objects are 1..N."""

    counts: np.ndarray  # shape (n_gt + 1, n_pred + 1)

    @property
    def n_gt(self) -> int:
        return self.counts.shape[0] - 1

    @property
    def n_pred(self) -> int:
        return self.counts.shape[1] - 1

    @property
    def gt_areas(self) -> np.ndarray:
        return self.counts.sum(axis=1)[1:]

    @property
    def pred_areas(self) -> np.ndarray:
        return self.counts.sum(axis=0)[1:]

    @property
    def intersections(self) -> np.ndarray:
        """Object-object overlaps only, shape (n_gt, n_pred)."""
        return self.counts[1:, 1:]

    def iou(self) -> np.ndarray:
        inter = self.intersections.astype(np.float64)
        union = self.gt_areas[:, None] + self.pred_areas[None, :] - inter
        with np.errstate(invalid="ignore", divide="ignore"):
            out = np.where(union > 0, inter / union, 0.0)
        return out


def relabel(label_image: np.ndarray) -> np.ndarray:
    """Make labels consecutive 1..N (keeps the overlap table small)."""
    values, inverse = np.unique(np.asarray(label_image), return_inverse=True)
    inverse = inverse.reshape(np.shape(label_image)).astype(np.int64)
    if values.size and values[0] != 0:  # no background present: shift so objects start at 1
        inverse += 1
    return inverse


def overlap_table(gt: np.ndarray, pred: np.ndarray) -> OverlapTable:
    if gt.shape != pred.shape:
        raise ValueError(f"shape mismatch: gt {gt.shape} vs pred {pred.shape}")
    g = relabel(gt).ravel()
    p = relabel(pred).ravel()
    n_g, n_p = int(g.max()) + 1, int(p.max()) + 1
    counts = np.bincount(g * n_p + p, minlength=n_g * n_p).reshape(n_g, n_p)
    return OverlapTable(counts=counts)


@dataclass
class MatchResult:
    gt_idx: np.ndarray    # 0-based indices of matched GT objects (row in table minus 1)
    pred_idx: np.ndarray  # 0-based indices of matched predictions
    iou: np.ndarray       # IoU of each matched pair
    n_gt: int
    n_pred: int

    def at_threshold(self, threshold: float) -> "MatchResult":
        """Matches surviving a stricter threshold (valid for thresholds >= the original)."""
        keep = self.iou >= threshold
        return MatchResult(self.gt_idx[keep], self.pred_idx[keep], self.iou[keep], self.n_gt, self.n_pred)

    @property
    def tp(self) -> int:
        return int(len(self.iou))

    @property
    def fp(self) -> int:
        return self.n_pred - self.tp

    @property
    def fn(self) -> int:
        return self.n_gt - self.tp


def match(table: OverlapTable, threshold: float = 0.5) -> MatchResult:
    iou = table.iou()
    empty = np.array([], dtype=int)
    if iou.size == 0:
        return MatchResult(empty, empty, np.array([]), table.n_gt, table.n_pred)
    # Only predictions that touch some GT object can be matched; drop the rest to keep it fast.
    cols = np.where(iou.max(axis=0) > 0)[0]
    if cols.size == 0:
        return MatchResult(empty, empty, np.array([]), table.n_gt, table.n_pred)
    rows, sub_cols = linear_sum_assignment(iou[:, cols], maximize=True)
    pair_iou = iou[rows, cols[sub_cols]]
    keep = pair_iou >= threshold
    return MatchResult(rows[keep], cols[sub_cols][keep], pair_iou[keep], table.n_gt, table.n_pred)
