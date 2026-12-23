# opfx: compare the md5 results; opfx_cmp.py <desk.json> <web.json> [detail.json out]
import json, sys, collections
import os; D = os.environ.get('OPFX_DIR', '/tmp/opfx'); T = json.load(open(D + '/tasks.json'))['tasks']; a, b = (json.load(open(p)) for p in sys.argv[1:3])
diff = []; n = collections.Counter()
for i, t in enumerate(T):
    x, y = a.get(str(i)), b.get(str(i))
    if x is None or y is None: n['missing ' + ('web' if y is None else 'desk')] += 1; continue
    if x in ('CRASH', 'HANG'): n['desktop -b ' + x] += 1; continue   # no reference
    if x == y: n['same'] += 1; continue
    n['different'] += 1; diff.append(i)
print(dict(n)); g = collections.defaultdict(list)
for i in diff: g[(T[i][0], T[i][1])].append(i)
print(len(diff), 'tasks in', len(g), 'operators')
for (k, o), L in sorted(g.items()):
    i = L[0]; r, s = a[str(i)].split('\t'), b[str(i)].split('\t')
    print(k, o, len(L), json.dumps(T[i][2]), '|', (r[0][:70] + ' -> ' + s[0][:110]) if r[0] != s[0] else 'state %s -> %s' % (r[2] if len(r) > 2 else '', s[2] if len(s) > 2 else s[0]))
if len(sys.argv) > 3: json.dump(diff, open(sys.argv[3], 'w'))
