"""Compare a baseline run with an improved run on the SAME images (paired comparison).

Usage: python scripts/compare_runs.py results/<baseline_run> results/<improved_run> [--name label]

Definitions (higher-is-better metrics such as F1):
    absolute difference          = improved - baseline (percentage points when shown x100)
    relative improvement (%)     = (improved - baseline) / baseline x 100
Error metrics (lower is better, e.g. count MAE):
    relative error reduction (%) = (baseline - improved) / baseline x 100
Time:
    time reduction (%)           = (baseline time - improved time) / baseline time x 100
    throughput change (%)        = (improved img/s - baseline img/s) / baseline img/s x 100
A zero baseline denominator gives "undefined", never an invented number.

CI: paired percentile bootstrap over images (the same resampled images for both runs), 2000 resamples,
seed 0, for the absolute difference.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

N_BOOT, SEED = 2000, 0


def micro_f1(d):
    return 2 * d.tp.sum() / (2 * d.tp.sum() + d.fp.sum() + d.fn.sum())


def micro_p(d):
    s = d.tp.sum() + d.fp.sum()
    return d.tp.sum() / s if s else np.nan


def micro_r(d):
    return d.tp.sum() / (d.tp.sum() + d.fn.sum())


def f1_sweep(d):
    cols = [c for c in d.columns if c.startswith("tp@")]
    vals = []
    for c in cols:
        tp = d[c].sum()
        vals.append(2 * tp / (2 * tp + (d.pred_count.sum() - tp) + (d.gt_count.sum() - tp)))
    return float(np.mean(vals))


def mape(d):
    nz = d.gt_count > 0
    return float(((d.pred_count - d.gt_count).abs()[nz] / d.gt_count[nz]).mean() * 100)


METRICS = [  # name, function, higher_is_better, kind
    ("Precision (micro, IoU>=0.5)", micro_p, True, "score"),
    ("Recall (micro, IoU>=0.5)", micro_r, True, "score"),
    ("F1 (micro, IoU>=0.5)", micro_f1, True, "score"),
    ("F1 mean over IoU 0.50-0.95", f1_sweep, True, "score"),
    ("Foreground Dice (image mean)", lambda d: d.fg_dice.mean(), True, "score"),
    ("Count MAE (nuclei/image)", lambda d: (d.pred_count - d.gt_count).abs().mean(), False, "error"),
    ("Count RMSE", lambda d: float(np.sqrt(((d.pred_count - d.gt_count) ** 2).mean())), False, "error"),
    ("|Count bias|", lambda d: abs((d.pred_count - d.gt_count).mean()), False, "error"),
    ("Count MAPE % (GT>0 images)", mape, False, "error"),
    ("Merged predictions (total)", lambda d: d.n_merge_pred.sum(), False, "error"),
    ("Split GT nuclei (total)", lambda d: d.n_split_gt.sum(), False, "error"),
    ("Algorithm time (s/image, mean)", lambda d: d.algo_time_s.mean(), False, "time"),
]


def rel(base, imp, higher, kind):
    if base == 0 or not np.isfinite(base):
        return "undefined"
    if kind == "score" and higher:
        return (imp - base) / base * 100
    return (base - imp) / base * 100


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("baseline")
    ap.add_argument("improved")
    ap.add_argument("--name", default=None)
    ap.add_argument("--prefix", default="", help="use 'sens_' for the sensitivity analysis columns")
    a = ap.parse_args()
    rb, ri = Path(a.baseline), Path(a.improved)
    sb, si = (json.loads((r / "summary.json").read_text()) for r in (rb, ri))
    if sb["split"] != si["split"]:
        sys.exit("REFUSED: runs are on different splits")
    db, di = (pd.read_csv(r / "per_image.csv").set_index("stem").sort_index() for r in (rb, ri))
    if list(db.index) != list(di.index):
        sys.exit("REFUSED: runs do not cover identical images")
    if a.prefix:
        keep = ["algo_time_s"]
        db =db[[c for c in db.columns if c.startswith(a.prefix)] + keep].rename(columns=lambda c: c.replace(a.prefix, "", 1))
        di = di[[c for c in di.columns if c.startswith(a.prefix)] + keep].rename(columns=lambda c: c.replace(a.prefix, "", 1))
    rng = np.random.default_rng(SEED)
    n = len(db)
    idx = [rng.integers(0, n, n) for _ in range(N_BOOT)]
    rows = []
    for name, fn, higher, kind in METRICS:
        b, i = float(fn(db)), float(fn(di))
        diffs = np.array([fn(di.iloc[k]) - fn(db.iloc[k]) for k in idx], dtype=float)
        lo, hi = np.nanpercentile(diffs, [2.5, 97.5])
        r = rel(b, i, higher, kind)
        rows.append({
            "metric": name, "baseline": b, "improved": i, "absolute_difference": i - b,
            "diff_ci95_low": lo, "diff_ci95_high": hi,
            "relative_change_pct": r,
            "relative_definition": ("relative improvement" if kind == "score" else
                                    "relative error reduction" if kind == "error" else "time reduction"),
        })
    tb, ti = db.algo_time_s.mean(), di.algo_time_s.mean()
    rows.append({"metric": "Throughput (images/s, algorithm only)", "baseline": 1 / tb, "improved": 1 / ti,
                 "absolute_difference": 1 / ti - 1 / tb, "diff_ci95_low": np.nan, "diff_ci95_high": np.nan,
                 "relative_change_pct": (1 / ti - 1 / tb) / (1 / tb) * 100, "relative_definition": "throughput change"})
    df = pd.DataFrame(rows)
    name = a.name or f"{sb['algorithm']}_vs_{si['algorithm']}_{sb['split']}{'_' + a.prefix.strip('_') if a.prefix else ''}"
    out = ROOT / "results" / "comparisons" / name
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "comparison.csv", index=False)
    meta = {"baseline_run": sb["run_id"], "improved_run": si["run_id"], "split": sb["split"],
            "n_images": n, "n_gt_objects": int(db.gt_count.sum()),
            "analysis": "sensitivity (GT < 30 px ignored)" if a.prefix else "primary (unmodified GT)",
            "ci": f"paired percentile bootstrap over images, n={N_BOOT}, seed={SEED}",
            "timing_caveat": "single-run timings from the benchmark runner; see Phase 3 timing benchmark"}
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    fmt = lambda v: v if isinstance(v, str) else f"{v:.4g}"  # noqa: E731
    md = [f"# {name}\n", f"Baseline `{sb['run_id']}` vs improved `{si['run_id']}` — split **{sb['split']}**, "
          f"n = {n} images, {int(db.gt_count.sum())} GT nuclei, {meta['analysis']}.\n",
          "| Metric | Baseline | Improved | Abs. diff (95% CI) | Relative change | Definition |", "|---|---|---|---|---|---|"]
    for r in rows:
        ci = "" if not np.isfinite(r["diff_ci95_low"]) else f" ({r['diff_ci95_low']:.4g} to {r['diff_ci95_high']:.4g})"
        rc = r["relative_change_pct"] if isinstance(r["relative_change_pct"], str) else f"{r['relative_change_pct']:+.1f}%"
        md.append(f"| {r['metric']} | {fmt(r['baseline'])} | {fmt(r['improved'])} | {r['absolute_difference']:+.4g}{ci} | {rc} | {r['relative_definition']} |")
    (out / "comparison.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
