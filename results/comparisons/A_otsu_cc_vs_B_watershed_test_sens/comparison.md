# A_otsu_cc_vs_B_watershed_test_sens

Baseline `20261128-163553_A_otsu_cc_test_83298764` vs improved `20261128-163721_B_watershed_test_8eabf069` — split **test**, n = 50 images, 5457 GT nuclei, sensitivity (GT < 30 px ignored).

| Metric | Baseline | Improved | Abs. diff (95% CI) | Relative change | Definition |
|---|---|---|---|---|---|
| Precision (micro, IoU>=0.5) | 0.7972 | 0.9596 | +0.1624 (0.1455 to 0.1807) | +20.4% | relative improvement |
| Recall (micro, IoU>=0.5) | 0.7739 | 0.8802 | +0.1063 (0.08671 to 0.1243) | +13.7% | relative improvement |
| F1 (micro, IoU>=0.5) | 0.7854 | 0.9182 | +0.1328 (0.1177 to 0.1476) | +16.9% | relative improvement |
| F1 mean over IoU 0.50-0.95 | 0.6607 | 0.7747 | +0.114 (0.1013 to 0.1258) | +17.2% | relative improvement |
| Foreground Dice (image mean) | 0.9483 | 0.9482 | -0.0001563 (-0.00135 to 0.001459) | -0.0% | relative improvement |
| Count MAE (nuclei/image) | 9.12 | 9.04 | -0.08 (-2.3 to 1.96) | +0.9% | relative error reduction |
| Count RMSE | 13.08 | 11.53 | -1.554 (-4.445 to 1.159) | +11.9% | relative error reduction |
| |Count bias| | 3.2 | 9.04 | +5.84 (3.219 to 8.24) | -182.5% | relative error reduction |
| Count MAPE % (GT>0 images) | 8.585 | 8.555 | -0.03014 (-2.435 to 2.088) | +0.4% | relative error reduction |
| Merged predictions (total) | 532 | 272 | -260 (-325 to -198) | +48.9% | relative error reduction |
| Split GT nuclei (total) | 2 | 7 | +5 (0 to 10) | -250.0% | relative error reduction |
| Algorithm time (s/image, mean) | 0.01001 | 0.5612 | +0.5512 (0.5295 to 0.5721) | -5507.7% | time reduction |
| Throughput (images/s, algorithm only) | 99.92 | 1.782 | -98.14 | -98.2% | throughput change |
