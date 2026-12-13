// L7 (13. 12.): record the README demo. Headless Chrome (real GPU, Q1), CDP screencast -> JPEG frames + timestamps + phase marks.
// scripts/demo_make.sh turns them into docs/media/demo.gif/.mp4 (browser frame, loading sped up). node demo_record_test.mjs <outdir> [url]
const { chromium } = await import(process.env.PW || "playwright");
const fs = await import("node:fs");
const [out, base = "http://localhost:5173/?cycles=0"] = process.argv.slice(2);
fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
/* Python poller: the page writes /tmp/cmd.py, Blender execs it (so the demo can switch shading etc. without header coordinates). */
const expr = `import bpy
import os
def _poll():
    p = '/tmp/cmd.py'
    if os.path.exists(p):
        src = open(p).read(); os.remove(p)
        try: exec(src, {'bpy': bpy})
        except Exception as e: print('DEMOCMD ERR', e)
    return 0.3
bpy.app.timers.register(_poll, first_interval=3.0, persistent=True)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1300,800"] });
const page = await (await browser.newContext({ viewport: { width: 1280, height: 720 } })).newPage();
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
await page.addInitScript(() => { try { localStorage.setItem("ui_lang", "en"); } catch {} });
const cdp = await page.context().newCDPSession(page);
const frames = []; let n = 0, phase = "splash"; const marks = [];
cdp.on("Page.screencastFrame", async (f) => {
  const name = `f${String(n++).padStart(5, "0")}.jpg`;
  fs.writeFileSync(`${out}/${name}`, Buffer.from(f.data, "base64"));
  frames.push({ name, t: f.metadata.timestamp, phase });
  cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
});
const mark = (p) => { phase = p; marks.push({ p, at: frames.length }); console.log("DEMO phase", p, "frames", frames.length); };
await page.goto(base, { waitUntil: "load" });
await cdp.send("Page.startScreencast", { format: "jpeg", quality: 85, maxWidth: 1280, maxHeight: 720, everyNthFrame: 1 });
await wait(3500);                                              /* launcher */
await page.locator("#gpu-ack").check({ timeout: 1500 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).hover(); await wait(700);
mark("loading");
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(500); }
await wait(7000); await page.keyboard.press("Escape");
mark("blender"); await wait(2500);
const box = await page.locator("#canvas").boundingBox();
const cx = box.x + box.width * 0.5, cy = box.y + box.height * 0.5;
const py = async (code) => { await page.evaluate((c) => window.Module.FS.writeFile("/tmp/cmd.py", c), code); await wait(900); };
await page.mouse.move(cx, cy, { steps: 6 }); await wait(500);
/* replace the cube with Suzanne (Python: Shift+A search was not reliable) */
await py("bpy.data.objects.remove(bpy.data.objects['Cube'])"); await wait(1200);
await py("bpy.ops.mesh.primitive_monkey_add(location=(0, 0, 0))"); await wait(1500);
await page.mouse.move(cx, cy); await page.keyboard.press("NumpadDecimal"); await wait(2000);   /* View Selected */
/* orbit with the middle mouse button */
await page.mouse.move(cx, cy); await page.mouse.down({ button: "middle" });
for (let i = 0; i < 40; i++) { await page.mouse.move(cx + i * 5, cy - i * 0.3); await wait(40); }
await page.mouse.up({ button: "middle" }); await wait(1200);
await py("bpy.ops.object.shade_smooth()");
await page.keyboard.press("Control+2"); await wait(2500);       /* Subdivision Surface level 2 */
/* Material Preview */
await py(`for a in bpy.context.window.screen.areas:
    if a.type == 'VIEW_3D':
        a.spaces[0].shading.type = 'MATERIAL'`);
await wait(9000);
await page.mouse.move(cx, cy); await page.mouse.down({ button: "middle" });
for (let i = 0; i < 60; i++) { await page.mouse.move(cx - i * 4, cy); await wait(40); }
await page.mouse.up({ button: "middle" }); await wait(2500);
await cdp.send("Page.stopScreencast");
fs.writeFileSync(`${out}/frames.json`, JSON.stringify({ frames, marks }));
console.log("DEMO frames", frames.length, "dur", (frames.at(-1).t - frames[0].t).toFixed(1), "s");
await browser.close();
