// L6b (13. 12.): ⓘ "Clear data…" on the Pages build (service worker, no COOP/COEP from the server): after clearing the page
// must come back cross-origin isolated with Launch enabled and the SW cache refilled. node l6_clear_pages_test.mjs <url> <profile>
const { chromium } = await import(process.env.PW || "playwright");
const [url, profile] = process.argv.slice(2);
const ctx = await chromium.launchPersistentContext(profile, { headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"], viewport: { width: 1200, height: 800 } });
const page = ctx.pages()[0] || await ctx.newPage();
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const ready = async () => { for (let i = 0; i < 240; i++) { const ok = await page.evaluate(() => crossOriginIsolated && !document.getElementById("start-btn").disabled).catch(() => false); if (ok) return true; await wait(500); } return false; };
await page.goto(url, { waitUntil: "load" });
const r1 = await ready(); await wait(3000);
const before = await page.evaluate(async () => ({ caches: (await caches.keys()).length, sw: !!navigator.serviceWorker.controller }));
page.once("dialog", (d) => d.accept());
await page.click("#sp-btn-info");
await Promise.all([page.waitForNavigation({ timeout: 30000 }).catch(() => {}), page.click("#sp-clear")]);
const r2 = await ready(); await wait(4000);
const after = await page.evaluate(async () => ({ coi: crossOriginIsolated, caches: (await caches.keys()).length, sw: !!navigator.serviceWorker.controller, btn: !document.getElementById("start-btn").disabled }));
// H83 (13. 12.): after Clear data the SAME flow as on iPad: Launch must reach a running Blender (was: stuck on "Decompressing assets")
const t0 = Date.now(); let started = false, last = "";
await page.click("#start-btn").catch(() => {});
for (let i = 0; i < 240 && !started; i++) { started = await page.evaluate(() => !!window.__blenderStarted).catch(() => false); if (!started) { last = await page.evaluate(() => document.getElementById("splash-status")?.textContent).catch(() => ""); await wait(500); } }
const launchSec = Math.round((Date.now() - t0) / 1000);
console.log("L6CLEAR " + JSON.stringify({ r1, before, r2, after, started, launchSec, last }));
console.log(r1 && r2 && after.coi && after.btn && after.sw && started ? "PASS l6_clear_pages" : "FAIL l6_clear_pages");
await ctx.close();
