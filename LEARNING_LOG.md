# CytoQuant Learning Log

Concepts are added as they are implemented. Each entry: what it is, why it matters, an exercise,
and interview questions you should be able to answer without notes.

## 0. Study design concepts (Phase 0)
**Train / validation / test splits.** Validation is where you make decisions (choose thresholds,
filters). Test is the "final exam" taken once. If you tune on test, your reported number is
optimistically biased — a form of data leakage.
- Exercise: explain in two sentences why reporting the best of 20 test-set runs is not a valid result.
- Interview Q: "How did you make sure your reported accuracy wasn't overfitted?"

**Ground truth.** Manually annotated masks are the reference, but annotators make errors too. Metrics
measure agreement with annotators, not "truth".
- Interview Q: "What are the limitations of your ground truth?"

## 0b. What the audit taught us (2026-11-28)
**Bit depth.** The files are `uint16` (0–65535), but the brightest pixel in the whole dataset is 4095.
That is the limit of a 12-bit camera. A pixel at exactly 4095 is *saturated*: the true brightness was
higher, and the camera clipped it.
- Exercise: open one image in Python (`tifffile.imread`) and print `img.dtype`, `img.min()`,
  `img.max()`. Then count how many pixels equal 4095.
- Interview Q: "Why does saturation matter if you're measuring mean nuclear fluorescence?"

**Label images and the "map colouring" trick.** A label image stores one integer per pixel:
0 is background and 1, 2, 3… are individual nuclei. BBBC039 saves space by reusing only 3 colours,
like a political map where neighbouring countries get different colours. To recover individual
nuclei, we find *connected regions* of each colour.
- Exercise: in `tests/test_bbbc039_decode.py`, add a test where two same-coloured squares touch
  only at a corner. Predict whether the decoder returns 1 or 2 objects (hint: `connectivity=1` means
  4-neighbours), then run `pytest` to check yourself.

**Data leakage through grouping.** Images from the same plate share staining and imaging conditions.
If a plate appears in both training and test, the test is easier than "a brand-new experiment".
- Interview Q: "Does your test set measure generalization to new experiments? Why or why not?"

**Don't silently clean the ground truth.** We found 1,055 tiny annotated objects. Deleting them would
change every metric. The honest approach is to pick a rule *before* seeing results and to report both
versions.

## 1. Phase 1 — baseline and metrics (2026-11-28)

### Otsu thresholding (`src/cytoquant/segmentation/algorithm_a.py`)
Otsu tries every possible threshold. For each one it splits the pixels into "dark" and "bright" and
measures how far apart the two groups' average brightness is (weighted by group size). It keeps the
threshold where the groups are most separated. Its built-in assumption is that the histogram has
two humps.

What we saw on the validation split:
- **Empty image (L10):** there is only one hump (noise), but Otsu still splits it, so it reports 4,406 "nuclei".
- **Image F22:** one very bright clump creates a third hump. The threshold lands between the clump and
  everything else, so 150 normal nuclei are missed.
- **Typical image:** touching nuclei become one connected blob, giving merge errors.
- Exercise: for image F22, run `skimage.filters.threshold_otsu` on the raw image. Then run it again after
  clipping the image at its 99th percentile (`np.minimum(img, np.percentile(img, 99))`). Compare the two
  thresholds and explain the difference.
- Interview Q: "When does global thresholding fail, and what would you do instead?"

### IoU and one-to-one matching (`src/cytoquant/benchmarking/matching.py`)
IoU = overlap ÷ union. A prediction counts as a correct detection only if IoU ≥ 0.5 with a GT nucleus,
and each GT nucleus can be claimed by only one prediction. This is why a nucleus split into 3 pieces
gives 0 TP + 3 FP + 1 FN, even though the pixels are perfectly covered (see `test_split_error`).

### Why pixel Dice alone is misleading
Algorithm A has a pixel Dice of 0.91, which sounds great, but its object F1 is only 0.54. Dice asks "is
this pixel nucleus or not?" It can't tell two touching nuclei from one merged blob, and it barely notices
4,000 one-pixel noise specks. **Counting and morphology need object-level metrics.**
- Interview Q: "Your Dice is 0.91 but your F1 is 0.54. Which one would you report, and why?"

### Precision, recall and F1
- Precision = TP/(TP+FP): of what I called a nucleus, how much really was one?
- Recall = TP/(TP+FN): of the real nuclei, how many did I find?
- F1 = their harmonic mean. It is low if either one is low.
- **Micro vs per-image averaging:** "micro" pools all TP/FP/FN first, so every nucleus counts equally. Our
  headline numbers are micro. The per-image mean treats every image equally. Both are saved.

### Counting metrics
MAE = average |predicted − true count|. Bias = average signed error (+ means overcounting). One empty
image with 4,406 false objects drove the MAE to 102, while the median image error was only −3.5.
**Always look at per-image errors before trusting an average.**

### Bootstrap confidence intervals (`src/cytoquant/benchmarking/stats.py`)
Resample the 50 images with replacement 2,000 times and recompute the metric each time. The middle 95% of
those values is the CI. Algorithm A's precision CI is very wide (0.21–0.79) because one image (L10) is in
some resamples and not others. That width is itself a finding: the baseline is *unreliable*.
- Exercise: change `n_boot` to 200 and then to 5,000. How much does the CI move?

### Exercises for this phase
1. Open `tests/test_metrics.py`. Draw `test_shifted_square_iou_is_0_6` on graph paper and verify
   IoU = 12/20.
2. Write a new test: GT is a 4×4 square, and the prediction is a 2×2 square inside it. Compute IoU, TP, FP
   and FN by hand *first*, then run `pytest`.
3. Open `results/<run_id>/per_image.csv` in Excel. Sort by `count_error`. Which images over-count and
   which under-count? Does that match the figure?
