// Minimal publication-style SVG charts: thin axes, direct labels, no gridline noise.
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;");
export const scale = (d0, d1, r0, r1) => (v) => r0 + ((v - d0) / (d1 - d0 || 1)) * (r1 - r0);
const ticks = (a, b, n = 5) => { const st = (b - a) / n, p = 10 ** Math.floor(Math.log10(st)), m = [1, 2, 2.5, 5, 10].find((x) => x * p >= st) * p;
  const out = []; for (let v = Math.ceil(a / m) * m; v <= b + 1e-9; v += m) out.push(+v.toFixed(10)); return out; };

export function axes({ w, h, m, x, y, xd, yd, xl, yl, xfmt = (v) => v, yfmt = (v) => v, xt, yt }) {
  const X = (xt || ticks(...xd)).map((v) => `<g transform="translate(${x(v)},${h - m.b})"><line y2="4" stroke="#181818"/><text y="15" text-anchor="middle">${xfmt(v)}</text></g>`).join("");
  const Y = (yt || ticks(...yd)).map((v) => `<g transform="translate(${m.l},${y(v)})"><line x2="-4" stroke="#181818"/><text x="-7" dy="3.5" text-anchor="end">${yfmt(v)}</text></g>`).join("");
  return `<g class="ax" font-family="IBM Plex Mono, monospace" font-size="10" fill="#64645F">
    <line x1="${m.l}" x2="${w - m.r}" y1="${h - m.b}" y2="${h - m.b}" stroke="#181818"/>
    <line x1="${m.l}" x2="${m.l}" y1="${m.t}" y2="${h - m.b}" stroke="#181818"/>${X}${Y}
    <text x="${w - m.r}" y="${h - 4}" text-anchor="end" fill="#181818">${esc(xl || "")}</text>
    <text x="${m.l}" y="${m.t - 8}" fill="#181818">${esc(yl || "")}</text></g>`;
}

export function lineChart({ series, w = 520, h = 300, xd, yd, xl, yl, xfmt, yfmt, m = { t: 26, r: 96, b: 32, l: 44 } }) {
  const x = scale(xd[0], xd[1], m.l, w - m.r), y = scale(yd[0], yd[1], h - m.b, m.t);
  // direct labels at line ends, pushed apart vertically so they never overlap
  const lab = series.map((s, i) => ({ i, y: y(s.y.at(-1)) })).sort((a, b) => a.y - b.y);
  for (let k = 1; k < lab.length; k++) if (lab[k].y - lab[k - 1].y < 13) lab[k].y = lab[k - 1].y + 13;
  const ly0 = Object.fromEntries(lab.map((l) => [l.i, l.y]));
  const lines = series.map((s, si) => { const pts = s.x.map((v, i) => `${x(v)},${y(s.y[i])}`).join(" "); const lx = s.x.at(-1);
    return `<polyline points="${pts}" fill="none" stroke="${s.color}" stroke-width="${s.w || 1.5}" stroke-dasharray="${s.dash || ""}"/>
      ${s.dots === false ? "" : s.x.map((v, i) => `<rect x="${x(v) - 2}" y="${y(s.y[i]) - 2}" width="4" height="4" fill="${s.color}"/>`).join("")}
      ${Math.abs(ly0[si] - y(s.y.at(-1))) > 2 ? `<line x1="${x(lx) + 2}" y1="${y(s.y.at(-1))}" x2="${x(lx) + 6}" y2="${ly0[si] - 3.5}" stroke="#B6B5AC"/>` : ""}
      <text x="${x(lx) + 7}" y="${ly0[si]}" font-family="Helvetica Neue,Arial" font-size="11.5" fill="#181818">${esc(s.label)}</text>`; }).join("");
  return `<svg viewBox="0 0 ${w} ${h}" width="100%" role="img">${axes({ w, h, m, x, y, xd, yd, xl, yl, xfmt, yfmt })}${lines}</svg>`;
}

// Dot + CI plot, one row per (metric, algorithm)
export function dotCI({ rows, w = 520, xd = [0.5, 1], rowH = 18, groupGap = 14, colors, xl, ml = 150 }) {
  const m = { t: 22, r: 40, b: 32, l: ml };
  const groups = [...new Set(rows.map((r) => r.group))];
  const h = m.t + m.b + rows.length * rowH + (groups.length - 1) * groupGap;
  const x = scale(xd[0], xd[1], m.l, w - m.r);
  let yy = m.t, last = null, body = "";
  rows.forEach((r) => {
    if (last && r.group !== last) yy += groupGap;
    if (r.group !== last) body += `<text x="0" y="${yy + 12}" font-family="Helvetica Neue,Arial" font-size="12" fill="#181818">${esc(r.group)}</text>`;
    const c = colors[r.key] || "#181818";
    body += `<text x="${m.l - 10}" y="${yy + 12}" text-anchor="end" font-family="IBM Plex Mono,monospace" font-size="10" fill="#64645F">${esc(r.key)}</text>`;
    if (r.lo != null) body += `<line x1="${x(r.lo)}" x2="${x(r.hi)}" y1="${yy + 9}" y2="${yy + 9}" stroke="${c}" stroke-width="1.2"/>
      <line x1="${x(r.lo)}" x2="${x(r.lo)}" y1="${yy + 5}" y2="${yy + 13}" stroke="${c}"/><line x1="${x(r.hi)}" x2="${x(r.hi)}" y1="${yy + 5}" y2="${yy + 13}" stroke="${c}"/>`;
    body += `<rect x="${x(r.v) - 3.5}" y="${yy + 5.5}" width="7" height="7" fill="${r.hollow ? "#F3F2EB" : c}" stroke="${c}"/>
      <text x="${Math.min(x(r.hi ?? r.v) + 8, w - 2)}" y="${yy + 12.5}" font-family="IBM Plex Mono,monospace" font-size="10" fill="#181818">${r.v.toFixed(3)}</text>`;
    yy += rowH; last = r.group;
  });
  const t = ticks(...xd, 5).map((v) => `<g transform="translate(${x(v)},${h - m.b})"><line y2="4" stroke="#181818"/><line y2="${-(h - m.b - m.t)}" stroke="#B6B5AC" stroke-width=".5" stroke-dasharray="1 3"/><text y="15" text-anchor="middle" font-family="IBM Plex Mono,monospace" font-size="10" fill="#64645F">${v}</text></g>`).join("");
  return `<svg viewBox="0 0 ${w} ${h}" width="100%" role="img"><line x1="${m.l}" x2="${w - m.r}" y1="${h - m.b}" y2="${h - m.b}" stroke="#181818"/>${t}
    <text x="${w - m.r}" y="${h - 4}" text-anchor="end" font-family="IBM Plex Mono,monospace" font-size="10">${esc(xl || "")}</text>${body}</svg>`;
}

export function scatter({ pts, w = 260, h = 240, d, color = "#181818", title, xl = "reference", yl = "predicted" }) {
  const m = { t: 26, r: 12, b: 32, l: 38 };
  const x = scale(d[0], d[1], m.l, w - m.r), y = scale(d[0], d[1], h - m.b, m.t);
  const p = pts.map(([a, b, id]) => `<rect x="${x(a) - 2}" y="${y(b) - 2}" width="4" height="4" fill="none" stroke="${color}" stroke-width="1"><title>${esc(id)}: ${a} → ${b}</title></rect>`).join("");
  return `<svg viewBox="0 0 ${w} ${h}" width="100%" role="img">${axes({ w, h, m, x, y, xd: d, yd: d, xl, yl })}
    <line x1="${x(d[0])}" y1="${y(d[0])}" x2="${x(d[1])}" y2="${y(d[1])}" stroke="#B6B5AC" stroke-dasharray="3 3"/>${p}
    <text x="${m.l + 6}" y="${m.t + 6}" font-family="Helvetica Neue,Arial" font-size="12">${esc(title || "")}</text></svg>`;
}

export function bars({ items, w = 520, h = 200, log = false, xl, fmtv = (v) => v }) {
  const m = { t: 10, r: 120, b: 30, l: 150 };
  const bh = (h - m.t - m.b) / items.length;
  const vmax = Math.max(...items.map((i) => i.v));
  const vmin = log ? Math.min(...items.map((i) => i.v)) / 3 : 0;
  const f = log ? (v) => Math.log10(v) : (v) => v;
  const x = scale(f(log ? vmin : 0), f(vmax), m.l, w - m.r);
  const b = items.map((it, i) => `<text x="${m.l - 10}" y="${m.t + i * bh + bh / 2 + 4}" text-anchor="end" font-family="Helvetica Neue,Arial" font-size="12">${esc(it.label)}</text>
      <rect x="${m.l}" y="${m.t + i * bh + bh * 0.22}" width="${Math.max(1, x(f(it.v)) - m.l)}" height="${bh * 0.56}" fill="${it.color || "#181818"}"/>
      <text x="${x(f(it.v)) + 6}" y="${m.t + i * bh + bh / 2 + 4}" font-family="IBM Plex Mono,monospace" font-size="10.5">${fmtv(it.v)}</text>`).join("");
  return `<svg viewBox="0 0 ${w} ${h}" width="100%" role="img"><line x1="${m.l}" x2="${m.l}" y1="${m.t}" y2="${h - m.b}" stroke="#181818"/>${b}
    <text x="${w - m.r}" y="${h - 6}" text-anchor="end" font-family="IBM Plex Mono,monospace" font-size="10" fill="#64645F">${esc(xl || "")}</text></svg>`;
}

// radial profile of normalised features (0..1), each spoke labelled with its feature
export function radial({ vals, labels, size = 260, color = "#181818", ref }) {
  const c = size / 2, R = size / 2 - 46, n = vals.length;
  const pt = (i, r) => [c + Math.sin((2 * Math.PI * i) / n) * r, c - Math.cos((2 * Math.PI * i) / n) * r];
  const rings = [0.25, 0.5, 0.75, 1].map((q) => `<polygon points="${vals.map((_, i) => pt(i, R * q).join(",")).join(" ")}" fill="none" stroke="#B6B5AC" stroke-width=".6" ${q === 0.5 ? 'stroke-dasharray="2 2"' : ""}/>`).join("");
  const spokes = vals.map((_, i) => { const [x, y] = pt(i, R), [lx, ly] = pt(i, R + 16);
    return `<line x1="${c}" y1="${c}" x2="${x}" y2="${y}" stroke="#B6B5AC" stroke-width=".6"/><text x="${lx}" y="${ly + 3}" text-anchor="middle" font-family="IBM Plex Mono,monospace" font-size="9" fill="#64645F">${esc(labels[i])}</text>`; }).join("");
  const shape = `<polygon points="${vals.map((v, i) => pt(i, R * v).join(",")).join(" ")}" fill="rgba(200,230,91,.45)" stroke="${color}" stroke-width="1.2"/>`;
  const dots = vals.map((v, i) => { const [x, y] = pt(i, R * v); return `<rect x="${x - 2}" y="${y - 2}" width="4" height="4" fill="${color}"/>`; }).join("");
  return `<svg viewBox="0 0 ${size} ${size}" width="100%" role="img" aria-label="Radial profile of normalised measurements">${rings}${spokes}${shape}${dots}
    <text x="${c + 3}" y="${c - R * 0.5 - 3}" font-family="IBM Plex Mono,monospace" font-size="8" fill="#64645F">p50</text></svg>`;
}
