| condition | fwd1 | bwd1 | chain2 | chain3 | intersect | shared | compare | v1 MAE | v1 MAE multi | v2 MAE | v2 MAE multi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F | 93.4 / 93.5 | 0.0 / 0.0 | 86.7 / 90.0 | 82.7 / 85.2 | 0.0 / 0.0 | 0.0 / 0.0 | 96.6 / 97.2 | 1.5 | 1.7 | 1.6 | 2.0 |
| F+B | 94.3 / 94.0 | 63.0 / 74.5 | 94.6 / 95.2 | 99.7 / 100.0 | 40.4 / 48.3 | 6.8 / 54.2 | 100.0 / 100.0 | 2.0 | 2.1 | 9.7 | 11.3 |
| F+J | 91.1 / 90.0 | 4.7 / 3.9 | 90.8 / 90.5 | 96.6 / 97.2 | 1.6 / 0.5 | 1.4 / 0.5 | 99.6 / 99.8 | 1.1 | 0.9 | 1.5 | 1.1 |
| F+J_oracle | 92.7 / 94.2 | 4.4 / 4.4 | 93.2 / 94.8 | 100.0 / 99.8 | 0.7 / 1.7 | 0.1 / 15.8 | 100.0 / 100.0 | 1.2 | 1.3 | 2.9 | 3.7 |

Error model v2 (calibrated on dev traces): predicted / observed test oracle accuracy (%), T = 4. MAE in points for v1 (test-side probes) and v2, over all types and over multi-step types only. Mean over seeds.
