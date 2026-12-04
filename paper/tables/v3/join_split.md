| condition | m | type | seeds | join coverage | direct, covered | direct, not covered | gold plan | either |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F+J | 1 | intersect | 2 | 19.5 | 87.1 | 3.4 | 0.5 | 19.8 |
| F+J | 1 | shared | 2 | 18.8 | 67.7 | 0.3 | 0.5 | 13.5 |
| F+J_oracle | 1 | intersect | 2 | 48.7 | 72.8 | 2.3 | 1.7 | 38.2 |
| F+J_oracle | 1 | shared | 2 | 53.0 | 85.8 | 0.5 | 15.8 | 54.0 |
| F+B+J | 2 | intersect | 1 | 20.0 | 57.5 | 3.8 | 33.5 | 40.0 |
| F+B+J | 2 | shared | 1 | 20.0 | 22.5 | 0.6 | 65.5 | 68.0 |
| F+J | 2 | intersect | 1 | 38.5 | 89.6 | 4.9 | 2.0 | 38.0 |
| F+J | 2 | shared | 1 | 39.0 | 57.7 | 0.8 | 2.0 | 24.0 |
| F+J_oracle | 2 | intersect | 1 | 100.0 | 50.0 | - | 2.0 | 50.0 |
| F+J_oracle | 2 | shared | 1 | 100.0 | 80.0 | - | 2.5 | 80.0 |
| F+B+J | 4 | intersect | 1 | 56.5 | 34.5 | 2.3 | 45.5 | 48.5 |
| F+B+J | 4 | shared | 1 | 57.0 | 36.0 | 0.0 | 99.5 | 99.5 |
| F+J | 4 | intersect | 1 | 77.0 | 90.3 | 10.9 | 3.5 | 72.0 |
| F+J | 4 | shared | 1 | 76.0 | 55.3 | 6.2 | 29.5 | 57.5 |
| F+J_oracle | 4 | intersect | 1 | 100.0 | 79.0 | - | 2.0 | 79.5 |
| F+J_oracle | 4 | shared | 1 | 100.0 | 72.5 | - | 27.0 | 80.0 |

Post-hoc diagnostic (not pre-registered), tiny world, %, mean over seeds. Direct reasoner (T = 4) accuracy on test questions whose composition is in the trained join set (covered) and on the others; gold-plan reasoner (T = 4) on all; 'either' = share answered correctly by at least one of the two, an upper bound for a reasoner that would choose the right strategy per question (no such reasoner exists here).
