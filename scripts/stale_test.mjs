// Old pictures: see stale_test.py. Every pair of screenshots is compared in a blank page; different pairs are saved to out/stale/<case>_<ab|cd>_{1,2}.png.
import { readFileSync, mkdirSync, writeFileSync } from "node:fs";
import { newTab, url, until, finish, ctx } from "./g13_lib.mjs";
const LIM = +(process.env.EV_LIM || 30); /* pixels that may differ (Rendered: soft shadow edges are noise, use 400) */
const src = readFileSync("evsim_test.py", "utf8").replace(/\nbpy\.app\.timers\.register\(tick,[^\n]*/, "\n") + "\n" + readFileSync("stale_test.py", "utf8");
const b64 = (s) => Buffer.from(s).toString("base64"), OUT = process.env.OUT || "out/stale"; mkdirSync(OUT, { recursive: true });
const cmp = await ctx.newPage(); await cmp.goto("about:blank");
const diff = (a, b) => cmp.evaluate(async ([a, b]) => {
  const px = async (s) => { const i = await createImageBitmap(await (await fetch("data:image/png;base64," + s)).blob()), c = new OffscreenCanvas(i.width, i.height), g = c.getContext("2d"); g.drawImage(i, 0, 0); return g.getImageData(0, 0, i.width, i.height); };
  const A = await px(a), B = await px(b); let n = 0, x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
  for (let i = 0; i < A.data.length; i += 4) if (Math.max(Math.abs(A.data[i] - B.data[i]), Math.abs(A.data[i + 1] - B.data[i + 1]), Math.abs(A.data[i + 2] - B.data[i + 2])) > 24) { n++; const x = (i / 4) % A.width, y = (i / 4 / A.width) | 0; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  return { n, box: n ? [x0, y0, x1, y1] : null };
}, [a.toString("base64"), b.toString("base64")]);
/* First Rendered view on a cold browser: "Compiling shaders" on the screen is not an old picture. At most 15 s, then the picture is taken anyway; Blender has to redraw by itself afterwards. */
const compiled = async () => { const n = () => t.page.evaluate(() => window.Module._blender_web_pipelines_pending?.() || 0).catch(() => 0); let had = false; for (let i = 0; i < 75 && await n(); i++) { had = true; await new Promise((r) => setTimeout(r, 200)); } if (had) await new Promise((r) => setTimeout(r, 1000)); };
const t = await newTab((a) => { window.__BARGS = ["--enable-event-simulate", "--python-expr", a]; }, `import base64; EV_ONLY_ = '${process.env.EV_ONLY || ""}'; EV_SKIP_ = '${process.env.EV_SKIP || ""}'; EV_SET_ = '${process.env.EV_SET || ""}'; EV_FROM_ = '${process.env.EV_FROM || ""}'; EV_SHADE_ = '${process.env.EV_SHADE || ""}'; EV_SRC2_ = base64.b64decode('${process.env.EV_SET === "2" ? b64(readFileSync("evsim2_cases.py")) : ""}').decode(); exec(compile(base64.b64decode('${b64(src)}').decode(), 'stale_test.py', 'exec'), globals())`);
let at = "", gpuAt = "", last = Date.now(), done = false, prev, bad = 0, pairs = 0, q = Promise.resolve();
t.page.on("console", (m) => { const s = m.text(); if (/WGPU_UNCAPTURED/.test(s) && at !== gpuAt) { gpuAt = at; bad++; console.log("STALE GPU error in", at, s.replace(/\s+/g, " ").slice(0, 300)); } if (process.env.V && !/^EV/.test(s)) console.log("LOG " + s.slice(0, 400)); if (!/^EV/.test(s)) return; last = Date.now();
  if (s.startsWith("EV_DONE")) done = true; if (s.startsWith("EV_TRY")) at = s.slice(7);
  const k = /^EVSHOT (\S+) (\w)/.exec(s); if (!k) { if (!/^EV_TRY/.test(s) || process.env.V) console.log(s); return; } if (process.env.V) console.log(s);
  q = q.then(async () => { await t.page.evaluate(() => [...document.body.children].forEach((e) => { if (/^⏳/.test(e.textContent)) e.style.visibility = "hidden"; })); await compiled(); const p = await t.page.screenshot(); await t.page.evaluate(() => window.__fsw("/tmp/ev_go", "1"));
    if (k[2] === "a" || k[2] === "c") { prev = p; return; }
    const r = await diff(prev, p), n = k[1] + "_" + (k[2] === "b" ? "ab" : "cd"); pairs++; if (r.n > LIM || process.env.EV_KEEP) { bad += r.n > LIM; writeFileSync(`${OUT}/${n}_1.png`, prev); writeFileSync(`${OUT}/${n}_2.png`, p); console.log("STALE", n, r.n, JSON.stringify(r.box)); }
  }).catch((e) => console.log("EV - shot " + String(e).slice(0, 200))); });
t.page.on("pageerror", (e) => console.log("EV - pageerror " + String(e.stack || e).slice(0, 1500)));
await t.page.goto(url("autosave=9000&restore=no"), { waitUntil: "load" }); await t.page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await t.page.getByRole("button", { name: /Launch Blender/ }).click();
await until(() => done || Date.now() - last > 60000, 7200); await q;
console.log(done ? `${pairs} pairs, ${bad} different` : "EV_STOPPED at " + at + ", " + pairs + " pairs");
await Promise.race([finish("stale"), new Promise((r) => setTimeout(r, 8000))]); process.exit(0);
