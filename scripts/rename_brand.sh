#!/bin/bash
# L1/L4/L5 (prepared 12. 12., NOT run): rename the web shell once Lukáš picks the name. One commit after running it.
# Usage: scripts/rename_brand.sh "Polyslate" ["Polyslate"]   (2nd arg = short_name for the home screen, default = name)
#        ICON=1 also installs the own icon from docs/launch/brand/ (favicon.svg, apple-touch-icon.png) instead of the Blender logo.
# Changes: main.js BRAND + Help ▸ About text, index.html title/app title/og/twitter/splash default, app.webmanifest name/short_name,
# vite release og:site_name, README title. Not touched: Pages repo name, itch page, Blender's own UI ("Blender" stays the engine).
set -euo pipefail
case "${1:-}${2:-}" in *['&<>"\']*) echo "name must not contain & < > \" or backslash (HTML/Python strings)"; exit 1;; esac
NAME="${1:?name}"; SHORT="${2:-$1}"; ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"
esc() { printf '%s' "$1" | sed -e 's/[\/&|]/\\&/g'; }
N=$(esc "$NAME"); S=$(esc "$SHORT")
sed -i "s|^const BRAND = \"[^\"]*\";|const BRAND = \"$N\";|" demo/src/main.js
sed -i "s|(\"About Blender Web (unofficial)\",|(\"About $N\",|" demo/src/main.js
sed -i -e "s|<title>[^<]*</title>|<title>$N — real Blender in your browser (unofficial)</title>|" \
  -e "s|<meta name=\"apple-mobile-web-app-title\" content=\"[^\"]*\" />|<meta name=\"apple-mobile-web-app-title\" content=\"$S\" />|" \
  -e "s|<meta property=\"og:title\" content=\"[^\"]*\" />|<meta property=\"og:title\" content=\"$N\" />|" \
  -e "s|<meta name=\"twitter:title\" content=\"[^\"]*\" />|<meta name=\"twitter:title\" content=\"$N\" />|" \
  -e "s|<span class=\"sp-name\" data-brand>[^<]*</span>|<span class=\"sp-name\" data-brand>$N</span>|" demo/index.html
sed -i -e "s|\"name\": \"[^\"]*\"|\"name\": \"$N\"|" -e "s|\"short_name\": \"[^\"]*\"|\"short_name\": \"$S\"|" demo/public/app.webmanifest
sed -i "s|content=\"Blender in the Browser (unofficial)\"|content=\"$N\"|" demo/vite.config.js
sed -i "1s|.*|# $N — unofficial web port of Blender|" README.md
if [ "${ICON:-0}" = 1 ]; then
  cp docs/launch/brand/icon.svg demo/public/favicon.svg; cp docs/launch/brand/apple-touch-icon.png demo/public/apple-touch-icon.png
fi
echo "renamed to '$NAME' (short '$SHORT'); check: git diff --stat; then l6_splash_win.sh + pages_win.sh"
git diff --stat
