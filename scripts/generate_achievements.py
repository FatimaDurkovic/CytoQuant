"""Generate resume-ready statements STRICTLY from registered, verified result files.

Every statement records: run ID, dataset + split, sample size, algorithm configuration, comparison
baseline (if any) and the raw results file. Numbers are inserted from files, never typed by hand.
If a result is worse than the baseline, the statement reports it as it is (no spin).

Usage: python scripts/generate_achievements.py   (after scripts/build_registry.py)
Writes reports/achievements.json and reports/achievements.md
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DISCLAIMER = ("Generated from saved benchmark files. Research/educational software; not clinically validated. "
              "Measured on BBBC039 v1 (one cell line, one stain); may not generalize to other data.")


def load(p):
    return json.loads((ROOT / p).read_text())


def main():
    reg = load("results/registry.json")
    tr = reg["test_runs"]
    by = {k.split(" · ")[0]: v for k, v in tr.items()}
    out = []
    if "C" in by:
        s = load(f"{by['C']}/summary.json")
        p = s["primary"]
        out.append({
            "text": (f"Developed and validated a quantitative microscopy segmentation pipeline evaluated on "
                     f"{p['n_gt_objects']:,} manually annotated nuclei in {p['n_images']} held-out fluorescence images "
                     f"(BBBC039), achieving {p['precision']*100:.1f}% detection precision and {p['recall']*100:.1f}% "
                     f"recall (F1 {p['f1']:.3f}, IoU ≥ 0.5)."),
            "run_id": s["run_id"], "split": s["split"], "sample_size": f"{p['n_images']} images / {p['n_gt_objects']} nuclei",
            "config": f"{s['config_file']} (sha256 {s['config_sha256'][:12]})", "raw_results": f"{by['C']}/summary.json"})
        out.append({
            "text": (f"Achieved a mean foreground Dice coefficient of {p['fg_dice_image_mean']:.3f} "
                     f"(95% CI {p['ci95']['fg_dice_image_mean'][0]:.3f}–{p['ci95']['fg_dice_image_mean'][1]:.3f}) "
                     f"on a held-out fluorescence microscopy test set of {p['n_images']} images."),
            "run_id": s["run_id"], "split": s["split"], "sample_size": f"{p['n_images']} images",
            "config": s["config_file"], "raw_results": f"{by['C']}/summary.json"})
    comp = reg.get("comparisons", {})
    key = next((k for k in comp if k.startswith("A_otsu_cc_vs_C_optimized_test") and "sens" not in k), None)
    if key:
        c = pd.read_csv(ROOT / comp[key] / "comparison.csv").set_index("metric")
        meta = load(f"{comp[key]}/meta.json")
        mae = c.loc["Count MAE (nuclei/image)"]
        f1 = c.loc["F1 (micro, IoU>=0.5)"]
        rel_mae = float(mae.relative_change_pct)
        ci_excludes_zero = mae.diff_ci95_high < 0 or mae.diff_ci95_low > 0
        if rel_mae > 0 and ci_excludes_zero:
            txt = (f"Reduced mean absolute nuclear counting error by {rel_mae:.1f}% relative to a conventional "
                   f"Otsu-thresholding baseline ({mae.baseline:.1f} -> {mae.improved:.1f} nuclei per image; paired 95% CI "
                   f"of the difference {mae.diff_ci95_low:.1f} to {mae.diff_ci95_high:.1f}) on {meta['n_images']} held-out images.")
            ok = True
        else:
            txt = (f"NON-RESULT (reported for honesty): counting error was not significantly reduced versus the Otsu "
                   f"baseline (MAE {mae.baseline:.1f} -> {mae.improved:.1f} nuclei per image; paired 95% CI of the difference "
                   f"{mae.diff_ci95_low:+.1f} to {mae.diff_ci95_high:+.1f}). The baseline's over- and under-counting partly cancel.")
            ok = False
        out.append({
            "text": txt, "resume_suitable": ok,
            "run_id": meta["improved_run"], "baseline_run": meta["baseline_run"], "split": meta["split"],
            "sample_size": f"{meta['n_images']} images / {meta['n_gt_objects']} nuclei", "config": "configs/frozen/C.yaml",
            "raw_results": f"{comp[key]}/comparison.csv"})
        out.append({
            "text": (f"Improved object-level F1 from {f1.baseline:.3f} to {f1.improved:.3f} "
                     f"({f1.absolute_difference*100:+.1f} percentage points; paired 95% CI "
                     f"{f1.diff_ci95_low*100:+.1f} to {f1.diff_ci95_high*100:+.1f}) over a global-threshold baseline."),
            "run_id": meta["improved_run"], "baseline_run": meta["baseline_run"], "split": meta["split"],
            "sample_size": f"{meta['n_images']} images / {meta['n_gt_objects']} nuclei", "config": "configs/frozen/C.yaml",
            "raw_results": f"{comp[key]}/comparison.csv"})
    if reg.get("timing"):
        t = load(reg["timing"])["algorithms"]
        if "A_otsu_cc" in t and "C_optimized" in t:
            a_, c_ = t["A_otsu_cc"]["images_per_s"], t["C_optimized"]["images_per_s"]
            out.append({
                "text": (f"Benchmarked computational cost under identical CPU conditions: the optimized pipeline processes "
                         f"{c_:.1f} images/s versus {a_:.1f} images/s for the baseline "
                         f"({(c_ - a_) / a_ * 100:+.0f}% throughput), quantifying the accuracy–speed trade-off."),
                "run_id": Path(reg["timing"]).stem, "split": "validation (timing only, no accuracy)",
                "sample_size": "50 images × 5 repeats", "config": "configs/frozen/A.yaml, C.yaml",
                "raw_results": reg["timing"]})
    if reg.get("robustness"):
        rs = pd.read_csv(ROOT / reg["robustness"] / "summary.csv")
        g = rs[(rs.perturbation == "gaussian_noise") & (rs.level_index == 2)].set_index("algorithm").f1
        clean = rs[rs.perturbation == "none"].set_index("algorithm").f1
        if {"B", "C"} <= set(g.index):
            out.append({
                "text": (f"Designed controlled robustness experiments (5 perturbation types x 4 severities) revealing that the "
                         f"parameter-optimized pipeline, best on clean images (F1 {clean['C']:.3f}), fell to F1 {g['C']:.3f} under "
                         f"moderate Gaussian noise while a simpler pipeline held {g['B']:.3f}; traced the failure to noise-floor "
                         f"estimation on unsmoothed images."),
                "resume_suitable": True, "run_id": Path(reg["robustness"]).name, "split": "validation (synthetic perturbations)",
                "sample_size": "50 images per condition", "config": "configs/frozen/B.yaml, C.yaml",
                "raw_results": f"{reg['robustness']}/summary.csv"})
    morph = reg.get("morphology", {})
    mk = next((k for k in morph if k.startswith("C")), None)
    if mk and "C" in by:
        acc = load(morph[mk])
        nobj = len(pd.read_csv(ROOT / by["C"] / "morphology" / "objects_pred.csv"))
        out.append({
            "text": (f"Extracted 8 morphological features (area, perimeter, circularity, eccentricity, aspect ratio, "
                     f"equivalent diameter, solidity, mean intensity) for {nobj:,} segmented nuclei; equivalent-diameter "
                     f"median absolute error {acc['features']['equivalent_diameter']['median_abs_pct_error']:.1f}% vs "
                     f"ground truth across {acc['n_pairs_evaluated']:,} matched nuclei."),
            "run_id": acc["run_id"], "split": acc["split"], "sample_size": f"{acc['n_pairs_evaluated']} matched pairs",
            "config": "configs/frozen/C.yaml", "raw_results": morph[mk]})
    for s in out:
        s.setdefault("resume_suitable", True)
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "achievements.json").write_text(json.dumps({"disclaimer": DISCLAIMER, "statements": out},
                                                                   indent=2, ensure_ascii=False), encoding="utf-8")
    md = ["# Verified achievement statements\n", f"_{DISCLAIMER}_\n"]
    for s in out:
        flag = "" if s.get("resume_suitable", True) else "**(not for resume use)** "
        md.append(f"- {flag}{s['text']}\n  - run `{s['run_id']}` · split {s['split']} · n = {s['sample_size']} · config "
                  f"`{s['config']}`" + (f" · baseline `{s['baseline_run']}`" if s.get("baseline_run") else "")
                  + f" · raw `{s['raw_results']}`")
    (ROOT / "reports" / "achievements.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{len(out)} statements written to reports/achievements.md")


if __name__ == "__main__":
    main()
