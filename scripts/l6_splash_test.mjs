// L6/L6b (13. 12.): launch screen v2 screenshots per variant (a = v2; the old HeyPuter variant is gone since 23. 12.) × viewport (iPad landscape/portrait, desktop, phone)
// + popovers (⚙ ⓘ ↗) + auto-launch (on → starts by itself, Stop cancels, ?splash=1 shows the launcher, crash guard turns it off).
// Output: L6 lines + "L6 DONE". Screens out/v2_<variant>_<view>.png, out/v2_pop_<name>_<view>.png. Env L6V (variants), L6VIEW (views), L6AUTO=0 skips auto-launch.
const { chromium } = await import(process.env.PW || "playwright");
const VARS = (process.env.L6V || "a").split(",");
const VIEWS = { ipad_land: [1180, 820, 2, true], ipad_port: [820, 1180, 2, true], desktop: [1440, 900, 1, false], phone: [390, 844, 3, true], split: [320, 700, 2, true] }; /* split = iPad Split View 1/3 */
const pick = (process.env.L6VIEW || Object.keys(VIEWS).join(",")).split(",");
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"] });
let fail = 0;
const chk = (ok, what) => { if (!ok) fail++; console.log(`L6 ${ok ? "PASS" : "FAIL"} ${what}`); };
const ready = (page, ms = 180000) => page.waitForFunction(() => { const b = document.getElementById("start-btn"); return b && !b.disabled && document.getElementById("stage-card").dataset.phase === "ready"; }, null, { timeout: ms }).catch(() => {});
const vis = (page, sel) => page.evaluate((sel) => { const e = document.querySelector(sel); if (!e) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.bottom <= innerHeight + 1 && r.top >= -1 && r.left >= -1 && r.right <= innerWidth + 1; }, sel);
for (const v of VARS) for (const name of pick) {
  const [w, h, dpr, touch] = VIEWS[name];
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: dpr, hasTouch: touch });
  const page = await ctx.newPage();
  const ipad = name.startsWith("ipad") || name === "phone" || name === "split";
  const q = (ipad ? "ipad=1&cycles=0&" : "") + "splash=" + v;
  await page.goto("http://localhost:5173/?tel=0&" + q, { waitUntil: "load" });
  const btn = page.getByRole("button", { name: /Launch Blender/ });
  await ready(page);
  await page.waitForTimeout(1500);
  const st = await page.evaluate(() => ({ splash: document.documentElement.dataset.splash, theme: document.querySelector('meta[name="theme-color"]').content,
    scrollH: document.getElementById("splash").scrollHeight, h: innerHeight,
    icons: [...document.querySelectorAll(".sp-icon")].map((b) => { const r = b.getBoundingClientRect(); return Math.min(r.width, r.height); }) }));
  const btnOk = (await btn.isEnabled().catch(() => false)) && await vis(page, "#start-btn");
  await page.screenshot({ path: `out/v2_${v}_${name}.png` });
  const un = await page.evaluate(() => ({ title: document.title, metas: [...document.querySelectorAll('meta[name="description"],meta[property="og:title"],meta[property="og:description"],meta[name="twitter:title"],meta[name="twitter:description"]')].filter((m) => !/unofficial/i.test(m.content)).length, puter: /puter\.com|Puter Labs/i.test(document.documentElement.outerHTML) }));
  chk(/unofficial/i.test(un.title) && un.metas === 0 && !un.puter, `a ${name} says unofficial, no Puter ${JSON.stringify(un)}`);
  /* above the fold: button + quiet line, no status list; 3 icons >= 44 px, all on screen */
  const fold = { btn: btnOk, sub: await vis(page, ".sp-sub"), statusHidden: !(await vis(page, "#sp-status")), icons: st.icons.length === 3 && st.icons.every((s) => s >= 44) && await vis(page, "#sp-btn-links") && await vis(page, "#sp-btn-set") };
  chk(Object.values(fold).every(Boolean) && st.splash === "a" && st.theme === "#1d1d1d", `a ${name} fold ${JSON.stringify({ ...fold, ...st })}`);
  /* popovers: one at a time, inside the viewport */
  const pops = {};
  for (const p of ["set", "info", "links"]) {
    await page.click("#sp-btn-" + p); await page.waitForTimeout(300);
    const r = await page.evaluate(() => [...document.querySelectorAll(".sp-pop")].filter((e) => !e.hidden).map((e) => e.id));
    pops[p] = r.length === 1 && r[0] === "sp-pop-" + p && await vis(page, "#sp-pop-" + p + " h2");
    if (p === "info") pops.build = await page.evaluate(() => document.getElementById("sp-build").textContent) !== "…" && await vis(page, "#sp-status");
    /* iPad options only in iPad mode — judged from the page's real URL (regress_sim's hook adds ipad=1 to every test URL) */
    if (p === "set") pops.exp = await page.evaluate(() => /[?&]ipad=1/.test(location.search)) ? await vis(page, "#exp-full") : await page.evaluate(() => document.getElementById("exp-opts").hidden);
    await page.screenshot({ path: `out/v2_pop_${p}_${name}.png` });
  }
  await page.keyboard.press("Escape"); await page.waitForTimeout(200);
  const allClosed = () => page.evaluate(() => [...document.querySelectorAll(".sp-pop")].every((e) => e.hidden));
  pops.escape = await allClosed();
  /* tap/click on an empty spot closes (touch: real tap, iOS sends no document click there); the same icon again closes too */
  const empty = async () => { if (touch) await page.touchscreen.tap(30, h - 30); else await page.mouse.click(30, h - 30); await page.waitForTimeout(250); };
  await page.click("#sp-btn-info"); await page.waitForTimeout(200); await empty(); pops.outside = await allClosed();
  await page.click("#sp-btn-set"); await page.waitForTimeout(200); await page.click("#sp-btn-set"); await page.waitForTimeout(250); pops.retap = await allClosed();
  chk(Object.values(pops).every(Boolean), `a ${name} popovers ${JSON.stringify(pops)}`);
  await ctx.close();
}
if (process.env.L6AUTO !== "0") {
  const ctx = await browser.newContext({ viewport: { width: 1180, height: 820 }, deviceScaleFactor: 2, hasTouch: true });
  const page = await ctx.newPage();
  const U = "http://localhost:5173/?tel=0&ipad=1&cycles=0";
  const phase = () => page.evaluate(() => document.getElementById("stage-card").dataset.phase);
  const ls = (k) => page.evaluate((k) => localStorage.getItem(k), k);
  await page.goto(U, { waitUntil: "load" }); await ready(page);
  /* ⚙ language select: cs → reload in Czech (aria-labels too), auto → back to the browser language */
  await page.click("#sp-btn-set"); await Promise.all([page.waitForNavigation(), page.selectOption("#lang-sel", "cs")]);
  const cs = await page.evaluate(() => ({ lang: document.documentElement.lang, sel: document.getElementById("lang-sel").value, aria: document.getElementById("sp-btn-set").getAttribute("aria-label"), ls: localStorage.getItem("ui_lang") }));
  await page.click("#sp-btn-set"); await Promise.all([page.waitForNavigation(), page.selectOption("#lang-sel", "auto")]);
  const au = await page.evaluate(() => ({ lang: document.documentElement.lang, sel: document.getElementById("lang-sel").value, ls: localStorage.getItem("ui_lang") }));
  chk(cs.lang === "cs" && cs.sel === "cs" && cs.aria === "Nastavení" && cs.ls === "cs" && au.sel === "auto" && au.ls === null && au.lang === (process.env.PW_LANG || "en").slice(0, 2).replace("sk", "cs"), `lang select ${JSON.stringify({ cs, au })}`);
  await ready(page);
  /* default: off, nothing starts by itself */
  await page.waitForTimeout(4000);
  chk(await phase() === "ready" && await ls("autolaunch") === null && !(await vis(page, "#al-chip")), "auto default off (phase ready after 4 s, no chip)");
  await page.click("#sp-btn-set"); await page.check("#al-on");
  chk(await ls("autolaunch") === "1", "auto toggle stores autolaunch=1");
  /* Stop: reload, chip shows, Stop → stays on the launcher */
  await page.reload({ waitUntil: "load" });
  const chip = await vis(page, "#al-chip");
  await page.click("#al-stop"); await page.waitForTimeout(5000);
  chk(chip && await phase() === "ready" && !(await vis(page, "#al-chip")), `auto Stop: chip ${chip}, phase ${await phase()}`);
  /* ?splash=1: launcher, no chip, no start */
  await page.goto(U + "&splash=1", { waitUntil: "load" }); await ready(page); await page.waitForTimeout(4000);
  chk(await phase() === "ready" && !(await vis(page, "#al-chip")), "auto ?splash=1 shows the launcher");
  /* on: starts by itself (>= 3 s after load), sets the crash flag */
  const t0 = Date.now();
  await page.goto(U, { waitUntil: "load" });
  await page.waitForFunction(() => document.getElementById("stage-card").dataset.phase === "console", null, { timeout: 120000 }).catch(() => {});
  const dt = Date.now() - t0;
  chk(await phase() === "console" && dt >= 2500 && await ls("al_pending") === "1", `auto start by itself after ${dt} ms, al_pending ${await ls("al_pending")}`);
  await page.screenshot({ path: "out/v2_auto_console.png" });
  /* normal reload (pagehide) clears the flag → auto-launch stays on */
  await page.goto("about:blank"); await page.goto(U + "&splash=1", { waitUntil: "load" });
  chk(await ls("al_pending") === null && await ls("autolaunch") === "1", "auto pagehide clears al_pending, auto-launch stays on");
  /* crash guard: flag still set at load (page died while starting) → off + note, no start */
  await page.evaluate(() => { localStorage.setItem("al_pending", "1"); localStorage.setItem("autolaunch", "1"); });
  await page.goto(U, { waitUntil: "load" }); await ready(page); await page.waitForTimeout(4500);
  const note = await vis(page, "#al-note");
  await page.screenshot({ path: "out/v2_auto_crashnote.png" });
  chk(await phase() === "ready" && note && await ls("autolaunch") === null && await ls("al_pending") === null, `auto crash guard: phase ${await phase()}, note ${note}`);
  /* ⓘ Clear data… (confirm) → caches, IndexedDB, OPFS, localStorage gone, page reloads */
  await page.evaluate(async () => { localStorage.setItem("x_marker", "1"); const r = await navigator.storage.getDirectory(); await r.getFileHandle("x_marker.txt", { create: true }); });
  page.once("dialog", (d) => d.accept());
  await page.click("#sp-btn-info");
  await Promise.all([page.waitForNavigation({ timeout: 30000 }), page.click("#sp-clear")]).catch(() => {});
  const left = await page.evaluate(async () => { const r = await navigator.storage.getDirectory(); const n = []; for await (const [k] of r.entries()) n.push(k);
    return { marker: localStorage.getItem("x_marker"), opfs: n.filter((k) => k === "x_marker.txt" || k === "home").length, caches: (await caches.keys()).length }; });
  chk(left.marker === null && left.opfs === 0, `clear data ${JSON.stringify(left)}`);
  await ctx.close();
}
console.log(fail ? `L6 FAIL ${fail}` : "L6 PASS all"); console.log("L6 DONE");
await browser.close();
