"""Per-object morphology of NUCLEI (BBBC039 is a DNA stain: these are nuclear, not whole-cell, features).

All lengths are in pixels and areas in px^2: BBBC039 provides no verified pixel size.

Feature definitions
-------------------
area                 number of pixels in the object
perimeter            boundary length (skimage 4-connectivity-corrected estimate)
circularity          4*pi*area / perimeter^2 (1 = perfect circle; lower = irregular or elongated).
                     Pixel-based perimeters are noisy for small objects, so values can slightly exceed 1.
eccentricity         of the best-fit ellipse (0 = circle, -> 1 = line)
aspect_ratio         major axis / minor axis of the best-fit ellipse
equivalent_diameter  diameter of a circle with the same area
solidity             area / convex-hull area (low = notched / lobed / two merged nuclei)
mean_intensity       mean raw Hoechst intensity (12-bit camera units); NOT calibrated DNA content.
                     Flag `saturated` = object contains a pixel at the camera maximum (4095).
touches_border       object is cut by the image edge (its shape features are biased)
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from skimage.measure import regionprops_table

SATURATION_VALUE = 4095
FEATURES = ["area", "perimeter", "circularity", "eccentricity", "aspect_ratio",
            "equivalent_diameter", "solidity", "mean_intensity"]


def object_features(labels: np.ndarray, image: np.ndarray | None = None) -> pd.DataFrame:
    props = ["label", "area", "perimeter", "eccentricity", "equivalent_diameter_area", "solidity",
             "axis_major_length", "axis_minor_length", "centroid", "bbox"]
    extra = {}
    if image is not None:
        props += ["intensity_mean", "intensity_max"]
    t = pd.DataFrame(regionprops_table(labels, intensity_image=image, properties=props, **extra))
    if t.empty:
        return pd.DataFrame(columns=["label", *FEATURES, "centroid_y", "centroid_x", "touches_border", "saturated"])
    h, w = labels.shape
    out = pd.DataFrame({
        "label": t["label"],
        "area": t["area"],
        "perimeter": t["perimeter"],
        # undefined (NaN) when the estimated perimeter is 0 (e.g. 1-pixel objects)
        "circularity": (4 * np.pi * t["area"] / t["perimeter"].where(t["perimeter"] > 0) ** 2),
        "eccentricity": t["eccentricity"],
        "aspect_ratio": t["axis_major_length"] / np.maximum(t["axis_minor_length"], 1e-9),
        "equivalent_diameter": t["equivalent_diameter_area"],
        "solidity": t["solidity"],
        "centroid_y": t["centroid-0"],
        "centroid_x": t["centroid-1"],
        "touches_border": (t["bbox-0"] == 0) | (t["bbox-1"] == 0) | (t["bbox-2"] == h) | (t["bbox-3"] == w),
    })
    if image is not None:
        out["mean_intensity"] = t["intensity_mean"]
        out["saturated"] = t["intensity_max"] >= SATURATION_VALUE
    else:
        out["mean_intensity"] = np.nan
        out["saturated"] = False
    return out


def image_summary(features: pd.DataFrame, shape: tuple[int, int]) -> dict:
    """Image-level statistics, including spatial distribution.

    Clark-Evans ratio R = observed mean nearest-neighbour distance / expected for a random (Poisson)
    pattern of the same density, 0.5/sqrt(density). R ~ 1 random, R < 1 clustered, R > 1 regular.
    No edge correction is applied (documented simplification).
    """
    n = len(features)
    area_px = shape[0] * shape[1]
    s = {"object_count": n, "density_per_megapixel": n / area_px * 1e6}
    if n >= 2:
        pts = features[["centroid_y", "centroid_x"]].to_numpy()
        d, _ = cKDTree(pts).query(pts, k=2)
        nn = d[:, 1]
        s["mean_nn_distance_px"] = float(nn.mean())
        s["clark_evans_R"] = float(nn.mean() / (0.5 / np.sqrt(n / area_px)))
    else:
        s["mean_nn_distance_px"] = np.nan
        s["clark_evans_R"] = np.nan
    for f in ["area", "circularity", "solidity", "mean_intensity"]:
        s[f"median_{f}"] = float(features[f].median()) if n else np.nan
    return s
