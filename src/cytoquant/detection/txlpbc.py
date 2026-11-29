"""TXL-PBC loading: RGB image + YOLO boxes converted to pixel (x1, y1, x2, y2)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from imageio.v3 import imread

CLASSES = {0: "WBC", 1: "RBC", 2: "Platelet"}
SPLITS = ("train", "val", "test")


def list_images(root: Path, split: str) -> list[str]:
    return sorted(p.stem for p in (root / "images" / split).glob("*.png"))


def load_rgb(root: Path, split: str, stem: str) -> np.ndarray:
    im = imread(root / "images" / split / f"{stem}.png")
    if im.ndim == 2:
        im = np.dstack([im] * 3)
    return im[..., :3]  # drop alpha (100 BCDD images are RGBA)


def load_boxes(root: Path, split: str, stem: str, shape: tuple[int, int]) -> pd.DataFrame:
    h, w = shape
    rows = []
    for ln in (root / "labels" / split / f"{stem}.txt").read_text().splitlines():
        f = ln.split()
        if len(f) != 5:
            continue
        c, xc, yc, bw, bh = int(float(f[0])), *map(float, f[1:])
        rows.append({"image": stem, "cls": c, "x1": (xc - bw / 2) * w, "y1": (yc - bh / 2) * h,
                     "x2": (xc + bw / 2) * w, "y2": (yc + bh / 2) * h})
    return pd.DataFrame(rows, columns=["image", "cls", "x1", "y1", "x2", "y2"])
