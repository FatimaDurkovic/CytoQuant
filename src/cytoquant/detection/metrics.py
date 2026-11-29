"""Bounding-box detection metrics (TXL-PBC). Separate from segmentation metrics on purpose.

Boxes are (x1, y1, x2, y2) in pixels. A prediction also has a class and a confidence score.

Matching (per image, per class, COCO-style greedy):
  sort predictions by score (highest first); each prediction matches the unmatched GT box of the
  same class with the highest IoU, if that IoU >= threshold -> TP; otherwise FP. Unmatched GT = FN.

Average precision (AP), per class:
  walk down the score-sorted predictions, computing precision and recall after each one; make
  precision monotonically non-increasing (the "envelope"), then average precision at 101 equally
  spaced recall levels 0, 0.01, ..., 1 (COCO convention). mAP@0.5 = mean AP over classes at IoU 0.5;
  mAP@[.5:.95] = mean over classes and IoU thresholds 0.50, 0.55, ..., 0.95.
A class with no GT boxes in the evaluated set has undefined AP (NaN) and is excluded from the mean
(reported). Precision/recall at a fixed score threshold are also reported (operating point).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

IOU_THRESHOLDS = np.round(np.arange(0.5, 0.96, 0.05), 2)


def box_iou(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """IoU matrix between boxes a (N,4) and b (M,4)."""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    x1 = np.maximum(a[:, None, 0], b[None, :, 0])
    y1 = np.maximum(a[:, None, 1], b[None, :, 1])
    x2 = np.minimum(a[:, None, 2], b[None, :, 2])
    y2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area_a = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    area_b = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    union = area_a[:, None] + area_b[None, :] - inter
    return np.where(union > 0, inter / np.maximum(union, 1e-12), 0.0)


def match_image(gt: np.ndarray, pred: np.ndarray, scores: np.ndarray, thr: float) -> np.ndarray:
    """Return a boolean array: is each prediction (in the given order) a TP at this IoU threshold?"""
    order = np.argsort(-scores, kind="stable")
    tp = np.zeros(len(pred), bool)
    if len(gt) == 0 or len(pred) == 0:
        return tp
    iou = box_iou(pred, gt)
    taken = np.zeros(len(gt), bool)
    for i in order:
        cand = np.where(~taken, iou[i], -1)
        j = int(np.argmax(cand))
        if cand[j] >= thr:
            tp[i] = True
            taken[j] = True
    return tp


def average_precision(tp_sorted: np.ndarray, n_gt: int) -> float:
    if n_gt == 0:
        return float("nan")
    if len(tp_sorted) == 0:
        return 0.0
    ctp = np.cumsum(tp_sorted)
    cfp = np.cumsum(~tp_sorted)
    recall = ctp / n_gt
    precision = ctp / (ctp + cfp)
    env = np.maximum.accumulate(precision[::-1])[::-1]  # precision envelope
    levels = np.linspace(0, 1, 101)
    idx = np.searchsorted(recall, levels, side="left")
    return float(np.mean([env[k] if k < len(env) else 0.0 for k in idx]))


def evaluate(gt: pd.DataFrame, pred: pd.DataFrame, classes: dict[int, str], score_threshold: float = 0.5) -> dict:
    """gt: image, cls, x1,y1,x2,y2.  pred: image, cls, x1,y1,x2,y2, score."""
    res = {"per_class": {}, "iou_thresholds": IOU_THRESHOLDS.tolist(), "score_threshold": score_threshold}
    images = sorted(set(gt.image) | set(pred.image))
    for c, name in classes.items():
        g_c, p_c = gt[gt.cls == c], pred[pred.cls == c]
        n_gt = len(g_c)
        g_by = {k: v[["x1", "y1", "x2", "y2"]].to_numpy(float) for k, v in g_c.groupby("image")}
        p_by = {k: v for k, v in p_c.groupby("image")}
        aps = []
        op = {}
        for thr in IOU_THRESHOLDS:
            all_scores, all_tp = [], []
            for im in images:
                g = g_by.get(im, np.zeros((0, 4)))
                p = p_by.get(im)
                if p is None:
                    continue
                s = p.score.to_numpy(float)
                all_tp.append(match_image(g, p[["x1", "y1", "x2", "y2"]].to_numpy(float), s, thr))
                all_scores.append(s)
            if all_scores:
                s = np.concatenate(all_scores)
                t = np.concatenate(all_tp)
                o = np.argsort(-s, kind="stable")
                aps.append(average_precision(t[o], n_gt))
                if thr == 0.5:
                    keep = s >= score_threshold
                    tpk = int(t[keep].sum())
                    op = {"tp": tpk, "fp": int(keep.sum() - tpk), "fn": n_gt - tpk,
                          "precision": tpk / keep.sum() if keep.sum() else float("nan"),
                          "recall": tpk / n_gt if n_gt else float("nan")}
            else:
                aps.append(0.0 if n_gt else float("nan"))
                if thr == 0.5:
                    op = {"tp": 0, "fp": 0, "fn": n_gt, "precision": float("nan"), "recall": 0.0 if n_gt else float("nan")}
        res["per_class"][name] = {"n_gt": n_gt, "n_pred": int(len(p_c)), "AP50": aps[0],
                                  "AP50_95": float(np.nanmean(aps)) if n_gt else float("nan"), **op}
    pcs = res["per_class"].values()
    res["mAP50"] = float(np.nanmean([v["AP50"] for v in pcs]))
    res["mAP50_95"] = float(np.nanmean([v["AP50_95"] for v in pcs]))
    res["classes_excluded_no_gt"] = [k for k, v in res["per_class"].items() if v["n_gt"] == 0]
    return res
