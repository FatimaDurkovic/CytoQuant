# CytoQuant

**Quantitative microscopy analysis and scientific benchmarking for fluorescence nuclear segmentation.**

CytoQuant segments, counts and measures cell nuclei in fluorescence microscopy images, and compares
algorithms against manually annotated ground truth with a pre-specified, reproducible evaluation
protocol. It was built as an undergraduate computational-biology project, with an emphasis on
scientific defensibility rather than headline numbers.

**Live website:** https://fatimadurkovic.github.io/CytoQuant/

> **Not a medical device.** CytoQuant is research and educational software. It is not clinically
> validated and must not be used for diagnosis or patient-care decisions.

## What it does
| Component | Description |
|---|---|
| Dataset audit | Verifies file integrity, annotation decoding, splits, duplicates and biases from the actual files ([DATASET_AUDIT.md](DATASET_AUDIT.md)) |
| Algorithms | **A** global Otsu + connected components (baseline) · **B** background subtraction + marker-controlled watershed (fixed defaults) · **C** same building blocks, parameters selected by seeded random search on the *training* split · **D** Cellpose `nuclei` (external pretrained reference, see [contamination note](docs/EXTERNAL_MODEL_CONTAMINATION.md)) |
| Metrics | One-to-one IoU matching (precision, recall, F1), F1 over IoU 0.50–0.95, foreground Dice/IoU, split and merge errors, counting MAE/RMSE/MAPE/bias, morphology error, image-level bootstrap 95% CIs |
| Experiments | Held-out test benchmark, paired baseline-vs-optimized comparison, ablation study, robustness to controlled perturbations, density stratification, timing benchmark |
| Morphology | Area, perimeter, circularity, eccentricity, aspect ratio, equivalent diameter, solidity, mean intensity, density, nearest-neighbour spatial statistics (pixel units) |
| App | Streamlit interface: overview, image analysis, ground-truth comparison, benchmarks, failure analysis, reports |
| Secondary task | TXL-PBC peripheral blood-cell **bounding-box detection**, kept separate from segmentation |

## Results
All results are generated from saved files; nothing in the reports is typed by hand.
- Technical report: [reports/technical_report.md](reports/technical_report.md)
- Verified achievement statements with run IDs: [reports/achievements.md](reports/achievements.md)
- Raw outputs: `results/<run_id>/summary.json`, `per_image.csv`, `config.yaml`, `environment.json`
- Experiment history: [EXPERIMENT_LOG.csv](EXPERIMENT_LOG.csv)

## Evaluation protocol
1. Official BBBC039 splits are kept: training (100 images) / validation (50) / test (50).
2. Algorithm C is tuned on **training** only. **Validation** is used to compare and develop. Each frozen configuration
   (`configs/frozen/`) is run on **test** once. The benchmark script refuses the test split without
   `--final-test` and a frozen config.
3. Primary analysis uses the unmodified ground truth. A sensitivity analysis that ignores ground-truth objects < 30 px
   was registered before any algorithm was evaluated (see DATASET_AUDIT.md).
4. Every run records the configuration hash, software versions, hardware and git commit.

## Installation (Windows, CPU)
Requires Python 3.12 (newer Python versions may lack wheels for the scientific stack).
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
```
Optional, for the Cellpose reference model (separate environment, CPU PyTorch):
```powershell
py -3.12 -m venv .venv-cellpose
.\.venv-cellpose\Scripts\python.exe -m pip install -r requirements-cellpose.txt
```

## Reproducing everything
```powershell
# 1. data (BBBC039 v1, CC0) -> datasets/raw/BBBC039, then extract to datasets/extracted/BBBC039
.\.venv\Scripts\python.exe scripts\audit_bbbc039.py datasets\extracted\BBBC039 results\audit_bbbc039
# 2. tune C on training (seeded) and compare on validation
.\.venv\Scripts\python.exe scripts\tune_algorithm_c.py --trials 60 --seed 0 --workers 3
.\.venv\Scripts\python.exe scripts\run_benchmark.py --config configs\algorithm_c.yaml --split validation
# 3. final held-out run (frozen configs, once)
.\.venv\Scripts\python.exe scripts\run_benchmark.py --config configs\frozen\C.yaml --split test --final-test
# 4. analyses
.\.venv\Scripts\python.exe scripts\compare_runs.py results\<A_test_run> results\<C_test_run>
.\.venv\Scripts\python.exe scripts\run_ablation.py
.\.venv\Scripts\python.exe scripts\run_robustness.py --configs configs\frozen\A.yaml configs\frozen\B.yaml configs\frozen\C.yaml
.\.venv\Scripts\python.exe scripts\run_timing.py --configs configs\frozen\A.yaml configs\frozen\B.yaml configs\frozen\C.yaml
.\.venv\Scripts\python.exe scripts\build_registry.py
.\.venv\Scripts\python.exe scripts\generate_achievements.py
# 5. app
.\.venv\Scripts\streamlit.exe run app.py
```
Tests: `.\.venv\Scripts\python.exe -m pytest -q`

## Website prototype (`site/`)
An editorial, static research website (no framework, no build step): homepage, image workbench, ground-truth
comparison, quantitative benchmarks, morphology atlas, robustness experiments, failure archive, dataset catalogue
and research documentation. Every result it shows is exported from the saved result files.
```powershell
.\.venv\Scripts\python.exe site\build\export_site_data.py
.\.venv\Scripts\python.exe site\build\serve.py
```
Then open http://localhost:8610. Specimen images are BBBC039 (CC0), contrast-stretched for display only. The workbench
shows saved results of the frozen configurations; edited parameters are not executed in the browser.

## Repository layout
```
app.py, pages/            Streamlit application
site/                     static editorial website prototype (site/build/ = data export + local server)
src/cytoquant/            ingestion, preprocessing, segmentation, detection, morphology,
                          benchmarking, robustness, visualization
configs/                  algorithm configs; configs/frozen/ = configurations used on the test split
scripts/                  audit, tuning, benchmark, comparison, ablation, robustness, timing, reports
results/                  run outputs (bulk predictions are git-ignored)
reports/                  technical report, failure analysis, figures, achievements
docs/                     methodological notes
tests/                    pytest suite (synthetic, hand-checked cases)
```

## License
The code and documentation in this repository are released under the [MIT License](LICENSE)
(Copyright (c) 2026 Fatima Durkovic).

The MIT License does **not** apply to third-party data. Dataset images and annotations keep their original terms:
- **BBBC039v1** images and masks (and the specimen images in `site/assets/img/`): CC0, Broad Bioimage Benchmark Collection.
- **TXL-PBC**-derived tables under `results/`: MIT License of the TXL-PBC repository (Gan et al., 2025); the licences of
  its four source datasets were not verified here.
- **Cellpose** is a separate project with its own licence; it is not redistributed here.

## Data and citations
- **BBBC039v1** (CC0): Caicedo JC, Roth J, Goodman A, et al. Evaluation of Deep Learning Strategies for Nucleus
  Segmentation in Fluorescence Images. *Cytometry A* 95(9):952–965 (2019). doi:10.1002/cyto.a.23863; via the Broad
  Bioimage Benchmark Collection: Ljosa V, Sokolnicki KL, Carpenter AE. *Nature Methods* 9:637 (2012). doi:10.1038/nmeth.2083
- **TXL-PBC** (MIT): Gan L, Li X, Wang X. A Curated and Re-annotated Peripheral Blood Cell Dataset Integrating Four
  Public Resources. *Scientific Data* 12:1694 (2025). doi:10.1038/s41597-025-05980-z
- **Cellpose** (external reference model): Stringer C, Wang T, Michaelos M, Pachitariu M. Cellpose: a generalist
  algorithm for cellular segmentation. *Nature Methods* 18:100–106 (2021). doi:10.1038/s41592-020-01018-x
- Otsu N. A threshold selection method from gray-level histograms. *IEEE Trans. Syst. Man Cybern.* 9(1):62–66 (1979).
- van der Walt S, et al. scikit-image: image processing in Python. *PeerJ* 2:e453 (2014).

The classical algorithms are built from established methods (Otsu thresholding, top-hat background subtraction,
distance-transform watershed). CytoQuant's own contributions are the benchmarking framework, the evaluation protocol,
the parameter-selection and ablation design, and the analysis. It does not claim new segmentation methods.
