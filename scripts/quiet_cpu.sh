#!/usr/bin/env bash
# Quiet nights: on = Windows "maximum processor state" 99 % (AC) -> no CPU boost, less heat and fan noise. off = previous value back.
# Previous value is kept in out/.quiet_prev, so a killed run can be undone later. Failure never stops the loop.
cd "$(dirname "$0")/.."; F=out/.quiet_prev; mkdir -p out
PC="${POWERCFG:-powercfg.exe}"
set_ac() { "$PC" /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX "$1" >/dev/null 2>&1 && "$PC" /setactive SCHEME_CURRENT >/dev/null 2>&1; }
get_ac() { "$PC" /query SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 2>/dev/null | tr -d '\r' | grep -oE '0x[0-9a-fA-F]{8}' | tail -2 | head -1; }
case "${1:-}" in
  on)
    v=$(get_ac); [ -z "$v" ] && { echo "QUIET: powercfg value not readable, CPU left as it is."; exit 0; }
    [ -f "$F" ] || echo $((v)) > "$F"
    if set_ac 99 && [ $(( $(get_ac) )) = 99 ]; then echo "QUIET: CPU boost off (was $(cat "$F") %)."; else echo "QUIET: powercfg failed, CPU left as it is."; rm -f "$F"; fi ;;
  off)
    [ -f "$F" ] || exit 0
    if set_ac "$(cat "$F")"; then echo "QUIET: CPU back to $(cat "$F") %."; rm -f "$F"; else echo "QUIET: restore failed, run: powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX $(cat "$F")"; fi ;;
  *) echo "usage: $0 on|off"; exit 1 ;;
esac
