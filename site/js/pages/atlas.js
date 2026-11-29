import { data, fmt, FEAT_LABEL, int, specNo } from "../core.js";
import { radial } from "../charts.js";

const QCOL = ["#87976A", "#C8E65B", "#E7CB65", "#E88CB9"]; // intensity quartiles, low → high
const UNIT = ["px²", "px", "", "", "", "px", "a.u."];
const DIG = [0, 1, 3, 3, 3, 1, 0];

export async function render(app) {
  const [A, specs] = await Promise.all([data("atlas.json"), data("specimens.json")]);
  const N = A.nuclei, pop = A.population;
  const col = (i) => pop.map((r) => r[i]).filter((v) => v !== null).sort((a, b) => a - b);
  const cols = A.features.map((_, i) => col(i));
  const pctl = (i, v) => { const c = cols[i]; let lo = 0, hi = c.length; while (lo < hi) { const m = (lo + hi) >> 1; c[m] < v ? lo = m + 1 : hi = m; } return lo / c.length; };
  const iq = cols[6], q = [0.25, 0.5, 0.75].map((p) => iq[Math.floor(p * (iq.length - 1))]);
  const quart = (v) => q.filter((t) => v > t).length;
  let selN = N[Math.floor(N.length / 2)], view = "plate";

  app.innerHTML = `
  <div class="g12 page-head"><div style="grid-column:1/9" class="pad-x"><p class="kicker">04 / Morphology atlas</p><h1 class="display h-l">A collection of<br>segmented nuclei.</h1></div>
    <div style="grid-column:9/13;align-self:end" class="pad-x"><div class="seg" role="group" aria-label="Atlas view" id="views"><button data-v="plate" aria-pressed="true">Plate</button><button data-v="catalog" aria-pressed="false">Catalog</button></div></div></div>
  <div class="g12 rule-t" style="align-items:start">
    <figure style="grid-column:1/8;margin:0;border-right:1px solid #181818;padding:18px 0 0" id="plateFig"></figure>
    <section style="grid-column:8/13" id="sheet" aria-live="polite"></section>
  </div>`;

  /* ---------- plate ---------- */
  const SC = 1.3; // uniform drawing scale for specimens on the plate
  const S = 820, C = S / 2, R0 = 70, R1 = 340, A0 = -150, A1 = 150; // degrees, gap at the bottom for the legend
  const circ = cols[2], area = cols[0];
  const qv = (c, p) => c[Math.floor(p * (c.length - 1))];
  const cMin = Math.floor(qv(circ, 0.01) * 20) / 20, cMax = Math.ceil(qv(circ, 0.99) * 20) / 20; // axis spans the population's 1st–99th percentile
  const aMin = Math.sqrt(150), aMax = Math.sqrt(Math.ceil(Math.max(...N.map((n) => n.f[0])) / 250) * 250);
  const ang = (c) => (A0 + ((Math.min(Math.max(c, cMin), cMax) - cMin) / (cMax - cMin)) * (A1 - A0)) * Math.PI / 180;
  const rad = (a) => R0 + ((Math.sqrt(a) - aMin) / (aMax - aMin)) * (R1 - R0);
  const pos = (n) => { const t = ang(n.f[2]), r = rad(n.f[0]); return [C + Math.sin(t) * r, C - Math.cos(t) * r]; };
  // exact data positions, then a light repulsion so drawn specimens do not overlap
  const P = N.map((n) => { const [x, y] = pos(n); return { n, x0: x, y0: y, x, y, r: Math.max(n.w, n.h) * 0.36 * SC }; });
  for (let it = 0; it < 160; it++) for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) {
    const a = P[i], b = P[j], dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 0.01, min = a.r + b.r + 3;
    if (d < min) { const m = (min - d) / 2, ux = dx / d, uy = dy / d; a.x -= ux * m; a.y -= uy * m; b.x += ux * m; b.y += uy * m; }
  }
  const aTicks = [250, 500, 750, 1000, 1500, 2000].filter((v) => Math.sqrt(v) <= aMax && Math.sqrt(v) >= aMin);
  const cTicks = []; for (let c = cMin; c <= cMax + 1e-9; c += 0.05) cTicks.push(+c.toFixed(2));

  const plateSVG = () => `<svg viewBox="0 0 ${S} ${S + 40}" width="100%" role="img" aria-label="Plate of ${N.length} nuclei positioned by circularity (angle) and area (radius)">
    <defs><filter id="halo" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="9"/></filter>
      ${P.map((p) => `<clipPath id="cl${p.n.n}"><polygon points="${p.n.p}"/></clipPath>`).join("")}</defs>
    <g font-family="IBM Plex Mono,monospace" font-size="9.5" fill="#64645F">
      ${aTicks.map((v) => `<circle cx="${C}" cy="${C}" r="${rad(v)}" fill="none" stroke="#B6B5AC" stroke-width=".6"/><text x="${C + 3}" y="${C - rad(v) - 3}">${int(v)} px²</text>`).join("")}
      ${cTicks.map((c) => { const t = ang(c), x1 = C + Math.sin(t) * (R0 - 10), y1 = C - Math.cos(t) * (R0 - 10), x2 = C + Math.sin(t) * (R1 + 12), y2 = C - Math.cos(t) * (R1 + 12), lx = C + Math.sin(t) * (R1 + 26), ly = C - Math.cos(t) * (R1 + 26);
        return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#B6B5AC" stroke-width=".5" stroke-dasharray="1 3"/><text x="${lx}" y="${ly + 3}" text-anchor="middle">${c.toFixed(2)}</text>`; }).join("")}
    </g>
    <g>${P.map((p) => `<line x1="${p.x0}" y1="${p.y0}" x2="${p.x}" y2="${p.y}" stroke="#181818" stroke-width=".5"/><rect x="${p.x0 - 1.5}" y="${p.y0 - 1.5}" width="3" height="3" fill="#181818"/>`).join("")}</g>
    <g style="mix-blend-mode:multiply">${P.map((p) => `<circle cx="${p.x}" cy="${p.y}" r="${p.r * 0.9}" fill="${QCOL[quart(p.n.f[6])]}" opacity=".6" filter="url(#halo)"/>`).join("")}</g>
    ${P.map((p) => { const n = p.n, tx = p.x - (n.w / 2) * SC, ty = p.y - (n.h / 2) * SC;
      return `<g class="nuc" data-n="${n.n}" tabindex="0" role="button" aria-label="Nucleus ${n.n}, area ${int(n.f[0])} px squared, circularity ${fmt(n.f[2], 2)}" transform="translate(${tx},${ty}) scale(${SC})" style="cursor:pointer">
        <image href="assets/img/${n.img}" width="${n.w}" height="${n.h}" clip-path="url(#cl${n.n})" style="filter:grayscale(1) contrast(1.15)" opacity=".92"/>
        <polygon points="${n.p}" fill="none" stroke="#181818" stroke-width="${n === selN ? 2 : 0.8}"/>
        <text x="${n.w / 2 + p.r * 0.58}" y="${n.h / 2 - p.r * 0.52}" font-family="IBM Plex Mono,monospace" font-size="8.5" fill="#181818">${n.n}</text></g>`; }).join("")}
    <g transform="translate(18,${S + 14})" font-family="IBM Plex Mono,monospace" font-size="9.5" fill="#181818">
      <text y="0">distance from centre: area (rings, px²) · angle: circularity (spokes) · halo: mean Hoechst intensity quartile (n = ${pop.length})</text>
      ${QCOL.map((c, i) => `<rect x="${i * 92}" y="8" width="12" height="12" fill="${c}"/><text x="${i * 92 + 17}" y="18">Q${i + 1}${i === 0 ? " low" : i === 3 ? " high" : ""}</text>`).join("")}
      <rect x="390" y="10" width="3" height="3" fill="#181818"/><line x1="393" y1="11.5" x2="410" y2="11.5" stroke="#181818" stroke-width=".5"/><text x="416" y="18">exact data position → drawn specimen</text></g></svg>`;

  const catalogHTML = () => `<div style="display:grid;grid-template-columns:repeat(8,1fr);border-top:1px solid #B6B5AC">${[...N].sort((a, b) => a.f[0] - b.f[0]).map((n) =>
    `<button class="nuc" data-n="${n.n}" style="all:unset;cursor:pointer;border-right:1px solid #B6B5AC;border-bottom:1px solid #B6B5AC;padding:6px;${n === selN ? "background:#FAFAF7" : ""}" aria-label="Nucleus ${n.n}">
      <span class="meta" style="display:block">N° ${String(n.n).padStart(3, "0")}</span>
      <svg viewBox="0 0 ${n.w} ${n.h}" width="100%"><defs><clipPath id="cc${n.n}"><polygon points="${n.p}"/></clipPath></defs>
        <image href="assets/img/${n.img}" width="${n.w}" height="${n.h}" clip-path="url(#cc${n.n})" style="filter:grayscale(1)"/><polygon points="${n.p}" fill="none" stroke="#181818" stroke-width=".8"/></svg>
      <span class="meta" style="display:block">${int(n.f[0])} px² · ${fmt(n.f[2], 2)}</span></button>`).join("")}</div>`;

  const caption = `<figcaption class="caption pad-x" style="padding-bottom:16px">Plate I — ${N.length} nuclei segmented by pipeline C in ${specs.length} held-out BBBC039 specimens, sampled across circularity sextiles (seed 7) from ${pop.length} matched, non-border objects. Each specimen is the actual segmented contour filled with its own image texture (display contrast-stretched), drawn at a uniform 1.3× scale. Circularity values outside the axis range (1st–99th percentile) sit at its ends. Positions are nudged to avoid overlap; the square marks the exact measured position.</figcaption>`;

  function drawPlate() { const f = app.querySelector("#plateFig"); f.innerHTML = (view === "plate" ? plateSVG() : catalogHTML()) + caption;
    f.querySelectorAll(".nuc").forEach((g) => { const go = () => { selN = N.find((n) => n.n === +g.dataset.n); drawPlate(); sheet(); };
      g.addEventListener("click", go); g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } }); }); }

  function strip(i) {
    const c = cols[i], lo = c[0], hi = c.at(-1), x = (v) => 4 + ((v - lo) / (hi - lo || 1)) * 232, v = selN.f[i];
    return `<svg viewBox="0 0 240 22" width="100%" height="22" aria-hidden="true">${c.filter((_, k) => k % 2 === 0).map((u) => `<line x1="${x(u)}" x2="${x(u)}" y1="6" y2="16" stroke="#B6B5AC" stroke-width=".6"/>`).join("")}
      <line x1="${x(v)}" x2="${x(v)}" y1="1" y2="21" stroke="#181818" stroke-width="2"/></svg>`;
  }

  function sheet() {
    const n = selN, s = specs.find((x) => x.stem === n.stem), k = 5.2;
    const vals = n.f.map((v, i) => pctl(i, v));
    app.querySelector("#sheet").innerHTML = `
      <div class="g12" style="grid-template-columns:repeat(5,1fr)">
        <div style="grid-column:1/4;padding:18px 14px 0">
          <p class="kicker">Specimen sheet</p>
          <div class="display" style="font-size:96px;letter-spacing:-.06em">N°${String(n.n).padStart(3, "0")}</div>
          <p class="meta">BBBC039 / ${specNo(s.index)} · ${n.spec.split("_w")[0]}<br>centroid x ${n.cx}, y ${n.cy} · IoU with reference ${fmt(n.iou, 3)}${n.sat ? "<br>contains saturated pixels" : ""}</p></div>
        <div style="grid-column:4/6;padding:18px 14px 0"><p class="meta">Location in specimen</p>
          <svg viewBox="0 0 116 87" width="100%" style="border:1px solid #181818"><image href="assets/img/thumb_${s.short}.png" width="116" height="87" style="filter:grayscale(1)"/>
            <line x1="${n.cx / 6}" x2="${n.cx / 6}" y1="0" y2="87" stroke="#C8E65B" stroke-width=".8"/><line y1="${n.cy / 6}" y2="${n.cy / 6}" x1="0" x2="116" stroke="#C8E65B" stroke-width=".8"/>
            <rect x="${n.cx / 6 - 4}" y="${n.cy / 6 - 4}" width="8" height="8" fill="none" stroke="#C8E65B"/></svg>
          <a class="meta" href="#/workbench?s=${s.short}">open in workbench</a></div>
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;border-top:1px solid #B6B5AC;margin-top:14px">
        <div style="padding:14px;border-right:1px solid #B6B5AC"><svg viewBox="0 0 ${n.w * k} ${n.h * k}" width="100%" style="background:#0d0d0c">
            <image href="assets/img/${n.img}" width="${n.w * k}" height="${n.h * k}" style="image-rendering:pixelated"/>
            <polygon points="${n.p.split(" ").map((p) => p.split(",").map((v) => v * k).join(",")).join(" ")}" fill="none" stroke="#C8E65B" stroke-width="1.6"/></svg>
          <p class="caption">Crop ${n.w} × ${n.h} px, ×${k} nearest-neighbour. Contour: pipeline C segmentation.</p></div>
        <div style="padding:14px">${radial({ vals, labels: ["area", "perim.", "circ.", "eccent.", "solid.", "eq. diam.", "intens."], size: 270 })}
          <p class="caption">Radial profile: each spoke is the percentile of one measured feature within the ${pop.length} atlas-population nuclei (centre = 0, rim = 100th; dashed ring = median).</p></div>
      </div>
      <table class="data" style="border-top:1px solid #181818"><thead><tr><th style="padding-left:14px">Feature</th><th class="n">Value</th><th class="n">Pctl</th><th style="width:44%">Distribution (n = ${pop.length})</th></tr></thead><tbody>
        ${n.f.map((v, i) => `<tr><td style="padding-left:14px">${FEAT_LABEL[i]}</td><td class="n">${fmt(v, DIG[i])} <span class="meta">${UNIT[i]}</span></td><td class="n">${Math.round(vals[i] * 100)}</td><td>${strip(i)}</td></tr>`).join("")}</tbody></table>
      <p class="caption pad-x">Pixel units only — no spatial calibration is available for BBBC039. Intensity is raw camera units (12-bit), not DNA content. Measured on the segmented object, not the reference annotation.</p>`;
  }

  app.querySelectorAll("#views button").forEach((b) => b.addEventListener("click", () => { view = b.dataset.v; app.querySelectorAll("#views button").forEach((x) => x.setAttribute("aria-pressed", x === b)); drawPlate(); }));
  drawPlate(); sheet();
}
