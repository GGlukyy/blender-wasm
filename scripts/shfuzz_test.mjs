// Web part of shfuzz_win.sh: runs shfuzz_test.py, brings the EXR files back to out/shfuzz/.
import { readFileSync, writeFileSync } from "node:fs";
import { newTab, url, wait } from "./g13_lib.mjs";
const t = await newTab(), { page } = t; let done = false; const err = [];
page.on("console", (m) => { const s = m.text(); if (s.startsWith("OPS")) { console.log(s); if (s.startsWith("OPS_DONE")) done = true; } if (/WGPU_UNCAPTURED|WGPU_BG (unresolved|ALIAS-SKIP)|translate FAILED|WGPU_PIPE/.test(s)) err.push(s.slice(0, 400)); });
await t.go(url("autosave=900&restore=no")); await wait(3000); await t.input(); await page.keyboard.press("Escape");
console.log(await t.py(`import base64; exec(compile(base64.b64decode('${readFileSync("shfuzz_test.py").toString("base64")}').decode(), 'shfuzz', 'exec'), {'__name__': 'sh'}); r = 'started'`, 60));
for (let i = 0; i < +(process.env.OPS_MAXS || 1200) && !done; i++) await wait(1000);
for (const f of JSON.parse(await t.py("import glob; r = json.dumps(glob.glob('/tmp/sh*.exr')) if 'json' in globals() else __import__('json').dumps(glob.glob('/tmp/sh*.exr'))") || "[]")) {
  const b = await page.evaluate((x) => { const d = window.Module.FS.readFile(x); let s = ""; for (let i = 0; i < d.length; i += 32768) s += String.fromCharCode(...d.subarray(i, i + 32768)); return btoa(s); }, f); writeFileSync("out/shfuzz/" + f.split("/").pop(), Buffer.from(b, "base64")); }
if (err.length) { console.log("gpu_errors FAIL " + err.length); err.slice(0, 6).forEach((e) => console.log("  " + e)); } if (!done) console.log("OPS_TIMEOUT"); process.exit(0);
