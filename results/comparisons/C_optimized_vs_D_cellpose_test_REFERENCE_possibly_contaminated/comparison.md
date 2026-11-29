# C_optimized_vs_D_cellpose_test_REFERENCE_possibly_contaminated

Baseline `20261128-163918_C_optimized_test_9f322420` vs improved `20261128-173432_D_cellpose_nuclei_test_19f8e396` — split **test**, n = 50 images, 5720 GT nuclei, primary (unmodified GT).

| Metric | Baseline | Improved | Abs. diff (95% CI) | Relative change | Definition |
|---|---|---|---|---|---|
| Precision (micro, IoU>=0.5) | 0.9655 | 0.9914 | +0.0259 (0.01981 to 0.03287) | +2.7% | relative improvement |
| Recall (micro, IoU>=0.5) | 0.8698 | 0.9019 | +0.03217 (0.02069 to 0.04267) | +3.7% | relative improvement |
| F1 (micro, IoU>=0.5) | 0.9151 | 0.9445 | +0.02941 (0.02159 to 0.03742) | +3.2% | relative improvement |
| F1 mean over IoU 0.50-0.95 | 0.7202 | 0.8666 | +0.1464 (0.1257 to 0.1703) | +20.3% | relative improvement |
| Foreground Dice (image mean) | 0.9269 | 0.9456 | +0.01875 (-0.008392 to 0.03671) | +2.0% | relative improvement |
| Count MAE (nuclei/image) | 11.34 | 10.32 | -1.02 (-2.24 to 0.2605) | +9.0% | relative error reduction |
| Count RMSE | 14.28 | 12.91 | -1.373 (-2.796 to -0.07951) | +9.6% | relative error reduction |
| |Count bias| | 11.34 | 10.32 | -1.02 (-2.24 to 0.2605) | +9.0% | relative error reduction |
| Count MAPE % (GT>0 images) | 10.29 | 11.56 | +1.269 (-1.09 to 4.937) | -12.3% | relative error reduction |
| Merged predictions (total) | 333 | 99 | -234 (-266 to -203) | +70.3% | relative error reduction |
| Split GT nuclei (total) | 12 | 18 | +6 (-4 to 16) | -50.0% | relative error reduction |
| Algorithm time (s/image, mean) | 1.079 | 5.843 | +4.764 (4.653 to 4.868) | -441.4% | time reduction |
| Throughput (images/s, algorithm only) | 0.9266 | 0.1712 | -0.7555 | -81.5% | throughput change |
