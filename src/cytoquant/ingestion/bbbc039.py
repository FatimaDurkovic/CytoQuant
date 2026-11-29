"""BBBC039 v1 loading: images, instance masks and official splits.

Images: 16-bit grayscale TIFF (Hoechst / DNA channel). Loaded without any dtype conversion so the
full dynamic range is preserved.

Masks: PNG files in which touching nuclei are given different colours. `decode_mask` turns a mask
into an integer label image (0 = background, 1..N = nuclei). The decoding rule was checked against
the actual files with `scripts/inspect_masks.py`; see DATASET_AUDIT.md.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import tifffile
from imageio.v3 import imread
from skimage.measure import label

SPLITS = ("training", "validation", "test")


@dataclass(frozen=True)
class BBBC039Paths:
    root: Path  # folder containing images/, masks/, metadata/

    @property
    def images(self) -> Path:
        return self.root / "images"

    @property
    def masks(self) -> Path:
        return self.root / "masks"

    @property
    def metadata(self) -> Path:
        return self.root / "metadata"


def read_split(paths: BBBC039Paths, split: str) -> list[str]:
    """Return image stems (no extension) listed in the official split file."""
    if split not in SPLITS:
        raise ValueError(f"split must be one of {SPLITS}, got {split!r}")
    text = (paths.metadata / f"{split}.txt").read_text()
    names = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return [Path(n).stem for n in names]


def load_image(paths: BBBC039Paths, stem: str) -> np.ndarray:
    """Load a raw image exactly as stored (expected uint16, 2-D)."""
    img = tifffile.imread(paths.images / f"{stem}.tif")
    if img.ndim != 2:
        raise ValueError(f"{stem}: expected 2-D grayscale image, got shape {img.shape}")
    return img


def decode_mask(mask: np.ndarray) -> np.ndarray:
    """Convert a BBBC039 colour mask into an int32 instance label image.

    Rule: each nucleus is a connected region of a single non-black colour. We label connected
    components separately within each colour (4-connectivity), so that a colour reused for two
    non-touching nuclei still yields two objects, while touching nuclei (different colours) stay
    separate.
    """
    rgb = mask[..., :3] if mask.ndim == 3 else mask[..., None]
    flat = rgb.reshape(-1, rgb.shape[-1])
    colours, inv = np.unique(flat, axis=0, return_inverse=True)
    inv = inv.reshape(rgb.shape[:2])
    out = np.zeros(rgb.shape[:2], dtype=np.int32)
    next_id = 1
    for k, col in enumerate(colours):
        if not col.any():  # black = background
            continue
        cc = label(inv == k, connectivity=1)
        n = int(cc.max())
        if n:
            out[cc > 0] = cc[cc > 0] + (next_id - 1)
            next_id += n
    return out


def load_mask(paths: BBBC039Paths, stem: str) -> np.ndarray:
    return decode_mask(imread(paths.masks / f"{stem}.png"))
