# K1: diff desktop vs web inventories. python3 k1_diff.py out/k1_desktop.json out/k1_pc.json out/k1_lean.json
import json, sys
D, P, L = (json.load(open(f)) for f in sys.argv[1:4])
for k in sorted(D):
    if k == 'version':
        continue
    dv, pv, lv = D[k], P.get(k), L.get(k)
    if isinstance(dv, dict):
        keys = sorted(set(dv) | set(pv or {}) | set(lv or {}))
        rows = [(x, dv.get(x), (pv or {}).get(x), (lv or {}).get(x)) for x in keys]
        rows = [r for r in rows if not (r[1] == r[2] == r[3])]
        for x, a, b, c in rows:
            print(f"{k}\t{x}\tdesktop={a}\tpc={b}\tlean={c}")
    else:
        ds, ps, ls = set(dv), set(pv or []), set(lv or [])
        for x in sorted(ds - ps):
            print(f"{k}\t{x}\tdesktop=yes\tpc=NO\tlean={'yes' if x in ls else 'NO'}")
        for x in sorted((ds & ps) - ls):
            print(f"{k}\t{x}\tdesktop=yes\tpc=yes\tlean=NO")
        for x in sorted((ps | ls) - ds):
            print(f"{k}\t{x}\tdesktop=NO\tpc={'yes' if x in ps else 'NO'}\tlean={'yes' if x in ls else 'NO'}\t(web-only)")
