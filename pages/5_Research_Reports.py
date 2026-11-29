"""Reports, figures, data exports and verified achievement statements."""
import json
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from cytoquant.app_support import CSS, ROOT, load_registry, note, source  # noqa: E402

st.set_page_config(page_title="CytoQuant · Reports", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.title("Research reports")
reg = load_registry() or {}


def dl(path: Path, label: str | None = None):
    if path.exists() and path.is_file():
        st.download_button(label or path.name, path.read_bytes(), path.name, key=str(path))


st.subheader("Verified achievement statements")
stm = ROOT / "reports" / "achievements.json"
if stm.exists():
    data = json.loads(stm.read_text(encoding="utf-8"))
    st.markdown(note(data["disclaimer"]), unsafe_allow_html=True)
    for s in data["statements"]:
        st.markdown(f"- {s['text']}")
        st.caption(f"run: {s['run_id']} · split: {s['split']} · n = {s['sample_size']} · config: {s['config']} · "
                   f"baseline: {s.get('baseline_run', '—')} · raw: {s['raw_results']}")
    dl(stm, "achievements.json")
    dl(ROOT / "reports" / "achievements.md", "achievements.md")
else:
    st.markdown(note("Not generated yet (scripts/generate_achievements.py)."), unsafe_allow_html=True)

st.subheader("Technical report and audit")
for f in ["reports/technical_report.md", "reports/failure_analysis.md", "DATASET_AUDIT.md", "EXPERIMENT_LOG.csv"]:
    dl(ROOT / f)

st.subheader("Figures")
figs = sorted((ROOT / "reports" / "figures").glob("*.png"))
sel = st.selectbox("Figure", figs, format_func=lambda p: p.name) if figs else None
if sel:
    st.image(str(sel), width="stretch")
    dl(sel)

st.subheader("Benchmark data (JSON / CSV) and configurations")
for algo, run in sorted(reg.get("test_runs", {}).items()):
    with st.expander(f"Test run — {algo}: {Path(run).name}"):
        for f in ["summary.json", "per_image.csv", "config.yaml", "environment.json",
                  "morphology/objects_pred.csv", "morphology/accuracy.json"]:
            dl(ROOT / run / f, f)
        st.markdown(source(run), unsafe_allow_html=True)
for f in sorted((ROOT / "configs").rglob("*.yaml")):
    dl(f, f"config: {f.relative_to(ROOT).as_posix()}")
