# Evidence report (machine-generated)

Generated 2026-12-06 04:11 · all data simulator-generated (assumptions in `SimParams`) · mean ± sd over seeds

## Technical-effect statements (auto-filled from the tables below — edit in your own words)

* **T1 Label-free generalisation:** GMD rejects held-out sham types at 0.986 ± 0.003 without any sham label; best supervised baseline (Random forest (supervised, 4 seen sham types)) 0.977 ± 0.005. One-class SVM: 0.988 ± 0.002.
* **T2 Zero-patient-data bootstrap:** GMD fitted only from literature means/SDs reaches 0.986 ± 0.003 (data-fitted: 0.986 ± 0.003).
* **Limit L1:** GMD (no sham labels): 0.988 ± 0.004; Gradient boosting (supervised, all sham types, many labels): 0.995 ± 0.002 — with abundant labels a supervised model is at least as good; the claim is for label-scarce / novel-fraud settings.
* **T3 Failure-stable operating point:** mean |acceptance − 95 %| = 0.004 (per-mask thresholds) vs 0.029 (naive) vs 0.211 (supervised, clean threshold).
* **Limit L2:** per-mask calibration applied to gradient boosting gives 0.001 — the technique is general, not unique to GMD.
* **T4 Drift compensation:** genuine acceptance in the last quarter 0.945 (self-calibrating) vs 0.867 (static); sham rejection 0.986; false service alerts 0.00.
* **T5 Poisoning containment:** attack success 0.044 (bounded + alert-freeze) vs 0.179 (ungated, unbounded); service alert after ≈564 attacker events.
* **Limit L3:** gating alone changed nothing (attack success 0.179); a poisoned device is still degraded (genuine acceptance 0.67) — the alert + supervised re-anchoring is the defence, not prevention.
* **T6 Complementary ingredients:** GMD full: 0.989; no Isolation Forest (alpha=1): 0.969; Isolation Forest only (alpha=0): 0.972; no humidity-pressure coupling: 0.982
* **T7 Robustness:** across 8 random worlds GMD is at least as good as Gradient boosting in 100 %; Random forest in 88 %; Logistic regression in 100 % of worlds; one-class SVM is a tie (50 %).

## 1. Rejection of sham types never seen in training (leave-one-sham-type-out, 95 % genuine acceptance)

| Method | mean over held-out types | worst held-out type |
|---|---|---|
| GMD (genuine-only, no sham labels) | 0.986 ± 0.003 | 0.950 ± 0.017 |
| GMD (literature prior only, no patient data) | 0.986 ± 0.003 | 0.952 ± 0.013 |
| Isolation Forest | 0.972 ± 0.007 | 0.901 ± 0.038 |
| One-class SVM | 0.988 ± 0.002 | 0.967 ± 0.003 |
| Gradient boosting (supervised, 4 seen sham types) | 0.950 ± 0.024 | 0.839 ± 0.103 |
| Random forest (supervised, 4 seen sham types) | 0.977 ± 0.005 | 0.928 ± 0.016 |
| Logistic regression (supervised, 4 seen sham types) | 0.698 ± 0.014 | 0.332 ± 0.046 |

![fig1](fig1_unseen_sham.png)

## 2. Honesty case — plentiful labels, every sham type seen

| Method | sham rejection |
|---|---|
| GMD (no sham labels) | 0.988 ± 0.004 |
| Gradient boosting (supervised, all sham types, many labels) | 0.995 ± 0.002 |

## 3. Operating-point stability under sensor failure (nominal genuine acceptance 95 %)

| Method | mean abs deviation | worst deviation | worst sham rejection |
|---|---|---|---|
| GMD, per-mask label-free thresholds | 0.004 | 0.007 | 0.804 |
| GMD, naive (impute + single global threshold) | 0.029 | 0.047 | 0.554 |
| Gradient boosting + masking-augmentation, clean threshold | 0.211 | 0.751 | 0.984 |
| Gradient boosting + masking-augmentation, per-mask calibrated | 0.001 | 0.008 | 0.859 |

![fig4](fig4_sensor_failure.png)

## 4. Calibration drift (genuine acceptance per quarter of device life)

| Variant | Q1 | Q2 | Q3 | Q4 | sham rejected (Q4) | false service alerts |
|---|---|---|---|---|---|---|
| static (no self-calibration) | 0.946 | 0.927 | 0.907 | 0.867 | 0.980 | 0.00 |
| self-calibrating, ungated + unbounded | 0.952 | 0.940 | 0.944 | 0.946 | 0.986 | 0.00 |
| self-calibrating, bounded + alert-freeze (proposed) | 0.953 | 0.940 | 0.944 | 0.945 | 0.986 | 0.00 |

![fig2](fig2_drift.png)

## 5. Baseline-poisoning attack (adaptive attacker)

| Variant | attack success | genuine still accepted | baseline pressure gain | events until service alert |
|---|---|---|---|---|
| static (no self-calibration) | 0.000 ± 0.000 | 0.949 ± 0.015 | 1.00 | — |
| self-calibrating, ungated + unbounded | 0.179 ± 0.044 | 0.000 ± 0.000 | 0.25 | 564 |
| self-calibrating, gated only | 0.179 ± 0.044 | 0.000 ± 0.000 | 0.25 | 564 |
| self-calibrating, bounded only | 0.099 ± 0.023 | 0.538 ± 0.064 | 0.75 | 564 |
| self-calibrating, bounded + alert-freeze (proposed) | 0.044 ± 0.010 | 0.665 ± 0.049 | 0.79 | 564 |
| self-calibrating, gated + bounded + alert-freeze | 0.044 ± 0.010 | 0.665 ± 0.049 | 0.79 | 564 |

![fig3](fig3_poisoning.png)

## 6. Which GMD ingredients matter (sham rejection at 95 % genuine acceptance)

| Variant | all sham types | shake_dry | drop | warm_water_shake | hand_hold | finger_squeeze |
|---|---|---|---|---|---|---|
| GMD full | 0.989 ± 0.003 | 1.000 | 1.000 | 0.979 | 1.000 | 0.964 |
| no Isolation Forest (alpha=1) | 0.969 ± 0.003 | 1.000 | 1.000 | 0.979 | 1.000 | 0.867 |
| Isolation Forest only (alpha=0) | 0.972 ± 0.006 | 1.000 | 1.000 | 0.890 | 1.000 | 0.969 |
| no humidity-pressure coupling | 0.982 ± 0.003 | 1.000 | 1.000 | 0.933 | 1.000 | 0.975 |
| narrow membership (width 1.5) | 0.986 ± 0.004 | 1.000 | 1.000 | 0.980 | 1.000 | 0.948 |
| wide membership (width 4) | 0.989 ± 0.003 | 1.000 | 1.000 | 0.976 | 1.000 | 0.971 |

![fig5](fig5_gmd_ablation.png)

## 7. Robustness to wrong assumptions (8 random worlds, sham profiles perturbed ±30 %)

| Method | mean rejection | worst world | GMD at least as good in … of worlds |
|---|---|---|---|
| GMD (genuine-only, no sham labels) | 0.990 | 0.983 | — |
| GMD (literature prior only, no patient data) | 0.990 | 0.983 | 88 % |
| Isolation Forest | 0.976 | 0.954 | 100 % |
| One-class SVM | 0.991 | 0.982 | 50 % |
| Gradient boosting (supervised, 4 seen sham types) | 0.945 | 0.868 | 100 % |
| Random forest (supervised, 4 seen sham types) | 0.977 | 0.954 | 88 % |
| Logistic regression (supervised, 4 seen sham types) | 0.798 | 0.586 | 100 % |

