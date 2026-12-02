#!/usr/bin/env bash
# Overnight queue (laptop GPU, one job at a time). Usage:
#   bash scripts/overnight.sh [TRAIN_DEADLINE=07:15] [EVAL_DEADLINE=09:00]
# Phase A: train killtest2 runs in priority order; a run starts only if its estimated duration fits before
#          TRAIN_DEADLINE. Phase B: evaluate killtest2 runs, then re-evaluate the killtest v1 checkpoints with the
#          current evaluation code (filter reasoner, dev-calibrated error model). Phase C: report, PDF, commit.
# Every job is timed into docs/experiment_timings.md.
set -u
cd "$(dirname "$0")/.."
source scripts/dev_env.sh
TRAIN_DEADLINE=$(date -d "${1:-07:15}" +%s)
EVAL_DEADLINE=$(date -d "${2:-09:00}" +%s)
LOG=results/logs/overnight_$(date +%Y%m%d_%H%M).log
TIMES=docs/experiment_timings.md
mkdir -p results/logs
IX="uv run --no-sync ixmem"

if [ ! -f "$TIMES" ]; then
  cat > "$TIMES" <<'EOF'
# Experiment timings

Wall-clock times of every job run on the laptop (NVIDIA GeForce RTX 2050, 4 GB), appended automatically by
`scripts/overnight.sh`. Use these to estimate future jobs. Per-epoch and per-run training details are in each
run's `train_summary.json` / `train_log.jsonl`, and in the report's timing table.

| date | job | start | end | minutes | status |
| --- | --- | --- | --- | --- | --- |
EOF
fi

timed() {  # timed <label> <command...>
  local label="$1"; shift
  local t0 t1 s0
  t0=$(date +%s); s0=$(date +%H:%M:%S)
  echo "[$(date +%H:%M:%S)] START $label" | tee -a "$LOG"
  "$@" >> "$LOG" 2>&1
  local rc=$?
  t1=$(date +%s)
  local mins
  mins=$(awk "BEGIN{printf \"%.1f\", ($t1-$t0)/60}")
  echo "| $(date +%Y-%m-%d) | $label | $s0 | $(date +%H:%M:%S) | $mins | $([ $rc -eq 0 ] && echo ok || echo "FAILED rc=$rc") |" >> "$TIMES"
  echo "[$(date +%H:%M:%S)] END $label ($mins min, rc=$rc)" | tee -a "$LOG"
  LAST_SECONDS=$((t1 - t0))
  return $rc
}

run_dir_of() {  # run_dir_of <exp yaml> <condition> <seed>
  uv run --no-sync python -c "from ixmem.config import load_exp_config; from ixmem.utils.runs import run_dir; \
print(run_dir(load_exp_config('$1'), '$2', $3))"
}

# ---------------------------------------------------------------- phase A: training
ORDER="F+B:0 F+J_oracle:0 F+J:0 F:0 F+B:1 F+J_oracle:1 F+J:1 F:1"
declare -A EST=([F]=30)   # minutes; other conditions use the longest observed run (default 110)
MAXOBS=110
TRAINED=()
for job in $ORDER; do
  cond="${job%%:*}"; seed="${job##*:}"
  rd=$(run_dir_of configs/exp/killtest2.yaml "$cond" "$seed")
  if [ -f "$rd/train_summary.json" ]; then TRAINED+=("$job"); continue; fi
  est=${EST[$cond]:-$MAXOBS}
  if [ $(( $(date +%s) + est * 60 )) -gt "$TRAIN_DEADLINE" ]; then
    echo "[$(date +%H:%M:%S)] SKIP train $job (est $est min would pass the train deadline)" | tee -a "$LOG"
    echo "| $(date +%Y-%m-%d) | train killtest2 $cond s$seed | - | - | - | skipped (deadline; est $est min) |" >> "$TIMES"
    continue
  fi
  if timed "train killtest2 $cond s$seed" $IX train -c configs/exp/killtest2.yaml --condition "$cond" --seed "$seed"; then
    TRAINED+=("$job")
    m=$(( (LAST_SECONDS + 59) / 60 ))
    EST[$cond]=$m
    [ "$cond" != "F" ] && [ $m -gt $MAXOBS ] && MAXOBS=$m
  fi
done

# ---------------------------------------------------------------- phase B: evaluation
for job in "${TRAINED[@]}"; do
  cond="${job%%:*}"; seed="${job##*:}"
  rd=$(run_dir_of configs/exp/killtest2.yaml "$cond" "$seed")
  [ -f "$rd/metrics.json" ] && [ -f "$rd/predictions_dev.jsonl" ] && continue
  if [ "$(date +%s)" -gt "$EVAL_DEADLINE" ]; then echo "SKIP eval $job (deadline)" | tee -a "$LOG"; continue; fi
  timed "eval killtest2 $cond s$seed" $IX eval -c configs/exp/killtest2.yaml --condition "$cond" --seed "$seed"
done
for job in F+B:0 F+J_oracle:0 F+J:0 F:0 F+B:1 F+J_oracle:1 F+J:1 F:1; do
  cond="${job%%:*}"; seed="${job##*:}"
  rd=$(run_dir_of configs/exp/killtest.yaml "$cond" "$seed")
  [ -f "$rd/predictions_dev.jsonl" ] && continue   # already re-evaluated with the current code
  if [ "$(date +%s)" -gt "$EVAL_DEADLINE" ]; then echo "SKIP re-eval $job (deadline)" | tee -a "$LOG"; continue; fi
  timed "re-eval killtest v1 $cond s$seed" $IX eval -c configs/exp/killtest.yaml --condition "$cond" --seed "$seed"
done

# ---------------------------------------------------------------- phase C: report, PDF, commit
timed "report" $IX report
timed "paper" $IX paper
timed "latex" $IX latex
git add -A >> "$LOG" 2>&1
git commit -q -m "Overnight queue $(date +%Y-%m-%d): kill test v2 runs, re-evaluation of v1, report

Automatic commit by scripts/overnight.sh; job timings in docs/experiment_timings.md.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" >> "$LOG" 2>&1
echo "[$(date +%H:%M:%S)] QUEUE DONE" | tee -a "$LOG"
