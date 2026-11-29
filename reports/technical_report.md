# CytoQuant: a reproducible benchmark of classical and pretrained nuclear segmentation in fluorescence microscopy

_Technical report, 2026-11-28. Undergraduate computational-biology project. **Not peer reviewed.** All numbers are taken
from saved result files, identified by run ID. Research/educational software; not clinically validated._

## 1. Abstract
Counting and measuring nuclei is a basic step in quantitative microscopy, but simple image-processing pipelines are
rarely validated rigorously. This project benchmarked four nuclear segmentation methods on BBBC039 (Hoechst-stained U2OS
cells; 200 images with manual instance masks): **A**, global Otsu thresholding; **B**, a classical pipeline with
background subtraction and marker-controlled watershed using fixed defaults; **C**, the same building blocks with
parameters selected by a seeded random search on the training split; and **D**, the pretrained Cellpose `nuclei`
model as an external reference. Evaluation followed a protocol fixed in advance: official splits, tuning on
training only, configurations frozen before a single run on the 50-image held-out test split (5,720 nuclei),
one-to-one IoU matching, and image-level bootstrap confidence intervals. On test, C reached F1 0.915 (precision
0.965, recall 0.870), +15.3 points over A (paired 95% CI +13.3 to +17.1) and +1.9 over B (CI +1.1 to +2.8). C did
**not** reduce counting error versus A (MAE 11.3 vs 10.7 nuclei per image; CI of the difference −1.4 to +2.7), and
its boundaries were less accurate than B's (nuclear area inflated by about 12%). Controlled perturbation experiments
showed that C, best on clean images, collapses under moderate added noise (F1 0.31 vs 0.88 for B). The cause was traced
to a noise-floor parameter chosen on clean training data. Cellpose scored highest (F1 0.945), but its published
training data included BBBC039, so it is reported only as a possibly contaminated reference. The project shows that
parameter optimization improves detection on in-distribution data while introducing measurable trade-offs in
delineation accuracy, speed and robustness.

## 2. Introduction
Nuclear segmentation underlies cell counting, cell-cycle and DNA-content analysis, and phenotypic screening. Classical
pipelines (thresholding, watershed) are transparent and fast, while deep-learning models are often more accurate
but harder to audit. Published comparisons often report a single headline metric on data that may have been used for
development. This project asks how much an *optimized* classical pipeline improves on a conventional one when the
evaluation protocol is set in advance, and what that improvement costs.

## 3. Background
- **Hoechst stain** binds DNA (preferentially AT-rich minor-groove regions), so it marks nuclei, not whole cells.
  Condensed or fragmented chromatin appears brighter and smaller.
- **Otsu thresholding** [1] chooses the global threshold that maximizes the between-class variance of the intensity
  histogram. It assumes a two-class histogram.
- **Marker-controlled watershed** [2, 3] on the distance transform separates touching convex objects by flooding
  from one marker per object. Markers are found as h-maxima.
- **Top-hat background subtraction** subtracts a morphological opening that is larger than any object.
- **Evaluation:** object detection uses one-to-one matching at IoU ≥ 0.5, and instance quality is summarized by F1
  across IoU thresholds 0.50–0.95 (as in the 2018 Data Science Bowl [4]). Pixel-level Dice cannot tell a merged pair
  from two nuclei, so it is reported only alongside object metrics.

## 4. Research question and hypotheses
**RQ:** To what extent can optimized computational image analysis improve the accuracy, efficiency and
reproducibility of quantitative microscopy compared with conventional image processing?
- H1: Watershed-based separation (B, C) improves object-level F1 over global thresholding (A). **Supported.**
- H2: Parameters selected on training data (C) improve F1 over fixed defaults (B) on held-out data. **Supported, with a small effect** (+1.9 points).
- H3: Improvements in detection carry over to counting error. **Not supported** against A (see §8).
- H4: The optimized pipeline is at least as robust as the simpler one under controlled degradation. **Rejected** for noise and contrast; supported for uneven illumination.

## 5. Datasets
**BBBC039 v1** [5, 6] (CC0): 200 fields of view, 520×696 px, 16-bit TIFF holding 12-bit data (maximum 4095;
26 images contain saturated pixels), from 20 plates of the BBBC022 chemical screen. Official splits: 100 training /
50 validation / 50 test images, with 12,001 / 5,896 / 5,720 annotated nuclei (23,617 in total). The audit
(DATASET_AUDIT.md) verified the following from the files:
- **Mask encoding:** PNG instance masks reuse three values like a map-colouring scheme, so they must be decoded by
  labelling connected regions within each value.
- **Integrity:** no missing, corrupt or duplicate files.
- **Empty fields:** 3 images without nuclei (training and validation only).
- **Tiny objects:** 1,055 ground-truth objects under 30 px of uncertain meaning, handled by a sensitivity analysis
  registered before any evaluation.
- **Leakage:** no well crosses splits, but every split shares plates, so the test measures new wells of the same
  screen, not new experiments.

**TXL-PBC** [7] (MIT; 1,260 peripheral-blood images, 18,143 YOLO boxes; WBC / RBC / platelet) was audited and used
for a separate detection task (§10). Its boxes are never used as segmentation ground truth.

## 6. Materials and methods
**Software and hardware:** Python 3.12; NumPy, SciPy, scikit-image [8], OpenCV, pandas (exact versions in
requirements.txt and in each run's environment.json). Laptop CPU: AMD Ryzen 5 7520U (4 cores / 8 threads), 7.2 GB
RAM, no CUDA GPU. Cellpose 3.1.1.3 [9] with PyTorch 2.15 (CPU) ran in a separate environment.

**Algorithms** (source code in `src/cytoquant/segmentation/`):
- **A:** global Otsu on raw intensities, then 8-connected components. No preprocessing, no filters.
- **B** (fixed a priori):
  - top-hat background subtraction, radius 40 px (larger than the largest training nucleus, radius about 28 px);
  - Gaussian smoothing, σ = 1;
  - Otsu threshold on the image clipped at its 99.5th percentile, with a noise floor (median + 5 × MAD-based σ);
  - hole filling and removal of objects under 30 px;
  - distance transform (σ = 1), h-maxima markers (h = 2) and watershed.
- **C:** the same building blocks plus optional illumination correction, median filtering, CLAHE, alternative
  threshold rules (Otsu on log intensity, Li, triangle), intensity-weighted markers, watershed compactness, and
  size and solidity filters.
  - *Search:* 16 parameters, a seeded random search [10] of 60 trials plus B's defaults, objective micro-F1 at
    IoU 0.5 on the **training** split.
  - *Selected (trial 9, training F1 0.906 vs 0.885 for B's defaults):* log-Otsu with 99.5th-percentile clipping,
    noise floor k = 8, no Gaussian smoothing, top-hat radius 40, intensity-weighted markers (weight 0.25),
    distance σ = 2, h = 1, compactness 0.1, minimum size 20 px, solidity ≥ 0.8.
- **D:** Cellpose `nuclei` model, CPU, channels [0, 0], diameter 28.25 px (median ground-truth equivalent diameter
  of the training split). All other settings are defaults. External; not an original method.

**Metrics** (`src/cytoquant/benchmarking/`; 10 hand-computed unit tests):
- *Matching:* one-to-one Hungarian assignment on IoU; a match counts as TP if IoU ≥ 0.5.
- *Detection:* precision, recall and F1, micro-averaged over images; F1 averaged over IoU 0.50–0.95.
- *Errors:* split errors (a ground-truth nucleus with ≥ 2 fragments, each ≥ 50% inside it and covering ≥ 10% of it)
  and merge errors (a prediction containing ≥ 50% of each of ≥ 2 ground-truth nuclei).
- *Pixels:* foreground Dice and IoU.
- *Counting:* MAE, RMSE, signed bias, MAPE (images with zero ground-truth nuclei excluded and the number reported),
  Pearson r.
- *Morphology:* error on matched, non-border pairs.
- *Efficiency:* algorithm-only and full-workflow time.

**Statistics:** 95% percentile bootstrap over images [11] (2,000 resamples, seed 0). Comparisons are paired: both
algorithms are evaluated on the same resampled images.

## 7. Experimental design
1. Audit, then pre-register the tiny-object sensitivity analysis (2026-11-28, before any evaluation).
2. Develop on validation (A, B), and tune C on training only.
3. Compare A, B and C on validation, and run the leave-one-out ablation of C on validation.
4. **Freeze** configurations (`configs/frozen/`, git commit c72e9be, with SHA-256 hashes), then run each once on
   test. The benchmark script refuses the test split without `--final-test` and a frozen config.
   `results/registry.json` confirms exactly one test run per algorithm.
5. Robustness tests (synthetic perturbations of validation images) and timing (validation images, compute only),
   kept separate from the test benchmark.

## 8. Results (held-out test split: 50 images, 5,720 nuclei)
| Algorithm | Precision | Recall | F1 @0.5 (95% CI) | F1 @.50–.95 | Dice | Count MAE | Bias | Merges | Splits |
|---|---|---|---|---|---|---|---|---|---|
| A | 0.785 | 0.742 | 0.763 | 0.640 | 0.948 | 10.66 | −6.3 | 569 | 3 |
| B | 0.960 | 0.840 | 0.896 | 0.756 | 0.948 | 14.30 | −14.3 | 313 | 7 |
| C | 0.965 | 0.870 | 0.915 | 0.720 | 0.927 | 11.34 | −11.3 | 333 | 12 |
| D (Cellpose; possibly contaminated) | 0.991 | 0.902 | 0.945 | 0.867 | 0.946 | 10.32 | −10.3 | 99 | 18 |

Runs: A `20261128-163553_A_otsu_cc_test_83298764`, B `…163721_B_watershed_test_8eabf069`,
C `…163918_C_optimized_test_9f322420`, D `…173432_D_cellpose_nuclei_test_19f8e396`. CIs for every metric are in each
`summary.json`, and figure 1 is `reports/figures/fig1_test_metrics.png`.

**Sensitivity analysis** (ground-truth objects under 30 px ignored): F1 A 0.785, B 0.918, C 0.937, D 0.968. The
ranking is unchanged.

**Morphology** (matched, non-border pairs; median absolute % error of area / perimeter / circularity):
A 5.1 / 2.1 / 3.2; B 6.2 / 3.0 / 1.6; C 11.5 / 6.2 / 2.3; D 3.1 / 1.6 / 1.5. C over-estimates nuclear area
(mean signed error +82 px², about +12%).

**Efficiency** (CPU, 5 repeats, 1 warm-up, repeat-to-repeat CV under 5%; `results/timing_20261128-172537.json`):
| | Algorithm only (s/image) | Images/s | Full workflow incl. load + morphology (s/image) |
|---|---|---|---|
| A | 0.008 | 114.6 | 0.86 |
| B | 0.51 | 1.9 | 1.01 |
| C | 0.98 | 1.0 | 1.52 |
| D | about 5.5 (single pass, separate environment) | about 0.18 | — |
No CUDA GPU was available, so a CPU-vs-GPU comparison was not possible.

## 9. Statistical analysis and algorithm comparisons (paired, test)
| Comparison | ΔF1 @0.5 (95% CI) | ΔF1 @.50–.95 (95% CI) | ΔCount MAE (95% CI) | ΔDice (95% CI) |
|---|---|---|---|---|
| C − A | +0.153 (+0.133, +0.171) | +0.080 (+0.044, +0.112) | +0.68 (−1.44, +2.66) | −0.021 (−0.030, −0.013) |
| C − B | +0.019 (+0.011, +0.028) | −0.035 (−0.063, −0.010) | −2.96 (−3.62, −2.32) | −0.021 (−0.030, −0.012) |
| D − C | +0.029 (+0.022, +0.037) | +0.146 (+0.126, +0.170) | −1.02 (−2.24, +0.26) | +0.019 (−0.008, +0.037) |

**Ablation** (validation, removing one component from C; ΔF1 in points, 95% CI):
- *Essential:* watershed −14.0 (−15.3, −12.7); noise floor −12.0 (−28.4, −1.4).
- *Small real gains:* intensity-weighted markers −1.0 (−1.3, −0.7); log-Otsu −1.1 (−3.9, +0.4), but count MAE +4.4
  (CI +1.3, +10.1).
- *No measurable effect:* top-hat, percentile clipping, minimum size.
- *Slightly harmful on validation:* the solidity filter and compactness (+0.2 points when removed, CIs exclude 0).
  These are components selected on training that did not generalize. C was not changed afterwards (figure 3).

**Robustness** (validation; F1 at severity levels 0 → 2 → 4; figure 4):
| Perturbation | A | B | C |
|---|---|---|---|
| Gaussian noise | 0.54 → 0.43 → 0.01 | 0.88 → 0.88 → 0.63 | 0.91 → 0.31 → 0.00 |
| Reduced contrast | 0.54 → 0.40 → 0.01 | 0.88 → 0.86 → 0.47 | 0.91 → 0.52 → 0.01 |
| Uneven illumination | 0.54 → 0.56 → 0.40 | 0.88 → 0.87 → 0.74 | 0.91 → 0.91 → 0.90 |
| Blur | 0.54 → 0.74 → 0.61 | 0.88 → 0.83 → 0.59 | 0.91 → 0.81 → 0.42 |
| Brightness gain | unchanged | unchanged | unchanged |

*Mechanism* (docs/ROBUSTNESS_FINDING_C_NOISE_FLOOR.md): C's noise floor (median + 8σ, computed on an unsmoothed
image) rises above typical nuclear intensity once noise is added, so the safety rule deletes real nuclei. With
k = 5 alone, F1 recovers (0.914 vs 0.778 for frozen C on the diagnostic image).

*Density* (validation tertiles of ground-truth count): C's F1 is 0.925 / 0.916 / 0.898 (low / medium / high), and
merges increase with density.

## 10. Secondary task: TXL-PBC blood-cell detection
A separate **bounding-box** task (never mixed with segmentation metrics). The detector is classical and interpretable
(`src/cytoquant/detection/classical_pbc.py`):
- *Cells:* green-channel Otsu threshold.
- *Stained nuclei:* a purple index (B − R): WBC nuclei and platelets stain purple, RBCs pink.
- *Scale:* typical cell radius estimated per image from component areas. The four sources differ about 2× in
  magnification, and this estimator was compared against ground-truth box sizes on training images only.
- *Detection:* large purple blobs become WBCs (box expanded to include cytoplasm), small purple blobs become
  platelets, and RBCs are found by distance-transform watershed on the remaining cell mask.
- *Scores:* heuristic plausibility scores, used only to rank detections for AP.

**Why not deep learning?** A YOLO-type detector would very likely do better, but training it on this laptop (no CUDA
GPU; memory exhausted twice during this project) would take many hours per run, leaving no room for honest
validation. It is listed as future work.

**Protocol:** a 30-trial seeded random search on a fixed 300-image training subset (objective mAP@0.5: defaults
0.298, selected configuration 0.362), a single validation check (mAP@0.5 0.412, 95% CI 0.373–0.463), no changes
after validation, frozen config, and one test run.

**Test results** (126 images, 1,881 boxes; run `txlpbc_detection_test_20261128-185655`): **mAP@0.5 0.377
(95% CI 0.334–0.446), mAP@[.5:.95] 0.180.** Per class at IoU 0.5 (operating point: score ≥ 0.5):
| Class | GT boxes | AP50 | AP50:95 | Precision | Recall |
|---|---|---|---|---|---|
| WBC | 133 | 0.552 | 0.247 | 0.684 | 0.586 |
| RBC | 1,699 | 0.505 | 0.254 | 0.723 | 0.554 |
| Platelet | 49 | 0.075 | 0.038 | 0.101 | 0.367 |

**By source** (mAP@0.5 / WBC AP50): BCCD 0.597 / 0.934; BCDD 0.747 / 0.871; PBC 0.393 / 0.825;
**Raabin-WBC 0.234 / 0.000**. The colour-and-size rules work for WBCs in three sources but fail completely on
Raabin-WBC, whose staining and magnification differ. That is a clear example of hand-designed rules not transferring
across acquisition sources. Platelets (small, rare: 49 test boxes) are essentially not detected reliably. These
results are a transparent baseline, not a competitive detector.

## 11. Failure analysis
Summary of reports/failure_analysis.md:
1. **Fragment clusters** (image A12: F1 0.18–0.25 for every classical method). These are clusters of small bright
   fragments, consistent with fragmented or condensed nuclei (not confirmable from the data), and are merged by
   distance-transform watershed.
2. **Merges in crowded fields:** merges correlate with nucleus count (r = 0.45), causing systematic under-counting.
3. **Boundary inflation in C** (§8).
4. **Global-threshold failures** on validation: an empty field produced 4,406 false objects, and a saturated clump
   hijacked the threshold. Both were fixed in B and C by the noise floor and robust thresholding.

## 12. Discussion
Optimization paid off where the problem was structural: separating touching nuclei and preventing threshold
failures. These gains (+13 points F1 from A to B) were far larger than those from fine-tuning (+1.9 points from B
to C). Tuning on a single objective (F1 at IoU 0.5) improved that objective while degrading boundary accuracy, a
metric it was not optimizing. It also selected a noise-floor setting that is harmless on clean data and
catastrophic under noise. Counting error is a misleading summary on its own: the baseline's opposite errors cancel
in the count while its detections are poor. The pretrained model (D) was best on every object metric, particularly
on boundaries (F1 @.50–.95 0.867 vs 0.720). Because its training data included BBBC039, this is an upper reference
rather than evidence of generalization.

**Which method for which question?** For counting and detection on clean images like these: C. For morphology:
B (or D, if contamination is not a concern). For noisy or low-contrast acquisitions: B.

## 13. Limitations
- **Single dataset:** one cell line, stain, microscope and screen. Splits share plates. No physical pixel size,
  so measurements are in pixels.
- **Ground truth:** manual annotation, including 1,055 objects under 30 px of uncertain biological meaning
  (sensitivity analysis provided).
- **Tuning procedure:** C was tuned with a 61-trial random search. A different seed or budget could select a
  different configuration (several trials were within 0.01 F1).
- **External reference contamination:** Cellpose's training data included BBBC039 (verbatim statement in the
  Cellpose preprint; the published version could not be accessed).
- **Robustness tests:** perturbations are synthetic and do not model real acquisition artifacts fully.
- **Timing:** single laptop. Background processes from other programs were present during some runs (repeat-to-repeat
  CV under 5% in the controlled timing run).
- **Not a medical device:** no clinical claims.

## 14. Future directions
1. Tune on augmented (noise- and contrast-perturbed) training images, or constrain the noise floor to be estimated
   after smoothing.
2. A two-stage design: C-style detection with B-style delineation.
3. Shape-aware or learned separation (e.g. star-convex polygons [12]) for fragment clusters.
4. Evaluate on a nuclear dataset not included in Cellpose's training data, for a clean comparison with D.
5. Validate across plates and cell lines, and add calibrated (µm) morphology.
6. TXL-PBC: train a detector (e.g. YOLO-family) with GPU access, evaluate per source, and add stain normalization so the colour rules transfer to Raabin-WBC.

## 15. References
1. Otsu N. A threshold selection method from gray-level histograms. *IEEE Trans Syst Man Cybern.* 1979;9(1):62–66.
2. Vincent L, Soille P. Watersheds in digital spaces: an efficient algorithm based on immersion simulations. *IEEE Trans Pattern Anal Mach Intell.* 1991;13(6):583–598.
3. Beucher S, Meyer F. The morphological approach to segmentation: the watershed transformation. In: Dougherty ER, ed. *Mathematical Morphology in Image Processing.* Marcel Dekker; 1993:433–481.
4. Caicedo JC, Goodman A, Karhohs KW, et al. Nucleus segmentation across imaging experiments: the 2018 Data Science Bowl. *Nat Methods.* 2019;16:1247–1253. doi:10.1038/s41592-019-0612-7
5. Caicedo JC, Roth J, Goodman A, et al. Evaluation of deep learning strategies for nucleus segmentation in fluorescence images. *Cytometry A.* 2019;95(9):952–965. doi:10.1002/cyto.a.23863
6. Ljosa V, Sokolnicki KL, Carpenter AE. Annotated high-throughput microscopy image sets for validation. *Nat Methods.* 2012;9:637. doi:10.1038/nmeth.2083
7. Gan L, Li X, Wang X. A curated and re-annotated peripheral blood cell dataset integrating four public resources. *Sci Data.* 2025;12:1694. doi:10.1038/s41597-025-05980-z
8. van der Walt S, Schönberger JL, Nunez-Iglesias J, et al. scikit-image: image processing in Python. *PeerJ.* 2014;2:e453.
9. Stringer C, Wang T, Michaelos M, Pachitariu M. Cellpose: a generalist algorithm for cellular segmentation. *Nat Methods.* 2021;18:100–106. doi:10.1038/s41592-020-01018-x
10. Bergstra J, Bengio Y. Random search for hyper-parameter optimization. *J Mach Learn Res.* 2012;13:281–305.
11. Efron B, Tibshirani RJ. *An Introduction to the Bootstrap.* Chapman & Hall; 1993.
12. Schmidt U, Weigert M, Broaddus C, Myers G. Cell detection with star-convex polygons. *MICCAI.* 2018:265–273.
13. Lin TY, Maire M, Belongie S, et al. Microsoft COCO: common objects in context. *ECCV.* 2014:740–755.
14. Clark PJ, Evans FC. Distance to nearest neighbor as a measure of spatial relationships in populations. *Ecology.* 1954;35(4):445–453.

**Original contributions of this project:** the evaluation framework and protocol, the parameter-selection, ablation
and robustness designs, the diagnosis of the noise-floor failure, and the analysis. The segmentation building blocks
and Cellpose are established methods by others.
