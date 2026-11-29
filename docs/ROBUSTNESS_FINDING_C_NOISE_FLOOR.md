# Why the tuned Algorithm C collapses under added noise

_Diagnosed 2026-11-28 after the robustness experiment (`results/robustness_20261128-171356`). The frozen
configurations were **not** changed as a result. Everything below is diagnostic._

## Observation (validation images, F1 at IoU ≥ 0.5)
| Gaussian noise level (SD as a fraction of the p1–p99 range) | A | B | C |
|---|---|---|---|
| none | 0.536 | 0.880 | 0.910 |
| 0.02 | 0.508 | 0.881 | 0.842 |
| 0.05 | 0.427 | 0.880 | 0.312 |
| 0.10 | 0.208 | 0.847 | 0.026 |
| 0.20 | 0.010 | 0.625 | 0.001 |

C shows the same pattern under reduced contrast (level 2: C 0.518 vs B 0.859), which also adds relative noise.

## Mechanism (single validation image; reproduce with `scripts/diagnose_noise_floor.py`; values in camera units after preprocessing)
| Noise | Algorithm | Threshold-rule value | Noise floor (median + k·σ) | Floor active? | Median nucleus intensity |
|---|---|---|---|---|---|
| 0.00 | B | 225 | 12 | no | 398 |
| 0.00 | C | 62 | 47 | no | 405 |
| 0.05 | C | 142 | **315** | yes | 420 |
| 0.10 | B | 255 | 145 | no | 426 |
| 0.10 | C | 18 | **611** | yes | 438 |

- C uses **no smoothing** (σ = 0) and a **high floor multiplier** (k = 8). Both were chosen by the search on clean
  training images, where the floor never matters.
- With added noise, the robust noise estimate σ grows, and the floor `median + 8σ` climbs **above the typical nucleus
  intensity**. The safety rule then deletes real nuclei.
- B smooths first (σ = 1), which shrinks the noise σ, and uses k = 5, so its floor stays well below the nuclei.
- Counterfactual on the same noisy image (diagnostic only): C with k = 5 → F1 0.914, C with σ = 1 → 0.840,
  frozen C → 0.778.

## Lesson
Parameters tuned on data from one acquisition condition can contain components that are harmless there but
catastrophic under a modest shift. The search had no way to "see" this, because the training images were all
clean. Remedies for future work: tune on augmented (perturbed) training images, constrain the floor
multiplier, or always estimate noise after smoothing. The frozen C is reported as tuned. For noisy data,
B is the safer choice.
