# opfx: real differences between the full states (numbers within 1e-3 relative / 1e-4 absolute are equal). Prints one line per operator.
import json, re, collections, os
T = json.load(open(os.environ.get('OPFX_DIR', '/tmp/opfx') + '/tasks.json'))['tasks']; import sys; A, B = (sys.argv[1] if len(sys.argv) > 1 else 'out/opfx_desk_detail/'), 'out/opfx_web_detail/'
num = re.compile(r'-?\d+\.?\d*(?:e[-+]?\d+)?'); skip = re.compile(r'')
def same(x, y):
    if x == y or 'render.filepath' in x or ('Traceback' in x and 'Traceback' in y): return True
    if num.sub('#', x) != num.sub('#', y): return False
    return all(abs(float(p) - float(q)) <= max(1e-4, 2e-3 * max(abs(float(p)), abs(float(q)))) for p, q in zip(num.findall(x), num.findall(y)))
g = collections.OrderedDict(); ok = 0
for i in json.load(open(os.environ.get('OPFX_DIR', '/tmp/opfx') + '/detail.json')):
    try: a, b = (open(d + '%d.txt' % i, encoding='utf8').read().split('\n') for d in (A, B))
    except FileNotFoundError: g.setdefault((T[i][0], T[i][1]), []).append((i, ['no result'])); continue
    if len(a) == len(b): d = ['%s  ->  %s' % (x, y) for x, y in zip(a, b) if not same(x, y)]
    else:
        sa, sb = set(a), set(b); d = ['len %d -> %d' % (len(a), len(b))] + ['- ' + x for x in a if x not in sb][:3] + ['+ ' + x for x in b if x not in sa][:3]
    if d: g.setdefault((T[i][0], T[i][1]), []).append((i, d))
    else: ok += 1
print('only rounding:', ok, ' real:', sum(map(len, g.values())), 'in', len(g), 'operators')
for (k, o), L in g.items(): print('##', k, o, len(L), json.dumps(T[L[0][0]][2]), '(%d lines)' % len(L[0][1])); [print('    ' + x[:230]) for x in L[0][1][:3]]
