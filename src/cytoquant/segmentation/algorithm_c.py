"""Algorithm C — optimized classical pipeline.

Same building blocks as B, but every choice is a parameter, and the values are selected by a
seeded random search on the TRAINING split (scripts/tune_algorithm_c.py). The validation split is
used only to compare algorithms; the test split only for the final frozen run.

Extra options beyond B: illumination correction, median filtering, CLAHE, alternative threshold rules
(Otsu on log intensities, Li, triangle), intensity-weighted watershed markers, compactness, and
size/solidity filtering of final objects.
"""
from __future__ import annotations

import numpy as np

from .algorithm_b import DEFAULT_CONFIG as B_DEFAULTS
from .classical import run_pipeline

NAME = "C_optimized"
VERSION = "1.0.0"
DEFAULT_CONFIG = dict(B_DEFAULTS)  # tuned values are supplied through the YAML config

SEARCH_SPACE = {
    "illum_sigma": [0, 60, 120],
    "tophat_radius": [0, 30, 40, 60],
    "median_size": [0, 3],
    "sigma": [0.0, 1.0, 1.5, 2.0, 3.0],
    "clahe": [False, True],
    "threshold": ["otsu", "otsu_log", "li", "triangle"],
    "clip_percentile": [99.0, 99.5, 99.9, 100.0],
    "noise_k": [3.0, 5.0, 8.0],
    "min_size": [20, 30, 50, 80],
    "marker_source": ["distance", "combined"],
    "intensity_weight": [0.25, 0.5, 0.75],
    "dist_sigma": [0.0, 1.0, 2.0],
    "h": [1.0, 1.5, 2.0, 3.0, 4.0],
    "compactness": [0.0, 0.01, 0.1],
    "max_size": [0, 4000],
    "min_solidity": [0.0, 0.7, 0.8],
}


def segment(image: np.ndarray, config: dict | None = None) -> np.ndarray:
    return run_pipeline(image, {**DEFAULT_CONFIG, **(config or {})})
