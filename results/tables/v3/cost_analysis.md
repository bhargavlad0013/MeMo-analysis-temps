| world | persons | facts | index dB | uniform joins 50% | 90% | 100% | oracle joins |
| --- | --- | --- | --- | --- | --- | --- | --- |
| smoke | 30 | 193 | 5,215 | 1.6 dB | 3.0 dB | 3.3 dB | 0.8 dB |
| tiny | 300 | 1,900 | 45,815 | 2.6 dB | 4.7 dB | 5.2 dB | 1.9 dB |
| small | 1,500 | 9,500 | 226,899 | 4.3 dB | 7.8 dB | 8.6 dB | 0.9 dB |

Tokens per epoch. dB = tokens of all backward cards (the index's extra cost over forward cards). Join columns: tokens needed, in multiples of dB (= the budget multiplier m), for uniform joins to cover 50/90/100% of all join-able compositions (expected, random order; pool cost estimated from a per-kind sample) and for oracle joins to cover every test composition (exact).
