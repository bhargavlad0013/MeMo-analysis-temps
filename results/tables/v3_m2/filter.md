| condition | type | oracle (gold plan) | filter plan | calls (gold) | calls (filter) |
| --- | --- | --- | --- | --- | --- |
| F+J | intersect | 2.0 | 11.5 | 2.0 | 3.5 |
| F+J | shared | 2.0 | 2.5 | 2.0 | 5.7 |
| F+B+J | intersect | 33.5 | 22.5 | 2.0 | 5.8 |
| F+B+J | shared | 65.5 | 64.0 | 2.0 | 23.9 |
| F+J_oracle | intersect | 2.0 | 8.5 | 2.0 | 3.4 |
| F+J_oracle | shared | 2.5 | 4.0 | 2.0 | 21.0 |

Accuracy (%) of the gold plan (oracle, T = 4) and of the filter plan (shorter list + forward checks, no turn limit), with mean memory calls per question. Mean over seeds, [min, max].
