#!/usr/bin/env bash
# Read-only Claude reviews, one after the other, next to weekend_loop.sh (own clones in ~/side, no build, no browser, no GPU).
# Usage:  bash scripts/side_quests.sh "2026-12-26 20:00"        only some: ONLY="01 03" bash scripts/side_quests.sh ...
# Each task of docs/side/TASKS.md: pass 1 finds, pass 2 (fresh session) tries to disprove every finding. Finished tasks are skipped on a restart.
# Stop: Ctrl+C.   Env: MODEL, EFFORT, SIDE (folder)
set -u
SRC="$(cd "$(dirname "$0")/.." && pwd)"
SIDE="${SIDE:-$HOME/side}"; MODEL="${MODEL:-claude-opus-5-6}"; EFFORT="${EFFORT:-xhigh}"
DEADLINE_STR="${1:?deadline, e.g. \"2026-12-26 20:00\"}"; DEADLINE=$(date -d "$DEADLINE_STR" +%s) || exit 1
WEB="$SIDE/blender-wasm"; FORK="$SIDE/blender"; LOGS="$SIDE/logs"
unset WEEKEND_DEADLINE RUN_DEADLINE
export GIT_LFS_SKIP_SMUDGE=1
mkdir -p "$LOGS"
trap 'exit 130' INT TERM HUP
[ -d "$WEB/.git" ] || git clone -q "$(git -C "$SRC" remote get-url origin)" "$WEB" || { echo "!!! clone of blender-wasm failed"; exit 1; }
# The fork is a second worktree: shares the objects of the loop's clone (which is shallow / partial, a normal clone of it fails), own files + index.
HEADREF=$(git -C "$SRC/blender" rev-parse HEAD) || { echo "!!! $SRC/blender is not a git clone"; exit 1; }
if [ ! -e "$FORK/.git" ]; then
  echo "Writing the Blender source to $FORK (once, a few minutes)..."
  rm -rf "$FORK"; git -C "$SRC/blender" worktree prune
  git -C "$SRC/blender" worktree add -f --detach "$FORK" "$HEADREF" > "$LOGS/fork.log" 2>&1 || { echo "!!! worktree of the fork failed:"; tail -8 "$LOGS/fork.log"; exit 1; }
else
  git -C "$FORK" checkout -q --detach "$HEADREF" || echo "    (fork copy not updated, using the old one)"
fi
REF=$(sed -n 's/^BLENDER_REF *:= *//p' "$WEB/Makefile" | head -1)
if ! git -C "$FORK" rev-parse -q --verify v5.3.1 >/dev/null; then
  # our merge of the tag has it as 2nd parent; fetching with --depth would cut the history of the shared repo
  base=$(git -C "$FORK" log -1 --format=%P --grep="^Merge tag 'v5.3.1'" | cut -d' ' -f2)
  if [ -n "$base" ] && git -C "$FORK" cat-file -e "$base^{tree}" 2>/dev/null; then git -C "$FORK" tag v5.3.1 "$base"
  else git -C "$FORK" fetch -q --depth 1 https://github.com/blender/blender.git refs/tags/v5.3.1:refs/tags/v5.3.1; fi || echo "    (tag v5.3.1 missing: reviews use the git log instead)"
fi
echo "Fork copy: $(git -C "$FORK" log -1 --format='%h %s' | cut -c1-90)   (Makefile: ${REF:0:11})"
TOOLS=(Read Grep Glob Write Edit "Bash(git log *)" "Bash(git show *)" "Bash(git diff *)" "Bash(git grep *)" "Bash(git blame *)" "Bash(git -C ../blender log *)" "Bash(git -C ../blender show *)" "Bash(git -C ../blender diff *)" "Bash(git -C ../blender grep *)" "Bash(git -C ../blender blame *)" "Bash(rg *)" "Bash(grep *)" "Bash(ls *)" "Bash(wc *)" "Bash(head *)" "Bash(tail *)")

sync_web() { git -C "$WEB" fetch -q origin && git -C "$WEB" checkout -q -f -B master origin/master && git -C "$WEB" clean -qfd; }

run_claude() { # log, prompt, file that must change -> 0 ok, 1 failed, 2 deadline
  local log="$1" prompt="$2" out="$3" before start wait_s reset try
  before=$(md5sum "$out" 2>/dev/null)
  for try in 1 2 3 4 5 6 7 8 9 10 11 12; do
    (( $(date +%s) > DEADLINE - 600 )) && return 2
    start=$(date +%s)
    (cd "$WEB" && timeout "$(( DEADLINE - start ))" nice -n 10 claude -p "$prompt" --model "$MODEL" --effort "$EFFORT" --add-dir "$FORK" --allowedTools "${TOOLS[@]}" < /dev/null) > "$log" 2>&1
    if [ -s "$out" ] && [ "$(md5sum "$out")" != "$before" ]; then return 0; fi
    if grep -qiE 'Failed to authenticate|OAuth session expired|Invalid API key|Please run /login|not logged in' "$log"; then
      echo "!!! Claude neni prihlaseny: spust  claude , napis /login, pak tento skript znovu."; exit 1; fi
    if grep -qiE 'usage limit|limit reached|rate.?limit|resets' "$log"; then
      reset=$(grep -oE '\|[0-9]{10}' "$log" | tail -1 | tr -d '|'); wait_s=1800
      [[ -n "$reset" ]] && (( reset > $(date +%s) )) && wait_s=$(( reset - $(date +%s) + 120 ))
      echo "    limit -> waiting $((wait_s/60)) min"; sleep "$wait_s"; continue; fi
    (( try >= 2 )) && return 1
    sleep 60
  done; return 1
}

publish() { # file (relative), message
  local tmp; tmp=$(mktemp); cp "$WEB/$1" "$tmp"
  for _ in 1 2 3 4 5; do
    sync_web && cp "$tmp" "$WEB/$1" && git -C "$WEB" add -- "$1" && git -C "$WEB" commit -q -m "$2" && git -C "$WEB" push -q origin master && { rm -f "$tmp"; return 0; }
    sleep 10
  done
  echo "    !!! push failed, the report is kept in $tmp"; return 1
}

sync_web || { echo "!!! cannot update $WEB"; exit 1; }
[ -f "$WEB/docs/side/TASKS.md" ] || { echo "!!! docs/side/TASKS.md missing"; exit 1; }
mapfile -t TASKS < <(sed -nE 's/^## ([0-9]{2}) ([a-z0-9_]+):.*/\1 \2/p' "$WEB/docs/side/TASKS.md")
echo "Side quests until $DEADLINE_STR, model $MODEL, effort $EFFORT. Logs: $LOGS"
for t in "${TASKS[@]}"; do
  id="${t%% *}"; name="${t#* }"; rel="docs/side/${id}_$name.md"; f="$WEB/$rel"
  [ -n "${ONLY:-}" ] && [[ " $ONLY " != *" $id "* ]] && continue
  sync_web || true
  if ! [ -s "$f" ]; then
    echo "=== [$(date '+%F %T')] $id $name: review"
    run_claude "$LOGS/${id}_1.log" "Read docs/side/TASKS.md: follow the rules and do ONLY task $id ($name). Write the report to $rel. First line of the file: '# $id $name - UNVERIFIED'." "$f"; rc=$?
    [ $rc = 2 ] && break
    [ $rc = 0 ] || { echo "    failed, see $LOGS/${id}_1.log"; continue; }
    publish "$rel" "side quest $id $name: review (read only)" || continue
  fi
  if ! grep -q '^VERIFIED' "$f"; then
    echo "=== [$(date '+%F %T')] $id $name: second reader"
    run_claude "$LOGS/${id}_2.log" "You are the second reader of $rel (written by somebody else; rules in docs/side/TASKS.md, read only). For EVERY finding or claim open the cited code yourself and try to disprove it: is the path reachable, does a caller already handle it, is it already fixed or listed in docs/BACKLOG.md, does unmodified Blender do the same? Edit $rel in place: add a line 'Verdict: CONFIRMED IN CODE / WRONG / UNSURE - reason with file:line' to each finding, move WRONG ones to a short list at the end, sort the rest by how many users meet them. When finished replace the first line by '# $id $name' and put 'VERIFIED: <confirmed> confirmed, <wrong> wrong, <unsure> unsure' alone on line 2." "$f"; rc=$?
    [ $rc = 2 ] && break
    grep -q '^VERIFIED' "$f" || { echo "    second reader not finished, see $LOGS/${id}_2.log"; continue; }
    publish "$rel" "side quest $id $name: checked by a second reader"
  fi
  echo "    $id $name: $(sed -n 2p "$f")"
done
echo "[$(date '+%F %T')] Side quests finished. Reports: docs/side/"
