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
