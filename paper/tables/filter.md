| condition | type | oracle (gold plan) | filter plan | calls (gold) | calls (filter) |
| --- | --- | --- | --- | --- | --- |
| F | intersect | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 2.0 | 3.0 |
| F | shared | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 2.0 | 3.0 |
| F+B | intersect | 12.2 [11.0, 13.5] | 28.0 [25.0, 31.0] | 2.0 | 6.8 |
| F+B | shared | 16.8 [15.5, 18.0] | 16.8 [15.0, 18.5] | 2.0 | 10.5 |
| F+J | intersect | 0.2 [0.0, 0.5] | 2.0 [1.0, 3.0] | 2.0 | 3.8 |
| F+J | shared | 0.2 [0.0, 0.5] | 0.0 [0.0, 0.0] | 2.0 | 10.5 |
| F+J_oracle | intersect | 0.8 [0.5, 1.0] | 2.0 [1.5, 2.5] | 2.0 | 3.3 |
| F+J_oracle | shared | 0.5 [0.0, 1.0] | 0.5 [0.0, 1.0] | 2.0 | 11.2 |

Accuracy (%) of the gold plan (oracle, T = 4) and of the filter plan (shorter list + forward checks, no turn limit), with mean memory calls per question. Mean over seeds, [min, max].
