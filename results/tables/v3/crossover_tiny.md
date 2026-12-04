| condition | m | seeds | intersect | shared | join coverage | tokens/epoch | epochs | total tokens |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F+B | 1 | 3 | 46.3 [42.5, 52.5] (gold plan) | 69.8 [51.0, 99.0] (filter plan) | 0.0 | 257k | 6.7 | 1.71M |
| F+B+J | 2 | 1 | 33.5 (gold plan) | 65.5 (gold plan) | 20.1 | 302k | 8.0 | 2.42M |
| F+B+J | 4 | 1 | 45.5 (gold plan) | 99.5 (gold plan) | 56.2 | 394k | 8.0 | 3.15M |
| F+J | 1 | 2 | 19.8 [19.5, 20.0] (direct) | 13.0 [11.5, 14.5] (direct) | 20.1 | 257k | 8.0 | 2.05M |
| F+J | 2 | 1 | 37.5 (direct) | 23.0 (direct) | 37.9 | 302k | 7.0 | 2.12M |
| F+J | 4 | 1 | 72.0 (direct) | 43.5 (direct) | 75.6 | 393k | 7.0 | 2.75M |
| F+J_oracle | 1 | 2 | 38.2 [20.5, 56.0] (direct) | 45.8 [44.5, 47.0] (direct) | 51.8 | 257k | 8.5 | 2.18M |
| F+J_oracle | 2 | 1 | 50.0 (direct) | 80.0 (direct) | 100.0 | 302k | 9.0 | 2.72M |
| F+J_oracle | 4 | 1 | 79.0 (direct) | 72.5 (direct) | 100.0 | 393k | 7.0 | 2.75M |

tiny world. Accuracy (%) of the best reasoner per cell (in brackets: seed range, and which reasoner), mean over seeds. Join coverage: share (%) of join-able test questions whose composition is in the join set. Tokens/epoch is the matched budget; total tokens = tokens/epoch x epochs (the compute actually spent).
