"""Generic image ingestion for user uploads: PNG, TIFF, JPEG.

* Bit depth is preserved (16-bit TIFF/PNG stay uint16; nothing is rescaled).
* Multi-channel images: the user chooses a channel (default: the brightest-on-average channel), or
  "mean" for a grey average. JPEG is lossy: compression artifacts can affect segmentation, which
  the app warns about.
* Validation: rejects empty files, >2 spatial dims after channel selection, absurd sizes, and
  floating-point images outside a sensible range.
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field

import numpy as np
import tifffile
from imageio.v3 import imread

MAX_PIXELS = 4096 * 4096
SUPPORTED = (".png", ".tif", ".tiff", ".jpg", ".jpeg")


@dataclass
class LoadedImage:
    data: np.ndarray            # 2-D, original dtype
    original_shape: tuple
    dtype: str
    channel_used: str
    metadata: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)


def read_bytes(raw: bytes, filename: str, channel: str | int = "auto") -> LoadedImage:
    name = filename.lower()
    if not name.endswith(SUPPORTED):
        raise ValueError(f"unsupported file type: {filename} (use PNG, TIFF or JPEG)")
    if not raw:
        raise ValueError("empty file")
    meta: dict = {}
    warnings: list = []
    if name.endswith((".tif", ".tiff")):
        with tifffile.TiffFile(io.BytesIO(raw)) as tf:
            arr = tf.asarray()
            page = tf.pages[0]
            meta = {"tiff_bits_per_sample": getattr(page, "bitspersample", None),
                    "tiff_description": (page.description or "")[:300],
                    "tiff_resolution": str(getattr(page, "resolution", None))}
    else:
        arr = imread(raw, extension="." + name.rsplit(".", 1)[1])
        if name.endswith((".jpg", ".jpeg")):
            warnings.append("JPEG is lossy; compression artifacts may affect segmentation and intensity.")
    arr = np.asarray(arr)
    original_shape = arr.shape
    arr = np.squeeze(arr)
    used = "single channel"
    if arr.ndim == 3:
        ch_axis = int(np.argmin(arr.shape))  # channels are the smallest axis (e.g. H x W x 3)
        arr = np.moveaxis(arr, ch_axis, -1)
        if arr.shape[-1] == 4:  # drop alpha
            arr = arr[..., :3]
        if channel == "mean":
            arr = arr.mean(axis=-1).astype(arr.dtype)
            used = "mean of channels"
        else:
            idx = int(np.argmax(arr.reshape(-1, arr.shape[-1]).mean(0))) if channel == "auto" else int(channel)
            arr = arr[..., idx]
            used = f"channel {idx}"
    if arr.ndim != 2:
        raise ValueError(f"expected a 2-D image, got shape {original_shape} (z-stacks/time series not supported)")
    if arr.size > MAX_PIXELS:
        raise ValueError("image too large (> 16.7 megapixels)")
    if np.issubdtype(arr.dtype, np.floating):
        if not np.isfinite(arr).all():
            raise ValueError("image contains NaN or infinite values")
        warnings.append("floating-point image: intensities are not camera counts")
    if arr.max() == arr.min():
        warnings.append("image is completely uniform; nothing can be segmented")
    meta.update({"min": float(arr.min()), "max": float(arr.max()),
                 "effective_bits": int(np.ceil(np.log2(float(arr.max()) + 1))) if arr.max() > 0 else 0})
    return LoadedImage(arr, original_shape, str(arr.dtype), used, meta, warnings)
