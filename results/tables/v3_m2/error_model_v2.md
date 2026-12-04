| condition | fwd1 | bwd1 | chain2 | chain3 | intersect | shared | compare | v1 MAE | v1 MAE multi | v2 MAE | v2 MAE multi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F+J | 93.0 / 97.0 | 1.0 / 3.9 | 93.2 / 94.5 | 98.4 / 98.5 | 0.8 / 2.0 | 1.5 / 2.0 | 99.1 / 100.0 | 1.6 | 1.7 | 1.6 | 0.8 |
| F+B+J | 91.4 / 91.0 | 42.9 / 56.9 | 91.9 / 93.5 | 100.0 / 100.0 | 20.8 / 33.5 | 8.9 / 65.5 | 100.0 / 100.0 | 1.9 | 2.1 | 12.2 | 14.2 |
| F+J_oracle | 91.4 / 91.0 | 1.0 / 2.9 | 91.9 / 94.0 | 100.0 / 100.0 | 0.3 / 2.0 | 0.4 / 2.5 | 100.0 / 100.0 | 1.4 | 1.2 | 1.2 | 1.2 |

Error model v2 (calibrated on dev traces): predicted / observed test oracle accuracy (%), T = 4. MAE in points for v1 (test-side probes) and v2, over all types and over multi-step types only. Mean over seeds.
