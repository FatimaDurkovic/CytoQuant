"""Evaluate the classical TXL-PBC detector on val or (once, frozen) test.

Usage:
  python scripts/run_pbc_detection.py --config configs/pbc_detector.yaml --split val
  python scripts/run_pbc_detection.py --config configs/frozen/pbc_detector.yaml --split test --final-test
Outputs results/txlpbc_detection_<split>_<timestamp>/: predictions.csv, summary.json (per-class P/R,
AP50, AP50:95, mAP; per-source breakdown; bootstrap CI of mAP50 over images), environment.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cytoquant.benchmarking.environment import snapshot  # noqa: E402
from cytoquant.detection import classical_pbc as D  # noqa: E402
from cytoquant.detection import txlpbc as T  # noqa: E402
from cytoquant.detection.metrics import evaluate  # noqa: E402

DATA_ROOT = ROOT / "datasets" / "extracted" / "TXL-PBC_repo" / "TXL-PBC"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--split", required=True, choices=["train", "val", "test"])
    ap.add_argument("--final-test", action="store_true")
    ap.add_argument("--n-boot", type=int, default=500)
    a = ap.parse_args()
    cfg_path = Path(a.config).resolve()
    if a.split == "test" and (not a.final_test or cfg_path.parent != (ROOT / "configs" / "frozen").resolve()):
        sys.exit("REFUSED: test split requires --final-test and a config in configs/frozen/.")
    text = cfg_path.read_text()
    params = yaml.safe_load(text)["params"]
    stems = T.list_images(DATA_ROOT, a.split)
    G, P, times = [], [], []
    for s in stems:
        im = T.load_rgb(DATA_ROOT, a.split, s)
        G.append(T.load_boxes(DATA_ROOT, a.split, s, im.shape[:2]))
        t0 = time.perf_counter()
        d = D.detect(im, params)
        times.append(time.perf_counter() - t0)
        d["image"] = s
        P.append(d)
    gt, pr = pd.concat(G), pd.concat(P)
    res = evaluate(gt, pr, T.CLASSES)
    meta = pd.read_csv(ROOT / "results" / "audit_txlpbc" / "metadata_file.csv")
    src = dict(zip(meta.New_Image_Name.astype(str).str.replace(r"\.\w+$", "", regex=True), meta.Source_Dataset))
    by_source = {}
    for so in sorted(set(src[s] for s in stems)):
        ims = [s for s in stems if src[s] == so]
        r = evaluate(gt[gt.image.isin(ims)], pr[pr.image.isin(ims)], T.CLASSES)
        by_source[so] = {"n_images": len(ims), "mAP50": r["mAP50"],
                         **{f"AP50_{c}": v["AP50"] for c, v in r["per_class"].items()}}
    rng = np.random.default_rng(0)
    boots = []
    g_by = {s: d for s, d in gt.groupby("image")}
    p_by = {s: d for s, d in pr.groupby("image")}
    empty_g, empty_p = gt.iloc[:0], pr.iloc[:0]
    for _ in range(a.n_boot):
        pick = rng.choice(stems, len(stems), replace=True)
        # re-label resampled images so duplicates count as separate images
        gg = pd.concat([g_by.get(s, empty_g).assign(image=f"{s}#{i}") for i, s in enumerate(pick)])
        pp = pd.concat([p_by.get(s, empty_p).assign(image=f"{s}#{i}") for i, s in enumerate(pick)])
        boots.append(evaluate(gg, pp, T.CLASSES)["mAP50"])
    out = ROOT / "results" / f"txlpbc_detection_{a.split}_{datetime.now():%Y%m%d-%H%M%S}"
    out.mkdir(parents=True)
    pr.to_csv(out / "predictions.csv", index=False)
    summary = {"dataset": "TXL-PBC (github master, sha256 26c7fe6b)", "split": a.split, "n_images": len(stems),
               "n_gt_boxes": int(len(gt)), "detector": f"{D.NAME} {D.VERSION}",
               "config_file": cfg_path.relative_to(ROOT).as_posix(), "config_sha256": hashlib.sha256(text.encode()).hexdigest(),
               "params": params, **res, "mAP50_ci95": [float(x) for x in np.percentile(boots, [2.5, 97.5])],
               "ci_method": f"percentile bootstrap over images, n={a.n_boot}, seed 0", "by_source": by_source,
               "s_per_image_mean": float(np.mean(times)),
               "note": "classical heuristic detector; confidence scores are plausibility rankings, not probabilities"}
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=float))
    (out / "environment.json").write_text(json.dumps(snapshot(ROOT), indent=2))
    print(json.dumps({k: summary[k] for k in ["split", "n_images", "n_gt_boxes", "mAP50", "mAP50_95", "mAP50_ci95"]}, indent=1))
    print(pd.DataFrame(res["per_class"]).T.round(3).to_string())
    print(pd.DataFrame(by_source).T.round(3).to_string())
    print(out)


if __name__ == "__main__":
    main()
