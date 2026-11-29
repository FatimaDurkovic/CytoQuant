# A_otsu_cc_vs_C_optimized_test_sens

Baseline `20261128-163553_A_otsu_cc_test_83298764` vs improved `20261128-163918_C_optimized_test_9f322420` — split **test**, n = 50 images, 5457 GT nuclei, sensitivity (GT < 30 px ignored).

| Metric | Baseline | Improved | Abs. diff (95% CI) | Relative change | Definition |
|---|---|---|---|---|---|
| Precision (micro, IoU>=0.5) | 0.7972 | 0.9654 | +0.1682 (0.1463 to 0.1895) | +21.1% | relative improvement |
| Recall (micro, IoU>=0.5) | 0.7739 | 0.9109 | +0.1371 (0.1134 to 0.1595) | +17.7% | relative improvement |
| F1 (micro, IoU>=0.5) | 0.7854 | 0.9374 | +0.152 (0.1318 to 0.1712) | +19.4% | relative improvement |
| F1 mean over IoU 0.50-0.95 | 0.6607 | 0.738 | +0.07729 (0.04034 to 0.11) | +11.7% | relative improvement |
| Foreground Dice (image mean) | 0.9483 | 0.927 | -0.02128 (-0.03015 to -0.01285) | -2.2% | relative improvement |
| Count MAE (nuclei/image) | 9.12 | 6.36 | -2.76 (-4.981 to -0.8) | +30.3% | relative error reduction |
| Count RMSE | 13.08 | 9.193 | -3.889 (-7.2 to -0.9691) | +29.7% | relative error reduction |
| |Count bias| | 3.2 | 6.16 | +2.96 (0.28 to 5.42) | -92.5% | relative error reduction |
| Count MAPE % (GT>0 images) | 8.585 | 6.356 | -2.23 (-4.406 to -0.3392) | +26.0% | relative error reduction |
| Merged predictions (total) | 532 | 230 | -302 (-391.1 to -214) | +56.8% | relative error reduction |
| Split GT nuclei (total) | 2 | 12 | +10 (3 to 18) | -500.0% | relative error reduction |
| Algorithm time (s/image, mean) | 0.01001 | 1.079 | +1.069 (0.9949 to 1.142) | -10682.9% | time reduction |
| Throughput (images/s, algorithm only) | 99.92 | 0.9266 | -98.99 | -99.1% | throughput change |
