import { readFileSync } from "node:fs";
import { newTab, url, until, finish } from "./g13_lib.mjs";
const t = await newTab((a) => { window.__BARGS = ["--enable-event-simulate", "--python-expr", a]; }, `import base64; EV_ONLY_ = '${process.env.EV_ONLY || ""}'; EV_SKIP_ = '${process.env.EV_SKIP || ""}'; EV_SET_ = '${process.env.EV_SET || ""}'; EV_FROM_ = '${process.env.EV_FROM || ""}'; EV_FAST_ = '${process.env.EV_FAST || ""}'; EV_UNDO_ = '${process.env.EV_UNDO || ""}'; EV_SRC2_ = base64.b64decode('${process.env.EV_SET === "2" ? readFileSync("evsim2_cases.py").toString("base64") : ""}').decode(); exec(compile(base64.b64decode('${readFileSync("evsim_test.py").toString("base64")}').decode(), 'evsim_test.py', 'exec'), globals())`);
let last = Date.now(), done = false, at = "", gpuAt = ""; t.page.on("console", (m) => { const s = m.text(); if (/WGPU_UNCAPTURED/.test(s) && at !== gpuAt) { gpuAt = at; console.log("EV " + (at || "-") + " GPU error " + s.replace(/\s+/g, " ").slice(0, 250)); } if (s.startsWith("EV_TRY")) at = s.slice(7); if (/^EV/.test(s)) { console.log(s); last = Date.now(); if (s.startsWith("EV_DONE")) done = true; } });
t.page.on("pageerror", (e) => console.log("EV - pageerror " + String(e).slice(0, 200)));
await t.page.goto(url("autosave=9000&restore=no"), { waitUntil: "load" }); await t.page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await t.page.getByRole("button", { name: /Launch Blender/ }).click();
await until(() => done || Date.now() - last > 120000, 2600); if (!done) { console.log("EV_STOPPED"); await t.page.screenshot({ path: "out/evsim_stop.png" }).catch(() => {}); }
await Promise.race([finish("evsim_web"), new Promise((r) => setTimeout(r, 8000))]); process.exit(0);
