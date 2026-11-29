# Verified achievement statements

_Generated from saved benchmark files. Research/educational software; not clinically validated. Measured on BBBC039 v1 (one cell line, one stain); may not generalize to other data._

- Developed and validated a quantitative microscopy segmentation pipeline evaluated on 5,720 manually annotated nuclei in 50 held-out fluorescence images (BBBC039), achieving 96.5% detection precision and 87.0% recall (F1 0.915, IoU ≥ 0.5).
  - run `20261128-163918_C_optimized_test_9f322420` · split test · n = 50 images / 5720 nuclei · config `configs/frozen/C.yaml (sha256 9f3224209e60)` · raw `results/20261128-163918_C_optimized_test_9f322420/summary.json`
- Achieved a mean foreground Dice coefficient of 0.927 (95% CI 0.918–0.935) on a held-out fluorescence microscopy test set of 50 images.
  - run `20261128-163918_C_optimized_test_9f322420` · split test · n = 50 images · config `configs/frozen/C.yaml` · raw `results/20261128-163918_C_optimized_test_9f322420/summary.json`
- **(not for resume use)** NON-RESULT (reported for honesty): counting error was not significantly reduced versus the Otsu baseline (MAE 10.7 -> 11.3 nuclei per image; paired 95% CI of the difference -1.4 to +2.7). The baseline's over- and under-counting partly cancel.
  - run `20261128-163918_C_optimized_test_9f322420` · split test · n = 50 images / 5720 nuclei · config `configs/frozen/C.yaml` · baseline `20261128-163553_A_otsu_cc_test_83298764` · raw `results/comparisons/A_otsu_cc_vs_C_optimized_test/comparison.csv`
- Improved object-level F1 from 0.763 to 0.915 (+15.3 percentage points; paired 95% CI +13.3 to +17.1) over a global-threshold baseline.
  - run `20261128-163918_C_optimized_test_9f322420` · split test · n = 50 images / 5720 nuclei · config `configs/frozen/C.yaml` · baseline `20261128-163553_A_otsu_cc_test_83298764` · raw `results/comparisons/A_otsu_cc_vs_C_optimized_test/comparison.csv`
- Benchmarked computational cost under identical CPU conditions: the optimized pipeline processes 1.0 images/s versus 114.6 images/s for the baseline (-99% throughput), quantifying the accuracy–speed trade-off.
  - run `timing_20261128-172537` · split validation (timing only, no accuracy) · n = 50 images × 5 repeats · config `configs/frozen/A.yaml, C.yaml` · raw `results/timing_20261128-172537.json`
- Designed controlled robustness experiments (5 perturbation types x 4 severities) revealing that the parameter-optimized pipeline, best on clean images (F1 0.910), fell to F1 0.312 under moderate Gaussian noise while a simpler pipeline held 0.880; traced the failure to noise-floor estimation on unsmoothed images.
  - run `robustness_20261128-171356` · split validation (synthetic perturbations) · n = 50 images per condition · config `configs/frozen/B.yaml, C.yaml` · raw `results/robustness_20261128-171356/summary.csv`
- Extracted 8 morphological features (area, perimeter, circularity, eccentricity, aspect ratio, equivalent diameter, solidity, mean intensity) for 5,153 segmented nuclei; equivalent-diameter median absolute error 5.6% vs ground truth across 4,119 matched nuclei.
  - run `20261128-163918_C_optimized_test_9f322420` · split test · n = 4119 matched pairs · config `configs/frozen/C.yaml` · raw `results/20261128-163918_C_optimized_test_9f322420/morphology/accuracy.json`
