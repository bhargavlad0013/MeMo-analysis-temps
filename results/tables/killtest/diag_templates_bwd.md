| relation | query phrasing (B) | F | F+B | F+J | F+J_oracle |
| --- | --- | --- | --- | --- | --- |
| born_in | Q: Give every person whose city of birth is X. A: | 0 (100) | 64 (57) | 3 (53) | 3 (74) |
| born_in | Q: Who are all the people with X as their birth city? A: | 0 (100) | 3 (100) | 0 (83) | 0 (94) |
| headquartered_in | Q: Give every company whose head office is in X. A: | 10 (22) | 50 (50) | 0 (0) | 0 (20) |
| headquartered_in | Q: Which firms have their head office in X? A: | 0 (20) | 90 (0) | 0 (0) | 0 (0) |
| plays | Q: Give every person whose instrument is X. A: | 0 (100) | 33 (8) | 0 (33) | 0 (33) |
| plays | Q: Who are all the musicians that perform on X? A: | 0 (92) | 8 (35) | 0 (0) | 0 (33) |
| studied_at | Q: Give every person whose alma mater is X. A: | 0 (100) | 14 (33) | 0 (0) | 0 (0) |
| studied_at | Q: Who are all the graduates of X? A: | 0 (56) | 25 (31) | 0 (25) | 0 (0) |
| works_at | Q: Give every person whose employer is X. A: | 0 (100) | 29 (77) | 0 (50) | 0 (61) |
| works_at | Q: Who are all the people on the staff of X? A: | 0 (67) | 73 (10) | 0 (7) | 0 (17) |

Backward (exact-set) probe accuracy (%) per query-phrasing template, mean over seeds; in brackets, the share (%) of wrong answers naming an entity of the wrong type (e.g. a person for a university). Conditions without backward cards are near 0 by construction.
