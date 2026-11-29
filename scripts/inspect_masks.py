"""Exploratory check of how BBBC039 PNG masks encode nuclei (run before trusting any decoder).

Compares two decodings on a few masks:
  (a) every unique non-black RGB colour = one nucleus
  (b) connected components computed within each colour
If (a) and (b) disagree, some colours are reused for several separate nuclei.
"""
import sys
from pathlib import Path

import numpy as np
from imageio.v3 import imread
from skimage.measure import label

mask_dir = Path(sys.argv[1])
for p in sorted(mask_dir.glob("*.png"))[:5]:
    m = imread(p)
    print(f"\n{p.name}: shape={m.shape} dtype={m.dtype}")
    if m.ndim == 3:
        for c in range(m.shape[2]):
            u = np.unique(m[..., c])
            print(f"  channel {c}: {len(u)} unique values, min={u.min()} max={u.max()} first={u[:8]}")
        rgb = m[..., :3]
        colours, inv = np.unique(rgb.reshape(-1, 3), axis=0, return_inverse=True)
        inv = inv.reshape(rgb.shape[:2])
        bg = np.where((colours == 0).all(axis=1))[0]
        n_colours = len(colours) - len(bg)
        n_cc = 0
        for k in range(len(colours)):
            if k in bg:
                continue
            n_cc += label(inv == k, connectivity=1).max()
        print(f"  (a) non-black colours: {n_colours}   (b) per-colour components: {n_cc}")
        print(f"  colour examples: {colours[:6].tolist()}")
    else:
        u = np.unique(m)
        print(f"  {len(u)} unique values; label(m>0) gives {label(m > 0).max()} components")
