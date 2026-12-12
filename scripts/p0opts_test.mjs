// P0: přepínače „Plná verze / Fonty pro CJK (experimentální)“ na úvodní obrazovce (iPad). node p0opts_test.mjs
const { chromium } = await import(process.env.PW || "playwright");
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"] });
const page = await (await browser.newContext({ viewport: { width: 1200, height: 800 } })).newPage();
const wasm = []; page.on("request", (r) => { const m = /\/(blender(-pc)?\.wasm\.zst|font-cjk\.woff2)/.exec(r.url()); if (m) wasm.push(m[1]); });
const st = async () => page.evaluate(() => ({ vis: !document.getElementById("exp-opts").hidden, full: document.getElementById("exp-full").checked,
  cjk: document.getElementById("exp-cjk").checked, cjkDis: document.getElementById("exp-cjk").disabled }));
const U = "http://localhost:5173/?ipad=1&webkit_sim=1";
/* L6b (13. 12.): the switches live in the ⚙ Settings popover → open it after every (re)load */
const openSet = async () => { await page.waitForSelector("#exp-opts:not([hidden])", { state: "attached", timeout: 60000 }); if (await page.isHidden("#sp-pop-set")) await page.click("#sp-btn-set"); await page.waitForSelector("#exp-full", { state: "visible", timeout: 10000 }); };
let ok = true; const chk = (c, m) => { console.log((c ? "ok " : "BAD ") + m); ok &&= c; };
await page.goto(U); await openSet();
let s = await st(); chk(s.vis && !s.full && !s.cjk, "lean výchozí " + JSON.stringify(s) + " " + wasm.join(","));
chk(wasm.includes("blender.wasm.zst") && !wasm.includes("font-cjk.woff2"), "lean stáhne blender.wasm, ne CJK font");
wasm.length = 0;
await Promise.all([page.waitForNavigation(), page.click("#exp-full")]);
await openSet(); await page.waitForTimeout(1500);
s = await st(); chk(s.full && s.cjk && s.cjkDis, "plná verze po kliknutí " + JSON.stringify(s) + " " + wasm.join(","));
chk(wasm.includes("blender-pc.wasm.zst") && wasm.includes("font-cjk.woff2"), "plná stáhne blender-pc.wasm + CJK font");
await page.screenshot({ path: "out/p0opts.png" });
wasm.length = 0;
await Promise.all([page.waitForNavigation(), page.click("#exp-full")]);
await openSet(); await page.waitForTimeout(1500);
s = await st(); chk(!s.full && !s.cjk && wasm.includes("blender.wasm.zst"), "zpět lean " + JSON.stringify(s) + " " + wasm.join(","));
await page.click("#exp-cjk"); await page.waitForFunction(() => window.__CJK_FONT__, null, { timeout: 60000 }).catch(() => {});
chk(await page.evaluate(() => !!window.__CJK_FONT__ && localStorage.getItem("cjk_exp") === "1"), "CJK volba dotáhne font hned");
const pc = await browser.newPage(); const pw = []; pc.on("request", (r) => { if (/wasm\.zst/.test(r.url())) pw.push(r.url().split("/").pop()); });
await pc.goto("http://localhost:5173/"); await pc.waitForTimeout(4000);
chk(await pc.evaluate(() => document.getElementById("exp-opts").hidden) && pw.includes("blender-pc.wasm.zst"), "PC: bez přepínačů, plná verze " + pw.join(","));
const lc = await (await browser.newContext({ viewport: { width: 1200, height: 800 } })).newPage();
await lc.goto(U + "&cjkcache_ms=3000"); await lc.waitForTimeout(9000);
chk(await lc.evaluate(async () => !window.__CJK_FONT__ && !!(await (await caches.open("blender-bin-v1")).match("font-cjk.woff2"))), "lean: CJK font tiše na disk (offline), ne do paměti");
console.log("P0OPTS", ok ? "PASS" : "FAIL");
await browser.close();
