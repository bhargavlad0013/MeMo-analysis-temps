| condition | fwd1 | bwd1 | chain2 | chain3 | intersect | shared | compare | v1 MAE | v1 MAE multi | v2 MAE | v2 MAE multi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F+J | 90.8 / 91.0 | 13.6 / 12.7 | 89.8 / 93.5 | 96.8 / 97.5 | 3.0 / 3.5 | 1.2 / 29.5 | 100.0 / 99.0 | 3.8 | 5.0 | 5.0 | 6.8 |
| F+B+J | 91.0 / 91.0 | 47.7 / 61.8 | 79.7 / 85.5 | 86.5 / 93.5 | 26.4 / 45.5 | 97.0 / 99.5 | 100.0 / 100.0 | 2.5 | 2.6 | 6.9 | 6.9 |
| F+J_oracle | 93.7 / 93.5 | 11.8 / 5.9 | 93.9 / 96.5 | 99.5 / 99.5 | 2.5 / 2.0 | 1.4 / 27.0 | 99.1 / 98.5 | 3.8 | 4.5 | 5.0 | 5.9 |

Error model v2 (calibrated on dev traces): predicted / observed test oracle accuracy (%), T = 4. MAE in points for v1 (test-side probes) and v2, over all types and over multi-step types only. Mean over seeds.
