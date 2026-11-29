import sys, numpy as np, pandas as pd
sys.path.insert(0, "src")
from pathlib import Path
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, load_mask
from skimage.segmentation import clear_border
df = pd.read_csv("results/audit_bbbc039/per_image.csv")
P = BBBC039Paths(Path("datasets/extracted/BBBC039"))
print("zero-nuclei images:"); z = df[df.n_nuclei==0]
for _, r in z.iterrows():
    img = load_image(P, r.stem); print(f"  {r.split} {r.stem[:20]} p99={r.int_p99:.0f} max={r.int_max} mean={r.int_mean:.1f}")
print("low-count (<20):", df[(df.n_nuclei>0)&(df.n_nuclei<20)][["split","n_nuclei","int_p99"]].values.tolist())
print("median p99 of all:", df.int_p99.median())
tiny_border=tiny=0; sat=0
for st in df.stem:
    lab = load_mask(P, st); a = np.bincount(lab.ravel()); ids = np.where((a<30)&(a>0))[0]; ids=ids[ids>0]
    inner = clear_border(lab); tiny += len(ids); tiny_border += sum(1 for i in ids if not (inner==i).any())
    sat += int((load_image(P, st)==4095).any())
print(f"tiny objects {tiny}, of which touch border {tiny_border}")
print("images with any pixel at 4095:", sat)
print("bit depth check: max over all =", df.int_max.max())
