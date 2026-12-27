// Every operator that reads a file from the device: the system picker opens at once (user activation), one or more picked files → done, Blender's browser is gone.
// Not here: sound (the build has no audio library). Files: scripts/testdata/u4 (u4_ops_make.py). TEST=u4_ops scripts/asyncpipe_win.sh, ONLY="fbx obj2".
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs"; import { existsSync } from "node:fs";
const D = "u4files/", only = (process.env.ONLY || "").split(" ").filter(Boolean), CT = (type) => `w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height)\nif a.type != '${type}': a.type = '${type}' # setting it again resets the kind of node tree\nrg = next(x for x in a.regions if x.type == 'WINDOW')\n`;
const count = (c, n) => `len([o for o in bpy.data.${c} if o.name.startswith(('${n}', '${n.toLowerCase()}'))])`;
/* name, operator, editor, files, Python expression that is true afterwards, preparation */
const CASES = [
  ["obj", "wm.obj_import", "VIEW_3D", ["U4_obj1.obj", "U4_obj1.mtl"], count("objects", "U4_obj") + " == 1"], ["obj2", "wm.obj_import", "VIEW_3D", ["U4_obj1.obj", "U4_obj2.obj"], count("objects", "U4_obj") + " == 2"],
  ["fbx", "wm.fbx_import", "VIEW_3D", ["U4_fbx1.fbx"], count("objects", "U4_fbx") + " == 1"], ["fbx2", "wm.fbx_import", "VIEW_3D", ["U4_fbx1.fbx", "U4_fbx2.fbx"], count("objects", "U4_fbx") + " == 2"],
  ["fbx_old", "import_scene.fbx", "VIEW_3D", ["U4_fbx1.fbx"], count("objects", "U4_fbx") + " == 1"],
  ["glb", "import_scene.gltf", "VIEW_3D", ["U4_glb1.glb"], count("objects", "U4_glb") + " == 1"], ["glb2", "import_scene.gltf", "VIEW_3D", ["U4_glb1.glb", "U4_glb2.glb"], count("objects", "U4_glb") + " == 2"],
  ["stl2", "wm.stl_import", "VIEW_3D", ["U4_stl1.stl", "U4_stl2.stl"], count("objects", "U4_stl") + " == 2"], ["ply2", "wm.ply_import", "VIEW_3D", ["U4_ply1.ply", "U4_ply2.ply"], count("objects", "U4_ply") + " == 2"],
  ["svg", "import_curve.svg", "VIEW_3D", ["U4_svg1.svg"], "len(bpy.data.curves) > 0"], ["svg_gp", "wm.grease_pencil_import_svg", "VIEW_3D", ["U4_svg1.svg"], "any(o.type == 'GREASEPENCIL' for o in bpy.data.objects)"],
  ["vdb", "object.volume_import", "VIEW_3D", ["U4_vdb1.vdb"], "any(o.type == 'VOLUME' for o in bpy.data.objects)"],
  ["img", "image.open", "IMAGE_EDITOR", ["U4_img1.png"], count("images", "U4_img") + " == 1"], ["img2", "image.open", "IMAGE_EDITOR", ["U4_img1.png", "U4_img2.png"], count("images", "U4_img") + " == 2"], ["hdr", "image.open", "IMAGE_EDITOR", ["U4_hdr1.hdr"], count("images", "U4_hdr") + " == 1"],
  ["replace", "image.replace", "IMAGE_EDITOR", ["U4_img2.png"], "a.spaces.active.image.filepath.endswith('U4_img2.png')", "a.spaces.active.image = bpy.data.images.new('R', 4, 4)"],
  ["ref", "object.empty_image_add", "VIEW_3D", ["U4_img1.png"], "any(o.type == 'EMPTY' and o.data for o in bpy.data.objects)"],
  ["plane", "image.import_as_mesh_planes", "VIEW_3D", ["U4_img1.png"], "any(o.type == 'MESH' and o.name.startswith('U4_img') for o in bpy.data.objects)"],
  ["font", "font.open", "VIEW_3D", ["U4_fnt1.woff2"], "len(bpy.data.fonts) == n0 + 1", "bpy.ops.object.text_add(); n0 = len(bpy.data.fonts)"],
  ["text", "text.open", "TEXT_EDITOR", ["U4_txt1.py"], "'U4_txt1.py' in bpy.data.texts"],
  ["strip_img2", "sequencer.image_strip_add", "SEQUENCE_EDITOR", ["U4_img1.png", "U4_img2.png"], "sum(len(s.elements) for s in (bpy.context.scene.sequence_editor.strips_all if bpy.context.scene.sequence_editor else [])) == 2", "", ", move_strips_after_add=False"],
  /* the texture set of Node Wrangler (Ctrl + Shift + T): all pictures, also in different formats */
  ["nw_set", "node.nw_add_textures_for_principled", "NODE_EDITOR", ["U4_brick_diff_1k.jpg", "U4_brick_rough_1k.png", "U4_brick_nor_gl_1k.exr"], "sorted(l.to_socket.name for l in bpy.data.materials['NW'].node_tree.links if l.to_node.type == 'BSDF_PRINCIPLED') == ['Base Color', 'Normal', 'Roughness'] and len(bpy.data.images) >= 3", "bpy.ops.preferences.addon_enable(module='node_wrangler') if 'node_wrangler' not in bpy.context.preferences.addons else None; a.ui_type = 'ShaderNodeTree'; me = bpy.data.meshes.new('M'); o = bpy.data.objects.new('NW', me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; m = bpy.data.materials.new('NW'); m.use_nodes = True; me.materials.append(m); m.node_tree.nodes.active = m.node_tree.nodes['Principled BSDF']"],
  ["ext", "extensions.package_install_files", "PREFERENCES", ["U4_add1.zip"], "'u4addon' in str(bpy.context.preferences.addons.keys())"], ["addon_py", "preferences.addon_install", "PREFERENCES", ["u4addon.py"], "'u4addon' in str(list(m.__name__ for m in __import__('addon_utils').modules(refresh=True)))"],
];
const t = await newTab(), { page } = t; page.on("pageerror", (e) => { console.log("BAD  page error", String(e.stack || e).slice(0, 1500)); if (/Aborted|out of bounds/.test(String(e))) { console.log(t.lines.slice(-25).join("\n").slice(0, 4000)); check("Blender lives", false); finish("u4_ops"); } });
page.on("console", (m) => { if (/MEM_ERROR|Attempt to free|BMESH_ASSERT/.test(m.text())) check("no memory error", false, m.text().slice(0, 25000)); });
await t.go(url("u4=1&autosave=900&restore=no")); await wait(3000); await page.keyboard.press("Escape"); await wait(500);
const KEEP = "_U = bpy.app.driver_namespace\n", nb = () => t.py("r = sum(a.type == 'FILE_BROWSER' for w in bpy.context.window_manager.windows for a in w.screen.areas)");
for (const [name, op, area, files, want, prep, args = ""] of CASES) {
  if (only.length && !only.includes(name)) continue; if (!existsSync(D + files[0])) { console.log("BAD  no file " + files[0]); continue; }
  
  const st = await t.py(CT(area) + `for c in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.images, bpy.data.sounds, bpy.data.texts, bpy.data.volumes, bpy.data.materials): [c.remove(x) for x in list(c)]
try: bpy.context.scene.sequence_editor_clear(); ${area === "SEQUENCE_EDITOR" ? "bpy.context.scene.sequence_editor_create(); bpy.context.workspace.sequencer_scene = bpy.context.scene" : "pass"}
except Exception as e: print('PREP', e)
n0 = 0
with bpy.context.temp_override(window=w, area=a, region=rg): ${prep || "pass"}
bpy.app.driver_namespace['n0'] = n0; r = 1`); if (st !== 1) { check(name + " prepared", false, st); continue; }
  await wait(400); await page.mouse.click(700, 843); /* user activation */
  const fcP = page.waitForEvent("filechooser", { timeout: 4000 }).catch(() => null);
  const inv = await t.py(CT(area) + `with bpy.context.temp_override(window=w, area=a, region=rg): r = str(bpy.ops.${op}('INVOKE_DEFAULT'${args}))`);
  let fc = await fcP; const auto = !!fc;
  if (!fc && /RUNNING/.test(inv)) { const p2 = page.waitForEvent("filechooser", { timeout: 4000 }).catch(() => null); await page.locator("#import-btn").click({ timeout: 3000 }).catch(() => {}); fc = await p2; }
  await page.mouse.move(700 + Math.random() * 9, 400); /* Blender takes the area under the mouse for the one of the browser */ await wait(200);
  if (fc) await fc.setFiles(files.map((f) => D + f));
  const ok = () => t.py(`w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height); n0 = bpy.app.driver_namespace['n0']; r = bool(${want})`);
  const one = fc && !!(await until(async () => (await ok()) === true, 9)), left = await until(async () => (await nb()) === 0, 5) ? 0 : await nb();
  check(name, auto && one && !left, [op, auto ? "picker" : "no picker", one ? "done" : "NOT done", left ? "browser still open" : "", inv, one ? "" : t.lines.filter((l) => /U3_|U4|rror/.test(l)).slice(-(process.env.WHY || 3))]);
  await t.py("for w in bpy.context.window_manager.windows:\n    for a in list(w.screen.areas):\n        if a.type == 'FILE_BROWSER':\n            with bpy.context.temp_override(window=w, area=a, region=next(x for x in a.regions if x.type == 'WINDOW')):\n                try: bpy.ops.file.cancel()\n                except Exception: pass\nr = 1"); await wait(1200);
}
await finish("u4_ops");
