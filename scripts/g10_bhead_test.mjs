// G10 #3: block addresses in a .blend written by the 32-bit build must be unique and non-zero (stable ids are 64-bit hashes; cut to
// 32 bits two blocks could get the same address = wrong pointers after loading, silently). N objects with own data, scan of all BHeads.
const { chromium } = await import(process.env.PW || "playwright-core");
const BASE = process.env.BASE || "http://localhost:5173/", N = +(process.env.N || 20000);
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const PY = `import bpy
def _t():
    try:
        c = bpy.context.scene.collection
        for i in range(${N}):
            m = bpy.data.curves.new('C%05d' % i, 'CURVE'); m.splines.new('POLY'); m['p'] = i
            o = bpy.data.objects.new('O%05d' % i, m); o['idx'] = i; c.objects.link(o)
        bpy.ops.wm.save_as_mainfile(filepath='/tmp/big.blend', copy=True, compress=False); print('G10B saved', flush=True)
        bpy.ops.wm.open_mainfile(filepath='/tmp/big.blend')
        bad = [o.name for o in bpy.data.objects if o.name[0] == 'O' and (o.get('idx') != int(o.name[1:]) or not o.data or o.data.name != 'C' + o.name[1:] or o.data.get('p') != o['idx'] or len(o.data.splines) != 1)]
        print('G10B reopened', len(bpy.data.objects), 'bad', bad[:5], flush=True)
    except Exception as e: print('G10B ERR', e, flush=True)
bpy.app.timers.register(_t, first_interval=6.0, persistent=True)`;
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"] });
const page = await (await browser.newContext({ viewport: { width: 1200, height: 800 } })).newPage(); const lines = [];
page.on("console", (m) => { const t = m.text(); if (/G10B/.test(t)) { lines.push(t); console.log(t); } });
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, PY);
await page.goto(BASE + "?tel=0&autosave=9000", { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 600 && !lines.some((l) => /reopened|ERR/.test(l)); i++) await wait(500);
const r = await page.evaluate(() => { const b = window.Module.FS.readFile("/tmp/big.blend"), d = new DataView(b.buffer, b.byteOffset, b.byteLength);
  const head = new TextDecoder().decode(b.subarray(0, 12)); if (!head.startsWith("BLENDER_v")) return { head }; /* 32-bit file: BHead4 = code, len, old, SDNAnr, nr */
  let p = 12, n = 0, zero = 0, dup = 0; const seen = new Set(), ex = [];
  while (p + 20 <= b.length) { const code = new TextDecoder().decode(b.subarray(p, p + 4)).replace(/\0/g, ""), len = d.getInt32(p + 4, true), old = d.getUint32(p + 8, true); if (code === "ENDB") break; n++;
    if (!/^(DNA1|REND|TEST|GLOB|USER)$/.test(code)) { if (old === 0) zero++; else if (seen.has(old)) { dup++; if (ex.length < 3) ex.push(code + ":" + old.toString(16)); } seen.add(old); }
    p += 20 + len; }
  return { head, blocks: n, zero, dup, ex, size: b.length }; });
console.log(JSON.stringify(r));
const ok = r.blocks > N && r.zero === 0 && r.dup === 0 && lines.some((l) => /reopened \d+ bad \[\]/.test(l));
console.log(ok ? "PASS g10_bhead" : "FAIL g10_bhead"); await browser.close(); process.exit(0);
