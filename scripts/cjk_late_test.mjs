// H62: iPad build without the CJK font at start. Text must not stay squares: CASE names = a file / object gets a Japanese name, slow = device language Japanese, but
// the font takes longer than the start waits (10 s). ascii = control: nothing Japanese -> the 11 MB font is NOT downloaded. lost / lost_ja = no network for the font in the first 40 s (name / device language).
const { chromium } = await import(process.env.PW || "playwright-core");
const wait = (ms) => new Promise((r) => setTimeout(r, ms)); let bad = 0;
const PY = (names) => `
import bpy, blf, os
S = '日本語のテキスト 한국어 中文'
st = {'t': 0}
def w():
    blf.size(0, 20.0); return round(blf.dimensions(0, S)[0], 1)
def go():
    st['t'] += 1
    if st['t'] == 1:
        print('LATE w0', w(), flush=True)
        o = bpy.data.objects['Cube']
        ${names ? "o.name = '立方体'" : "o.name = 'Příliš žluťoučký'"}
    elif st['t'] % 5 == 0: print('LATE w', st['t'], w(), flush=True)
    return 1.0
bpy.app.timers.register(go, first_interval=3.0, persistent=True)
`;
for (const c of (process.env.CASES || "ascii,names,slow,lost,lost_ja").split(",")) {
  const b = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"] });
  const ctx = await b.newContext({ viewport: { width: 1180, height: 820 }, locale: c === "slow" || c === "lost_ja" ? "ja-JP" : "en-US" }), page = await ctx.newPage();
  const t0 = Date.now(); let w0 = null, last = null, fonts = 0;
  page.on("console", (m) => { const t = m.text(); let r; if ((r = t.match(/^LATE w0 ([\d.]+)/))) w0 = +r[1]; if ((r = t.match(/^LATE w \d+ ([\d.]+)/))) last = +r[1]; if (process.env.LOG && /WEB_CJK|LATE/.test(t)) console.log("   ", t.slice(0, 160)); });
  await page.route("**/font-cjk.woff2", async (r) => { fonts++; if (c.startsWith("lost") && Date.now() - t0 < 40000) return r.abort("internetdisconnected"); if (c === "slow") await wait(45000); await r.continue().catch(() => {}); });
  await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, PY(c === "names" || c === "lost"));
  await page.goto("http://localhost:5173/?cycles=0&webkit_sim=1&ipad=1&tel=0&cjkcache_ms=600000", { waitUntil: "load" });
  await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
  await page.getByRole("button", { name: /Launch Blender/ }).click({ timeout: 120000 });
  for (let i = 0; i < 120 && w0 === null; i++) await wait(1000);
  for (let i = 0; i < (c === "ascii" ? 15 : c.startsWith("lost") ? 120 : 75) && !(last > 250); i++) await wait(1000);
  const ok = c === "ascii" ? w0 < 230 && last < 230 && fonts === 0 : w0 < 230 && last > 250;
  if (!ok) bad++; console.log(ok ? "ok  " : "BAD ", c, "width at start", w0, "at the end", last, "font requests", fonts);
  if (c === "names") { await page.screenshot({ path: "out/cjk_late.png" }); }
  await b.close();
}
console.log(bad ? "FAIL cjk_late" : "PASS cjk_late"); process.exit(bad ? 1 : 0);
