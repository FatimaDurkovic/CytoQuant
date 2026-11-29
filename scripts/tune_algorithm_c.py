"""Seeded random search for Algorithm C parameters on the TRAINING split only.

Pre-specified (2026-11-28, before running): objective = micro-averaged F1 at IoU >= 0.5 against the
unmodified (primary) ground truth; 60 random trials + B's defaults as trial 0; seed 0.
Ties broken by higher mean F1 over IoU 0.50-0.95.

Usage: python scripts/tune_algorithm_c.py [--trials 60] [--seed 0] [--workers 4]
Writes results/tuning_C_<timestamp>/trials.csv, best.json and configs/algorithm_c.yaml.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cytoquant.benchmarking.metrics import IOU_THRESHOLDS, evaluate_image  # noqa: E402
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, load_mask, read_split  # noqa: E402
from cytoquant.segmentation import algorithm_b, algorithm_c  # noqa: E402

DATA: list = []


def _init():
    P = BBBC039Paths(ROOT / "datasets" / "extracted" / "BBBC039")
    for st in read_split(P, "training"):
        DATA.append((load_image(P, st), load_mask(P, st).astype(np.uint16)))  # uint16 halves memory


def _evaluate(args):
    trial, params = args
    t0 = time.perf_counter()
    tp = fp = fn = 0
    tps = np.zeros(len(IOU_THRESHOLDS))
    n_gt = n_pred = 0
    abs_err = []
    for img, gt in DATA:
        r = evaluate_image(gt, algorithm_c.segment(img, params))
        tp, fp, fn = tp + r["tp"], fp + r["fp"], fn + r["fn"]
        n_gt, n_pred = n_gt + r["gt_count"], n_pred + r["pred_count"]
        tps += [r[f"tp@{t:.2f}"] for t in IOU_THRESHOLDS]
        abs_err.append(abs(r["count_error"]))
    f1s = 2 * tps / (2 * tps + (n_pred - tps) + (n_gt - tps))
    return {"trial": trial, **{f"p_{k}": v for k, v in params.items()},
            "f1": 2 * tp / (2 * tp + fp + fn), "precision": tp / max(tp + fp, 1), "recall": tp / max(tp + fn, 1),
            "f1_mean_iou_50_95": float(f1s.mean()), "count_mae": float(np.mean(abs_err)),
            "seconds": time.perf_counter() - t0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=60)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--resume", default=None, help="existing results/tuning_C_* dir; finished trials are kept")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    space = algorithm_c.SEARCH_SPACE
    trials = [(0, {k: algorithm_b.DEFAULT_CONFIG.get(k, v[0]) for k, v in space.items()})]
    for i in range(1, a.trials + 1):
        trials.append((i, {k: rng.choice(v) for k, v in space.items()}))
    # Trials are generated from the seed BEFORE resuming, so trial k is always the same configuration
    # and a resumed search is identical to an uninterrupted one.
    if a.resume:
        out = Path(a.resume).resolve()
        rows = pd.read_csv(out / "trials.csv").to_dict("records")
        done = {int(r["trial"]) for r in rows}
        for r in rows:  # sanity check: saved parameters must equal the regenerated ones
            regen = dict(trials)[int(r["trial"])]
            assert all(str(r[f"p_{k}"]) == str(v) for k, v in regen.items()), f"trial {r['trial']} mismatch"
        trials = [tr for tr in trials if tr[0] not in done]
        print(f"resuming: {len(done)} done, {len(trials)} remaining", flush=True)
    else:
        out = ROOT / "results" / f"tuning_C_{datetime.now():%Y%m%d-%H%M%S}"
        out.mkdir(parents=True)
        rows = []
    with Pool(a.workers, initializer=_init) as pool:
        for r in pool.imap_unordered(_evaluate, trials):
            rows.append(r)
            print(f"trial {r['trial']:3d}  F1 {r['f1']:.4f}  P {r['precision']:.3f}  R {r['recall']:.3f}  "
                  f"MAE {r['count_mae']:.1f}  {r['seconds']:.0f}s", flush=True)
            pd.DataFrame(rows).sort_values("trial").to_csv(out / "trials.csv", index=False)
    df = pd.DataFrame(rows).sort_values(["f1", "f1_mean_iou_50_95"], ascending=False)
    best = df.iloc[0]
    params = {k[2:]: (v.item() if hasattr(v, "item") else v) for k, v in best.items() if k.startswith("p_")}
    info = {"objective": "micro F1 @ IoU 0.5, training split, primary GT", "seed": a.seed,
            "n_trials": len(df), "best_trial": int(best.trial), "best_f1_training": float(best.f1),
            "trial0_B_defaults_f1_training": float(df[df.trial == 0].f1.iloc[0]), "params": params}
    (out / "best.json").write_text(json.dumps(info, indent=2))
    cfg = (f"# Algorithm C: parameters selected by scripts/tune_algorithm_c.py on the TRAINING split\n"
           f"# tuning run: {out.relative_to(ROOT).as_posix()} (best trial {int(best.trial)} of {len(df)}, "
           f"training F1 {best.f1:.4f})\n")
    cfg += yaml.safe_dump({"algorithm": "C", "params": params}, sort_keys=False)
    (ROOT / "configs" / "algorithm_c.yaml").write_text(cfg)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
