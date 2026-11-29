# B_watershed_vs_C_optimized_test_sens

Baseline `20261128-163721_B_watershed_test_8eabf069` vs improved `20261128-163918_C_optimized_test_9f322420` — split **test**, n = 50 images, 5457 GT nuclei, sensitivity (GT < 30 px ignored).

| Metric | Baseline | Improved | Abs. diff (95% CI) | Relative change | Definition |
|---|---|---|---|---|---|
| Precision (micro, IoU>=0.5) | 0.9596 | 0.9654 | +0.00579 (-0.003025 to 0.01426) | +0.6% | relative improvement |
| Recall (micro, IoU>=0.5) | 0.8802 | 0.9109 | +0.03079 (0.02088 to 0.04029) | +3.5% | relative improvement |
| F1 (micro, IoU>=0.5) | 0.9182 | 0.9374 | +0.01921 (0.01036 to 0.02775) | +2.1% | relative improvement |
| F1 mean over IoU 0.50-0.95 | 0.7747 | 0.738 | -0.03667 (-0.06545 to -0.01077) | -4.7% | relative improvement |
| Foreground Dice (image mean) | 0.9482 | 0.927 | -0.02112 (-0.03058 to -0.01238) | -2.2% | relative improvement |
| Count MAE (nuclei/image) | 9.04 | 6.36 | -2.68 (-3.34 to -2.06) | +29.6% | relative error reduction |
| Count RMSE | 11.53 | 9.193 | -2.336 (-3.178 to -1.665) | +20.3% | relative error reduction |
| |Count bias| | 9.04 | 6.16 | -2.88 (-3.521 to -2.26) | +31.9% | relative error reduction |
| Count MAPE % (GT>0 images) | 8.555 | 6.356 | -2.2 (-3.017 to -1.242) | +25.7% | relative error reduction |
| Merged predictions (total) | 272 | 230 | -42 (-75 to -13) | +15.4% | relative error reduction |
| Split GT nuclei (total) | 7 | 12 | +5 (-2 to 12) | -71.4% | relative error reduction |
| Algorithm time (s/image, mean) | 0.5612 | 1.079 | +0.5179 (0.4586 to 0.5763) | -92.3% | time reduction |
| Throughput (images/s, algorithm only) | 1.782 | 0.9266 | -0.8552 | -48.0% | throughput change |
