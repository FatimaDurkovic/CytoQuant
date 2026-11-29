import { ALGO, data, fmt, int, legendHTML, polys, specNo, STYLE, verified, Viewer } from "../core.js";

const PANELS = [
  ["A", "Original specimen", "Hoechst 33342 channel, display contrast-stretched (p0.5–p99.8)."],
  ["B", "Reference annotation", "Manual instance masks (BBBC039v1), drawn as solid pale-violet contours."],
  ["C", "Computational prediction", "Segmentation by the selected pipeline, drawn as solid white contours."],
  ["D", "Error distribution", "Matched: solid green · false detection: dashed red · missed reference nucleus: dotted yellow. M = one prediction covering ≥ 2 reference nuclei."],
];
const centre = (p) => { const pts = p.split(" ").map((q) => q.split(",").map(Number)); return pts.reduce((a, [x, y]) => [a[0] + x / pts.length, a[1] + y / pts.length], [0, 0]); };

export async function render(app) {
  const specs = await data("specimens.json");
  const q = new URLSearchParams(location.hash.split("?")[1] || "");
  let cur = specs.find((s) => s.short === q.get("s")) || specs[0], algo = "C", spec, op = 1;
  app.innerHTML = `
  <div class="g12 page-head"><div style="grid-column:1/9" class="pad-x"><p class="kicker">02 / Ground-truth comparison</p><h1 class="display h-l">Prediction against<br>reference, object by object.</h1></div></div>
  <div class="g12 rule-t rule-b" style="align-items:end">
    <div style="grid-column:1/5" class="cell"><label class="meta" for="sp">Specimen</label><br><select id="sp" class="under" style="width:100%">${specs.map((s) => `<option value="${s.short}" ${s === cur ? "selected" : ""}>BBBC039 / ${specNo(s.index)} — ${s.short.split("_w")[0]}</option>`).join("")}</select></div>
    <div style="grid-column:5/9" class="cell"><span class="meta">Pipeline</span><div class="seg" id="al" role="group" aria-label="Pipeline">${Object.keys(ALGO).map((k) => `<button data-a="${k}" aria-pressed="${k === algo}">${k}</button>`).join("")}</div></div>
    <div style="grid-column:9/13" class="cell"><div class="field" style="border:0;padding:0"><label for="op">Overlay opacity</label><output id="opv">100%</output><input id="op" type="range" min="0" max="1" step="0.05" value="1"></div></div>
  </div>
  <figure style="margin:0" aria-label="Figure 2">
    <div class="g12" style="gap:0" id="panels">${PANELS.map(([L], i) => `<div style="grid-column:${i % 2 ? "7/13" : "1/7"};padding:${i % 2 ? "14px 0 0 7px" : "14px 7px 0 0"}">
        <div style="position:relative"><span class="fig-letter">${L}</span><div id="v${L}" style="aspect-ratio:696/520"></div></div><p class="caption" id="cap${L}"></p></div>`).join("")}</div>
    <div class="g12 hair-t" style="margin-top:8px"><div style="grid-column:1/9" class="cell">${legendHTML(["matched", "pred", "tp", "fp", "missed"])}</div>
      <p style="grid-column:9/13" class="cell meta">Panels share one zoom: Ctrl + scroll or drag any panel. Click an object to inspect it.</p></div>
    <figcaption class="g12"><p style="grid-column:1/9" class="cell small" id="figcap"></p><div style="grid-column:9/13" class="cell" id="insp"></div></figcaption>
  </figure>`;

  const views = {};
  const sync = (src) => { const v = src.view(); Object.values(views).forEach((o) => o !== src && o.setView(v)); };
  for (const [L] of PANELS) views[L] = new Viewer(app.querySelector(`#v${L}`), { w: cur.w, h: cur.h, src: `assets/img/spec_${cur.short}.png`, sync, onSelect: (t) => inspect(t) });

  function annotations() {
    const P = spec.layers[algo], G = spec.layers.GT, miss = new Set(spec.missed[algo]);
    const picks = [];
    const merge = P.filter((o) => o.merge).sort((a, b) => b.f[0] - a.f[0])[0]; if (merge) picks.push([merge, "merged nuclei"]);
    const m = G.filter((o) => miss.has(o.id)).sort((a, b) => b.f[0] - a.f[0])[0]; if (m) picks.push([m, "missed nucleus"]);
    const fp = P.filter((o) => o.c === "fp").sort((a, b) => b.f[0] - a.f[0])[0]; if (fp) picks.push([fp, "false detection"]);
    return picks.map(([o, label], i) => { const [x, y] = centre(o.p); // each annotation gets its own label row near the top, so labels never collide
      const left = x < cur.w / 2, lx = left ? Math.min(x + 110, cur.w - 150) : Math.max(x - 110, 150), ly = 34 + i * 30, anchor = left ? "start" : "end";
      return `<g class="ann" font-family="IBM Plex Mono,monospace" font-size="11"><line x1="${x}" y1="${y}" x2="${lx}" y2="${ly}" stroke="#FAFAF7" stroke-width=".8" vector-effect="non-scaling-stroke"/><circle cx="${x}" cy="${y}" r="3" fill="none" stroke="#FAFAF7"/>
        <text x="${lx + (anchor === "start" ? 4 : -4)}" y="${ly - 4}" text-anchor="${anchor}" fill="#FAFAF7" style="paint-order:stroke" stroke="#181818" stroke-width="3">${String.fromCharCode(97 + i)}. ${label}</text></g>`; }).join("");
  }

  function draw() {
    const P = spec.layers[algo], G = spec.layers.GT, miss = new Set(spec.missed[algo]), mt = spec.metrics[algo];
    views.A.svg.innerHTML = "";
    views.B.svg.innerHTML = polys(G, () => "matched", () => 'data-layer="GT"');
    views.C.svg.innerHTML = polys(P, () => "pred", () => `data-layer="${algo}"`);
    views.D.svg.innerHTML = polys(P, (o) => o.c, () => `data-layer="${algo}"`) + polys(G.filter((o) => miss.has(o.id)), () => "missed", () => 'data-layer="GT"') +
      P.filter((o) => o.merge).map((o) => { const [x, y] = centre(o.p); return `<text x="${x}" y="${y + 4}" text-anchor="middle" font-family="IBM Plex Mono,monospace" font-size="11" fill="#FAFAF7" stroke="#181818" stroke-width="3" style="paint-order:stroke">M</text>`; }).join("") + annotations();
    ["B", "C", "D"].forEach((L) => views[L].svg.style.opacity = op);
    const caps = { A: PANELS[0][2], B: `${PANELS[1][2]} n = ${G.length}.`, C: `${PANELS[2][2]} Pipeline ${algo}: n = ${mt.pred}.`, D: `${PANELS[3][2]} ${mt.tp} matched · ${mt.fp} false · ${mt.fn} missed · ${mt.merges} merges.` };
    PANELS.forEach(([L, t]) => app.querySelector(`#cap${L}`).innerHTML = `<b>${L}. ${t}.</b> ${caps[L]}`);
    app.querySelector("#figcap").innerHTML = `<b>Figure 2.</b> BBBC039 test specimen ${specNo(spec.index)} (${spec.short.split("_w")[0]}), pipeline ${algo} — ${ALGO[algo].name}. Objects are matched one-to-one at IoU ≥ 0.5 (Hungarian assignment). Image F1 = ${fmt(mt.f1, 3)}, foreground Dice = ${fmt(mt.dice, 3)}. ${algo === "D" ? "Pipeline D is an external model whose training data included BBBC039." : ""} ${verified("test split")}`;
  }

  function inspect(t) {
    const box = app.querySelector("#insp");
    if (!t) { box.innerHTML = `<p class="meta">No object selected.</p>`; return; }
    const L = t.dataset.layer, o = spec.layers[L].find((x) => x.id === +t.dataset.oid);
    const status = L === "GT" ? (spec.missed[algo].includes(o.id) ? STYLE.missed.label : `matched by ${algo}`) : STYLE[o.c].label + (o.iou ? `, IoU ${fmt(o.iou, 3)}` : "") + (o.merge ? ", merges ≥ 2 nuclei" : "");
    box.innerHTML = `<p class="mono">N° ${String(o.id).padStart(3, "0")} — ${L === "GT" ? "reference" : "prediction"}<br>${status}<br>area ${int(Math.round(o.f[0]))} px² · circularity ${fmt(o.f[2], 3)}</p>`;
  }

  async function load() {
    spec = await data(`spec_${cur.short}.json`);
    Object.values(views).forEach((v) => v.setSrc(`assets/img/spec_${cur.short}.png`, cur.w, cur.h));
    draw(); inspect(null);
  }
  app.querySelector("#sp").addEventListener("change", (e) => { cur = specs.find((s) => s.short === e.target.value); load(); });
  app.querySelectorAll("#al button").forEach((b) => b.addEventListener("click", () => { algo = b.dataset.a; app.querySelectorAll("#al button").forEach((x) => x.setAttribute("aria-pressed", x === b)); draw(); }));
  app.querySelector("#op").addEventListener("input", (e) => { op = +e.target.value; app.querySelector("#opv").textContent = Math.round(op * 100) + "%"; ["B", "C", "D"].forEach((L) => views[L].svg.style.opacity = op); });
  await load();
}
