#!/bin/bash
# F9: import všech stdlib modulů + sqlite3/bz2 funkčně = desktop 5.3.0 (známé mezery vyjmenované). Q volitelně.
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
export Q OPS_ALL OPS_MAXS WSLENV="Q:OPS_ALL:OPS_MAXS${WSLENV:+:$WSLENV}"
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp "$ROOT/scripts/pystd_test.py" "$ROOT/scripts/ops_test.mjs" "$W/"; mkdir -p "$W/out"
cd "$W" && cmd.exe /c "set OPS_PY=pystd_test.py&& set CHROME=C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe&& set PW=playwright-core&& node ops_test.mjs" 2>&1 | tr -d '\r' | tee "$ROOT/out/win/pystd_result.txt"
# porovnání s desktopem 5.3.0; známé mezery webu (bez OpenSSL, liblzma, ctypes/libffi, subinterpretů, libuuid) — import musí rychle selhat, ne viset
R="$ROOT/out/win/pystd_result.txt"; KNOWN='^OPS pystd (_ctypes|ctypes|_hashlib|_ssl|ssl|_lzma|lzma|_uuid|_interpchannels|_interpqueues|_interpreters) '
grep -a "^OPS py" "$R" | grep -Ev "$KNOWN" | sort > /tmp/pystd_w.txt; grep -a "^OPS py" "$ROOT/scripts/pystd_desk.txt" | grep -Ev "$KNOWN" | sort > /tmp/pystd_d.txt
echo "ZNÁMÉ OMEZENÍ: $(grep -aE "$KNOWN" "$R" | grep -c ERR) modulů (ctypes, ssl, lzma, _uuid, subinterpreters) na webu chybí, desktop je má"
if grep -q OPS_DONE "$R" && [ -s /tmp/pystd_d.txt ] && diff /tmp/pystd_d.txt /tmp/pystd_w.txt; then echo "PASS pystd ($(wc -l < /tmp/pystd_w.txt) = desktop)"; else echo "FAIL pystd"; fi
