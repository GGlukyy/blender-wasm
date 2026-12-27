# Image files Blender does not write itself (PSD with layers, TGA / BMP / DDS / TIFF / HDR / PNM / PNG variants), made by pure Python, and randomly damaged copies of each (cut, changed bytes):
# load, print size / channels / depth / pixel sums. Web = desktop (scripts/imgfuzz_win.sh), nothing may crash. '@N@' = damaged copies per file, '@ONLY@' = names.
import bpy, os, struct, zlib, random, tempfile, time, hashlib
def out(*a): print('OPS', *a, flush=True)
N = int('@N@'.replace('@N@', '10')); ONLY = '@ONLY@'.split(); D = tempfile.mkdtemp(); W, H = 9, 7; F = {}
def v(x, y, c): return (x * 28 + y * 31 + c * 60) % 256
def raw(ch, w=W, h=H, bgr=False): return b''.join(bytes(v(x, y, (2 - c if bgr and c < 3 else c)) for c in range(ch)) for y in range(h) for x in range(w))
def rle(row): # packbits
    o = b''; i = 0
    while i < len(row): n = min(128, len(row) - i); o += bytes([n - 1]) + row[i:i + n]; i += n
    return o
# --- PSD
def pstr(s): s = s.encode(); b = bytes([len(s)]) + s; return b + b'\0' * (-len(b) % 4)
def psd(mode=3, ch=3, depth=8, comp=0, layers=(), pal=b'', res=b'', ver=1):
    p = b'>H6xHIIHH'; h = b'8BPS' + struct.pack('>H6xHIIHH', ver, ch, H, W, depth, mode); lay = b''; data = b''
    for name, x0, y0, w, hh, chans in layers:
        rec = struct.pack('>iiiiH', y0, x0, y0 + hh, x0 + w, len(chans)); d = b''
        for c in chans:
            px = struct.pack('>H', 0) + bytes(v(x, y, max(c, 0)) for y in range(hh) for x in range(w)); rec += struct.pack('>hI', c, len(px)); d += px
        ex = struct.pack('>II', 0, 0) + pstr(name); rec += b'8BIMnorm' + bytes([255, 0, 8, 0]) + struct.pack('>I', len(ex)) + ex; lay += rec; data += d
    li = b''
    if layers: li = struct.pack('>h', len(layers)) + lay + data; li += b'\0' * (len(li) % 2); li = struct.pack('>I', len(li)) + li + struct.pack('>I', 0)
    B = depth // 8 or 1; rows = [[b''.join(struct.pack('>H', v(x, y, c) * 257) if B == 2 else bytes([v(x, y, c) if mode != 2 else (x + y) % 4]) for x in range(W)) for y in range(H)] for c in range(ch)]
    if depth == 1: rows = [[bytes([0b10110010, 0b10000000]) for y in range(H)]]
    img = struct.pack('>H', comp) + (b''.join(b''.join(r) for r in rows) if not comp else b''.join(struct.pack('>H', len(rle(r))) for c in rows for r in c) + b''.join(rle(r) for c in rows for r in c))
    return h + struct.pack('>I', len(pal)) + pal + struct.pack('>I', len(res)) + res + struct.pack('>I', len(li)) + li + img
L = ('Layer 1', 1, 1, 5, 4, (0, 1, 2, -1)); E = ('empty', 0, 0, 0, 0, (0, 1, 2, -1)); PAL = bytes((i * 37 + c * 80) % 256 for c in range(3) for i in range(256))
def irb(i, b): return b'8BIM' + struct.pack('>H', i) + b'\0\0' + struct.pack('>I', len(b)) + b + b'\0' * (len(b) % 2)
F.update({'rgb.psd': psd(), 'rgba.psd': psd(ch=4), 'rle.psd': psd(comp=1), 'gray.psd': psd(1, 1), 'rgb16.psd': psd(depth=16), 'cmyk.psd': psd(4, 4), 'bitmap.psd': psd(0, 1, 1), 'index.psd': psd(2, 1, pal=PAL), 'index_trns.psd': psd(2, 1, pal=PAL, res=irb(1047, struct.pack('>H', 2))),
          'layer.psd': psd(layers=[L]), 'layers.psd': psd(ch=4, layers=[L, ('Layer 2', -2, 3, 20, 2, (0, 1, 2))]), 'empty_layer.psd': psd(layers=[E, L]), 'only_empty.psd': psd(layers=[E]), 'empty_last.psd': psd(comp=1, layers=[L, E, E])})
# --- TGA
def tga(t, bpp, body, pal=b'', pb=0, desc=0, n=0): return struct.pack('<BBBHHBHHHHBB', 0, 1 if pal else 0, t, 0, n, pb, 0, 0, W, H, bpp, desc) + pal + body
def tr(px, b): return b''.join(bytes([0]) + px[i:i + b] for i in range(0, len(px), b))
ix = bytes((x + y) % 8 for y in range(H) for x in range(W)); P24 = bytes((i * 30 + c * 50) % 256 for i in range(8) for c in range(3)); P32 = bytes((i * 30 + c * 50) % 256 for i in range(8) for c in range(4)); r16 = b''.join(struct.pack('<H', (x * 3 | y * 4 << 5 | 9 << 10 | (x % 2) << 15)) for y in range(H) for x in range(W))
F.update({'rgb.tga': tga(2, 24, raw(3)), 'rgba.tga': tga(2, 32, raw(4), desc=8), 'top.tga': tga(2, 32, raw(4), desc=0x28), 'right.tga': tga(2, 24, raw(3), desc=0x10), 'x16.tga': tga(2, 16, r16, desc=1), 'gray.tga': tga(3, 8, raw(1)), 'graya.tga': tga(3, 16, raw(2), desc=8), 'rle.tga': tga(10, 24, tr(raw(3), 3)), 'rle32.tga': tga(10, 32, tr(raw(4), 4), desc=8), 'rle16.tga': tga(10, 16, tr(r16, 2)),
          'pal.tga': tga(1, 8, ix, P24, 24, n=8), 'pal32.tga': tga(1, 8, ix, P32, 32, 8, 8), 'palrle.tga': tga(9, 8, tr(ix, 1), P24, 24, n=8), 'alpha0.tga': tga(2, 32, bytes(0 if i % 4 == 3 else x for i, x in enumerate(raw(4))))})
# --- BMP
def bmp(bpp, rows, pal=b'', comp=0, hs=40, extra=b'', top=1): px = b''.join(r + b'\0' * (-len(r) % 4) for r in rows) if comp != 1 else rows; o = 14 + hs + len(pal); return struct.pack('<2sIHHI', b'BM', o + len(px), 0, 0, o) + struct.pack('<IiiHHIIiiII', hs, W, H * top, 1, bpp, comp, len(px), 2835, 2835, len(pal) // 4 if hs == 40 else 0, 0) + extra + pal + px
R = lambda b: [raw(b)[y * W * b:(y + 1) * W * b] for y in range(H)]; BP = lambda n: b''.join(bytes([i * 13 % 256, i * 29 % 256, i * 57 % 256, 0]) for i in range(n))
F.update({'x24.bmp': bmp(24, R(3)), 'x32.bmp': bmp(32, R(4)), 'top.bmp': bmp(24, R(3), top=-1), 'x8.bmp': bmp(8, R(1), BP(256)), 'x4.bmp': bmp(4, [bytes((2 * x % 16) << 4 | (y + x) % 16 for x in range((W + 1) // 2)) for y in range(H)], BP(16)), 'x1.bmp': bmp(1, [bytes([0b10110010, 0b10000000])] * H, BP(2)), 'x16.bmp': bmp(16, [r16[y * W * 2:(y + 1) * W * 2] for y in range(H)]),
          'rle8.bmp': bmp(8, b''.join(bytes([W, y * 20, 0, 0]) for y in range(H)) + b'\0\1', BP(256), 1), 'v4.bmp': bmp(32, R(4), comp=3, hs=108, extra=struct.pack('<IIII', 0xff0000, 0xff00, 0xff, 0xff000000) + b'BGRs' + b'\0' * 48)})
# --- DDS
def dds(w, h, body, fourcc=b'\0\0\0\0', bits=0, masks=(0, 0, 0, 0), flags=4, caps2=0, depth=0, mip=0, dx10=b''): return b'DDS ' + struct.pack('<7I44x', 124, 0x1007 | (0x800000 if depth else 0) | (0x20000 if mip else 0), h, w, 0, depth, mip) + struct.pack('<II4s5I', 32, flags, fourcc, bits, *masks) + struct.pack('<IIIII', 0x1000, caps2, 0, 0, 0) + dx10 + body
b1 = b''.join(struct.pack('<HHI', 0xf800 - i * 7, 0x07e0 + i * 9, 0x1b1b1b1b * (i % 4 + 1) & 0xffffffff) for i in range(4)); b5 = b''.join(struct.pack('<BB6s', 200 - i * 9, 20, bytes([i * 40 % 256, 77, 130, 5, 9, 200])) + b1[i * 8:i * 8 + 8] for i in range(4))
F.update({'dxt1.dds': dds(8, 8, b1, b'DXT1'), 'dxt3.dds': dds(8, 8, b5, b'DXT3'), 'dxt5.dds': dds(8, 8, b5, b'DXT5'), 'bc4.dds': dds(8, 8, b5[:32], b'ATI1'), 'bc5.dds': dds(8, 8, b5, b'ATI2'), 'rxgb.dds': dds(8, 8, b5, b'RXGB'), 'bc7.dds': dds(8, 8, bytes(range(64)), b'DX10', dx10=struct.pack('<5I', 98, 3, 0, 1, 0)), 'bc6.dds': dds(8, 8, bytes(range(64)), b'DX10', dx10=struct.pack('<5I', 95, 3, 0, 1, 0)),
          'rgba.dds': dds(W, H, raw(4), bits=32, masks=(0xff0000, 0xff00, 0xff, 0xff000000), flags=0x41), 'rgb.dds': dds(W, H, raw(3), bits=24, masks=(0xff0000, 0xff00, 0xff, 0), flags=0x40), 'x565.dds': dds(W, H, r16, bits=16, masks=(0xf800, 0x7e0, 0x1f, 0), flags=0x40), 'lum.dds': dds(W, H, raw(1), bits=8, masks=(255, 0, 0, 0), flags=0x20000),
          'vol.dds': dds(4, 4, raw(4, 4, 16), bits=32, masks=(0xff0000, 0xff00, 0xff, 0xff000000), flags=0x41, caps2=0x200000, depth=4), 'cube.dds': dds(8, 8, b1 * 6, b'DXT1', caps2=0xfe00), 'npot.dds': dds(6, 5, b1, b'DXT1')})
# --- TIFF
def tif(ch=3, bits=8, comp=1, photo=2, planar=1, tile=0, extra=None, be=False, pal=None, fmt=1, body=None, rps=H):
    e = '>' if be else '<'; B = bits // 8; px = lambda y, cs: b''.join(b''.join(bytes([v(x, y, c)]) if B == 1 else struct.pack(e + 'H', v(x, y, c) * 257) if B == 2 else struct.pack(e + 'f', v(x, y, c) / 64) for c in cs) for x in range(W))
    pack = lambda b: b if comp == 1 else zlib.compress(b) if comp == 8 else b
    if tile: S = [pack(b''.join(b''.join(bytes([v(x, y, c)]) for c in range(ch)) for y in range(16) for x in range(16)))]
    elif bits == 1: S = [bytes([0b10110010, 0b10000000]) * H]
    else:
        S = []
        for cs in ([range(ch)] if planar == 1 else [[c] for c in range(ch)]):
            for y0 in range(0, H, rps): r = [px(y, cs) for y in range(y0, min(H, y0 + rps))]; S.append(b''.join(map(rle, r)) if comp == 32773 else pack(b''.join(r)))
    off = 8; O = []; blob = b''
    for s in S: O.append(off + len(blob)); blob += s + b'\0' * (len(s) % 2)
    T = [(256, 4, [W]), (257, 4, [H]), (258, 3, [bits] * ch), (259, 3, [comp]), (262, 3, [photo]), (277, 3, [ch]), (284, 3, [planar]), (339, 3, [fmt] * ch)]
    T += [(322, 4, [16]), (323, 4, [16]), (324, 4, O), (325, 4, list(map(len, S)))] if tile else [(273, 4, O), (278, 4, [rps]), (279, 4, list(map(len, S)))]
    if extra is not None: T.append((338, 3, [extra]))
    if pal: T.append((320, 3, pal))
    ifd = b''; T.sort(); q = off + len(blob); blob2 = b''; ent = q + 2 + 12 * len(T) + 4
    for t, k, vals in T:
        d = struct.pack(e + str(len(vals)) + ('H' if k == 3 else 'I'), *vals)
        if len(d) > 4: ifd += struct.pack(e + 'HHII', t, k, len(vals), ent + len(blob2)); blob2 += d + b'\0' * (len(d) % 2)
        else: ifd += struct.pack(e + 'HHI', t, k, len(vals)) + d + b'\0' * (4 - len(d))
    return (b'MM\0*' if be else b'II*\0') + struct.pack(e + 'I', q) + blob + struct.pack(e + 'H', len(T)) + ifd + b'\0\0\0\0' + blob2
F.update({'rgb.tif': tif(), 'be16.tif': tif(bits=16, be=True), 'f32.tif': tif(bits=32, fmt=3), 'rgba.tif': tif(4, extra=2), 'rgbx.tif': tif(4, extra=0), 'assoc.tif': tif(4, extra=1), 'gray.tif': tif(1, photo=1), 'white0.tif': tif(1, photo=0), 'bit.tif': tif(1, 1, photo=1), 'cmyk.tif': tif(4, photo=5), 'planar.tif': tif(planar=2), 'zip.tif': tif(comp=8), 'packbits.tif': tif(comp=32773), 'tile.tif': tif(tile=1), 'strips.tif': tif(rps=2), 'pal.tif': tif(1, photo=3, pal=[(i * 91 + c * 7777) % 65536 for c in range(3) for i in range(256)]), 'six.tif': tif(6, extra=0)})
# --- HDR, PNM, PNG
rgbe = b''.join(bytes([v(x, y, 0), v(x, y, 1), v(x, y, 2), 120 + x]) for y in range(H) for x in range(W))
F.update({'a.hdr': b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n' % (H, W) + rgbe, 'cr.hdr': b'#?RADIANCE\r\nFORMAT=32-bit_rle_rgbe\r\n\r\n-Y %d +X %d\r\n' % (H, W) + rgbe, 'rgbe.hdr': b'#?RGBE\nEXPOSURE=2.0\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n' % (H, W) + rgbe, 'flip.hdr': b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n+Y %d +X %d\n' % (H, W) + rgbe,
          'p6.ppm': b'P6\n%d %d\n255\n' % (W, H) + raw(3), 'p5.pgm': b'P5\n# c\n%d %d 255\n' % (W, H) + raw(1), 'p3.ppm': b'P3 %d %d 255\n' % (W, H) + b' '.join(b'%d' % x for x in raw(3)), 'p5_16.pgm': b'P5\n%d %d\n65535\n' % (W, H) + raw(2)})
def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
def png(ct, dp, rows, extra=b'', il=0): return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, dp, ct, 0, 0, il)) + extra + chunk(b'IDAT', zlib.compress(rows if il else b''.join(b'\0' + r for r in rows))) + chunk(b'IEND', b'')
def adam(b): return b''.join(b'\0' + b''.join(bytes(v(x, y, c) for c in range(b)) for x in range(x0, W, dx)) for x0, y0, dx, dy in ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)) if x0 < W for y in range(y0, H, dy))
F.update({'rgb.png': png(2, 8, R(3)), 'rgba.png': png(6, 8, R(4)), 'interlace.png': png(2, 8, adam(3), il=1), 'gray.png': png(0, 8, R(1)), 'ga.png': png(4, 8, R(2)), 'rgb16.png': png(2, 16, R(6)), 'pal.png': png(3, 8, [ix[y * W:(y + 1) * W] for y in range(H)], chunk(b'PLTE', P24) + chunk(b'tRNS', bytes([0, 99, 200]))), 'gray2.png': png(0, 2, [bytes([0b11100100, 0b01101100, 0b11000000])] * H), 'gama.png': png(2, 8, R(3), chunk(b'gAMA', struct.pack('>I', 100000))), 'text.png': png(2, 8, R(3), chunk(b'tEXt', b'Software\0x' * 3)), 'phys0.png': png(2, 8, R(3), chunk(b'pHYs', struct.pack('>IIB', 0, 0, 1)))})
def load(name, data):
    p = os.path.join(D, name); open(p, 'wb').write(data); im = None; t0 = time.time()
    try:
        im = bpy.data.images.load(p); w, h = im.size
        if w * h > 4e6: s = 'big'
        else: px = im.pixels[:]; s = ' '.join('%.4g' % sum(x for x in px[c::4] if abs(x) < 1e30) for c in range(4)) if px else 'nopix'
        r = '%dx%d ch %d depth %d float %d data %d %s | %s' % (w, h, im.channels, im.depth, im.is_float, im.has_data, im.alpha_mode, s)
    except Exception as e: r = 'ERR ' + str(e).replace(D, '').strip()[:70]
    if im: bpy.data.images.remove(im)
    os.remove(p); return r + (' SLOW' if time.time() - t0 > 5 else '')
J = []
for k in sorted(F):
    J.append((k, F[k])); R0 = random.Random(int(hashlib.md5(k.encode()).hexdigest()[:8], 16))
    for i in range(N):
        d = bytearray(F[k]); m = R0.choice(('cut', 'byte', 'byte', 'byte', 'head', 'head', 'ff'))
        if m == 'cut': d = d[:R0.randint(4, len(d) - 1)]
        elif m == 'byte':
            for _ in range(R0.randint(1, 6)): d[R0.randrange(4, len(d))] = R0.randrange(256)
        elif m == 'head': d[R0.randrange(4, min(len(d), 80))] = R0.choice((0, 1, 2, 127, 128, 255))
        else: o = R0.randrange(4, len(d)); d[o:o + 4] = R0.choice((b'\xff\xff\xff\xff', b'\x7f\xff\xff\xff', b'\0\0\0\0', b'\xff\xff\xff\x7f'))[:len(d) - o]
        if k.endswith('.bmp'): d[14:18] = F[k][14:18] # an unknown header size leaves the header unread: random memory on desktop too
        J.append((k.replace('.', '_%02d.' % i), bytes(d)))
if ONLY and ONLY[0][0] != '@': J = [j for j in J if j[0] in ONLY]
def tick():
    t0 = time.time()
    while J and time.time() - t0 < .4: k, d = J.pop(0); out('try', k); out('img', k, load(k, d))
    if J: return .02
    print('OPS_DONE', flush=True)
if bpy.app.background:
    while tick(): pass
else: bpy.context.preferences.view.show_splash = False; bpy.app.timers.register(tick, first_interval=1)
