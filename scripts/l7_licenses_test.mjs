// L7: launcher of the packaged page: About / Links lead to the licences, every licence file opens, source links = the commits in version.json.
const { chromium } = await import(process.env.PW || "playwright-core");
const BASE = process.env.BASE; let bad = 0;
const chk = (ok, what, more = "") => { if (!ok) bad++; console.log((ok ? "ok   " : "BAD  ") + what, more); };
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu"] });
const ctx = await browser.newContext({ viewport: { width: 1180, height: 820 } }), page = await ctx.newPage();
await page.goto(BASE, { waitUntil: "load" });
for (let i = 0; i < 60 && !(await page.evaluate(() => crossOriginIsolated && !!document.querySelector("#sp-src a")).catch(() => false)); i++) await page.waitForTimeout(500);
const v = await (await ctx.request.get(BASE + "version.json")).json();
await page.click("#sp-btn-info"); await page.waitForTimeout(300);
const src = await page.evaluate(() => [...document.querySelectorAll("#sp-src a")].map((a) => a.href));
const sha = (s) => s.replace("-dirty", "");
chk(src.length === 2 && src[0].endsWith("/GGlukyy/blender-wasm/tree/" + sha(v.page)) && src[1].endsWith("/GGlukyy/blender/tree/" + v.pc.fork), "About: exact source of the page and of the running Blender build", JSON.stringify(src));
chk(/^[0-9a-f]{40}$/.test(sha(v.page)) && [v.lean, v.pc].every((b) => /^[0-9a-f]{40}$/.test(b.fork) && /^[0-9a-f]{40}$/.test(b.port)), "version.json has the commits of both wasm files");
await page.screenshot({ path: "out/l7_about.png" });
const [lic] = await Promise.all([ctx.waitForEvent("page"), page.click('.sp-credit a[href*="licenses"]')]);
await lic.waitForLoadState("load");
chk(/Licences/.test(await lic.title()), "Licences page opens", await lic.title());
const hrefs = await lic.evaluate(() => [...document.querySelectorAll("a")].map((a) => a.href)), local = [...new Set(hrefs.filter((h) => h.startsWith(BASE) && h.endsWith(".txt")))];
const small = []; for (const h of local) { const r = await ctx.request.get(h), t = r.ok() ? await r.text() : ""; if (t.trim().length < 40 || /<html/i.test(t.slice(0, 200))) small.push(h); }
chk(local.length > 40 && !small.length, "every licence text is there", local.length + " files " + small.join(" "));
const txt = await lic.evaluate(() => document.body.innerText);
chk(["FFmpeg", "x264", "GMP", "Manifold", "CPython", "Dawn", "Emscripten", "Cycles", "Noto Sans CJK", "HeyPuter"].every((n) => txt.includes(n)), "main parts are named");
chk([v.lean.fork, v.pc.fork, v.lean.port, sha(v.page)].every((c) => hrefs.some((h) => h.endsWith("/tree/" + c))), "Licences page links all commits");
await lic.screenshot({ path: "out/l7_licenses.png" });
await browser.close(); console.log(bad ? "FAIL l7_licenses" : "PASS l7_licenses"); process.exit(bad ? 1 : 0);
