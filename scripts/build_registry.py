"""Index the official result files the app and reports may display -> results/registry.json.

Official = test-split runs made from configs/frozen/ (one per algorithm: if an algorithm was run on
test more than once, ALL runs are listed under test_runs_all and the earliest is official, so a
later "better" rerun can never silently replace the first held-out result).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
LETTER = {"A_otsu_cc": "A", "B_watershed": "B", "C_optimized": "C", "D_cellpose_nuclei": "D"}


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def main():
    reg = {"test_runs": {}, "test_runs_all": {}, "validation_runs": {}, "comparisons": {}, "morphology": {}}
    for s in sorted(RES.glob("*/summary.json")):
        d = json.loads(s.read_text())
        if "algorithm" not in d:
            continue
        label = f"{LETTER.get(d['algorithm'], '?')} · {d['algorithm']}"
        run = rel(s.parent)
        if d["split"] == "test":
            if not d["config_file"].startswith("configs/frozen/"):
                continue
            reg["test_runs_all"].setdefault(label, []).append(run)
            reg["test_runs"].setdefault(label, run)  # earliest (sorted by timestamp) is official
            acc = s.parent / "morphology" / "accuracy.json"
            if acc.exists() and reg["test_runs"][label] == run:
                reg["morphology"][label] = rel(acc)
        elif d["split"] == "validation":
            reg["validation_runs"][label] = run  # latest validation run
    for c in sorted((RES / "comparisons").glob("*/comparison.csv")):
        reg["comparisons"][c.parent.name] = rel(c.parent)
    for key, pattern in [("robustness", "robustness_*"), ("ablation", "ablation_C_validation_*"),
                         ("tuning", "tuning_C_*")]:
        found = sorted(RES.glob(pattern))
        if found:
            reg[key] = rel(found[-1])
    timing = sorted(RES.glob("timing_*.json"))
    if timing:
        reg["timing"] = rel(timing[-1])
    reg["audit"] = {"BBBC039": "results/audit_bbbc039/audit.json", "TXL-PBC": "results/audit_txlpbc/audit.json"}
    det = sorted(RES.glob("txlpbc_detection_test_*"))
    if det:
        reg["txlpbc_detection"] = rel(det[0])
    (RES / "registry.json").write_text(json.dumps(reg, indent=2))
    print(json.dumps(reg, indent=1))


if __name__ == "__main__":
    main()
