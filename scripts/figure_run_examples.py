"""Figure: GT outlines vs prediction errors for a typical, the worst and selected images of a run.

Usage: python scripts/figure_run_examples.py results/<run_id> [stem_fragment ...]
Without fragments it shows the median-F1 image and the two lowest-F1 images (worst cases included
on purpose: we never show only successes).
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, load_mask  # noqa: E402
from cytoquant.visualization.overlays import error_overlay, outline_overlay  # noqa: E402

run = Path(sys.argv[1])
df = pd.read_csv(run / "per_image.csv")
if len(sys.argv) > 2:
    picks = [df[df.stem.str.contains(f)].iloc[0] for f in sys.argv[2:]]
else:
    ok = df.dropna(subset=["f1"]).sort_values("f1")
    picks = [ok.iloc[len(ok) // 2], ok.iloc[0], ok.iloc[1]]
P = BBBC039Paths(ROOT / "datasets" / "extracted" / "BBBC039")
fig, axs = plt.subplots(len(picks), 2, figsize=(13, 4.7 * len(picks)), facecolor="#0b1220")
axs = np.atleast_2d(axs)
for row, r in zip(axs, picks):
    img, gt = load_image(P, r.stem), load_mask(P, r.stem)
    pred = np.load(run / "predictions" / f"{r.stem}.npz")["labels"]
    row[0].imshow(outline_overlay(img, gt))
    row[0].set_title(f"{r.stem[8:18]}  ground truth: {r.gt_count} nuclei", color="w", fontsize=10)
    row[1].imshow(error_overlay(img, gt, pred))
    row[1].set_title(f"pred {r.pred_count} | TP {r.tp}  FP {r.fp}  FN {r.fn} | F1 {r.f1:.2f}  merges {r.n_merge_pred}",
                     color="w", fontsize=10)
    for a in row:
        a.axis("off")
fig.suptitle(f"{run.name}\ncyan = correct (IoU≥0.5)   magenta = false positive   yellow = missed nucleus",
             color="w", fontsize=11)
plt.tight_layout()
out = ROOT / "reports" / "figures" / f"{run.name}_examples{'_' + '_'.join(sys.argv[2:]) if len(sys.argv) > 2 else ''}.png"
plt.savefig(out, dpi=90, facecolor=fig.get_facecolor())
print(out)
