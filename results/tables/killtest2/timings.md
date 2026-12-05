| condition | seed | epochs | stop | train min | min/epoch | eval min | VRAM GB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F | 0 | 2 | target | 13.3 | 6.6 | 0.3 | 2.40 |
| F+B | 0 | 6 | target | 29.9 | 5.0 | 2.5 | 2.93 |
| F+J | 0 | 9 | target | 61.5 | 6.8 | 2.8 | 3.00 |
| F+J_oracle | 0 | 8 | target | 45.5 | 5.7 | 2.3 | 3.00 |
| F | 1 | 2 | target | 7.0 | 3.5 | 0.4 | 2.40 |
| F+B | 1 | 6 | target | 29.2 | 4.9 | 2.1 | 3.00 |
| F+J | 1 | 7 | target | 30.6 | 4.4 | 1.8 | 3.00 |
| F+J_oracle | 1 | 9 | target | 39.7 | 4.4 | 2.0 | 3.02 |
| F | 2 | 3 | target | 10.3 | 3.4 | 0.4 | 2.40 |
| F+B | 2 | 8 | target | 38.4 | 4.8 | 2.1 | 2.95 |
| F+J | 2 | 7 | target | 28.1 | 4.0 | 1.1 | 2.99 |
| F+J_oracle | 2 | 8 | target | 33.4 | 4.2 | 1.4 | 3.01 |

Per run: epochs trained, stop reason, training minutes, minutes per epoch (incl. probe), eval minutes, peak training VRAM (GB). Measured on the laptop GPU.
