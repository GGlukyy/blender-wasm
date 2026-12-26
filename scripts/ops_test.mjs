// Spustí scripts/ops_test.py uvnitř web Blenderu a vypíše řádky OPS. node ops_test.mjs
import { appendFileSync, readFileSync, writeFileSync, existsSync } from "node:fs";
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
const lines = []; if (process.env.OPS_LIVE) { writeFileSync(process.env.OPS_LIVE, ""); const p = lines.push.bind(lines); lines.push = (l) => { appendFileSync(process.env.OPS_LIVE, l + "\n"); return p(l); }; } /* see where it is */
let done = false, dead = false;
/* SEEDMISS = live WGSL translations (seed holes); SEEDOUT=1 exports them to out/ops_seed.json (h87_subdiv_win.sh merges it) */
let miss = 0; const exported = new Map();
page.on("console", (m) => { const t = m.text(); if (t.startsWith("WGSL_MISS ")) miss++; else if (t.startsWith("WGSL_EXPORT ")) { miss++; const [k, v] = JSON.parse(t.slice(12)); exported.set(k, v); } });
page.on("console", (m) => { const t = m.text(); const i = t.indexOf("OPS"); if (t.includes("WGPU_FILM") || process.env.OPS_ALL) lines.push(t.slice(0, +(process.env.OPS_LINE || 160))); if (i >= 0) { lines.push(t.slice(i)); const sm = t.slice(i).match(/^OPS shot (\S+)/); if (process.env.OPS_SHOTDIR && !page.__splash) { page.__splash = 1; page.mouse.move(700, 400).then(() => page.keyboard.press("Escape")).then(() => page.mouse.move(1300, 842)).catch(() => {}); } if (sm && process.env.OPS_SHOTDIR) page.screenshot({ path: process.env.OPS_SHOTDIR + "/" + sm[1] + ".png" }).catch(() => {}); if (t.includes("OPS_DONE")) done = true; } });
/* A WebGPU validation error drops the whole frame (the old picture stays): every test fails on it. Draws skipped by the backend are listed too. */
const gpuErr = []; let gpuErrN = 0;
page.on("console", (m) => { const t = m.text(); if (/WGPU_UNCAPTURED|WGPU_BG (unresolved|ALIAS-SKIP)/.test(t)) { gpuErrN++; if (gpuErr.length < 3) gpuErr.push(t.replace(/\s+/g, " ").slice(0, 300)); } });
if (existsSync("capenv.json")) { const env = JSON.parse(readFileSync("capenv.json", "utf8")); await page.addInitScript((e) => { window.__CAPENV = e; }, env); }
if (process.env.SEEDOUT) await page.addInitScript(() => { window.__CAPENV = { ...(window.__CAPENV || {}), WGPU_WGSL_EXPORT: "1" }; });
if (process.env.OPS_HEAP) await page.addInitScript(() => { new BroadcastChannel("blender-perf").addEventListener("message", (e) => { if (e.data && e.data.heap_used_mb) window.__PU = Math.round(e.data.heap_used_mb); }); });
if (process.env.OPS_HEAP) page.on("console", async (m) => { const t = m.text(); if (t.startsWith("OPS now")) { const h = await page.evaluate(() => [window.__HEAP_MB__ || 0, window.__PU || 0]).catch(() => 0); lines.push("OPS heap " + t.slice(8) + " " + h); } });
page.on("pageerror", (e) => { lines.push("PAGEERR " + (e.stack || e.message)); if (/memory access out of bounds|unreachable|table index|Aborted|null function/.test(e.message)) setTimeout(() => { lines.push("OPS_DEAD " + e.message); dead = true; }, 3000); });
/* scripts/vclib.py: "OPS want <x>" = picture when nothing compiles any more and the view had 4 s to converge, then /tmp/vc_ok lets the script go on. */
page.on("console", async (m) => { const w = m.text().match(/^OPS want (\S+)/); if (!w || !process.env.OPS_SHOTDIR) return;
  const pend = () => page.evaluate(() => window.Module._blender_web_pipelines_pending ? window.Module._blender_web_pipelines_pending() : 0).catch(() => 0);
  let calm = 0; const t0 = Date.now(); while (calm < 8 && Date.now() - t0 < 90000) { calm = (await pend()) ? 0 : calm + 1; await new Promise((r) => setTimeout(r, 500)); }
  await page.screenshot({ path: process.env.OPS_SHOTDIR + "/" + w[1] + ".png" }).catch(() => {}); lines.push("OPS shot " + w[1]); await page.evaluate(() => window.__fsw("/tmp/vc_ok", "1")).catch(() => {}); });
/* OPS_BARGS: další argumenty Blenderu před --python-expr (např. "--debug-memory", "--threads 1"); OPS_MAXS: strop čekání v s (výchozí 280). */
await page.addInitScript((a) => { window.__BARGS = [...a.extra, "--python-expr", a.expr]; }, { extra: (process.env.OPS_BARGS || "").split(" ").filter(Boolean), expr });
await page.goto("http://localhost:5173/" + (process.env.Q ? "?" + process.env.Q : ""), { waitUntil: "load" });
if (process.env.OPS_SHOTDIR || process.env.OPS_SHOT) await page.addStyleTag({ content: "#export-bar { visibility: hidden }" }); /* pictures of Blender, the bar of the page (files a test wrote) would cover it */
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < +(process.env.OPS_MAXS || 280) && !done && !dead; i++) await new Promise(r => setTimeout(r, 1000));
if (process.env.OPS_SHOT) { await page.mouse.move(700, 612); await page.keyboard.press("Escape"); await new Promise(r => setTimeout(r, 1000)); await page.keyboard.press("Escape"); await new Promise(r => setTimeout(r, 1000)); await page.mouse.move(150, 700, { steps: 10 }); await new Promise(r => setTimeout(r, 2500)); await page.mouse.move(160, 710); await new Promise(r => setTimeout(r, 1500)); }
if (process.env.OPS_SHOT) await page.screenshot({ path: process.env.OPS_SHOT });
lines.forEach(l => console.log(l));
if (!done) console.log("OPS_TIMEOUT");
if (gpuErrN) { console.log("OPS gpu_errors FAIL " + gpuErrN + "x, first:"); gpuErr.forEach((t) => console.log("  " + t)); }
console.log("SEEDMISS " + miss); if (process.env.SEEDOUT) writeFileSync("out/ops_seed.json", JSON.stringify([...exported.entries()]));
writeFileSync("out/ops_result.txt", lines.join("\n"));
await browser.close();
