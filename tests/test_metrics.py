"""Hand-checked metric tests on tiny synthetic label images.

Every expected value below was worked out by hand. Draw each case on graph paper to check it.
"""
import math

import numpy as np
import pytest

from cytoquant.benchmarking.matching import match, overlap_table
from cytoquant.benchmarking.metrics import counting_summary, evaluate_image


def blank(h=12, w=12):
    return np.zeros((h, w), dtype=np.int32)


def two_squares():
    g = blank()
    g[0:4, 0:4] = 1
    g[6:10, 6:10] = 2
    return g


def test_perfect_prediction():
    g = two_squares()
    p = g * 7  # different label numbers must not matter
    r = evaluate_image(g, p)
    assert (r["tp"], r["fp"], r["fn"]) == (2, 0, 0)
    assert r["precision"] == r["recall"] == r["f1"] == 1.0
    assert r["fg_dice"] == 1.0 and r["mean_matched_iou"] == 1.0
    assert r["count_error"] == 0


def test_empty_prediction():
    r = evaluate_image(two_squares(), blank())
    assert (r["tp"], r["fp"], r["fn"]) == (0, 0, 2)
    assert math.isnan(r["precision"])  # 0/0 is undefined, not 0
    assert r["recall"] == 0.0 and r["f1"] == 0.0
    assert r["fg_dice"] == 0.0


def test_empty_image_and_empty_prediction_is_undefined_not_perfect():
    r = evaluate_image(blank(), blank())
    assert (r["tp"], r["fp"], r["fn"]) == (0, 0, 0)
    assert math.isnan(r["f1"]) and math.isnan(r["fg_dice"])


def test_shifted_square_iou_is_0_6():
    # GT 4x4 = 16 px; prediction shifted right by 1 -> overlap 12, union 20, IoU 0.6
    g = blank(); g[0:4, 0:4] = 1
    p = blank(); p[0:4, 1:5] = 1
    m = match(overlap_table(g, p), 0.5)
    assert m.tp == 1 and m.iou[0] == pytest.approx(0.6)
    assert match(overlap_table(g, p), 0.65).tp == 0
    r = evaluate_image(g, p)
    assert r["fg_dice"] == pytest.approx(24 / 32)  # 2*12 / (16+16)
    assert r["tp@0.50"] == 1 and r["tp@0.65"] == 0


def test_merge_error():
    # two GT squares with a 1-px gap, one prediction covering both (36 px): IoU 16/36 < 0.5
    g = blank(); g[0:4, 0:4] = 1; g[0:4, 5:9] = 2
    p = blank(); p[0:4, 0:9] = 1
    r = evaluate_image(g, p)
    assert (r["tp"], r["fp"], r["fn"]) == (0, 1, 2)
    assert r["n_merge_pred"] == 1 and r["n_gt_in_merges"] == 2 and r["n_split_gt"] == 0


def test_split_error():
    # one 6x6 GT nucleus cut into three 6x2 strips: each IoU 12/36 = 1/3
    g = blank(); g[0:6, 0:6] = 1
    p = blank(); p[0:6, 0:2] = 1; p[0:6, 2:4] = 2; p[0:6, 4:6] = 3
    r = evaluate_image(g, p)
    assert (r["tp"], r["fp"], r["fn"]) == (0, 3, 1)
    assert r["n_split_gt"] == 1 and r["n_merge_pred"] == 0
    assert r["fg_dice"] == 1.0  # pixel metrics are blind to splitting -> why object metrics matter


def test_one_to_one_matching():
    # two predictions both overlap the same GT; only one can be a TP
    g = blank(); g[0:4, 0:4] = 1
    p = blank(); p[0:4, 0:4] = 1; p[0:4, 4:6] = 2
    r = evaluate_image(g, p)
    assert (r["tp"], r["fp"], r["fn"]) == (1, 1, 0)


def test_sensitivity_analysis_ignores_tiny_gt():
    g = blank(); g[0:6, 0:6] = 1; g[9:11, 9:11] = 2   # 36 px nucleus + 4 px speck
    # prediction finds only the big nucleus
    p = blank(); p[0:6, 0:6] = 1
    primary = evaluate_image(g, p)
    sens = evaluate_image(g, p, gt_min_area=30)
    assert (primary["tp"], primary["fn"], primary["gt_count"]) == (1, 1, 2)
    assert (sens["tp"], sens["fn"], sens["gt_count"]) == (1, 0, 1)
    # prediction that also finds the speck: speck prediction ignored, not a false positive
    p2 = g.copy()
    s2 = evaluate_image(g, p2, gt_min_area=30)
    assert (s2["tp"], s2["fp"], s2["fn"], s2["pred_count"]) == (1, 0, 0, 1)
    assert s2["fg_dice"] == 1.0


def test_counting_summary_by_hand():
    s = counting_summary(np.array([10, 0, 20]), np.array([12, 1, 15]))  # errors +2, +1, -5
    assert s["count_mae"] == pytest.approx(8 / 3)
    assert s["count_rmse"] == pytest.approx(math.sqrt(30 / 3))
    assert s["count_bias"] == pytest.approx(-2 / 3)
    assert s["count_mape_pct"] == pytest.approx((2 / 10 + 5 / 20) / 2 * 100)
    assert s["count_mape_n_excluded_zero_gt"] == 1


def test_shape_mismatch_raises():
    with pytest.raises(ValueError):
        evaluate_image(blank(10, 10), blank(10, 11))
