// S1 (security audit 22. 12.): what a LINK, a file name or a script inside an opened .blend may do in the PUBLISHED build (out/pages_s1).
// Playwright's navigator.webdriver is hidden, so the page behaves like for a visitor.
import { newTab, wait, until, check, finish } from "./g13_lib.mjs";
const BASE = process.env.BASE, dialogs = [];
const t = await newTab(() => { Object.defineProperty(Navigator.prototype, "webdriver", { get: () => false }); window.__WS = []; const W = window.WebSocket; window.WebSocket = class extends W { constructor(u) { super("ws://127.0.0.1:9/"); window.__WS.push(u); } }; });
const { page } = t; page.removeAllListeners("dialog"); page.on("dialog", (d) => { dialogs.push(d.message()); d.dismiss().catch(() => {}); });
const EVIL = "');print('PWNED');('";
const q = new URLSearchParams({ auto: "tmpl", tmpl: EVIL, autostart: "1", shadowpool: EVIL, env: "HOME=/tmp,WGSL_SEED_URL=https://example.invalid/x", autosave: "99999", instguard: "0", pipethrow: "all", restore: "discard", resetprefs: "1", lang: "en" });
const other = []; page.on("request", (r) => { if (!r.url().startsWith(BASE) && /^http/.test(r.url())) other.push(r.url()); });
await page.goto(BASE + "?" + q, { waitUntil: "load" }); await until(() => page.evaluate(() => crossOriginIsolated && !!document.getElementById("start-btn") && !document.getElementById("start-btn").disabled).catch(() => false), 90); await wait(4000);
check("a link does not start Blender by itself", !(await page.evaluate(() => !!window.__blenderStarted)));
check("test parameters are gone from the address, harmless ones stay", !/auto=|autostart|autosave|env=|instguard|pipethrow/.test(page.url()) && /lang=en/.test(page.url()), page.url().slice(0, 200));
if (!(await page.evaluate(() => !!window.__blenderStarted))) await page.locator("#start-btn").click();
await until(() => page.evaluate(() => !!(window.Module && window.Module.arguments)).catch(() => false), 30);
const a = await page.evaluate(() => window.Module.arguments.join("\n"));
check("nothing from the address gets into Blender's Python", !a.includes("PWNED"));
check("a link cannot discard the autosave, reset Preferences (asks) or slow the autosave down", !/_RESTORE = 'discard'/.test(a) && /if '0' == '1' and _os/.test(a) && /_AS_EVERY = float\('30'\)/.test(a) && dialogs.some((d) => /Preferences/.test(d)), dialogs);
await t.ready(); await wait(2000);
check("HOME is the browser storage, no request to other servers", (await t.py("r = os.environ.get('HOME')")) === "/opfs/home" && other.length === 0, other);
await page.evaluate(() => window.__scan("OPEN_REQ /uploads/a WEBGPU_LOST <img/src=x/onerror=window.__X=1>.blend")); await wait(500);
check("a file name is not HTML", !(await page.evaluate(() => !!document.getElementById("gpu-lost") || !!window.__X)));
/* a script inside a .blend */
const n = dialogs.length; await t.py("import json; json.dump({'action': 'connect', 'url': 'wss://example.invalid/', 'token': 't'}, open('/tmp/mcp_ctl.json', 'w'))"); await wait(2500);
check("Python cannot open a remote-control connection without a question", (await page.evaluate(() => window.__WS.length)) === 0 && dialogs.length > n, await page.evaluate(() => window.__WS));
await t.py(`os.makedirs('/uploads', exist_ok=True)
x = bpy.data.texts.new('r.py'); x.use_module = True; x.write("print('AUTORUN_' + 'B', flush=True)")
bpy.ops.wm.save_as_mainfile(filepath='/uploads/b.blend', copy=True); bpy.ops.wm.save_as_mainfile(filepath='/uploads/a.blend', copy=True)
bpy.ops.wm.open_mainfile(filepath='/uploads/a.blend', use_scripts=True)`, 40); await wait(2000);
const m = t.lines.filter((l) => /^AUTORUN_B/.test(l)).length; await page.evaluate(() => window.__fsw("/tmp/open_req.txt", "/uploads/b.blend")); await wait(4000);
check("Allow Execution for one file does not count for the next one", m === 1 && t.lines.filter((l) => /^AUTORUN_B/.test(l)).length === 1, [m, t.lines.filter((l) => /^AUTORUN_B/.test(l)).length]);
await page.evaluate(() => window.__scan("WEBGPU_LOST destroyed test")); check("a real GPU loss still shows the bar", await page.locator("#gpu-lost").isVisible());
await finish("s1_links");
