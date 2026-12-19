// G5: iPad text fields: while the hidden soft-keyboard sink (#kbd-input) has focus, Cmd+A / Cmd+C must work as Ctrl
// in Blender's field, Tab must not move the browser focus away, and a paste from the iOS callout (paste event +
// input "insertFromPaste", no keydown) must land in the field. F2 rename popup on the active object.
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const expr = `import bpy, sys
def probe():
    o = bpy.context.view_layer.objects.active
    print('G5PROBE name=%s clip=%s' % (o.name if o else '-', bpy.context.window_manager.clipboard[:20].replace(' ', '_') or '-')); sys.stdout.flush()
    return 0.25
bpy.app.timers.register(probe, first_interval=3.0)`;
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 } });
const page = await ctx.newPage();
let last = "";
page.on("console", (m) => { const t = m.text(); const i = t.indexOf("G5PROBE"); if (i >= 0) last = t.slice(i + 8); });
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.goto("http://localhost:5173/?touch=1&" + Q, { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await new Promise(r => setTimeout(r, 1000)); }
const wait = (ms) => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120 && !last; i++) await wait(500);
await wait(4000); await page.keyboard.press("Escape"); await wait(800);
const cdp = await ctx.newCDPSession(page);
const box = await page.locator("#canvas").boundingBox();
const X = box.x + 560, Y = box.y + 420;
const tap = async (x, y) => { await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y, id: 1 }] }); await wait(60); await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }); };
let bad = 0;
const check = (n, ok, info) => { if (!ok) bad++; console.log(`G5 ${n} ${info} ${ok ? "ok" : "BAD"}`); };
const P = () => { const m = last.match(/name=(\S+) clip=(\S+)/); return { name: m[1], clip: m[2] }; };
const focusId = () => page.evaluate(() => (document.activeElement && document.activeElement.id) || document.activeElement.tagName);
await page.mouse.move(X, Y); await wait(300); await page.keyboard.press("F2"); await wait(1200);
await tap(X, Y); await wait(1500);   /* tap in the (already editing) name field → soft keyboard sink gets focus */
const f0 = await focusId();
check("sink_focused", f0 === "kbd-input", "activeElement=" + f0);
await page.keyboard.press("Meta+A"); await wait(300);
await page.keyboard.type("Foo", { delay: 60 }); await wait(400);
await page.keyboard.press("Meta+A"); await wait(300); await page.keyboard.press("Meta+C"); await wait(800);
check("cmd_a_type_cmd_c", P().clip === "Foo", "clipboard=" + P().clip);
await page.keyboard.press("Meta+A"); await wait(300);
await page.evaluate(() => { const i = document.getElementById("kbd-input"); if (!i) return;
  const dt = new DataTransfer(); dt.setData("text/plain", "Bar");
  i.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true }));
  i.dispatchEvent(new InputEvent("input", { inputType: "insertFromPaste", bubbles: true })); });
await wait(1200);
await page.keyboard.press("Enter"); await wait(1200);
let p = P();
check("callout_paste", p.name === "Bar", `name=${p.name} clip=${p.clip}`);
/* Tab: Blender ends the rename (its own behaviour) and the sink is lowered; the browser must not move focus to another page element. */
await page.mouse.move(X, Y); await wait(300); await page.keyboard.press("F2"); await wait(1200); await tap(X, Y); await wait(1500);
await page.keyboard.press("Tab"); await wait(800);
const f1 = await page.evaluate(() => { const a = document.activeElement; return a ? (a.id || a.tagName) : "-"; });
check("tab_no_browser_focus_move", ["kbd-input", "BODY", "canvas"].includes(f1), "activeElement after Tab=" + f1);
console.log(bad ? "G5 FAIL" : "G5 PASS");
await browser.close();
