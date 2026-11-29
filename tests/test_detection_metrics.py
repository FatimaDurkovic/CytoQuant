"""Hand-checked bounding-box metric tests."""
import numpy as np
import pandas as pd
import pytest

from cytoquant.detection.metrics import average_precision, box_iou, evaluate, match_image

CLS = {0: "WBC", 1: "RBC"}


def df(rows, score=False):
    cols = ["image", "cls", "x1", "y1", "x2", "y2"] + (["score"] if score else [])
    return pd.DataFrame(rows, columns=cols)


def test_box_iou_by_hand():
    # 10x10 box vs same box shifted 5 px right: overlap 50, union 150 -> 1/3
    assert box_iou(np.array([[0, 0, 10, 10]]), np.array([[5, 0, 15, 10]]))[0, 0] == pytest.approx(1 / 3)


def test_greedy_matching_highest_score_wins():
    gt = np.array([[0, 0, 10, 10]], float)
    pred = np.array([[0, 0, 10, 10], [1, 0, 11, 10]], float)
    tp = match_image(gt, pred, np.array([0.3, 0.9]), 0.5)
    assert list(tp) == [False, True]  # the 0.9 prediction claims the GT first


def test_ap_perfect_and_half():
    assert average_precision(np.array([True, True]), 2) == pytest.approx(1.0)
    # one TP then one FP, 2 GT: recall reaches only 0.5 -> AP = 51/101 (levels 0..0.5 have precision 1)
    assert average_precision(np.array([True, False]), 2) == pytest.approx(51 / 101)
    assert np.isnan(average_precision(np.array([]), 0))


def test_evaluate_per_class_and_map():
    gt = df([["a", 0, 0, 0, 10, 10], ["a", 1, 20, 20, 30, 30]])
    pred = df([["a", 0, 0, 0, 10, 10, 0.9],      # perfect WBC
               ["a", 1, 50, 50, 60, 60, 0.8]],   # RBC in the wrong place
              score=True)
    r = evaluate(gt, pred, CLS)
    assert r["per_class"]["WBC"]["AP50"] == pytest.approx(1.0)
    assert r["per_class"]["RBC"]["AP50"] == pytest.approx(0.0)
    assert r["mAP50"] == pytest.approx(0.5)
    assert r["per_class"]["RBC"]["fp"] == 1 and r["per_class"]["RBC"]["fn"] == 1


def test_wrong_class_is_not_a_match():
    gt = df([["a", 0, 0, 0, 10, 10]])
    pred = df([["a", 1, 0, 0, 10, 10, 0.9]], score=True)
    r = evaluate(gt, pred, CLS)
    assert r["per_class"]["WBC"]["AP50"] == 0.0 and r["per_class"]["WBC"]["fn"] == 1
    assert r["classes_excluded_no_gt"] == ["RBC"]


def test_fast_path_matches_reference_evaluate():
    from cytoquant.detection.metrics import map_from_matches, precompute_matches
    rng = np.random.default_rng(0)
    g_rows, p_rows = [], []
    for im in "abcd":
        for _ in range(6):
            c = int(rng.integers(0, 2)); x, y = rng.uniform(0, 80, 2)
            g_rows.append([im, c, x, y, x + 15, y + 15])
            if rng.random() < 0.8:
                d = rng.normal(0, 3, 2)
                p_rows.append([im, c, x + d[0], y + d[1], x + d[0] + 15, y + d[1] + 15, rng.random()])
        p_rows.append([im, 0, 0, 0, 10, 10, rng.random()])  # a false positive per image
    gt, pr = df(g_rows), df(p_rows, score=True)
    ref = evaluate(gt, pr, CLS)
    fast = map_from_matches(precompute_matches(gt, pr, CLS), list("abcd"), CLS)
    assert fast["mAP50"] == pytest.approx(ref["mAP50"]) and fast["mAP50_95"] == pytest.approx(ref["mAP50_95"])
