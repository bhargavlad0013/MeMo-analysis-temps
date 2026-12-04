#!/usr/bin/env bash
# v3 overnight queue (SPEC_v3_TMLR.md §6). Usage: bash scripts/overnight_v3.sh 09:05 [configs/queue/v3.yaml]
# - jobs run on a frozen copy of src/ (.queue_snapshot/<ts>), so code edited during the night cannot change a
#   run half-way through the queue; report, paper and latex then run with the live code
# - a job starts only if its estimate ends before the deadline; every step is timed in docs/experiment_timings.md
set -u
cd "$(dirname "$0")/.."
UNTIL=${1:-09:05}
PLAN=${2:-configs/queue/v3.yaml}
TS=$(date +%Y%m%d_%H%M)
LOG=results/logs/overnight_v3_$TS.log
SNAP=.queue_snapshot/$TS
PY=.venv/Scripts/python.exe
mkdir -p results/logs "$SNAP"
cp -r src/ixmem "$SNAP/"
echo "[$(date +%H:%M:%S)] queue start, deadline $UNTIL, code snapshot $SNAP ($(git rev-parse --short HEAD))" | tee -a "$LOG"
PYTHONPATH="$SNAP" PYTHONIOENCODING=utf-8 $PY -m ixmem.cli queue --plan "$PLAN" --until "$UNTIL" >> "$LOG" 2>&1

timed() {  # timed <label> <cmd...>: run with live code and log a timing row
  local label=$1; shift
  local s=$(date +%s) sd=$(date +%H:%M:%S)
  echo "[$sd] START $label" | tee -a "$LOG"
  "$@" >> "$LOG" 2>&1; local rc=$?
  local e=$(date +%s)
  printf '| %s | %s | %s | %s | %.1f | %s |\n' "$(date +%Y-%m-%d)" "$label" "$sd" "$(date +%H:%M:%S)" \
    "$(awk "BEGIN{print ($e - $s) / 60}")" "$([ $rc = 0 ] && echo ok || echo "failed rc=$rc")" >> docs/experiment_timings.md
  echo "[$(date +%H:%M:%S)] END $label rc=$rc" | tee -a "$LOG"
}
timed "analyze-cost" $PY -m ixmem.cli analyze-cost
timed "report" $PY -m ixmem.cli report
timed "paper" $PY -m ixmem.cli paper
timed "latex" $PY -m ixmem.cli latex
git add -A >> "$LOG" 2>&1
git commit -q -m "Overnight v3 queue $(date +%Y-%m-%d): runs, report

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" >> "$LOG" 2>&1
echo "[$(date +%H:%M:%S)] NIGHT DONE" | tee -a "$LOG"
