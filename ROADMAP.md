# CytoQuant Roadmap

Each phase lists its dependencies and **acceptance criteria** — the phase is not "done" until every
criterion is checked and recorded in PROGRESS.md.

## Phase 0 — Discovery and dataset audit
Depends on: datasets placed in `datasets/raw/`.
- [x] Inspect project directory (empty on 2026-11-28; no datasets yet)
- [x] Assess hardware (CPU-only plan)
- [x] Python 3.12 venv created, dependencies installed and pinned
- [x] BBBC039 images.zip, masks.zip, metadata.zip present; checksums recorded
- [x] `scripts/audit_bbbc039.py` (+ `scripts/audit_followups/`) produce the facts in DATASET_AUDIT.md
- [x] Owner signs off on the tiny-object evaluation protocol (2026-11-28)

**Acceptance:** DATASET_AUDIT.md reports — from code, not from documentation — image count, dtype,
shape, intensity range, mask count, decoded nucleus count per image and per split, split sizes,
image↔mask correspondence, duplicate check (file hash + near-duplicate pixel check across splits),
corrupt/unreadable files, license and citation. Any disagreement with the published description
(e.g. "~23,000 nuclei") is reported, not hidden.

## Phase 1 — Minimum viable scientific pipeline ✅ (2026-11-28; owner exercises pending)
Depends on: Phase 0.
- Image/mask loaders (16-bit TIFF preserved; PNG mask decoded to instance labels)
- Visualization: image, GT outline overlay
- Algorithm A: Otsu → connected components → count
- Matching + core metrics: TP/FP/FN, precision, recall, F1 @ IoU 0.5, mean matched IoU,
  foreground Dice/IoU, split/merge counts, counting MAE/RMSE/MAPE/bias
- Unit tests on synthetic label images with hand-computed answers

**Acceptance:** all metric unit tests pass (including edge cases: empty prediction, empty GT, perfect
match); Algorithm A evaluated on the **validation** split with results saved to `results/<run_id>/`
and logged in EXPERIMENT_LOG.csv; owner can explain Otsu and IoU matching (LEARNING_LOG exercises 1–3).

## Phase 2 — Algorithm development ✅ (2026-11-28; C tuned on TRAINING, compared on validation)
- Algorithm B: preprocessing + distance transform + marker-controlled watershed + cleanup
- Algorithm C: configurable preprocessing, adaptive separation, size/shape filters, parameter search
  on validation (grid/random search, fixed seed, all trials logged)
- Preprocessing ablation (each step on/off) and per-step contribution

**Acceptance:** B and C each beat or are honestly compared to A on validation with paired bootstrap CIs;
every trial logged; chosen configs written to `configs/frozen/` with a hash.

## Phase 3 — Scientific validation (held-out test) ✅ (frozen at commit c72e9be; one test run per algorithm)
- Run frozen A, B, C once on the test split
- Comparison table (absolute / relative improvement, CIs, n images / n objects)
- Morphology accuracy (area, perimeter, equivalent diameter, circularity on matched pairs)
- Timing benchmark (warm-up, repeated runs, algorithm-only vs total workflow, peak memory)
- Failure analysis: worst images by F1 and count error; merge/split/low-contrast/high-density cases
- Robustness: noise, blur, contrast, uneven illumination, brightness, at documented severity levels

**Acceptance:** test results produced by a single scripted command from frozen configs; no config
change after the test run (or, if one is made, it is logged as a new, clearly labelled run).

## Phase 4 — Streamlit application ✅ (all 6 pages verified in browser 2026-11-28)
Pages: Overview, Image Analysis, Ground-Truth Comparison, Benchmarks, Failure Analysis, Reports.
**Acceptance:** every displayed metric is read from `results/` files (no hard-coded numbers);
app runs on the laptop; basic smoke test of each page.

## Phase 5 — External reference (Cellpose, CPU) ✅ (contamination documented: docs/EXTERNAL_MODEL_CONTAMINATION.md)
**Acceptance:** Cellpose evaluated on the same test images with the same metrics; version + model
recorded; training-data overlap with BBBC039 investigated and documented as a limitation.

## Phase 6 — TXL-PBC detection (separate task, optional) — classical baseline (deep learning deferred: no GPU, RAM limits)
Audit → classical or justified learned detector → per-class P/R, mAP@0.5, mAP@0.5:0.95 on official test.
**Acceptance:** own audit section; no mixing with segmentation metrics.

## Phase 7 — Portfolio — README, technical report, figures, achievements written; owner to set git identity and push
README with reproduction steps, technical report (genuine references), figures, verified resume
statements generated from results files, LICENSE, clean git history.

## Realistic MVP (target: Phases 0–3 for BBBC039, Algorithms A + B + C, plus a minimal app page)
