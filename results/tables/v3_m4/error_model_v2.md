| condition | fwd1 | bwd1 | chain2 | chain3 | intersect | shared | compare | v1 MAE | v1 MAE multi | v2 MAE | v2 MAE multi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F+J | 93.9 / 93.0 | 11.7 / 9.5 | 93.2 / 94.8 | 98.4 / 99.2 | 2.1 / 2.5 | 1.2 / 12.8 | 100.0 / 99.3 | 3.0 | 3.8 | 2.9 | 3.3 |
| F+B+J | 92.9 / 92.8 | 67.2 / 73.9 | 89.1 / 92.0 | 95.2 / 97.5 | 54.9 / 62.8 | 83.8 / 83.7 | 100.0 / 100.0 | 3.0 | 3.5 | 3.8 | 3.9 |
| F+J_oracle | 93.1 / 92.3 | 13.8 / 10.8 | 87.8 / 89.2 | 92.4 / 93.7 | 2.4 / 2.7 | 1.9 / 18.7 | 99.1 / 99.3 | 2.8 | 3.1 | 4.0 | 4.3 |

Error model v2 (calibrated on dev traces): predicted / observed test oracle accuracy (%), T = 4. MAE in points for v1 (test-side probes) and v2, over all types and over multi-step types only. Mean over seeds.
