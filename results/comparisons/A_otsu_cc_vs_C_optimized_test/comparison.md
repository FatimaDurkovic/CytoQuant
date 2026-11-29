# A_otsu_cc_vs_C_optimized_test

Baseline `20261128-163553_A_otsu_cc_test_83298764` vs improved `20261128-163918_C_optimized_test_9f322420` — split **test**, n = 50 images, 5720 GT nuclei, primary (unmodified GT).

| Metric | Baseline | Improved | Abs. diff (95% CI) | Relative change | Definition |
|---|---|---|---|---|---|
| Precision (micro, IoU>=0.5) | 0.7848 | 0.9655 | +0.1806 (0.1592 to 0.2018) | +23.0% | relative improvement |
| Recall (micro, IoU>=0.5) | 0.7416 | 0.8698 | +0.1281 (0.1051 to 0.1501) | +17.3% | relative improvement |
| F1 (micro, IoU>=0.5) | 0.7626 | 0.9151 | +0.1525 (0.1327 to 0.1713) | +20.0% | relative improvement |
| F1 mean over IoU 0.50-0.95 | 0.6399 | 0.7202 | +0.08033 (0.04393 to 0.1124) | +12.6% | relative improvement |
| Foreground Dice (image mean) | 0.9479 | 0.9269 | -0.02102 (-0.02981 to -0.01269) | -2.2% | relative improvement |
| Count MAE (nuclei/image) | 10.66 | 11.34 | +0.68 (-1.44 to 2.66) | -6.4% | relative error reduction |
| Count RMSE | 14.8 | 14.28 | -0.5145 (-3.582 to 2.17) | +3.5% | relative error reduction |
| |Count bias| | 6.3 | 11.34 | +5.04 (2.26 to 7.841) | -80.0% | relative error reduction |
| Count MAPE % (GT>0 images) | 9.308 | 10.29 | +0.9829 (-0.9457 to 2.797) | -10.6% | relative error reduction |
| Merged predictions (total) | 569 | 333 | -236 (-327 to -147) | +41.5% | relative error reduction |
| Split GT nuclei (total) | 3 | 12 | +9 (2 to 17) | -300.0% | relative error reduction |
| Algorithm time (s/image, mean) | 0.01001 | 1.079 | +1.069 (0.9949 to 1.142) | -10682.9% | time reduction |
| Throughput (images/s, algorithm only) | 99.92 | 0.9266 | -98.99 | -99.1% | throughput change |
