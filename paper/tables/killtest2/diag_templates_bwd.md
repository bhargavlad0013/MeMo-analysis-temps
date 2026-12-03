| relation | query phrasing (B) | F | F+B | F+J | F+J_oracle |
| --- | --- | --- | --- | --- | --- |
| born_in | Q: Give every person whose city of birth is X. A: | 0 (100) | 86 (50) | 8 (6) | 6 (59) |
| born_in | Q: Who are all the people with X as their birth city? A: | 0 (100) | 25 (93) | 3 (6) | 3 (71) |
| headquartered_in | Q: Give every company whose head office is in X. A: | 0 (30) | 100 (0) | 0 (20) | 0 (30) |
| headquartered_in | Q: Which firms have their head office in X? A: | 0 (0) | 100 (0) | 0 (0) | 10 (22) |
| plays | Q: Give every person whose instrument is X. A: | 0 (100) | 92 (50) | 0 (0) | 0 (25) |
| plays | Q: Who are all the musicians that perform on X? A: | 0 (100) | 100 (0) | 0 (0) | 0 (0) |
| studied_at | Q: Give every person whose alma mater is X. A: | 0 (93) | 93 (0) | 0 (0) | 0 (0) |
| studied_at | Q: Who are all the graduates of X? A: | 0 (69) | 94 (0) | 0 (0) | 0 (0) |
| works_at | Q: Give every person whose employer is X. A: | 0 (100) | 25 (100) | 0 (11) | 0 (68) |
| works_at | Q: Who are all the people on the staff of X? A: | 0 (67) | 100 (0) | 10 (4) | 10 (0) |

Backward (exact-set) probe accuracy (%) per query-phrasing template, mean over seeds; in brackets, the share (%) of wrong answers naming an entity of the wrong type (e.g. a person for a university). Conditions without backward cards are near 0 by construction.
