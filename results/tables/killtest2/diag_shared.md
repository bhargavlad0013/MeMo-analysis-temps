| condition | v2 prediction (per-name independence) | exact-rate variant (post hoc) | observed |
| --- | --- | --- | --- |
| F | 0.0 | 0.0 | 0.0 |
| F+B | 6.8 | 53.8 | 54.2 |
| F+J | 1.4 | 1.0 | 0.5 |
| F+J_oracle | 0.1 | 16.6 | 15.8 |

Shared questions, oracle reasoner, T = 4, mean over seeds (%). The variant replaces the per-name product (recall to the power n-1, times 1 - extra) by the dev exact-set rate of the backward step; it was added after seeing the v2 miss and is a diagnosis, not a pre-registered model.
