| condition | v2 prediction (per-name independence) | exact-rate variant (post hoc) | observed |
| --- | --- | --- | --- |
| F+J | 1.5 | 1.3 | 2.0 |
| F+B+J | 8.9 | 65.1 | 65.5 |
| F+J_oracle | 0.4 | 1.3 | 2.5 |

Shared questions, oracle reasoner, T = 4, mean over seeds (%). The variant replaces the per-name product (recall to the power n-1, times 1 - extra) by the dev exact-set rate of the backward step; it was added after seeing the v2 miss and is a diagnosis, not a pre-registered model.
