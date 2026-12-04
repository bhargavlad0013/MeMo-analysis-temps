| condition | type | oracle (gold plan) | filter plan | calls (gold) | calls (filter) |
| --- | --- | --- | --- | --- | --- |
| F | intersect | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 2.0 | 3.0 |
| F | shared | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 2.0 | 3.0 |
| F+B | intersect | 46.3 [42.5, 52.5] | 45.7 [37.0, 51.0] | 2.0 | 7.1 |
| F+B | shared | 68.7 [49.5, 97.5] | 69.8 [51.0, 99.0] | 2.0 | 28.9 |
| F+J | intersect | 0.5 [0.0, 1.0] | 10.2 [9.0, 11.5] | 2.0 | 3.7 |
| F+J | shared | 0.5 [0.5, 0.5] | 1.2 [1.0, 1.5] | 2.0 | 7.7 |
| F+J_oracle | intersect | 1.7 [0.5, 3.0] | 11.2 [4.5, 18.0] | 2.0 | 3.2 |
| F+J_oracle | shared | 15.8 [1.5, 30.0] | 14.0 [1.5, 26.5] | 2.0 | 14.2 |

Accuracy (%) of the gold plan (oracle, T = 4) and of the filter plan (shorter list + forward checks, no turn limit), with mean memory calls per question. Mean over seeds, [min, max].
