| condition | m | seeds | intersect | shared | join coverage | tokens/epoch | epochs | total tokens |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F+B | 1 | 3 | 46.3 [42.5, 52.5] (gold plan) | 69.8 [51.0, 99.0] (filter plan) | 0.0 | 257k | 6.7 | 1.71M |
| F+B+J | 2 | 3 | 60.8 [33.5, 96.0] (gold plan) | 71.5 [62.5, 86.5] (gold plan) | 19.4 | 303k | 7.0 | 2.12M |
| F+B+J | 4 | 3 | 62.8 [45.5, 79.5] (gold plan) | 83.7 [66.0, 99.5] (gold plan) | 56.8 | 394k | 7.7 | 3.02M |
| F+J | 1 | 3 | 18.3 [15.5, 20.0] (direct) | 9.0 [1.0, 14.5] (direct) | 19.4 | 257k | 7.7 | 1.97M |
| F+J | 2 | 3 | 37.3 [35.0, 39.5] (direct) | 23.8 [21.5, 27.0] (direct) | 37.1 | 302k | 7.7 | 2.32M |
| F+J | 4 | 3 | 61.0 [43.0, 72.0] (direct) | 42.0 [23.0, 59.5] (direct) | 77.1 | 393k | 7.3 | 2.89M |
| F+J_oracle | 1 | 3 | 40.3 [20.5, 56.0] (direct) | 45.8 [44.5, 47.0] (direct) | 51.7 | 257k | 8.3 | 2.14M |
| F+J_oracle | 2 | 3 | 57.0 [44.5, 76.5] (direct) | 57.3 [42.5, 80.0] (direct) | 100.0 | 302k | 8.7 | 2.62M |
| F+J_oracle | 4 | 2 | 81.2 [79.0, 83.5] (direct) | 76.8 [72.5, 81.0] (direct) | 100.0 | 394k | 7.0 | 2.75M |

tiny world. Accuracy (%) of the best reasoner per cell (in brackets: seed range, and which reasoner), mean over seeds. Join coverage: share (%) of join-able test questions whose composition is in the join set. Tokens/epoch is the matched budget; total tokens = tokens/epoch x epochs (the compute actually spent).
