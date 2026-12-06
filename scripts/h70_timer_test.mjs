// H70: do long one-shot / repeating Python timers fire on web? prints with flush=True (print buffering hid them before).
const { chromium } = await import(process.env.PW || "playwright");
const expr = `import bpy, time
_t0 = time.time()
def once70():
    print('H70_FIRE once70 t=%.1f' % (time.time() - _t0), flush=True)
    return None
_n = [0]
def rep5():
    _n[0] += 1
    print('H70_FIRE rep5 n=%d t=%.1f' % (_n[0], time.time() - _t0), flush=True)
    return 5.0 if _n[0] < 20 else None
bpy.app.timers.register(once70, first_interval=70.0)
bpy.app.timers.register(rep5, first_interval=5.0)
print('H70_REG', flush=True)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
const seen = []; page.on("console", (m) => { const t = m.text(); if (/H70_/.test(t)) { console.log("CONSOLE " + t); seen.push(t); } });
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await page.goto("http://localhost:5173/?" + (process.env.Q || "cycles=0&webkit_sim=1&ipad=1"), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
for (let i = 0; i < 120 && !(await page.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await wait(1000);
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
for (let i = 0; i < 110 && !seen.some(t => /once70/.test(t)); i++) await wait(1000); /* no mouse input at all */
const once = seen.some(t => /once70/.test(t)), reps = seen.filter(t => /rep5/.test(t)).length;
console.log(`OPS h70_timer ${once && reps >= 12 ? "PASS" : "FAIL"} once70=${once} rep5=${reps}`);
await browser.close();
