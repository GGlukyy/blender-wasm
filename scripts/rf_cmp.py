# rf_cmp.py <reference> <other> <ignore regex> [lines shown]: two rf_dump.py texts. Same = same text, or the same numbers up to rounding
# (computed matrices differ in the last bits between x86 and wasm). Groups the differences by ID + property; exit 1 when there are any.
import sys, re
A, B, ig, show = sys.argv[1], sys.argv[2], re.compile(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 12
NUM = re.compile(r'-?\d+\.?\d*(?:e[-+]?\d+)?')
def load(p):
    d = {}
    for l in open(p, encoding='utf8', errors='replace'):
        k, s, v = l.rstrip('\n').partition(' = ')
        if s and not ig.search(k): d[k] = v
        elif d and not s: d[k0] += '\n' + k
        k0 = k if k in d else (locals().get('k0'))
    return d
def close(x, y):
    if x.split(' ', 1)[0] == y.split(' ', 1)[0] and re.match(r'[0-9a-f]{32} n\d+ sum', x): return True
    if re.match(r'[0-9a-f]{32}', x) or NUM.sub('#', x) != NUM.sub('#', y): return False
    for a, b in zip(NUM.findall(x), NUM.findall(y)):
        a, b = float(a), float(b)
        if abs(a - b) > (0 if a == int(a) and b == int(b) and abs(a) < 1e9 and '.' not in x else 2e-3 * max(1, abs(a), abs(b))): return False
    return True
a, b = load(A), load(B); bad = []; near = 0
for k in a.keys() | b.keys():
    x, y = a.get(k), b.get(k)
    if x == y: continue
    if x is not None and y is not None and close(x, y): near += 1; continue
    # frames get their place, reroutes their size when the node editor draws them (the desktop dump runs without windows)
    m = re.match(r'(.*nodes\[\d+\])\.(location|location_absolute|width|height|dimensions)$', k)
    if m and (a.get(m[1] + '.bl_idname') in ("'NodeFrame'", "'NodeReroute'") or a.get(m[1] + '.parent#', a.get(m[1] + '.parent.name'))): near += 1; continue
    bad.append((k, x, y))
g = {}
for k, x, y in sorted(bad): g.setdefault(re.sub(r'\[[^\]]*\]', '[]', re.sub(r'(EVAL@\d) .*', r'\1', k)), []).append((k, x, y))
print('CMP lines %d / %d, rounding %d, different %d in %d groups' % (len(a), len(b), near, len(bad), len(g)))
for n, (q, l) in enumerate(sorted(g.items(), key=lambda i: -len(i[1]))):
    if n >= show: break
    k, x, y = l[0]; print('  %5dx %s\n         - %s\n         + %s' % (len(l), k[:150], str(x)[:260], str(y)[:260]))
sys.exit(1 if bad else 0)
