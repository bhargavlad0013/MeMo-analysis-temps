| condition | fwd1 | bwd1 | chain2 | chain3 | intersect | shared | compare | v1 MAE | v1 MAE multi | v2 MAE | v2 MAE multi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F | 94.2 / 94.2 | 0.0 / 0.0 | 87.5 / 86.8 | 81.6 / 80.8 | 0.0 / 0.0 | 0.0 / 0.0 | 97.1 / 98.2 | 1.8 | 2.2 | 1.9 | 2.5 |
| F+B | 95.8 / 94.0 | 62.7 / 71.6 | 95.3 / 94.8 | 95.5 / 96.8 | 39.3 / 46.3 | 36.0 / 68.7 | 99.7 / 100.0 | 2.1 | 2.0 | 7.6 | 8.5 |
| F+J | 91.1 / 90.0 | 4.7 / 3.9 | 90.8 / 90.5 | 96.6 / 97.2 | 1.6 / 0.5 | 1.4 / 0.5 | 99.6 / 99.8 | 1.1 | 0.9 | 1.5 | 1.1 |
| F+J_oracle | 92.7 / 94.2 | 4.4 / 4.4 | 93.2 / 94.8 | 100.0 / 99.8 | 0.7 / 1.7 | 0.1 / 15.8 | 100.0 / 100.0 | 1.2 | 1.3 | 2.9 | 3.7 |

Error model v2 (calibrated on dev traces): predicted / observed test oracle accuracy (%), T = 4. MAE in points for v1 (test-side probes) and v2, over all types and over multi-step types only. Mean over seeds.
