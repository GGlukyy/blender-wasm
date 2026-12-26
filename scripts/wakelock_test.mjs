// Screen wake lock while a render runs (an iPad locks itself after 2 minutes, Safari is suspended, the render stops). TEST=wakelock scripts/asyncpipe_win.sh
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs";
const t = await newTab(() => { window.__WL = { held: 0, n: 0 };
  Object.defineProperty(navigator, "wakeLock", { configurable: true, value: { request: async () => { __WL.held++; __WL.n++; const l = new EventTarget(); let on = true; l.release = async () => { if (on) { on = false; __WL.held--; l.dispatchEvent(new Event("release")); } }; window.__lastLock = l; return l; } } }); }), { page } = t;
await t.go(url("ipad=1&autosave=900&restore=no")); await wait(3000); await page.mouse.click(700, 450); await page.keyboard.press("Escape"); await wait(500);
const W = () => page.evaluate(() => ({ ...window.__WL })), CT = "w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas), key=lambda a: a.width * a.height); rg = next(x for x in a.regions if x.type == 'WINDOW'); s = bpy.context.scene\n";
let w = await W(); check("the first touch asks for permission and lets go", w.n >= 1 && w.held === 0, w);
const go = (n, op = "render.render", inv = "'INVOKE_DEFAULT', ") => t.py(CT + `s.render.engine = 'BLENDER_WORKBENCH'; s.render.resolution_x, s.render.resolution_y = 320, 180; s.render.filepath = '/tmp/wl/'; s.frame_start, s.frame_end = 1, ${n}\nwith bpy.context.temp_override(window=w, area=a, region=rg): r = str(bpy.ops.${op}(${inv}animation=True))`, 60);
const running = () => t.py("r = bpy.app.is_job_running('RENDER')"), idle = () => until(async () => !(await running()), 60);
await go(400); await wait(1500); w = await W(); check("Render Animation keeps the screen on", w.held === 1 && (await running()), w);
await page.evaluate(() => window.__lastLock.release()); await wait(200); await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange"))); await wait(500);
w = await W(); check("again after the browser dropped it (other app)", w.held === 1, w);
await page.keyboard.press("Escape"); await idle(); await wait(1500); w = await W(); check("Esc: the screen may sleep again", w.held === 0, w);
await go(20); await wait(300); await idle(); await wait(1500); const w2 = await W(); check("after the last frame too", w2.held === 0 && w2.n > w.n, w2);
await go(400, "render.opengl"); await wait(1500); w = await W(); check("Playblast", w.held === 1, w); await page.keyboard.press("Escape"); await idle(); await wait(1500);
const n0 = (await W()).n; await go(3, "render.render", ""); await wait(1500); w = await W(); check("a script that renders", w.n > n0 && w.held === 0, w);
await finish("wakelock");
