// U4 (19. 12.): "open a file from the device" operators open the SYSTEM picker at once (no tap on our bar), while the
// menu click's user activation is valid. Picked file → operator runs (U3 direct) → Blender's browser closes.
// Picker cancelled → Blender's browser is cancelled too. No activation → no picker, the bar stays (fallback).
// Append (browse inside a .blend) → bar only. Output U4 <step> ok|BAD + U4 PASS|FAIL. Q = page query (default PC).
const { chromium } = await import(process.env.PW || "playwright");
const fs = await import("node:fs");
const Q = process.env.Q || "";
const IPAD = /ipad=1/.test(Q + (process.env.SIM_Q || ""));
fs.mkdirSync("out", { recursive: true });
fs.writeFileSync("out/u4_tri.obj", "o U4Tri\nv 0 0 0\nv 1 0 0\nv 0 1 0\nv 0 0 1\nf 1 2 3\nf 1 3 4\nf 1 2 4\nf 2 3 4\n");
const PY = `import bpy, os, sys
def _go():
    if os.path.exists('/tmp/u4_go.txt'):
        op = open('/tmp/u4_go.txt').read().strip(); os.remove('/tmp/u4_go.txt')
        wm = bpy.context.window_manager
        with bpy.context.temp_override(window=wm.windows[0]):
            if op == 'obj': print('U4OPEN', bpy.ops.wm.obj_import('INVOKE_DEFAULT'), flush=True)
            elif op == 'append': print('U4OPEN', bpy.ops.wm.append('INVOKE_DEFAULT'), flush=True)
    n = sum(1 for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type == 'FILE_BROWSER')
    print('U4ST browsers=%d objs=%s' % (n, ','.join(sorted(o.name for o in bpy.data.objects))), flush=True)
    return 0.25
bpy.app.timers.register(_go, first_interval=3.0)`;
const browser = await chromium.launch({ headless: false, executablePath: process.env.CHROME,
  args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--window-size=1500,950"] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 850 } })).newPage();
let st = "", logs = [];
page.on("console", (m) => { const t = m.text(); if (t.includes("U4ST ")) st = t.slice(t.indexOf("U4ST ")); else logs.push(t); });
page.on("pageerror", (e) => console.log("PAGEERROR", String(e).slice(0, 200)));
await page.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, PY);
await page.goto("http://localhost:5173/?u4=1" + (Q ? "&" + Q : ""), { waitUntil: "load" });
await page.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
await page.getByRole("button", { name: /Launch Blender/ }).click();
const wait = (ms) => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 300; i++) { if ((await page.evaluate(() => window.__BGUI__ || {})).window) break; await wait(1000); }
await wait(5000);
let bad = 0;
const check = (n, ok, info) => { if (!ok) bad++; console.log(`U4 ${n} ${info || ""} ${ok ? "ok" : "BAD"}`); };
const browsers = () => +((/browsers=(\d+)/.exec(st) || [])[1] ?? -1);
const objs = () => (/objs=(\S*)/.exec(st) || [])[1] || "";
const bar = () => page.evaluate(() => { const n = document.getElementById("import-bar"); return !!n && n.style.display !== "none"; });
const until = async (f, ms) => { for (let t = 0; t < ms && !(await f()); t += 250) await wait(250); return f(); };
/* a real click (user activation) and right after it the operator opens its browser, like a menu item */
const open = (op, click) => page.evaluate(async ([op, click]) => {
  window.Module.FS.writeFile("/tmp/u4_go.txt", new TextEncoder().encode(op));
}, [op, click]);
const userClick = () => page.mouse.click(700, 843);   /* status bar: user activation, no Blender side effect */
// 1) OBJ import with activation → system picker opens by itself, file → imported, browser closed
await userClick();
let fcP = page.waitForEvent("filechooser", { timeout: 4000 }).catch(() => null);
await open("obj");
let fc = await fcP;
check("auto_picker_opened", !!fc);
const acc = await page.evaluate(() => (document.getElementById("import-input") || {}).accept || "");
check("accept_filter", IPAD ? acc === "" : /\.obj/.test(acc), JSON.stringify(acc));
if (fc) await fc.setFiles("out/u4_tri.obj");
await until(async () => /U4Tri/.test(objs()) && browsers() === 0, 15000);
check("imported_and_browser_closed", /U4Tri/.test(objs()) && browsers() === 0, st);
await wait(3000);   /* G8: the picked file itself is not an export → no "Export done: Download u4_tri.obj" bar */
const exp = await page.evaluate(() => { const n = document.getElementById("export-bar"); return n && n.style.display !== "none" ? n.textContent : ""; });
check("no_false_export_bar", !/u4_tri/.test(exp), JSON.stringify(exp.slice(0, 80)));
// 2) cancel → Blender's browser cancelled too
await userClick();
fcP = page.waitForEvent("filechooser", { timeout: 4000 }).catch(() => null);
await open("obj");
fc = await fcP;
check("auto_picker_again", !!fc);
await until(async () => browsers() === 1, 3000);
const before = browsers();
await page.evaluate(() => document.getElementById("import-input").dispatchEvent(new Event("cancel")));
await until(async () => browsers() === 0, 6000);
check("cancel_closes_browser", before === 1 && browsers() === 0 && !(await bar()), "before=" + before + " " + st);
// 3) no user activation (activation window over) → no picker, the bar is the fallback. Chrome under Playwright kept
// isActive true for > 10 s here, so the expired state is emulated (the real value is printed for the record).
await wait(6000);
console.log("U4 info real_isActive_after_wait=" + (await page.evaluate(() => navigator.userActivation && navigator.userActivation.isActive)));
await page.evaluate(() => Object.defineProperty(navigator, "userActivation", { value: { isActive: false, hasBeenActive: true }, configurable: true }));
fcP = page.waitForEvent("filechooser", { timeout: 3000 }).catch(() => null);
await open("obj");
fc = await fcP;
await until(async () => browsers() === 1, 4000);
check("no_activation_bar_only", !fc && (await bar()) && browsers() === 1, "picker=" + !!fc + " " + st);
await page.evaluate(() => document.getElementById("import-input").dispatchEvent(new Event("cancel")));
await until(async () => browsers() === 0, 6000);
// 4) Append (browse inside a .blend) → never the system picker, bar shown
await userClick();
fcP = page.waitForEvent("filechooser", { timeout: 3000 }).catch(() => null);
await open("append");
fc = await fcP;
await until(async () => browsers() === 1, 4000);
check("append_bar_only", !fc && (await bar()) && browsers() === 1, "picker=" + !!fc + " " + st);
for (const l of logs.filter((l) => /U4|U3_|WEB_FILE_IMPORT/.test(l)).slice(0, 40)) console.log("LOG " + l.slice(0, 160));
console.log("U4 " + (bad ? "FAIL" : "PASS"));
await browser.close();
