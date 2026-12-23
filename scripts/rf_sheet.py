# rf_sheet.py: blender -b --python rf_sheet.py -- <out/rf/name> <pc|sim>: left desktop, right web, rows open / solid / material / rendered
# (half size) → <mode>/sheet.png, and per row the share of pixels of the 3D view that differ by more than 40 / 255.
import sys, os, numpy as np, OpenImageIO as oi
d, m = sys.argv[sys.argv.index('--') + 1:]; rows = []; st = []
def load(p):
    i = oi.ImageInput.open(p)
    if not i: return np.zeros((850, 1400, 3), np.uint8)
    a = i.read_image('uint8')[:, :, :3]; i.close(); r = np.zeros((850, 1400, 3), np.uint8); h, w = min(850, a.shape[0]), min(1400, a.shape[1]); r[:h, :w] = a[:h, :w]; return r
for n in ('open', 'solid', 'material', 'rendered'):
    a, b = load(f'{d}/desk/{n}.png'), load(f'{d}/{m}/{n}.png'); x = np.abs(a.astype(int) - b)[60:790, 60:1130]
    st.append('%s n40=%.1f%% mean=%.1f' % (n, 100 * (x.max(2) > 40).mean(), x.mean())); rows.append(np.hstack([a, b])[::2, ::2])
s = np.vstack(rows).copy(); o = oi.ImageOutput.create(f'{d}/{m}/sheet.png'); o.open(f'{d}/{m}/sheet.png', oi.ImageSpec(s.shape[1], s.shape[0], 3, 'uint8')); o.write_image(s); o.close(); print('SHEET', d.split('/')[-1], m, ' | '.join(st), flush=True)
