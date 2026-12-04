| condition | type | oracle (gold plan) | filter plan | calls (gold) | calls (filter) |
| --- | --- | --- | --- | --- | --- |
| F | intersect | 0.0 | 0.0 | 2.0 | 3.0 |
| F | shared | 0.0 | 0.0 | 2.0 | 3.0 |
| F+B | intersect | 75.0 | 70.0 | 2.0 | 5.8 |
| F+B | shared | 100.0 | 100.0 | 2.0 | 12.3 |
| F+J | intersect | 0.0 | 10.0 | 2.0 | 3.2 |
| F+J | shared | 35.0 | 30.0 | 2.0 | 9.2 |

Accuracy (%) of the gold plan (oracle, T = 4) and of the filter plan (shorter list + forward checks, no turn limit), with mean memory calls per question. Mean over seeds, [min, max].
