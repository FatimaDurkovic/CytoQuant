# A_otsu_cc_vs_B_watershed_test

Baseline `20261128-163553_A_otsu_cc_test_83298764` vs improved `20261128-163721_B_watershed_test_8eabf069` — split **test**, n = 50 images, 5720 GT nuclei, primary (unmodified GT).

| Metric | Baseline | Improved | Abs. diff (95% CI) | Relative change | Definition |
|---|---|---|---|---|---|
| Precision (micro, IoU>=0.5) | 0.7848 | 0.9596 | +0.1748 (0.1586 to 0.1921) | +22.3% | relative improvement |
| Recall (micro, IoU>=0.5) | 0.7416 | 0.8397 | +0.09808 (0.07865 to 0.116) | +13.2% | relative improvement |
| F1 (micro, IoU>=0.5) | 0.7626 | 0.8957 | +0.1331 (0.1182 to 0.1473) | +17.4% | relative improvement |
| F1 mean over IoU 0.50-0.95 | 0.6399 | 0.7557 | +0.1158 (0.1034 to 0.1275) | +18.1% | relative improvement |
| Foreground Dice (image mean) | 0.9479 | 0.9476 | -0.0002499 (-0.001455 to 0.001376) | -0.0% | relative improvement |
| Count MAE (nuclei/image) | 10.66 | 14.3 | +3.64 (1.5 to 5.66) | -34.1% | relative error reduction |
| Count RMSE | 14.8 | 16.93 | +2.138 (-0.6609 to 4.636) | -14.4% | relative error reduction |
| |Count bias| | 6.3 | 14.3 | +8 (5.32 to 10.82) | -127.0% | relative error reduction |
| Count MAPE % (GT>0 images) | 9.308 | 12.69 | +3.378 (1.3 to 5.346) | -36.3% | relative error reduction |
| Merged predictions (total) | 569 | 313 | -256 (-318 to -196) | +45.0% | relative error reduction |
| Split GT nuclei (total) | 3 | 7 | +4 (-1 to 10) | -133.3% | relative error reduction |
| Algorithm time (s/image, mean) | 0.01001 | 0.5612 | +0.5512 (0.5295 to 0.5721) | -5507.7% | time reduction |
| Throughput (images/s, algorithm only) | 99.92 | 1.782 | -98.14 | -98.2% | throughput change |
