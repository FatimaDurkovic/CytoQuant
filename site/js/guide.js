// Mini tutorial: a non-modal side panel with short, page-specific steps.
// Each step can point at a control ("Show"), which scrolls to it and outlines it briefly.

const GENERAL = [
  ["Move between sections", "Use the top bar, or the numbered rows on the homepage. RESEARCH opens the benchmarks; the other research pages are listed on the homepage.", "#nav"],
  ["Know what a number means", "Values tagged “verified” are read from saved benchmark files, with a run ID nearby. Anything else is labelled. Measurements are in pixels.", null],
  ["Keyboard", "Tab moves between controls. In any specimen view: + and − zoom, arrow keys pan, 0 fits the image. Esc closes this guide.", null],
];

const STEPS = {
  "": [
    ["Open a section", "Click a numbered row to expand a short preview, then use its black button to open the full page.", ".acc"],
    ["Read the opening figure", "The drawing is made from real annotated nuclei outlines. Its caption says what is measured and what is decorative.", ".hero-fig"],
  ],
  workbench: [
    ["Choose a specimen", "Pick an image from the numbered catalogue on the left. Each entry lists its size and how many nuclei were annotated.", "#catalog"],
    ["Change what you see", "Original shows the raw image; Segmentation the algorithm's outlines; Ground truth the expert annotation; Errors what was matched, missed or falsely detected.", "#modes"],
    ["Zoom and move", "Hold Ctrl and scroll over the image to zoom, drag to pan, or use the − / Fit / + buttons. Sliders below adjust overlay opacity, brightness and contrast for viewing only.", "#vp"],
    ["Inspect a nucleus", "Click any outline. Its number appears on the image and its measurements and match status appear under “Selected object”.", "#obj"],
    ["Compare algorithms", "Switch between pipelines A–D on the right. The parameters shown are the exact frozen settings each one was tested with.", "#algos"],
    ["Run analysis", "With unchanged settings, Run analysis reloads the saved result. Edited settings are not executed in the browser; the message explains how to test them properly.", "#run"],
    ["Read the result", "The table lists detected vs annotated nuclei, matches, F1, Dice, merges and processing time for this image.", "#res"],
  ],
  comparison: [
    ["Pick specimen and pipeline", "Use the selectors above the figure. All four panels update together.", "#sp"],
    ["Read the four panels", "A: original · B: expert annotation · C: algorithm output · D: errors. Line style tells errors apart: solid = matched, dashed = false detection, dotted = missed.", "#panels"],
    ["Zoom all panels at once", "Hold Ctrl and scroll, or drag, in any panel; the others follow so you compare the same spot.", "#panels"],
    ["Inspect an object", "Click an outline to see whether it was matched, missed or merged, with its area and shape.", "#insp"],
  ],
  benchmarks: [
    ["Start with the headline numbers", "Each large value has a small note below it: which algorithm, which comparison and its 95% confidence interval.", "section[aria-label='Headline results']"],
    ["Switch the analysis", "“Primary” uses every annotated object; “GT < 30 px ignored” is the pre-registered sensitivity check. Rankings should not change.", "#an"],
    ["Read the charts", "Squares are estimates, whiskers are confidence intervals. Overlapping whiskers mean a difference may not be real.", "#dot"],
    ["Check the raw table", "The complete table lists every metric with the run ID and configuration file it came from.", "#full"],
  ],
  atlas: [
    ["Read the plate", "Each shape is a real segmented nucleus. Distance from the centre shows area; angle shows circularity; the halo colour shows brightness (see legend).", "#plateFig"],
    ["Select a nucleus", "Click one (or Tab to it and press Enter). The specimen sheet shows its image, where it sits in the original picture and its seven measurements.", "#sheet"],
    ["Read the radial profile", "Each spoke is one measurement, shown as a percentile of all 478 nuclei: the rim is the largest, the dashed ring the median.", "#sheet"],
    ["Browse as a list", "Switch to Catalog to see every nucleus in a grid, sorted by area.", "#views"],
  ],
  robustness: [
    ["Set the severity", "Move the slider to degrade the images more or less. Each panel shows how the same specimen looks and how two pipelines scored on it.", "#lv"],
    ["Toggle the outlines", "Show pipeline B's or C's segmentation on every panel, or turn outlines off.", "#al"],
    ["Compare across conditions", "Pick a perturbation to see how F1 falls with severity over all 50 validation images.", "#ck"],
  ],
  failures: [
    ["Read an entry", "Each card is a real error from a saved run: a crop, the outlines, what went wrong and the numbers for the whole image.", "#arch"],
    ["Decode the lines", "Solid green = matched, dashed red = false detection, dotted yellow = missed nucleus.", "#arch"],
  ],
  datasets: [
    ["Two different tasks", "DS-01 (BBBC039) outlines every nucleus — segmentation. DS-02 (TXL-PBC) only draws boxes around blood cells — detection. They are scored differently and never mixed.", "#ds1"],
    ["Check data quality", "The integrity column lists duplicates, missing files and other audit checks run on the actual files.", "#ds1"],
  ],
  documentation: [
    ["Jump to a section", "Use the numbered contents on the left.", "nav[aria-label='Contents']"],
    ["Read the achievements", "Each statement lists the run and raw file behind it. An entry marked “negative result” reports an expected improvement that did not appear.", "#achievements"],
  ],
};

let panel;

function flash(sel) {
  const el = sel && document.querySelector(sel);
  if (!el) return false;
  el.scrollIntoView({ behavior: "smooth", block: "center" });
  el.classList.remove("guide-flash"); void el.offsetWidth; el.classList.add("guide-flash");
  setTimeout(() => el.classList.remove("guide-flash"), 2200);
  return true;
}

function stepList(steps, start = 1) {
  return steps.map(([t, d, sel], i) => `<li style="border-top:1px solid #B6B5AC;padding:12px 0;display:grid;grid-template-columns:30px 1fr;gap:4px 8px">
    <span class="mono">${String(start + i).padStart(2, "0")}</span><b style="font-weight:500">${t}</b>
    <span></span><span class="small">${d}${sel ? ` <button class="guide-show" data-sel="${sel}" style="all:unset;cursor:pointer;font:400 11px/1 var(--mono);text-decoration:underline;text-underline-offset:3px">Show</button>` : ""}</span></li>`).join("");
}

export function renderGuide(route) {
  if (!panel || panel.hidden) return;
  const steps = STEPS[route] || [];
  const name = { "": "Homepage", workbench: "Image workbench", comparison: "Ground-truth comparison", benchmarks: "Quantitative benchmarks", atlas: "Morphology atlas",
    robustness: "Robustness experiments", failures: "Failure analysis", datasets: "Dataset archive", documentation: "Research documentation" }[route] || "This page";
  panel.querySelector(".guide-body").innerHTML = `
    <p class="kicker">On this page — ${name}</p><ol style="list-style:none;margin:6px 0 22px;padding:0">${stepList(steps)}</ol>
    <p class="kicker">Anywhere on the site</p><ol style="list-style:none;margin:6px 0 0;padding:0">${stepList(GENERAL, steps.length + 1)}</ol>`;
  panel.querySelectorAll(".guide-show").forEach((b) => b.addEventListener("click", () => {
    if (!flash(b.dataset.sel)) b.textContent = "Not on screen yet — scroll or open the section first";
  }));
}

export function initGuide(getRoute) {
  panel = document.createElement("aside");
  panel.id = "guide";
  panel.hidden = true;
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-labelledby", "guide-title");
  panel.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid #181818;padding:16px 18px 12px">
      <h2 id="guide-title" class="h-m" style="font-size:26px" tabindex="-1">How to use CytoQuant</h2>
      <button class="btn" id="guide-close" style="padding:6px 9px" aria-label="Close guide">Close</button></div>
    <div class="guide-body" style="padding:14px 18px 40px;overflow-y:auto;flex:1"></div>`;
  document.body.appendChild(panel);
  const open = () => { panel.hidden = false; document.body.classList.add("guide-open"); renderGuide(getRoute()); panel.querySelector("#guide-title").focus(); localStorage.setItem("cq-guide-seen", "1"); };
  const close = () => { panel.hidden = true; document.body.classList.remove("guide-open"); document.getElementById("guide-btn")?.focus(); };
  panel.querySelector("#guide-close").addEventListener("click", close);
  addEventListener("keydown", (e) => { if (e.key === "Escape" && !panel.hidden) close(); });
  document.addEventListener("click", (e) => { if (e.target.closest("[data-guide-open]")) { e.preventDefault(); panel.hidden ? open() : close(); } });
  return { open, close };
}
