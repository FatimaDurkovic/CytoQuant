import { ALGO, data, fmt, int, pct } from "../core.js";
import { bars, dotCI, lineChart, scatter } from "../charts.js";

const COL = { A: "#8A8A80", B: "#9F98C5", C: "#181818", D: "#87976A" };
const KEYS = ["A", "B", "C", "D"];

function stripChart(runs) {
  const w = 560, h = 210, m = { t: 20, r: 20, b: 34, l: 120 }, all = KEYS.flatMap((k) => runs[k].counts.map(([, g, p]) => p - g));
  const lo = Math.min(-60, Math.min(...all)), hi = Math.max(30, Math.max(...all));
  const x = (v) => m.l + ((v - lo) / (hi - lo)) * (w - m.l - m.r), row = (h - m.t - m.b) / 4;
  let g = `<line x1="${x(0)}" x2="${x(0)}" y1="${m.t - 6}" y2="${h - m.b}" stroke="#181818" stroke-dasharray="2 2"/>`;
  KEYS.forEach((k, i) => { const y = m.t + i * row + row / 2, e = runs[k].counts.map(([, a, b]) => b - a), mean = e.reduce((s, v) => s + v, 0) / e.length;
    g += `<text x="${m.l - 10}" y="${y + 4}" text-anchor="end" font-family="Helvetica Neue,Arial" font-size="12">${ALGO[k].short}</text>`;
    g += e.map((v, j) => `<line x1="${x(v)}" x2="${x(v)}" y1="${y - 7 + (j % 3) * 2}" y2="${y + 7 - (j % 3) * 2}" stroke="${COL[k]}" stroke-width="1"/>`).join("");
    g += `<rect x="${x(mean) - 1}" y="${y - 12}" width="2" height="24" fill="#C2413A"/><text x="${x(mean) + 5}" y="${y - 6}" font-family="IBM Plex Mono,monospace" font-size="9.5" fill="#C2413A">bias ${mean.toFixed(1)}</text>`; });
  [-60, -40, -20, 0, 20].filter((v) => v >= lo && v <= hi).forEach((v) => g += `<g transform="translate(${x(v)},${h - m.b})"><line y2="4" stroke="#181818"/><text y="15" text-anchor="middle" font-family="IBM Plex Mono,monospace" font-size="10" fill="#64645F">${v}</text></g>`);
  return `<svg viewBox="0 0 ${w} ${h}" width="100%" role="img"><line x1="${m.l}" x2="${w - m.r}" y1="${h - m.b}" y2="${h - m.b}" stroke="#181818"/>${g}
    <text x="${w - m.r}" y="${h - 4}" text-anchor="end" font-family="IBM Plex Mono,monospace" font-size="10">predicted − reference count, per image</text></svg>`;
}

export async function render(app) {
  const B = await data("benchmarks.json");
  const R = B.runs, C = R.C.primary;
  const cmp = (name, metric) => B.comparisons[name].find((r) => r.metric.startsWith(metric));
  const f1AC = cmp("A_otsu_cc_vs_C_optimized_test", "F1 (micro"), maeBC = cmp("B_watershed_vs_C_optimized_test", "Count MAE"), maeAC = cmp("A_otsu_cc_vs_C_optimized_test", "Count MAE");
  let analysis = "primary";

  app.innerHTML = `
  <div class="g12 page-head"><div style="grid-column:1/10" class="pad-x"><p class="kicker">03 / Quantitative benchmarks</p><h1 class="display h-xl">Measuring<br>performance.</h1></div>
    <p style="grid-column:10/13;align-self:end" class="pad-x small muted">Held-out BBBC039 test split, ${R.C.primary.n_images} images. Each frozen configuration was run once. Values are read from the saved result files named beside them.</p></div>
  <section class="g12 rule-t rule-b" aria-label="Headline results">
    ${[[pct(C.precision), "Detection precision", "Algorithm C, IoU ≥ 0.5", `CI ${pct(C.ci95.precision[0])}–${pct(C.ci95.precision[1])}`],
       [fmt(C.fg_dice_image_mean, 3), "Dice coefficient", "Algorithm C, foreground, image mean", `CI ${fmt(C.ci95.fg_dice_image_mean[0], 3)}–${fmt(C.ci95.fg_dice_image_mean[1], 3)}`],
       ["+" + (f1AC.absolute_difference * 100).toFixed(1), "F1 points over the Otsu baseline", "C − A, paired", `CI +${(f1AC.diff_ci95_low * 100).toFixed(1)} to +${(f1AC.diff_ci95_high * 100).toFixed(1)}`],
       [int(C.n_gt_objects), "Annotated nuclei evaluated", "manual instance masks", `${C.n_images} held-out images`]]
      .map(([v, l, s, ci], i) => `<div style="grid-column:${1 + i * 3}/${4 + i * 3};${i ? "border-left:1px solid #181818;" : ""}padding:22px 14px 18px">
        <div class="display num" style="font-size:clamp(56px,6.2vw,112px)">${v}</div><p style="margin:12px 0 2px;font-size:15px">${l}</p><p class="meta">${s} · ${ci}</p></div>`).join("")}
  </section>
  <div class="g12 hair-b"><p style="grid-column:1/13" class="cell small">Counting error: algorithm C reduced mean absolute counting error by ${fmt(maeBC.relative_change_pct, 1)}% relative to the fixed-parameter watershed (B; paired CI of the difference ${fmt(maeBC.diff_ci95_low, 2)} to ${fmt(maeBC.diff_ci95_high, 2)} nuclei/image), but <b style="font-weight:500">not</b> relative to the Otsu baseline (A: ${fmt(maeAC.baseline, 2)} vs C: ${fmt(maeAC.improved, 2)}; CI ${fmt(maeAC.diff_ci95_low, 2)} to +${fmt(maeAC.diff_ci95_high, 2)}). The baseline's over- and under-counting partly cancel.</p></div>

  <div class="g12" style="margin-top:40px"><div style="grid-column:1/7" class="pad-x"><div style="display:flex;justify-content:space-between;align-items:baseline"><h2 class="h-m">3.1 Detection and overlap</h2>
      <div class="seg" id="an" role="group" aria-label="Analysis"><button data-a="primary" aria-pressed="true">Primary</button><button data-a="sens" aria-pressed="false">GT &lt; 30 px ignored</button></div></div>
      <div id="dot" style="margin-top:14px"></div><p class="caption">Squares: point estimate; whiskers: 95% percentile bootstrap CI over images (2,000 resamples). Micro-averaged over all nuclei. Hollow squares: no CI computed. The sensitivity analysis was pre-registered before any evaluation.</p></div>
    <div style="grid-column:7/13" class="pad-x"><h2 class="h-m">3.2 Stricter matching</h2><div style="margin-top:14px">${lineChart({ series: KEYS.map((k) => ({ x: R[k].sweep_t, y: R[k].sweep_f1, color: COL[k], label: ALGO[k].short, dash: k === "D" ? "4 3" : "" })), xd: [0.5, 0.95], yd: [0, 1], xl: "IoU threshold for a match", yl: "F1", xfmt: (v) => v.toFixed(2) })}</div>
      <p class="caption">F1 as the required overlap rises from 0.50 to 0.95. Curves that fall faster indicate less accurate boundaries: C detects more nuclei than B but delineates them less precisely.</p></div></div>

  <div class="g12" style="margin-top:40px"><div style="grid-column:1/13" class="pad-x"><h2 class="h-m">3.3 Predicted against reference counts</h2></div>
    ${KEYS.map((k, i) => `<div style="grid-column:${1 + i * 3}/${4 + i * 3}" class="pad-x">${scatter({ pts: R[k].counts.map(([s, g, p]) => [g, p, s.replace("IXMtest_", "").slice(0, 6)]), d: [0, 240], color: COL[k], title: ALGO[k].short })}
      <p class="meta">r = ${fmt(R[k].primary.count_pearson_r, 3)} · MAE ${fmt(R[k].primary.count_mae, 2)}</p></div>`).join("")}
    <p style="grid-column:1/10" class="caption pad-x">One square per test image (n = 50). Dashed line: perfect agreement. Points below it are under-counts, mostly from merged nuclei.</p></div>

  <div class="g12" style="margin-top:40px"><div style="grid-column:1/7" class="pad-x"><h2 class="h-m">3.4 Counting error distribution</h2><div style="margin-top:14px">${stripChart(R)}</div>
      <p class="caption">Each tick is one image; the red bar marks the mean (signed bias). Every pipeline under-counts on average.</p></div>
    <div style="grid-column:7/13" class="pad-x"><h2 class="h-m">3.5 Processing time</h2><div style="margin-top:14px">${bars({ items: [["A", "A_otsu_cc"], ["B", "B_watershed"], ["C", "C_optimized"], ["D", "D_cellpose_nuclei"]].map(([k, n]) => ({ label: ALGO[k].short, v: B.timing[n].algo_s_per_image_mean, color: COL[k] })), log: true, h: 190, xl: "seconds per image, algorithm only (log scale)", fmtv: (v) => v < 0.1 ? `${(v * 1000).toFixed(1)} ms` : `${v.toFixed(2)} s` })}</div>
      <p class="caption">${B.timing_protocol} D: Cellpose 3, CPU, single pass in a separate environment.</p></div></div>

  <div class="g12" style="margin-top:40px"><div style="grid-column:1/7" class="pad-x"><h2 class="h-m">3.6 Ablation of algorithm C</h2><div id="abl" style="margin-top:14px"></div>
      <p class="caption">Validation split. Change in F1 when one component is removed, with paired 95% CI. Negative: the component helped. Two components chosen on training slightly hurt on validation; C was not changed afterwards.</p></div>
    <div style="grid-column:7/13" class="pad-x"><h2 class="h-m">3.7 Precision–recall, blood-cell detection</h2><div style="margin-top:14px">${lineChart({ series: Object.entries(B.txlpbc.pr).map(([n, c], i) => ({ x: c.r, y: c.p, color: ["#181818", "#9F98C5", "#C2413A"][i], label: `${n} AP ${fmt(c.ap50, 2)}`, dots: false, w: 1.3 })), xd: [0, 1], yd: [0, 1], xl: "recall", yl: "precision", m: { t: 26, r: 120, b: 32, l: 44 } })}</div>
      <p class="caption">Separate task: TXL-PBC bounding boxes, classical detector, frozen, one test run (${B.txlpbc.n_images} images, ${int(B.txlpbc.n_boxes)} boxes). IoU ≥ 0.5. mAP@0.5 = ${fmt(B.txlpbc.mAP50, 3)} (CI ${fmt(B.txlpbc.ci[0], 3)}–${fmt(B.txlpbc.ci[1], 3)}).</p></div></div>

  <div class="g12" style="margin-top:48px"><div style="grid-column:1/13" class="pad-x"><h2 class="h-m">3.8 Complete results</h2><div style="overflow-x:auto"><table class="data" id="full" style="margin-top:14px"></table></div></div></div>
  <div class="g12" style="margin-top:48px"><div style="grid-column:1/13" class="pad-x"><h2 class="h-m">3.9 Paired comparisons</h2></div><div style="grid-column:1/13" class="pad-x" id="pairs"></div></div>`;

  function update() {
    const key = analysis === "primary" ? "primary" : "sens";
    const rows = [];
    [["precision", "Precision"], ["recall", "Recall"], ["f1", "F1 (IoU ≥ 0.5)"], ["fg_dice_image_mean", "Foreground Dice"]].forEach(([m, g]) =>
      KEYS.forEach((k) => { const p = R[k][key], ci = p.ci95[m]; rows.push({ group: g, key: ALGO[k].short, v: p[m], lo: ci?.[0], hi: ci?.[1] }); }));
    app.querySelector("#dot").innerHTML = dotCI({ rows, colors: Object.fromEntries(KEYS.map((k) => [ALGO[k].short, COL[k]])), xd: [0.6, 1], xl: "score" });
    const cols = [["Images", (p) => p.n_images], ["Ref. nuclei", (p) => int(p.n_gt_objects)], ["Predicted", (p) => int(p.n_pred_objects)], ["TP", (p) => int(p.tp)], ["FP", (p) => int(p.fp)], ["FN", (p) => int(p.fn)],
      ["Precision", (p) => fmt(p.precision, 3)], ["Recall", (p) => fmt(p.recall, 3)], ["F1", (p) => fmt(p.f1, 3)], ["F1 .50–.95", (p) => fmt(p["f1_mean_over_iou_0.50_0.95"], 3)], ["Dice", (p) => fmt(p.fg_dice_image_mean, 3)],
      ["MAE", (p) => fmt(p.count_mae, 2)], ["RMSE", (p) => fmt(p.count_rmse, 2)], ["Bias", (p) => fmt(p.count_bias, 2)], ["MAPE %", (p) => fmt(p.count_mape_pct, 1)], ["Merges", (p) => p.n_merge_pred], ["Splits", (p) => p.n_split_gt]];
    app.querySelector("#full").innerHTML = `<thead><tr><th>Pipeline</th>${cols.map(([c]) => `<th class="n">${c}</th>`).join("")}<th>Run / config</th></tr></thead><tbody>${KEYS.map((k) =>
      `<tr class="${k === "C" ? "em" : ""}"><td>${ALGO[k].short}${k === "D" ? " <span class='tag caution'>possibly contaminated</span>" : ""}</td>${cols.map(([, f]) => `<td class="n">${f(R[k][key])}</td>`).join("")}<td class="meta">${R[k].run_id}<br>${R[k].config} · ${R[k].sha}</td></tr>`).join("")}</tbody>`;
  }
  const ab = B.ablation.filter((r) => !r.variant.startsWith("full")).sort((a, b) => a.delta_f1_vs_full - b.delta_f1_vs_full);
  app.querySelector("#abl").innerHTML = dotCI({ rows: ab.map((r) => { const ci = typeof r.delta_f1_ci95 === "string" ? JSON.parse(r.delta_f1_ci95) : r.delta_f1_ci95; return { group: "", key: r.variant.replace("without ", "– ").replace(/\s*\(.*\)/, ""), v: r.delta_f1_vs_full * 100, lo: ci[0] * 100, hi: ci[1] * 100 }; }),
    colors: {}, xd: [-30, 2], xl: "Δ F1 (points)", rowH: 17, ml: 236, w: 560 });
  const names = { A_otsu_cc_vs_C_optimized_test: "C against A (baseline)", B_watershed_vs_C_optimized_test: "C against B (fixed watershed)", "C_optimized_vs_D_cellpose_test_REFERENCE_possibly_contaminated": "D against C — external reference, possibly contaminated" };
  app.querySelector("#pairs").innerHTML = Object.entries(names).map(([k, t]) => `<h3 class="small" style="font-weight:500;margin:22px 0 6px">${t}</h3><table class="data"><thead><tr><th>Metric</th><th class="n">Baseline</th><th class="n">Improved</th><th class="n">Absolute difference (95% CI)</th><th class="n">Relative change</th><th>Definition</th></tr></thead><tbody>${B.comparisons[k].map((r) =>
    `<tr><td>${r.metric}</td><td class="n">${fmt(r.baseline, 4)}</td><td class="n">${fmt(r.improved, 4)}</td><td class="n">${r.absolute_difference >= 0 ? "+" : ""}${fmt(r.absolute_difference, 4)}${r.diff_ci95_low != null ? ` (${fmt(r.diff_ci95_low, 3)}, ${fmt(r.diff_ci95_high, 3)})` : ""}</td><td class="n">${typeof r.relative_change_pct === "string" && isNaN(+r.relative_change_pct) ? r.relative_change_pct : (+r.relative_change_pct >= 0 ? "+" : "") + fmt(+r.relative_change_pct, 1) + "%"}</td><td class="meta">${r.relative_definition}</td></tr>`).join("")}</tbody></table>`).join("");
  app.querySelectorAll("#an button").forEach((b) => b.addEventListener("click", () => { analysis = b.dataset.a; app.querySelectorAll("#an button").forEach((x) => x.setAttribute("aria-pressed", x === b));
    const d = app.querySelector("#dot"); d.style.transition = "opacity .25s"; d.style.opacity = 0; setTimeout(() => { update(); d.style.opacity = 1; }, 250); }));
  update();
}
