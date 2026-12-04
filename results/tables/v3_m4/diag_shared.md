| condition | v2 prediction (per-name independence) | exact-rate variant (post hoc) | observed |
| --- | --- | --- | --- |
| F+J | 1.2 | 28.3 | 29.5 |
| F+B+J | 97.0 | 98.6 | 99.5 |
| F+J_oracle | 1.4 | 23.3 | 27.0 |

Shared questions, oracle reasoner, T = 4, mean over seeds (%). The variant replaces the per-name product (recall to the power n-1, times 1 - extra) by the dev exact-set rate of the backward step; it was added after seeing the v2 miss and is a diagnosis, not a pre-registered model.
