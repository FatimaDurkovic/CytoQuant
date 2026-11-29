"""Scientific benchmark results — read exclusively from registered result files."""
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from cytoquant.app_support import CSS, ROOT, load_json, load_registry, note, source  # noqa: E402

st.set_page_config(page_title="CytoQuant · Benchmarks", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.title("Scientific benchmarks")

reg = load_registry()
if not reg or not reg.get("test_runs"):
    st.markdown(note("No registered test-set results yet."), unsafe_allow_html=True)
    st.stop()

PAL = {"A": "#8a94a6", "B": "#5aa9e6", "C": "#2ec4c6", "D": "#e0b341"}
analysis = st.radio("Analysis", ["Primary (unmodified ground truth)", "Sensitivity (GT objects < 30 px ignored)"],
                    horizontal=True)
key = "primary" if analysis.startswith("Primary") else "sensitivity_gt_min_area_30px"

rows, cis = [], {}
for algo, run in sorted(reg["test_runs"].items()):
    s = load_json(f"{run}/summary.json")
    p = s[key]
    rows.append({"Algorithm": algo, "Images": p["n_images"], "GT nuclei": p["n_gt_objects"],
                 "Predicted": p["n_pred_objects"], "TP": p["tp"], "FP": p["fp"], "FN": p["fn"],
                 "Precision": p["precision"], "Recall": p["recall"], "F1": p["f1"],
                 "F1 IoU .50–.95": p["f1_mean_over_iou_0.50_0.95"], "Dice": p["fg_dice_image_mean"],
                 "Count MAE": p["count_mae"], "Count bias": p["count_bias"], "MAPE %": p["count_mape_pct"],
                 "Merges": p["n_merge_pred"], "Splits": p["n_split_gt"]})
    cis[algo] = p["ci95"]
df = pd.DataFrame(rows)
st.subheader("Held-out test split")
st.dataframe(df.style.format(precision=3), width="stretch", hide_index=True)
st.markdown(source("results/registry.json → test_runs/*/summary.json"), unsafe_allow_html=True)

c1, c2 = st.columns(2)
for col, metrics, title in [(c1, ["precision", "recall", "f1"], "Detection (IoU ≥ 0.5) with 95% CI"),
                            (c2, ["count_mae"], "Counting error (MAE, nuclei/image) with 95% CI")]:
    fig = go.Figure()
    for algo, run in sorted(reg["test_runs"].items()):
        p = load_json(f"{run}/summary.json")[key]
        vals = [p[m] for m in metrics]
        lo = [vals[i] - cis[algo][m][0] for i, m in enumerate(metrics)]
        hi = [cis[algo][m][1] - vals[i] for i, m in enumerate(metrics)]
        fig.add_bar(name=algo, x=[m.replace("_", " ") for m in metrics], y=vals, marker_color=PAL.get(algo[0], "#999"),
                    error_y=dict(type="data", symmetric=False, array=hi, arrayminus=lo, color="#c7d3e3"))
    fig.update_layout(title=title, barmode="group", height=380, margin=dict(t=50, b=10),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", legend_title="Algorithm")
    col.plotly_chart(fig, width="stretch")
st.caption("CIs: percentile bootstrap over images (2000 resamples, seed 0). Micro-averaged detection metrics.")

st.subheader("Baseline vs optimized comparisons (paired, same images)")
for name, path in sorted(reg.get("comparisons", {}).items()):
    if ("sens" in name) != (key != "primary"):
        continue
    with st.expander(name, expanded=name.startswith("A_otsu_cc_vs_C")):
        st.markdown((ROOT / path / "comparison.md").read_text(encoding="utf-8").split("\n", 2)[2])
        st.markdown(source(f"{path}/comparison.csv"), unsafe_allow_html=True)

if reg.get("morphology"):
    st.subheader("Morphological accuracy (matched pairs, border objects excluded)")
    mrows = []
    for algo, path in sorted(reg["morphology"].items()):
        acc = load_json(path)
        for f, v in acc["features"].items():
            mrows.append({"Algorithm": algo, "Feature": f, "Pairs": acc["n_pairs_evaluated"],
                          "Median |error| %": v["median_abs_pct_error"], "Mean signed error": v["mean_signed_error"],
                          "Pearson r": v["pearson_r"]})
    st.dataframe(pd.DataFrame(mrows).style.format(precision=3), width="stretch", hide_index=True)

if reg.get("timing"):
    st.subheader("Computational efficiency")
    t = load_json(reg["timing"])
    st.dataframe(pd.DataFrame(t["algorithms"]).T.style.format(precision=4), width="stretch")
    st.caption(t.get("protocol", ""))
    st.markdown(source(reg["timing"]), unsafe_allow_html=True)

if reg.get("robustness"):
    st.subheader("Robustness to controlled perturbations (validation images)")
    rs = pd.read_csv(ROOT / reg["robustness"] / "summary.csv")
    kinds = [k for k in rs.perturbation.unique() if k != "none"]
    kind = st.selectbox("Perturbation", kinds)
    fig = go.Figure()
    for algo in sorted(rs.algorithm.unique()):
        d = rs[(rs.algorithm == algo) & (rs.perturbation.isin([kind, "none"]))].sort_values("level_index")
        fig.add_scatter(x=d.level_index, y=d.f1, mode="lines+markers", name=algo, line=dict(color=PAL.get(algo[0], "#999")))
    fig.update_layout(xaxis_title="severity level (0 = unmodified)", yaxis_title="F1 (IoU ≥ 0.5)", height=360,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, width="stretch")
    st.markdown(source(f"{reg['robustness']}/summary.csv"), unsafe_allow_html=True)

if reg.get("ablation"):
    st.subheader("Ablation (Algorithm C, validation split)")
    ab = pd.read_csv(ROOT / reg["ablation"] / "ablation.csv")
    st.dataframe(ab.style.format(precision=4), width="stretch", hide_index=True)
    st.markdown(source(f"{reg['ablation']}/ablation.csv"), unsafe_allow_html=True)

if reg.get("txlpbc_detection"):
    st.subheader("Secondary task: TXL-PBC blood-cell detection (bounding boxes, test split)")
    d = load_json(f"{reg['txlpbc_detection']}/summary.json")
    st.markdown(note(f"Separate task — boxes, not masks. Classical detector, frozen config, run once. "
                     f"mAP@0.5 = <b>{d['mAP50']:.3f}</b> (95% CI {d['mAP50_ci95'][0]:.3f}–{d['mAP50_ci95'][1]:.3f}), "
                     f"mAP@[.5:.95] = {d['mAP50_95']:.3f}; {d['n_images']} images, {d['n_gt_boxes']} boxes."),
                unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.dataframe(pd.DataFrame(d["per_class"]).T.style.format(precision=3), width="stretch")
    c2.dataframe(pd.DataFrame(d["by_source"]).T.style.format(precision=3), width="stretch")
    st.markdown(source(f"{reg['txlpbc_detection']}/summary.json"), unsafe_allow_html=True)

with st.expander("Algorithm configurations (frozen)"):
    for algo, run in sorted(reg["test_runs"].items()):
        s = load_json(f"{run}/summary.json")
        st.markdown(f"**{algo}** — `{s['config_file']}` sha256 `{s['config_sha256'][:16]}…`")
        st.json(s["params"])
