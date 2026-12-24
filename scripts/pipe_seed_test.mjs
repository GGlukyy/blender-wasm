// Records demo/public/pipe-seed.json (PC build): the built-in EEVEE pipelines of the first Material Preview / Rendered, see "Pipeline seed" in main.js.
// Codes are references into wgsl-cache.json + one splice (what webgpu_shader.cc changes after the translation). Run by scripts/pipe_seed_win.sh.
import { newTab, url, wait, check, finish } from "./g13_lib.mjs"; import { readFileSync, writeFileSync } from "node:fs";
const seed = new Map(JSON.parse(readFileSync("out/wgsl-cache.json", "utf8"))), codes = new Map(), pipes = new Set(); let on = false;
const t = await newTab(), { page } = t;
await page.exposeFunction("__rec", (m) => { if (m.code) codes.set(m.code, m.text); else if (on) pipes.add(m.pipe); });
await page.addInitScript(() => { if (location.protocol.startsWith("http")) new BroadcastChannel("blender-piperec").onmessage = (e) => window.__rec(e.data); });
await t.go(url("autosave=900&restore=no&piperec=1")); await wait(6000); await t.input(); await page.keyboard.press("Escape"); await wait(3000); on = true;
const V = `w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height); s = a.spaces[0]; `;
for (const step of ["s.shading.type = 'MATERIAL'", "s.shading.type = 'RENDERED'", "s.shading.type = 'SOLID'", "s.shading.type = 'MATERIAL'; s.shading.use_scene_lights = True; s.shading.use_scene_world = True", "s.shading.type = 'RENDERED'; bpy.context.scene.eevee.use_raytracing = True", "bpy.context.scene.eevee.use_raytracing = False; s.shading.type = 'SOLID'"]) { await t.py(V + step + "; r = 1", 400); await wait(12000); }
const vals = [...seed.entries()], out = { codes: {}, pipes: [] }; let exact = 0, spliced = 0, lost = 0;
const byText = new Map(vals.map(([k, v]) => [v, k]));
const ref = (h) => {
  if (out.codes[h]) return true; const x = codes.get(h); if (x === undefined) return false;
  if (byText.has(x)) { out.codes[h] = [byText.get(x)]; exact++; return true; }
  let best = null;
  for (const [k, v] of vals) { if (Math.abs(v.length - x.length) > 4000) continue; let a = 0; const n = Math.min(v.length, x.length); while (a < n && v[a] === x[a]) a++; let b = 0; while (b < n - a && v[v.length - 1 - b] === x[x.length - 1 - b]) b++; const ins = x.length - a - b; if (!best || ins < best[3].length) best = [k, a, v.length - a - b, x.slice(a, x.length - b)]; }
  if (!best || best[3].length > 6000) { lost++; return false; } out.codes[h] = best; spliced++; return true;
};
for (const p of pipes) { const [, , v, f, c] = JSON.parse(p); if ([v, f, c].every((s) => !s || ref(s.m))) out.pipes.push(p); }
writeFileSync("out/pipe-seed.json", JSON.stringify(out)); console.log(`pipes ${out.pipes.length} of ${pipes.size}, codes: ${exact} from the shader seed, ${spliced} with a splice, ${lost} lost, ${JSON.stringify(out).length} bytes`);
check("most pipelines can be made from the shader seed", out.pipes.length > 40 && out.pipes.length > pipes.size * .9, out.pipes.length); await finish("pipe_seed");
