#!/usr/bin/env bash
# Runs Claude Code unattended until a deadline. Each run = fresh session reading docs/WEEKEND.md.
# Usage:  bash scripts/weekend_loop.sh "2026-10-19 08:00"     (deadline, local time)
# Stop:   Ctrl+C (twice)
# Effort (optional): EFFORT=high (passed as --effort; levels per `claude --help`)
# Model schedule (optional): MODEL_SCHEDULE="2026-12-08 12:00=sonnet;2026-12-08 17:40=opus" MODEL=opus
#   the latest passed entry wins (else $MODEL); each run's deadline is cut at the next switch,
#   so a session ends (with cleanup) before the model changes.
# Quiet (optional): QUIET=1 -> CPU boost off (Windows max processor state 99 %, previous value restored at the end) + ninja -j6.
#   PC stayed at 99 % after a crash?  bash scripts/quiet_cpu.sh off
set -u
cd "$(dirname "$0")/.."
bash scripts/quiet_cpu.sh off   # leftover of a killed quiet run
if [ "${QUIET:-0}" = 1 ]; then
  export QUIET=1 NJ="${NJ:-6}" NPROC="${NPROC:-6}"
  trap 'bash scripts/quiet_cpu.sh off' EXIT
  trap 'exit 130' INT TERM HUP
  bash scripts/quiet_cpu.sh on
fi
DEADLINE_STR="${1:-$(date -d 'next monday 08:00' '+%F %T')}"
export WEEKEND_DEADLINE=$(date -d "$DEADLINE_STR" +%s)
mkdir -p out/weekend
rm -f out/.idle_stop
echo "Weekend loop until $DEADLINE_STR. Logs: out/weekend/"
i=0
while (( $(date +%s) < WEEKEND_DEADLINE - 600 )); do
  i=$((i+1)); log="out/weekend/run_$(date +%m%d_%H%M)_$i.log"; rm -f out/.stop_blocks
  echo "=== [$(date '+%F %T')] run $i → $log"
  git pull -q --rebase || true
  start=$(date +%s); now=$start; model="${MODEL:-sonnet}"; run_end=$WEEKEND_DEADLINE
  IFS=';' read -ra _sched <<< "${MODEL_SCHEDULE:-}"
  for e in "${_sched[@]}"; do [ -z "$e" ] && continue; t=$(date -d "${e%%=*}" +%s)
    if (( t <= now )); then model="${e#*=}"; elif (( t < run_end )); then run_end=$t; fi; done
  run_end_str=$(date -d "@$run_end" '+%F %H:%M')
  export RUN_DEADLINE=$run_end
  echo "    model=$model effort=${EFFORT:-default}, this run must end by $run_end_str"
  claude -p "Read docs/WEEKEND.md and follow it. Today is $(date '+%A %F %H:%M'). Deadline for THIS run: $run_end_str (finish, cleanup, STATUS, push before it). Overall loop deadline: $DEADLINE_STR." \
    --model "$model" ${EFFORT:+--effort "$EFFORT"} --dangerously-skip-permissions > "$log" 2>&1
  rc=$?; dur=$(( $(date +%s) - start ))
  if [ -f out/.idle_stop ]; then echo "Claude hlásí: nic dalšího k práci bez tebe (out/.idle_stop). Konec smyčky."; cat out/.idle_stop; break; fi
  tail -3 "$log" | sed 's/^/    /'
  if grep -qiE 'Failed to authenticate|OAuth session expired|Invalid API key|Please run /login|not logged in' "$log"; then
    echo "!!! Claude neni prihlaseny. Spust v tomto terminalu:  claude  → napis /login → prihlas se → /exit. Pak loop spust znovu. Konec smycky."; break; fi
  if (( dur < 180 )) && [ "$model" != "opus" ] && grep -qiE "issue with the selected model|model.*(not found|not exist|may not exist|not available)|unknown model|invalid model" "$log"; then
    echo "!!! Model $model tahle verze Claude Code nezna -> pokracuji s aliasem opus (zkus: claude update)."
    MODEL=opus; MODEL_SCHEDULE=""; sleep 5; continue; fi
  if grep -qiE 'usage limit|limit reached|rate.?limit|resets' "$log" || (( dur < 180 )); then
    reset=$(grep -oE '\|[0-9]{10}' "$log" | tail -1 | tr -d '|')
    if [[ -n "$reset" ]] && (( reset > $(date +%s) )); then wait_s=$(( reset - $(date +%s) + 120 ));
    else wait_s=1800; fi
    echo "    limit/short run (rc=$rc, ${dur}s) → waiting $((wait_s/60)) min"
    sleep "$wait_s"
  else
    sleep 60
  fi
done
echo "Deadline reached. See docs/STATUS.md."
