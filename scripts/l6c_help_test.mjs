// L6c: the Help-menu operator wm.web_launcher (called from Python after boot) → confirm → reload to ?splash=1. node l6c_help_test.mjs
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const expr = `import bpy
def go():
    print('L6C_HAS_OP', hasattr(bpy.types, 'WM_OT_web_launcher'), 'menu_ok', any(getattr(f, '__name__', '') == '_web_help' for f in getattr(bpy.types.TOPBAR_MT_help, '_dyn_ui_initialize', lambda: [])()) if hasattr(bpy.types.TOPBAR_MT_help, '_dyn_ui_initialize') else 'n/a')
    bpy.ops.wm.web_launcher()
bpy.app.timers.register(go, first_interval=12.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"] });
const page = await (await browser.newContext({ viewport: { width: 1280, height: 720 } })).newPage();
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
page.on("console", (m) => { if (/L6C_HAS_OP|WEB_LAUNCHER/.test(m.text())) console.log("C:", m.text().slice(0, 160)); });
let dlg = ""; page.on("dialog", (d) => { dlg = d.message(); d.accept(); });
await page.goto("http://localhost:5173/?" + Q, { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
let ok = false;
for (let i = 0; i < 120 && !ok; i++) { await new Promise((r) => setTimeout(r, 1000)); ok = await page.evaluate(() => /splash=1/.test(location.search) && !window.__blenderStarted).catch(() => false); }
console.log(`L6C dialog="${dlg.slice(0, 40)}" ${ok ? "PASS" : "FAIL"} l6c_help`);
await browser.close();
