#!/bin/bash
# Vybrané testy z regress_all.sh (stejné řádky, stejná funkce run). Použití: REGRESS_LOG=out/x.log scripts/regress_pick.sh parity tour interactive …
# Pro případ, kdy celá sada nestihne doběhnout (např. PC po změně buildu na konci běhu).
cd "$(dirname "$0")/.."
eval "$(sed -n 1,9p scripts/regress_all.sh | grep -v '^cd ')"
for n in "$@"; do
  line=$(grep -E "^(TAILN=[0-9]+ |RUN_TIMEOUT=[0-9]+ )*run $n " scripts/regress_all.sh | head -1)
  if [ -z "$line" ]; then echo "=== $n: není v regress_all.sh" | tee -a $L; continue; fi
  eval "$line"
done
echo "=== hotovo" | tee -a $L
