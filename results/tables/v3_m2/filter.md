| condition | type | oracle (gold plan) | filter plan | calls (gold) | calls (filter) |
| --- | --- | --- | --- | --- | --- |
| F+J | intersect | 1.7 [0.0, 3.0] | 8.7 [5.0, 11.5] | 2.0 | 3.3 |
| F+J | shared | 1.7 [1.0, 2.0] | 2.0 [1.5, 2.5] | 2.0 | 10.5 |
| F+B+J | intersect | 60.8 [33.5, 96.0] | 47.8 [22.5, 79.5] | 2.0 | 7.8 |
| F+B+J | shared | 71.5 [62.5, 86.5] | 68.0 [58.0, 82.0] | 2.0 | 33.4 |
| F+J_oracle | intersect | 2.0 [1.5, 2.5] | 8.8 [5.0, 13.0] | 2.0 | 3.2 |
| F+J_oracle | shared | 10.3 [2.5, 24.5] | 11.5 [4.0, 23.5] | 2.0 | 15.0 |

Accuracy (%) of the gold plan (oracle, T = 4) and of the filter plan (shorter list + forward checks, no turn limit), with mean memory calls per question. Mean over seeds, [min, max].
