import { data, fmt, int, pct } from "../core.js";

export async function render(app) {
  const [B, ACH] = await Promise.all([data("benchmarks.json"), data("achievements.json")]);
  const R = B.runs, C = R.C.primary;
  const S = [
    ["abstract", "Abstract"], ["objectives", "Research objectives"], ["methods", "Methodology"], ["design", "Experimental design"],
    ["results", "Quantitative results"], ["figures", "Figures"], ["limitations", "Limitations"], ["references", "References"],
    ["repro", "Reproducibility"], ["achievements", "Verified achievements"],
  ];
  // heading above the text (never squeezed into a narrow side column); margin notes sit beside the body
  const sec = (id, n, title, body, note = "") => `<section id="${id}" class="doc-sec" style="padding:34px 0 10px;border-top:1px solid #B6B5AC">
    <h2 class="pad-x" style="margin:0 0 16px"><span class="mono">${String(n).padStart(2, "0")}</span> <span class="h-m">${title}</span></h2>
    <div class="doc-row"><div class="pad-x doc-body">${body}</div>${note ? `<aside class="pad-x meta doc-note">${note}</aside>` : ""}</div></section>`;

  app.innerHTML = `
  <div class="g12 page-head"><div style="grid-column:1/11" class="pad-x"><p class="kicker">08 / Research documentation — technical report, 2026-11-28 · not peer reviewed</p>
    <h1 class="display h-l">A reproducible benchmark of classical and pretrained nuclear segmentation.</h1></div></div>
  <div class="g12 rule-t"><nav style="grid-column:1/4;position:sticky;top:76px;align-self:start;padding:14px" aria-label="Contents"><ol style="list-style:none;margin:0;padding:0">
    ${S.map(([id, t], i) => `<li style="border-bottom:1px solid #B6B5AC;padding:6px 0"><a href="#" data-go="${id}" style="text-decoration:none;display:flex;gap:10px"><span class="mono">${String(i + 1).padStart(2, "0")}</span>${t}</a></li>`).join("")}</ol>
    <p class="meta" style="margin-top:14px">Full text: reports/technical_report.md</p></nav>
  <div style="grid-column:4/13" id="doc">
  ${sec("abstract", 1, "Abstract", `<p class="lede">This project benchmarked four nuclear segmentation methods on BBBC039 (Hoechst-stained U2OS cells; 200 images with manual instance masks): a global Otsu baseline (A), a watershed pipeline with fixed settings (B), the same building blocks tuned on the training split (C), and the pretrained Cellpose <i>nuclei</i> model as an external reference (D). Configurations were frozen before a single run on the 50-image held-out test split (${int(C.n_gt_objects)} nuclei).</p>
    <p>C reached F1 ${fmt(C.f1, 3)} (precision ${fmt(C.precision, 3)}, recall ${fmt(C.recall, 3)}), +15.3 points over A and +1.9 over B, but did not reduce counting error versus A and delineated nuclei less precisely than B. Under controlled noise, C collapsed (F1 0.31 vs 0.88 for B), traced to a noise-floor parameter chosen on clean data. Cellpose scored highest (F1 ${fmt(R.D.primary.f1, 3)}) but its training data included BBBC039.</p>`, "All values in this document are read from the saved result files; run IDs are given in §05 and §10.")}
  ${sec("objectives", 2, "Research objectives", `<p><b style="font-weight:500">Question.</b> To what extent can optimized computational image analysis improve the accuracy, efficiency and reproducibility of quantitative microscopy compared with conventional thresholding?</p>
    <ol class="small"><li>Watershed separation improves object-level F1 over global thresholding — <i>supported</i>.</li><li>Parameters selected on training data improve held-out F1 over fixed defaults — <i>supported, small effect</i>.</li>
    <li>Detection gains carry over to counting error — <i>not supported against A</i>.</li><li>The optimized pipeline is at least as robust under degradation — <i>rejected for noise and contrast</i>.</li></ol>`)}
  ${sec("methods", 3, "Methodology", `<p class="small"><b style="font-weight:500">A</b> global Otsu on raw intensities, 8-connected components. <b style="font-weight:500">B</b> top-hat background subtraction (radius 40 px), Gaussian σ = 1, Otsu on the 99.5th-percentile-clipped image with a noise floor (median + 5σ), hole filling, minimum area 30 px, distance-transform h-maxima watershed (h = 2). <b style="font-weight:500">C</b> the same building blocks plus alternative threshold rules, intensity-weighted markers, compactness and shape filters; 16 parameters selected by a seeded 61-trial random search on the training split (objective: micro-F1 at IoU 0.5). <b style="font-weight:500">D</b> Cellpose 3 <i>nuclei</i>, CPU, diameter 28.25 px from training annotations.</p>
    <p class="small">Matching: one-to-one Hungarian assignment on IoU, true positive at IoU ≥ 0.5. Split and merge errors use documented overlap fractions. Confidence intervals: percentile bootstrap over images, 2,000 resamples, paired for comparisons.</p>`, "Building blocks are established methods (Otsu 1979; Vincent & Soille 1991). CytoQuant's contribution is the evaluation framework and analysis.")}
  ${sec("design", 4, "Experimental design", `<ol class="small"><li>Audit both datasets from the files; pre-register a sensitivity analysis ignoring reference objects &lt; 30 px.</li><li>Develop on validation; tune C on training only.</li>
    <li>Compare and ablate on validation.</li><li>Freeze configurations (hashes in configs/frozen/SHA256SUMS.txt) and run each once on test; the benchmark script refuses the test split otherwise.</li><li>Robustness and timing on validation images, separate from the test benchmark.</li></ol>`)}
  ${sec("results", 5, "Quantitative results", `<div style="overflow-x:auto"><table class="data"><thead><tr><th>Pipeline</th><th class="n">Precision</th><th class="n">Recall</th><th class="n">F1</th><th class="n">F1 .50–.95</th><th class="n">Dice</th><th class="n">Count MAE</th></tr></thead><tbody>
    ${["A", "B", "C", "D"].map((k) => { const p = R[k].primary; return `<tr${k === "C" ? ' class="em"' : ""}><td>${k}${k === "D" ? " (external)" : ""}</td><td class="n">${fmt(p.precision, 3)}</td><td class="n">${fmt(p.recall, 3)}</td><td class="n">${fmt(p.f1, 3)}</td><td class="n">${fmt(p["f1_mean_over_iou_0.50_0.95"], 3)}</td><td class="n">${fmt(p.fg_dice_image_mean, 3)}</td><td class="n">${fmt(p.count_mae, 2)}</td></tr>`; }).join("")}</tbody></table></div>
    <p class="small" style="margin-top:12px">Complete tables, confidence intervals and paired comparisons: <a href="#/benchmarks">Quantitative benchmarks</a>. Secondary task (TXL-PBC detection): mAP@0.5 ${fmt(B.txlpbc.mAP50, 3)}.</p>`, "Run IDs<br>" + ["A", "B", "C", "D"].map((k) => `${k}: ${R[k].run_id}`).join("<br>"))}
  ${sec("figures", 6, "Figures", `<figure style="margin:0"><img src="assets/img/fig1_test_metrics.png" alt="Bar chart of precision, recall, F1 and Dice per algorithm on the test split with confidence intervals" style="width:100%;border:1px solid #B6B5AC;background:#fff"><figcaption class="caption"><b>Figure 1.</b> Held-out test metrics with 95% bootstrap CIs.</figcaption></figure>
    <figure style="margin:22px 0 0"><img src="assets/img/fig4_robustness.png" alt="Line charts of F1 versus perturbation severity" style="width:100%;border:1px solid #B6B5AC;background:#fff"><figcaption class="caption"><b>Figure 2.</b> Robustness to controlled perturbations (validation images).</figcaption></figure>`)}
  ${sec("limitations", 7, "Limitations", `<ul class="small"><li>One cell line, stain, microscope and screen; splits share plates, so the test measures new wells, not new experiments.</li><li>No spatial calibration — measurements in pixels.</li>
    <li>1,055 reference objects &lt; 30 px of uncertain meaning (sensitivity analysis reported).</li><li>A different search seed or budget could select a different configuration for C.</li>
    <li>Cellpose's published training data included BBBC039; its score is not a fair held-out comparison.</li><li>Perturbations are synthetic; timing measured on a single laptop CPU.</li><li>Research and educational software — not a diagnostic device.</li></ul>`)}
  ${sec("references", 8, "References", `<ol class="small" style="padding-left:1.2em">
    <li>Otsu N. A threshold selection method from gray-level histograms. IEEE Trans Syst Man Cybern. 1979;9(1):62–66.</li>
    <li>Vincent L, Soille P. Watersheds in digital spaces. IEEE Trans Pattern Anal Mach Intell. 1991;13(6):583–598.</li>
    <li>Caicedo JC, Goodman A, Karhohs KW, et al. Nucleus segmentation across imaging experiments: the 2018 Data Science Bowl. Nat Methods. 2019;16:1247–1253.</li>
    <li>Caicedo JC, Roth J, Goodman A, et al. Evaluation of deep learning strategies for nucleus segmentation in fluorescence images. Cytometry A. 2019;95(9):952–965.</li>
    <li>Ljosa V, Sokolnicki KL, Carpenter AE. Annotated high-throughput microscopy image sets for validation. Nat Methods. 2012;9:637.</li>
    <li>Stringer C, Wang T, Michaelos M, Pachitariu M. Cellpose: a generalist algorithm for cellular segmentation. Nat Methods. 2021;18:100–106.</li>
    <li>Gan L, Li X, Wang X. A curated and re-annotated peripheral blood cell dataset integrating four public resources. Sci Data. 2025;12:1694.</li>
    <li>van der Walt S, et al. scikit-image: image processing in Python. PeerJ. 2014;2:e453.</li>
    <li>Bergstra J, Bengio Y. Random search for hyper-parameter optimization. J Mach Learn Res. 2012;13:281–305.</li>
    <li>Efron B, Tibshirani RJ. An Introduction to the Bootstrap. Chapman & Hall; 1993.</li></ol>`)}
  ${sec("repro", 9, "Reproducibility", `<p class="small">Python 3.12, pinned in requirements.txt; Cellpose in a separate environment (requirements-cellpose.txt). Each run stores its configuration, SHA-256 hash, software versions, hardware and git commit.</p>
    <pre class="mono" style="background:#FAFAF7;border:1px solid #B6B5AC;padding:12px;white-space:pre-wrap;overflow-wrap:anywhere">python scripts/audit_bbbc039.py datasets/extracted/BBBC039 results/audit_bbbc039
python scripts/tune_algorithm_c.py --trials 60 --seed 0 --workers 3
python scripts/run_benchmark.py --config configs/frozen/C.yaml --split test --final-test
python scripts/build_registry.py
python site/build/export_site_data.py</pre>`, "Hardware: AMD Ryzen 5 7520U, 7.2 GB RAM, no CUDA GPU.")}
  ${sec("achievements", 10, "Verified achievements", `<p class="small muted">${ACH.disclaimer} Each statement links to the run and raw file it was generated from; one statement reports a negative result (an expected improvement that did not appear) and is included for completeness.</p>
    <ol style="list-style:none;padding:0;margin:0">${ACH.statements.map((s, i) => `<li style="border-top:1px solid #B6B5AC;padding:12px 0">
      <div style="display:flex;gap:12px;align-items:baseline"><span class="mono">R.${String(i + 1).padStart(2, "0")}</span>${s.resume_suitable === false ? '<span class="tag caution">negative result</span>' : '<span class="tag verified">verified</span>'}</div>
      <p style="margin:8px 0 6px">${s.text}</p><p class="meta">run ${s.run_id} · split ${s.split} · n = ${s.sample_size}<br>config ${s.config}${s.baseline_run ? ` · baseline ${s.baseline_run}` : ""}<br>raw ${s.raw_results}</p></li>`).join("")}</ol>`)}
  </div></div>`;
  app.querySelectorAll("[data-go]").forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); document.getElementById(a.dataset.go).scrollIntoView({ behavior: "smooth" }); }));
}
