| condition | m | seeds | intersect | shared | join coverage | tokens/epoch | epochs | total tokens |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F+B | 1 | 1 | 75.0 (gold plan) | 100.0 (gold plan) | 0.0 | 27k | 10.0 | 0.27M |
| F+J | 1 | 1 | 15.0 (direct) | 35.0 (gold plan) | 33.8 | 27k | 11.0 | 0.30M |
| F+J | 2 | 1 | 50.0 (direct) | 50.0 (direct) | 66.2 | 32k | 10.0 | 0.32M |

smoke world. Accuracy (%) of the best reasoner per cell (in brackets: seed range, and which reasoner), mean over seeds. Join coverage: share (%) of join-able test questions whose composition is in the join set. Tokens/epoch is the matched budget; total tokens = tokens/epoch x epochs (the compute actually spent).
