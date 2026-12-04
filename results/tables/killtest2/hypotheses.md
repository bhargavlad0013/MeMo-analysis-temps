| hypothesis | quantities (from run metrics) | counter-criterion met? |
| --- | --- | --- |
| H1 | intersect: F+B/oracle 46.3 vs F+J_oracle/direct 38.2; intersect: F+B/oracle 46.3 vs F+J/direct 19.8; shared: F+B/oracle 68.7 vs F+J_oracle/direct 45.8; shared: F+B/oracle 68.7 vs F+J/direct 13.0 | no |
| H2 | chain2: abs(F - F+B) 8.0, max join gain over F+B (oracle) -0.1, direct F 6.0 vs joins 35.2/48.8; chain3: abs(F - F+B) 16.0, max join gain over F+B (oracle) 2.9, direct F 0.0 vs joins 42.0/65.3 | yes |
| H3 | F+B p_i (B) 1: 59.3, 2-3: 73.9, 4-7: 62.5, 8-15: 72.9, 16+: 76.2; Spearman 0.70 | yes |
| H4 | MAE over 28 cells 1.1 pts; cells > 10 pts: none | no |

Counter-criteria as pre-registered in docs/hypotheses.md; 'no' means the result that would count against the hypothesis did not occur. Accuracies in %, T = 4, mean over seeds.
