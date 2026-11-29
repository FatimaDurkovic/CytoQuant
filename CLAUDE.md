# CytoQuant — persistent project rules

CytoQuant is a quantitative microscopy analysis and benchmarking platform. Owner: an undergraduate
Pathobiology student who must be able to explain every result and every line of core code.
Mentoring, explanation and scientific defensibility matter more than feature count.

## Scientific integrity rules (non-negotiable)
1. Never invent data, annotations, metrics, citations or dataset properties. If unknown, say "not verified".
2. Every number shown in the app, reports or resume statements must come from a saved results file
   (`results/<run_id>/...`) and carry its run ID, dataset, split, sample size and configuration.
3. Tune parameters on the **validation** split only. The **test** split is touched only by frozen
   configurations, and each frozen config is run on test once. Log every test run in EXPERIMENT_LOG.csv.
4. Preserve official splits (BBBC039 training/validation/test from its metadata; TXL-PBC train/val/test).
5. BBBC039 (instance segmentation, pixel masks) and TXL-PBC (bounding-box detection) are separate tasks.
   Bounding boxes are never used as pixel-level segmentation ground truth.
6. Report denominators (n images, n objects) for every metric. Include failed / empty predictions.
7. Never report pixel accuracy alone. Relative improvements with a zero baseline are "undefined".
8. External models (e.g. Cellpose) are labelled as external reference methods, never as original work.
   Document possible training-data overlap with the evaluation set.
9. Synthetic data is for unit tests and controlled perturbation experiments only, kept separate from
   the unmodified benchmark.
10. Measurements are in pixels unless a verified spatial calibration exists. Nuclei ≠ whole cells.
11. CytoQuant is research/educational software. Never describe it as clinically validated or diagnostic.

## Environment
- Windows 11, AMD Ryzen 5 7520U (4C/8T), 7.2 GB RAM, integrated AMD Radeon GPU (no CUDA) → CPU-first.
- Use Python 3.12 in a project venv (`.venv`). System default Python 3.15 is too new for some
  scientific wheels. Pin versions in `requirements.txt` from an actual working install (`pip freeze`).

## Architecture
```
app.py, pages/         Streamlit app (reads results/registry.json only)
src/cytoquant/
  ingestion/           image + mask loading, validation, bit-depth preservation
  preprocessing/       filters, background/illumination correction, normalization
  segmentation/        Algorithms A–C (classical), D wrapper (Cellpose, external)
  detection/           TXL-PBC bounding-box pipeline (Phase 6)
  morphology/          regionprops-based per-object features
  benchmarking/        matching, metrics, counting, timing, statistics, comparisons
  robustness/          perturbations (ablation is scripts/run_ablation.py)
  preprocessing/       filters.py (top-hat, illumination, CLAHE, noise estimate)
  visualization/       overlays, figures
  reporting/           reports, resume statements from verified results
configs/               YAML algorithm + experiment configs (frozen configs are versioned)
datasets/raw/          original archives (never modified, git-ignored)
datasets/extracted/    extracted data (git-ignored)
datasets/manifests/    split manifests (tracked)
results/<run_id>/      per-run metrics JSON/CSV + environment snapshot
scripts/               reproducible CLI entry points (audit, prepare, benchmark)
tests/                 pytest (synthetic fixtures + small real-data smoke tests)
```

## Coding conventions
- Pure functions with explicit parameters; no hidden globals. Type hints + short docstrings that
  explain the *science* (what the step does to the image and why).
- Images keep original dtype on load; conversions are explicit and documented.
- Label images: int32, 0 = background, 1..N = objects.
- Every algorithm is callable as `segment(image, config) -> label_image`.
- Random seeds fixed and recorded. Each benchmark run writes `environment.json`
  (package versions, CPU, OS, git commit).
- Run `pytest` after every major change; check outputs visually on real images before trusting metrics.

## Matching / metric definitions
- Object matching: one-to-one, IoU ≥ 0.5 (unique by construction for non-overlapping masks);
  also report the IoU 0.5–0.95 sweep. Implementation must document the rule.
- Split error: one GT object substantially overlapped by ≥2 predictions. Merge error: one prediction
  substantially overlapping ≥2 GT objects. The "substantial overlap" threshold is a named constant in
  the metrics code and is reported alongside the results.
- Evaluation protocol (approved 2026-11-28, pre-registered): PRIMARY = unmodified GT (all objects).
  SENSITIVITY = GT objects < 30 px ignored; predictions lying mostly (≥50%) on an ignored object are
  ignored too; pixels of ignored objects are "don't care" for foreground metrics. Always report both.
  MAPE excludes images with GT count 0 (report how many were excluded).
- Confidence intervals: image-level bootstrap (fixed seed, ≥ 2000 resamples), paired for comparisons.

## Tracking files to keep current
ROADMAP.md, PROGRESS.md, LEARNING_LOG.md, DATASET_AUDIT.md, EXPERIMENT_LOG.csv.

## Workflow rules learned the hard way (2026-11-28)
- This laptop has ~7 GB RAM and a ~29 GB commit limit that other apps nearly fill: run ONE heavy job at a time,
  <= 3 worker processes, and make long searches resumable (seed-deterministic trials, incremental CSV).
- Never `git add -A` without checking `.gitignore` covers new environments/data (`.venv-*/`, datasets, predictions).
- Cellpose lives in `.venv-cellpose` (separate pins: requirements-cellpose.txt); its predictions are scored by the
  main-env runner via `external_predictions` configs.
- Official results = earliest test run per algorithm in results/registry.json (scripts/build_registry.py).
- Frozen configs are hashed in configs/frozen/SHA256SUMS.txt; never edit them.
