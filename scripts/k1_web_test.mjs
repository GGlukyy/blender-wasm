// K1: run scripts/k1_inv.py inside web Blender (Q selects build: cycles=0 = lean, default = PC) and write the JSON.
// Arg1 = output file name (written next to this script), Arg2 = python script (default k1_inv.py). Prints K1WEB summary line.
const { chromium } = await import(process.env.PW || "playwright");
const fs = await import("node:fs");
const out = process.argv[2] || "k1_web.json";
const py = fs.readFileSync(new URL("./" + (process.argv[3] || "k1_inv.py"), import.meta.url), "utf8");
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, py);
const parts = {}; let total = -1;
page.on("console", (m) => { const t = m.text(); const r = /^K1INV (\d+)\/(\d+) ([\s\S]*)$/.exec(t); if (r) { parts[+r[1]] = r[3]; total = +r[2]; } else if (/Traceback|Error/.test(t)) console.log("CONSOLE " + t.slice(0, 300)); });
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await page.goto("http://localhost:5173/?tel=0" + (process.env.Q ? "&" + process.env.Q : ""), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
for (let i = 0; i < 120 && !(await page.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await wait(1000);
await page.getByRole("button", { name: /Launch Blender/ }).click();
for (let i = 0; i < 300 && !(total > 0 && Object.keys(parts).length === total); i++) await wait(1000);
if (total > 0 && Object.keys(parts).length === total) {
  const s = Array.from({ length: total }, (_, i) => parts[i]).join("");
  fs.writeFileSync(out, s); const d = JSON.parse(s);
  console.log("K1WEB " + out + " " + (Object.keys(d).length > 40 ? Object.keys(d).length + " keys" : JSON.stringify(Object.fromEntries(Object.entries(d).map(([k, v]) => [k, Array.isArray(v) || typeof v === "object" ? Object.keys(v).length : v])))));
} else console.log("K1WEB FAIL got " + Object.keys(parts).length + "/" + total);
await browser.close();
