"""Leave-one-component-out ablation of Algorithm C on the VALIDATION split.

Starting from the tuned configuration (configs/algorithm_c.yaml), each component that is switched
ON is switched OFF in turn, with everything else unchanged. If removing a component lowers F1, it
was contributing. Components already off in the tuned config are reported as "not used".
Paired bootstrap CIs (images resampled, 2000x, seed 0) for the F1 and MAE change.

Usage: python scripts/run_ablation.py [--split validation] [--workers 4]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cytoquant.benchmarking.metrics import evaluate_image  # noqa: E402
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, load_mask, read_split  # noqa: E402
from cytoquant.segmentation import algorithm_c  # noqa: E402

# component name -> (parameter overrides that switch it OFF, test whether it is ON)
COMPONENTS = {
    "illumination correction": ({"illum_sigma": 0}, lambda p: p.get("illum_sigma", 0) > 0),
    "top-hat background subtraction": ({"tophat_radius": 0}, lambda p: p.get("tophat_radius", 0) > 0),
    "median filter": ({"median_size": 0}, lambda p: p.get("median_size", 0) > 1),
    "Gaussian smoothing": ({"sigma": 0.0}, lambda p: p.get("sigma", 0) > 0),
    "CLAHE": ({"clahe": False}, lambda p: bool(p.get("clahe", False))),
    "percentile clipping before threshold": ({"clip_percentile": 100.0}, lambda p: p.get("clip_percentile", 100) < 100),
    "noise floor on threshold": ({"noise_k": 0.0}, lambda p: p.get("noise_k", 0) > 0),
    "alternative threshold rule (-> Otsu)": ({"threshold": "otsu"}, lambda p: p.get("threshold", "otsu") != "otsu"),
    "watershed separation": ({"watershed": False}, lambda p: p.get("watershed", True)),
    "intensity-weighted markers (-> distance)": ({"marker_source": "distance"}, lambda p: p.get("marker_source") == "combined"),
    "distance-map smoothing": ({"dist_sigma": 0.0}, lambda p: p.get("dist_sigma", 0) > 0),
    "watershed compactness": ({"compactness": 0.0}, lambda p: p.get("compactness", 0) > 0),
    "minimum size filter": ({"min_size": 0}, lambda p: p.get("min_size", 0) > 0),
    "maximum size filter": ({"max_size": 0}, lambda p: p.get("max_size", 0) > 0),
    "solidity filter": ({"min_solidity": 0.0}, lambda p: p.get("min_solidity", 0) > 0),
}
DATA: list = []
SPLIT = "validation"


def _init(split):
    P = BBBC039Paths(ROOT / "datasets" / "extracted" / "BBBC039")
    for st in read_split(P, split):
        DATA.append((st, load_image(P, st), load_mask(P, st)))


def _run(args):
    name, params = args
    rows = []
    for st, img, gt in DATA:
        r = evaluate_image(gt, algorithm_c.segment(img, params))
        rows.append({"variant": name, "stem": st, "tp": r["tp"], "fp": r["fp"], "fn": r["fn"],
                     "abs_count_error": abs(r["count_error"]), "n_merge_pred": r["n_merge_pred"],
                     "n_split_gt": r["n_split_gt"]})
    return rows


def f1(d):
    return 2 * d.tp.sum() / (2 * d.tp.sum() + d.fp.sum() + d.fn.sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="validation", choices=["training", "validation"])
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "configs" / "algorithm_c.yaml").read_text())
    full = {**algorithm_c.DEFAULT_CONFIG, **cfg["params"]}
    variants = [("full (tuned C)", full)]
    not_used = []
    for comp, (off, is_on) in COMPONENTS.items():
        if is_on(full):
            variants.append((f"without {comp}", {**full, **off}))
        else:
            not_used.append(comp)
    with Pool(a.workers, initializer=_init, initargs=(a.split,)) as pool:
        rows = [r for chunk in pool.imap_unordered(_run, variants) for r in chunk]
    df = pd.DataFrame(rows)
    base = df[df.variant == "full (tuned C)"].set_index("stem").sort_index()
    rng = np.random.default_rng(0)
    idx = [rng.integers(0, len(base), len(base)) for _ in range(2000)]
    out_rows = []
    for v, d in df.groupby("variant"):
        d = d.set_index("stem").sort_index()
        df1 = [f1(d.iloc[k]) - f1(base.iloc[k]) for k in idx]
        dmae = [d.abs_count_error.iloc[k].mean() - base.abs_count_error.iloc[k].mean() for k in idx]
        out_rows.append({"variant": v, "f1": f1(d), "delta_f1_vs_full": f1(d) - f1(base),
                         "delta_f1_ci95": [float(x) for x in np.percentile(df1, [2.5, 97.5])],
                         "count_mae": d.abs_count_error.mean(),
                         "delta_mae_vs_full": d.abs_count_error.mean() - base.abs_count_error.mean(),
                         "delta_mae_ci95": [float(x) for x in np.percentile(dmae, [2.5, 97.5])],
                         "merges": int(d.n_merge_pred.sum()), "splits": int(d.n_split_gt.sum())})
    res = pd.DataFrame(out_rows).sort_values("delta_f1_vs_full")
    out = ROOT / "results" / f"ablation_C_{a.split}_{datetime.now():%Y%m%d-%H%M%S}"
    out.mkdir(parents=True)
    res.to_csv(out / "ablation.csv", index=False)
    df.to_csv(out / "per_image.csv", index=False)
    (out / "meta.json").write_text(json.dumps({"split": a.split, "n_images": len(base),
                                               "config": cfg, "components_not_used_by_tuned_C": not_used,
                                               "ci": "paired percentile bootstrap over images, 2000x, seed 0"}, indent=2))
    pd.set_option("display.width", 200)
    print(res.to_string(index=False))
    print("not used by tuned C:", not_used)
    print(out)


if __name__ == "__main__":
    main()
