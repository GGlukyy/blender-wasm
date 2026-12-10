// H77: after an update nothing from the previous build may be reused. node update_stale_test.mjs first|second <url> <profileDir>
// first: build A, Launch (seed + glue fetched → SW cache + HTTP cache, server sends max-age=600 like GitHub Pages),
//        plus stale leftovers of old builds (IDB blender-fs/wgsl rows, localStorage manifest.json).
// second: server has a new version.json AND a changed wgsl-cache.json (+1 marker entry) → after the automatic update
//        the Blender worker must load the NEW seed (count +1), old IDB gone. PASS line "PASS second".
const { chromium } = await import(process.env.PW || "playwright");
const [phase, url, profile] = process.argv.slice(2);
const ctx = await chromium.launchPersistentContext(profile, { headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1200,800"], viewport: { width: 1100, height: 700 } });
const page = ctx.pages()[0] || await ctx.newPage();
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const log = []; page.on("console", (m) => { const t = m.text(); if (/WGSL seed|H77|update|O1C|bin cache/.test(t)) { log.push(t); console.log("  " + t.slice(0, 160)); } });
await page.goto(url + "?mp=0" + (process.env.Q ? "&" + process.env.Q : ""), { waitUntil: "load" });
for (let i = 0; i < 60 && !(await page.evaluate(() => crossOriginIsolated && !!navigator.serviceWorker.controller).catch(() => false)); i++) await wait(500);
if (phase === "second") { /* the automatic update reloads the page once before Launch is possible */
  for (let i = 0; i < 40 && !(await page.evaluate(() => !!sessionStorage.getItem("auto_upd")).catch(() => false)); i++) await wait(500);
  await wait(3000);
  for (let i = 0; i < 60 && !(await page.evaluate(() => crossOriginIsolated && !!navigator.serviceWorker.controller).catch(() => false)); i++) await wait(500);
}
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click({ timeout: 120000 });
let seed = null;
for (let i = 0; i < 120 && !(seed = log.map((l) => /WGSL seed loaded: (\d+)/.exec(l)).find(Boolean)); i++) await wait(1000);
const n = seed ? +seed[1] : -1;
if (phase === "first") {
  await page.evaluate(async () => {
    localStorage.setItem("manifest.json", JSON.stringify({ "blender.wasm.zst": 1 }));
    await new Promise((res) => { const rq = indexedDB.open("blender-fs", 2);
      rq.onupgradeneeded = () => { rq.result.createObjectStore("files", { keyPath: "path" }); rq.result.createObjectStore("wgsl", { keyPath: "key" }); };
      rq.onsuccess = () => { const tx = rq.result.transaction("wgsl", "readwrite"); tx.objectStore("wgsl").put({ key: "v1:vert:stale", wgsl: "x" }); tx.oncomplete = () => { rq.result.close(); res(); }; }; rq.onerror = res; });
  });
  console.log("seed first:", n); console.log(n > 0 ? "PASS first " + n : "FAIL first"); await ctx.close(); process.exit(n > 0 ? 0 : 1);
}
const want = +process.env.WANT_N;
const dbs = await page.evaluate(async () => (indexedDB.databases ? (await indexedDB.databases()).map((d) => d.name) : [])).catch(() => []);
const ls = await page.evaluate(() => localStorage.getItem("build_v")).catch(() => null);
console.log("seed second:", n, "want:", want, "idb:", JSON.stringify(dbs), "build_v:", ls);
const ok = n === want && !dbs.includes("blender-fs");
console.log(ok ? "PASS second" : "FAIL second"); await ctx.close(); process.exit(ok ? 0 : 1);
