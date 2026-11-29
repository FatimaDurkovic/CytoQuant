import sys, numpy as np
sys.path.insert(0, "src")
from pathlib import Path
from imageio.v3 import imread
from skimage.measure import label, regionprops
from scipy import ndimage as ndi
P = Path("datasets/extracted/BBBC039/masks")
tot4=tot8=t4=t8=0; adj=0; ntiny=0; areas=[]
for p in sorted(P.glob("*.png")):
    m = imread(p)[..., 0]
    l4 = np.zeros(m.shape, int); l8 = np.zeros(m.shape, int)
    for v in np.unique(m)[1:]:
        a = label(m==v, connectivity=1); b = label(m==v, connectivity=2)
        tot4 += a.max(); tot8 += b.max()
        s4 = np.bincount(a.ravel())[1:]; s8 = np.bincount(b.ravel())[1:]
        t4 += (s4<30).sum(); t8 += (s8<30).sum()
        # tiny 8-conn objects: does it touch a different-colour nucleus?
        for r in regionprops(b):
            if r.area < 30:
                ntiny += 1; areas.append(r.area)
                obj = b==r.label; ring = ndi.binary_dilation(obj) & ~obj
                if (m[ring] > 0).any(): adj += 1
print(f"4-conn objects {tot4}, tiny {t4}; 8-conn objects {tot8}, tiny {t8}")
print(f"tiny (8-conn) touching another nucleus: {adj}/{ntiny}; area quantiles", np.percentile(areas,[10,50,90]))
