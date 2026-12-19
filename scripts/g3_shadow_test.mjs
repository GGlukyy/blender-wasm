// G3: runs g3_shadow_test.py and samples heap_used_mb (+ tex_mb) 6 s after each stage.
import { readFileSync } from "node:fs";
import { chromium } from "playwright-core";
const py = Buffer.from(readFileSync("g3_shadow_test.py", "utf8")).toString("base64");
const expr = `import base64\nexec(compile(base64.b64decode('${py}').decode(), 'g3', 'exec'), {'__name__': '__main__'})`;
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
let done = false; const pend = [];
page.on("console", (m) => { const t = m.text(); const i = t.indexOf("OPS g3"); if (i >= 0) { console.log(t.slice(i)); const s = t.slice(i).match(/^OPS g3 stage (\S+)/); if (s) pend.push(s[1]); } if (t.includes("OPS_DONE")) done = true; });
await page.addInitScript((a) => { window.__BARGS = ["--python-expr", a]; const bc = new BroadcastChannel("blender-perf"); bc.onmessage = (e) => { window.__g3perf = e.data; }; }, expr);
await page.goto("http://localhost:5173/?" + (process.env.Q || "cycles=0&webkit_sim=1&ipad=1"), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 900 && !done; i++) {
  await new Promise(r => setTimeout(r, 500));
  if (pend.length) { const n = pend.shift(); await new Promise(r => setTimeout(r, 6000)); const h = await page.evaluate(() => window.__g3perf || {}); console.log(`G3 ${n} heap_used_mb=${Math.round(h.heap_used_mb)} heap_mb=${Math.round(h.heap_mb)} tex_mb=${h.tex_mb}`); }
}
await browser.close();
