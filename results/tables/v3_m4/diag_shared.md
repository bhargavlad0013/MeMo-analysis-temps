| condition | v2 prediction (per-name independence) | exact-rate variant (post hoc) | observed |
| --- | --- | --- | --- |
| F+J | 1.2 | 14.4 | 12.8 |
| F+B+J | 83.8 | 81.4 | 83.7 |
| F+J_oracle | 1.9 | 16.2 | 18.7 |

Shared questions, oracle reasoner, T = 4, mean over seeds (%). The variant replaces the per-name product (recall to the power n-1, times 1 - extra) by the dev exact-set rate of the backward step; it was added after seeing the v2 miss and is a diagnosis, not a pre-registered model.
