// Every operator that writes a file: Blender's browser opens, confirm with the folder and name it proposes → the page offers the file for download, it is not empty.
// TEST=exp_ops scripts/asyncpipe_win.sh, ONLY="fbx uv".
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs";
const only = (process.env.ONLY || "").split(" ").filter(Boolean), CT = (type) => `w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height); a.type = '${type}'; rg = next(x for x in a.regions if x.type == 'WINDOW')\n`;
const CASES = [ /* name, operator, editor, expected extensions, preparation */
  ["obj", "wm.obj_export", "VIEW_3D", [".obj", ".mtl"]], ["fbx", "export_scene.fbx", "VIEW_3D", [".fbx"]], ["glb", "export_scene.gltf", "VIEW_3D", [".glb"]],
  ["stl", "wm.stl_export", "VIEW_3D", [".stl"]], ["ply", "wm.ply_export", "VIEW_3D", [".ply"]],
  ["gp_svg", "wm.grease_pencil_export_svg", "VIEW_3D", [".svg"], "bpy.ops.object.grease_pencil_add(type='MONKEY')"], ["gp_pdf", "wm.grease_pencil_export_pdf", "VIEW_3D", [".pdf"], "bpy.ops.object.grease_pencil_add(type='MONKEY')"],
  ["bvh", "export_anim.bvh", "VIEW_3D", [".bvh"], "bpy.ops.object.armature_add()"], ["uv", "uv.export_layout", "IMAGE_EDITOR", [".png"], "bpy.context.view_layer.objects.active = bpy.data.objects['Cube']; bpy.ops.object.mode_set(mode='EDIT')"],
  ["img", "image.save_as", "IMAGE_EDITOR", [".png"], "a.spaces.active.image = bpy.data.images.new('Paint', 16, 16)"], ["render", "image.save_as", "IMAGE_EDITOR", [".png"], "s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'; s.render.resolution_x = s.render.resolution_y = 64; bpy.ops.render.render(); a.spaces.active.image = bpy.data.images['Render Result']"],
  ["text", "text.save_as", "TEXT_EDITOR", [".py"], "t = bpy.data.texts.new('script.py'); t.write('import bpy\\nprint(len(bpy.data.objects))'); a.spaces.active.text = t"],
  ["keys", "preferences.keyconfig_export", "PREFERENCES", [".py"]],
];
const t = await newTab(), { page } = t; page.on("pageerror", (e) => check("page error", false, String(e).slice(0, 200)));
await t.go(url("autosave=900&restore=no")); await wait(3000); await page.keyboard.press("Escape"); await wait(500);
for (const [name, op, area, exts, prep] of CASES) {
  if (only.length && !only.includes(name)) continue;
  await t.py("if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')\nr = 1"); await page.evaluate(() => document.getElementById("export-bar")?.querySelector("button:last-child")?.click()); /* ✕ */
  const pre = await t.py(CT(area) + `with bpy.context.temp_override(window=w, area=a, region=rg): ${prep || "pass"}\nr = 1`, 60); if (pre !== 1) { check(name + " prepared", false, pre); continue; }
  await wait(600); await page.mouse.move(700 + Math.random() * 9, 400); const n0 = t.lines.length, dl = []; const on = (d) => dl.push(d.suggestedFilename()); page.on("download", on);
  const inv = await t.py(CT(area) + `with bpy.context.temp_override(window=w, area=a, region=rg): r = str(bpy.ops.${op}('INVOKE_DEFAULT'))`); await wait(1500);
  const where = await t.py("r = None\nfor w in bpy.context.window_manager.windows:\n    for a in w.screen.areas:\n        if a.type == 'FILE_BROWSER':\n            p = a.spaces.active.params; r = [p.directory.decode(), p.filename]\n            with bpy.context.temp_override(window=w, area=a, region=next(x for x in a.regions if x.type == 'WINDOW'), space_data=a.spaces.active): bpy.ops.file.execute()", 60);
  const offered = () => page.evaluate(() => [...document.querySelectorAll("#export-bar .export-dl")].filter(() => document.getElementById("export-bar").style.display !== "none").map((b) => b.dataset.path));
  const ok = await until(async () => { const l = [...(await offered()), ...dl]; return exts.every((e) => l.some((p) => p.endsWith(e))) && l; }, 12); page.off("download", on);
  const sizes = ok ? await t.py(`r = [os.path.getsize(p) for p in ${JSON.stringify(ok)} if p.startswith('/') and os.path.exists(p)]`) : null;
  check(name, ok && sizes.every((x) => x > 20), [op, inv, where, ok || await offered(), sizes, ok ? "" : t.lines.slice(n0).filter((l) => /rror|Cannot|WEB_|ermission/.test(l)).slice(-4)]);
}
await finish("exp_ops");
