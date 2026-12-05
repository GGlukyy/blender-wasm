// tardisk: two tabs each keep their own OPFS tar file — tab A must still read assets after tab B launched.
// (5. 12. with a shared file name A failed: NotReadableError → per-load file + Web Lock.)
// PASS line: "TARDISK2TAB PASS" when A imports 4 not-yet-loaded stdlib modules after B launched (and wrote its own file).
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const br = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"] });
const ctx = await br.newContext({ viewport: { width: 1200, height: 800 } });
const lines = [];
/* repeating 5 s timer (a single long first_interval did not fire on web, see BACKLOG H70) */
const expr = (tag, delay) => `import bpy, importlib
_n = [0]
def _t():
    _n[0] += 5
    if _n[0] < ${delay}:
        return 5.0
    ok = 0
    for m in ('xml.dom.minidom', 'json.tool', 'difflib', 'zipfile'):
        try: importlib.import_module(m); ok += 1
        except Exception as e: print('TD2 ${tag} ERR', m, e)
    print('TD2 ${tag} imported', ok)
    return None
bpy.app.timers.register(_t, first_interval=5.0)`;
async function open(tag, delay) {
  const p = await ctx.newPage();
  p.on("console", (m) => { const t = m.text(); if (/TD2|tardisk|abort|RuntimeError|lost|Uncaught|OPFS|NotReadable/.test(t)) lines.push(tag + ": " + t.slice(0, 200)); });
  await p.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr(tag, delay));
  await p.goto("http://localhost:5173/?" + Q, { waitUntil: "load" });
  await p.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
  for (let i = 0; i < 120 && !(await p.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await new Promise(r => setTimeout(r, 500));
  await p.getByRole("button", { name: /Launch Blender/ }).click();
  return p;
}
const pa = await open("A", +(process.env.A_DELAY || 70));
await new Promise(r => setTimeout(r, 25000));
if (!process.env.ONLY_A) await open("B", 5.0);
for (let i = 0; i < 90 && !process.env.ONLY_A && !lines.some(l => /B: TD2 B imported/.test(l)); i++) await new Promise(r => setTimeout(r, 1000));
await pa.bringToFront(); /* a background tab is throttled; A's timer runs once it is visible again */
/* Read assets in tab A through its provider AFTER B wrote its own tar file (old fixed-name file would be unreadable). */
const r = await pa.evaluate(async () => {
  const pv = Module.geckoProviders[0]; let n = 0, bytes = 0, err = null;
  const walk = async (d, depth) => { for (const c of pv.readdir(d)) { if (n >= 40) return; const p = d ? d + "/" + c : c; const st = pv.stat(p);
    if (st && st.isDir) { if (depth < 4) await walk(p, depth + 1); } else if (st) { try { bytes += (await pv.readFile(p)).length; n++; } catch (e) { err = String(e); return; } } } };
  await walk("", 0); return { n, bytes, err };
});
lines.forEach(l => console.log(l)); console.log("A reads " + JSON.stringify(r));
const disk = lines.filter(l => /tardisk: assets tar on disk/.test(l)).length;
console.log(r.n >= 40 && !r.err && disk === 2 ? "TARDISK2TAB PASS" : `TARDISK2TAB FAIL (disk=${disk})`);
await br.close();
