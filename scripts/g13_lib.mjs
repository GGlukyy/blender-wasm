// Shared by the g13_*_test.mjs: a Blender page driven from the test (python over /tmp/g13_cmd → console "G13R <json>").
const { chromium } = await import(process.env.PW || "playwright-core");
export const Q = [process.env.Q, process.env.SIM_Q].filter(Boolean).join("&"), BASE = process.env.BASE || "http://localhost:5173/";
export const wait = (ms) => new Promise((r) => setTimeout(r, ms));
export const until = async (f, s) => { for (let i = 0; i < s * 5; i++) { const v = await f(); if (v) return v; await wait(200); } return null; };
export const url = (q) => BASE + "?tel=0&" + q + (Q ? "&" + Q : "");
const res = [];
export const check = (n, ok, info) => { res.push(!!ok); console.log((ok ? "ok   " : "BAD  ") + n + (info === undefined ? "" : "  " + JSON.stringify(info))); };
const PY = `import bpy, os, json
def _g13():
    p = '/tmp/g13_cmd'
    if os.path.exists(p):
        with open(p) as f: src = f.read()
        os.remove(p)
        g = {'bpy': bpy, 'os': os, 'r': None}
        try: exec(src, g)
        except Exception as e: g['r'] = 'ERR ' + str(e)
        print('G13R ' + json.dumps(g['r'], default=str), flush=True)
    return 0.1
bpy.app.timers.register(_g13, first_interval=2.0, persistent=True)`;
export const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
export const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 }, acceptDownloads: true });
export const finish = async (name) => { console.log(res.length && res.every(Boolean) ? "PASS " + name : "FAIL " + name); await browser.close(); process.exit(0); };

export async function newTab(init, arg) {
  const page = await ctx.newPage(), t = { page, lines: [], replies: [], loads: 0 };
  page.on("console", (m) => { const s = m.text(); t.lines.push(s); const i = s.indexOf("G13R "); if (i >= 0) t.replies.push(JSON.parse(s.slice(i + 5)));
    if (process.env.G13_LOG && /G13|AUTOSAVE|ERR|RESTOR|Error|O1D|WEB_|localdir/.test(s)) console.log("   ", s.slice(0, 220)); });
  page.on("crash", () => { t.dead = true; });
  page.on("dialog", (d) => d.accept().catch(() => {}));
  page.on("framenavigated", (f) => { if (f === page.mainFrame()) t.loads++; });
  await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, PY);
  if (init) await page.addInitScript(init, arg);
  t.py = async (src, s = 20) => { const n = t.replies.length; await page.evaluate((c) => window.__fsw("/tmp/g13_cmd", c), src).catch(() => {}); await until(() => t.dead || t.replies.length > n, s); return t.replies[n]; };
  t.saw = (re) => t.lines.some((l) => re.test(l));
  t.ready = async () => {
    await until(() => page.evaluate(() => (window.__BGUI__ || {}).window).catch(() => false), 200);
    if ((await until(async () => (await t.py("r = 1", 3)) === 1, 90)) !== true) { console.log("BAD  Blender never ready"); res.push(false); await finish(process.argv[1].replace(/.*[\\/]|_test\.mjs/g, "")); }
  };
  t.go = async (u) => { t.lines.length = t.replies.length = 0; await page.goto(u, { waitUntil: "load" });
    await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
    if (!(await page.evaluate(() => !!window.__blenderStarted))) await page.getByRole("button", { name: /Launch Blender/ }).click(); /* starts by itself after an update */
    await t.ready(); };
  t.input = async () => { await page.mouse.move(700 + Math.random() * 50, 400); };
  t.edit = async (n) => { const r = await t.py(`bpy.ops.object.add(location=(1,2,3)); bpy.context.object.name='${n}'; bpy.ops.ed.undo_push(message='g13')`); await wait(700); return r; }; /* the page hears about unsaved changes every 0.3 s */
  t.objs = () => t.py("r = sorted(o.name for o in bpy.data.objects if o.name.startswith('G13'))");
  t.home = () => t.py("r = sorted(f for f in os.listdir('/opfs/home') if f.endswith('.blend') or f.startswith('render_'))");
  t.hide = async () => { const n = t.lines.length; await page.evaluate(() => { Object.defineProperty(document, "hidden", { configurable: true, get: () => true }); document.dispatchEvent(new Event("visibilitychange")); });
    const ok = await until(() => t.lines.slice(n).some((l) => /^AUTOSAVE hidden/.test(l)), 8); await page.evaluate(() => { delete document.hidden; }); await wait(300); return !!ok; };
  return t;
}
