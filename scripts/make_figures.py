"""Main report figures, drawn only from registered result files (run build_registry.py first).

Outputs (reports/figures/):
  fig1_test_metrics.png      precision / recall / F1 / F1@.50-.95 / Dice per algorithm, 95% CI
  fig2_count_scatter.png     predicted vs GT count per test image, per algorithm
  fig3_ablation.png          leave-one-out change in F1 with 95% CI (validation)
  fig4_robustness.png        F1 vs perturbation severity (validation)
  fig5_iou_sweep.png         F1 as a function of IoU threshold (test)
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "figures"
COL = {"A": "#8a94a6", "B": "#4f8fc9", "C": "#1aa6a8", "D": "#c99a2e"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 130, "savefig.bbox": "tight"})


def load(p):
    return json.loads((ROOT / p).read_text())


def main():
    reg = load("results/registry.json")
    tests = {k.split(" · ")[0]: v for k, v in sorted(reg["test_runs"].items())}

    # fig 1
    metrics = [("precision", "Precision"), ("recall", "Recall"), ("f1", "F1 (IoU≥0.5)"),
               ("f1_mean_over_iou_0.50_0.95", "F1 (IoU .50–.95)"), ("fg_dice_image_mean", "Dice")]
    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    w = 0.8 / len(tests)
    for i, (a, run) in enumerate(tests.items()):
        p = load(f"{run}/summary.json")["primary"]
        vals = [p[m] for m, _ in metrics]
        # error bars only where a CI was actually computed (NaN -> no bar; never a fake zero-width CI)
        err = np.full((2, len(metrics)), np.nan)
        for j, (m, _) in enumerate(metrics):
            if m in p["ci95"]:
                err[0, j], err[1, j] = vals[j] - p["ci95"][m][0], p["ci95"][m][1] - vals[j]
        ax.bar(np.arange(len(metrics)) + i * w, vals, w, color=COL[a], label=f"Algorithm {a}")
        ok = ~np.isnan(err[0])
        ax.errorbar((np.arange(len(metrics)) + i * w)[ok], np.array(vals)[ok], yerr=err[:, ok], fmt="none",
                    ecolor="#222", capsize=2, lw=0.9)
    ax.set_xticks(np.arange(len(metrics)) + w * (len(tests) - 1) / 2, [l for _, l in metrics])
    ax.set_ylim(0.5, 1.0)
    ax.set_ylabel("score")
    n = load(f"{next(iter(tests.values()))}/summary.json")["primary"]
    ax.set_title(f"Held-out test split: {n['n_images']} images, {n['n_gt_objects']:,} nuclei", fontsize=10, pad=24)
    ax.legend(frameon=False, ncol=len(tests), loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=9)
    ax.text(0, -0.17, "Error bars: 95% image-level bootstrap CI (none computed for F1 IoU .50–.95). "
            "D = Cellpose, external model whose training data included BBBC039.", transform=ax.transAxes, fontsize=7.5)
    fig.savefig(OUT / "fig1_test_metrics.png")
    plt.close(fig)

    # fig 2
    fig, axs = plt.subplots(1, len(tests), figsize=(3.2 * len(tests), 3.2), sharex=True, sharey=True)
    for ax, (a, run) in zip(np.atleast_1d(axs), tests.items()):
        d = pd.read_csv(ROOT / run / "per_image.csv")
        s = load(f"{run}/summary.json")["primary"]
        ax.scatter(d.gt_count, d.pred_count, s=14, color=COL[a])
        lim = max(d.gt_count.max(), d.pred_count.max()) * 1.05
        ax.plot([0, lim], [0, lim], color="#444", lw=0.8, ls="--")
        ax.set_title(f"{a}: MAE {s['count_mae']:.1f}, bias {s['count_bias']:+.1f}, r {s['count_pearson_r']:.3f}", fontsize=9)
        ax.set_xlabel("GT nuclei per image")
    np.atleast_1d(axs)[0].set_ylabel("predicted")
    fig.savefig(OUT / "fig2_count_scatter.png")
    plt.close(fig)

    # fig 3
    if reg.get("ablation"):
        ab = pd.read_csv(ROOT / reg["ablation"] / "ablation.csv")
        ab = ab[ab.variant != "full (tuned C)"].sort_values("delta_f1_vs_full")
        ci = np.array([json.loads(x) if isinstance(x, str) else x for x in ab.delta_f1_ci95])
        fig, ax = plt.subplots(figsize=(7, 0.35 * len(ab) + 1))
        y = np.arange(len(ab))
        ax.barh(y, ab.delta_f1_vs_full * 100, color=["#c0504d" if v < 0 else "#4f8fc9" for v in ab.delta_f1_vs_full])
        ax.errorbar(ab.delta_f1_vs_full * 100, y, xerr=[(ab.delta_f1_vs_full - ci[:, 0]) * 100, (ci[:, 1] - ab.delta_f1_vs_full) * 100],
                    fmt="none", color="#222", lw=0.8, capsize=2)
        ax.set_yticks(y, [v.replace("without ", "– ") for v in ab.variant])
        ax.axvline(0, color="#444", lw=0.8)
        ax.set_xlabel("change in F1 when removed (percentage points, 95% CI)")
        ax.set_title("Ablation of Algorithm C (validation split, n = 50 images)", fontsize=10)
        fig.savefig(OUT / "fig3_ablation.png")
        plt.close(fig)

    # fig 4
    if reg.get("robustness"):
        rs = pd.read_csv(ROOT / reg["robustness"] / "summary.csv")
        kinds = [k for k in rs.perturbation.unique() if k != "none"]
        fig, axs = plt.subplots(1, len(kinds), figsize=(3.0 * len(kinds), 2.9), sharey=True)
        for ax, k in zip(axs, kinds):
            for a in sorted(rs.algorithm.unique()):
                d = rs[(rs.algorithm == a) & rs.perturbation.isin([k, "none"])].sort_values("level_index")
                ax.plot(d.level_index, d.f1, marker="o", ms=3, color=COL.get(a, "#999"), label=a)
            ax.set_title(k.replace("_", " "), fontsize=9)
            ax.set_xticks(range(5))
            ax.set_xlabel("severity (0 = none)")
        axs[0].set_ylabel("F1 (IoU ≥ 0.5)")
        axs[-1].legend(frameon=False)
        fig.suptitle("Robustness to controlled perturbations (validation images)", fontsize=10, y=1.04)
        fig.savefig(OUT / "fig4_robustness.png")
        plt.close(fig)

    # fig 5
    fig, ax = plt.subplots(figsize=(5, 3.2))
    for a, run in tests.items():
        d = pd.read_csv(ROOT / run / "per_image.csv")
        th = sorted(float(c.split("@")[1]) for c in d.columns if c.startswith("tp@"))
        f1 = [2 * d[f"tp@{t:.2f}"].sum() / (d.gt_count.sum() + d.pred_count.sum()) for t in th]
        ax.plot(th, f1, marker="o", ms=3, color=COL[a], label=a)
    ax.set_xlabel("IoU threshold for a correct match")
    ax.set_ylabel("F1")
    ax.set_title("Stricter matching exposes boundary accuracy (test)", fontsize=10)
    ax.legend(frameon=False)
    fig.savefig(OUT / "fig5_iou_sweep.png")
    plt.close(fig)
    print("figures written to", OUT)


if __name__ == "__main__":
    main()
