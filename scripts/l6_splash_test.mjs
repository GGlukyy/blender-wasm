// L6 (12. 12.): launch screen screenshots per variant (a, b, old) × viewport (iPad landscape/portrait, desktop, phone).
// Waits until the Launch button is enabled (downloads done), checks the shared elements are visible, saves
// out/l6_<variant>_<view>.png. Output: L6 lines + "L6 DONE". Env L6V (variants), L6VIEW (views).
const { chromium } = await import(process.env.PW || "playwright");
const VARS = (process.env.L6V || "a,b,old").split(",");
const VIEWS = { ipad_land: [1180, 820, 2, true], ipad_port: [820, 1180, 2, true], desktop: [1440, 900, 1, false], phone: [390, 844, 3, true] };
const pick = (process.env.L6VIEW || Object.keys(VIEWS).join(",")).split(",");
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"] });
let fail = 0;
for (const v of VARS) for (const name of pick) {
  const [w, h, dpr, touch] = VIEWS[name];
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: dpr, hasTouch: touch });
  const page = await ctx.newPage();
  const q = (name.startsWith("ipad") || name === "phone" ? "ipad=1&cycles=0&" : "") + "splash=" + v;
  await page.goto("http://localhost:5173/?tel=0&" + q, { waitUntil: "load" });
  const btn = page.getByRole("button", { name: /Launch Blender/ });
  await page.waitForFunction(() => { const b = document.getElementById("start-btn"); return b && !b.disabled && document.getElementById("stage-card").dataset.phase === "ready"; }, null, { timeout: 180000 }).catch(() => {});
  await page.waitForTimeout(1500);
  const st = await page.evaluate(() => {
    const vis = (id) => { const e = document.getElementById(id); if (!e) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.bottom <= innerHeight + 1 && r.top >= -1; };
    const txt = (id) => (document.getElementById(id) || {}).textContent || "";
    return { splash: document.documentElement.dataset.splash, btn: vis("start-btn"), status: vis("sp-status"),
      build: txt("sp-build"), edition: txt("sp-edition"), net: txt("sp-net"), storage: txt("sp-storage"),
      scrollH: document.getElementById("splash").scrollHeight, h: innerHeight,
      theme: document.querySelector('meta[name="theme-color"]').content };
  });
  const ok = (await btn.isEnabled().catch(() => false)) && st.btn && (v === "old" || st.status) && st.splash === v && st.theme === (v === "old" ? "#ffffff" : "#1d1d1d");
  if (!ok) fail++;
  await page.screenshot({ path: `out/l6_${v}_${name}.png` });
  console.log(`L6 ${ok ? "PASS" : "FAIL"} ${v} ${name} ${JSON.stringify(st)}`);
  await ctx.close();
}
console.log(fail ? `L6 FAIL ${fail}` : "L6 PASS all"); console.log("L6 DONE");
await browser.close();
