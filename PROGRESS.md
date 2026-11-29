# CytoQuant Progress

_Last updated: 2026-11-28_

## Owner profile and plan
- Python level: basics. Explanations and exercises are pitched accordingly.
- Owner instruction (2026-11-28): proceed autonomously through all phases; commit locally; never push or publish.

## Phase status
| Phase | Status |
|---|---|
| 0 Discovery and audit | ✅ BBBC039 + TXL-PBC audited (DATASET_AUDIT.md) |
| 1 MVP pipeline + metrics | ✅ |
| 2 Algorithm development | ✅ B (fixed), C (tuned on training, 61 trials), validation comparisons, ablation |
| 3 Scientific validation | ✅ frozen configs (`configs/frozen/`, commit c72e9be), single test run each, comparisons, morphology, failure analysis, robustness, timing |
| 4 Streamlit app | ✅ all 6 pages verified in browser; bound to localhost |
| 5 Cellpose reference | ✅ test F1 0.945, possibly contaminated (trained on BBBC039) |
| 6 TXL-PBC detection | ✅ classical baseline: test mAP@0.5 0.377 (CI 0.334–0.446); fails on Raabin-WBC WBCs |
| 7 Portfolio | ✅ README, technical report, failure analysis, 5 figures, 7 verified statements. Owner: set git identity, review, push |

## Key results — held-out TEST split (50 images, 5,720 GT nuclei; each frozen config run once)
| Algorithm | Precision | Recall | F1 @0.5 | F1 @.50–.95 | Dice | Count MAE | Bias |
|---|---|---|---|---|---|---|---|
| A Otsu + CC | 0.785 | 0.742 | 0.763 | 0.640 | 0.948 | 10.66 | −6.3 |
| B watershed (fixed) | 0.960 | 0.840 | 0.896 | 0.756 | 0.948 | 14.30 | −14.3 |
| C tuned (training) | 0.965 | 0.870 | 0.915 | 0.720 | 0.927 | 11.34 | −11.3 |
Paired comparisons (`results/comparisons/*_test*`):
- C vs A: F1 +15.3 points (95% CI +13.3 to +17.1); merges −41%. Count MAE **not** reduced (+0.7, CI −1.4 to +2.7).
- C vs B: F1 +1.9 points (CI +1.1 to +2.8), but F1@.50–.95 −3.5 points and Dice −2.1 points (CIs exclude 0).

## Key scientific findings
1. Watershed separation and the noise floor are the components that matter (ablation: −14.0 and −12.0 F1 points when removed).
2. Two components chosen on training (solidity filter, compactness) slightly hurt validation (+0.2 points when removed). C was left frozen as tuned.
3. Detection vs delineation trade-off: C's log-Otsu threshold finds more nuclei but inflates area by about 12% (+82 px²); B gives the most accurate morphology.
4. **Robustness:** C collapses under added noise or reduced contrast (noise 0.05: C 0.31 vs B 0.88), because its unsmoothed, k = 8 noise floor rises above nuclear intensity (docs/ROBUSTNESS_FINDING_C_NOISE_FLOOR.md). C is the most robust to uneven illumination.
5. The worst test image (A12) contains clusters of small fragments, consistent with fragmented/condensed nuclei, which all classical methods merge (reports/failure_analysis.md).
6. One empty validation image changes the baseline's validation story entirely (A: F1 0.54 on validation vs 0.76 on test).

## Remaining for the owner
- Do the LEARNING_LOG exercises and read reports/technical_report.md until you can explain every number.
- Set your git identity and rewrite the placeholder author before pushing (see final message).
- Optional future work: tune C on perturbed training data; stain normalization for TXL-PBC; a GPU-trained detector.

## Technical blockers / incidents
- 2026-11-28: the machine ran out of memory (commit limit) during tuning, while other programs, a PyTorch install and another project's
  test run were also active. Fixed by a resumable, seed-deterministic search and running heavy jobs one at a time.
- `.venv-cellpose/` was briefly staged in git (not committed). `.gitignore` fixed.

## Scientific limitations
- Official splits share plates: the test measures new wells of the same screen, not new experiments.
- 12-bit data, 26 saturated images; one cell line and one stain; measurements in pixels.
- 1,055 tiny GT objects (sensitivity analysis reported alongside the primary result).
- Cellpose's published training data included BBBC039, so it cannot be a clean comparison.
- Robustness perturbations are synthetic and use validation images; they are not part of the test benchmark.
