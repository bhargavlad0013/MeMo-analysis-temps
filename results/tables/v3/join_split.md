| condition | m | type | seeds | join coverage | direct, covered | direct, not covered | gold plan | either |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F+J | 1 | intersect | 3 | 19.5 | 81.1 | 3.1 | 0.3 | 18.3 |
| F+J | 1 | shared | 3 | 19.2 | 46.8 | 0.2 | 2.3 | 11.3 |
| F+J_oracle | 1 | intersect | 3 | 51.8 | 74.1 | 1.5 | 1.3 | 40.3 |
| F+J_oracle | 1 | shared | 3 | 53.0 | 86.2 | 0.4 | 11.5 | 51.7 |
| F+B+J | 2 | intersect | 3 | 19.5 | 46.1 | 3.9 | 60.8 | 63.7 |
| F+B+J | 2 | shared | 3 | 19.2 | 41.4 | 0.4 | 71.5 | 72.3 |
| F+J | 2 | intersect | 3 | 38.3 | 90.0 | 4.6 | 1.7 | 37.5 |
| F+J | 2 | shared | 3 | 37.3 | 62.8 | 0.8 | 1.7 | 25.0 |
| F+J_oracle | 2 | intersect | 3 | 100.0 | 57.0 | - | 2.0 | 57.0 |
| F+J_oracle | 2 | shared | 3 | 100.0 | 57.3 | - | 10.3 | 61.7 |
| F+B+J | 4 | intersect | 3 | 57.2 | 64.0 | 7.8 | 62.8 | 71.8 |
| F+B+J | 4 | shared | 3 | 56.8 | 39.3 | 0.8 | 83.7 | 85.8 |
| F+J | 4 | intersect | 3 | 77.0 | 76.2 | 10.4 | 2.5 | 61.3 |
| F+J | 4 | shared | 3 | 77.7 | 53.5 | 2.1 | 12.8 | 48.3 |
| F+J_oracle | 4 | intersect | 2 | 100.0 | 81.2 | - | 3.2 | 81.5 |
| F+J_oracle | 4 | shared | 2 | 100.0 | 76.8 | - | 27.3 | 83.2 |

Post-hoc diagnostic (not pre-registered), tiny world, %, mean over seeds. Direct reasoner (T = 4) accuracy on test questions whose composition is in the trained join set (covered) and on the others; gold-plan reasoner (T = 4) on all; 'either' = share answered correctly by at least one of the two, an upper bound for a reasoner that would choose the right strategy per question (no such reasoner exists here).
