// Preview panels (Properties: light, material) and node previews (experimental) in the Shader Editor: the job starts while the region
// draws, on the web it ran inside the draw and waited for the GPU main lock for ever (23. 12., found by a real file: race_spaceship.blend).
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs";
import { mkdirSync } from "node:fs"; mkdirSync("out/previews", { recursive: true });
const t = await newTab(), { page } = t;
await t.go(url("autosave=900&restore=no")); await wait(3000); await t.input(); await page.keyboard.press("Escape"); await wait(500);
await t.py(`
m = bpy.data.objects['Cube'].active_material; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (1, .02, .02, 1); bpy.data.objects['Light'].data.color = (.1, 1, .1); bpy.data.objects['Light'].data.type = 'AREA'; bpy.data.objects['Light'].data.energy = 60
r = 1`);
const done = () => t.lines.filter((l) => /WM_JOB sync done 'Generating shader preview/.test(l)).length;
/* mean colour of the picture (centre of the preview, under the panel header) */
const colour = async (x0, y0, x1, y1, n) => { const b = await page.screenshot({ path: `out/previews/${n}.png` }); return page.evaluate(async ([s, x0, y0, x1, y1]) => { const i = new Image(); i.src = "data:image/png;base64," + s; await i.decode(); const c = document.createElement("canvas"); c.width = i.width; c.height = i.height; const g = c.getContext("2d"); g.drawImage(i, 0, 0); const d = g.getImageData(x0, y0, x1 - x0, y1 - y0).data, r = [0, 0, 0]; for (let k = 0; k < d.length; k += 4) for (let j = 0; j < 3; j++) r[j] += d[k + j]; return r.map((v) => Math.round(v / (d.length / 4))); }, [b.toString("base64"), x0, y0, x1, y1]); };
for (const [n, ob, tab, big] of [["LIGHT", "Light", "DATA", 1], ["MATERIAL", "Cube", "MATERIAL", 0]]) {
  const d = done(); await t.py(`bpy.context.view_layer.objects.active = bpy.data.objects['${ob}']`); await wait(1000); /* the tabs of the new object exist after a redraw */
  await t.py(`w = bpy.context.window_manager.windows[0]; s = [a for a in w.screen.areas if a.type == 'PROPERTIES'][0].spaces[0]\ns.context = '${tab}'`); await wait(1500); const y0 = tab === 'DATA' ? 288 : 373; await page.mouse.move(1230, y0); await wait(300); await page.mouse.click(1230, y0); /* Preview = the first panel, closed */
  const ok = await until(() => done() > d, 90); await wait(4000); const alive = (await t.py("r = 1", 30)) === 1; check(n + ": the preview is rendered, Blender runs", ok && alive);
  if (!alive) await finish("previews");
  const y = y0 + 97, c = await colour(1250, y - 40, 1330, y + 40, n.toLowerCase()); check(n + ": the picture has its colour", c[big] > 1.2 * Math.max(...c.filter((_, i) => i !== big)), c);
}
/* node previews (Shader Editor ▸ Overlays ▸ Previews) */
const nd = () => t.lines.filter((l) => /WM_JOB sync done 'Generating shader previews/.test(l)).length;
await t.py(`w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width); bpy.context.preferences.view.show_developer_ui = True; bpy.context.preferences.experimental.use_shader_node_previews = True; a.ui_type = 'ShaderNodeTree'; s = a.spaces[0]
s.overlay.show_previews = True; n = bpy.data.objects['Cube'].active_material.node_tree.nodes
x = n.new('ShaderNodeTexChecker'); x.location = (-300, 200); x.show_preview = True; bpy.data.objects['Cube'].active_material.node_tree.links.new(x.outputs[0], n['Principled BSDF'].inputs['Base Color'])
n['Principled BSDF'].show_preview = True; r = 1`);
const ok = await until(() => nd() > 0, 60); await wait(4000); const alive = (await t.py("r = 1", 30)) === 1; await page.screenshot({ path: "out/previews/nodes.png" }).catch(() => {}); check("node previews: rendered, Blender runs", ok && alive);
check("no Python error", !t.saw(/^Traceback/)); await finish("previews");
