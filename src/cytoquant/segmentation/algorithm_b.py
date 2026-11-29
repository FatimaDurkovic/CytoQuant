"""Algorithm B — improved classical pipeline with fixed, a-priori defaults (no tuning).

Steps: top-hat background subtraction (radius 40 px > largest nucleus radius ~28 px) ->
Gaussian smoothing (sigma 1) -> Otsu threshold computed on the image clipped at the 99.5th
percentile (so a few very bright pixels can't drag the threshold up) with a noise floor of
median + 5 x noise sigma (so pure-noise images produce no objects) -> fill holes ->
remove objects < 30 px -> distance transform + h-maxima markers (h = 2 px) -> watershed.

Honesty note: these defaults were chosen from general image-analysis practice AND after looking at
Algorithm A's validation failures (empty image, bright clump, merges). Validation results for B are
therefore slightly optimistic; the held-out test split is the unbiased comparison.
"""
from __future__ import annotations

import numpy as np

from .classical import run_pipeline

NAME = "B_watershed"
VERSION = "1.0.0"
DEFAULT_CONFIG = {
    "illum_sigma": 0,
    "tophat_radius": 40,
    "median_size": 0,
    "sigma": 1.0,
    "clahe": False,
    "threshold": "otsu",
    "clip_percentile": 99.5,
    "noise_k": 5.0,
    "fill_holes": True,
    "min_size": 30,
    "watershed": True,
    "marker_source": "distance",
    "dist_sigma": 1.0,
    "h": 2.0,
    "compactness": 0.0,
    "max_size": 0,
    "min_solidity": 0.0,
}


def segment(image: np.ndarray, config: dict | None = None) -> np.ndarray:
    return run_pipeline(image, {**DEFAULT_CONFIG, **(config or {})})
