#!/bin/bash
# Regress sections in a chosen order, both modes: scripts/regress_queue.sh <queue file> <name>
# Queue file: one "pc <section>" / "sim <section>" per line (sections = `run <section> …` lines of regress_all.sh), taken from the top while it runs,
# "sh <command>" = any other command between two sections (output: out/queue_sh.log). Lines can be moved, added or deleted meanwhile. Logs: out/regress_{pc,sim}_<name>.log; out/.queue_stop ends it after the current section.
# regress_queue.sh --list [pc|sim] = all sections in the order of regress_all.sh.
cd "$(dirname "$0")/.."; ROOT=$PWD; A=scripts/regress_all.sh
expand() { python3 - "$A" "$@" <<'PY'
import re, sys
D = 0; want = sys.argv[2:]
for l in open(sys.argv[1]):
    if l.startswith('#') or 'run()' in l: continue
    m = re.search(r'for v in ([^;]+); do (run .*?); done', l)
    items = [m[2].replace('"vc_$v"', 'vc_' + v if 'vc_$v' in m[2] else v).replace('run $v ', 'run %s ' % v).replace('${v}', v).replace('$v', v) for v in m[1].split()] if m else [l.strip()]
    pc = '[ -z "$SIM_Q" ]' in l
    for x in items:
        x = re.sub(r'^(\[[^\]]*\] (&&|\|\|) )+', '', x)
        if x.startswith('export DESKTOP=0; '): D = 1; x = x.split('; ', 1)[1]
        n = re.match(r'(?:[A-Z0-9_]+=\S+ )*run (\S+) ', x)
        if not n: continue
        if want[0] == '--list': print(n[1] + (' pconly' if pc else ''))
        elif n[1] == want[0]: print(('export DESKTOP=0; ' if D else '') + x); sys.exit()
PY
}
if [ "$1" = --list ]; then expand --list; exit; fi
Q=$1; NAME=$2; rm -f out/.queue_stop
W=/mnt/c/Users/$(ls /mnt/c/Users | grep -v -i -E "public|default|all users|desktop.ini" | head -1)/p2win; cp scripts/sim_hook.mjs "$W/"
while [ ! -e out/.queue_stop ]; do
  line=$(grep -m1 -E "^(pc|sim|sh) " "$Q") || break
  sed -i "0,/^${line//\//\\/}\$/{/^${line//\//\\/}\$/d}" "$Q"
  [ "${line%% *}" = sh ] && { bash -c "${line#sh }" > out/queue_sh.log 2>&1; echo "$(date +%H:%M) sh rc $?: $line" >> out/queue_$NAME.log; continue; }
  set -- $line; T0=$(date +%s); LOG=out/regress_$1_$NAME.log; cmd=$(expand "$2")
  [ -z "$cmd" ] && { echo "=== $2: not in regress_all.sh" >> $LOG; continue; }
  T=$(mktemp)
  ( export IN_REGRESS=1 L=$T; eval "$(sed -n 5,9p $A | grep -v '^L=\|^cd ')"
    [ "$1" = sim ] && export SIM_Q="${SIMQ:-cycles=0&webkit_sim=1&ipad=1}" NODE_OPTIONS="--import=file:///C:/Users/$(basename "$(dirname "$W")")/p2win/sim_hook.mjs" WSLENV="SIM_Q:NODE_OPTIONS${WSLENV:+:$WSLENV}"
    eval "$cmd" ) > /dev/null 2>&1
  cat "$T" >> $LOG; rm -f "$T"; echo "$(date +%H:%M) $1 $2 $(($(date +%s) - T0))s" >> out/queue_$NAME.log
done
echo "$(date +%H:%M) END" >> out/queue_$NAME.log
