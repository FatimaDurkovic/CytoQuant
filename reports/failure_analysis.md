# Failure analysis — held-out test split (frozen configurations)

Runs analysed: A `20261128-163553_A_otsu_cc_test_83298764`, B `20261128-163721_B_watershed_test_8eabf069`,
C `20261128-163918_C_optimized_test_9f322420` (50 images, 5,720 GT nuclei). Validation failures are described
where they differ. The figures are in `reports/figures/`. All counts below come from each run's `per_image.csv`.

## 1. Fragmented / condensed nuclear clusters (largest single failure)
Image **A12_s7** is the worst test image for every algorithm (F1: A 0.18, B 0.25, C 0.22). C predicts 20 objects
against 69 GT nuclei. The annotators outlined clusters of small, bright fragments as many separate objects (see
`..._examples_A12_s7_D08_s7_K01_s5.png`). The pipelines treat each cluster as one or a few objects. The same
pattern explains most of the misses in K01_s5 (the cluster at the lower centre).
- **Biological interpretation (hedged):** these clusters look like fragmented or condensed chromatin, which is
  consistent with apoptosis or mitotic catastrophe in compound-treated cells. BBBC039 provides no compound or
  viability information, so this cannot be confirmed.
- **Why classical methods fail:** distance-transform watershed assumes roughly convex blobs, each with one
  "peak". Tiny fragments that touch form a shallow, irregular surface, so h-maxima finds too few markers.
- A12 is also the **lowest-contrast** test image (p99 − p1 = 481). Across test images, image F1 correlates with
  log contrast (r = 0.39, C).

## 2. Merges of touching nuclei (the most common error)
C still has 333 merged predictions on test (A 569, B 313). Merges increase with crowding (correlation of
merges with GT count, r = 0.45, C), and merges are the main reason all classical methods **under-count**
(bias: A −6.3, B −14.3, C −11.3 nuclei per image). Bright, compact touching pairs, typical of mitotic or
post-mitotic daughter nuclei, are especially hard (D08_s7), because their combined distance map has a single peak.

## 3. Boundary inflation in Algorithm C (a systematic, not random, error)
C's log-scale Otsu threshold sits lower than B's, so dim edge pixels are included. On matched nuclei, C's area
is **+82 px² larger on average** (median absolute error 11.5% vs 6.2% for B), and its mean intensity is lower
(−34). This lowers C's foreground Dice (0.927 vs 0.948 for A/B) and its F1 at strict IoU thresholds. It is the
mechanism behind the trade-off seen in the comparison tables: *the threshold that maximizes detection (F1 at
IoU 0.5, the tuning objective) inflates object size.*

## 4. Empty and outlier images (validation split only)
- **Empty field (L10, validation):** global Otsu (A) reported 4,406 objects in pure noise. B and C report 0,
  thanks to the noise floor. The ablation confirms it: removing the floor costs 12.0 F1 points (95% CI 1.4–28.4).
  The test split has no empty field. This is why A looks much better on test (F1 0.76) than on validation (0.54).
- **Bright clump (F22, validation):** one saturated clump pulled A's Otsu threshold above all normal nuclei (2
  predictions vs 152 GT). The log-scale threshold and percentile clipping in B/C prevent this.

## 5. Split errors
Rare but more frequent in C (12 GT nuclei split on test vs 3 for A, 7 for B). These are irregular or lobed nuclei
where C's small marker depth (h = 1 px) creates two markers.

## 6. Where C is *not* better
- Counting: C's count MAE on test (11.3) is **not** lower than A's (10.7). Paired difference +0.7 nuclei/image,
  95% CI −1.4 to +2.7. A's over-counted noise specks partly cancel its under-counted merges, so its count looks
  better than its detections (F1 0.76).
- C has lower F1 than B on 20 of 50 test images, although it is higher overall.

## Implications / next steps
1. Fragment clusters and touching bright pairs call for shape-aware or learned separation (e.g. star-convex
   or flow-based models). This motivates the Cellpose comparison, with its contamination caveat.
2. For **morphology** endpoints, B's tighter boundaries are preferable. For **detection/counting**, C. A
   two-stage design (C to detect, B-style threshold to delineate) is a testable hypothesis for future work.
