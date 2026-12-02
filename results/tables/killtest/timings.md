| condition | seed | epochs | stop | train min | min/epoch | eval min | VRAM GB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F | 0 | 3 | target | 10.1 | 3.4 | 0.2 | 2.40 |
| F+B | 0 | 3 | target | 16.4 | 5.5 | 1.0 | 2.90 |
| F+J | 0 | 3 | target | 11.8 | 3.9 | 0.8 | 2.88 |
| F+J_oracle | 0 | 3 | target | 18.5 | 6.2 | 0.7 | 3.00 |
| F | 1 | 3 | target | 9.9 | 3.3 | 0.2 | 2.40 |
| F+B | 1 | 3 | target | 11.4 | 3.8 | 0.8 | 2.90 |
| F+J | 1 | 3 | target | 15.6 | 5.2 | 0.9 | 2.87 |
| F+J_oracle | 1 | 4 | target | 15.3 | 3.8 | 0.9 | 3.02 |

Per run: epochs trained, stop reason, training minutes, minutes per epoch (incl. probe), eval minutes, peak training VRAM (GB). Measured on the laptop GPU.
