| hypothesis | quantities (from run metrics) | counter-criterion met? |
| --- | --- | --- |
| H1 | intersect: F+B/oracle 12.2 vs F+J_oracle/direct 6.2; intersect: F+B/oracle 12.2 vs F+J/direct 3.8; shared: F+B/oracle 16.8 vs F+J_oracle/direct 2.0; shared: F+B/oracle 16.8 vs F+J/direct 0.5 | no |
| H2 | chain2: abs(F - F+B) 3.2, max join gain over F+B (oracle) 0.5, direct F 3.0 vs joins 21.0/28.7; chain3: abs(F - F+B) 1.7, max join gain over F+B (oracle) 3.5, direct F 0.0 vs joins 20.2/34.2 | no |
| H3 | F+B p_i (B) 1: 66.7, 2-3: 60.9, 4-7: 39.6, 8-15: 18.8, 16+: 4.8; Spearman -1.00 | no |
| H4 | MAE over 28 cells 2.4 pts; cells > 10 pts: F+B/compare 12.1, F+J/compare 10.5 | no |

Counter-criteria as pre-registered in docs/hypotheses.md; 'no' means the result that would count against the hypothesis did not occur. Accuracies in %, T = 4, mean over seeds.
