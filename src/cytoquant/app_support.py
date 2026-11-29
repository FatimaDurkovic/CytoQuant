"""Shared helpers for the Streamlit app.

Rule: every number shown in the app comes from a file listed in results/registry.json (built by
scripts/build_registry.py from saved benchmark outputs). The app never computes "headline" results
itself; interactive analysis of user uploads is clearly labelled as such.
"""
from __future__ import annotations

import importlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
REGISTRY = RESULTS / "registry.json"
DATA_ROOT = ROOT / "datasets" / "extracted" / "BBBC039"

ALGORITHMS = {
    "A — Otsu + connected components (baseline)": ("cytoquant.segmentation.algorithm_a", "configs/frozen/A.yaml"),
    "B — Watershed, fixed defaults": ("cytoquant.segmentation.algorithm_b", "configs/frozen/B.yaml"),
    "C — Optimized classical (tuned on training)": ("cytoquant.segmentation.algorithm_c", "configs/frozen/C.yaml"),
}

CSS = """
<style>
  .block-container {padding-top: 1.6rem; max-width: 1400px;}
  h1, h2, h3 {letter-spacing: 0.2px;}
  h1 {font-weight: 650; border-bottom: 1px solid #1f2b44; padding-bottom: .4rem;}
  [data-testid="stMetricValue"] {font-variant-numeric: tabular-nums; color: #7fe3e4;}
  [data-testid="stMetricLabel"] {color: #9fb0c8;}
  .cq-note {border-left: 3px solid #2ec4c6; background: #101a2c; padding: .6rem .9rem;
            border-radius: 4px; color: #c7d3e3; font-size: .92rem; margin: .4rem 0 1rem 0;}
  .cq-warn {border-left: 3px solid #e0b341; background: #1d1a10; padding: .6rem .9rem;
            border-radius: 4px; color: #eadbb0; font-size: .92rem; margin: .4rem 0 1rem 0;}
  .cq-src {color: #7d8ca3; font-size: .78rem; font-family: ui-monospace, Consolas, monospace;}
  .cq-legend span {display:inline-block; margin-right: 1.1rem; font-size: .85rem;}
  .cq-sw {display:inline-block; width:.8rem; height:.8rem; border-radius:2px; margin-right:.35rem;
          vertical-align:-1px;}
</style>
"""

DISCLAIMER = ("Research and educational software. Not clinically validated; not for diagnostic use or "
              "patient-care decisions. Measurements are in pixels (no spatial calibration).")


def note(text: str, kind: str = "note") -> str:
    return f'<div class="cq-{kind}">{text}</div>'


def source(path: str | Path) -> str:
    p = Path(path)
    try:
        p = p.relative_to(ROOT)
    except ValueError:
        pass
    return f'<div class="cq-src">source: {p.as_posix()}</div>'


def legend() -> str:
    items = [("#00e5e5", "correct (IoU ≥ 0.5)"), ("#ff33cc", "false positive"), ("#ffd91a", "missed nucleus")]
    return '<div class="cq-legend">' + "".join(
        f'<span><span class="cq-sw" style="background:{c}"></span>{t}</span>' for c, t in items) + "</div>"


def load_registry() -> dict | None:
    if not REGISTRY.exists():
        return None
    return json.loads(REGISTRY.read_text())


def load_json(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text())


def load_csv(rel: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / rel)


def get_algorithm(label: str):
    mod_name, cfg_rel = ALGORITHMS[label]
    mod = importlib.import_module(mod_name)
    cfg_path = ROOT / cfg_rel
    params = yaml.safe_load(cfg_path.read_text()).get("params", {}) if cfg_path.exists() else {}
    return mod, {**getattr(mod, "DEFAULT_CONFIG", {}), **(params or {})}, cfg_path.exists()


def rgb_uint8(rgb: np.ndarray) -> np.ndarray:
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def blend(base: np.ndarray, overlay: np.ndarray, alpha: float) -> np.ndarray:
    """Overlay pixels that differ from the base are blended with opacity alpha."""
    diff = np.any(np.abs(overlay - base) > 1e-6, axis=-1, keepdims=True)
    return np.where(diff, (1 - alpha) * base + alpha * overlay, base)
