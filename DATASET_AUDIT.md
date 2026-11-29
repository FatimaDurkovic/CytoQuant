# Dataset Audit

_Audit date: 2026-11-28. Generated from the actual files by `scripts/audit_bbbc039.py`
(raw output: `results/audit_bbbc039/audit.json`, `results/audit_bbbc039/per_image.csv`) plus the
follow-up checks described below. TXL-PBC has not been downloaded yet (Phase 6)._

## 1. BBBC039 v1 — Nuclei of U2OS cells in a chemical screen

### Provenance
| Item | Value |
|---|---|
| Source | https://bbbc.broadinstitute.org/BBBC039 (downloaded 2026-11-28) |
| Archives (untouched in `datasets/raw/BBBC039/`) | images.zip 77,915,748 B · masks.zip 2,753,811 B · metadata.zip 17,816 B |
| SHA-256 | `datasets/raw/BBBC039/SHA256SUMS.txt` (re-verified after extraction: OK) |
| License | CC0 (contributors waived copyright and related rights, per the BBBC page) |
| Biology | U2OS cells, Hoechst DNA stain (nuclei only — **not** whole cells), subset of the BBBC022 Cell Painting screen |

**Citation (recommended by the BBBC page):** "We used image set BBBC039v1 Caicedo et al. 2018, available
from the Broad Bioimage Benchmark Collection [Ljosa et al., Nature Methods, 2012]."
- Ljosa V, Sokolnicki KL, Carpenter AE. Annotated high-throughput microscopy image sets for validation. *Nature Methods* 9, 637 (2012). doi:10.1038/nmeth.2083
- Caicedo et al. — the BBBC page links a bioRxiv preprint; the final peer-reviewed reference must be confirmed before it goes in the report.

### Extraction
Archives were checked for unsafe paths (none). They were extracted to `datasets/extracted/BBBC039/`.
The archives also contained 406 macOS `__MACOSX/._*` resource-fork files. These are not data and were
removed from the extracted copy only.

### Inventory and integrity
| Check | Result |
|---|---|
| Image files (.tif) / mask files (.png) | 200 / 200 |
| Images without a mask, masks without an image | 0 / 0 |
| Unreadable or corrupt files | 0 |
| Exact duplicate images (SHA-256 of pixel data) | 0 |
| Near-duplicates (downsampled correlation r > 0.95) | 0 (highest pair r = 0.865) |
| Image dtype / shape | all `uint16`, all 520 × 696 |
| Mask shape matches image | 200 / 200 |
| Intensity range (all images) | 110 – 4095 |

**Bit depth.** The images are stored as 16-bit, but the maximum value is 4095 = 2¹² − 1, so the camera
data are **12-bit**. 26 images contain at least one pixel at 4095, which means they are probably saturated
(clipped) in their brightest nuclei. Images are never rescaled by 65535; raw values are kept.

### Mask encoding (verified, not assumed)
The masks are 4-channel PNGs. Channel 0 holds the values 0 (background) and 1–3; channels 1 and 2 are
always 0, and channel 3 (alpha) is always 255. The values 1–3 are reused like a **map-colouring scheme**:
touching nuclei get different values, but many separate nuclei share each value.
"One colour = one nucleus" would therefore find only 2–3 objects per image, which is wrong. The decoder
(`cytoquant.ingestion.bbbc039.decode_mask`) labels connected regions **within** each value.
The choice of connectivity barely matters: 4-connectivity gives 23,617 objects and 8-connectivity gives
23,615. The decoder uses 4-connectivity and cover the decoder with unit tests (`tests/test_bbbc039_decode.py`).

### Official splits (from `metadata/training.txt`, `validation.txt`, `test.txt`)
| Split | Images | Annotated nuclei | Nuclei / image (mean, min–max) | Median nucleus area (px) | Nuclei touching border | GT objects < 30 px |
|---|---|---|---|---|---|---|
| training | 100 | 12,001 | 120.0 (0–194) | 632.5 | 1,997 | 512 |
| validation | 50 | 5,896 | 117.9 (0–231) | 631.5 | 968 | 280 |
| test | 50 | 5,720 | 114.4 (7–202) | 637.8 | 904 | 263 |
| **total** | **200** | **23,617** | | | 3,869 | 1,055 |

The total agrees with the publisher's "around 23,000". No image appears in two splits, and every image
belongs to exactly one split.

### Grouping and leakage
- `filenames_and_plates.csv` uses old Mac CR line endings and was parsed with a pattern match. 200/200
  entries were read, covering **20 plates**.
- Every image comes from a different (plate, well), so **no well crosses a split**.
- The official splits are **not grouped by plate**: 20 plates in training and validation, 18 in test, and
  18–20 plates shared between each pair of splits. Test-set performance therefore measures generalization
  to new wells and fields of the same screen, not to new plates or new experiments. The official splits are kept
  splits for comparability with the literature and report this as a limitation.

### Issues needing a decision
1. **Empty images.** 2 training images and 1 validation image have zero annotated nuclei. Their intensity
   supports this (maximum 170–208 against a background of about 150), so the annotations appear correct,
   not missing. Consequence: per-image MAPE is undefined for these images and they are excluded from MAPE
   only, with the count reported. False positives on these images are still counted.
2. **Tiny ground-truth objects.** There are 1,055 objects under 30 px (median 17 px, against about 630 px
   for a typical nucleus). Only 50 of them touch the border, so they are not cut-off edge nuclei. About half
   touch another nucleus. Visually (`reports/figures/audit_tiny_gt_objects.png`), many sit on dark
   background, but 885/1,055 are more than 3 SD above the background mean. That test is inflated by the blur
   halo next to nuclei, so it is **inconclusive**. They could be annotation brush marks, small debris or
   micronuclei, and the data alone cannot tell which.
   **Protocol — APPROVED by project owner 2026-11-28, before any algorithm was evaluated:**
   - *Primary benchmark:* unmodified ground truth, all 23,617 objects.
   - *Pre-specified sensitivity analysis:* ignore GT objects < 30 px, together with predictions that
     overlap only them. Report both results side by side.
3. **Saturation.** 26 images have clipped pixels. This could affect intensity features (mean
   fluorescence); flag those images in morphology outputs.

### Biases and limitations
- One cell line, one stain, one microscope and one screen, so there is limited domain diversity.
- The images come from a chemical screen, so some nuclei are drug-perturbed (morphology varies by
  compound). Compound annotations are not included in this package.
- No pixel size is provided, so all measurements are reported in **pixels**.
- Ground truth is manual annotation by people. Metrics measure agreement with the annotators.
- BBBC039 / BBBC022-derived images may appear in the training data of pretrained models such as Cellpose.
  This must be investigated in Phase 5.

## 2. TXL-PBC — peripheral blood-cell bounding boxes (separate detection task)

_Audit date: 2026-11-28. Generated by `scripts/audit_txlpbc.py` (raw output: `results/audit_txlpbc/`)._

### Provenance
| Item | Value |
|---|---|
| Source | https://github.com/lugan113/TXL-PBC_Dataset (branch master, downloaded 2026-11-28 as zip) |
| Archive (untouched) | `datasets/raw/TXL-PBC/TXL-PBC_Dataset-master.zip`, 45,604,837 B, SHA-256 in `SHA256SUMS.txt` |
| License | MIT (repository). The constituent source datasets (BCCD, BCDD, PBC, Raabin-WBC) have their own terms, which were **not** verified here. Check them before any redistribution of images. |
| Citation | Gan L, Li X, Wang X. *Scientific Data* 12, 1694 (2025). doi:10.1038/s41597-025-05980-z |
| Not executed | The repository also contains the authors' Python scripts. These were treated as untrusted data and never run. |

### Integrity
| Check | Result |
|---|---|
| Images / label files | 1,260 / 1,260 (train 882 · val 252 · test 126), all PNG, all paired |
| Boxes | 18,143 (matches the publisher). 0 malformed lines, 0 out-of-range coordinates, 0 boxes outside the image |
| Images without boxes | 0 |
| Exact duplicates | 0 |
| Near-duplicates (32×32 thumbnail r > 0.98) | 1 pair, both in train, so no cross-split leakage |
| Channels | 1,160 RGB + 100 RGBA (the alpha channel is dropped on load), uint8 |

### Classes (classes.txt: 0 = WBC, 1 = RBC, 2 = Platelet)
| Split | RBC | WBC | Platelet |
|---|---|---|---|
| train | 11,220 | 908 | 382 |
| val | 3,383 | 257 | 112 |
| test | 1,699 | 133 | 49 |

Strong class imbalance: about 85% of boxes are RBCs. Platelets appear in only 34/126 test images, and the test split
has only **49 platelet boxes**, so platelet AP will have wide uncertainty.

### Sources, image size and scale (from `metadata_file.xlsx`, 1,260/1,260 matched)
| Source | Images (train/val/test) | Image size | Median box width RBC / WBC / platelet (px) | Platelet boxes |
|---|---|---|---|---|
| BCCD | 101 / 41 / 18 | 640×480 | 104 / 214 / 39 | 167 |
| BCDD | 70 / 16 / 14 | 256×256 | 60 / 93 / 18 | 3 |
| PBC | 353 / 97 / 50 | 360×363 (14 at 366×369) | 76 / 135 / 32 | 342 |
| Raabin-WBC | 358 / 98 / 44 | 575×575 | 131 / 263 / 53 | 31 |

- Every source appears in every split, so the test split measures performance on new images from *known* sources,
  not on new sources.
- Cell size in pixels differs about 2× between sources, so any detector must adapt its scale.
- Platelet annotation density differs sharply by source (BCDD 3, Raabin 31). This could reflect the biology, the
  selection of fields, or annotation practice, and the data cannot separate these.
- Bounding boxes are **not** pixel masks, so they are never used as segmentation ground truth.
