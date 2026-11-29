# B_watershed_vs_C_optimized_test

Baseline `20261128-163721_B_watershed_test_8eabf069` vs improved `20261128-163918_C_optimized_test_9f322420` — split **test**, n = 50 images, 5720 GT nuclei, primary (unmodified GT).

| Metric | Baseline | Improved | Abs. diff (95% CI) | Relative change | Definition |
|---|---|---|---|---|---|
| Precision (micro, IoU>=0.5) | 0.9596 | 0.9655 | +0.005817 (-0.003011 to 0.01427) | +0.6% | relative improvement |
| Recall (micro, IoU>=0.5) | 0.8397 | 0.8698 | +0.03007 (0.02043 to 0.03923) | +3.6% | relative improvement |
| F1 (micro, IoU>=0.5) | 0.8957 | 0.9151 | +0.01945 (0.01063 to 0.02789) | +2.2% | relative improvement |
| F1 mean over IoU 0.50-0.95 | 0.7557 | 0.7202 | -0.03545 (-0.06337 to -0.01027) | -4.7% | relative improvement |
| Foreground Dice (image mean) | 0.9476 | 0.9269 | -0.02077 (-0.0302 to -0.01215) | -2.2% | relative improvement |
| Count MAE (nuclei/image) | 14.3 | 11.34 | -2.96 (-3.621 to -2.32) | +20.7% | relative error reduction |
| Count RMSE | 16.93 | 14.28 | -2.652 (-3.433 to -2.018) | +15.7% | relative error reduction |
| |Count bias| | 14.3 | 11.34 | -2.96 (-3.621 to -2.32) | +20.7% | relative error reduction |
| Count MAPE % (GT>0 images) | 12.69 | 10.29 | -2.395 (-3.18 to -1.431) | +18.9% | relative error reduction |
| Merged predictions (total) | 313 | 333 | +20 (-21 to 58) | -6.4% | relative error reduction |
| Split GT nuclei (total) | 7 | 12 | +5 (-2 to 12) | -71.4% | relative error reduction |
| Algorithm time (s/image, mean) | 0.5612 | 1.079 | +0.5179 (0.4586 to 0.5763) | -92.3% | time reduction |
| Throughput (images/s, algorithm only) | 1.782 | 0.9266 | -0.8552 | -48.0% | throughput change |
