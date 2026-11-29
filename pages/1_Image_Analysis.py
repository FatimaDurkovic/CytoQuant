"""Interactive analysis of one image (upload or dataset example)."""
import io
import sys
import time
from pathlib import Path

import numpy as np
import plotly.express as px
import streamlit as st
from imageio.v3 import imwrite

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from cytoquant.app_support import (ALGORITHMS, CSS, DATA_ROOT, DISCLAIMER, get_algorithm, note,  # noqa: E402
                                   rgb_uint8)
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, read_split  # noqa: E402
from cytoquant.ingestion.generic import read_bytes  # noqa: E402
from cytoquant.morphology.features import image_summary, object_features  # noqa: E402
from cytoquant.visualization.overlays import outline_overlay  # noqa: E402

st.set_page_config(page_title="CytoQuant · Image Analysis", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.title("Image analysis")
st.markdown(note("Interactive exploration. Results on this page are <b>not</b> benchmark results: "
                 "parameter changes here are not validated. " + DISCLAIMER, "warn"), unsafe_allow_html=True)

with st.sidebar:
    st.header("Input")
    source_kind = st.radio("Image source", ["BBBC039 example", "Upload"], horizontal=True)
    img = None
    if source_kind == "Upload":
        up = st.file_uploader("PNG, TIFF or JPEG (single 2-D image)", type=["png", "tif", "tiff", "jpg", "jpeg"])
        channel = st.selectbox("Channel (multi-channel files)", ["auto", "mean", 0, 1, 2])
        if up is not None:
            try:
                li = read_bytes(up.getvalue(), up.name, channel)
                img, name = li.data, up.name
                for w in li.warnings:
                    st.warning(w)
                st.caption(f"{li.original_shape} → {li.data.shape}, {li.dtype}, {li.channel_used}, "
                           f"~{li.metadata['effective_bits']}-bit range")
            except ValueError as e:
                st.error(str(e))
    else:
        P = BBBC039Paths(DATA_ROOT)
        if (DATA_ROOT / "images").exists():
            split = st.selectbox("Split", ["validation", "training"])  # test images not offered for tuning
            stems = read_split(P, split)
            stem = st.selectbox("Image", stems, format_func=lambda s: s[8:20])
            img, name = load_image(P, stem), stem
        else:
            st.info("BBBC039 not found locally; upload an image instead.")

    st.header("Algorithm")
    algo_label = st.selectbox("Pipeline", list(ALGORITHMS))
    mod, params, frozen = get_algorithm(algo_label)
    st.caption("Frozen configuration loaded." if frozen else "Frozen config not found: using defaults.")
    if not algo_label.startswith("A"):
        with st.expander("Adjust parameters", expanded=False):
            params = dict(params)
            params["sigma"] = st.slider("Gaussian smoothing σ (px)", 0.0, 4.0, float(params.get("sigma", 1.0)), 0.5)
            params["tophat_radius"] = st.slider("Background top-hat radius (px, 0 = off)", 0, 80,
                                                int(params.get("tophat_radius", 40)), 5)
            params["noise_k"] = st.slider("Noise floor (× noise SD)", 0.0, 10.0, float(params.get("noise_k", 5.0)), 0.5)
            params["h"] = st.slider("Watershed marker depth h (px)", 0.5, 6.0, float(params.get("h", 2.0)), 0.5)
            params["min_size"] = st.slider("Minimum object area (px)", 0, 200, int(params.get("min_size", 30)), 5)

if img is None:
    st.info("Choose an example or upload an image to begin.")
    st.stop()

t0 = time.perf_counter()
labels = mod.segment(img, params)
elapsed = time.perf_counter() - t0
feats = object_features(labels, img)
summ = image_summary(feats, labels.shape)

m = st.columns(5)
m[0].metric("Objects", summ["object_count"])
m[1].metric("Density (/MPx)", f"{summ['density_per_megapixel']:.0f}")
m[2].metric("Median area (px²)", f"{summ['median_area']:.0f}" if summ["object_count"] else "—")
m[3].metric("Clark–Evans R", f"{summ['clark_evans_R']:.2f}" if summ["object_count"] > 1 else "—",
            help="≈1 random spacing, <1 clustered, >1 regular (no edge correction)")
m[4].metric("Segmentation time", f"{elapsed*1000:.0f} ms")

c1, c2 = st.columns(2)
disp = outline_overlay(img, np.zeros_like(labels))
ov = outline_overlay(img, labels, (0.18, 0.9, 0.9))
c1.plotly_chart(px.imshow(rgb_uint8(disp), title="Original (display contrast-stretched)")
                .update_layout(margin=dict(l=0, r=0, t=30, b=0), coloraxis_showscale=False)
                .update_xaxes(visible=False).update_yaxes(visible=False), width="stretch")
c2.plotly_chart(px.imshow(rgb_uint8(ov), title=f"Segmentation — {algo_label.split(' —')[0]}")
                .update_layout(margin=dict(l=0, r=0, t=30, b=0))
                .update_xaxes(visible=False).update_yaxes(visible=False), width="stretch")
st.caption("Scroll / drag on either image to zoom and pan. Analysis uses raw intensities; contrast stretch is for display only.")

st.subheader("Per-object measurements (nuclei, pixel units)")
show = feats.drop(columns=["centroid_y", "centroid_x"]).round(3) if len(feats) else feats
st.dataframe(show, width="stretch", height=300, hide_index=True)
if summ["object_count"] and feats.saturated.any():
    st.markdown(note(f"{int(feats.saturated.sum())} object(s) contain saturated pixels (4095): their mean "
                     "intensity is underestimated.", "warn"), unsafe_allow_html=True)
if len(feats):
    h1, h2 = st.columns(2)
    h1.plotly_chart(px.histogram(feats, x="area", nbins=40, title="Area distribution (px²)",
                                 color_discrete_sequence=["#2ec4c6"]), width="stretch")
    h2.plotly_chart(px.histogram(feats, x="circularity", nbins=40, title="Circularity distribution",
                                 color_discrete_sequence=["#5aa9e6"]), width="stretch")

d1, d2, d3 = st.columns(3)
d1.download_button("Object measurements (CSV)", feats.to_csv(index=False), f"{Path(name).stem}_objects.csv", "text/csv")
import pandas as pd  # noqa: E402
d2.download_button("Image summary (CSV)", pd.DataFrame([{"image": name, "algorithm": algo_label, **params, **summ}]).to_csv(index=False),
                   f"{Path(name).stem}_summary.csv", "text/csv")
buf = io.BytesIO()
imwrite(buf, labels.astype(np.uint16), extension=".png")
d3.download_button("Label image (16-bit PNG)", buf.getvalue(), f"{Path(name).stem}_labels.png", "image/png")
