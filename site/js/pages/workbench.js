import { ALGO, data, fmt, FEAT_LABEL, int, legendHTML, polys, specNo, STYLE, verified, Viewer } from "../core.js";

const UI_A = { threshold: "otsu", tophat_radius: 0, sigma: 0, noise_k: 0, min_size: 0, watershed: false, h: 0, min_solidity: 0, fill_holes: false };
const CONTROLS = [
  ["threshold", "Threshold rule", "select", ["otsu", "otsu_log", "li", "triangle"], "global threshold; log variant resists bright outliers"],
  ["tophat_radius", "Background subtraction radius", "range", [0, 80, 5], "top-hat disc, px (0 = off)"],
  ["sigma", "Gaussian blur σ", "range", [0, 4, 0.5], "px"],
  ["noise_k", "Noise floor", "range", [0, 10, 0.5], "threshold ≥ median + k · σnoise"],
  ["min_size", "Minimum object area", "range", [0, 200, 5], "px²"],
  ["watershed", "Watershed separation", "check"],
  ["h", "Marker depth h", "range", [0, 6, 0.5], "px, h-maxima of distance map"],
  ["min_solidity", "Morphological cleanup — min. solidity", "range", [0, 1, 0.05], "removes notched objects (0 = off)"],
  ["fill_holes", "Fill holes", "check"],
];

export async function render(app) {
  const [specs, cfgs] = await Promise.all([data("specimens.json"), data("configs.json")]);
  const q = new URLSearchParams(location.hash.split("?")[1] || "");
  let cur = specs.find((s) => s.short === q.get("s")) || specs[0];
  let algo = "C", mode = "errors", opacity = 0.9, spec = null, sel = null;
  const frozenUI = (a) => a === "A" ? { ...UI_A } : a === "D" ? null : { ...cfgs[a].defaults, ...cfgs[a].frozen };
  let params = frozenUI(algo);

  app.innerHTML = `
  <div class="g12 page-head"><div style="grid-column:1/8" class="pad-x"><p class="kicker">01 / Image workbench</p><h1 class="display h-l">Specimen workbench</h1></div>
    <p style="grid-column:9/13;align-self:end" class="pad-x small muted">Results shown are the saved outputs of each frozen configuration on the held-out test split. Parameter edits are recorded but cannot be executed in this static prototype.</p></div>
  <div class="g12 rule-t rule-b" style="align-items:start">
    <aside class="wb-side" style="grid-column:1/4;border-right:1px solid #181818" aria-label="Specimen index">
      <div class="cell hair-b"><label class="meta" for="ds">Dataset</label><br>
        <select id="ds" class="under" style="width:100%"><option>BBBC039 v1 — held-out test split</option><option disabled>TXL-PBC — detection task (see Dataset archive)</option></select></div>
      <ol id="catalog" style="list-style:none;margin:0;padding:0"></ol>
    </aside>
    <section id="wb-center" style="grid-column:4/10;border-right:1px solid #181818" aria-label="Specimen viewport">
      <div class="cell hair-b" style="display:flex;gap:14px;align-items:center;justify-content:space-between">
        <div class="seg" role="group" aria-label="Display mode" id="modes" style="flex:0 0 62%">
          ${[["original", "Original"], ["seg", "Segmentation"], ["gt", "Ground truth"], ["errors", "Errors"]].map(([k, l]) => `<button data-m="${k}" aria-pressed="${k === mode}">${l}</button>`).join("")}</div>
        <div class="seg" role="group" aria-label="Zoom"><button data-z="out" aria-label="Zoom out">−</button><button data-z="fit">Fit</button><button data-z="in" aria-label="Zoom in">+</button></div></div>
      <div id="vp" style="height:min(62vh,620px)" aria-label="Microscopy specimen. Drag to pan; Ctrl plus scroll, or the plus and minus keys, to zoom; 0 to fit."></div>
      <div class="cell hair-t" style="display:grid;grid-template-columns:repeat(3,1fr);gap:18px">
        <div class="field" style="border:0;padding:0"><label for="op">Overlay opacity</label><output id="opv">90%</output><input id="op" type="range" min="0" max="1" step="0.05" value="0.9"></div>
        <div class="field" style="border:0;padding:0"><label for="br">Brightness</label><output id="brv">100%</output><input id="br" type="range" min="0.5" max="2" step="0.05" value="1"></div>
        <div class="field" style="border:0;padding:0"><label for="ct">Contrast</label><output id="ctv">100%</output><input id="ct" type="range" min="0.5" max="2.5" step="0.05" value="1"></div></div>
      <div class="cell hair-t" id="legend"></div>
    </section>
    <aside class="wb-side" style="grid-column:10/13" aria-label="Processing controls">
      <div class="cell hair-b"><p class="meta">Pipeline</p><div id="algos"></div></div>
      <div class="cell" id="ctrls"></div>
      <div class="cell"><button class="btn solid" id="run" style="width:100%;justify-content:space-between;padding:14px">Run analysis <span>▸</span></button>
        <p class="meta" id="runmsg" aria-live="polite" style="margin-top:8px;min-height:3em"></p></div>
    </aside>
  </div>
  <div class="g12" style="margin-top:28px">
    <div style="grid-column:1/7" class="pad-x"><div style="display:flex;justify-content:space-between;align-items:baseline"><h2 class="h-m">Result</h2><span id="vtag"></span></div><table class="data" id="res" style="margin-top:10px"></table></div>
    <div style="grid-column:7/13" class="pad-x"><div style="display:flex;justify-content:space-between;align-items:baseline"><h2 class="h-m">Selected object</h2><span class="meta">click a contour</span></div><div id="obj" style="margin-top:10px"></div></div>
  </div>`;

  const cat = app.querySelector("#catalog");
  cat.innerHTML = specs.map((s) => `<li><button data-s="${s.short}" class="catrow" style="all:unset;box-sizing:border-box;cursor:pointer;display:grid;grid-template-columns:26px 56px 1fr;gap:8px;width:100%;padding:8px 12px;border-bottom:1px solid #B6B5AC">
      <span class="mono">${String(specs.indexOf(s) + 1).padStart(2, "0")}</span>
      <img src="assets/img/thumb_${s.short}.png" alt="" width="56" height="42" style="filter:grayscale(1)">
      <span><span style="display:block;font-size:13px">BBBC039 / ${specNo(s.index)}</span><span class="meta">${s.short.split("_w")[0]} · ${s.gt} nuclei<br>${s.w}×${s.h} px · 12-bit${s.saturated ? " · saturated" : ""}</span></span></button></li>`).join("");

  const vp = new Viewer(app.querySelector("#vp"), { w: cur.w, h: cur.h, src: `assets/img/spec_${cur.short}.png`, onSelect: (t) => select(t ? +t.dataset.oid : null, t?.dataset.layer) });

  function draw() {
    if (!spec) return;
    const L = spec.layers, svg = vp.svg;
    const layer = (k) => (L[k] || []);
    let html = "";
    if (mode === "seg") html = `<g class="layer" data-l="${algo}">${polys(layer(algo), () => "pred", (o) => `data-layer="${algo}"`)}</g>`;
    if (mode === "gt") html = `<g class="layer">${polys(layer("GT"), () => "matched", () => 'data-layer="GT"')}</g>`;
    if (mode === "errors") {
      const miss = new Set(spec.missed[algo]);
      html = `<g class="layer">${polys(layer(algo), (o) => o.c, () => `data-layer="${algo}"`)}</g>`;
      html += `<g class="layer">${polys(layer("GT").filter((o) => miss.has(o.id)), () => "missed", () => 'data-layer="GT"')}</g>`;
    }
    if (sel) {
      const o = layer(sel.layer).find((x) => x.id === sel.id);
      if (o) { const pts = o.p.split(" ").map((p) => p.split(",").map(Number)); const cx = Math.max(...pts.map((p) => p[0])), cy = Math.min(...pts.map((p) => p[1]));
        html += `<polygon points="${o.p}" fill="rgba(200,230,91,.35)" stroke="#C8E65B" stroke-width="2.2" vector-effect="non-scaling-stroke"/>
          <g style="font:10px IBM Plex Mono,monospace"><line x1="${cx}" y1="${cy}" x2="${cx + 26}" y2="${cy - 22}" stroke="#FAFAF7" stroke-width="1" vector-effect="non-scaling-stroke"/>
          <rect x="${cx + 26}" y="${cy - 34}" width="62" height="14" fill="#181818"/><text x="${cx + 30}" y="${cy - 24}" fill="#FAFAF7">N° ${String(o.id).padStart(3, "0")}</text></g>`; }
    }
    svg.innerHTML = html;
    svg.style.opacity = mode === "original" ? 0 : opacity;
    app.querySelector("#legend").innerHTML = mode === "errors" ? legendHTML(["tp", "fp", "missed"])
      : mode === "seg" ? legendHTML(["pred"]) : mode === "gt" ? legendHTML(["matched"]) : `<span class="meta">Raw specimen, display contrast-stretched (p0.5–p99.8). Analysis uses raw 12-bit values.</span>`;
  }

  function results() {
    const m = spec.metrics[algo], b = window.__bench;
    const runId = b ? b.runs[algo].run_id : "";
    app.querySelector("#vtag").innerHTML = verified(runId.slice(0, 15) + "…");
    app.querySelector("#res").innerHTML = `<tbody>
      ${[["Specimen", `BBBC039 / ${specNo(spec.index)} <span class="meta">(${spec.short}, test split)</span>`], ["Pipeline", `${algo} — ${ALGO[algo].name}`],
        ["Detected nuclei", int(m.pred)], ["Reference nuclei", int(m.gt)], ["Matched / false / missed", `${m.tp} / ${m.fp} / ${m.fn}`],
        ["F1 (IoU ≥ 0.5)", fmt(m.f1, 3)], ["Foreground Dice", fmt(m.dice, 3)], ["Merged / split", `${m.merges} / ${m.splits}`],
        ["Processing time", `${fmt(m.time, 3)} s <span class="meta">${algo === "D" ? "Cellpose, CPU" : "single run, CPU"}</span>`], ["Mean object area", `${int(Math.round(m.mean_area))} px²`]]
        .map(([k, v]) => `<tr><td class="meta" style="width:42%">${k}</td><td class="num">${v}</td></tr>`).join("")}</tbody>`;
  }

  function select(id, layer) {
    sel = id ? { id, layer: layer || algo } : null; draw();
    const box = app.querySelector("#obj");
    if (!sel) { box.innerHTML = `<p class="small muted">No object selected. Click a contour in the viewport (segmentation, ground-truth or error mode).</p>`; return; }
    const o = spec.layers[sel.layer].find((x) => x.id === id);
    const st = o.c ? STYLE[o.c] : null;
    box.innerHTML = `<table class="data"><tbody>
      <tr><td class="meta" style="width:42%">Object</td><td>N° ${String(o.id).padStart(3, "0")} · ${sel.layer === "GT" ? "reference annotation" : "prediction, pipeline " + sel.layer}</td></tr>
      <tr><td class="meta">Match status</td><td>${sel.layer === "GT" ? (spec.missed[algo].includes(o.id) ? `missed by pipeline ${algo}` : `matched by pipeline ${algo}`) : st ? st.label : "—"}${o.iou ? ` · IoU ${fmt(o.iou, 3)}` : ""}${o.merge ? " · merges ≥ 2 reference nuclei" : ""}${o.split ? " · split into fragments" : ""}</td></tr>
      ${o.f.map((v, i) => `<tr><td class="meta">${FEAT_LABEL[i]}</td><td class="num">${v === null ? "—" : fmt(v, i < 2 || i > 4 ? 1 : 3)} <span class="meta">${["px²", "px", "", "", "", "px", "12-bit a.u."][i]}</span></td></tr>`).join("")}
      <tr><td class="meta">Border</td><td>${o.b ? "touches image edge — shape measurements are truncated" : "interior"}</td></tr></tbody></table>`;
  }

  function controls() {
    const box = app.querySelector("#ctrls");
    if (algo === "D") { const mi = cfgs.D.model;
      box.innerHTML = `<p class="small">External pretrained model; it has no CytoQuant parameters.</p><table class="data"><tbody>
        <tr><td class="meta">Model</td><td>${mi.model}</td></tr><tr><td class="meta">Version</td><td>Cellpose ${mi.cellpose_version}</td></tr>
        <tr><td class="meta">Diameter</td><td class="num">${fmt(mi.diameter_px, 2)} px</td></tr><tr><td class="meta">Device</td><td>${mi.device}</td></tr></tbody></table>
        <p class="tag caution" style="margin-top:12px">training data included BBBC039</p>`; return; }
    box.innerHTML = CONTROLS.map(([k, label, type, arg, hint]) => {
      const v = params[k];
      if (type === "select") return `<div class="field"><label for="c-${k}">${label}</label><select id="c-${k}" class="under" data-k="${k}">${arg.map((o) => `<option ${o === v ? "selected" : ""}>${o}</option>`).join("")}</select><span class="hint">${hint}</span></div>`;
      if (type === "check") return `<label class="check"><input type="checkbox" data-k="${k}" ${v ? "checked" : ""}> ${label}</label>`;
      return `<div class="field"><label for="c-${k}">${label}</label><output id="o-${k}">${v}</output><input id="c-${k}" type="range" min="${arg[0]}" max="${arg[1]}" step="${arg[2]}" value="${v}" data-k="${k}"><span class="hint">${hint}</span></div>`;
    }).join("") + `<p class="meta" style="margin-top:10px">Frozen configuration: ${cfgs[algo].file} (v${cfgs[algo].version})</p>`;
    box.querySelectorAll("[data-k]").forEach((inp) => inp.addEventListener("input", () => {
      const k = inp.dataset.k; params[k] = inp.type === "checkbox" ? inp.checked : inp.type === "range" ? +inp.value : inp.value;
      const out = box.querySelector(`#o-${k}`); if (out) out.textContent = params[k]; status(); }));
  }

  const changed = () => algo !== "D" && JSON.stringify(Object.keys(frozenUI(algo)).filter((k) => CONTROLS.some((c) => c[0] === k)).map((k) => params[k])) !==
    JSON.stringify(Object.keys(frozenUI(algo)).filter((k) => CONTROLS.some((c) => c[0] === k)).map((k) => frozenUI(algo)[k]));
  function status(msg) { app.querySelector("#runmsg").innerHTML = msg || (changed() ? "Parameters differ from the frozen configuration." : "Frozen configuration loaded."); }

  function algos() {
    app.querySelector("#algos").innerHTML = Object.entries(ALGO).map(([k, a]) => `<label class="check" style="align-items:flex-start"><input type="radio" name="algo" value="${k}" ${k === algo ? "checked" : ""} style="border-radius:0"> <span><b style="font-weight:500">${k}</b> ${a.name}</span></label>`).join("");
    app.querySelectorAll("input[name=algo]").forEach((r) => r.addEventListener("change", () => { algo = r.value; params = frozenUI(algo); sel = null; controls(); status(); draw(); results(); select(null); }));
  }

  async function load(s) {
    cur = s; sel = null;
    cat.querySelectorAll(".catrow").forEach((b) => { const on = b.dataset.s === s.short; b.style.boxShadow = on ? "inset 3px 0 0 #181818" : ""; b.style.background = on ? "#FAFAF7" : ""; b.setAttribute("aria-current", on); });
    vp.setSrc(`assets/img/spec_${s.short}.png`, s.w, s.h);
    spec = await data(`spec_${s.short}.json`); draw(); results(); select(null);
  }

  window.__bench = await data("benchmarks.json");
  cat.addEventListener("click", (e) => { const b = e.target.closest(".catrow"); if (b) load(specs.find((s) => s.short === b.dataset.s)); });
  app.querySelectorAll("#modes button").forEach((b) => b.addEventListener("click", () => { mode = b.dataset.m; app.querySelectorAll("#modes button").forEach((x) => x.setAttribute("aria-pressed", x === b)); draw(); }));
  app.querySelectorAll("[data-z]").forEach((b) => b.addEventListener("click", () => b.dataset.z === "fit" ? vp.fit() : vp.zoom(b.dataset.z === "in" ? 1.3 : 1 / 1.3)));
  const filt = () => { vp.img.style.filter = `brightness(${app.querySelector("#br").value}) contrast(${app.querySelector("#ct").value})`;
    app.querySelector("#brv").textContent = Math.round(app.querySelector("#br").value * 100) + "%"; app.querySelector("#ctv").textContent = Math.round(app.querySelector("#ct").value * 100) + "%"; };
  app.querySelector("#br").addEventListener("input", filt); app.querySelector("#ct").addEventListener("input", filt);
  app.querySelector("#op").addEventListener("input", (e) => { opacity = +e.target.value; app.querySelector("#opv").textContent = Math.round(opacity * 100) + "%"; draw(); });
  app.querySelector("#run").addEventListener("click", () => {
    if (changed()) { status(`<b style="color:#181818">Not run.</b> Edited parameters can't be executed in the browser. Save them as a new config and run <code>scripts/run_benchmark.py</code> on the validation split; the viewport still shows the frozen result.`); return; }
    vp.svg.style.opacity = 0; setTimeout(() => { draw(); status(`Loaded saved result of pipeline ${algo} for BBBC039 / ${specNo(spec.index)}.`); }, 250); });
  // side columns never run taller than the specimen column: they scroll inside its height (no dead space)
  const center = app.querySelector("#wb-center"), sides = app.querySelectorAll(".wb-side");
  const syncH = () => sides.forEach((a) => { const wide = innerWidth > 900; a.style.maxHeight = wide ? center.offsetHeight + "px" : ""; a.style.overflowY = wide ? "auto" : ""; });
  new ResizeObserver(syncH).observe(center);
  algos(); controls(); status(); await load(cur);
}
