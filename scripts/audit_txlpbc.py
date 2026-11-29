"""Audit TXL-PBC (bounding-box detection dataset) from the actual files.

Usage: python scripts/audit_txlpbc.py datasets/extracted/TXL-PBC_repo/TXL-PBC results/audit_txlpbc
Checks: image/label pairing, readability, sizes and modes, YOLO label validity (5 fields, class in
classes.txt, coordinates in [0, 1], positive width/height, boxes inside image), class distribution per
split, boxes per image, box sizes in pixels, exact duplicates (pixel SHA-256) and near-duplicates
(correlation of 32x32 grey thumbnails > 0.98) within and ACROSS splits, source metadata if readable.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from imageio.v3 import imread
from skimage.transform import resize

SPLITS = ("train", "val", "test")


def main(root: str, out_dir: str):
    R, out = Path(root), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    classes = {}
    for ln in (R / "classes.txt").read_text().splitlines():
        if ln.strip():
            k, name = ln.strip().split(" ", 1)
            classes[int(k)] = name
    rep = {"classes": classes, "splits": {}}
    img_rows, box_rows, problems, thumbs, hashes = [], [], [], {}, {}
    for s in SPLITS:
        imgs = {p.stem: p for p in (R / "images" / s).iterdir() if p.is_file()}
        labs = {p.stem: p for p in (R / "labels" / s).glob("*.txt")}
        rep["splits"][s] = {"n_images": len(imgs), "n_label_files": len(labs),
                            "images_without_label": sorted(set(imgs) - set(labs)),
                            "labels_without_image": sorted(set(labs) - set(imgs)),
                            "extensions": pd.Series([p.suffix.lower() for p in imgs.values()]).value_counts().to_dict()}
        for stem, ip in sorted(imgs.items()):
            try:
                im = imread(ip)
            except Exception as e:
                problems.append({"split": s, "file": ip.name, "issue": f"unreadable: {e!r}"})
                continue
            h, w = im.shape[:2]
            ch = 1 if im.ndim == 2 else im.shape[2]
            hashes.setdefault(hashlib.sha256(np.ascontiguousarray(im).tobytes()).hexdigest(), []).append(f"{s}/{stem}")
            g = im[..., :3].mean(-1) if im.ndim == 3 else im.astype(float)
            t = resize(g, (32, 32), anti_aliasing=True).ravel()
            thumbs[f"{s}/{stem}"] = (t - t.mean()) / (t.std() + 1e-9)
            n_boxes = 0
            if stem in labs:
                for li, ln in enumerate(labs[stem].read_text().splitlines()):
                    if not ln.strip():
                        continue
                    f = ln.split()
                    if len(f) != 5:
                        problems.append({"split": s, "file": labs[stem].name, "issue": f"line {li+1}: {len(f)} fields"})
                        continue
                    c, xc, yc, bw, bh = int(float(f[0])), *map(float, f[1:])
                    issue = []
                    if c not in classes:
                        issue.append(f"unknown class {c}")
                    if not all(0 <= v <= 1 for v in (xc, yc, bw, bh)):
                        issue.append("coordinate outside [0,1]")
                    if bw <= 0 or bh <= 0:
                        issue.append("non-positive size")
                    if xc - bw / 2 < -1e-3 or xc + bw / 2 > 1 + 1e-3 or yc - bh / 2 < -1e-3 or yc + bh / 2 > 1 + 1e-3:
                        issue.append("box extends outside image")
                    if issue:
                        problems.append({"split": s, "file": labs[stem].name, "issue": f"line {li+1}: " + "; ".join(issue)})
                    n_boxes += 1
                    box_rows.append({"split": s, "image": stem, "class_id": c, "class": classes.get(c, "?"),
                                     "w_px": bw * w, "h_px": bh * h, "area_px": bw * w * bh * h,
                                     "aspect": (bw * w) / max(bh * h, 1e-9)})
            img_rows.append({"split": s, "image": stem, "ext": ip.suffix.lower(), "height": h, "width": w,
                             "channels": ch, "dtype": str(im.dtype), "n_boxes": n_boxes})
    I, B = pd.DataFrame(img_rows), pd.DataFrame(box_rows)
    I.to_csv(out / "per_image.csv", index=False)
    B.to_csv(out / "boxes.csv", index=False)
    pd.DataFrame(problems).to_csv(out / "label_problems.csv", index=False)
    rep["n_images_total"] = int(len(I))
    rep["n_boxes_total"] = int(len(B))
    rep["n_label_problems"] = len(problems)
    rep["label_problem_examples"] = problems[:15]
    rep["images_with_zero_boxes"] = int((I.n_boxes == 0).sum())
    rep["image_sizes"] = I.groupby(["height", "width"]).size().sort_values(ascending=False).head(10).rename("n").reset_index().to_dict("records")
    rep["n_distinct_sizes"] = int(I.groupby(["height", "width"]).ngroups)
    rep["channels"] = I.channels.value_counts().to_dict()
    rep["dtypes"] = I.dtype.value_counts().to_dict()
    rep["class_counts_by_split"] = B.pivot_table(index="split", columns="class", values="image", aggfunc="count", fill_value=0).to_dict("index")
    rep["boxes_per_image"] = I.groupby("split").n_boxes.describe().round(2).to_dict("index")
    rep["box_size_px_by_class"] = B.groupby("class")[["w_px", "h_px", "area_px"]].median().round(1).to_dict("index")
    rep["images_containing_class"] = {c: B[B["class"] == c].groupby("split").image.nunique().to_dict() for c in B["class"].unique()}
    dup = [v for v in hashes.values() if len(v) > 1]
    rep["exact_duplicate_groups"] = dup
    rep["exact_duplicates_across_splits"] = [g for g in dup if len({x.split("/")[0] for x in g}) > 1]
    keys = list(thumbs)
    M = np.stack([thumbs[k] for k in keys])
    C = (M @ M.T) / M.shape[1]
    iu = np.triu_indices(len(keys), 1)
    hi = C[iu] > 0.98
    pairs = [(keys[i], keys[j], round(float(C[i, j]), 4)) for i, j in zip(iu[0][hi], iu[1][hi])]
    rep["near_duplicate_pairs_r_gt_0.98"] = len(pairs)
    cross = [p for p in pairs if p[0].split("/")[0] != p[1].split("/")[0]]
    rep["near_duplicate_pairs_across_splits"] = len(cross)
    rep["near_duplicate_cross_split_examples"] = cross[:20]
    pd.DataFrame(pairs, columns=["a", "b", "r"]).to_csv(out / "near_duplicates.csv", index=False)
    for meta in ["metadata_file.xlsx", "BCCD_selection.xlsx"]:
        try:
            x = pd.read_excel(R / meta)
            rep[f"{meta}_columns"] = list(map(str, x.columns))[:20]
            rep[f"{meta}_n_rows"] = int(len(x))
            x.to_csv(out / f"{Path(meta).stem}.csv", index=False)
        except Exception as e:
            rep[f"{meta}_error"] = repr(e)
    (out / "audit.json").write_text(json.dumps(rep, indent=2, default=str))
    print(json.dumps({k: v for k, v in rep.items() if k not in ("near_duplicate_cross_split_examples",)}, indent=1, default=str)[:6000])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
