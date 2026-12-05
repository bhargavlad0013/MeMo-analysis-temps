| condition | type | oracle (gold plan) | filter plan | calls (gold) | calls (filter) |
| --- | --- | --- | --- | --- | --- |
| F+J | intersect | 2.5 [0.0, 4.0] | 11.2 [7.0, 14.5] | 2.0 | 3.2 |
| F+J | shared | 12.8 [3.5, 29.5] | 13.5 [5.0, 28.5] | 2.0 | 15.9 |
| F+B+J | intersect | 62.8 [45.5, 79.5] | 58.8 [41.5, 75.5] | 2.0 | 8.1 |
| F+B+J | shared | 83.7 [66.0, 99.5] | 75.7 [64.0, 95.0] | 2.0 | 41.0 |
| F+J_oracle | intersect | 2.7 [1.5, 4.5] | 14.7 [8.0, 22.0] | 2.0 | 3.4 |
| F+J_oracle | shared | 18.7 [1.5, 27.5] | 18.7 [1.5, 28.0] | 2.0 | 18.5 |

Accuracy (%) of the gold plan (oracle, T = 4) and of the filter plan (shorter list + forward checks, no turn limit), with mean memory calls per question. Mean over seeds, [min, max].
