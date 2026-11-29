"""Morphology feature tests with geometrically known answers."""
import numpy as np
import pytest

from cytoquant.morphology.features import image_summary, object_features


def disc(r=20, size=80):
    yy, xx = np.mgrid[:size, :size]
    return ((yy - size // 2) ** 2 + (xx - size // 2) ** 2 <= r * r).astype(np.int32)


def test_disc_features_close_to_geometry():
    f = object_features(disc(20)).iloc[0]
    assert f.area == pytest.approx(np.pi * 20 ** 2, rel=0.02)
    assert f.equivalent_diameter == pytest.approx(40, rel=0.02)
    assert f.circularity == pytest.approx(1.0, abs=0.1)  # digital perimeter is approximate
    # A pixelated disc has solidity ~0.96, not 1.0: the convex hull of a digital shape differs from
    # its pixel count (discretization). So a solidity filter near 0.97 would delete perfect circles.
    assert f.eccentricity < 0.1 and 0.95 < f.solidity <= 1.0
    assert not f.touches_border


def test_ellipse_aspect_ratio():
    yy, xx = np.mgrid[:100, :100]
    e = (((yy - 50) / 10) ** 2 + ((xx - 50) / 30) ** 2 <= 1).astype(np.int32)
    f = object_features(e).iloc[0]
    assert f.aspect_ratio == pytest.approx(3.0, rel=0.05)


def test_single_pixel_circularity_is_undefined_not_huge():
    lab = np.zeros((10, 10), np.int32)
    lab[5, 5] = 1
    f = object_features(lab).iloc[0]
    assert np.isnan(f.circularity)


def test_border_flag_and_intensity():
    lab = np.zeros((10, 10), np.int32)
    lab[0:3, 0:3] = 1
    img = np.full((10, 10), 100, np.uint16)
    img[0:3, 0:3] = 4095
    f = object_features(lab, img).iloc[0]
    assert f.touches_border and f.saturated and f.mean_intensity == 4095


def test_clark_evans_regular_grid_above_one():
    lab = np.zeros((200, 200), np.int32)
    k = 1
    for y in range(20, 200, 40):
        for x in range(20, 200, 40):
            lab[y - 3:y + 3, x - 3:x + 3] = k
            k += 1
    s = image_summary(object_features(lab), lab.shape)
    assert s["object_count"] == 25 and s["clark_evans_R"] > 1.5  # regular spacing
