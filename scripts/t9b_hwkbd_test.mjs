// T9b (12. 12.): on-screen key bar collapses to the ⌨ pill when a HARDWARE keyboard is used (trusted keydown outside
// text fields), stays visible while typing into the soft-keyboard field, pill reopens it, choice remembered after reload.
// Output T9B <step> ok|BAD + T9B PASS|FAIL. Q = page query (default lean sim iPad).
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const ctx = await browser.newContext({ viewport: { width: 1400, height: 850 }, hasTouch: true });
const page = await ctx.newPage();
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
const wait = (ms) => new Promise(r => setTimeout(r, ms));
const boot = async () => {
  await page.goto("http://localhost:5173/?touch=1&hwkbd=1&" + Q, { waitUntil: "load" });
  await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
  await page.getByRole("button", { name: /Launch Blender/ }).click();
  for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
  await wait(4000);
};
const vis = () => page.evaluate(() => {
  const d = (id) => { const e = document.getElementById(id); return !!e && getComputedStyle(e).display !== "none"; };
  return { bar: d("touchbar"), pill: d("touchbar-pill"), ls: localStorage.getItem("hwkbd") };
});
let bad = 0;
const check = async (name, want) => { const v = await vis(); const ok = v.bar === want.bar && v.pill === want.pill;
  if (!ok) bad++; console.log(`T9B ${name} bar=${v.bar} pill=${v.pill} ls=${v.ls} ${ok ? "ok" : "BAD"}`); };

await boot();
await check("start", { bar: true, pill: false });
/* bar buttons dispatch untrusted keys → must not collapse */
await page.locator("#touchbar button", { hasText: /^Esc$/ }).tap(); await wait(600);
await check("bar_key", { bar: true, pill: false });
/* soft keyboard field (⌨ button): typing there is NOT a hardware keyboard */
await page.locator("#touchbar button", { hasText: "⌨" }).tap(); await wait(600);
const focused = await page.evaluate(() => document.activeElement && document.activeElement.id);
await page.keyboard.type("ab"); await wait(400);
await check(`soft_kbd(focus=${focused})`, { bar: true, pill: false });
await page.evaluate(() => { const e = document.activeElement; if (e && e.blur) e.blur(); const k = document.getElementById("kbd-input"); if (k) k.remove(); });
await wait(400);
/* hardware key on the canvas → collapse */
await page.mouse.move(600, 400); await page.keyboard.press("Escape"); await wait(600);
await check("hw_key", { bar: false, pill: true });
/* pill → open again, further hardware keys keep it open */
await page.locator("#touchbar-pill").tap(); await wait(600);
await check("pill_tap_compact", { bar: false, pill: false });   /* T9f: hardware keyboard known → compact bar (t9f_hwbar checks it) */
await page.locator("#touchbar-hw button", { hasText: "⌨…" }).tap(); await wait(600);
await check("compact_to_full", { bar: true, pill: false });
await page.keyboard.press("Escape"); await wait(600);
await check("hw_key_after_open", { bar: true, pill: false });
/* ▾ collapses to the pill (T9b-2; was ✕) */
await page.locator("#touchbar button", { hasText: "▾" }).tap(); await wait(600);
await check("collapse_button", { bar: false, pill: true });
/* remembered after reload */
await boot();
await check("reload", { bar: false, pill: true });
/* L6c: ⋯ ▸ Launcher reloads to ?splash=1 and shows the launcher even with auto-launch on */
await page.evaluate(() => localStorage.setItem("autolaunch", "1"));
await page.locator("#touchbar-pill").tap().catch(() => {}); await wait(400);
await page.locator("#touchbar-hw button", { hasText: "⌨…" }).tap().catch(() => {}); await wait(400);
await page.locator("#touchbar button", { hasText: /^⋯$/ }).tap(); await wait(300);
page.once("dialog", (d) => d.accept());
await Promise.all([page.waitForNavigation({ timeout: 20000 }).catch(() => {}), page.locator("#touchbar-more button", { hasText: /^Launcher$/ }).tap()]);
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {}); await wait(3000);
const L = await page.evaluate(() => ({ url: location.search, btn: !!document.getElementById("start-btn"), started: !!window.__blenderStarted }));
const lok = /splash=1/.test(L.url) && L.btn && !L.started; if (!lok) bad++;
console.log(`T9B launcher url=${L.url} btn=${L.btn} started=${L.started} ${lok ? "ok" : "BAD"}`);
if (process.env.T9BSHOT) await page.screenshot({ path: "out/t9b_pill.png" });   /* h78pill: visual check of the collapsed pill */
console.log("T9B " + (bad ? "FAIL" : "PASS"));
await browser.close();
