// 4. 12.: přetažený soubor, který web neumí importovat (.abc/.usd), ukáže červenou lištu (dřív jen řádek v konzoli).
// + poškozený .blend přes File ▸ Open (open_req) ukáže lištu „Soubor se nepodařilo otevřít“.
// Simuluje drop: Python zapíše /uploads/x.abc + /tmp/drop_req.txt (stejná cesta jako main.js drop handler). Pak kontrola, že .obj projde bez lišty.
const { chromium } = await import(process.env.PW || "playwright");
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
const logs = []; page.on("console", (m) => logs.push(m.text()));
const PY = `import bpy, os
def _go(name, data):
    os.makedirs('/uploads', exist_ok=True); open('/uploads/' + name, 'w').write(data)
    open('/tmp/drop_req.txt', 'w').write('/uploads/' + name); return None
bpy.app.timers.register(lambda: _go('k1.abc', 'not really alembic'), first_interval=6.0)
bpy.app.timers.register(lambda: _go('k1tri.obj', 'o K1Tri\\nv 0 0 0\\nv 1 0 0\\nv 0 1 0\\nf 1 2 3\\n'), first_interval=14.0)
def _bad_open():
    open('/tmp/k1bad.blend', 'wb').write(b'BLENDER-v503 this is not a blend file' * 10); open('/tmp/open_req.txt', 'w').write('/tmp/k1bad.blend'); return None
bpy.app.timers.register(_bad_open, first_interval=30.0)`;
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, PY);
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await page.goto("http://localhost:5173/?tel=0" + (process.env.Q ? "&" + process.env.Q : ""), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
for (let i = 0; i < 120 && !(await page.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await wait(1000);
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
let bar = null;
for (let i = 0; i < 30 && !bar; i++) { await wait(1000); bar = await page.evaluate(() => { const n = document.getElementById("drop-bad"); return n ? n.textContent : null; }); }
await page.evaluate(() => { const n = document.getElementById("drop-bad"); if (n) n.remove(); });
await wait(14000);
const bar2 = await page.evaluate(() => { const n = document.getElementById("drop-bad"); return n ? n.textContent : null; });
let obar = null;
for (let i = 0; i < 25 && !obar; i++) { await wait(1000); obar = await page.evaluate(() => { const n = document.getElementById("open-bad"); return n ? n.textContent : null; }); }
const objOk = logs.some((l) => /^DROP_REQ \/uploads\/k1tri\.obj \{'FINISHED'\}/.test(l));
for (const l of logs.filter((l) => /DROP_REQ/.test(l))) console.log("LOG " + l.slice(0, 200));
console.log("BAR abc=" + JSON.stringify(bar) + " after_obj=" + JSON.stringify(bar2) + " bad_open=" + JSON.stringify(obar));
console.log(bar && /USD and Alembic/.test(bar) /* L2b: in-Blender bars English */ && !bar2 && objOk && obar && /Could not open/.test(obar) ? "PASS dropbad" : "FAIL dropbad");
await browser.close();
