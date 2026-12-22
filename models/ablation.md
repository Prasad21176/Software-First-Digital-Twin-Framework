Seeds: 5 · events/seed: 6000+1200 · simulator-generated data (mean ± sd over seeds)

| Variant | Condition | Sensitivity | Specificity | AUC-ROC |
|---|---|---|---|---|
| FULL (fused + coupling + IF + learned weights + re-weighting) | all sensors OK | 0.987 ± 0.007 | 0.920 ± 0.027 | 0.992 ± 0.003 |
| FULL (fused + coupling + IF + learned weights + re-weighting) | humidity sensor failed | 0.997 ± 0.003 | 0.851 ± 0.020 | 0.991 ± 0.004 |
| no humidity-pressure coupling | all sensors OK | 0.993 ± 0.003 | 0.910 ± 0.029 | 0.993 ± 0.004 |
| no humidity-pressure coupling | humidity sensor failed | 0.994 ± 0.004 | 0.869 ± 0.009 | 0.991 ± 0.004 |
| no Isolation Forest (fusion only) | all sensors OK | 0.937 ± 0.019 | 0.911 ± 0.034 | 0.983 ± 0.005 |
| no Isolation Forest (fusion only) | humidity sensor failed | 0.987 ± 0.009 | 0.898 ± 0.027 | 0.989 ± 0.004 |
| Isolation Forest only | all sensors OK | 0.968 ± 0.008 | 0.915 ± 0.007 | 0.982 ± 0.004 |
| Isolation Forest only | humidity sensor failed | 0.988 ± 0.006 | 0.851 ± 0.019 | 0.985 ± 0.004 |
| equal weights (no learned weights) | all sensors OK | 0.992 ± 0.006 | 0.923 ± 0.027 | 0.993 ± 0.004 |
| equal weights (no learned weights) | humidity sensor failed | 0.998 ± 0.002 | 0.804 ± 0.021 | 0.989 ± 0.004 |
| no re-weighting when a sensor fails | all sensors OK | 0.987 ± 0.007 | 0.920 ± 0.027 | 0.992 ± 0.003 |
| no re-weighting when a sensor fails | humidity sensor failed | 0.988 ± 0.008 | 0.918 ± 0.019 | 0.991 ± 0.004 |
| single sensor: accelerometer | all sensors OK | — | — | 0.866 ± 0.010 |
| single sensor: gyroscope | all sensors OK | — | — | 0.848 ± 0.024 |
| single sensor: temperature | all sensors OK | — | — | 0.744 ± 0.010 |
| single sensor: pressure | all sensors OK | — | — | 0.933 ± 0.011 |
| single sensor: humidity | all sensors OK | — | — | 0.817 ± 0.021 |
