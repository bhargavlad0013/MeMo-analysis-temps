| relation | query phrasing (B) | F+J | F+B+J | F+J_oracle |
| --- | --- | --- | --- | --- |
| born_in | Q: Give every person whose city of birth is X. A: | 2 (69) | 43 (64) | 4 (71) |
| born_in | Q: Who are all the people with X as their birth city? A: | 7 (36) | 39 (67) | 0 (96) |
| headquartered_in | Q: Give every company whose head office is in X. A: | 0 (40) | 100 (0) | 0 (73) |
| headquartered_in | Q: Which firms have their head office in X? A: | 0 (33) | 100 (0) | 0 (73) |
| plays | Q: Give every person whose instrument is X. A: | 0 (61) | 83 (33) | 0 (28) |
| plays | Q: Who are all the musicians that perform on X? A: | 0 (11) | 100 (0) | 0 (11) |
| studied_at | Q: Give every person whose alma mater is X. A: | 0 (10) | 81 (0) | 0 (14) |
| studied_at | Q: Who are all the graduates of X? A: | 0 (0) | 96 (33) | 0 (0) |
| works_at | Q: Give every person whose employer is X. A: | 2 (22) | 74 (33) | 0 (60) |
| works_at | Q: Who are all the people on the staff of X? A: | 4 (0) | 98 (33) | 11 (3) |

Backward (exact-set) probe accuracy (%) per query-phrasing template, mean over seeds; in brackets, the share (%) of wrong answers naming an entity of the wrong type (e.g. a person for a university). Conditions without backward cards are near 0 by construction.
