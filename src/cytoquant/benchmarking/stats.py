"""Aggregation and image-level bootstrap confidence intervals.

Why bootstrap over images? Nuclei in the same image share imaging conditions, so they are not
independent samples. Resampling whole images (with replacement) respects that: the interval tells
us how much the result would vary if we had drawn a different set of images.
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from .metrics import counting_summary


def micro_detection(df: pd.DataFrame) -> dict:
    """Pool TP/FP/FN over all images, then compute ratios (each object counts equally)."""
    tp, fp, fn = df.tp.sum(), df.fp.sum(), df.fn.sum()
    nan = float("nan")
    return {
        "precision": tp / (tp + fp) if tp + fp else nan,
        "recall": tp / (tp + fn) if tp + fn else nan,
        "f1": 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else nan,
    }


def summarize(df: pd.DataFrame) -> dict:
    s = {
        "n_images": int(len(df)),
        "n_gt_objects": int(df.gt_count.sum()),
        "n_pred_objects": int(df.pred_count.sum()),
        "tp": int(df.tp.sum()), "fp": int(df.fp.sum()), "fn": int(df.fn.sum()),
    }
    s.update(micro_detection(df))
    s["mean_matched_iou_object_weighted"] = float((df.mean_matched_iou * df.tp).sum() / max(df.tp.sum(), 1))
    for col in ["fg_dice", "fg_iou", "fg_precision", "fg_recall", "f1"]:
        s[f"{col}_image_mean"] = float(df[col].mean())  # NaN images skipped; counted below
        s[f"{col}_n_defined_images"] = int(df[col].notna().sum())
    f1_cols = [c for c in df.columns if c.startswith("tp@")]
    aps = []
    for c in f1_cols:
        tp = df[c].sum()
        aps.append(2 * tp / (2 * tp + (df.pred_count.sum() - tp) + (df.gt_count.sum() - tp)))
    s["f1_mean_over_iou_0.50_0.95"] = float(np.mean(aps))
    s["n_split_gt"] = int(df.n_split_gt.sum())
    s["n_merge_pred"] = int(df.n_merge_pred.sum())
    s["n_gt_in_merges"] = int(df.n_gt_in_merges.sum())
    s.update(counting_summary(df.gt_count.values, df.pred_count.values))
    return s


def bootstrap_ci(df: pd.DataFrame, stat: Callable[[pd.DataFrame], float], n_boot: int = 2000,
                 seed: int = 0, alpha: float = 0.05) -> tuple[float, float]:
    """Percentile bootstrap CI, resampling images with replacement."""
    rng = np.random.default_rng(seed)
    n = len(df)
    vals = np.empty(n_boot)
    for b in range(n_boot):
        vals[b] = stat(df.iloc[rng.integers(0, n, n)])
    lo, hi = np.nanpercentile(vals, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(lo), float(hi)


CI_STATS: dict[str, Callable[[pd.DataFrame], float]] = {
    "precision": lambda d: micro_detection(d)["precision"],
    "recall": lambda d: micro_detection(d)["recall"],
    "f1": lambda d: micro_detection(d)["f1"],
    "fg_dice_image_mean": lambda d: d.fg_dice.mean(),
    "count_mae": lambda d: (d.pred_count - d.gt_count).abs().mean(),
    "count_bias": lambda d: (d.pred_count - d.gt_count).mean(),
}


def summarize_with_ci(df: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> dict:
    s = summarize(df)
    s["ci95"] = {k: bootstrap_ci(df, f, n_boot, seed) for k, f in CI_STATS.items()}
    s["ci_method"] = f"percentile bootstrap over images, n_boot={n_boot}, seed={seed}"
    return s
