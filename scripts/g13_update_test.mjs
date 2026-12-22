// G13.1/G13.2: a new version found while Blender runs. The service worker is faked (the page's side is tested; o1d / pwa_update test the
// real one): a finished render, an export that was not downloaded, a save that did not reach the disk → no reload without a tap; work
// done while the service worker copies the old build is in the autosave; another tab's update reloads this one without a 2nd update.
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs";
const FAKE = () => {
  const sw = new EventTarget(); sw.msgs = [];
  sw.send = (d) => sw.dispatchEvent(new MessageEvent("message", { data: d }));
  sw.controller = { postMessage: (m) => { sw.msgs.push(m); console.log("SWPOST " + m.type); if (m.type === "check") setTimeout(() => sw.send({ type: "version-ok" }), 50); } };
  sw.ready = Promise.resolve({ active: sw.controller }); sw.register = async () => ({}); window.__SW = sw;
  Object.defineProperty(Navigator.prototype, "serviceWorker", { configurable: true, get: () => sw });
};
const t = await newTab(FAKE), { page } = t, U = (r) => url("sw=1&autosave=900&restore=" + r);
const send = (d) => page.evaluate((x) => window.__SW.send(x), d);
const asked = () => page.evaluate(() => window.__SW.msgs.filter((m) => m.type === "update").length);
const bar = () => page.evaluate(() => { const b = document.getElementById("sw-update"); return b ? b.textContent : null; });
const reloaded = (n, s) => until(() => t.loads > n, s);

/* 1. a finished render */
await t.go(U("no")); await t.input();
await t.py("s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'; s.render.resolution_x = 64; s.render.resolution_y = 48; s.render.resolution_percentage = 100; bpy.ops.render.render()", 60);
check("after a render the file does not count as changed", (await t.py("r = bpy.data.is_dirty")) === false);
let n = t.loads; await send({ type: "update-available", v: 11 }); await until(bar, 15); await wait(3000);
check("finished render: no reload by itself", t.loads === n && (await asked()) === 0, await asked());
check("finished render: a bar asks", /render/.test((await bar()) || ""), await bar());
await t.edit("G13_R"); await wait(500);
if (await page.locator("#sw-update-go").count()) await page.locator("#sw-update-go").click(); else await page.locator("#sw-update").click().catch(() => {});
await until(asked, 15); check("tap: update starts", (await asked().catch(() => 0)) >= 1);
if (t.loads === n) { await send({ type: "updated" }).catch(() => {}); await reloaded(n, 20); }
check("tap: the page reloads", t.loads > n); t.replies.length = 0; await t.ready();
let home = await t.home(); check("tap: the render is in the browser files, once", (home || []).filter((f) => /^render_.*\.png$/.test(f)).length === 1, home);

/* 2. an export nobody downloaded */
await t.go(U("no")); await t.input(); await wait(4000); /* the export watcher takes its first look after 3 s */
await t.py("os.makedirs('/uploads', exist_ok=True); bpy.ops.wm.obj_export(filepath='/uploads/g13.obj', export_materials=False)", 30);
await until(() => page.locator("#export-bar .export-dl").count(), 15);
n = t.loads; await send({ type: "update-available", v: 12 }); await until(bar, 15); await wait(3000);
check("export not downloaded: no reload by itself", t.loads === n && (await asked()) === 0 && /export/.test((await bar()) || ""), await bar());
await page.locator("#export-bar .export-dl", { hasText: "g13.obj" }).click({ timeout: 3000 }).catch(() => {});
await until(asked, 15); check("export downloaded: the update goes on by itself", (await asked()) === 1 && !(await bar()));

/* 3. work while the service worker copies the old build (G13.2) */
await t.go(U("no")); await t.input(); await t.edit("G13_A"); await wait(500);
n = t.loads; await send({ type: "update-available", v: 13 }); await until(asked, 20);
check("dirty scene: saved, update asked for", (await asked()) === 1 && t.saw(/^AUTOSAVE update/));
for (let i = 0; i < 4; i++) { await t.input(); await wait(400); } await t.edit("G13_B"); await t.input();
await send({ type: "updated" }); await wait(1000);
check("no reload under the user's hands", t.loads === n);
await reloaded(n, 25); check("reload once it is quiet", t.loads > n);
t.replies.length = 0; await page.evaluate(() => 0).catch(() => {}); await t.ready(); home = await t.home();
await t.go(U("auto")); await until(() => t.saw(/^WEB_RESTORED/), 20); await wait(1000);
let o = await t.objs(); check("the work done during the copy is restored", !!o && o.includes("G13_A") && o.includes("G13_B"), { o, home });

/* 4. another tab updated */
n = t.loads; t.lines.length = 0; await send({ type: "peer-updated", v: 14 }); await reloaded(n, 25);
check("another tab updated: this one reloads, no 2nd update", t.loads > n && !t.saw(/^SWPOST update/), (await page.evaluate(() => sessionStorage.getItem("auto_upd")).catch(() => null)));
await finish("g13_update");
