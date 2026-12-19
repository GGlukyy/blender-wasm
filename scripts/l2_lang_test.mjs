// L2 (12. 12.): web-shell language. Three pages, no Blender start: test browser default (pw_preload: cs-CZ) → Czech;
// ?lang=en → English (splash, iPad options, key bar tooltips, html lang); ?lang=cs on an English browser context → Czech.
const { chromium } = await import(process.env.PW || "playwright");
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"] });
let fail = 0;
const chk = (ok, m) => { console.log((ok ? "PASS " : "FAIL ") + m); if (!ok) fail++; };
const probe = async (q, ctxOpt = {}) => {
  const ctx = await browser.newContext({ viewport: { width: 1180, height: 820 }, hasTouch: true, ...ctxOpt }); /* key bar only on touch */ const page = await ctx.newPage();
  await page.goto("http://localhost:5173/?tel=0&ipad=1&cycles=0" + q, { waitUntil: "load" });
  await page.waitForFunction(() => document.getElementById("stage-card").dataset.phase === "ready", null, { timeout: 180000 }).catch(() => {});
  const r = await page.evaluate(() => ({ lang: document.documentElement.lang, nav: navigator.language,
    pitch: document.querySelector(".sp-pitch").textContent.trim().slice(0, 40), full: document.getElementById("exp-full").parentElement.textContent.trim().slice(0, 30),
    more: (document.querySelector("[title^='Další klávesy'], [title^='More keys']") || {}).title || "",
    edition: document.getElementById("sp-edition").textContent, guide: /_CZ\.md$/.test(document.querySelector("[data-cs-href]").href), btn: document.getElementById("start-btn").textContent }));
  await ctx.close(); return r;
};
const cs = await probe("");
chk(cs.lang === "cs" && /^Skutečný Blender/.test(cs.pitch) && /^Plná verze/.test(cs.full) && /^More keys/.test(cs.more) /* L2b: key bar (Blender running) is English-only */ && /méně paměti/.test(cs.edition) && cs.guide, "default cs-CZ browser → Czech " + JSON.stringify(cs));
const en = await probe("&lang=en");
chk(en.lang === "en" && /^Real Blender/.test(en.pitch) && /^Full version/.test(en.full) && /^More keys/.test(en.more) && /low memory/.test(en.edition) && !en.guide, "?lang=en → English " + JSON.stringify(en));
chk(en.btn === "Launch Blender" && cs.btn === "Launch Blender", "Launch button text same in both (tests match it)");
const enCtx = await probe("&lang=cs", { locale: "en-US" });
chk(enCtx.lang === "cs" && /^Skutečný Blender/.test(enCtx.pitch), "?lang=cs on an English browser → Czech " + JSON.stringify(enCtx));
const enNav = await probe("", { locale: "en-US" });
chk(enNav.lang === "en" && /^Real Blender/.test(enNav.pitch), "en-US browser, no ?lang → English " + JSON.stringify(enNav));
/* ?lang=en is remembered in the same profile; ?lang=auto forgets it (cs-CZ browser → Czech again) */
{ const c = await browser.newContext(); const p = await c.newPage(); const L = async (q) => { await p.goto("http://localhost:5173/?tel=0" + q); return p.evaluate(() => document.documentElement.lang); };
  const r = [await L("&lang=en"), await L(""), await L("&lang=auto"), await L("")]; await c.close();
  chk(r.join() === "en,en,cs,cs", "?lang remembered, ?lang=auto resets " + r.join()); }
/* no-WebGPU warning (navigator.gpu hidden): language + names Safari on iPadOS 26 */
const noGpu = async (ctxOpt) => { const c = await browser.newContext(ctxOpt); const p = await c.newPage();
  await p.addInitScript(() => { Object.defineProperty(Navigator.prototype, "gpu", { get: () => undefined }); });
  await p.goto("http://localhost:5173/?tel=0"); await p.waitForTimeout(6000);
  const t = await p.evaluate(() => { const w = document.getElementById("gpu-warning"); return w && !w.hidden ? w.innerText : ""; }); await c.close(); return t; };
const gCs = await noGpu({}), gEn = await noGpu({ locale: "en-US" });
chk(/^Tento prohlížeč nemá WebGPU/.test(gCs) && /iPadOS 26/.test(gCs) && /^This browser has no WebGPU/.test(gEn) && /iPadOS 26/.test(gEn), "no-WebGPU warning cs/en " + JSON.stringify([gCs.slice(0, 40), gEn.slice(0, 40)]));
/* closed.html (M3: the other tab was closed): static page, same language rule */
const closedTxt = async (ctxOpt) => { const c = await browser.newContext(ctxOpt); const p = await c.newPage();
  await p.goto("http://localhost:5173/closed.html"); const t = await p.locator("#m1").innerText(); await c.close(); return t; };
const cCs = await closedTxt({}), cEn = await closedTxt({ locale: "en-US" });
chk(/^Tento Blender byl zavřen/.test(cCs) && /^This Blender was closed/.test(cEn), "closed.html cs/en " + JSON.stringify([cCs.slice(0, 30), cEn.slice(0, 30)]));
console.log(fail ? "FAIL l2_lang " + fail : "PASS l2_lang");
await browser.close();
