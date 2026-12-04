| condition | seed | epochs | stop | train min | min/epoch | eval min | VRAM GB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F+J | 0 | 7 | target | 39.3 | 5.6 | 2.5 | 3.02 |
| F+B+J | 0 | 8 | target | 51.1 | 6.4 | 2.4 | 3.03 |
| F+J_oracle | 0 | 7 | target | 39.4 | 5.6 | 2.0 | 3.02 |

Per run: epochs trained, stop reason, training minutes, minutes per epoch (incl. probe), eval minutes, peak training VRAM (GB). Measured on the laptop GPU.
