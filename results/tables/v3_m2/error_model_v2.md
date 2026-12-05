| condition | fwd1 | bwd1 | chain2 | chain3 | intersect | shared | compare | v1 MAE | v1 MAE multi | v2 MAE | v2 MAE multi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F+J | 91.2 / 92.8 | 2.7 / 2.6 | 90.2 / 93.3 | 97.2 / 99.2 | 0.7 / 1.7 | 0.9 / 1.7 | 99.7 / 100.0 | 1.2 | 1.4 | 1.6 | 1.5 |
| F+B+J | 91.0 / 90.7 | 66.9 / 72.5 | 91.5 / 93.8 | 99.6 / 99.8 | 53.3 / 60.8 | 40.5 / 71.5 | 100.0 / 100.0 | 3.4 | 4.2 | 6.9 | 8.4 |
| F+J_oracle | 94.1 / 93.7 | 2.0 / 3.3 | 93.9 / 95.0 | 99.4 / 99.8 | 0.3 / 2.0 | 0.3 / 10.3 | 100.0 / 100.0 | 1.6 | 1.8 | 2.3 | 2.8 |

Error model v2 (calibrated on dev traces): predicted / observed test oracle accuracy (%), T = 4. MAE in points for v1 (test-side probes) and v2, over all types and over multi-step types only. Mean over seeds.
