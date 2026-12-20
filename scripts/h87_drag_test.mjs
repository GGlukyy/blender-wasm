// Spustí scripts/ops_test.py uvnitř web Blenderu a vypíše řádky OPS. node ops_test.mjs
import { readFileSync, writeFileSync, existsSync } from "node:fs";
const { chromium } = await import(process.env.PW || "playwright");
const py = readFileSync(process.env.OPS_PY || "ops_test.py", "utf8");
const b64 = Buffer.from(py).toString("base64");
/* OPS_PRE: Python úryvek vykonaný do stejných globals před skriptem (např. "RNA_ROOTS='view_layer,world'" pro rna_sweep_test.py). */
const pre = Buffer.from(process.env.OPS_PRE || "").toString("base64");
const expr = `import base64, bpy
def _run():
    g = {'__name__': 'ops'}
    exec(base64.b64decode('${pre}').decode(), g)
    exec(compile(base64.b64decode('${b64}').decode(), 'ops_test.py', 'exec'), g)
    return None
bpy.app.timers.register(_run, first_interval=6.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
const lines = []; let done = false;
page.on("console", (m) => { const t = m.text(); const i = t.indexOf("OPS"); if (t.includes("WGPU_FILM") || process.env.OPS_ALL) lines.push(t.slice(0, +(process.env.OPS_LINE || 160))); if (i >= 0) { lines.push(t.slice(i)); const sm = t.slice(i).match(/^OPS shot (\S+)/); if (process.env.OPS_SHOTDIR && !page.__splash) { page.__splash = 1; page.mouse.move(700, 400).then(() => page.keyboard.press("Escape")).then(() => page.mouse.move(1300, 842)).catch(() => {}); } if (sm && process.env.OPS_SHOTDIR) page.screenshot({ path: process.env.OPS_SHOTDIR + "/" + sm[1] + ".png" }).catch(() => {}); if (t.includes("OPS_DONE")) done = true; } });
if (existsSync("capenv.json")) { const env = JSON.parse(readFileSync("capenv.json", "utf8")); await page.addInitScript((e) => { window.__CAPENV = e; }, env); }
page.on("pageerror", (e) => lines.push("PAGEERR " + (e.stack || e.message)));
/* OPS_BARGS: další argumenty Blenderu před --python-expr (např. "--debug-memory", "--threads 1"); OPS_MAXS: strop čekání v s (výchozí 280). */
await page.addInitScript((a) => { window.__BARGS = [...a.extra, "--python-expr", a.expr]; }, { extra: (process.env.OPS_BARGS || "").split(" ").filter(Boolean), expr });
await page.goto("http://localhost:5173/" + (process.env.Q ? "?" + process.env.Q : ""), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
/* H87 drag driver: wait for 'OPS h87 ready', then real mouse: R on bone (pose), MMB orbit, G on mesh (object). */
const until = async (re, s = 240) => { for (let i = 0; i < s * 4; i++) { if (lines.some(l => re.test(l))) return true; await new Promise(r => setTimeout(r, 250)); } return false; };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const touch = (p) => page.evaluate((p) => window.Module.FS.writeFile(p, "1"), p);
const C = { x: 520, y: 330 };
const circle = async (ms) => { const t0 = Date.now(); for (let i = 0; Date.now() - t0 < ms; i++) { await page.mouse.move(C.x + 120 * Math.cos(i / 15), C.y + 80 * Math.sin(i / 15)); await sleep(8); } };
if (await until(/OPS h87 ready/)) {
  await sleep(1500); await page.mouse.move(C.x, C.y); await page.keyboard.press("Escape"); await sleep(1500);
  await page.mouse.move(C.x + 120, C.y); await sleep(500); await page.keyboard.press("r"); await sleep(300); await circle(4000); await page.keyboard.press("Escape"); await sleep(1500);
  await page.mouse.move(C.x + 120, C.y); await page.keyboard.press("g"); await sleep(300); await circle(4000); await page.keyboard.press("Escape"); await sleep(1500);
  await page.mouse.move(C.x, C.y); await page.mouse.down({ button: "middle" }); await circle(3000); await page.mouse.up({ button: "middle" }); await sleep(1500);
  await touch("/tmp/h87_obj");
  if (await until(/OPS h87 objmode/, 20)) { await sleep(1500); await page.mouse.move(C.x + 120, C.y); await page.keyboard.press("g"); await sleep(300); await circle(4000); await page.keyboard.press("Escape"); await sleep(1500); }
  await touch("/tmp/h87_done");
}
for (let i = 0; i < +(process.env.OPS_MAXS || 280) && !done; i++) await new Promise(r => setTimeout(r, 1000));
if (process.env.OPS_SHOT) { await page.mouse.move(700, 612); await page.keyboard.press("Escape"); await new Promise(r => setTimeout(r, 1000)); await page.keyboard.press("Escape"); await new Promise(r => setTimeout(r, 1000)); await page.mouse.move(150, 700, { steps: 10 }); await new Promise(r => setTimeout(r, 2500)); await page.mouse.move(160, 710); await new Promise(r => setTimeout(r, 1500)); }
if (process.env.OPS_SHOT) await page.screenshot({ path: process.env.OPS_SHOT });
lines.forEach(l => console.log(l));
if (!done) console.log("OPS_TIMEOUT");
writeFileSync("out/ops_result.txt", lines.join("\n"));
await browser.close();
