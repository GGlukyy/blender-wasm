// 4. 12.: File ▸ Open Recent po znovunačtení stránky (web: HOME=/opfs/home, config v OPFS). Python save_as dá cestu (historii z Pythonu
// Blender nezapisuje ani na desktopu), Ctrl+S z UI zapíše recent-files.txt; reload stránky → seznam pořád obsahuje soubor (PC: OPFS),
// a nesmí obsahovat neexistující položky (Safari Ctrl+S = stažení přes /tmp/websave).
const { chromium } = await import(process.env.PW || "playwright");
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 } });
const wait = (ms) => new Promise(r => setTimeout(r, ms));
const PY1 = `import bpy, os
def _s():
    bpy.ops.wm.save_as_mainfile(filepath='/opfs/home/k1recent.blend')
    rf = os.path.join(bpy.utils.user_resource('CONFIG'), 'recent-files.txt')
    print('RECENT1', os.path.exists(rf) and open(rf).read().splitlines()[:3], flush=True)
bpy.app.timers.register(_s, first_interval=6.0)`;
const PY2 = `import bpy, os
def _r():
    rf = os.path.join(bpy.utils.user_resource('CONFIG'), 'recent-files.txt')
    lst = open(rf).read().splitlines() if os.path.exists(rf) else []
    print('RECENT2', lst[:3], 'dead', [x for x in lst if not os.path.exists(x)], flush=True)
    try: print('RECENT2_MENU', [f for f in bpy.utils._recent_files()] if hasattr(bpy.utils, '_recent_files') else 'n/a', flush=True)
    except Exception as e: print('RECENT2_MENU err', e, flush=True)
bpy.app.timers.register(_r, first_interval=6.0)`;
async function boot(py) {
  const page = await ctx.newPage(); const logs = []; page.on("console", (m) => logs.push(m.text()));
  await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, py);
  await page.goto("http://localhost:5173/?tel=0&restore=no" + (process.env.Q ? "&" + process.env.Q : ""), { waitUntil: "load" });
  await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
  for (let i = 0; i < 120 && !(await page.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await wait(1000);
  await page.getByRole("button", { name: /Launch Blender/ }).click();
  for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
  await wait(14000); return { page, logs };
}
const a = await boot(PY1);
await a.page.mouse.move(700, 400); await a.page.mouse.click(700, 400); await wait(500);
await a.page.keyboard.press("Control+s"); await wait(4000);
const r1 = a.logs.find((l) => l.startsWith("RECENT1")); await a.page.close();
const b = await boot(PY2); const r2 = b.logs.find((l) => l.startsWith("RECENT2 ")); const m2 = b.logs.find((l) => l.startsWith("RECENT2_MENU"));
console.log("R1 " + r1); console.log("R2 " + r2); console.log("R2M " + m2);
// Safari/iPad (webkit_sim): Ctrl+S = stažení do zařízení (/tmp/websave) → po reloadu nic, ale ani mrtvá položka.
const webkit = /webkit_sim=1/.test(b.page.url() + (process.env.Q || ""));
const ok = r2 && r2.includes("dead []") && (webkit || r2.includes("/opfs/home/k1recent.blend"));
console.log(ok ? "PASS recent" : "FAIL recent");
await browser.close();
