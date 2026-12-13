// H82 (13. 12.): ?nantest=1 page self-test (WebGPU compute: old NaN/inf emulation vs bit tests). Chrome on Windows: all as expected.
const { chromium } = await import(process.env.PW || "playwright");
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"] });
const page = await (await browser.newContext({ viewport: { width: 1200, height: 800 } })).newPage();
await page.goto("http://localhost:5173/?nantest=1&tel=0" + (process.env.Q ? "&" + process.env.Q : ""), { waitUntil: "load" });
const r = await page.waitForFunction(() => window.__H82NAN__, null, { timeout: 30000 }).then((h) => h.jsonValue()).catch(() => null);
await page.screenshot({ path: "out/h82_nantest.png" });
await page.click("#h82nan"); await page.waitForTimeout(300);
const closed = await page.evaluate(() => !document.getElementById("h82nan"));
const ok = closed && r && r.old_isnan && r.ne_isnan && r.old_isinf && r.new_isnan && r.new_isinf && !r.finite_old && !r.finite_new && r.rt_old_isnan && r.rt_new_isnan && r.rt_new_isinf;
console.log("H82NAN " + JSON.stringify(r) + " tap-close " + closed); console.log(ok ? "PASS h82_nantest" : "FAIL h82_nantest");
await browser.close();
