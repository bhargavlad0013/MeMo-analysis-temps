| condition | seed | epochs | stop | train min | min/epoch | eval min | VRAM GB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F+J | 0 | 7 | target | 33.1 | 4.7 | 1.4 | 3.02 |
| F+B+J | 0 | 8 | target | 43.2 | 5.4 | 2.5 | 3.01 |
| F+J_oracle | 0 | 9 | target | 41.4 | 4.6 | 1.7 | 3.03 |
| F+J | 1 | 8 | target | 64.4 | 8.1 | 2.5 | 3.01 |
| F+B+J | 1 | 6 | target | 31.6 | 5.3 | 2.4 | 3.04 |
| F+J_oracle | 1 | 8 | target | 34.9 | 4.4 | 1.0 | 3.03 |
| F+J | 2 | 8 | target | 36.5 | 4.6 | 1.8 | 3.03 |
| F+B+J | 2 | 7 | target | 35.8 | 5.1 | 2.2 | 3.01 |
| F+J_oracle | 2 | 9 | target | 39.8 | 4.4 | 2.5 | 3.02 |

Per run: epochs trained, stop reason, training minutes, minutes per epoch (incl. probe), eval minutes, peak training VRAM (GB). Measured on the laptop GPU.
