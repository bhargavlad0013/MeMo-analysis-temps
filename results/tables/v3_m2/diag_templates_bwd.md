| relation | query phrasing (B) | F+J | F+B+J | F+J_oracle |
| --- | --- | --- | --- | --- |
| born_in | Q: Give every person whose city of birth is X. A: | 0 (100) | 6 (100) | 6 (76) |
| born_in | Q: Who are all the people with X as their birth city? A: | 11 (19) | 17 (100) | 0 (94) |
| headquartered_in | Q: Give every company whose head office is in X. A: | 0 (100) | 100 (0) | 0 (40) |
| headquartered_in | Q: Which firms have their head office in X? A: | 0 (80) | 100 (0) | 0 (60) |
| plays | Q: Give every person whose instrument is X. A: | 0 (83) | 67 (100) | 0 (0) |
| plays | Q: Who are all the musicians that perform on X? A: | 0 (0) | 100 (0) | 0 (0) |
| studied_at | Q: Give every person whose alma mater is X. A: | 0 (29) | 86 (0) | 0 (0) |
| studied_at | Q: Who are all the graduates of X? A: | 0 (0) | 100 (0) | 0 (0) |
| works_at | Q: Give every person whose employer is X. A: | 0 (14) | 50 (100) | 0 (50) |
| works_at | Q: Who are all the people on the staff of X? A: | 7 (0) | 100 (0) | 0 (0) |

Backward (exact-set) probe accuracy (%) per query-phrasing template, mean over seeds; in brackets, the share (%) of wrong answers naming an entity of the wrong type (e.g. a person for a university). Conditions without backward cards are near 0 by construction.
