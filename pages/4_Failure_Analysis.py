"""Failure analysis: the worst cases, not just the successes."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from cytoquant.app_support import CSS, DATA_ROOT, ROOT, legend, load_registry, note, rgb_uint8, source  # noqa: E402
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, load_mask  # noqa: E402
from cytoquant.visualization.overlays import error_overlay  # noqa: E402

st.set_page_config(page_title="CytoQuant · Failure analysis", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.title("Failure analysis")
reg = load_registry()
if not reg or not reg.get("test_runs"):
    st.markdown(note("No registered test-set results yet."), unsafe_allow_html=True)
    st.stop()

algo = st.sidebar.selectbox("Algorithm (test split)", sorted(reg["test_runs"]))
run = reg["test_runs"][algo]
per = pd.read_csv(ROOT / run / "per_image.csv")
audit = pd.read_csv(ROOT / "results/audit_bbbc039/per_image.csv")[["stem", "int_p01", "int_p99", "int_max"]]
per = per.merge(audit, on="stem", how="left")
per["contrast"] = per.int_p99 - per.int_p01
per["abs_count_error"] = per.count_error.abs()

CATS = {
    "Most missed nuclei (FN)": ("fn", False),
    "Most false detections (FP)": ("fp", False),
    "Most merged predictions": ("n_merge_pred", False),
    "Most split nuclei": ("n_split_gt", False),
    "Lowest F1": ("f1", True),
    "Largest counting error": ("abs_count_error", False),
    "Lowest-contrast images": ("contrast", True),
    "Highest-density images": ("gt_count", False),
}
cat = st.sidebar.radio("Failure category", list(CATS))
col, asc = CATS[cat]
top = per.sort_values(col, ascending=asc, na_position="first").head(8)
st.markdown(note(f"Showing the 8 images ranked by <b>{cat.lower()}</b> for algorithm {algo}. "
                 "Contrast = p99 − p1 of raw intensity (from the dataset audit)."), unsafe_allow_html=True)
st.dataframe(top[["stem", "gt_count", "pred_count", "tp", "fp", "fn", "f1", "n_merge_pred", "n_split_gt",
                  "count_error", "contrast"]].round(3), width="stretch", hide_index=True)
stem = st.selectbox("Inspect image", top.stem, format_func=lambda s: s[8:20])
P = BBBC039Paths(DATA_ROOT)
pf = ROOT / run / "predictions" / f"{stem}.npz"
if pf.exists():
    img, gt = load_image(P, stem), load_mask(P, stem)
    fig = px.imshow(rgb_uint8(error_overlay(img, gt, np.load(pf)["labels"])))
    st.plotly_chart(fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=640)
                    .update_xaxes(visible=False).update_yaxes(visible=False), width="stretch")
    st.markdown(legend(), unsafe_allow_html=True)
else:
    st.warning("Predictions not on disk for this run (git-ignored); re-run the benchmark script.")

st.subheader("Does difficulty depend on density or contrast?")
c1, c2 = st.columns(2)
c1.plotly_chart(px.scatter(per, x="gt_count", y="f1", hover_name="stem", title="Image F1 vs nuclei per image",
                           color_discrete_sequence=["#2ec4c6"]), width="stretch")
c2.plotly_chart(px.scatter(per, x="contrast", y="f1", hover_name="stem", title="Image F1 vs contrast (p99 − p1)",
                           color_discrete_sequence=["#5aa9e6"], log_x=True), width="stretch")
fa = ROOT / "reports" / "failure_analysis.md"
if fa.exists():
    st.subheader("Written failure analysis")
    st.markdown(fa.read_text(encoding="utf-8"))
st.markdown(source(f"{run}/per_image.csv"), unsafe_allow_html=True)
