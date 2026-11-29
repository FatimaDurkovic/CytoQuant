# B_watershed_vs_C_optimized_validation

Baseline `20261128-161608_B_watershed_validation_43888450` vs improved `20261128-161803_C_optimized_validation_33351311` — split **validation**, n = 50 images, 5896 GT nuclei, primary (unmodified GT).

| Metric | Baseline | Improved | Abs. diff (95% CI) | Relative change | Definition |
|---|---|---|---|---|---|
| Precision (micro, IoU>=0.5) | 0.9556 | 0.9643 | +0.008667 (0.001572 to 0.01547) | +0.9% | relative improvement |
| Recall (micro, IoU>=0.5) | 0.8148 | 0.8614 | +0.04664 (0.0168 to 0.09392) | +5.7% | relative improvement |
| F1 (micro, IoU>=0.5) | 0.8796 | 0.91 | +0.03036 (0.0113 to 0.05909) | +3.5% | relative improvement |
| F1 mean over IoU 0.50-0.95 | 0.7441 | 0.6986 | -0.04552 (-0.07424 to -0.01381) | -6.1% | relative improvement |
| Foreground Dice (image mean) | 0.9272 | 0.9215 | -0.005677 (-0.03195 to 0.03613) | -0.6% | relative improvement |
| Count MAE (nuclei/image) | 17.38 | 12.62 | -4.76 (-10.44 to -1.36) | +27.4% | relative error reduction |
| Count RMSE | 27.44 | 16.83 | -10.61 (-25.41 to 1.144) | +38.7% | relative error reduction |
| |Count bias| | 17.38 | 12.58 | -4.8 (-10.48 to -1.4) | +27.6% | relative error reduction |
| Count MAPE % (GT>0 images) | 13.9 | 9.943 | -3.961 (-7.694 to -1.692) | +28.5% | relative error reduction |
| Merged predictions (total) | 302 | 323 | +21 (-43.02 to 76) | -7.0% | relative error reduction |
| Split GT nuclei (total) | 10 | 18 | +8 (-1 to 18) | -80.0% | relative error reduction |
| Algorithm time (s/image, mean) | 0.5613 | 1.099 | +0.5376 (0.484 to 0.5931) | -95.8% | time reduction |
| Throughput (images/s, algorithm only) | 1.782 | 0.91 | -0.8716 | -48.9% | throughput change |
