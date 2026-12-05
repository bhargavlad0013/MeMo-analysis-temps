| condition | v2 prediction (per-name independence) | exact-rate variant (post hoc) | observed |
| --- | --- | --- | --- |
| F+J | 0.9 | 0.4 | 1.7 |
| F+B+J | 40.5 | 72.7 | 71.5 |
| F+J_oracle | 0.3 | 10.3 | 10.3 |

Shared questions, oracle reasoner, T = 4, mean over seeds (%). The variant replaces the per-name product (recall to the power n-1, times 1 - extra) by the dev exact-set rate of the backward step; it was added after seeing the v2 miss and is a diagnosis, not a pre-registered model.
