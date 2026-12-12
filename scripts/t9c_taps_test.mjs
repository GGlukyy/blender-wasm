// T9c (12. 12.): 2-finger tap = Undo, 3-finger tap = Redo (touch.js). Not after a real pinch/pan, not when held
// longer than a tap, not during a modal tool (G from the key bar). Probe = number of objects (Shift+D duplicate).
// Output T9C <step> ok|BAD + T9C PASS|FAIL. Q = page query (default lean sim iPad).
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const expr = `import bpy, os, sys
def _probe():
    p = '/tmp/t9ccmd'
    if os.path.exists(p):
        os.remove(p)
        w = bpy.context.window_manager.windows[0]
        a = [a for a in w.screen.areas if a.type == 'VIEW_3D'][0]
        with bpy.context.temp_override(window=w, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0]):
            bpy.ops.mesh.primitive_cube_add(location=(3, 0, 0))
    ob = bpy.context.view_layer.objects.active
    print('T9CPROBE n=%d loc=%.3f dist=%.3f' % (len(bpy.data.objects), ob.location.x if ob else -99,
        [a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == 'VIEW_3D'][0].spaces[0].region_3d.view_distance)); sys.stdout.flush()
    return 0.2
bpy.app.timers.register(_probe, first_interval=2.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 } });
const page = await ctx.newPage();
let last = "";
page.on("console", (m) => { const t = m.text(); const i = t.indexOf("T9CPROBE"); if (i >= 0) last = t.slice(i + 9); });
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.goto("http://localhost:5173/?touch=1&" + Q, { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await new Promise(r => setTimeout(r, 1000)); }
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await wait(4000); await page.keyboard.press("Escape"); await wait(1500);   /* close splash */
const cdp = await ctx.newCDPSession(page);
const box = await page.locator("#canvas").boundingBox();
const cx = box.x + 560, cy = box.y + 430;
const touch = (type, pts) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id, radiusX: 4, radiusY: 4, force: 1 })) });
const P = () => { const m = last.match(/n=(\d+) loc=([-\d.]+) dist=([-\d.]+)/); return { n: +m[1], loc: +m[2], dist: +m[3] }; };
const fingers = (n) => [[cx - 40, cy], [cx + 40, cy], [cx, cy - 50]].slice(0, n);
async function tap(n, holdMs = 80) {
  const f = fingers(n);
  for (let i = 1; i <= n; i++) { await touch("touchStart", f.slice(0, i)); await wait(15); }
  await wait(holdMs);
  await touch("touchEnd", []); await wait(1200);
}
let bad = 0;
const check = (name, ok, info) => { if (!ok) bad++; console.log(`T9C ${name} ${info} ${ok ? "ok" : "BAD"}`); };
const n0 = P().n;
/* real UI action = real undo step: Shift+D over the viewport, Esc keeps the duplicate in place */
await page.mouse.move(cx, cy - 120); await wait(300); await page.keyboard.press("Shift+D"); await wait(800); await page.keyboard.press("Escape"); await wait(1500);
const n1 = P().n;
check("cube_added", n1 === n0 + 1, `n ${n0}->${n1}`);
if (process.env.T9CDBG) { await page.locator("#touchbar button", { hasText: "↶" }).first().click(); await wait(1200); console.log("T9C dbg bar-undo n=" + P().n); await page.keyboard.press("Control+z"); await wait(1200); console.log("T9C dbg kbd-undo n=" + P().n); }
await tap(2);
check("2tap_undo", P().n === n0, `n=${P().n} want ${n0} taps=${await page.evaluate(() => window.__multiTaps)}`);
await tap(3);
check("3tap_redo", P().n === n1, `n=${P().n} want ${n1}`);
/* real pinch: view zooms, no undo */
const d0 = P().dist;
await touch("touchStart", [[cx - 40, cy], [cx + 40, cy]]); await wait(30);
for (let i = 1; i <= 20; i++) { const s = 40 + i * 4; await touch("touchMove", [[cx - s, cy], [cx + s, cy]]); await wait(16); }
await touch("touchEnd", []); await wait(1200);
check("pinch_no_undo", P().n === n1 && Math.abs(P().dist - d0) > 0.01, `n=${P().n} dist ${d0}->${P().dist}`);
/* 2 fingers held 700 ms = not a tap */
await tap(2, 700);
check("hold_no_undo", P().n === n1, `n=${P().n}`);
/* modal G from the key bar: 2-finger tap must not undo; Esc cancels G */
const l0 = P().loc;
await page.locator("#touchbar button", { hasText: /^G$/ }).first().click(); await wait(500);
await tap(2);
check("modal_no_undo", P().n === n1, `n=${P().n} armed=${JSON.stringify(await page.evaluate(() => window.__touchDebug && window.__touchDebug().modalArmed))}`);
await page.locator("#touchbar button", { hasText: /^Esc$/ }).first().click(); await wait(800);
check("after_modal_loc", Math.abs(P().loc - l0) < 1e-3, `loc ${l0}->${P().loc}`);
/* palm while the Pencil is down / just lifted: 2 resting fingers must not undo */
const pen = (type, x, y, buttons) => cdp.send("Input.dispatchMouseEvent", { type, x, y, button: type === "mouseMoved" && !buttons ? "none" : "left", buttons, pointerType: "pen", force: 0.5, clickCount: type === "mouseMoved" ? 0 : 1 });
const mtp = await page.evaluate(() => window.__multiTaps);
await pen("mouseMoved", box.x + 300, box.y + 700, 0); await pen("mousePressed", box.x + 300, box.y + 700, 1); await wait(100);
await tap(2);
await pen("mouseReleased", box.x + 300, box.y + 700, 0); await wait(300);
await tap(2); await wait(300);
const mtq = await page.evaluate(() => window.__multiTaps);
check("palm_with_pen", P().n === n1 && mtq === mtp, `n=${P().n} want ${n1} taps ${mtp}->${mtq}`);
await wait(1500);
/* toast shown on undo; the Pencil click above made a "Select" undo step → 2 undos back to before the duplicate */
const mt0 = await page.evaluate(() => window.__multiTaps);
await tap(2); await tap(2);
check("taps_after_pen", (await page.evaluate(() => window.__multiTaps)) === mt0 + 2, `taps ${mt0}->${await page.evaluate(() => window.__multiTaps)}`); const toastTxt = await page.evaluate(() => { const t = document.getElementById("touch-toast"); return t ? t.textContent : null; });
check("2tap_again_toast", P().n === n0 && /Undo/.test(toastTxt || ""), `n=${P().n} toast=${toastTxt}`);
console.log("T9C " + (bad ? "FAIL" : "PASS"));
await browser.close();
