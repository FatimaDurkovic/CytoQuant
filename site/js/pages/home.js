import { data, fmt, int, pct } from "../core.js";
import { sym } from "../symbols.js";

const SECTIONS = [
  ["01", "IMAGE WORKBENCH", "workbench", sym.microscopy],
  ["02", "GROUND-TRUTH COMPARISON", "comparison", sym.comparison],
  ["03", "QUANTITATIVE BENCHMARKS", "benchmarks", sym.benchmark],
  ["04", "MORPHOLOGY ATLAS", "atlas", sym.measurement],
  ["05", "ROBUSTNESS EXPERIMENTS", "robustness", sym.robustness],
  ["06", "FAILURE ANALYSIS", "failures", sym.failure],
  ["07", "DATASET ARCHIVE", "datasets", sym.dataset],
  ["08", "RESEARCH DOCUMENTATION", "documentation", sym.documentation],
];

const area = (pts) => { let s = 0; for (let i = 0; i < pts.length; i++) { const [x1, y1] = pts[i], [x2, y2] = pts[(i + 1) % pts.length]; s += x1 * y2 - x2 * y1; } return Math.abs(s) / 2; };
const centroid = (pts) => pts.reduce((a, [x, y]) => [a[0] + x / pts.length, a[1] + y / pts.length], [0, 0]);

function composition(hero) {
  const P = hero.polys.map((s) => s.split(" ").map((q) => q.split(",").map(Number)));
  const meta = P.map((p, i) => ({ i, a: area(p), c: centroid(p) }));
  const byA = [...meta].sort((a, b) => b.a - a.a);
  const pigments = [["#C8E65B", 0], ["#E88CB9", 3], ["#E7CB65", 7], ["#9F98C5", 12], ["#C8E65B", 19], ["#E88CB9", 27], ["#87976A", 33]];
  const blobs = pigments.map(([col, k], j) => { const m = byA[k % byA.length]; const r = 70 + (j % 3) * 30;
    return `<circle class="pig p${j % 3}" cx="${m.c[0]}" cy="${m.c[1]}" r="${r}" fill="${col}" opacity=".7"/>`; }).join("");
  const filled = new Set(pigments.map(([, k]) => byA[k % byA.length].i));
  const tint = { 0: "#C8E65B", 1: "#E88CB9", 2: "#E7CB65" };
  const outlines = P.map((p, i) => `<polygon points="${hero.polys[i]}" fill="${filled.has(i) ? tint[i % 3] : "none"}" fill-opacity="${filled.has(i) ? 0.45 : 0}" stroke="#181818" stroke-width="${filled.has(i) ? 0.9 : 0.55}"/>`).join("");
  const notes = [byA[0], byA[5], byA[40], byA[byA.length - 12]].map((m, j) => {
    const [x, y] = m.c; const tx = j % 2 ? hero.w + 24 : -24, anchor = j % 2 ? "start" : "end", ty = 70 + j * 120;
    return `<g class="note"><line x1="${x}" y1="${y}" x2="${tx}" y2="${ty}" stroke="#181818" stroke-width=".6"/><circle cx="${x}" cy="${y}" r="2.2" fill="#181818"/>
      <text x="${tx + (j % 2 ? 6 : -6)}" y="${ty + 3}" text-anchor="${anchor}" font-family="IBM Plex Mono,monospace" font-size="10.5">N°${String(m.i + 1).padStart(3, "0")}  ${int(Math.round(m.a))} px²</text></g>`; }).join("");
  return `<svg viewBox="-150 -10 ${hero.w + 300} ${hero.h + 40}" width="100%" role="img" aria-labelledby="fig0">
    <defs><filter id="bloom" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="38"/></filter></defs>
    <g filter="url(#bloom)" style="mix-blend-mode:multiply">${blobs}</g>
    <g style="mix-blend-mode:multiply">${outlines}</g>${notes}
    <g transform="translate(0,${hero.h + 22})" font-family="IBM Plex Mono,monospace" font-size="10"><line x1="0" x2="100" y1="0" y2="0" stroke="#181818"/><line x1="0" x2="0" y1="-4" y2="4" stroke="#181818"/><line x1="100" x2="100" y1="-4" y2="4" stroke="#181818"/><text x="108" y="3.5">100 px</text></g></svg>`;
}

const preview = {
  async workbench() { const sp = await data("specimens.json");
    return `<div style="grid-column:2/7" class="pad-x"><p class="lede">Open a fluorescence specimen, switch between four segmentation methods and inspect any nucleus: contour, measurements and whether it matched the reference annotation.</p></div>
      <div style="grid-column:7/13;display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:#181818;border:1px solid #181818">${sp.slice(0, 8).map((s) => `<a href="#/workbench?s=${s.short}" style="background:#0d0d0c;display:block"><img src="assets/img/thumb_${s.short}.png" alt="Specimen ${s.short}" style="width:100%;filter:grayscale(1)"></a>`).join("")}</div>`; },
  async comparison() { const b = await data("benchmarks.json"); const p = b.runs.C.primary;
    return `<div style="grid-column:2/8" class="pad-x"><p class="lede">A four-panel figure — original, reference annotation, prediction, error map — with synchronized zoom. Errors are drawn with distinct line patterns, not colour alone.</p></div>
      <div style="grid-column:8/13" class="pad-x mono">Algorithm C, held-out test split<br>${int(p.tp)} matched · ${int(p.fp)} false · ${int(p.fn)} missed of ${int(p.n_gt_objects)} reference nuclei</div>`; },
  async benchmarks() { const b = await data("benchmarks.json");
    return `<div style="grid-column:2/6" class="pad-x"><p class="lede">Each frozen configuration was evaluated once on 50 held-out images. F1 at IoU ≥ 0.5:</p></div>
      <div style="grid-column:6/13;display:grid;grid-template-columns:repeat(4,1fr)">${["A", "B", "C", "D"].map((k) => `<div class="pad-x" style="border-left:1px solid #B6B5AC"><div class="display" style="font-size:52px">${fmt(b.runs[k].primary.f1, 3).slice(1)}</div><div class="mono muted">${k}${k === "D" ? " · external, see caveat" : ""}</div></div>`).join("")}</div>`; },
  async atlas() { const a = await data("atlas.json");
    return `<div style="grid-column:2/6" class="pad-x"><p class="lede">${a.nuclei.length} segmented nuclei arranged by their own measurements. Select one to read its contour, location and seven morphological features.</p></div>
      <div style="grid-column:6/13;display:flex;gap:0;overflow:hidden;border:1px solid #181818">${a.nuclei.filter((_, i) => i % 4 === 0).slice(0, 12).map((n) => `<img src="assets/img/${n.img}" alt="" style="width:8.33%;aspect-ratio:1;object-fit:cover;filter:grayscale(1) contrast(1.1)">`).join("")}</div>`; },
  async robustness() { const r = await data("robustness.json"); const pop = r.population; const f = (a, k, l) => pop.find((q) => q.algorithm === a && q.perturbation === k && q.level_index === l)?.f1;
    return `<div style="grid-column:2/8" class="pad-x"><p class="lede">Controlled degradations — noise, blur, low contrast, uneven illumination — at four severities. The optimized pipeline was the fragile one.</p></div>
      <div style="grid-column:8/13" class="pad-x mono">Gaussian noise, level 2 (validation, n = 50)<br>B ${fmt(f("B", "gaussian_noise", 2), 2)} · C ${fmt(f("C", "gaussian_noise", 2), 2)} F1</div>`; },
  async failures() { const f = await data("failures.json");
    return `<div style="grid-column:2/7" class="pad-x"><p class="lede">An archive of what went wrong and why: missed fragments, false detections in an empty field, splits, merges, a hijacked threshold, crowding.</p></div>
      <div style="grid-column:7/13;display:grid;grid-template-columns:repeat(6,1fr);gap:1px;background:#181818;border:1px solid #181818">${f.map((e) => `<img src="assets/img/${e.img}" alt="${e.title}" style="width:100%;aspect-ratio:1;object-fit:cover">`).join("")}</div>`; },
  async datasets() { const d = await data("datasets.json");
    return `<div style="grid-column:2/7" class="pad-x"><p class="lede">Two public datasets, audited from the files: nuclear instance segmentation (BBBC039) and blood-cell bounding-box detection (TXL-PBC). Kept as separate tasks.</p></div>
      <div style="grid-column:7/13" class="pad-x mono">BBBC039v1 — ${d.bbbc039.n_image_files} images · ${int(d.bbbc039.total_nuclei)} nuclei · CC0<br>TXL-PBC — ${int(d.txlpbc.n_images_total)} images · ${int(d.txlpbc.n_boxes_total)} boxes · MIT</div>`; },
  async documentation() { return `<div style="grid-column:2/9" class="pad-x"><p class="lede">Abstract, methods, results, limitations and references, plus achievement statements traced to their benchmark runs. Not peer reviewed.</p></div>`; },
};

export async function render(app) {
  const hero = await data("hero.json");
  app.innerHTML = `
  <section class="g12" style="min-height:calc(100vh - 70px);grid-template-rows:auto 1fr auto auto;padding-top:22px">
    <div style="grid-column:1/4;grid-row:1" class="pad-x mono up" >Independent research project<br>Computational pathobiology<br>Version 0.1 — 2027</div>
    <div style="grid-column:4/6;grid-row:1" class="pad-x meta">Specimen<br>BBBC039 / ${hero.stem.replace("IXMtest_", "").slice(0, 6)}<br>Hoechst 33342, U2OS</div>
    <figure style="grid-column:5/13;grid-row:1/3;margin:0;align-self:start" class="hero-fig">${composition(hero)}
      <figcaption id="fig0" class="caption" style="margin-left:14%">Fig. 0 — Ground-truth nuclear contours, BBBC039 test specimen ${hero.stem.replace("IXMtest_", "").slice(0, 6)} (n = ${hero.polys.length}). Labels give polygon area. Pigment fields are decorative and encode no measurement.</figcaption></figure>
    <h1 class="display h-xl" style="grid-column:1/10;grid-row:3;padding:0 0 18px 10px;position:relative;z-index:2;margin-top:-1.1em">Making the<br>microscopic<br>measurable.</h1>
    <p class="lede" style="grid-column:1/6;grid-row:4;padding:0 14px 36px">CytoQuant investigates computational methods for detecting, segmenting and quantifying biological structures through reproducible scientific analysis.</p>
    <div style="grid-column:9/13;grid-row:4;align-self:end;padding:0 14px 36px" class="small">First visit? <button class="btn" data-guide-open style="margin-top:8px;padding:8px 12px">Open the guide</button>
      <span class="meta" style="display:block;margin-top:8px">Short, page-by-page instructions. Index of the research instrument below ↓</span></div>
  </section>
  <section class="acc" aria-label="Research index">${SECTIONS.map(([n, t, r, s]) => `
    <div class="acc-row" data-r="${r}" data-open="false">
      <button class="acc-head" aria-expanded="false" aria-controls="acc-${r}" id="acc-h-${r}">
        <span class="no">${n} /</span><span class="tt">${t}</span><span class="sym">${s}</span><span class="pm" aria-hidden="true">+</span></button>
      <div class="acc-body" id="acc-${r}" role="region" aria-labelledby="acc-h-${r}"><div><div class="acc-inner" data-fill></div></div></div>
    </div>`).join("")}</section>`;
  app.querySelectorAll(".acc-row").forEach((row) => {
    const btn = row.querySelector(".acc-head");
    btn.addEventListener("click", async () => {
      const open = row.dataset.open !== "true";
      row.dataset.open = open; btn.setAttribute("aria-expanded", open);
      const fill = row.querySelector("[data-fill]");
      if (open && !fill.dataset.done) {
        const r = row.dataset.r;
        fill.innerHTML = (await preview[r]()) + `<div style="grid-column:2/13;padding:22px 14px 0"><a class="btn solid" href="#/${r}">Open ${SECTIONS.find((s) => s[2] === r)[1].toLowerCase()}</a></div>`;
        fill.dataset.done = 1;
      }
    });
  });
}
