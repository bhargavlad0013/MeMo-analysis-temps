| condition | seed | epochs | stop | train min | min/epoch | eval min | VRAM GB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F+J | 0 | 7 | target | 33.1 | 4.7 | 1.4 | 3.02 |
| F+B+J | 0 | 8 | target | 43.2 | 5.4 | 2.5 | 3.01 |
| F+J_oracle | 0 | 9 | target | 41.4 | 4.6 | 1.7 | 3.03 |

Per run: epochs trained, stop reason, training minutes, minutes per epoch (incl. probe), eval minutes, peak training VRAM (GB). Measured on the laptop GPU.
