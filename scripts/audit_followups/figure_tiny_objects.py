import sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, "src")
from pathlib import Path
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, load_mask, read_split
from skimage.segmentation import find_boundaries
P = BBBC039Paths(Path("datasets/extracted/BBBC039"))
rng = np.random.default_rng(0); picks=[]
for st in read_split(P, "training"):
    lab = load_mask(P, st); a = np.bincount(lab.ravel())
    for i in np.where((a>0)&(a<30))[0]:
        if i==0: continue
        ys, xs = np.where(lab==i); cy, cx = int(ys.mean()), int(xs.mean())
        if 30<cy<490 and 30<cx<666: picks.append((st,i,cy,cx,a[i]))
sel = [picks[k] for k in rng.choice(len(picks), 12, replace=False)]
fig, axs = plt.subplots(3, 4, figsize=(11, 8.5), facecolor="#0b1220")
for ax,(st,i,cy,cx,ar) in zip(axs.ravel(), sel):
    img = load_image(P, st).astype(float); lab = load_mask(P, st)
    crop = img[cy-30:cy+30, cx-30:cx+30]; lc = lab[cy-30:cy+30, cx-30:cx+30]
    lo, hi = np.percentile(img,[1,99.5]); g = np.clip((crop-lo)/(hi-lo),0,1)
    rgb = np.dstack([g,g,g]); rgb[find_boundaries(lc,mode="inner")&(lc!=i)] = (0.1,0.85,0.85)
    rgb[lc==i] = (1.0,0.35,0.2)
    ax.imshow(rgb, interpolation="nearest"); ax.set_title(f"{ar} px  ({st[8:14]})", color="w", fontsize=9); ax.axis("off")
fig.suptitle("BBBC039 training split: random ground-truth objects < 30 px (orange), other nuclei outlined (cyan)", color="w", fontsize=10)
plt.tight_layout(); plt.savefig("reports/figures/audit_tiny_gt_objects.png", dpi=110, facecolor=fig.get_facecolor())
