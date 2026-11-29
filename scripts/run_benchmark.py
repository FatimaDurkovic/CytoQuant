"""Run one algorithm on one BBBC039 split and save fully documented results.

Examples:
    python scripts/run_benchmark.py --config configs/algorithm_a.yaml --split validation
    python scripts/run_benchmark.py --config configs/frozen/<name>.yaml --split test --final-test

Output: results/<run_id>/ containing
    config.yaml        exact configuration used (+ SHA-256 hash in summary.json)
    per_image.csv      every metric for every image (primary and sensitivity analyses)
    summary.json       aggregate metrics, 95% bootstrap CIs, sample sizes, timing
    environment.json   software versions, hardware, git commit
    predictions/       label images (.npz, git-ignored) for later failure analysis
and one appended row in EXPERIMENT_LOG.csv.

Test-split guard: the held-out test split only runs with --final-test AND a config stored in
configs/frozen/. This protects the project from accidentally tuning on test data.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib
import json
import shutil
import sys
import time
import tracemalloc
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cytoquant.benchmarking.environment import snapshot  # noqa: E402
from cytoquant.benchmarking.metrics import evaluate_image  # noqa: E402
from cytoquant.benchmarking.stats import summarize_with_ci  # noqa: E402
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, load_mask, read_split  # noqa: E402

ALGORITHMS = {
    "A": "cytoquant.segmentation.algorithm_a",
    "B": "cytoquant.segmentation.algorithm_b",
    "C": "cytoquant.segmentation.algorithm_c",
}
SENSITIVITY_MIN_AREA = 30  # pre-registered 2026-11-28 (see DATASET_AUDIT.md)
DATA_ROOT = ROOT / "datasets" / "extracted" / "BBBC039"
DATASET_VERSION = "BBBC039v1 (images.zip sha256 6f30a5d4)"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--split", required=True, choices=["training", "validation", "test"])
    ap.add_argument("--final-test", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--note", default="")
    args = ap.parse_args()

    cfg_path = Path(args.config).resolve()
    if args.split == "test":
        if not args.final_test or cfg_path.parent != (ROOT / "configs" / "frozen").resolve():
            sys.exit("REFUSED: test split requires --final-test and a config in configs/frozen/.")
    cfg_text = cfg_path.read_text()
    cfg = yaml.safe_load(cfg_text)
    cfg_hash = hashlib.sha256(cfg_text.encode()).hexdigest()
    external = cfg.get("external_predictions")
    if external:
        # Algorithm D (external reference model): predictions + timings were produced by a separate
        # script/environment; here they are scored with exactly the same metrics code.
        class _Ext:
            NAME = cfg["name"]
            VERSION = cfg["version"]
        algo = _Ext
        ext_dir = ROOT / external
        ext_times = pd.read_csv(ext_dir / "timing.csv").set_index("stem").algo_time_s
    else:
        algo = importlib.import_module(ALGORITHMS[cfg["algorithm"]])
    np.random.seed(args.seed)

    run_id = f"{datetime.now():%Y%m%d-%H%M%S}_{algo.NAME}_{args.split}_{cfg_hash[:8]}"
    out = ROOT / "results" / run_id
    (out / "predictions").mkdir(parents=True)
    shutil.copy(cfg_path, out / "config.yaml")

    paths = BBBC039Paths(DATA_ROOT)
    stems = read_split(paths, args.split)

    # warm-up: one untimed call so one-off costs (imports, caches) don't distort timing
    if not external:
        algo.segment(load_image(paths, stems[0]), cfg.get("params"))

    rows = []
    t_total0 = time.perf_counter()
    tracemalloc.start()
    for st in stems:
        t0 = time.perf_counter()
        img = load_image(paths, st)
        gt = load_mask(paths, st)
        t1 = time.perf_counter()
        if external:
            pred = np.load(ext_dir / f"{st}.npz")["labels"]
            t2 = t1 + float(ext_times[st])
        else:
            pred = algo.segment(img, cfg.get("params"))
            t2 = time.perf_counter()
        np.savez_compressed(out / "predictions" / f"{st}.npz", labels=pred)
        prim = evaluate_image(gt, pred)
        sens = evaluate_image(gt, pred, gt_min_area=SENSITIVITY_MIN_AREA)
        row = {"stem": st, "algo_time_s": t2 - t1, "workflow_time_s": time.perf_counter() - t0}
        row.update(prim)
        row.update({f"sens_{k}": v for k, v in sens.items()})
        rows.append(row)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    total = time.perf_counter() - t_total0

    df = pd.DataFrame(rows)
    df.to_csv(out / "per_image.csv", index=False)
    sens_df = df[[c for c in df.columns if c.startswith("sens_")]].rename(columns=lambda c: c[5:])
    summary = {
        "run_id": run_id,
        "dataset": DATASET_VERSION,
        "split": args.split,
        "algorithm": algo.NAME,
        "algorithm_version": algo.VERSION,
        "config_file": cfg_path.relative_to(ROOT).as_posix(),
        "config_sha256": cfg_hash,
        "params": cfg.get("params"),
        "seed": args.seed,
        "matching": "one-to-one Hungarian on IoU, TP if IoU >= 0.5",
        "primary": summarize_with_ci(df, args.n_boot, args.seed),
        "sensitivity_gt_min_area_30px": summarize_with_ci(sens_df, args.n_boot, args.seed),
        "timing": {
            "warmup": "external: see model script" if external else "1 untimed call on first image",
            "algo_s_per_image_mean": float(df.algo_time_s.mean()),
            "algo_s_per_image_median": float(df.algo_time_s.median()),
            "workflow_s_per_image_mean": float(df.workflow_time_s.mean()),
            "total_batch_s_incl_metrics": total,
            "images_per_s_algo_only": float(1 / df.algo_time_s.mean()),
            "peak_python_memory_mb_tracemalloc": peak / 1e6,
            "note": "single run; repeated-run timing benchmark is a Phase 3 task",
        },
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    (out / "environment.json").write_text(json.dumps(snapshot(ROOT), indent=2))

    p = summary["primary"]
    log_row = {
        "experiment_id": run_id, "date": f"{datetime.now():%Y-%m-%d}", "dataset_version": DATASET_VERSION,
        "split": args.split, "algorithm": algo.NAME, "algorithm_version": algo.VERSION,
        "config_file": summary["config_file"], "config_hash": cfg_hash[:12],
        "parameters": json.dumps(cfg.get("params")), "random_seed": args.seed,
        "n_images": p["n_images"], "n_gt_objects": p["n_gt_objects"],
        "precision": round(p["precision"], 4), "recall": round(p["recall"], 4),
        "f1_iou50": round(p["f1"], 4), "mean_matched_iou": round(p["mean_matched_iou_object_weighted"], 4),
        "dice_foreground": round(p["fg_dice_image_mean"], 4), "count_mae": round(p["count_mae"], 2),
        "count_bias": round(p["count_bias"], 2),
        "runtime_s_per_image": round(summary["timing"]["algo_s_per_image_mean"], 4),
        "hardware": "Ryzen5-7520U CPU", "observations": args.note, "results_path": f"results/{run_id}",
    }
    log = ROOT / "EXPERIMENT_LOG.csv"
    with log.open(newline="", encoding="utf-8") as f:
        header = next(csv.reader(f))
    with log.open("a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=header).writerow(log_row)

    print(f"run_id: {run_id}")
    print(json.dumps({k: p[k] for k in ["n_images", "n_gt_objects", "n_pred_objects", "tp", "fp", "fn",
                                        "precision", "recall", "f1", "fg_dice_image_mean",
                                        "f1_mean_over_iou_0.50_0.95", "n_split_gt", "n_merge_pred",
                                        "count_mae", "count_bias", "count_mape_pct", "ci95"]}, indent=1))
    s = summary["sensitivity_gt_min_area_30px"]
    print("sensitivity:", {k: round(s[k], 4) for k in ["precision", "recall", "f1", "count_mae", "count_bias"]})
    print("timing:", {k: round(v, 4) for k, v in summary["timing"].items() if isinstance(v, float)})


if __name__ == "__main__":
    main()
