"""Morphology export + morphological accuracy for a benchmark run.

For every image in the run:
  * per-object features of the PREDICTED nuclei  -> <run>/morphology/objects_pred.csv
  * per-image aggregate statistics                -> <run>/morphology/images_pred.csv
For matched pairs (one-to-one, IoU >= 0.5), compare predicted vs ground-truth-derived features:
  error = predicted - GT; absolute and relative errors summarized in <run>/morphology/accuracy.json.
Objects touching the image border are excluded from the accuracy summary (their shapes are cut),
and the number excluded is reported.

Usage: python scripts/morphology_accuracy.py results/<run_id>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cytoquant.benchmarking.matching import match, overlap_table, relabel  # noqa: E402
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, load_mask  # noqa: E402
from cytoquant.morphology.features import image_summary, object_features  # noqa: E402

COMPARED = ["area", "perimeter", "equivalent_diameter", "circularity", "eccentricity", "solidity", "mean_intensity"]


def main(run_dir: str) -> None:
    run = Path(run_dir)
    summary = json.loads((run / "summary.json").read_text())
    stems = pd.read_csv(run / "per_image.csv").stem.tolist()
    P = BBBC039Paths(ROOT / "datasets" / "extracted" / "BBBC039")
    out = run / "morphology"
    out.mkdir(exist_ok=True)
    objs, imgs, pairs = [], [], []
    for st in stems:
        img, gt = load_image(P, st), relabel(load_mask(P, st)).astype(np.int32)
        pred = relabel(np.load(run / "predictions" / f"{st}.npz")["labels"]).astype(np.int32)
        fp = object_features(pred, img)
        fg = object_features(gt, img)
        fp.insert(0, "image", st)
        objs.append(fp)
        imgs.append({"image": st, **image_summary(fp, pred.shape)})
        m = match(overlap_table(gt, pred), 0.5)
        if m.tp:
            g = fg.set_index("label").loc[m.gt_idx + 1].reset_index()
            p = fp.set_index("label").loc[m.pred_idx + 1].reset_index()
            pair = pd.DataFrame({"image": st, "iou": m.iou,
                                 "border": g.touches_border.values | p.touches_border.values})
            for f in COMPARED:
                pair[f"gt_{f}"] = g[f].values
                pair[f"pred_{f}"] = p[f].values
            pairs.append(pair)
    pd.concat(objs).to_csv(out / "objects_pred.csv", index=False)
    pd.DataFrame(imgs).to_csv(out / "images_pred.csv", index=False)
    pr = pd.concat(pairs)
    pr.to_csv(out / "matched_pairs.csv", index=False)
    inner = pr[~pr.border]
    acc = {"run_id": summary["run_id"], "split": summary["split"], "n_images": len(stems),
           "n_matched_pairs": int(len(pr)), "n_pairs_excluded_border": int(pr.border.sum()),
           "n_pairs_evaluated": int(len(inner)), "units": "pixels (no calibration)", "features": {}}
    for f in COMPARED:
        e = inner[f"pred_{f}"] - inner[f"gt_{f}"]
        relerr = e / inner[f"gt_{f}"].replace(0, np.nan)
        acc["features"][f] = {
            "mean_abs_error": float(e.abs().mean()), "mean_signed_error": float(e.mean()),
            "median_abs_pct_error": float((relerr.abs() * 100).median()),
            "mean_abs_pct_error": float((relerr.abs() * 100).mean()),
            "pearson_r": float(np.corrcoef(inner[f"gt_{f}"], inner[f"pred_{f}"])[0, 1]),
            "gt_median": float(inner[f"gt_{f}"].median()),
        }
    (out / "accuracy.json").write_text(json.dumps(acc, indent=2))
    print(json.dumps({k: v for k, v in acc.items() if k != "features"}, indent=1))
    print(pd.DataFrame(acc["features"]).T.round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1])
