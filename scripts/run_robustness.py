"""Robustness experiment: frozen algorithms on perturbed VALIDATION images + density strata.

Kept separate from the unmodified benchmark. The validation split is used (not test) so the held-out
test set is touched only once, by the final frozen run.

Usage: python scripts/run_robustness.py --configs configs/frozen/A.yaml configs/frozen/B.yaml configs/frozen/C.yaml
Writes results/robustness_<timestamp>/{per_image.csv, summary.csv, density.csv, meta.json}
"""
from __future__ import annotations

import argparse
import importlib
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
from cytoquant.robustness.perturbations import LEVELS, perturb  # noqa: E402

ALGOS = {"A": "cytoquant.segmentation.algorithm_a", "B": "cytoquant.segmentation.algorithm_b",
         "C": "cytoquant.segmentation.algorithm_c"}
DATA: list = []
SEED = 0


def _init():
    P = BBBC039Paths(ROOT / "datasets" / "extracted" / "BBBC039")
    for st in read_split(P, "validation"):
        DATA.append((st, load_image(P, st), load_mask(P, st)))


def _job(args):
    cfg_path, kind, li, level = args
    cfg = yaml.safe_load(Path(cfg_path).read_text())
    algo = importlib.import_module(ALGOS[cfg["algorithm"]])
    rows = []
    for i, (st, img, gt) in enumerate(DATA):
        x = img if kind == "none" else perturb(img, kind, level, seed=SEED * 100000 + i)
        r = evaluate_image(gt, algo.segment(x, cfg.get("params")))
        rows.append({"algorithm": cfg["algorithm"], "perturbation": kind, "level_index": li, "level": level,
                     "stem": st, "gt_count": r["gt_count"], "pred_count": r["pred_count"],
                     "tp": r["tp"], "fp": r["fp"], "fn": r["fn"], "fg_dice": r["fg_dice"]})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", nargs="+", required=True)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    jobs = []
    for c in a.configs:
        jobs.append((c, "none", 0, 0.0))
        for kind, levels in LEVELS.items():
            for li, lv in enumerate(levels, 1):
                jobs.append((c, kind, li, lv))
    with Pool(a.workers, initializer=_init) as pool:
        rows = [r for chunk in pool.imap_unordered(_job, jobs) for r in chunk]
    df = pd.DataFrame(rows)
    out = ROOT / "results" / f"robustness_{datetime.now():%Y%m%d-%H%M%S}"
    out.mkdir(parents=True)
    df.to_csv(out / "per_image.csv", index=False)

    def agg(d):
        tp, fp, fn = d.tp.sum(), d.fp.sum(), d.fn.sum()
        return pd.Series({"f1": 2 * tp / (2 * tp + fp + fn), "precision": tp / max(tp + fp, 1),
                          "recall": tp / (tp + fn), "count_mae": (d.pred_count - d.gt_count).abs().mean(),
                          "n_images": len(d)})
    s = df.groupby(["algorithm", "perturbation", "level_index", "level"]).apply(agg).reset_index()
    clean = s[s.perturbation == "none"].set_index("algorithm").f1
    s["f1_drop_vs_clean"] = s.f1 - s.algorithm.map(clean)
    s.to_csv(out / "summary.csv", index=False)
    # density strata on the UNPERTURBED images: tertiles of GT count
    c = df[df.perturbation == "none"].copy()
    c["density_stratum"] = pd.qcut(c.gt_count, 3, labels=["low", "medium", "high"])
    dens = c.groupby(["algorithm", "density_stratum"], observed=True).apply(agg).reset_index()
    edges = pd.qcut(c[c.algorithm == c.algorithm.iloc[0]].gt_count, 3, retbins=True)[1].tolist()
    dens.to_csv(out / "density.csv", index=False)
    (out / "meta.json").write_text(json.dumps({
        "split": "validation", "configs": a.configs, "levels": LEVELS, "seed": SEED,
        "density_tertile_edges_gt_count": edges,
        "notes": "perturbations defined in src/cytoquant/robustness/perturbations.py; "
                 "synthetic, kept separate from the unmodified benchmark"}, indent=2))
    pd.set_option("display.width", 200)
    print(s.pivot_table(index=["perturbation", "level_index"], columns="algorithm", values="f1").round(3).to_string())
    print(dens.round(3).to_string(index=False))
    print(out)


if __name__ == "__main__":
    main()
