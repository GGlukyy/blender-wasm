// L2b: with a Czech browser the LAUNCHER is Czech (control), but everything the shell shows WHILE BLENDER RUNS is English:
// key bar (+ titles), Files panel, file-browser bar, saved note, memory HUD. Lean sim iPad, touch=1.
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const CS = /[ěščřžýáíéúůťďňĚŠČŘŽÝÁÍÉÚŮŤĎŇ]/;
const expr = `import bpy, sys
def area():
    w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height)
    return w, a, [r for r in a.regions if r.type == 'WINDOW'][0]
st = {'i': 0}
def step():
    st['i'] += 1; i = st['i']
    w, a, r = area()
    if i == 1:
        bpy.ops.wm.save_as_mainfile(filepath='/home/web_user/l2b.blend'); print('L2BSTEP saved')
    elif i == 2:
        with bpy.context.temp_override(window=w, area=a, region=r): bpy.ops.import_scene.gltf('INVOKE_DEFAULT')
        print('L2BSTEP browser')
    else:
        print('L2BSTEP done'); sys.stdout.flush(); return None
    sys.stdout.flush(); return 6.0
bpy.app.timers.register(step, first_interval=5.0)`;
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950", "--lang=cs-CZ"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 }, locale: "cs-CZ" });
const page = await ctx.newPage();
const steps = [];
page.on("console", (m) => { const t = m.text(); const i = t.indexOf("L2BSTEP"); if (i >= 0) steps.push(t.slice(i + 8).trim()); });
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.goto("http://localhost:5173/?touch=1&" + Q, { waitUntil: "load" });
await new Promise(r => setTimeout(r, 1500));
const launcher = await page.evaluate(() => document.body.innerText);
let bad = 0;
const check = (n, ok, info) => { if (!ok) bad++; console.log(`L2B ${n} ${info} ${ok ? "ok" : "BAD"}`); };
check("launcher_is_czech", CS.test(launcher), "lang=" + (await page.evaluate(() => document.documentElement.lang)));
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender|Spustit/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await new Promise(r => setTimeout(r, 1000)); }
const wait = (ms) => new Promise(r => setTimeout(r, ms));
const scan = async (tag) => {
  const found = await page.evaluate((src) => {
    const re = new RegExp(src); const out = [];
    for (const el of document.querySelectorAll("body *")) {
      if (el.closest("#splash, #launcher, script, style, noscript")) continue;
      const cs = getComputedStyle(el); if (cs.display === "none" || cs.visibility === "hidden") continue;
      const own = [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(" ");
      for (const t of [own, el.title || "", el.getAttribute("aria-label") || "", el.placeholder || ""]) if (re.test(t)) out.push((el.id || el.tagName) + ": " + t.trim().slice(0, 80));
    }
    return out;
  }, CS.source);
  check("no_czech_" + tag, found.length === 0, found.length ? JSON.stringify(found.slice(0, 4)) : "clean");
};
for (let i = 0; i < 60 && !steps.includes("saved"); i++) await wait(500);
await wait(1500); await scan("after_save");
for (let i = 0; i < 60 && !steps.includes("browser"); i++) await wait(500);
await wait(2500); await scan("file_browser");
await page.keyboard.press("Escape"); await wait(800);
const files = page.locator("#touchbar button", { hasText: "📁" }).first();
if (await files.count()) { await files.click().catch(() => {}); await wait(1200); await scan("files_panel"); }
else check("files_button", false, "no 📁 in #touchbar");
console.log(bad ? "L2B FAIL" : "L2B PASS");
await browser.close();
