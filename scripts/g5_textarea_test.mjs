// G5 (19. 12.): a finger tap into the Text Editor / a 3D View with a Text object in Edit Mode raises the soft keyboard
// (hidden #kbd-input focused) and typed keys reach Blender; a tap in a normal 3D View (Object Mode) does not.
// C++ blender_web_text_area. Output G5T <step> ok|BAD + G5T PASS|FAIL. Q = page query (default lean sim iPad).
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const PY = `import bpy, os, sys
def _big():
    w = bpy.context.window_manager.windows[0]; return w, max(w.screen.areas, key=lambda a: a.width * a.height)
def _tick():
    try:
        if os.path.exists('/tmp/g5t_cmd.txt'):
            c = open('/tmp/g5t_cmd.txt').read().strip(); os.remove('/tmp/g5t_cmd.txt')
            w, a = _big()
            if c == 'text':
                a.type = 'TEXT_EDITOR'; t = bpy.data.texts.new('g5t'); a.spaces.active.text = t
            elif c == 'view3d':
                a.type = 'VIEW_3D'
            elif c == 'font':
                bpy.ops.object.text_add(location=(0, 0, 0)); o = bpy.context.view_layer.objects.active
                with bpy.context.temp_override(window=w, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0]): bpy.ops.object.mode_set(mode='EDIT')
            elif c == 'object':
                w, a = _big()
                with bpy.context.temp_override(window=w, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0]): bpy.ops.object.mode_set(mode='OBJECT')
        t = bpy.data.texts.get('g5t'); f = bpy.data.curves.get('Text')
        print('G5TST area=%s body=%s font=%s' % (_big()[1].type, (t.as_string() if t else '-').replace('\\n', '|')[:40], (f.body if f else '-')[:40]), flush=True)
    except Exception as e: print('G5TST ERR', e, flush=True)
    return 0.3
bpy.app.timers.register(_tick, first_interval=3.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 }, hasTouch: true });
const page = await ctx.newPage();
let st = "";
page.on("console", (m) => { const t = m.text(); const i = t.indexOf("G5TST "); if (i >= 0) st = t.slice(i); });
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, PY);
await page.goto("http://localhost:5173/?touch=1&" + Q, { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
const wait = (ms) => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
await wait(6000);
let bad = 0;
const check = (n, ok, info) => { if (!ok) bad++; console.log(`G5T ${n} ${info || ""} ${ok ? "ok" : "BAD"}`); };
const cdp = await ctx.newCDPSession(page);
const box = await page.locator("#canvas").boundingBox();
const tap = async (x, y) => { const P = { x: box.x + x, y: box.y + y, id: 0, radiusX: 4, radiusY: 4, force: 1 };
  await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [P] }); await wait(70);
  await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }); await wait(1100); };
const cmd = async (c) => { await page.evaluate((c) => window.Module.FS.writeFile("/tmp/g5t_cmd.txt", new TextEncoder().encode(c)), c); await wait(1500); };
const focus = () => page.evaluate(() => document.activeElement && document.activeElement.id);
const blur = () => page.evaluate(() => { const i = document.getElementById("kbd-input"); if (i) i.blur(); });
check("export_in_build", await page.evaluate(() => !!(window.Module && window.Module._blender_web_text_area)));
// 1) Object Mode 3D View: a tap does not raise the keyboard
await tap(560, 420);
check("view3d_no_kbd", (await focus()) !== "kbd-input", "focus=" + (await focus()));
// 2) Text Editor: tap → keyboard, typing lands in the text
await cmd("text");
await tap(560, 420);
check("text_editor_kbd", (await focus()) === "kbd-input", "focus=" + (await focus()) + " " + st);
await page.keyboard.type("abc"); await wait(1200);
check("text_editor_typed", /body=abc/.test(st), st);
await blur(); await cmd("view3d");
// 3) 3D Text in Edit Mode: tap → keyboard, typing edits the body
await cmd("font"); await wait(1000);
await tap(560, 420);
check("font_edit_kbd", (await focus()) === "kbd-input", "focus=" + (await focus()) + " " + st);
await page.keyboard.type("xy"); await wait(1200);
await blur(); await cmd("object"); await wait(600);   /* the body is written back when Edit Mode ends */
/* the tap also places the text cursor (it may land inside "Text"): both typed letters must be in the body */
const fb = (/font=(\S*)/.exec(st) || [])[1] || "";
check("font_edit_typed", [...fb].sort().join("") === [..."Textxy"].sort().join(""), st);
// 4) back in Object Mode: no keyboard again
await tap(560, 420);
check("object_mode_no_kbd", (await focus()) !== "kbd-input", "focus=" + (await focus()));
console.log("G5T " + (bad ? "FAIL" : "PASS"));
await browser.close();
