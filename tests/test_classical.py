"""Controlled software tests for the classical pipeline on synthetic images (not a benchmark)."""
import numpy as np

from cytoquant.benchmarking.metrics import evaluate_image
from cytoquant.preprocessing import filters as F
from cytoquant.segmentation import algorithm_b as B
from cytoquant.segmentation.classical import threshold


def synthetic_nuclei(seed=0, touching=False):
    """Bright discs on a noisy background; optionally two discs overlapping slightly."""
    rng = np.random.default_rng(seed)
    h, w = 200, 200
    yy, xx = np.mgrid[:h, :w]
    gt = np.zeros((h, w), np.int32)
    centres = [(50, 50), (50, 150), (150, 50), (150, 150)]
    if touching:
        centres = [(100, 80), (100, 106)]  # radius 14 discs whose edges touch
    for i, (cy, cx) in enumerate(centres, 1):
        disc = (yy - cy) ** 2 + (xx - cx) ** 2 <= 14 ** 2
        gt[disc & (gt == 0)] = i
    img = 150 + rng.normal(0, 5, (h, w)) + 600 * (gt > 0)
    return img.astype(np.uint16), gt


def test_isolated_nuclei_found_exactly():
    img, gt = synthetic_nuclei()
    r = evaluate_image(gt, B.segment(img))
    assert (r["tp"], r["fp"], r["fn"]) == (4, 0, 0)


def test_watershed_separates_two_touching_nuclei():
    img, gt = synthetic_nuclei(touching=True)
    r = evaluate_image(gt, B.segment(img))
    assert r["tp"] == 2 and r["n_merge_pred"] == 0


def test_noise_only_image_gives_no_objects():
    rng = np.random.default_rng(1)
    noise = (150 + rng.normal(0, 5, (200, 200))).astype(np.uint16)
    assert B.segment(noise).max() == 0


def test_noise_floor_activates_on_noise():
    rng = np.random.default_rng(2)
    noise = F.gaussian(150 + rng.normal(0, 5, (200, 200)), 1)
    _, info = threshold(noise, {"threshold": "otsu", "noise_k": 5.0})
    assert info["floor_active"]


def test_tophat_removes_smooth_gradient():
    yy, xx = np.mgrid[:200, :200]
    ramp = (xx * 2.0).astype(np.float32)  # slow illumination gradient
    out = F.tophat_background(ramp, 40)
    assert np.abs(out[:, 40:-40]).mean() < 5  # interior: gradient (range 0-400) removed


def test_tophat_known_edge_effect_is_bounded():
    # Opening cannot see beyond the border, so within `radius` px of an edge a gradient is only
    # partly removed (residual up to ~radius x slope). Documented limitation; real BBBC039
    # illumination gradients are far gentler than this steep test ramp.
    yy, xx = np.mgrid[:200, :200]
    out = F.tophat_background((xx * 2.0).astype(np.float32), 40)
    assert np.abs(out).max() <= 40 * 2.0 + 10
