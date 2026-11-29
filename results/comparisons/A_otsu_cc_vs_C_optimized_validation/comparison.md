# A_otsu_cc_vs_C_optimized_validation

Baseline `20261128-161437_A_otsu_cc_validation_83c3e0bf` vs improved `20261128-161803_C_optimized_validation_33351311` — split **validation**, n = 50 images, 5896 GT nuclei, primary (unmodified GT).

| Metric | Baseline | Improved | Abs. diff (95% CI) | Relative change | Definition |
|---|---|---|---|---|---|
| Precision (micro, IoU>=0.5) | 0.4266 | 0.9643 | +0.5377 (0.178 to 0.7547) | +126.0% | relative improvement |
| Recall (micro, IoU>=0.5) | 0.7201 | 0.8614 | +0.1413 (0.1115 to 0.1849) | +19.6% | relative improvement |
| F1 (micro, IoU>=0.5) | 0.5358 | 0.91 | +0.3741 (0.1508 to 0.5908) | +69.8% | relative improvement |
| F1 mean over IoU 0.50-0.95 | 0.4467 | 0.6986 | +0.2519 (0.05596 to 0.434) | +56.4% | relative improvement |
| Foreground Dice (image mean) | 0.9089 | 0.9215 | +0.01261 (-0.02804 to 0.0698) | +1.4% | relative improvement |
| Count MAE (nuclei/image) | 102 | 12.62 | -89.34 (-269.4 to 2.641) | +87.6% | relative error reduction |
| Count RMSE | 623.6 | 16.83 | -606.8 (-1067 to 4.455) | +97.3% | relative error reduction |
| |Count bias| | 81.12 | 12.58 | -68.54 (-250.5 to 10.1) | +84.5% | relative error reduction |
| Count MAPE % (GT>0 images) | 10.99 | 9.943 | -1.049 (-5.536 to 2.193) | +9.5% | relative error reduction |
| Merged predictions (total) | 586 | 323 | -263 (-381 to -161) | +44.9% | relative error reduction |
| Split GT nuclei (total) | 2 | 18 | +16 (7 to 26) | -800.0% | relative error reduction |
| Algorithm time (s/image, mean) | 0.009462 | 1.099 | +1.089 (1.018 to 1.163) | -11514.1% | time reduction |
| Throughput (images/s, algorithm only) | 105.7 | 0.91 | -104.8 | -99.1% | throughput change |
