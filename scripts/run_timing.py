"""Controlled timing benchmark for frozen algorithms (CPU, single process).

Protocol (identical for every algorithm):
  * same 50 validation images, preloaded into memory (disk I/O excluded from "algorithm" time)
  * 1 warm-up call (untimed), then R repeated passes over all images (default R = 5)
  * per image: median over repeats; reported: mean / median s per image, total batch time, images/s
  * "workflow" time = load from disk + segment + per-object morphology, measured in a separate pass
  * peak memory: tracemalloc peak of Python allocations during one pass (NumPy buffers included)
  * background CPU load sampled before and after, so a busy machine is visible in the results
Accuracy is NOT computed here (pure compute benchmark), so using validation images leaks nothing.

Usage: python scripts/run_timing.py --configs configs/frozen/A.yaml configs/frozen/B.yaml configs/frozen/C.yaml
"""
from __future__ import annotations

import argparse
import importlib
import json
import platform
import sys
import time
import tracemalloc
from datetime import datetime
from pathlib import Path

import numpy as np
import psutil
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cytoquant.benchmarking.environment import snapshot  # noqa: E402
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, read_split  # noqa: E402
from cytoquant.morphology.features import object_features  # noqa: E402

ALGOS = {"A": "cytoquant.segmentation.algorithm_a", "B": "cytoquant.segmentation.algorithm_b",
         "C": "cytoquant.segmentation.algorithm_c"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", nargs="+", required=True)
    ap.add_argument("--repeats", type=int, default=5)
    a = ap.parse_args()
    P = BBBC039Paths(ROOT / "datasets" / "extracted" / "BBBC039")
    stems = read_split(P, "validation")
    images = [load_image(P, s) for s in stems]
    load_before = psutil.cpu_percent(interval=2.0)
    res = {}
    for c in a.configs:
        cfg = yaml.safe_load(Path(c).read_text())
        algo = importlib.import_module(ALGOS[cfg["algorithm"]])
        params = cfg.get("params")
        algo.segment(images[0], params)  # warm-up
        times = np.zeros((a.repeats, len(images)))
        for r in range(a.repeats):
            for i, img in enumerate(images):
                t0 = time.perf_counter()
                algo.segment(img, params)
                times[r, i] = time.perf_counter() - t0
        per_img = np.median(times, axis=0)
        tracemalloc.start()
        for img in images:
            algo.segment(img, params)
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        t0 = time.perf_counter()
        for s in stems:
            img = load_image(P, s)
            object_features(algo.segment(img, params), img)
        workflow = time.perf_counter() - t0
        res[algo.NAME] = {
            "algo_s_per_image_mean": float(per_img.mean()),
            "algo_s_per_image_median": float(np.median(per_img)),
            "algo_s_per_image_p95": float(np.percentile(per_img, 95)),
            "batch_total_s_median_pass": float(np.median(times.sum(axis=1))),
            "images_per_s": float(len(images) / np.median(times.sum(axis=1))),
            "repeat_to_repeat_cv_pct": float(times.sum(axis=1).std() / times.sum(axis=1).mean() * 100),
            "workflow_s_per_image": workflow / len(stems),
            "peak_traced_memory_mb": peak / 1e6,
        }
        print(algo.NAME, json.dumps(res[algo.NAME]), flush=True)
    load_after = psutil.cpu_percent(interval=2.0)
    out = ROOT / "results" / f"timing_{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps({
        "protocol": (f"CPU single process; {len(images)} validation images preloaded; 1 warm-up; {a.repeats} repeats, "
                     "per-image median; workflow = disk load + segmentation + morphology. GPU: none available "
                     "(integrated AMD GPU, no CUDA), so CPU-vs-GPU comparison was not possible."),
        "cpu_load_pct_before": load_before, "cpu_load_pct_after": load_after,
        "machine": platform.processor(), "environment": snapshot(ROOT), "configs": a.configs,
        "algorithms": res}, indent=2))
    print(out)


if __name__ == "__main__":
    main()
