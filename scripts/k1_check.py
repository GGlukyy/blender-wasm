# K1 regression check: web inventory + GN smoke vs desktop 5.3.0 baselines (scripts/k1/). Known differences per build in
# scripts/k1/known_{pc,lean}.txt ("category<TAB>item"). New difference → FAIL (something went missing / behaves differently).
import json, sys, subprocess, os
here = os.path.dirname(os.path.abspath(__file__))
inv, gn = (json.load(open(f)) for f in sys.argv[1:3])
D = json.load(open(os.path.join(here, 'k1', 'desktop.json')))
G = json.load(open(os.path.join(here, 'k1', 'gn_desktop.json')))
build = 'pc' if inv['build_options'].get('cycles') else 'lean'
known = set(l.rstrip('\n') for l in open(os.path.join(here, 'k1', 'known_%s.txt' % build)))
out = subprocess.run([sys.executable, os.path.join(here, 'k1_diff.py'), os.path.join(here, 'k1', 'desktop.json'), sys.argv[1], sys.argv[1]],
                     capture_output=True, text=True).stdout.splitlines()
new = [l for l in out if not l.startswith('addons') and '\t'.join(l.split('\t')[:2]) not in known]
GN_KNOWN = {'GeometryNodeRaycast'}  # ray starting ON the surface (t≈0 self-hit) differs; desktop itself inconsistent there (k1_rc.py)
gdiff = []
for k in sorted(set(G) | set(gn)):
    a, b = G.get(k), gn.get(k)
    if a == b or k in GN_KNOWN:
        continue
    if a and b and set(a) == set(b) and all(a[x] == b[x] for x in a if x != 'a') and isinstance(a.get('a'), float) and isinstance(b.get('a'), float) \
            and abs(a['a'] - b['a']) <= max(0.02, 1e-4 * abs(a['a'])):
        continue
    gdiff.append('%s desktop=%s web=%s' % (k, a, b))
for l in new: print('NEW_MISSING ' + l)
for l in gdiff: print('GN_DIFF ' + l)
print('%s k1 build=%s inventory_new=%d gn_nodes=%d gn_diff=%d' % ('PASS' if not new and not gdiff else 'FAIL', build, len(new), len(gn), len(gdiff)))
