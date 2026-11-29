import { data, fmt, legendHTML, polys } from "../core.js";

export async function render(app) {
  const F = await data("failures.json");
  app.innerHTML = `
  <div class="g12 page-head"><div style="grid-column:1/10" class="pad-x"><p class="kicker">06 / Failure analysis</p><h1 class="display h-l">An archive of<br>informative errors.</h1></div>
    <p style="grid-column:10/13;align-self:end" class="pad-x small muted">Each entry is a real prediction from a saved run, cropped to the error and annotated. Failures are observations about the method, not alarms.</p></div>
  <div class="g12 rule-t hair-b"><div style="grid-column:1/13" class="cell">${legendHTML(["tp", "fp", "missed"])}</div></div>
  <section class="g12" id="arch" style="grid-template-columns:repeat(3,1fr)"></section>`;
  app.querySelector("#arch").innerHTML = F.map((e, i) => {
    const miss = e.gt.filter((o) => o.c === "missed");
    const m = e.image_metrics;
    return `<article style="border-right:${i % 3 < 2 ? "1px solid #181818" : "0"};border-bottom:1px solid #181818;padding:14px">
      <div style="display:flex;justify-content:space-between;align-items:baseline"><span class="mono">F.${String(i + 1).padStart(2, "0")}</span><span class="meta">${e.split} split · pipeline ${e.algo}</span></div>
      <h2 class="h-m" style="margin:10px 0 12px;font-size:26px">${e.title}</h2>
      <svg viewBox="0 0 ${e.size} ${e.size}" width="100%" style="background:#0d0d0c" role="img" aria-label="${e.title}">
        <image href="assets/img/${e.img}" width="${e.size}" height="${e.size}"/>
        ${polys(e.pred, (o) => o.c)}${polys(miss, () => "missed")}
        <g font-family="IBM Plex Mono,monospace" font-size="5.5"><rect x="4" y="4" width="${e.size - 8}" height="${e.size - 8}" fill="none" stroke="#FAFAF7" stroke-width=".4" stroke-dasharray="2 3"/>
        <text x="8" y="${e.size - 8}" fill="#FAFAF7" stroke="#181818" stroke-width="1.6" style="paint-order:stroke">${e.size} × ${e.size} px crop · ${e.short.split("_w")[0]}</text></g></svg>
      <p class="small" style="margin-top:12px">${e.note}</p>
      <table class="data"><tbody><tr><td class="meta">Whole image</td><td class="n">${m.gt} ref · ${m.pred} pred</td></tr>
        <tr><td class="meta">Matched / false / missed</td><td class="n">${m.tp} / ${m.fp} / ${m.fn}</td></tr>
        <tr><td class="meta">F1 · merges · splits</td><td class="n">${fmt(m.f1, 3)} · ${m.merges} · ${m.splits}</td></tr>
        <tr><td class="meta">In this crop</td><td class="n">${e.pred.filter((o) => o.c === "fp").length} false · ${miss.length} missed</td></tr></tbody></table>
      <p class="meta" style="margin-top:8px">${e.run_id}</p></article>`; }).join("");
}
