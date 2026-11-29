// Shared data access, formatting and the specimen viewer.
const cache = new Map();
export const data = (name) => {
  if (!cache.has(name)) cache.set(name, fetch(`assets/data/${name}`, { cache: "no-cache" }).then((r) => {
    if (!r.ok) throw new Error(`Missing data file assets/data/${name} — run site/build/export_site_data.py`);
    return r.json();
  }));
  return cache.get(name);
};
export const h = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; };
export const fmt = (v, d = 3) => (v === null || v === undefined || Number.isNaN(v)) ? "—" : Number(v).toFixed(d);
export const pct = (v, d = 1) => (v === null || v === undefined) ? "—" : (v * 100).toFixed(d) + "%";
export const int = (v) => Number(v).toLocaleString("en-US");
export const specNo = (i) => String(i).padStart(4, "0");
export const FEAT_LABEL = ["Area", "Perimeter", "Circularity", "Eccentricity", "Solidity", "Equiv. diameter", "Mean intensity"];
export const ALGO = {
  A: { name: "Global Otsu + connected components", short: "A · baseline" },
  B: { name: "Watershed, fixed a-priori settings", short: "B · watershed" },
  C: { name: "Optimized classical (tuned on training split)", short: "C · optimized" },
  D: { name: "Cellpose nuclei — external reference", short: "D · Cellpose" },
};
// segmentation semantics: colour + line pattern (never colour alone)
export const STYLE = {
  tp: { stroke: "#8FD14F", dash: "", w: 1.4, label: "matched" },
  fp: { stroke: "#FF6A5E", dash: "5 3", w: 1.6, label: "false detection" },
  missed: { stroke: "#E7CB65", dash: "1.2 2.6", w: 2, label: "missed (reference)" },
  matched: { stroke: "#B9B2E6", dash: "", w: 1.2, label: "reference annotation" },
  pred: { stroke: "#FAFAF7", dash: "", w: 1.1, label: "prediction" },
};
export const verified = (run) => `<span class="tag verified" title="Read from saved result files">verified · ${run}</span>`;

/* ---------- specimen viewer: zoom, pan, overlay layers, selection ---------- */
export class Viewer {
  constructor(el, { w, h, src, onSelect, sync } = {}) {
    this.el = el; this.w = w; this.h = h; this.k = 1; this.x = 0; this.y = 0; this.onSelect = onSelect; this.sync = sync;
    el.classList.add("viewport");
    el.innerHTML = `<div class="stage" style="width:${w}px;height:${h}px"><img alt="" width="${w}" height="${h}" src="${src}">
      <svg class="ov" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}"></svg></div>
      <svg class="xhair"><line x1="0" x2="0" y1="0" y2="100%" stroke="rgba(250,250,247,.35)" stroke-width="1"/><line y1="0" y2="0" x1="0" x2="100%" stroke="rgba(250,250,247,.35)" stroke-width="1"/></svg>
      <div class="readout">ctrl + scroll to zoom · drag to pan</div>`;
    this.stage = el.querySelector(".stage"); this.img = el.querySelector("img"); this.svg = el.querySelector("svg.ov");
    this.ro = el.querySelector(".readout"); this.xh = el.querySelectorAll(".xhair line");
    this.fit(); this._bind();
    new ResizeObserver(() => this.fit()).observe(el);
  }
  setSrc(src, w, h) { this.w = w; this.h = h; this.img.src = src; this.stage.style.width = w + "px"; this.stage.style.height = h + "px";
    this.svg.setAttribute("viewBox", `0 0 ${w} ${h}`); this.svg.setAttribute("width", w); this.svg.setAttribute("height", h); this.fit(); }
  fit() { const r = this.el.getBoundingClientRect(); if (!r.width) return; this.k0 = Math.min(r.width / this.w, r.height / this.h);
    this.k = this.k0; this.x = (r.width - this.w * this.k) / 2; this.y = (r.height - this.h * this.k) / 2; this.apply(true); } // fitting is local; only user zoom/pan is synchronized
  apply(fromSync) { this.stage.style.transform = `translate(${this.x}px,${this.y}px) scale(${this.k})`;
    this.svg.style.setProperty("--k", this.k); if (!fromSync && this.sync) this.sync(this); }
  setView(o) { const r = this.el.getBoundingClientRect(); const s = r.width / o.rw; this.k = o.k * s; this.x = o.x * s; this.y = o.y * s; this.apply(true); }
  view() { return { k: this.k, x: this.x, y: this.y, rw: this.el.getBoundingClientRect().width }; }
  zoom(f, cx, cy) { const r = this.el.getBoundingClientRect(); cx ??= r.width / 2; cy ??= r.height / 2;
    const k = Math.min(Math.max(this.k * f, this.k0), this.k0 * 12); this.x = cx - (cx - this.x) * (k / this.k); this.y = cy - (cy - this.y) * (k / this.k); this.k = k; this.apply(); }
  _bind() {
    const el = this.el; let drag = null, moved = false;
    // Ctrl/⌘ + wheel zooms; a plain wheel keeps scrolling the page (no scroll trap)
    el.addEventListener("wheel", (e) => { if (!(e.ctrlKey || e.metaKey)) return; e.preventDefault(); const r = el.getBoundingClientRect(); this.zoom(e.deltaY < 0 ? 1.18 : 1 / 1.18, e.clientX - r.left, e.clientY - r.top); }, { passive: false });
    el.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY, ox: this.x, oy: this.y }; moved = false; el.setPointerCapture(e.pointerId); el.classList.add("dragging"); });
    el.addEventListener("pointermove", (e) => {
      const r = el.getBoundingClientRect(); const px = e.clientX - r.left, py = e.clientY - r.top;
      this.xh[0].setAttribute("x1", px); this.xh[0].setAttribute("x2", px); this.xh[1].setAttribute("y1", py); this.xh[1].setAttribute("y2", py);
      const ix = (px - this.x) / this.k, iy = (py - this.y) / this.k;
      this.ro.textContent = (ix >= 0 && iy >= 0 && ix < this.w && iy < this.h) ? `x ${ix.toFixed(0).padStart(3, "0")}  y ${iy.toFixed(0).padStart(3, "0")}  ×${(this.k / this.k0).toFixed(1)}` : `×${(this.k / this.k0).toFixed(1)} · ctrl + scroll to zoom`;
      if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (Math.abs(dx) + Math.abs(dy) > 3) moved = true;
      this.x = drag.ox + dx; this.y = drag.oy + dy; this.apply(); });
    el.addEventListener("pointerup", (e) => { el.classList.remove("dragging"); const was = drag; drag = null;
      if (was && !moved && this.onSelect) { const t = document.elementFromPoint(e.clientX, e.clientY); this.onSelect(t?.dataset?.oid ? t : null); } });
    el.tabIndex = 0; el.setAttribute("role", "img");
    el.addEventListener("keydown", (e) => { const s = 40;
      if (e.key === "+" || e.key === "=") this.zoom(1.25); else if (e.key === "-") this.zoom(0.8); else if (e.key === "0") this.fit();
      else if (e.key.startsWith("Arrow")) { this.x += e.key === "ArrowLeft" ? s : e.key === "ArrowRight" ? -s : 0; this.y += e.key === "ArrowUp" ? s : e.key === "ArrowDown" ? -s : 0; this.apply(); }
      else return; e.preventDefault(); });
  }
}

// polygon layer markup; style key per object via fn
export const polys = (objs, styleOf, extra = () => "") => objs.map((o) => {
  const s = STYLE[styleOf(o)] || STYLE.pred;
  return `<polygon class="obj" data-oid="${o.id}" points="${o.p}" stroke="${s.stroke}" stroke-width="${s.w}" stroke-dasharray="${s.dash}" vector-effect="non-scaling-stroke" ${extra(o)}/>`;
}).join("");

export const legendHTML = (keys) => keys.map((k) => {
  const s = STYLE[k];
  return `<span class="mono" style="margin-right:18px;white-space:nowrap"><svg width="30" height="12" style="display:inline-block;vertical-align:middle;margin-right:6px"><rect width="30" height="12" fill="#0d0d0c"/><line x1="3" y1="6" x2="27" y2="6" stroke="${s.stroke}" stroke-width="2" stroke-dasharray="${s.dash}"/></svg>${s.label}</span>`;
}).join("");
