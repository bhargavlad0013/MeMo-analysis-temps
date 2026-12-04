| hypothesis | quantities (from run metrics) | counter-criterion met? |
| --- | --- | --- |
| H2 | chain2: abs(F - F+B) 0.0, max join gain over F+B (oracle) 0.0, direct F 25.0 vs joins 55.0; chain3: abs(F - F+B) 0.0, max join gain over F+B (oracle) 0.0, direct F 0.0 vs joins 80.0 | no |
| H3 | F+B p_i (B) 1: 100.0, 2-3: 66.7, 4-7: 80.0, 8-15: 83.3, 16+: 100.0; Spearman 0.21 | yes |
| H4 | MAE over 21 cells 2.5 pts; cells > 10 pts: F+B/intersect 22.5 | no |

Counter-criteria as pre-registered in docs/hypotheses.md; 'no' means the result that would count against the hypothesis did not occur. Accuracies in %, T = 4, mean over seeds.
