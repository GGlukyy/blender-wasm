# Runs opfx_test.py on desktop Blender to the end: a crash / hang of one operator = result CRASH / HANG, go on with the next one.
# opfx_desk.py run|detail <out file>   (env OPFX_DIR, OPFX_OUT)
import json, os, re, select, subprocess, sys, time
mode, out = sys.argv[1:3]; D = os.environ.get('OPFX_DIR', '/tmp/opfx'); here = os.path.dirname(os.path.abspath(__file__))
ids = json.load(open(D + '/detail.json')) if mode == 'detail' else range(len(json.load(open(D + '/tasks.json'))['tasks']))
res = {}; start = 0; t0 = time.time()
while start < len(ids):
    p = subprocess.Popen([here + '/opfx_desk.sh', mode], env={**os.environ, 'OPFX_START': str(start)}, stdout=subprocess.PIPE, start_new_session=True)
    cur = None; end = False; last = time.time(); buf = b''
    while True:
        r, _, _ = select.select([p.stdout], [], [], 5)
        if r:
            c = os.read(p.stdout.fileno(), 65536)
            if not c: break
            buf += c; *lines, buf = buf.split(b'\n')
            for l in lines:
                l = l.decode('utf8', 'replace'); m = re.match(r'OPFX_TRY (\d+)', l)
                if m: cur = int(m[1]); last = time.time()
                m = re.match(r'OPFX (\d+)\t(.*)', l)
                if m: res[int(m[1])] = m[2]; cur = None
                if l.startswith('OPFX_END'): end = True
        elif time.time() - last > 60: res[cur] = 'HANG'; os.killpg(p.pid, 9); break
    p.wait()
    if end: break
    if cur is None: print('stopped without a try', start); break
    res.setdefault(cur, 'CRASH'); start = (list(ids).index(cur) if mode == 'detail' else cur) + 1
    print(res[cur], cur, flush=True)
json.dump(res, open(out, 'w')); print('done', len(res), 'of', len(ids), round(time.time() - t0), 's')
