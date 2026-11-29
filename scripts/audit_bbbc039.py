"""Audit BBBC039 v1 from the actual files and write JSON + per-image CSV.

Usage:
    python scripts/audit_bbbc039.py datasets/extracted/BBBC039 results/audit_bbbc039

Checks: file inventory, image<->mask correspondence, readability, dtype/shape/intensity range,
nucleus counts and sizes per image and split, split overlap and coverage, exact duplicates
(SHA-256 of pixel data), near-duplicates across splits (correlation of downsampled images),
plate distribution per split (from filenames_and_plates.csv), objects touching the image border.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from skimage.transform import resize

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cytoquant.ingestion.bbbc039 import SPLITS, BBBC039Paths, load_image, load_mask, read_split  # noqa: E402


def main(data_root: str, out_dir: str) -> None:
    paths = BBBC039Paths(Path(data_root))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    report: dict = {}

    img_stems = {p.stem for p in paths.images.glob("*.tif")}
    mask_stems = {p.stem for p in paths.masks.glob("*.png")}
    report["n_image_files"] = len(img_stems)
    report["n_mask_files"] = len(mask_stems)
    report["images_without_mask"] = sorted(img_stems - mask_stems)
    report["masks_without_image"] = sorted(mask_stems - img_stems)

    split_of: dict[str, str] = {}
    report["split_sizes"] = {}
    report["split_duplicates_within"] = {}
    cross = []
    for s in SPLITS:
        stems = read_split(paths, s)
        report["split_sizes"][s] = len(stems)
        report["split_duplicates_within"][s] = len(stems) - len(set(stems))
        for st in stems:
            if st in split_of:
                cross.append((st, split_of[st], s))
            split_of[st] = s
    report["names_in_multiple_splits"] = cross
    report["split_names_missing_files"] = sorted(set(split_of) - (img_stems & mask_stems))
    report["files_not_in_any_split"] = sorted((img_stems & mask_stems) - set(split_of))

    # plates: file uses old-Mac CR line endings; parse "<name>.png,<plate>" pairs robustly
    raw = (paths.metadata / "filenames_and_plates.csv").read_text()
    plate_of = {Path(n).stem: int(p) for n, p in re.findall(r"([^\s,]+\.png),(\d{5})", raw)}
    report["n_plate_entries"] = len(plate_of)

    rows, hashes, thumbs, unreadable = [], {}, {}, []
    for st in sorted(img_stems & mask_stems):
        try:
            img = load_image(paths, st)
            lab = load_mask(paths, st)
        except Exception as e:  # report, never silently skip
            unreadable.append({"stem": st, "error": repr(e)})
            continue
        h = hashlib.sha256(img.tobytes()).hexdigest()
        hashes.setdefault(h, []).append(st)
        t = resize(img.astype(np.float32), (64, 87), anti_aliasing=True).ravel()
        thumbs[st] = (t - t.mean()) / (t.std() + 1e-9)
        areas = np.bincount(lab.ravel())[1:]
        areas = areas[areas > 0]
        border_ids = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        rows.append({
            "stem": st,
            "split": split_of.get(st, "none"),
            "plate": plate_of.get(st),
            "dtype": str(img.dtype),
            "height": img.shape[0],
            "width": img.shape[1],
            "mask_shape_matches": lab.shape == img.shape,
            "int_min": int(img.min()),
            "int_max": int(img.max()),
            "int_mean": float(img.mean()),
            "int_p01": float(np.percentile(img, 1)),
            "int_p99": float(np.percentile(img, 99)),
            "n_nuclei": int(len(areas)),
            "n_touching_border": int((border_ids > 0).sum()),
            "area_median": float(np.median(areas)) if len(areas) else np.nan,
            "area_min": int(areas.min()) if len(areas) else 0,
            "area_max": int(areas.max()) if len(areas) else 0,
            "n_tiny_objects_lt30px": int((areas < 30).sum()),
            "foreground_fraction": float((lab > 0).mean()),
        })
    df = pd.DataFrame(rows)
    df.to_csv(out / "per_image.csv", index=False)
    report["unreadable"] = unreadable
    report["exact_duplicate_groups"] = [v for v in hashes.values() if len(v) > 1]

    # near-duplicates: Pearson correlation of normalized thumbnails across different splits
    stems = list(thumbs)
    M = np.stack([thumbs[s] for s in stems])
    C = (M @ M.T) / M.shape[1]
    near = []
    for i in range(len(stems)):
        for j in range(i + 1, len(stems)):
            if C[i, j] > 0.95:
                near.append({"a": stems[i], "b": stems[j], "r": round(float(C[i, j]), 4),
                             "split_a": split_of.get(stems[i]), "split_b": split_of.get(stems[j])})
    report["near_duplicate_pairs_r_gt_0.95"] = near
    report["max_offdiag_correlation"] = float(np.max(C - np.eye(len(C)) * 10))

    report["dtypes"] = df["dtype"].value_counts().to_dict()
    report["shapes"] = df.groupby(["height", "width"]).size().rename("n").reset_index().to_dict("records")
    report["all_mask_shapes_match"] = bool(df["mask_shape_matches"].all())
    report["total_nuclei"] = int(df["n_nuclei"].sum())
    per_split = df.groupby("split").agg(
        n_images=("stem", "size"), n_nuclei=("n_nuclei", "sum"),
        nuclei_per_image_mean=("n_nuclei", "mean"), nuclei_per_image_min=("n_nuclei", "min"),
        nuclei_per_image_max=("n_nuclei", "max"), median_area=("area_median", "median"),
        n_plates=("plate", "nunique"), border_nuclei=("n_touching_border", "sum"),
        tiny_objects=("n_tiny_objects_lt30px", "sum"),
    )
    report["per_split"] = json.loads(per_split.to_json(orient="index"))
    plates_by_split = df.groupby("split")["plate"].apply(lambda x: set(x.dropna().astype(int)))
    shared = {}
    for a in SPLITS:
        for b in SPLITS:
            if a < b and a in plates_by_split and b in plates_by_split:
                shared[f"{a}&{b}"] = len(plates_by_split[a] & plates_by_split[b])
    report["plates_shared_between_splits"] = shared
    report["n_plates_total"] = int(df["plate"].nunique())
    report["intensity_overall"] = {"min": int(df.int_min.min()), "max": int(df.int_max.max())}
    (out / "audit.json").write_text(json.dumps(report, indent=2, default=str))
    print(json.dumps({k: v for k, v in report.items() if k not in ("per_split",)}, indent=1, default=str)[:4000])
    print(per_split.to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
