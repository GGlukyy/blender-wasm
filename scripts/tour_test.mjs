// B1: spustí prohlídku `?auto=tour&tel=1` v Chrome na PC a vypíše kroky. Q = další dotaz (např. webkit_sim=1, tourpart=edit,gp).
const { chromium } = await import(process.env.PW || "playwright");
const Q = (process.env.Q || "").replace(/"/g, "");
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
/* SEEDOUT=1: export every live WGSL translation (WGPU_WGSL_EXPORT) to out/tour_seed.json (scripts/tour_seed.sh merges it) */
const exported = new Map();
if (process.env.SEEDOUT) await page.addInitScript(() => { window.__CAPENV = { ...(window.__CAPENV || {}), WGPU_WGSL_EXPORT: "1" }; });
page.on("console", (m) => { const t = m.text(); if (t.startsWith("WGSL_EXPORT ")) { const [k, v] = JSON.parse(t.slice(12)); exported.set(k, v); } });
let done = null, errors = 0; const bad = []; let steps = 0, lostStep = "";
/* B3d: DESTROY_AT=<krok> = po tom kroku shodit GPU proces (CDP); prohlídka musí skončit krokem "GPU LOST" */
const DA = process.env.DESTROY_AT || "";
const destroyDev = async () => { const cdp = await browser.newBrowserCDPSession(); await cdp.send("Browser.crashGpuProcess").catch(() => {}); console.log("GPU_CRASHED"); }; /* workery z ?auto Playwright nevidí */
let miss = 0, missAt = 0; const missSteps = []; /* 13. 12.: live WGSL translations per step (seed holes = first-use stalls on iPad) */
page.on("console", (m) => { const t = m.text(); let i;
  if (t.startsWith("WGSL_MISS ") || t.startsWith("WGSL_EXPORT ")) miss++;
  if ((i = t.indexOf("TOUR_STEP ")) >= 0) { if (miss > missAt) { missSteps.push(JSON.parse(t.slice(i + 10)).name + ":" + (miss - missAt)); missAt = miss; } const r = JSON.parse(t.slice(i + 10)); steps++;
    const p = !r.ok || r.blank || r.nerr; if (p) bad.push(r);
    if (DA && r.name === DA) destroyDev(); if (String(r.err).startsWith("GPU LOST")) lostStep = r.name;
    console.log(`${p ? "PROBLEM" : "ok"} ${r.name} ${r.ms} ms std=${r.std}${r.err ? " ERR " + r.err : ""}${r.nerr ? " GPU(" + r.nerr + ") " + r.gpuerrs[0] : ""}`); }
  if ((i = t.indexOf("TOUR_DONE")) >= 0) done = t.slice(i);
  if (!t.startsWith("WGSL_EXPORT ") && /RuntimeError|abort\(|unreachable|memory access/i.test(t)) { errors++; console.log("ERR " + t.slice(0, 200)); } });
page.on("pageerror", (e) => { errors++; console.log("PAGEERROR " + e.message.slice(0, 200)); });
await page.goto("http://localhost:5173/?auto=tour&tel=1" + (Q ? "&" + Q : ""), { waitUntil: "load" });
for (let i = 0; i < 2400 && !done && (DA || !errors); i++) await wait(1000);
await wait(2500); /* telemetrie doputuje */
console.log(done || "NEDOBĚHLO");
console.log(`TOUR_MISS ${miss} ${missSteps.join(" ")}`);
if (process.env.SEEDOUT) { (await import("node:fs")).writeFileSync("out/tour_seed.json", JSON.stringify([...exported.entries()])); console.log(`TOUR_SEED exported ${exported.size}`); }
console.log(`RESULT steps=${steps} problem=${bad.length} errors=${errors} done=${!!done}`);
await browser.close();
if (DA) { const ok = !!done && /hung=true/.test(done) && !!lostStep && bad.length === 1;
  console.log(`${ok ? "PASS" : "FAIL"} tour lost: destroy po ${DA}, GPU LOST v kroku '${lostStep}', problem=${bad.length}, ${done}`); process.exit(ok ? 0 : 1); }
process.exit(done && !bad.length && !errors ? 0 : 1);
