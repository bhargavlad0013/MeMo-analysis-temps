| hypothesis | quantities (from run metrics) | counter-criterion met? |
| --- | --- | --- |
| H1 | intersect: F+B/oracle 48.3 vs F+J_oracle/direct 38.2; intersect: F+B/oracle 48.3 vs F+J/direct 19.8; shared: F+B/oracle 54.2 vs F+J_oracle/direct 45.8; shared: F+B/oracle 54.2 vs F+J/direct 13.0 | no |
| H2 | chain2: abs(F - F+B) 5.2, max join gain over F+B (oracle) -0.5, direct F 5.5 vs joins 35.2/48.8; chain3: abs(F - F+B) 14.7, max join gain over F+B (oracle) -0.2, direct F 0.0 vs joins 42.0/65.3 | yes |
| H3 | F+B p_i (B) 1: 66.7, 2-3: 78.3, 4-7: 64.6, 8-15: 75.0, 16+: 78.6; Spearman 0.50 | yes |
| H4 | MAE over 28 cells 1.1 pts; cells > 10 pts: none | no |

Counter-criteria as pre-registered in docs/hypotheses.md; 'no' means the result that would count against the hypothesis did not occur. Accuracies in %, T = 4, mean over seeds.
