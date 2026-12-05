# Experiment timings

Wall-clock times of every job run on the laptop (NVIDIA GeForce RTX 2050, 4 GB), appended automatically by
`scripts/overnight.sh`. Use these to estimate future jobs. Per-epoch and per-run training details are in each
run's `train_summary.json` / `train_log.jsonl`, and in the report's timing table.

| date | job | start | end | minutes | status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-03 | train killtest2 F+B s0 | 02:26:41 | 02:56:48 | 30.1 | ok |
| 2026-12-03 | train killtest2 F+J_oracle s0 | 02:56:49 | 03:42:34 | 45.8 | ok |
| 2026-12-03 | train killtest2 F+J s0 | 03:42:40 | 04:45:02 | 62.4 | ok |
| 2026-12-03 | train killtest2 F s0 | 04:45:03 | 04:58:36 | 13.6 | ok |
| 2026-12-03 | train killtest2 F+B s1 | 04:58:36 | 05:28:02 | 29.4 | ok |
| 2026-12-03 | train killtest2 F+J_oracle s1 | 05:28:02 | 06:07:51 | 39.8 | ok |
| 2026-12-03 | train killtest2 F+J s1 | 06:07:52 | 06:38:36 | 30.7 | ok |
| 2026-12-03 | train killtest2 F s1 | 06:38:36 | 06:45:48 | 7.2 | ok |
| 2026-12-03 | eval killtest2 F+B s0 | 06:45:49 | 06:48:23 | 2.5 | ok |
| 2026-12-03 | eval killtest2 F+J_oracle s0 | 06:48:23 | 06:50:42 | 2.3 | ok |
| 2026-12-03 | eval killtest2 F+J s0 | 06:50:43 | 06:53:35 | 2.9 | ok |
| 2026-12-03 | eval killtest2 F s0 | 06:53:35 | 06:53:59 | 0.4 | ok |
| 2026-12-03 | eval killtest2 F+B s1 | 06:54:00 | 06:56:09 | 2.1 | ok |
| 2026-12-03 | eval killtest2 F+J_oracle s1 | 06:56:09 | 06:58:14 | 2.1 | ok |
| 2026-12-03 | eval killtest2 F+J s1 | 06:58:15 | 07:00:04 | 1.8 | ok |
| 2026-12-03 | eval killtest2 F s1 | 07:00:04 | 07:00:29 | 0.4 | ok |
| 2026-12-03 | re-eval killtest v1 F+B s0 | 07:00:29 | 07:01:34 | 1.1 | ok |
| 2026-12-03 | re-eval killtest v1 F+J_oracle s0 | 07:01:35 | 07:02:36 | 1.0 | ok |
| 2026-12-03 | re-eval killtest v1 F+J s0 | 07:02:37 | 07:03:41 | 1.1 | ok |
| 2026-12-03 | re-eval killtest v1 F s0 | 07:03:41 | 07:04:07 | 0.4 | ok |
| 2026-12-03 | re-eval killtest v1 F+B s1 | 07:04:08 | 07:05:11 | 1.1 | ok |
| 2026-12-03 | re-eval killtest v1 F+J_oracle s1 | 07:05:12 | 07:06:17 | 1.1 | ok |
| 2026-12-03 | re-eval killtest v1 F+J s1 | 07:06:18 | 07:07:28 | 1.2 | ok |
| 2026-12-03 | re-eval killtest v1 F s1 | 07:07:28 | 07:07:53 | 0.4 | ok |
| 2026-12-03 | report | 07:07:53 | 07:07:57 | 0.1 | ok |
| 2026-12-03 | paper | 07:07:57 | 07:07:58 | 0.0 | ok |
| 2026-12-03 | latex | 07:07:58 | 07:08:09 | 0.2 | ok |
| 2026-12-04 | train A1a v3_eqF F s0 | 02:21:26 | 02:52:18 | 30.9 | ok |
| 2026-12-04 | eval A1a v3_eqF F s0 | 02:52:18 | 02:52:49 | 0.5 | ok |
| 2026-12-04 | train A1b v3_eqF F s1 | 02:52:49 | 03:18:39 | 25.8 | ok |
| 2026-12-04 | eval A1b v3_eqF F s1 | 03:18:39 | 03:19:09 | 0.5 | ok |
| 2026-12-04 | train A2 v3_m2 F+J_oracle s0 | 03:19:09 | 04:00:43 | 41.6 | ok |
| 2026-12-04 | eval A2 v3_m2 F+J_oracle s0 | 04:00:43 | 04:02:28 | 1.7 | ok |
| 2026-12-04 | train A3 v3_m2 F+J s0 | 04:02:28 | 04:35:42 | 33.2 | ok |
| 2026-12-04 | eval A3 v3_m2 F+J s0 | 04:35:42 | 04:37:12 | 1.5 | ok |
| 2026-12-04 | train A4 v3_m2 F+B+J s0 | 04:37:12 | 05:20:33 | 43.3 | ok |
| 2026-12-04 | eval A4 v3_m2 F+B+J s0 | 05:20:33 | 05:23:06 | 2.6 | ok |
| 2026-12-04 | train A5 v3_m4 F+J_oracle s0 | 05:23:06 | 06:02:38 | 39.5 | ok |
| 2026-12-04 | eval A5 v3_m4 F+J_oracle s0 | 06:02:38 | 06:04:42 | 2.1 | ok |
| 2026-12-04 | train A6 v3_m4 F+J s0 | 06:04:42 | 06:44:08 | 39.4 | ok |
| 2026-12-04 | eval A6 v3_m4 F+J s0 | 06:44:08 | 06:46:54 | 2.8 | ok |
| 2026-12-04 | train A7 v3_m4 F+B+J s0 | 06:46:54 | 07:38:12 | 51.3 | ok |
| 2026-12-04 | eval A7 v3_m4 F+B+J s0 | 07:38:12 | 07:40:41 | 2.5 | ok |
| 2026-12-04 | train A8a v3_m8 F+J s0 | 07:40:41 | 07:40:41 | 0.0 | skipped (est 100 min) |
| 2026-12-04 | train A8b v3_m8 F+J_oracle s0 | 07:40:41 | 07:40:41 | 0.0 | skipped (est 106 min) |
| 2026-12-04 | train A8c v3_m8 F+B+J s0 | 07:40:41 | 07:40:41 | 0.0 | skipped (est 100 min) |
| 2026-12-04 | train B3a killtest2 F s2 | 07:40:41 | 07:51:09 | 10.5 | ok |
| 2026-12-04 | eval B3a killtest2 F s2 | 07:51:09 | 07:51:34 | 0.4 | ok |
| 2026-12-04 | train B3b killtest2 F+B s2 | 07:51:34 | 08:30:09 | 38.6 | ok |
| 2026-12-04 | eval B3b killtest2 F+B s2 | 08:30:09 | 08:32:30 | 2.3 | ok |
| 2026-12-04 | train B3c killtest2 F+J s2 | 08:32:30 | 08:32:30 | 0.0 | skipped (est 45 min) |
| 2026-12-04 | train B3d killtest2 F+J_oracle s2 | 08:32:30 | 08:32:30 | 0.0 | skipped (est 48 min) |
| 2026-12-04 | train B4a v3_m2 F+J_oracle s1 | 08:32:30 | 08:32:30 | 0.0 | skipped (est 56 min) |
| 2026-12-04 | train B4b v3_m2 F+J s1 | 08:32:30 | 08:32:30 | 0.0 | skipped (est 53 min) |
| 2026-12-04 | train B4c v3_m2 F+B+J s1 | 08:32:30 | 08:32:30 | 0.0 | skipped (est 53 min) |
| 2026-12-04 | train B4d v3_m4 F+J_oracle s1 | 08:32:30 | 08:32:30 | 0.0 | skipped (est 73 min) |
| 2026-12-04 | train B4e v3_m4 F+J s1 | 08:32:30 | 08:32:30 | 0.0 | skipped (est 69 min) |
| 2026-12-04 | train B4f v3_m4 F+B+J s1 | 08:32:30 | 08:32:30 | 0.0 | skipped (est 69 min) |
| 2026-12-04 | train C1a v3_smoke_m1 F s0 | 08:32:30 | 08:33:46 | 1.3 | ok |
| 2026-12-04 | eval C1a v3_smoke_m1 F s0 | 08:33:46 | 08:33:59 | 0.2 | ok |
| 2026-12-04 | train C1b v3_smoke_m1 F+B s0 | 08:33:59 | 08:39:42 | 5.7 | ok |
| 2026-12-04 | eval C1b v3_smoke_m1 F+B s0 | 08:39:42 | 08:40:07 | 0.4 | ok |
| 2026-12-04 | train C1c v3_smoke_m1 F+J s0 | 08:40:07 | 08:46:15 | 6.1 | ok |
| 2026-12-04 | eval C1c v3_smoke_m1 F+J s0 | 08:46:15 | 08:46:53 | 0.6 | ok |
| 2026-12-04 | train C1d v3_smoke_m2 F+J s0 | 08:46:53 | 08:53:15 | 6.4 | ok |
| 2026-12-04 | eval C1d v3_smoke_m2 F+J s0 | 08:53:15 | 08:53:52 | 0.6 | ok |
| 2026-12-04 | train C1e v3_smoke_m4 F+J s0 | 08:53:52 | 08:53:58 | 0.1 | failed rc=1 |
| 2026-12-04 | train C1f v3_smoke_m8 F+J s0 | 08:53:58 | 08:54:04 | 0.1 | failed rc=1 |
| 2026-12-04 | analyze-cost | 08:54:05 | 08:54:21 | 0.3 | ok |
| 2026-12-04 | report | 08:54:21 | 08:54:30 | 0.2 | ok |
| 2026-12-04 | paper | 08:54:30 | 08:54:31 | 0.0 | ok |
| 2026-12-04 | latex | 08:54:32 | 08:54:46 | 0.2 | ok |
| 2026-12-04 | train B4b v3_m2 F+J s1 | 22:08:43 | 23:13:41 | 65.0 | ok |
| 2026-12-04 | eval B4b v3_m2 F+J s1 | 23:13:41 | 23:16:16 | 2.6 | ok |
| 2026-12-04 | train B4c v3_m2 F+B+J s1 | 23:16:16 | 23:48:05 | 31.8 | ok |
| 2026-12-04 | eval B4c v3_m2 F+B+J s1 | 23:48:05 | 23:50:34 | 2.5 | ok |
| 2026-12-04 | train B4e v3_m4 F+J s1 | 23:50:34 | 00:34:31 | 44.0 | ok |
| 2026-12-05 | eval B4e v3_m4 F+J s1 | 00:34:31 | 00:36:11 | 1.7 | ok |
| 2026-12-05 | train B4f v3_m4 F+B+J s1 | 00:36:11 | 01:24:25 | 48.2 | ok |
| 2026-12-05 | eval B4f v3_m4 F+B+J s1 | 01:24:25 | 01:26:41 | 2.3 | ok |
| 2026-12-05 | train B4a v3_m2 F+J_oracle s1 | 01:26:41 | 02:01:45 | 35.1 | ok |
| 2026-12-05 | eval B4a v3_m2 F+J_oracle s1 | 02:01:45 | 02:02:50 | 1.1 | ok |
| 2026-12-05 | train B4d v3_m4 F+J_oracle s1 | 02:02:50 | 02:41:15 | 38.4 | ok |
| 2026-12-05 | eval B4d v3_m4 F+J_oracle s1 | 02:41:15 | 02:42:57 | 1.7 | ok |
| 2026-12-05 | train A8a v3_m8 F+J s0 | 02:42:57 | 02:43:05 | 0.1 | failed rc=1 |
| 2026-12-05 | train A8c v3_m8 F+B+J s0 | 02:43:05 | 02:43:11 | 0.1 | failed rc=1 |
| 2026-12-05 | train A8b v3_m8 F+J_oracle s0 | 02:43:11 | 02:43:19 | 0.1 | failed rc=1 |
| 2026-12-05 | train B3c killtest2 F+J s2 | 02:43:19 | 03:11:34 | 28.3 | ok |
| 2026-12-05 | eval B3c killtest2 F+J s2 | 03:11:34 | 03:12:46 | 1.2 | ok |
| 2026-12-05 | train B3d killtest2 F+J_oracle s2 | 03:12:46 | 03:46:20 | 33.6 | ok |
| 2026-12-05 | eval B3d killtest2 F+J_oracle s2 | 03:46:20 | 03:47:49 | 1.5 | ok |
| 2026-12-05 | train B5a v3_m2 F+J s2 | 03:47:49 | 04:24:29 | 36.7 | ok |
| 2026-12-05 | eval B5a v3_m2 F+J s2 | 04:24:29 | 04:26:19 | 1.8 | ok |
| 2026-12-05 | train B5b v3_m2 F+B+J s2 | 04:26:19 | 05:02:12 | 35.9 | ok |
| 2026-12-05 | eval B5b v3_m2 F+B+J s2 | 05:02:12 | 05:04:25 | 2.2 | ok |
| 2026-12-05 | train B5c v3_m4 F+J s2 | 05:04:25 | 05:43:14 | 38.8 | ok |
| 2026-12-05 | eval B5c v3_m4 F+J s2 | 05:43:14 | 05:44:54 | 1.7 | ok |
| 2026-12-05 | train B5d v3_m4 F+B+J s2 | 05:44:54 | 06:28:59 | 44.1 | ok |
| 2026-12-05 | eval B5d v3_m4 F+B+J s2 | 06:28:59 | 06:31:26 | 2.5 | ok |
| 2026-12-05 | train B5e v3_m2 F+J_oracle s2 | 06:31:26 | 07:11:24 | 40.0 | ok |
| 2026-12-05 | eval B5e v3_m2 F+J_oracle s2 | 07:11:24 | 07:14:07 | 2.7 | ok |
| 2026-12-05 | train B5f v3_m4 F+J_oracle s2 | 07:14:07 | ~07:15 | — | interrupted |
| 2026-12-05 | paper (by hand) | 12:20:29 | 12:20:30 | — | ok |
| 2026-12-05 | latex (by hand) | 12:20:31 | 12:20:52 | — | ok |
| 2026-12-05 | analyze-cost, report (by hand) | 12:15:24 | 12:16:27 | 1.1 | ok |
| 2026-12-05 | train B5f v3_m4 F+J_oracle s2 | 12:35:45 | 13:14:04 | 38.3 | ok |
| 2026-12-05 | eval B5f v3_m4 F+J_oracle s2 | 13:14:04 | 13:15:31 | 1.4 | ok |
| 2026-12-05 | analyze-cost | 13:15:31 | 13:15:45 | 0.2 | ok |
| 2026-12-05 | report | 13:15:45 | 13:15:57 | 0.2 | ok |
| 2026-12-05 | paper | 13:15:57 | 13:15:58 | 0.0 | ok |
| 2026-12-05 | latex | 13:15:58 | 13:16:11 | 0.2 | ok |
