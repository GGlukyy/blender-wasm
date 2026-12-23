# lzma module for the web build (its Python has no liblzma): only what zipfile needs to READ LZMA archives. Many add-ons on
# extensions.blender.org are packed like that (LoopTools, Auto Mirror, Magic UV …). Raw LZMA1 decoder written from the public LZMA specification.
FORMAT_AUTO, FORMAT_XZ, FORMAT_ALONE, FORMAT_RAW = 0, 1, 2, 3
FILTER_LZMA1, FILTER_LZMA2 = 0x4000000000000001, 0x21
CHECK_NONE, CHECK_CRC32, PRESET_DEFAULT, PRESET_EXTREME = 0, 1, 6, 1 << 31
class LZMAError(Exception): pass
def _decode_filter_properties(filter_id, props):
    d = props[0]
    if filter_id != FILTER_LZMA1 or d >= 225: raise LZMAError('unsupported LZMA filter')
    return {'id': filter_id, 'lc': d % 9, 'lp': d // 9 % 5, 'pb': d // 45, 'dict_size': int.from_bytes(props[1:5], 'little')}
def _encode_filter_properties(f): raise LZMAError('LZMA packing is not in the web version')
class LZMACompressor:
    def __init__(self, *a, **k): raise LZMAError('LZMA packing is not in the web version')
class LZMADecompressor:
    def __init__(self, format=FORMAT_AUTO, memlimit=None, filters=None):
        if format != FORMAT_RAW or not filters or filters[0]['id'] != FILTER_LZMA1: raise LZMAError('only LZMA in .zip files is supported in the web version')
        f = filters[0]; self.eof = False; self.needs_input = True; self.unused_data = b''; self._buf = bytearray(); self._g = _lzma1(self._buf, f['lc'], f['lp'], f['pb'])
    def decompress(self, data, max_length=-1):
        if self.eof: raise EOFError('Already at end of stream')
        self._buf += data
        try: return next(self._g)
        except StopIteration as e: self.eof = True; self.needs_input = False; return e.value or b''
def _lzma1(src, lc, lp, pb):
    # Generator: gives everything that can be decoded from the input so far. One symbol never needs more than 32 bytes; with less than that the
    # state is kept before each symbol, and the symbol that runs out of input is decoded again when more input is there.
    out = bytearray(); start = 0; pos = 5; snap = None
    while len(src) < 5: yield b''
    rng = 0xFFFFFFFF; code = int.from_bytes(src[1:5], 'big')
    half = lambda n: [1024] * n
    is_match = half(192); is_rep = half(12); g0 = half(12); g1 = half(12); g2 = half(12); rep0l = half(192); slot = [half(64) for _ in range(4)]; spec = half(128); align = half(16)
    lens = [[half(2), [half(8) for _ in range(16)], [half(8) for _ in range(16)], half(256)] for _ in range(2)]; lit = half(0x300 << (lc + lp))
    probs = [is_match, is_rep, g0, g1, g2, rep0l, *slot, spec, align, lit] + [q for L in lens for q in (L[0], *L[1], *L[2], L[3])]
    state = r0 = r1 = r2 = r3 = 0; pbm = (1 << pb) - 1; lpm = (1 << lp) - 1; TOP = 1 << 24
    def bit(p, i):
        nonlocal rng, code, pos
        v = p[i]; b = (rng >> 11) * v
        if code < b: rng = b; p[i] = v + ((2048 - v) >> 5); r = 0
        else: rng -= b; code -= b; p[i] = v - (v >> 5); r = 1
        if rng < TOP: rng <<= 8; code = code << 8 | src[pos]; pos += 1
        return r
    def tree(p, n):
        m = 1
        for _ in range(n): m = m << 1 | bit(p, m)
        return m - (1 << n)
    def rtree(p, base, n):
        m = 1; r = 0
        for i in range(n): b = bit(p, base + m); m = m << 1 | b; r |= b << i
        return r
    def length(L, ps):
        if not bit(L[0], 0): return 2 + tree(L[1][ps], 3)
        if not bit(L[0], 1): return 10 + tree(L[2][ps], 3)
        return 18 + tree(L[3], 8)
    while True:
        try:
            if len(src) - pos < 32: snap = (len(out), rng, code, pos, state, r0, r1, r2, r3, [q[:] for q in probs])
            else: snap = None
            n = len(out); ps = n & pbm
            if not bit(is_match, state << 4 | ps):
                base = 0x300 * (((n & lpm) << lc) + ((out[-1] if n else 0) >> (8 - lc))); m = 1
                if state >= 7:
                    mb = out[-1 - r0]
                    while m < 256:
                        k = mb >> 7 & 1; mb <<= 1; b = bit(lit, base + ((1 + k) << 8) + m); m = m << 1 | b
                        if k != b: break
                # bit() written out: most of the time is spent here
                while m < 256:
                    i = base + m; v = lit[i]; b = (rng >> 11) * v
                    if code < b: rng = b; lit[i] = v + ((2048 - v) >> 5); m <<= 1
                    else: rng -= b; code -= b; lit[i] = v - (v >> 5); m = m << 1 | 1
                    if rng < TOP: rng <<= 8; code = code << 8 | src[pos]; pos += 1
                out.append(m & 255); state = 0 if state < 4 else state - 3 if state < 10 else state - 6; continue
            if bit(is_rep, state):
                if not bit(g0, state):
                    if not bit(rep0l, state << 4 | ps): state = 9 if state < 7 else 11; out.append(out[-1 - r0]); continue
                else:
                    if not bit(g1, state): d = r1
                    else:
                        if not bit(g2, state): d = r2
                        else: d = r3; r3 = r2
                        r2 = r1
                    r1 = r0; r0 = d
                ln = length(lens[1], ps); state = 8 if state < 7 else 11
            else:
                r3 = r2; r2 = r1; r1 = r0; ln = length(lens[0], ps); state = 7 if state < 7 else 10; s = tree(slot[min(ln - 2, 3)], 6)
                if s < 4: r0 = s
                else:
                    nb = (s >> 1) - 1; r0 = (2 | s & 1) << nb
                    if s < 14: r0 += rtree(spec, r0 - s, nb)
                    else:
                        x = 0
                        for _ in range(nb - 4):
                            rng >>= 1; x <<= 1
                            if code >= rng: code -= rng; x |= 1
                            if rng < TOP: rng <<= 8; code = code << 8 | src[pos]; pos += 1
                        r0 += (x << 4) + rtree(align, 0, 4)
                        if r0 == 0xFFFFFFFF: return bytes(out[start:])  # end marker
            if r0 >= len(out): raise LZMAError('corrupt LZMA data')
            if r0 >= ln: out += out[len(out) - r0 - 1:len(out) - r0 - 1 + ln]
            else:
                p = out[len(out) - r0 - 1:]; out += (p * (ln // len(p) + 1))[:ln]
        except IndexError:
            if snap is None: raise LZMAError('corrupt LZMA data')
            n, rng, code, pos, state, r0, r1, r2, r3, old = snap; del out[n:]
            for q, o in zip(probs, old): q[:] = o
            r = bytes(out[start:]); start = n; n = len(src); yield r
            while len(src) == n: yield b''
