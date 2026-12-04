| condition | type | oracle (gold plan) | filter plan | calls (gold) | calls (filter) |
| --- | --- | --- | --- | --- | --- |
| F+J | intersect | 3.5 | 12.0 | 2.0 | 3.3 |
| F+J | shared | 29.5 | 28.5 | 2.0 | 20.8 |
| F+B+J | intersect | 45.5 | 41.5 | 2.0 | 6.5 |
| F+B+J | shared | 99.5 | 95.0 | 2.0 | 41.2 |
| F+J_oracle | intersect | 2.0 | 8.0 | 2.0 | 3.9 |
| F+J_oracle | shared | 27.0 | 28.0 | 2.0 | 23.4 |

Accuracy (%) of the gold plan (oracle, T = 4) and of the filter plan (shorter list + forward checks, no turn limit), with mean memory calls per question. Mean over seeds, [min, max].
