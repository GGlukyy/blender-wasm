#!/bin/bash
# Web shell in real WebKit. Needs once: PLAYWRIGHT_BROWSERS_PATH=…\p2win\pw-browsers node node_modules\playwright-core\cli.js install webkit
unset NODE_OPTIONS # sim mode: a Windows path, breaks node and vite in Linux; these tests do not use the sim
U=${WINUSER:-$(ls /mnt/c/Users | grep -v -i -E 'public|default|all users|desktop.ini' | head -1)}
W=/mnt/c/Users/$U/p2win; ROOT=$(cd "$(dirname "$0")/.." && pwd); P=$ROOT/out/pages_s1
[ -d "$W/pw-browsers" ] || { echo "SKIP wk_shell (no WebKit installed)"; exit 0; }
[ "$SKIP_BUILD" = 1 ] || (cd "$ROOT/demo" && RELEASE=1 PAGES=1 npx vite build --outDir "$P" --emptyOutDir >/dev/null)
node "$ROOT/scripts/pages_server.mjs" "$P" 4182 /blender-wasm/ >/dev/null 2>&1 & SRV=$!; sleep 1
export BASE=http://localhost:4182/blender-wasm/ LOG PLAYWRIGHT_BROWSERS_PATH="C:\\Users\\$U\\p2win\\pw-browsers" WSLENV="BASE:LOG:PLAYWRIGHT_BROWSERS_PATH"
cp "$ROOT/scripts/wk_shell_test.mjs" "$W/"; cd "$W" && cmd.exe /c "node wk_shell_test.mjs" 2>&1 | stdbuf -oL tr -d '\r' | tee "$ROOT/out/win/wk_shell_result.txt"; kill $SRV
grep -q "^PASS" "$ROOT/out/win/wk_shell_result.txt"
