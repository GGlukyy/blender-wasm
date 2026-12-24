// Pipeline seed (main.js "Pipeline seed"): after 30 s in Solid the first Material Preview and Rendered of a cold browser do not freeze Blender (PC build, Chrome).
// ONLY=0: the same with ?pipewarm=0 (for comparison, never fails).
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs"; import { mkdirSync } from "node:fs"; mkdirSync("out", { recursive: true });
const off = process.env.ONLY === "0", t = await newTab(), { page } = t, hb = [], ram = [];
page.on("console", (m) => { const x = /^HB ([\d.]+)/.exec(m.text()); if (x) hb.push(+x[1]); });
await t.go(url("autosave=900&restore=no" + (off ? "&pipewarm=0" : ""))); await t.input(); await page.keyboard.press("Escape"); await wait(3000);
await t.py(`import time
def _hb():
    print('HB %.2f' % time.time(), flush=True); return 0.1
bpy.app.timers.register(_hb, persistent=True); r = 1`);
const gap = (n) => Math.max(0, ...hb.slice(n).map((v, i, a) => i ? v - a[i - 1] : 0));
const w = off ? (await wait(30000), null) : await until(() => t.lines.find((l) => /^PIPE_WARM/.test(l)), 60); if (!off) { console.log(w); check("the seed was compiled", /^PIPE_WARM (\d+) of \1 /.test(w || ""), w); check("Solid stays responsive meanwhile", gap(0) < 1, +gap(0).toFixed(2)); }
for (const s of ["MATERIAL", "RENDERED"]) {
  const n = hb.length; await t.py(`w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height); a.spaces[0].shading.type = '${s}'; r = 1`, 200); await wait(15000);
  const g = gap(n); if (off) console.log(`without the seed ${s}: longest gap ${g.toFixed(1)} s`); else check(`first ${s}: longest gap < 3 s`, g < 3, +g.toFixed(2));
}
if (!off) check("no error", !t.lines.some((l) => /PIPE_INVALID|WGPU_UNCAPTURED|WGPU_PIPE_BAD/.test(l)), t.lines.filter((l) => /PIPE_INVALID|WGPU_UNCAPTURED/.test(l)).slice(0, 3));
await page.screenshot({ path: "out/pipewarm.png" }); if (off) check("measured", true); await finish("pipewarm");
