| condition | fwd1 | bwd1 | chain2 | chain3 | intersect | shared | compare | v1 MAE | v1 MAE multi | v2 MAE | v2 MAE multi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F | 94.2 / 94.2 | 0.0 / 0.0 | 87.5 / 86.8 | 81.6 / 80.8 | 0.0 / 0.0 | 0.0 / 0.0 | 97.1 / 98.2 | 1.8 | 2.2 | 1.9 | 2.5 |
| F+B | 95.8 / 94.0 | 62.7 / 71.6 | 95.3 / 94.8 | 95.5 / 96.8 | 39.3 / 46.3 | 36.0 / 68.7 | 99.7 / 100.0 | 2.1 | 2.0 | 7.6 | 8.5 |
| F+J | 92.6 / 91.8 | 3.2 / 2.6 | 92.5 / 92.3 | 97.7 / 97.7 | 1.1 / 0.3 | 0.9 / 2.3 | 99.7 / 99.7 | 1.2 | 1.2 | 1.4 | 1.3 |
| F+J_oracle | 92.2 / 93.0 | 3.6 / 3.3 | 92.8 / 94.5 | 100.0 / 99.5 | 0.6 / 1.3 | 0.2 / 11.5 | 100.0 / 100.0 | 1.1 | 1.2 | 2.3 | 2.9 |

Error model v2 (calibrated on dev traces): predicted / observed test oracle accuracy (%), T = 4. MAE in points for v1 (test-side probes) and v2, over all types and over multi-step types only. Mean over seeds.
