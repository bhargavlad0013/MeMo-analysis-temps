| relation | query phrasing (B) | F+J | F+B+J | F+J_oracle |
| --- | --- | --- | --- | --- |
| born_in | Q: Give every person whose city of birth is X. A: | 17 (33) | 44 (64) | 17 (24) |
| born_in | Q: Who are all the people with X as their birth city? A: | 17 (44) | 48 (57) | 15 (66) |
| headquartered_in | Q: Give every company whose head office is in X. A: | 0 (93) | 100 (0) | 0 (27) |
| headquartered_in | Q: Which firms have their head office in X? A: | 0 (73) | 100 (0) | 0 (20) |
| plays | Q: Give every person whose instrument is X. A: | 0 (17) | 83 (17) | 0 (28) |
| plays | Q: Who are all the musicians that perform on X? A: | 0 (6) | 89 (0) | 0 (0) |
| studied_at | Q: Give every person whose alma mater is X. A: | 0 (0) | 81 (0) | 0 (0) |
| studied_at | Q: Who are all the graduates of X? A: | 0 (0) | 96 (0) | 0 (0) |
| works_at | Q: Give every person whose employer is X. A: | 5 (12) | 93 (0) | 2 (31) |
| works_at | Q: Who are all the people on the staff of X? A: | 18 (0) | 96 (0) | 20 (0) |

Backward (exact-set) probe accuracy (%) per query-phrasing template, mean over seeds; in brackets, the share (%) of wrong answers naming an entity of the wrong type (e.g. a person for a university). Conditions without backward cards are near 0 by construction.
