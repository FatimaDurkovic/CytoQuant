import { data, fmt } from "../core.js";
import { lineChart } from "../charts.js";

const KINDS = [["none", "Original"], ["gaussian_noise", "Noise"], ["blur", "Blur"], ["reduced_contrast", "Low contrast"], ["uneven_illumination", "Uneven illumination"]];
const UNITS = { gaussian_noise: (v) => `noise SD = ${v} × dynamic range`, blur: (v) => `Gaussian σ = ${v} px`, reduced_contrast: (v) => `signal kept = ${v * 100}%`, uneven_illumination: (v) => `corner loss = ${v * 100}%`, none: () => "unmodified" };
const COL = { A: "#8A8A80", B: "#9F98C5", C: "#181818" };

export async function render(app) {
  const R = await data("robustness.json");
  let level = 2, algo = "C", curveKind = "gaussian_noise", showOv = true;
  const frame = (k, l) => R.frames.find((f) => f.kind === k && f.level === (k === "none" ? 0 : l));
  const popF1 = (a, k, l) => R.population.find((p) => p.algorithm === a && p.perturbation === k && p.level_index === l)?.f1;

  app.innerHTML = `
  <div class="g12 page-head"><div style="grid-column:1/10" class="pad-x"><p class="kicker">05 / Robustness experiments</p><h1 class="display h-l">The same nuclei,<br>under worse light.</h1></div>
    <p style="grid-column:10/13;align-self:end" class="pad-x small muted">Synthetic, documented degradations of real validation images, kept separate from the unmodified test benchmark.</p></div>
  <div class="g12 rule-t rule-b" style="align-items:end">
    <div style="grid-column:1/5" class="cell"><div class="field" style="border:0;padding:0"><label for="lv">Severity level</label><output id="lvv">2 of 4</output><input id="lv" type="range" min="1" max="4" step="1" value="2"></div></div>
    <div style="grid-column:5/8" class="cell"><span class="meta">Segmentation overlay</span><div class="seg" id="al">${["B", "C"].map((k) => `<button data-a="${k}" aria-pressed="${k === algo}">Pipeline ${k}</button>`).join("")}<button data-a="off" aria-pressed="false">Off</button></div></div>
    <p style="grid-column:8/13" class="cell meta">Specimen: BBBC039 validation ${R.short.split("_w")[0]} (${R.gt} reference nuclei). Display uses the original image's contrast stretch, so degradation stays visible.</p></div>
  <section class="g12" id="seq" aria-label="Perturbation sequence" style="grid-template-columns:repeat(5,1fr)"></section>
  <div class="g12" style="margin-top:44px">
    <div style="grid-column:1/8" class="pad-x"><div style="display:flex;justify-content:space-between;align-items:baseline"><h2 class="h-m">Performance degradation</h2>
      <select id="ck" class="under">${KINDS.slice(1).map(([k, l]) => `<option value="${k}">${l}</option>`).join("")}</select></div>
      <div id="curve" style="margin-top:14px"></div><p class="caption" id="ccap"></p></div>
    <div style="grid-column:8/13" class="pad-x"><h2 class="h-m">Observation</h2>
      <p class="small" style="margin-top:14px">The optimized pipeline (C) is best on clean images and the most robust to uneven illumination, yet it collapses under moderate noise and reduced contrast, where the simpler pipeline (B) barely changes.</p>
      <p class="small">Cause, diagnosed after the experiment: C's noise floor (median + 8σ, estimated without smoothing) rises above typical nuclear intensity once noise is added, so the safety rule deletes real nuclei. Setting k = 5 alone restores C to F1 0.914 on the diagnostic image. The frozen configuration was not changed.</p>
      <p class="meta">docs/ROBUSTNESS_FINDING_C_NOISE_FLOOR.md · run ${R.run_id}</p></div></div>`;

  function seq() {
    app.querySelector("#seq").innerHTML = KINDS.map(([k, lab], i) => {
      const f = frame(k, level), ov = showOv && f[algo] ? f[algo].p.map((p) => `<polygon points="${p}" fill="none" stroke="#FAFAF7" stroke-width=".8"/>`).join("") : "";
      return `<figure style="margin:0;border-right:${i < 4 ? "1px solid #181818" : "0"};border-bottom:1px solid #181818">
        <div style="padding:10px 12px" class="mono up">${String(i).padStart(2, "0")} / ${lab}</div>
        <svg viewBox="0 0 348 260" width="100%" style="background:#0d0d0c" role="img" aria-label="${lab} specimen"><image href="assets/img/${f.img}" width="348" height="260"/>${ov}</svg>
        <figcaption style="padding:10px 12px 14px"><p class="meta" style="min-height:2.9em">${k === "none" ? "level 0 — unmodified" : `level ${level} — ${UNITS[k](f.value)}`}</p>
          <table class="data"><tbody>${["B", "C"].map((a) => `<tr${a === algo ? ' class="em"' : ""}><td class="meta">Pipeline ${a}</td><td class="n">F1 ${fmt(f[a].f1, 3)}</td><td class="n">${f[a].pred} obj.</td></tr>`).join("")}</tbody></table></figcaption></figure>`; }).join("");
  }
  function curve() {
    const lv = [0, 1, 2, 3, 4];
    app.querySelector("#curve").innerHTML = lineChart({ series: ["A", "B", "C"].map((a) => ({ x: lv, y: lv.map((l) => popF1(a, l === 0 ? "none" : curveKind, l)), color: COL[a], label: `Pipeline ${a}` })),
      xd: [0, 4], yd: [0, 1], xl: "severity level (0 = unmodified)", yl: "F1, IoU ≥ 0.5", xfmt: (v) => v, w: 620, h: 300 });
    app.querySelector("#ccap").innerHTML = `${KINDS.find((k) => k[0] === curveKind)[1]}: levels ${R.levels[curveKind].join(", ")} (${UNITS[curveKind]("x").replace("x", "value")}). Micro-F1 over the 50 validation images at each level; perturbation seeds fixed.`;
  }
  app.querySelector("#lv").addEventListener("input", (e) => { level = +e.target.value; app.querySelector("#lvv").textContent = `${level} of 4`; seq(); });
  app.querySelectorAll("#al button").forEach((b) => b.addEventListener("click", () => { showOv = b.dataset.a !== "off"; if (showOv) algo = b.dataset.a; app.querySelectorAll("#al button").forEach((x) => x.setAttribute("aria-pressed", x === b)); seq(); }));
  app.querySelector("#ck").addEventListener("change", (e) => { curveKind = e.target.value; const c = app.querySelector("#curve"); c.style.transition = "opacity .25s"; c.style.opacity = 0; setTimeout(() => { curve(); c.style.opacity = 1; }, 250); });
  seq(); curve();
}
