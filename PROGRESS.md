# CytoQuant Progress

_Last updated: 2026-11-28_

## Owner profile and plan
- Python level: basics. Explanations and exercises are pitched accordingly.
- Timeline: MVP (Phases 0–3 for BBBC039 + minimal app) in about 3–4 weeks.

## Completed
### Phase 0 — Discovery and audit ✅
- Environment: Python 3.12 venv, `requirements.txt` pinned, git initialized (no commits yet).
- BBBC039 v1 downloaded, checksummed, extracted and audited (DATASET_AUDIT.md).
- Evaluation protocol **approved by owner 2026-11-28** (before any algorithm was run): primary =
  unmodified GT; sensitivity = GT objects < 30 px ignored.

### Phase 1 — Minimum viable scientific pipeline ✅ (pending owner exercises)
- `benchmarking/matching.py`: overlap table, IoU, one-to-one Hungarian matching.
- `benchmarking/metrics.py`: TP/FP/FN, precision, recall, F1, F1 over IoU 0.50–0.95, split/merge,
  foreground Dice/IoU/precision/recall, counting metrics, sensitivity-analysis mode.
- `benchmarking/stats.py`: micro aggregation, image-level bootstrap 95% CIs.
- `segmentation/algorithm_a.py`: Otsu + connected components (frozen baseline, v1.0.0).
- `scripts/run_benchmark.py`: saves config, hash, per-image CSV, summary, environment and predictions;
  appends to EXPERIMENT_LOG.csv; **refuses the test split** unless `--final-test` is given with a frozen config.
- `visualization/overlays.py` + `scripts/figure_run_examples.py`: TP/FP/FN overlays.
- 14 tests pass (10 hand-checked metric cases + 4 decoder cases).

### First result — Algorithm A, validation split (run `20261128-151232_A_otsu_cc_validation_83c3e0bf`)
n = 50 images, 5,896 GT nuclei. Micro-averaged, IoU ≥ 0.5, 95% bootstrap CI over images:

| Metric | Primary | Sensitivity (<30 px ignored) |
|---|---|---|
| Precision | 0.427 (0.210–0.790) | 0.429 |
| Recall | 0.720 (0.672–0.759) | 0.751 |
| F1 | 0.536 (0.325–0.765) | 0.546 |
| Foreground Dice (image mean) | 0.909 (0.851–0.948) | — |
| Count MAE (nuclei/image) | 101.96 (10.5–281.8) | 100.88 |
| Count bias | +81.1 | +84.1 |
| Merged predictions | 586 | |
| Algorithm time | 0.010 s/image (single run, CPU) | |

Diagnostics (descriptive breakdown, NOT a replacement for the primary result):
- Image L10 (0 GT nuclei): 4,406 false positives. Otsu splits pure noise.
- Image F22: a bright clump hijacks the threshold, so 2 predictions against 152 GT nuclei.
- The other 49 images have F1 0.742 and MAE 14.1, with a median count error of −3.5 (merges cause undercounting).
- Figures: `reports/figures/20261128-151232_A_otsu_cc_validation_83c3e0bf_examples*.png`

## Next (Phase 2 — validation split only)
1. Algorithm B: background/illumination correction, robust (percentile-clipped) threshold, distance
   transform + marker-controlled watershed, size filter.
2. Paired comparison of A vs B on the same validation images.
3. Preprocessing ablation.

## Technical blockers
- None.

## Scientific limitations (known so far)
- Official splits share plates, so the test measures generalization to new wells, not new plates.
- Images are 12-bit data in a 16-bit container; 26 images are saturated. Visible vignetting (L10).
- 1,055 tiny GT objects of uncertain meaning (handled by the sensitivity analysis).
- Timing so far comes from a single run; the repeated-run benchmark comes in Phase 3.
- Single cell line, stain and screen; measurements in pixels.
