| condition | fwd1 | bwd1 | chain2 | chain3 | intersect | shared | compare | v1 MAE | v1 MAE multi | v2 MAE | v2 MAE multi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F | 96.3 / 95.0 | 0.0 / 0.5 | 93.3 / 94.0 | 87.0 / 89.2 | 0.0 / 0.0 | 0.0 / 0.0 | 97.4 / 99.0 | 1.6 | 2.1 | 1.3 | 1.2 |
| F+B | 92.2 / 94.0 | 34.8 / 37.7 | 87.8 / 90.8 | 89.7 / 91.0 | 10.9 / 12.2 | 6.2 / 16.8 | 91.7 / 97.0 | 4.6 | 5.9 | 4.2 | 4.9 |
| F+J | 84.7 / 86.2 | 0.0 / 0.5 | 69.5 / 71.8 | 61.1 / 61.0 | 0.1 / 0.2 | 0.1 / 0.2 | 93.7 / 97.0 | 4.1 | 5.4 | 1.5 | 1.7 |
| F+J_oracle | 95.8 / 96.2 | 0.5 / 0.5 | 92.7 / 91.3 | 90.8 / 94.5 | 0.0 / 0.8 | 0.0 / 0.5 | 96.9 / 97.2 | 2.2 | 2.8 | 1.2 | 1.6 |

Error model v2 (calibrated on dev traces): predicted / observed test oracle accuracy (%), T = 4. MAE in points for v1 (test-side probes) and v2, over all types and over multi-step types only. Mean over seeds.
