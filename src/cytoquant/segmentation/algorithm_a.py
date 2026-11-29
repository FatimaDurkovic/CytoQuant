"""Algorithm A — conventional baseline: global Otsu threshold + connected components.

Science in one paragraph
------------------------
In a Hoechst image, nuclei are bright and background is dark, so the intensity histogram has two
humps. Otsu's method picks the single threshold that best separates the two humps (it maximizes
the variance *between* the two classes). Every pixel above the threshold becomes "nucleus".
Connected-component labelling then gives each separate blob its own number.

Known weaknesses (which Algorithms B and C should address):
  - Touching nuclei form one blob, so they are counted as one (merge errors).
  - One threshold for the whole image ignores uneven illumination and dim nuclei.
  - Noise pixels above the threshold become tiny false objects (no size filter here on purpose).

This baseline is intentionally minimal: no preprocessing, no filtering. Its config is frozen.
"""
from __future__ import annotations

import numpy as np
from skimage.filters import threshold_otsu
from skimage.measure import label

NAME = "A_otsu_cc"
VERSION = "1.0.0"
DEFAULT_CONFIG = {"connectivity": 2}  # 2 = 8-neighbour connectivity in 2-D


def segment(image: np.ndarray, config: dict | None = None) -> np.ndarray:
    cfg = {**DEFAULT_CONFIG, **(config or {})}
    t = threshold_otsu(image)  # computed on raw 12-bit values; no rescaling needed
    foreground = image > t
    return label(foreground, connectivity=cfg["connectivity"]).astype(np.int32)
