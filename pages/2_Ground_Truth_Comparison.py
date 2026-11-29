"""Side-by-side ground truth vs saved predictions of a registered benchmark run."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from cytoquant.app_support import (CSS, DATA_ROOT, ROOT, blend, legend, load_json, load_registry,  # noqa: E402
                                   note, rgb_uint8, source)
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, load_mask  # noqa: E402
from cytoquant.visualization.overlays import error_overlay, outline_overlay, to_display  # noqa: E402

st.set_page_config(page_title="CytoQuant · Ground truth", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.title("Ground-truth comparison")

reg = load_registry()
runs = {}
if reg:
    for k in ("test_runs", "validation_runs"):
        for algo, r in reg.get(k, {}).items():
            runs[f"{algo} · {k.split('_')[0]} · {Path(r).name}"] = r
if not runs:
    st.markdown(note("No registered benchmark runs yet."), unsafe_allow_html=True)
    st.stop()

with st.sidebar:
    run_label = st.selectbox("Benchmark run", list(runs))
    run = runs[run_label]
    per = pd.read_csv(ROOT / run / "per_image.csv")
    order = st.radio("Order images by", ["worst F1 first", "best F1 first", "name"])
    if order != "name":
        per = per.sort_values("f1", ascending=order.startswith("best"), na_position="first")
    stem = st.selectbox("Image", per.stem, format_func=lambda s: s[8:20])
    alpha = st.slider("Overlay opacity", 0.0, 1.0, 0.9, 0.05)

r = per.set_index("stem").loc[stem]
P = BBBC039Paths(DATA_ROOT)
img, gt = load_image(P, stem), load_mask(P, stem)
pred_file = ROOT / run / "predictions" / f"{stem}.npz"
if not pred_file.exists():
    st.error("Saved predictions for this run are not on disk (they are git-ignored). Re-run the benchmark script.")
    st.stop()
pred = np.load(pred_file)["labels"]

m = st.columns(7)
for col, (lab, val) in zip(m, [("GT nuclei", int(r.gt_count)), ("Predicted", int(r.pred_count)), ("TP", int(r.tp)),
                               ("FP", int(r.fp)), ("FN (missed)", int(r.fn)), ("Merges", int(r.n_merge_pred)),
                               ("Splits", int(r.n_split_gt))]):
    col.metric(lab, val)
st.markdown(f"Image F1 = **{r.f1:.3f}** · foreground Dice = **{r.fg_dice:.3f}** · "
            f"mean matched IoU = **{r.mean_matched_iou:.3f}**", unsafe_allow_html=True)

base = np.dstack([to_display(img)] * 3)
tabs = st.tabs(["Errors overlay", "Ground truth", "Prediction", "Original"])
views = [blend(base, error_overlay(img, gt, pred), alpha),
         blend(base, outline_overlay(img, gt), alpha),
         blend(base, outline_overlay(img, pred, (0.18, 0.9, 0.9)), alpha), base]
for tab, v in zip(tabs, views):
    with tab:
        fig = px.imshow(rgb_uint8(v)).update_layout(margin=dict(l=0, r=0, t=0, b=0), height=640)
        st.plotly_chart(fig.update_xaxes(visible=False).update_yaxes(visible=False), width="stretch")
st.markdown(legend(), unsafe_allow_html=True)
st.caption("Merges: one prediction covering ≥2 GT nuclei (each ≥50% inside). Splits: a GT nucleus with ≥2 predicted "
           "fragments (each ≥50% inside it and covering ≥10% of it).")
st.markdown(source(f"{run}/per_image.csv") + source(f"{run}/predictions/{stem}.npz"), unsafe_allow_html=True)
s = load_json(f"{run}/summary.json")
with st.expander("Run configuration"):
    st.json({k: s[k] for k in ["run_id", "split", "algorithm", "algorithm_version", "config_file", "config_sha256", "params"]})
