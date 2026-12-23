// O1a/O1c: offline start. node pwa_offline_test.mjs online|offline <url> <profileDir>
// online: první návštěva (SW se zaregistruje, Launch, vše se uloží do Cache Storage). offline: server je vypnutý, stránka se musí spustit z cache.
const { chromium } = await import(process.env.PW || "playwright");
const [phase, url, profile] = process.argv.slice(2);
const ctx = await chromium.launchPersistentContext(profile, { headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"], viewport: { width: 1400, height: 850 } });
const page = ctx.pages()[0] || await ctx.newPage();
const errs = []; page.on("pageerror", (e) => errs.push(e.message.slice(0, 150)));
/* 13. 12.: the WGSL seed is read by a SYNC XHR in the Blender worker — must work offline too (else every shader is translated live) */
let seed = ""; page.on("console", (m) => { const t = m.text(); if (/^WGSL seed (loaded|load failed)/.test(t)) seed = t.slice(0, 120); });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
await page.goto(url + "?mp=0" + (process.env.SIM ? "&cycles=0&webkit_sim=1&ipad=1" : ""), { waitUntil: "load" });
if (phase === "online" && process.env.SELF_RELOAD) { /* O1b: hosting bez COOP/COEP (GitHub Pages) — stránka se po zaregistrování SW musí sama znovu načíst a být izolovaná; test ji NErestartuje */
  for (let i = 0; i < 80 && !(await page.evaluate(() => crossOriginIsolated).catch(() => false)); i++) await wait(500);
  console.log("self-reload: crossOriginIsolated", await page.evaluate(() => crossOriginIsolated));
  if (!(await page.evaluate(() => crossOriginIsolated))) { console.log("FAIL online: stránka se sama neizolovala"); await ctx.close(); process.exit(1); }
}
if (phase === "online" && !process.env.SELF_RELOAD) {
  for (let i = 0; i < 60; i++) { if (await page.evaluate(() => !!navigator.serviceWorker.controller)) break; await wait(500); if (i === 10) await page.reload({ waitUntil: "load" }); }
  console.log("sw controller:", await page.evaluate(() => !!navigator.serviceWorker.controller));
}
if (phase === "lost") { /* G10 #16: update starts, then no network: the page reloads and the OLD build must still start */
  const nav = page.waitForNavigation({ timeout: 60000 }).catch(() => null);
  await page.evaluate(() => navigator.serviceWorker.controller.postMessage({ type: "update", v: 1 })); await nav; await wait(2000);
  console.log("reloaded after the update message");
}
console.log("crossOriginIsolated:", await page.evaluate(() => crossOriginIsolated));
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
/* AUTOL=1 (L6b): online run turns auto-launch on; the offline run must start Blender WITHOUT a click */
if (process.env.AUTOL && phase === "offline") console.log("auto-launch offline: no click");
else await page.getByRole("button", { name: /Launch Blender/ }).click({ timeout: 60000 });
if (process.env.AUTOL && phase === "online") await page.evaluate(() => localStorage.setItem("autolaunch", "1"));
let up = false;
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) { up = true; break; } await wait(1000); }
await wait(5000);
const info = await page.evaluate(async () => {
  const c = await caches.open("blender-web-offline"); const ks = (await c.keys()).map((r) => new URL(r.url).pathname);
  const est = navigator.storage && navigator.storage.estimate ? await navigator.storage.estimate() : {};
  return { cached: ks.length, hasWasm: ks.some((k) => k.endsWith("blender-pc.wasm.zst") || k.endsWith("blender.wasm.zst")), hasAssets: ks.some((k) => k.endsWith("assets.tar.zst")), hasIndex: ks.some((k) => k.endsWith("/")), usageMB: Math.round((est.usage || 0) / 1048576), quotaMB: Math.round((est.quota || 0) / 1048576) };
});
console.log("lean build:", await page.evaluate(async () => (await (await caches.open("blender-web-offline")).keys()).some((r) => r.url.endsWith("/blender.wasm.zst"))), page.url().replace(/.*\?/, "?"));
console.log(phase, "blender up:", up, JSON.stringify(info), "pageerrors:", errs.length, errs[0] || "", "| seed:", seed || "none");
await page.screenshot({ path: `out/pwa_${phase}.png` });
const ok = up && info.hasWasm && info.hasAssets && info.hasIndex && errs.length === 0 && /^WGSL seed loaded: [1-9]/.test(seed);
console.log(ok ? `PASS ${phase}` : `FAIL ${phase}`);
await ctx.close(); process.exit(ok ? 0 : 1);
