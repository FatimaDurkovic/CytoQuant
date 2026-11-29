"""CytoQuant — Overview page.  Run:  .venv\\Scripts\\streamlit run app.py"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))
from cytoquant.app_support import CSS, DISCLAIMER, load_json, load_registry, note, source  # noqa: E402

st.set_page_config(page_title="CytoQuant", page_icon="🔬", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

st.title("CytoQuant")
st.caption("Quantitative microscopy analysis and scientific benchmarking — nuclear segmentation (BBBC039)")
st.markdown(note(DISCLAIMER, "warn"), unsafe_allow_html=True)

reg = load_registry()

c1, c2 = st.columns([3, 2])
with c1:
    st.subheader("Research question")
    st.markdown(
        "To what extent can optimized computational image analysis improve the **accuracy**, **efficiency** "
        "and **reproducibility** of quantitative microscopy compared with a conventional thresholding method?")
    st.subheader("Methodology")
    st.markdown(
        "- **Data:** BBBC039 v1 — Hoechst-stained U2OS nuclei with manual instance masks; official "
        "training / validation / test splits preserved.\n"
        "- **Algorithms:** A = global Otsu + connected components (baseline); B = background subtraction + "
        "marker-controlled watershed with fixed defaults; C = same building blocks with parameters chosen by "
        "seeded random search on the **training** split only; D = Cellpose `nuclei` model (external reference, "
        "possibly contaminated).\n"
        "- **Protocol:** validation used only to compare and develop; each frozen configuration evaluated "
        "**once** on the held-out test split.\n"
        "- **Metrics:** one-to-one IoU ≥ 0.5 matching (precision, recall, F1), F1 across IoU 0.50–0.95, "
        "foreground Dice, split/merge errors, counting error, morphology error; 95% image-level bootstrap CIs.\n"
        "- **Pre-registered sensitivity analysis:** ground-truth objects < 30 px ignored (decided before any "
        "algorithm was evaluated).")
with c2:
    st.subheader("Dataset (from audit)")
    audit_path = "results/audit_bbbc039/audit.json"
    try:
        audit = load_json(audit_path)
        ps = audit["per_split"]
        df = pd.DataFrame({s: {"images": int(v["n_images"]), "nuclei": int(v["n_nuclei"])} for s, v in ps.items()}).T
        df.loc["total"] = df.sum()
        st.dataframe(df, width="stretch")
        st.markdown(f"{audit['n_plates_total']} plates · 520×696 px · 12-bit data in 16-bit TIFF · "
                    "CC0 license", unsafe_allow_html=True)
        st.markdown(source(audit_path), unsafe_allow_html=True)
    except FileNotFoundError:
        st.info("Run scripts/audit_bbbc039.py to generate the dataset audit.")

st.subheader("Latest verified held-out test results")
if not reg or not reg.get("test_runs"):
    st.markdown(note("No frozen test-set results registered yet. Results appear here only after "
                     "scripts/build_registry.py has indexed saved benchmark files."), unsafe_allow_html=True)
else:
    rows = []
    for algo, run in sorted(reg["test_runs"].items()):
        s = load_json(f"{run}/summary.json")
        p = s["primary"]
        rows.append({"Algorithm": algo, "Images": p["n_images"], "GT nuclei": p["n_gt_objects"],
                     "Precision": p["precision"], "Recall": p["recall"], "F1 (IoU≥0.5)": p["f1"],
                     "F1 (IoU .50–.95)": p["f1_mean_over_iou_0.50_0.95"], "Dice": p["fg_dice_image_mean"],
                     "Count MAE": p["count_mae"], "Run ID": s["run_id"]})
    st.dataframe(pd.DataFrame(rows).style.format(precision=3), width="stretch", hide_index=True)
    if any(k.startswith("D") for k in reg["test_runs"]):
        st.markdown(note("<b>D = Cellpose</b> (external pretrained model, not a CytoQuant method). Its published "
                         "training data included BBBC039, so it may have seen these test images: treat D as a "
                         "best-case reference, not evidence of generalization. See "
                         "docs/EXTERNAL_MODEL_CONTAMINATION.md.", "warn"), unsafe_allow_html=True)
    st.markdown(source("results/registry.json"), unsafe_allow_html=True)

st.divider()
st.caption("Navigate with the sidebar: Image Analysis · Ground-Truth Comparison · Benchmarks · "
           "Failure Analysis · Research Reports.  Citation: BBBC039v1, Caicedo et al.; Ljosa et al., "
           "Nature Methods 2012.")
