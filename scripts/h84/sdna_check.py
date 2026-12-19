#!/usr/bin/env python3
"""H84: list SDNA structs whose stored size != packed sum of member sizes (what desktop Blender checks).
Usage: sdna_check.py file.blend  (zstd-compressed files are decompressed via the zstd CLI)."""
import re, struct, subprocess, sys

def load(path):
    data = open(path, 'rb').read()
    if data[:4] == b'\x28\xb5\x2f\xfd':
        data = subprocess.run(['zstd', '-dc', path], capture_output=True, check=True).stdout
    return data

def parse(data):
    if data[:7] != b'BLENDER':
        raise SystemExit('not a blend')
    if data[7:8] in (b'_', b'-'):
        ptr = 4 if data[7:8] == b'_' else 8
        off, bh = 12, (20 if ptr == 4 else 24)
        large = False
    else:  # 5.x large header "BLENDER17-01v0503"
        ptr, off, bh, large = 8, 17, 32, True
    while off < len(data):
        code = data[off:off + 4]
        if large:
            _sdna, _old, ln, _nr = struct.unpack_from('<iQqq', data, off + 4)
        else:
            ln = struct.unpack_from('<i', data, off + 4)[0]
        if code == b'DNA1':
            return ptr, data[off + bh: off + bh + ln]
        if code == b'ENDB':
            break
        off += bh + ln
    raise SystemExit('no DNA1')

def sdna(blob):
    p = 8  # SDNA NAME
    def cnt():
        nonlocal p
        v = struct.unpack_from('<i', blob, p)[0]; p += 4; return v
    def strs(n):
        nonlocal p
        out = []
        for _ in range(n):
            e = blob.index(b'\0', p); out.append(blob[p:e].decode()); p = e + 1
        p = (p + 3) & ~3
        return out
    names = strs(cnt())
    p += 4; types = strs(cnt())
    p += 4; tlen = list(struct.unpack_from('<%dh' % len(types), blob, p)); p += 2 * len(types); p = (p + 3) & ~3
    p += 4; n = cnt(); structs = []
    for _ in range(n):
        t, m = struct.unpack_from('<hh', blob, p); p += 4
        mem = [struct.unpack_from('<hh', blob, p + 4 * i) for i in range(m)]; p += 4 * m
        structs.append((t, mem))
    return names, types, tlen, structs

def arr(name):
    n = 1
    for x in re.findall(r'\[(\d+)\]', name):
        n *= int(x)
    return n

def main():
    ptr, blob = parse(load(sys.argv[1]))
    names, types, tlen, structs = sdna(blob)
    bad = 0
    for t, mem in structs:
        s = 0
        for mt, mn in mem:
            nm = names[mn]
            sz = ptr if (nm.startswith('*') or nm.startswith('(*')) else tlen[mt]
            s += sz * arr(nm)
        if s != tlen[t]:
            bad += 1
            print('MISMATCH %s stored=%d packed=%d' % (types[t], tlen[t], s))
    print('SDNA ptr=%d structs=%d mismatch=%d' % (ptr, len(structs), bad))
    sys.exit(1 if bad else 0)

main()
