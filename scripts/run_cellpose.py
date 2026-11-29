"""Algorithm D — Cellpose (EXTERNAL pretrained model, not an original CytoQuant method).

Runs in the separate environment .venv-cellpose (see requirements-cellpose.txt):
    .venv-cellpose\\Scripts\\python.exe scripts/run_cellpose.py --split validation

Writes label images (.npz) and timing.csv to results/cellpose_raw/<split>/, which
scripts/run_benchmark.py then scores with the same metrics as A-C (config: configs/frozen/D.yaml).

Pre-specified settings (2026-11-28, before any Cellpose output was seen):
  model_type = "nuclei" (Cellpose 3 built-in), channels = [0, 0] (grayscale), CPU,
  diameter = median equivalent diameter of GT nuclei in the TRAINING split (computed below),
  all other settings = Cellpose defaults. No tuning on validation or test.
Input is the raw 16-bit image; Cellpose normalizes internally (1st-99th percentile).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from importlib.metadata import version
from pathlib import Path

import numpy as np
import tifffile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets" / "extracted" / "BBBC039"


def split_stems(split):
    return [Path(n.strip()).stem for n in (DATA / "metadata" / f"{split}.txt").read_text().splitlines() if n.strip()]


def training_median_diameter():
    import cv2  # Cellpose dependency; NOTE OpenCV returns BGR(A), so the RED channel is index 2
    from scipy import ndimage as ndi
    areas = []
    for st in split_stems("training"):
        m = cv2.imread(str(DATA / "masks" / f"{st}.png"), cv2.IMREAD_UNCHANGED)[..., 2]
        for v in np.unique(m)[1:]:
            lab, n = ndi.label(m == v)
            if n:
                areas.extend(np.bincount(lab.ravel())[1:].tolist())
    a = np.array(areas)
    return float(np.median(2 * np.sqrt(a / np.pi))), int(len(a))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["training", "validation", "test"])
    a = ap.parse_args()
    from cellpose import models
    diam, n_obj = training_median_diameter()
    model = models.Cellpose(gpu=False, model_type="nuclei")
    out = ROOT / "results" / "cellpose_raw" / a.split
    out.mkdir(parents=True, exist_ok=True)
    stems = split_stems(a.split)
    first = tifffile.imread(DATA / "images" / f"{stems[0]}.tif")
    model.eval(first, diameter=diam, channels=[0, 0])  # warm-up (untimed)
    rows = ["stem,algo_time_s,n_objects"]
    for st in stems:
        img = tifffile.imread(DATA / "images" / f"{st}.tif")
        t0 = time.perf_counter()
        masks, *_ = model.eval(img, diameter=diam, channels=[0, 0])
        dt = time.perf_counter() - t0
        np.savez_compressed(out / f"{st}.npz", labels=masks.astype(np.int32))
        rows.append(f"{st},{dt:.4f},{int(masks.max())}")
        print(st[8:18], int(masks.max()), f"{dt:.2f}s", flush=True)
    (out / "timing.csv").write_text("\n".join(rows) + "\n")
    (out / "model_info.json").write_text(json.dumps({
        "model": "Cellpose built-in 'nuclei' model", "cellpose_version": version("cellpose"),
        "torch_version": version("torch"), "device": "CPU", "diameter_px": diam,
        "diameter_source": f"median GT equivalent diameter, training split ({n_obj} objects)",
        "channels": [0, 0], "split": a.split, "n_images": len(stems)}, indent=2))


if __name__ == "__main__":
    sys.exit(main())
