import io

import numpy as np
import pytest
import tifffile
from imageio.v3 import imwrite

from cytoquant.ingestion.generic import read_bytes


def _tiff(arr):
    buf = io.BytesIO()
    tifffile.imwrite(buf, arr)
    return buf.getvalue()


def test_16bit_tiff_preserved():
    arr = (np.arange(100 * 120).reshape(100, 120) % 4096).astype(np.uint16)
    li = read_bytes(_tiff(arr), "x.tif")
    assert li.dtype == "uint16" and np.array_equal(li.data, arr) and li.metadata["effective_bits"] == 12


def test_rgb_png_auto_picks_brightest_channel():
    rgb = np.zeros((20, 20, 3), np.uint8)
    rgb[..., 2] = 200
    li = read_bytes(imwrite("<bytes>", rgb, extension=".png"), "x.png")
    assert li.channel_used == "channel 2" and li.data.max() == 200


def test_rejects_unsupported_and_stacks():
    with pytest.raises(ValueError):
        read_bytes(b"abc", "x.bmp")
    with pytest.raises(ValueError):
        read_bytes(_tiff(np.zeros((5, 10, 30, 30), np.uint16) + 1), "stack.tif")


def test_uniform_image_warns():
    li = read_bytes(_tiff(np.full((10, 10), 7, np.uint16)), "flat.tif")
    assert any("uniform" in w for w in li.warnings)
