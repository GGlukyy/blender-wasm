// Pipelines of materials compile in the background (23. 12.): the first Material Preview must not freeze Blender. AP_FILE=1: opens the file served
// on :4182, else a scene with 24 different materials. Reports the longest gap of a 0.1 s heartbeat on Blender's thread, the time until everything is
// compiled, and compares the settled picture with ?env=WGPU_SYNC_PIPES (= the old way). LIMIT = longest gap allowed in s.
import { newTab, url, wait, until, check, finish, Q } from "./g13_lib.mjs"; import { SCENE } from "./asyncpipe_scene.mjs"; import { mkdirSync } from "node:fs"; mkdirSync("out/ap", { recursive: true });
const FILE = !!process.env.AP_FILE, sim = /webkit_sim=1/.test(Q), LIMIT = +(process.env.LIMIT || (sim ? 12 : 4)), modes = (process.env.MODES || "async,sync").split(","), shots = {};
const HB = `import time
def _hb():
    t = time.time(); print('HB %.2f' % t, flush=True); return 0.1
bpy.app.timers.register(_hb, persistent=True); r = 1`;
for (const mode of modes) {
  const t = await newTab(), { page } = t, hb = [], tl = []; page.on("console", (m) => tl.push([Date.now() / 1000, m.text().slice(0, 130)])); page.on("console", (m) => { const x = /^HB ([\d.]+)/.exec(m.text()); if (x) hb.push(+x[1]); });
  await t.go(url("autosave=900&restore=no" + (mode === "sync" ? "&env=WGPU_SYNC_PIPES=1" : ""))); await wait(3000); await t.input(); await page.keyboard.press("Escape");
  if (FILE) { await page.evaluate(async () => { const b = new Uint8Array(await (await fetch("http://localhost:4182/")).arrayBuffer()); window.Module.FS.writeFile("/tmp/x.blend", b); }); await t.py("bpy.ops.wm.open_mainfile(filepath='/tmp/x.blend')", 90); } else await t.py(SCENE, 60);
  await wait(4000); await t.py(HB); const type = process.env.SHADING || "RENDERED", t0 = Date.now(), n0 = hb.length;
  await t.py(`w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height); s = a.spaces[0]
if bpy.context.scene.camera: s.region_3d.view_perspective = 'CAMERA'
s.overlay.show_overlays = ${FILE ? "s.overlay.show_overlays" : "False"}; s.shading.type = '${type}'; r = 1`, 400);
  const pend = () => page.evaluate(() => (window.Module._blender_web_pipelines_pending ? window.Module._blender_web_pipelines_pending() : 0) || ([...document.querySelectorAll('body > div')].some((d) => /Compiling shaders/.test(d.innerText) && getComputedStyle(d).display !== 'none') ? 0.5 : 0)); let most = 0, zero = 0, k = 0, waited = 0;
  while (zero < 9 && waited < 420) { const p = await pend(); most = Math.max(most, p); zero = p || !(hb.length > n0 + 5) || Date.now() / 1000 - hb.at(-1) > 1 ? 0 : zero + 1; if (process.env.SERIES && k++ % 6 === 0) await page.screenshot({ path: `out/ap/${mode}_t${String(Math.round((Date.now() - t0) / 1000)).padStart(3, "0")}.png` }).catch(() => {}); await wait(500); waited = (Date.now() - t0) / 1000; }
  const gaps = hb.slice(n0).map((v, i, a) => i ? v - a[i - 1] : 0), worst = Math.max(...gaps), slow = gaps.filter((g) => g > 1).map((g) => +g.toFixed(1)); console.log(`AP ${mode}: compiled after ${(waited - 3).toFixed(1)} s, longest gap ${worst.toFixed(1)} s, gaps > 1 s: ${JSON.stringify(slow)}, most pending ${most}`);
  if (process.env.WHY) { const i = gaps.indexOf(worst), a = hb[n0 + i - 1]; console.log(tl.filter((x) => x[0] > a - .3 && x[0] < a + worst + .3).map((x) => (x[0] - a).toFixed(2) + " " + x[1]).filter((x) => !/HB |WGPU_RP|STDIAG|G13R/.test(x)).slice(0, 90).join("\n")); }
  if (mode === "async") check(`Blender answers all the time (longest gap < ${LIMIT} s)`, worst < LIMIT, +worst.toFixed(2));
  if (mode === "async" && !process.env.SYNC_BUILD) check("pipelines were compiled in the background", most > 3, most);
  await wait(8000); shots[mode] = (await page.screenshot({ path: `out/ap/${mode}.png` })).toString("base64"); check(mode + ": no Python error", !t.saw(/^Traceback/)); const inv = t.lines.filter((l) => /PIPE_ASYNC|PIPE_INVALID|WGPU_ASYNC/.test(l)); check(mode + ": no rejected pipeline", !inv.length, inv.slice(0, 2)); if (modes.at(-1) !== mode) await page.close(); else if (shots.async && shots.sync) {
    const d = await page.evaluate(async ([a, b]) => { const g = async (s) => { const i = new Image(); i.src = "data:image/png;base64," + s; await i.decode(); const c = document.createElement("canvas"); c.width = i.width; c.height = i.height; const x = c.getContext("2d"); x.drawImage(i, 0, 0); return x.getImageData(60, 90, 1000, 620).data; }; const [x, y] = [await g(a), await g(b)]; let s = 0; for (let i = 0; i < x.length; i++) s += Math.abs(x[i] - y[i]); return s / x.length; }, [shots.async, shots.sync]); check("the settled picture is the same as with synchronous pipelines", d < 1, +d.toFixed(2)); }
}
await finish("asyncpipe");
