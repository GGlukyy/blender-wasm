import re, sys, os, collections
num = re.compile(r'-?\d+\.\d+|-?\d+')
def load(p):
    d = collections.OrderedDict()
    for l in open(p, encoding='utf8', errors='replace'):
        m = re.match(r'EV_TRY (\S+)', l)
        if m: d.setdefault(m[1], [])
        m = re.match(r'EV (\S+) (.*)', l)
        if m: d.setdefault(m[1], []).append(m[2])
    return d
def same(a, b): return a == b or num.sub('#', a) == num.sub('#', b) and all(p == q or ('.' in p and abs(float(p) - float(q)) <= max(2e-3, 4e-3 * abs(float(p)))) for p, q in zip(num.findall(a), num.findall(b)))
A, B = load(sys.argv[1]), load(sys.argv[2]); known = dict(l.rstrip('\n').split(' ', 1) for l in open(sys.argv[3]) if l.strip() and l[0] != '#') if len(sys.argv) > 3 and os.path.exists(sys.argv[3]) else {}
bad = 0
for n, a in A.items():
    b = B.get(n)
    if b is None: print('BAD ', n, 'no web result'); bad += 1; continue
    d = [(x, y) for x, y in zip(a, b) if not same(x, y)] + ([('%d lines' % len(a), '%d lines' % len(b))] if len(a) != len(b) else [])
    if not a or a[0].startswith('ERR'): print('BAD ', n, 'desktop', a[:1]); bad += 1
    elif d and n in known: print('known', n, known[n])
    elif d: bad += 1; print('BAD ', n); [print('     desktop', x[:210], '\n     web    ', y[:210]) for x, y in d[:3]]
print(len(A) - bad, 'of', len(A), 'the same'); print('FAIL evsim' if bad or len(A) < 1 else 'PASS evsim')
