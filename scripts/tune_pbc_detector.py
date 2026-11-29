"""Seeded random search for the classical TXL-PBC detector on the TRAIN split.

Pre-specified (2026-11-28): objective = mAP@0.5 over the 3 classes; a fixed random subset of 300
training images (seed 0) to keep each trial affordable on a laptop CPU; 30 random trials + the
default config as trial 0. Validation (val split) is used afterwards to check the selected config;
the test split is run once with the frozen config (scripts/run_pbc_detection.py).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cytoquant.detection import classical_pbc as D  # noqa: E402
from cytoquant.detection import txlpbc as T  # noqa: E402
from cytoquant.detection.metrics import evaluate  # noqa: E402

DATA_ROOT = ROOT / "datasets" / "extracted" / "TXL-PBC_repo" / "TXL-PBC"
SPACE = {
    "purple_thr": [0.02, 0.04, 0.06, 0.08, 0.10, 0.14],
    "purple_dark": [0.7, 0.8, 0.85, 0.9],
    "wbc_area_r2": [0.5, 1.0, 1.5, 2.0, 3.0],
    "plt_min_r2": [0.01, 0.02, 0.05, 0.1],
    "wbc_expand": [1.0, 1.25, 1.5, 1.75, 2.0],
    "plt_expand": [1.0, 1.2, 1.5],
    "rbc_min_dist": [0.6, 0.8, 1.0, 1.2, 1.5],
    "rbc_min_area_r2": [0.3, 0.5, 0.8, 1.2],
    "rbc_max_area_r2": [3.0, 5.0, 8.0, 12.0],
    "purple_dilate_r": [0.0, 0.15, 0.3, 0.5],
}
DATA: list = []


def _init(stems):
    for s in stems:
        im = T.load_rgb(DATA_ROOT, "train", s)
        DATA.append((s, im, T.load_boxes(DATA_ROOT, "train", s, im.shape[:2])))


def _trial(args):
    k, params = args
    G, P = [], []
    for s, im, g in DATA:
        d = D.detect(im, params)
        d["image"] = s
        G.append(g)
        P.append(d)
    r = evaluate(pd.concat(G), pd.concat(P), T.CLASSES)
    return {"trial": k, **{f"p_{a}": b for a, b in params.items()}, "mAP50": r["mAP50"], "mAP50_95": r["mAP50_95"],
            **{f"AP50_{c}": v["AP50"] for c, v in r["per_class"].items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=30)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--resume", default=None, help="existing results/tuning_pbc_* dir")
    a = ap.parse_args()
    rng = random.Random(0)
    stems = T.list_images(DATA_ROOT, "train")
    subset = sorted(rng.sample(stems, 300))
    trials = [(0, dict(D.DEFAULT_CONFIG))] + [(i, {k: rng.choice(v) for k, v in SPACE.items()}) for i in range(1, a.trials + 1)]
    # trials and subset are generated from the seed first, so resuming reproduces them exactly
    if a.resume:
        out = Path(a.resume).resolve()
        assert json.loads((out / "subset.json").read_text()) == subset, "subset mismatch"
        rows = pd.read_csv(out / "trials.csv").to_dict("records")
        done = {int(r["trial"]) for r in rows}
        for r in rows:
            regen = dict(trials)[int(r["trial"])]
            assert all(str(r[f"p_{k}"]) == str(v) for k, v in regen.items()), f"trial {r['trial']} mismatch"
        trials = [tr for tr in trials if tr[0] not in done]
        print(f"resuming: {len(done)} done, {len(trials)} remaining", flush=True)
    else:
        out = ROOT / "results" / f"tuning_pbc_{datetime.now():%Y%m%d-%H%M%S}"
        out.mkdir(parents=True)
        (out / "subset.json").write_text(json.dumps(subset))
        rows = []
    with Pool(a.workers, initializer=_init, initargs=(subset,)) as pool:
        for r in pool.imap_unordered(_trial, trials):
            rows.append(r)
            print(f"trial {r['trial']:3d} mAP50 {r['mAP50']:.4f} (WBC {r['AP50_WBC']:.3f} RBC {r['AP50_RBC']:.3f} "
                  f"PLT {r['AP50_Platelet']:.3f})", flush=True)
            pd.DataFrame(rows).sort_values("trial").to_csv(out / "trials.csv", index=False)
    best = pd.DataFrame(rows).sort_values(["mAP50", "mAP50_95"], ascending=False).iloc[0]
    params = {k[2:]: (v.item() if hasattr(v, "item") else v) for k, v in best.items() if k.startswith("p_")}
    (ROOT / "configs" / "pbc_detector.yaml").write_text(
        f"# Classical TXL-PBC detector, selected on 300 train images ({out.relative_to(ROOT).as_posix()}, "
        f"trial {int(best.trial)}, train mAP50 {best.mAP50:.4f})\n" + yaml.safe_dump({"params": params}, sort_keys=False))
    print(json.dumps({"best_trial": int(best.trial), "train_mAP50": float(best.mAP50), "params": params}, indent=1))


if __name__ == "__main__":
    main()
