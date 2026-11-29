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

## 0b. What the audit showed (2026-11-28)
**Bit depth.** The files are `uint16` (0–65535), but the brightest pixel in the whole dataset is 4095.
That is the limit of a 12-bit camera. A pixel at exactly 4095 is *saturated*: the true brightness was
higher, and the camera clipped it.
- Exercise: open one image in Python (`tifffile.imread`) and print `img.dtype`, `img.min()`,
  `img.max()`. Then count how many pixels equal 4095.
- Interview Q: "Why does saturation matter if you're measuring mean nuclear fluorescence?"

**Label images and the "map colouring" trick.** A label image stores one integer per pixel:
0 is background and 1, 2, 3… are individual nuclei. BBBC039 saves space by reusing only 3 colours,
like a political map where neighbouring countries get different colours. To recover individual
nuclei, the decoder finds *connected regions* of each colour.
- Exercise: in `tests/test_bbbc039_decode.py`, add a test where two same-coloured squares touch
  only at a corner. Predict whether the decoder returns 1 or 2 objects (hint: `connectivity=1` means
  4-neighbours), then run `pytest` to check yourself.

**Data leakage through grouping.** Images from the same plate share staining and imaging conditions.
If a plate appears in both training and test, the test is easier than "a brand-new experiment".
- Interview Q: "Does your test set measure generalization to new experiments? Why or why not?"

**Don't silently clean the ground truth.** The audit found 1,055 tiny annotated objects. Deleting them would
change every metric. The honest approach is to pick a rule *before* seeing results and to report both
versions.

## 1. Phase 1 — baseline and metrics (2026-11-28)

### Otsu thresholding (`src/cytoquant/segmentation/algorithm_a.py`)
Otsu tries every possible threshold. For each one it splits the pixels into "dark" and "bright" and
measures how far apart the two groups' average brightness is (weighted by group size). It keeps the
threshold where the groups are most separated. Its built-in assumption is that the histogram has
two humps.

What the validation split showed:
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
- **Micro vs per-image averaging:** "micro" pools all TP/FP/FN first, so every nucleus counts equally. The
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

## 2. Phase 2: better algorithms and honest tuning (2026-11-28)

### Top-hat background subtraction (`src/cytoquant/preprocessing/filters.py`)
"Opening" an image with a disc erases every bright object smaller than the disc. Use a disc larger than any
nucleus, and what's left is the background glow. Subtract it, and the uneven background disappears.
The disc radius (40 px) was chosen because the largest training nucleus has a radius of about 28 px.
- Known limitation, with a test that shows it: near the image edges a gradient is only partly removed.
- Exercise: run `tophat_background` with radius 10 on a real image and look at the output. Why do large
  nuclei get hollowed out?

### Distance transform + watershed (`src/cytoquant/segmentation/classical.py`)
Distance transform: each foreground pixel is replaced by its distance to the nearest background pixel,
so each nucleus becomes a "hill". Two touching nuclei make two hills with a valley between them.
h-maxima keeps only hills at least `h` px high (this filters out bumps), and each surviving hill becomes
a marker. Watershed "floods" outward from the markers and draws a boundary where floods meet.
- Interview Q: "How did you separate touching nuclei, and what goes wrong if h is too small or too large?"
  (Too small: one irregular nucleus is cut into pieces, a split error. Too large: neighbours stay merged.)

### Why C is tuned on TRAINING, compared on VALIDATION, tested once on TEST
If you pick the best of 61 configurations using the same images you then report on, you are partly
reporting luck: the configuration that happened to suit those 50 images. Tuning on the 100 training
images and reporting on images the search never saw removes that bias.
- Exercise: open `results/tuning_C_*/trials.csv`. How much does F1 vary across random configurations?
  What does that tell you about how sensitive classical pipelines are to their parameters?

### Ablation
"Did each step help?" Remove one component at a time from the tuned pipeline and measure the change,
with a paired bootstrap CI. A step whose removal changes nothing (CI includes 0) is not justified.

### Detection metrics: average precision (AP) (`src/cytoquant/detection/metrics.py`)
A detector gives every box a confidence score. Sort boxes from most to least confident, then walk down
the list: precision and recall change after each box. AP is the area under that precision-recall curve
(COCO averages precision at 101 recall levels). mAP is the mean AP over classes, and mAP@[.5:.95] also
averages over strictness levels (IoU 0.50 to 0.95).
- Exercise: check `test_ap_perfect_and_half` by hand. Why is the answer 51/101 and not 0.5?

### Computing lessons from this project (real events, worth mentioning in interviews)
- The laptop ran out of memory during the parameter search. The fix was to make the search
  *resumable*: trials are generated from the seed, so trial k is always the same configuration, and a
  check confirms the saved trials match their regenerated parameters.
- The external model (Cellpose) was put in a separate environment so its dependencies could not change
  the pinned versions used by the main analysis.

## 3. Phase 3: what the held-out test showed (2026-11-28)

### "Better" depends on the metric
On test, C beats B on F1 at IoU 0.5 (+1.9 points) but **loses** on F1 at stricter IoU (−3.5 points) and on Dice
(−2.1 points), because C draws nuclei about 12% too large. C was tuned for detection, so it got better at detection.
- Interview Q: "Your optimized algorithm got worse on some metrics. Why, and which would you deploy?"
  (Answer: it depends on the endpoint. Counting/detection → C; morphology → B. Say why.)

### Counting error can hide bad detection
Baseline A has a *lower* count MAE than C on test (10.7 vs 11.3) despite much worse F1 (0.76 vs 0.92): A over-counts
noise specks and under-counts merged nuclei, and the two errors cancel in the count.
- Exercise: in `results/20261128-163553_A_otsu_cc_test_83298764/per_image.csv`, find an image where
  `count_error` ≈ 0 but `fp` and `fn` are both large.

### Robustness: the optimized pipeline was the fragile one
Moderate added noise: C's F1 drops 0.91 → 0.31 while B stays at 0.88. Cause: C's noise floor (median + 8σ,
unsmoothed) climbs above nuclear brightness. Read docs/ROBUSTNESS_FINDING_C_NOISE_FLOOR.md and run
`scripts/diagnose_noise_floor.py` yourself.
- Interview Q: "How do you know your model will work on a different microscope?" (Honest answer: it can't be known without testing;
  here's what the perturbation tests showed, and here's the failure they found.)

### Data contamination
Cellpose scored best (F1 0.945), but its training data included BBBC039, so it may have seen these test images.
- Interview Q: "Why didn't you just report that the deep-learning model wins?"

### Biology of the worst image
Image A12 contains clusters of small, bright fragments. Hoechst binds DNA; condensed or fragmented chromatin
(e.g. apoptosis, mitotic catastrophe) looks like this. The right wording is "consistent with", not "is", because there's no
viability stain or compound label.
- Exercise: look up the nuclear morphology of apoptosis (pyknosis, karyorrhexis) and compare it with
  `reports/figures/*_A12_s7_*.png`.

## 4. Phase 6: blood-cell detection (TXL-PBC)
- Bounding boxes ≠ masks: they say *where* a cell is, not its exact shape, so they're scored with AP and mAP,
  never Dice.
- The colour rules (purple = nucleus, pink = RBC) worked on 3 of 4 image sources (WBC AP 0.83–0.93) but scored
  0.000 on Raabin-WBC. Lesson: rules tuned on pooled data can fail completely on one subgroup. Always report
  results per source or per subgroup.
- Exercise: open two test images, one from PBC and one from Raabin-WBC (source names are in
  `results/audit_txlpbc/metadata_file.csv`), and compare how purple the WBC nuclei look. What would stain
  normalization change?
- Interview Q: "Why not just train YOLO?" (Compute constraints, honest validation, and what you'd need.)
