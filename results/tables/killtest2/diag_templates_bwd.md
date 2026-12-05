| relation | query phrasing (B) | F | F+B | F+J | F+J_oracle |
| --- | --- | --- | --- | --- | --- |
| born_in | Q: Give every person whose city of birth is X. A: | 0 (100) | 65 (67) | 6 (37) | 4 (66) |
| born_in | Q: Who are all the people with X as their birth city? A: | 0 (98) | 17 (95) | 2 (37) | 2 (80) |
| headquartered_in | Q: Give every company whose head office is in X. A: | 0 (27) | 100 (0) | 0 (13) | 0 (47) |
| headquartered_in | Q: Which firms have their head office in X? A: | 0 (13) | 100 (0) | 0 (20) | 7 (48) |
| plays | Q: Give every person whose instrument is X. A: | 0 (100) | 94 (33) | 0 (22) | 0 (17) |
| plays | Q: Who are all the musicians that perform on X? A: | 0 (100) | 100 (0) | 0 (0) | 0 (0) |
| studied_at | Q: Give every person whose alma mater is X. A: | 0 (95) | 76 (8) | 0 (0) | 0 (0) |
| studied_at | Q: Who are all the graduates of X? A: | 0 (54) | 96 (0) | 0 (0) | 0 (0) |
| works_at | Q: Give every person whose employer is X. A: | 0 (100) | 43 (78) | 0 (38) | 2 (48) |
| works_at | Q: Who are all the people on the staff of X? A: | 0 (51) | 100 (0) | 7 (5) | 7 (0) |

Backward (exact-set) probe accuracy (%) per query-phrasing template, mean over seeds; in brackets, the share (%) of wrong answers naming an entity of the wrong type (e.g. a person for a university). Conditions without backward cards are near 0 by construction.
