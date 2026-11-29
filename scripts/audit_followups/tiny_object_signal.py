import sys, numpy as np, pandas as pd
sys.path.insert(0, "src")
from pathlib import Path
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, load_mask, SPLITS, read_split
P = BBBC039Paths(Path("datasets/extracted/BBBC039")); rows=[]
for s in SPLITS:
    for st in read_split(P, s):
        img = load_image(P, st).astype(float); lab = load_mask(P, st)
        bg = np.median(img[lab==0]); bgsd = img[lab==0].std()
        a = np.bincount(lab.ravel()); sums = np.bincount(lab.ravel(), weights=img.ravel())
        for i in range(1, len(a)):
            if a[i]: rows.append((s, i, a[i], (sums[i]/a[i]-bg)/(bgsd+1e-9)))
d = pd.DataFrame(rows, columns=["split","id","area","z"])
d["tiny"] = d.area<30
print(d.groupby("tiny").z.describe().round(2))
t = d[d.tiny]; print("tiny with signal z>3:", (t.z>3).sum(), "of", len(t))
print("per split tiny:", t.groupby("split").size().to_dict())
for thr in [30,50,100]: print(f"objects < {thr}px:", (d.area<thr).sum(), " of which z>3:", ((d.area<thr)&(d.z>3)).sum())
