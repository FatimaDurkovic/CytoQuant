import { mark } from "./symbols.js";
import { initGuide, renderGuide } from "./guide.js";

const ROUTES = {
  "": () => import("./pages/home.js"),
  workbench: () => import("./pages/workbench.js"),
  comparison: () => import("./pages/comparison.js"),
  benchmarks: () => import("./pages/benchmarks.js"),
  atlas: () => import("./pages/atlas.js"),
  robustness: () => import("./pages/robustness.js"),
  failures: () => import("./pages/failures.js"),
  datasets: () => import("./pages/datasets.js"),
  documentation: () => import("./pages/documentation.js"),
};
const NAV = [["PROJECT", ""], ["WORKBENCH", "workbench"], ["RESEARCH", "benchmarks"], ["DOCUMENTATION", "documentation"]];
const RESEARCH = ["comparison", "benchmarks", "atlas", "robustness", "failures", "datasets"];

document.getElementById("nav").innerHTML = `
  <nav class="nav-bar" aria-label="Primary">
    <a class="wordmark" href="#/" aria-label="CytoQuant home">${mark(20)}<span>CYTOQUANT</span>
      <span class="sub">Computational Microscopy /<br>Independent Research</span></a>
    <div class="nav-links">${NAV.map(([l, r]) => `<a href="#/${r}" data-r="${r}">${l}</a>`).join("")}<button class="guide" id="guide-btn" data-guide-open aria-controls="guide">GUIDE</button></div>
  </nav>`;

document.getElementById("foot").innerHTML = `
  <div class="foot g12 small">
    <div style="grid-column:1/4" class="pad-x">${mark(18)}<p class="mono" style="margin-top:10px">CYTOQUANT v0.1<br>Undergraduate research project, 2026–2027</p></div>
    <div style="grid-column:4/8" class="pad-x"><p class="mono muted">Specimens: BBBC039v1 (CC0), Broad Bioimage Benchmark Collection — Caicedo et al., Cytometry A 2019; Ljosa et al., Nat Methods 2012. Display images are contrast-stretched for viewing only.</p></div>
    <div style="grid-column:8/13" class="pad-x"><p class="mono muted">Research and educational software. Not clinically validated, not a diagnostic device. Measurements in pixels; no spatial calibration. Results marked “verified” are read from saved benchmark files; anything else is labelled.</p></div>
  </div>`;

const routeKey = () => location.hash.replace(/^#\/?/, "").split("?")[0];
initGuide(routeKey);

async function route() {
  const key = routeKey();
  const load = ROUTES[key] || ROUTES[""];
  document.querySelectorAll(".nav-links a").forEach((a) => {
    const r = a.dataset.r;
    a.toggleAttribute("aria-current", r === key || (r === "benchmarks" && RESEARCH.includes(key)));
    if (a.hasAttribute("aria-current")) a.setAttribute("aria-current", "page");
  });
  const app = document.getElementById("app");
  app.innerHTML = `<p class="mono muted" style="padding:80px 14px">Loading…</p>`;
  try {
    const mod = await load();
    app.innerHTML = "";
    await mod.render(app);
    app.classList.remove("fade-in"); void app.offsetWidth; app.classList.add("fade-in");
    renderGuide(key);
  } catch (e) {
    app.innerHTML = `<div class="page-head pad-x"><p class="h-m">This page could not load its data.</p><p class="mono muted">${e.message}</p></div>`;
    console.error(e);
  }
  window.scrollTo(0, 0);
  if (key) app.focus({ preventScroll: true });
}
addEventListener("hashchange", route);
route();
