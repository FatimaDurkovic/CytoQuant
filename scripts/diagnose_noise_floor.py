"""Reproduce the noise-floor diagnosis in docs/ROBUSTNESS_FINDING_C_NOISE_FLOOR.md (diagnostic only)."""
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cytoquant.benchmarking.metrics import evaluate_image  # noqa: E402
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, load_mask, read_split  # noqa: E402
from cytoquant.robustness.perturbations import perturb  # noqa: E402
from cytoquant.segmentation import algorithm_b as B, algorithm_c as C, classical as K  # noqa: E402

P = BBBC039Paths(ROOT / "datasets" / "extracted" / "BBBC039")
st = read_split(P, "validation")[5]
img, gt = load_image(P, st), load_mask(P, st)
pc = {**C.DEFAULT_CONFIG, **yaml.safe_load((ROOT / "configs/frozen/C.yaml").read_text())["params"]}
pb = B.DEFAULT_CONFIG
for lvl in [0, 0.05, 0.10]:
    x = img if lvl == 0 else perturb(img, "gaussian_noise", lvl, 7)
    for name, p in [("B", pb), ("C", pc)]:
        pre = K.preprocess(x, p)
        t, info = K.threshold(pre, p)
        print(f"noise {lvl:.2f} {name}: rule {info['t_method']:.1f} floor {info['t_floor']:.1f} "
              f"active {info['floor_active']} nucleus median {np.median(pre[gt > 0]):.1f} "
              f"F1 {evaluate_image(gt, K.run_pipeline(x, p))['f1']:.3f}")
x = perturb(img, "gaussian_noise", 0.05, 7)
for lab, ov in [("C + noise_k 5", {"noise_k": 5.0}), ("C + sigma 1", {"sigma": 1.0})]:
    print(lab, round(evaluate_image(gt, K.run_pipeline(x, {**pc, **ov}))["f1"], 3))
