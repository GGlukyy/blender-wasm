// T9f (19. 12.): hardware keyboard → the ⌨ pill opens a COMPACT bar with only the keys an iPad keyboard lacks
// (Esc, Home, numpad views, forward Del, F2/F3/F12, sticky Ctrl, ⌨… = full bar, ▾ = pill). Each numpad key must reach
// Blender as that key (view direction / perspective / camera / local view / zoom checked from Python).
// Also ⚙ "Keyboard without numpad" on the launcher → Blender pref inputs.use_emulate_numpad = True.
// Output T9F <step> ok|BAD + T9F PASS|FAIL. Q = page query (default lean sim iPad).
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const expr = `import bpy, sys
def _st():
    try:
        w = bpy.context.window_manager.windows[0]
        a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height)
        s = a.spaces.active; r = s.region_3d
        from mathutils import Vector
        d = r.view_rotation @ Vector((0, 0, -1))
        print('T9FST dir=%d,%d,%d persp=%s dist=%.3f local=%d objs=%d emu=%d' % (round(d.x), round(d.y), round(d.z), r.view_perspective,
              r.view_distance, s.local_view is not None, len(bpy.context.view_layer.objects), bpy.context.preferences.inputs.use_emulate_numpad))
        sys.stdout.flush()
    except Exception as e: print('T9FST ERR', e)
    return 0.3
bpy.app.timers.register(_st, first_interval=2.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 }, hasTouch: true });
const page = await ctx.newPage();
let st = null;
page.on("console", (m) => { const t = m.text(); const i = t.indexOf("T9FST dir="); if (i >= 0) st = t.slice(i + 6); });
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
const wait = (ms) => new Promise(r => setTimeout(r, ms));
let bad = 0;
const check = (name, ok, info) => { if (!ok) bad++; console.log(`T9F ${name} ${info || ""} ${ok ? "ok" : "BAD"}`); };
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.goto("http://localhost:5173/?touch=1&hwkbd=1&" + Q, { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
/* ⚙ Settings ▸ Keyboard without numpad */
await page.locator("#sp-btn-set").click(); await wait(300);
await page.locator("#emu-numpad").check();
check("emu_option_saved", (await page.evaluate(() => localStorage.getItem("emu_numpad"))) === "1");
await page.keyboard.press("Escape").catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
await wait(4000);
const S = async () => { st = null; for (let i = 0; i < 20 && !st; i++) await wait(150); const m = /dir=(\S+) persp=(\S+) dist=(\S+) local=(\d) objs=(\d+) emu=(\d)/.exec(st || ""); return m ? { dir: m[1], persp: m[2], dist: +m[3], local: +m[4], objs: +m[5], emu: +m[6] } : {}; };
const vis = () => page.evaluate(() => { const d = (id) => { const e = document.getElementById(id); return !!e && getComputedStyle(e).display !== "none"; };
  return { bar: d("touchbar"), pill: d("touchbar-pill"), hw: d("touchbar-hw") }; });
check("emu_pref_in_blender", (await S()).emu === 1, JSON.stringify(st));
/* hardware key on the canvas → pill (T9b), pill → compact bar */
await page.mouse.move(600, 400); await page.keyboard.press("Escape"); await wait(600);
let v = await vis(); check("hw_key_pill", !v.bar && v.pill && !v.hw, JSON.stringify(v));
await page.locator("#touchbar-pill").tap(); await wait(600);
v = await vis(); check("pill_opens_compact", !v.bar && !v.pill && v.hw, JSON.stringify(v));
const labels = await page.locator("#touchbar-hw button").allTextContents();
const want = ["Esc", "⌂", "N.", "N0", "N1", "N3", "N7", "N5", "N/", "N+", "N−", "Del", "F2", "F3", "F12", "Ctrl", "⌨…", "▾"];
check("compact_keys", JSON.stringify(labels) === JSON.stringify(want), JSON.stringify(labels));
const one = (h) => page.locator("#touchbar-hw button", { hasText: new RegExp("^" + h.replace(/[.+/]/g, "\\$&") + "$") }).tap();
const tapS = async (h) => { await one(h); await wait(900); return S(); };
/* the compact bar stays while the hardware keyboard is used */
await page.mouse.move(600, 400); await page.keyboard.press("Escape"); await wait(500);
v = await vis(); check("compact_stays_on_hw_key", v.hw && !v.pill, JSON.stringify(v));
let s = await tapS("N7"); check("N7_top", s.dir === "0,0,-1", JSON.stringify(s));
await one("Ctrl"); s = await tapS("N7"); await one("Ctrl"); check("Ctrl_N7_bottom", s.dir === "0,0,1", JSON.stringify(s));
s = await tapS("N1"); check("N1_front", s.dir === "0,1,0", JSON.stringify(s));
s = await tapS("N3"); check("N3_right", s.dir === "-1,0,0", JSON.stringify(s));
const p0 = s.persp; s = await tapS("N5"); check("N5_persp_toggle", s.persp !== p0 && /PERSP|ORTHO/.test(s.persp), p0 + "→" + s.persp);
const d0 = s.dist; s = await tapS("N+"); check("Nplus_zoom_in", s.dist < d0, d0 + "→" + s.dist);
const d1 = s.dist; s = await tapS("N−"); check("Nminus_zoom_out", s.dist > d1, d1 + "→" + s.dist);
s = await tapS("N/"); check("Nslash_local_on", s.local === 1, JSON.stringify(s));
s = await tapS("N/"); check("Nslash_local_off", s.local === 0, JSON.stringify(s));
for (let i = 0; i < 4; i++) await tapS("N+");
const d2 = (await S()).dist; s = await tapS("⌂"); check("Home_view_all", Math.abs(s.dist - d2) > 0.01, d2 + "→" + s.dist);
const d3 = s.dist; s = await tapS("N."); check("Ndot_view_selected", Math.abs(s.dist - d3) > 0.01, d3 + "→" + s.dist);
s = await tapS("N0"); check("N0_camera", s.persp === "CAMERA", JSON.stringify(s));
const o0 = s.objs; s = await tapS("Del"); check("Del_deletes_selected", s.objs === o0 - 1, o0 + "→" + s.objs);
/* ⌨… → full bar; its ▾ → pill; pill → compact again; compact ▾ → pill */
await one("⌨…"); await wait(500); v = await vis(); check("full_from_compact", v.bar && !v.hw && !v.pill, JSON.stringify(v));
await page.locator("#touchbar button", { hasText: "▾" }).tap(); await wait(500); v = await vis(); check("full_collapse_pill", !v.bar && !v.hw && v.pill, JSON.stringify(v));
await page.locator("#touchbar-pill").tap(); await wait(500); v = await vis(); check("pill_compact_again", v.hw && !v.bar, JSON.stringify(v));
await one("▾"); await wait(500); v = await vis(); check("compact_collapse_pill", !v.hw && !v.bar && v.pill, JSON.stringify(v));
if (process.env.T9FSHOT) { await page.locator("#touchbar-pill").tap(); await wait(500); await page.screenshot({ path: "out/t9f_compact.png" }); }
console.log("T9F " + (bad ? "FAIL" : "PASS"));
await browser.close();
