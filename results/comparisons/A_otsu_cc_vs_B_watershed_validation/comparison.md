# A_otsu_cc_vs_B_watershed_validation

Baseline `20261128-161437_A_otsu_cc_validation_83c3e0bf` vs improved `20261128-161608_B_watershed_validation_43888450` — split **validation**, n = 50 images, 5896 GT nuclei, primary (unmodified GT).

| Metric | Baseline | Improved | Abs. diff (95% CI) | Relative change | Definition |
|---|---|---|---|---|---|
| Precision (micro, IoU>=0.5) | 0.4266 | 0.9556 | +0.529 (0.1704 to 0.7464) | +124.0% | relative improvement |
| Recall (micro, IoU>=0.5) | 0.7201 | 0.8148 | +0.09464 (0.07963 to 0.108) | +13.1% | relative improvement |
| F1 (micro, IoU>=0.5) | 0.5358 | 0.8796 | +0.3438 (0.1249 to 0.555) | +64.2% | relative improvement |
| F1 mean over IoU 0.50-0.95 | 0.4467 | 0.7441 | +0.2974 (0.1129 to 0.4756) | +66.6% | relative improvement |
| Foreground Dice (image mean) | 0.9089 | 0.9272 | +0.01829 (-0.001039 to 0.05689) | +2.0% | relative improvement |
| Count MAE (nuclei/image) | 102 | 17.38 | -84.58 (-262.4 to 5.3) | +83.0% | relative error reduction |
| Count RMSE | 623.6 | 27.44 | -596.2 (-1064 to 4.668) | +95.6% | relative error reduction |
| |Count bias| | 81.12 | 17.38 | -63.74 (-247.8 to 13.04) | +78.6% | relative error reduction |
| Count MAPE % (GT>0 images) | 10.99 | 13.9 | +2.912 (0.8593 to 4.702) | -26.5% | relative error reduction |
| Merged predictions (total) | 586 | 302 | -284 (-350 to -227) | +48.5% | relative error reduction |
| Split GT nuclei (total) | 2 | 10 | +8 (2 to 15) | -400.0% | relative error reduction |
| Algorithm time (s/image, mean) | 0.009462 | 0.5613 | +0.5518 (0.5232 to 0.5778) | -5832.3% | time reduction |
| Throughput (images/s, algorithm only) | 105.7 | 1.782 | -103.9 | -98.3% | throughput change |
