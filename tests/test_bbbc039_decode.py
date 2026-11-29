"""Synthetic tests for the BBBC039 mask decoder (controlled software tests, not benchmarks)."""
import numpy as np

from cytoquant.ingestion.bbbc039 import decode_mask


def _rgb(h=10, w=10):
    return np.zeros((h, w, 3), dtype=np.uint8)


def test_background_only_gives_zero_objects():
    assert decode_mask(_rgb()).max() == 0


def test_touching_nuclei_with_different_colours_stay_separate():
    m = _rgb()
    m[2:5, 2:5] = (255, 0, 0)
    m[2:5, 5:8] = (0, 255, 0)  # shares an edge with the red nucleus
    lab = decode_mask(m)
    assert lab.max() == 2
    assert len(np.unique(lab[2:5, 2:5])) == 1 and len(np.unique(lab[2:5, 5:8])) == 1
    assert lab[3, 3] != lab[3, 6]


def test_reused_colour_on_separate_nuclei_gives_two_objects():
    m = _rgb()
    m[0:2, 0:2] = (10, 20, 30)
    m[7:9, 7:9] = (10, 20, 30)
    assert decode_mask(m).max() == 2


def test_labels_are_consecutive_and_int32():
    m = _rgb()
    m[0:2, 0:2] = (1, 1, 1)
    m[4:6, 4:6] = (2, 2, 2)
    m[8:10, 8:10] = (1, 1, 1)
    lab = decode_mask(m)
    assert lab.dtype == np.int32
    assert set(np.unique(lab)) == {0, 1, 2, 3}
