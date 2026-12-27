// webpy_win.sh: opens a .blend on the web and runs a Python script in it, prints its "BB ..." lines.
import { readFileSync } from "node:fs";
import { newTab, url, wait } from "./g13_lib.mjs";
const t = await newTab(), { page } = t; page.on("console", (m) => { if (m.text().startsWith("BB")) console.log(m.text()); });
await t.go(url("autosave=900&restore=no")); await wait(3000); await t.input(); await page.keyboard.press("Escape");
await page.evaluate((b) => window.__fsw("/tmp/webpy.blend", Uint8Array.from(atob(b), (c) => c.charCodeAt(0))), readFileSync("webpy.blend").toString("base64"));
console.log("open", await t.py("bpy.ops.wm.open_mainfile(filepath='/tmp/webpy.blend'); r = 1", 120)); await wait(+(process.env.WAIT || 1500));
console.log("run", await t.py(`import base64; exec(compile(base64.b64decode('${readFileSync("webpy.py").toString("base64")}').decode(), 'webpy', 'exec'), {'__name__': 'webpy'}); r = 'ok'`, 240)); await wait(500); process.exit(0);
