import { data, int } from "../core.js";

const row = (k, v) => `<tr><td class="meta" style="width:30%">${k}</td><td>${v}</td></tr>`;

export async function render(app) {
  const D = await data("datasets.json"), a = D.bbbc039, t = D.txlpbc;
  const sp = a.per_split, cls = t.class_counts_by_split;
  app.innerHTML = `
  <div class="g12 page-head"><div style="grid-column:1/10" class="pad-x"><p class="kicker">07 / Dataset archive</p><h1 class="display h-l">Specimen catalogue.</h1></div>
    <p style="grid-column:10/13;align-self:end" class="pad-x small muted">Two public datasets, audited from the files themselves. They answer different questions and are never mixed.</p></div>

  <article class="g12 rule-t" aria-labelledby="ds1">
    <div style="grid-column:1/4;border-right:1px solid #181818" class="cell"><p class="mono">DS-01</p><h2 class="h-m" id="ds1" style="margin:8px 0">BBBC039 v1</h2><p class="small">Nuclei of U2OS cells in a chemical screen</p>
      <p class="tag verified" style="margin-top:10px">task: instance segmentation</p><p class="meta" style="margin-top:12px">Pixel-level masks: every nucleus is outlined. Scored with IoU matching, F1, Dice, counting and morphology error.</p></div>
    <div style="grid-column:4/9;border-right:1px solid #181818" class="cell"><table class="data"><tbody>
      ${row("Modality", "Widefield fluorescence, Hoechst DNA stain (nuclei only, not whole cells)")}
      ${row("Images", `${a.n_image_files} TIFF · 520 × 696 px · uint16 container, 12-bit data (max ${a.intensity_overall.max})`)}
      ${row("Annotation", "Manual instance masks (PNG, 3-value map colouring decoded per connected region)")}
      ${row("Objects", `${int(a.total_nuclei)} annotated nuclei`)}
      ${row("Plates", `${a.n_plates_total}; no well crosses splits, but plates are shared between splits`)}
      ${row("Licence", "CC0 — rights waived by the contributors")}
      ${row("Citation", "Caicedo JC et al. Cytometry A 95(9):952–965 (2019). doi:10.1002/cyto.a.23863 · Ljosa V et al. Nat Methods 9:637 (2012)")}
    </tbody></table></div>
    <div style="grid-column:9/13" class="cell"><p class="meta">Integrity (audit 2026-11-28)</p><table class="data"><tbody>
      ${row("Missing pairs", `${a.images_without_mask.length + a.masks_without_image.length}`)}${row("Unreadable", `${a.unreadable.length}`)}
      ${row("Exact duplicates", `${a.exact_duplicate_groups.length}`)}${row("Near-duplicates", `${(a["near_duplicate_pairs_r_gt_0.95"] || []).length} (max r ${a.max_offdiag_correlation.toFixed(3)})`)}
      ${row("Mask/image shape", a.all_mask_shapes_match ? "all match" : "mismatch")}${row("Saturated images", "26 contain pixels at 4095")}</tbody></table></div>
    <div style="grid-column:1/13" class="cell hair-t"><table class="data"><thead><tr><th>Official split</th><th class="n">Images</th><th class="n">Nuclei</th><th class="n">Per image (mean, min–max)</th><th class="n">Median area px²</th><th class="n">Border nuclei</th><th class="n">GT objects &lt; 30 px</th><th class="n">Plates</th></tr></thead><tbody>
      ${["training", "validation", "test"].map((s) => { const v = sp[s]; return `<tr><td>${s}</td><td class="n">${v.n_images}</td><td class="n">${int(v.n_nuclei)}</td><td class="n">${v.nuclei_per_image_mean.toFixed(1)} (${v.nuclei_per_image_min}–${v.nuclei_per_image_max})</td><td class="n">${v.median_area.toFixed(1)}</td><td class="n">${int(v.border_nuclei)}</td><td class="n">${v.tiny_objects}</td><td class="n">${v.n_plates}</td></tr>`; }).join("")}</tbody></table>
      <p class="caption">Use: training = parameter search for pipeline C; validation = development, comparison, ablation, robustness; test = one run per frozen configuration.</p></div>
  </article>

  <article class="g12 rule-t rule-b" style="margin-top:40px" aria-labelledby="ds2">
    <div style="grid-column:1/4;border-right:1px solid #181818" class="cell"><p class="mono">DS-02</p><h2 class="h-m" id="ds2" style="margin:8px 0">TXL-PBC</h2><p class="small">Peripheral blood cells, curated from four public sources</p>
      <p class="tag demo" style="margin-top:10px">task: bounding-box detection</p><p class="meta" style="margin-top:12px">Boxes only — they locate cells but do not outline them. Never used as segmentation ground truth. Scored with AP and mAP.</p></div>
    <div style="grid-column:4/9;border-right:1px solid #181818" class="cell"><table class="data"><tbody>
      ${row("Modality", "Brightfield, stained peripheral blood smears (RGB)")}
      ${row("Images", `${int(t.n_images_total)} PNG, ${t.n_distinct_sizes} sizes (one per source)`)}
      ${row("Annotation", "YOLO boxes, 3 classes: WBC, RBC, platelet")}
      ${row("Objects", `${int(t.n_boxes_total)} boxes; ${t.n_label_problems} malformed lines`)}
      ${row("Sources", "BCCD · BCDD · PBC · Raabin-WBC (licences of sources not verified)")}
      ${row("Licence", "MIT (repository)")}
      ${row("Citation", "Gan L, Li X, Wang X. Sci Data 12:1694 (2025). doi:10.1038/s41597-025-05980-z")}</tbody></table></div>
    <div style="grid-column:9/13" class="cell"><p class="meta">Integrity</p><table class="data"><tbody>
      ${row("Exact duplicates", `${t.exact_duplicate_groups.length}`)}${row("Near-duplicates", `${t["near_duplicate_pairs_r_gt_0.98"]} (none across splits)`)}
      ${row("Images without boxes", `${t.images_with_zero_boxes}`)}${row("Channels", "1,160 RGB + 100 RGBA (alpha dropped)")}</tbody></table></div>
    <div style="grid-column:1/13" class="cell hair-t"><table class="data"><thead><tr><th>Split</th><th class="n">Images</th><th class="n">RBC</th><th class="n">WBC</th><th class="n">Platelet</th></tr></thead><tbody>
      ${["train", "val", "test"].map((s) => `<tr><td>${s}</td><td class="n">${t.splits[s].n_images}</td><td class="n">${int(cls[s]["Red Blood Cell (RBC)"])}</td><td class="n">${int(cls[s]["White Blood Cell (WBC)"])}</td><td class="n">${int(cls[s]["Platelet"])}</td></tr>`).join("")}</tbody></table>
      <p class="caption">About 85% of boxes are RBCs. Cell size in pixels differs about 2× between sources, so the detector estimates scale per image.</p></div>
  </article>`;
}
