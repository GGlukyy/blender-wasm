// Drag and drop inside of Blender with the real mouse of the browser: outliner, asset browser, file browser, fields. TEST=dnd scripts/asyncpipe_win.sh   (ONLY=name,name; SHOT=1 pictures)
import { newTab, url, wait, check, finish } from "./g13_lib.mjs";
const t = await newTab(), { page } = t, only = (process.env.ONLY || "").split(",").filter(Boolean);
await t.go(url("autosave=900&restore=no")); await wait(2500); await page.keyboard.press("Escape"); await wait(500);
const H = `
import math
from mathutils import Vector
from bpy_extras.view3d_utils import location_3d_to_region_2d
D = bpy.data; O = bpy.ops; C = bpy.context
w = C.window_manager.windows[0]
def area(t): return max((a for a in w.screen.areas if a.type == t), key=lambda a: a.width * a.height)
def reg(a, k='WINDOW'): return next(r for r in a.regions if r.type == k)
def ov(t): a = area(t); return C.temp_override(window=w, screen=w.screen, area=a, region=reg(a))
def px(x, y): return [round(x), round(w.height - y)]
def row(n, f=.29): r = reg(area('OUTLINER')); return px(r.x + r.width * f, r.y + r.height - 4 - 20 * (n + .5))
def p3(*c): a = area('VIEW_3D'); r = reg(a); p = location_3d_to_region_2d(r, a.spaces[0].region_3d, Vector(c)); return px(r.x + p.x, r.y + p.y)
def at(t, x, y, k='WINDOW'): r = reg(area(t), k); return px(r.x + (x if x >= 0 else r.width + x), r.y + r.height - y)
def fresh(two=True):
    global w
    O.wm.read_homefile(use_factory_startup=True, app_template=''); w = C.window_manager.windows[0]; C.preferences.view.show_splash = False
    for o in list(D.objects): D.objects.remove(o)
    with ov('VIEW_3D'):
        O.mesh.primitive_cube_add(location=(-2, 0, 0)); C.object.name = 'A'
        if two: O.mesh.primitive_cube_add(location=(2, 0, 0)); C.object.name = 'B'
    C.preferences.view.show_splash = False
    for o in D.objects: o.data.materials.clear()
`;
const py = (s, sec) => t.py(H + s, sec);
const drag = async (a, b, keys = []) => { await page.mouse.move(...a); await wait(300); await page.mouse.down(); await wait(80); await page.mouse.move(a[0] + 9, a[1]); await wait(80); for (const k of keys) await page.keyboard.down(k);
  for (let i = 1; i <= 20; i++) { await page.mouse.move(a[0] + (b[0] - a[0]) * i / 20, a[1] + (b[1] - a[1]) * i / 20); await wait(25); } await wait(500); if (process.env.SHOT) await page.screenshot({ path: `out/dnd_${++n}.png` }); await page.mouse.up(); for (const k of keys) await page.keyboard.up(k); await wait(900); };
let n = 0; const test = async (name, f) => { if (only.length && !only.includes(name)) return; { const r = await py("fresh(); r = 1"); if (r !== 1) console.log("fresh:", r); } await wait(900); try { await f(); } catch (e) { check(name, false, String(e).slice(0, 200)); } };

await test("collection", async () => { await py("c = D.collections.new('C2'); w.scene.collection.children.link(c); r = 1"); await wait(500);   // rows: Scene Collection, Collection, A, B, C2
  await drag(...await py("r = [row(3), row(4)]")); const v = await py("r = [[o.name for o in c.objects] for c in (D.collections['Collection'], D.collections['C2'])]"); check("outliner: object dragged into another collection", JSON.stringify(v) === '[["A"],["B"]]', v); });
await test("link", async () => { await py("c = D.collections.new('C2'); w.scene.collection.children.link(c); r = 1"); await wait(500);
  await drag(...await py("r = [row(3), row(4)]"), ["Control"]); const v = await py("r = [sorted(o.name for o in c.objects) for c in (D.collections['Collection'], D.collections['C2'])]"); check("outliner: Ctrl = linked to both collections", JSON.stringify(v) === '[["A","B"],["B"]]', v); });
await test("parent", async () => { await drag(...await py("r = [row(3), row(2)]"), ["Shift"]); const v = await py("r = [o.parent.name if o.parent else None for o in (D.objects['A'], D.objects['B'])]"); check("outliner: Shift = parent", JSON.stringify(v) === '[null,"A"]', v); });
await test("material", async () => { await py("m = D.materials.new('Red'); D.objects['A'].data.materials.append(m); r = 1"); await wait(400); await page.mouse.move(...await py("r = row(2)")); await page.keyboard.press("Shift+A"); await wait(700);   // everything expanded: A, mesh, Red, B…
  const k = await py("r = [row(4, .45), p3(2, 0, 0)]"); await drag(...k); const v = await py("r = [m.name if m else None for m in D.objects['B'].data.materials]"); check("outliner: material dropped on an object of the 3D View", JSON.stringify(v) === '["Red"]', v); });
await test("modifier", async () => { await py("D.objects['A'].modifiers.new('Bev', 'BEVEL'); area('VIEW_3D').type = 'OUTLINER'; r = 1"); await wait(400); await page.mouse.move(...await py("r = row(2)")); await page.keyboard.press("Shift+A"); await wait(700);
  const rows = await py("r = [row(k, .06) for k in (4, 5, 6, 7)] + [row(5, .105)]"); rows[0] = rows[4]; await drag(rows[0], rows[2]); let v = await py("r = [m.name for m in D.objects['B'].modifiers]"); if (!v.length) { await drag(rows[0], rows[3]); v = await py("r = [m.name for m in D.objects['B'].modifiers]"); } check("outliner: modifier dropped on another object", JSON.stringify(v) === '["Bev"]', v); });
await test("objfield", async () => { await py("m = D.objects['A'].modifiers.new('Boo', 'BOOLEAN'); C.view_layer.objects.active = D.objects['A']; a = area('PROPERTIES'); a.spaces.active.context = 'MODIFIER'; r = 1"); await wait(700);
  const y = await py("r = [row(3), at('PROPERTIES', -60, 194), at('PROPERTIES', -60, 219), at('PROPERTIES', -60, 169)]"); let v; for (const b of y.slice(1)) { await drag(y[0], b); v = await py("o = D.objects['A'].modifiers['Boo'].object; r = o.name if o else None"); if (v) break; } check("outliner: object dropped on an object field", v === "B", v); });
await test("geonode", async () => { await py("g = D.node_groups.new('G', 'GeometryNodeTree'); m = D.objects['A'].modifiers.new('GN', 'NODES'); m.node_group = g; C.view_layer.objects.active = D.objects['A']; area('VIEW_3D').ui_type = 'GeometryNodeTree'; r = 1"); await wait(900);
  await drag(...await py("r = [row(3), at('NODE_EDITOR', 400, 300)]")); const v = await py("r = [(n.bl_idname, n.inputs[0].default_value.name if n.inputs and n.inputs[0].default_value else None) for n in D.node_groups['G'].nodes]"); check("outliner: object dropped into Geometry Nodes = Object Info", v && v.some((x) => x[0] === "GeometryNodeObjectInfo" && x[1] === "B"), v); });
await test("image", async () => { await py("i = D.images.new('Pic', 8, 8); i.pack(); i.use_fake_user = True; m = D.materials.new('M'); m.use_nodes = True; D.objects['A'].data.materials.append(m); C.view_layer.objects.active = D.objects['A']; area('VIEW_3D').ui_type = 'ShaderNodeTree'; a = area('OUTLINER'); a.spaces.active.display_mode = 'LIBRARIES'; r = 1"); await wait(900);
  await page.mouse.move(...await py("r = row(2)")); await page.keyboard.press("Control+f"); await wait(400); await page.keyboard.type("Pic"); await page.keyboard.press("Enter"); await wait(700); if (process.env.SHOT) await page.screenshot({ path: "out/dnd_img.png" });
  let v; for (const k of [2, 1, 3]) { await drag(...await py(`r = [row(${k}, .4), at('NODE_EDITOR', 400, 420)]`)); v = await py("r = [n.image.name for n in D.materials['M'].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]"); if (v.length) break; } check("outliner: image dropped into the Shader Editor", JSON.stringify(v) === '["Pic"]', v); });
await test("color", async () => { await py("m = D.materials.new('M'); m.diffuse_color = (1, 0, 0, 1); m.use_nodes = True; D.objects['A'].data.materials.append(m); C.view_layer.objects.active = D.objects['A']; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (0, .5, 0, 1); n = m.node_tree.nodes.new('ShaderNodeBsdfDiffuse'); n.location = (-100, -500); n.inputs[0].default_value = (1, 0, 0, 1); area('VIEW_3D').ui_type = 'ShaderNodeTree'; r = 1"); await wait(900); await py("ov_ = ov('NODE_EDITOR')\nwith ov_: O.node.view_all()\nr = 1"); await wait(900);
  const k = await py("def nx(n, dx, dy):\n    s = C.preferences.system.ui_scale; r = reg(area('NODE_EDITOR')); p = r.view2d.view_to_region((n.location_absolute.x + dx) * s, (n.location_absolute.y - dy) * s, clip=False); return px(r.x + p[0], r.y + p[1])\nN = D.materials['M'].node_tree.nodes; r = [nx(N['Diffuse BSDF'], 120, 56), nx(N['Principled BSDF'], 180, 56)]");
  await drag(...k); const v = await py("r = [round(x, 2) for x in D.materials['M'].node_tree.nodes['Principled BSDF'].inputs[0].default_value]"); check("a color dragged from one field onto another", JSON.stringify(v) === "[1,0,0,1]", v); });
await test("asset", async () => { await py("m = D.materials.new('AssMat'); m.asset_mark(); D.objects['A'].asset_mark(); area('DOPESHEET_EDITOR').ui_type = 'ASSETS'; r = 1"); await wait(1500);
  await py("a = area('FILE_BROWSER'); a.spaces.active.params.asset_library_reference = 'LOCAL'; r = 1"); await wait(500);
  const g = await py("a = next(x for x in w.screen.areas if x.type == 'VIEW_3D'); r = [a.x, a.y, a.width, a.height]"); await page.mouse.move(g[0] + 500, 850 - g[1] + 1); await page.mouse.down(); await page.mouse.move(g[0] + 500, 700, { steps: 8 }); await page.mouse.move(g[0] + 500, 560, { steps: 8 }); await page.mouse.up(); await wait(2500);
  if (process.env.SHOT) await page.screenshot({ path: "out/dnd_asset.png" }); const s = await py("a = area('FILE_BROWSER'); r = [a.width, a.height, at('FILE_BROWSER', 50, 50), at('FILE_BROWSER', 162, 50), p3(2, 0, 0), p3(0, 0, -1.5)]"); let v;
  for (const f of [s[3], s[2]]) { await drag(f, s[4]); v = await py("r = [[m.name if m else None for m in D.objects['B'].data.materials], len(D.objects)]"); if (v[0].length) break; } check("asset browser: material asset dropped on an object", v && v[0][0] === "AssMat", v);
  const c0 = v[1]; for (const f of [s[2], s[3]]) { await drag(f, s[5]); v = await py("r = len(D.objects)"); if (v > c0) break; } check("asset browser: object asset dropped into the view", v > c0, [c0, v]); });
await test("filebrowser", async () => { await py("i = D.images.new('fb', 16, 16); i.filepath_raw = '/tmp/dndf/fb.png'; os.makedirs('/tmp/dndf', exist_ok=True); i.file_format = 'PNG'; i.save(); D.images.remove(i); area('DOPESHEET_EDITOR').ui_type = 'FILES'; r = 1"); await wait(1500); await py("a = area('FILE_BROWSER'); a.spaces.active.params.directory = b'/tmp/dndf/'; r = 1"); await wait(500);
  const g = await py("a = next(x for x in w.screen.areas if x.type == 'VIEW_3D'); r = [a.x, a.y, a.width, a.height]"); await page.mouse.move(g[0] + 500, 850 - g[1] + 1); await page.mouse.down(); await page.mouse.move(g[0] + 500, 700, { steps: 8 }); await page.mouse.move(g[0] + 500, 560, { steps: 8 }); await page.mouse.up(); await wait(2000);
  if (process.env.SHOT) await page.screenshot({ path: "out/dnd_file.png" }); const s = await py("r = [at('FILE_BROWSER', 60, 12), at('FILE_BROWSER', 60, 40), at('FILE_BROWSER', 60, 60), p3(0, 0, 1.5)]"); let v; for (const f of s.slice(0, 3)) { await drag(f, s[3]); v = await py("r = [o.data.name for o in D.objects if o.type == 'EMPTY' and o.data]"); if (v.length) break; } check("file browser: image dropped into the 3D View", v && v[0] === "fb.png", v); });
/* 5.3.1 dies on desktop when the outliner is clicked before its first redraw after a file was opened (tree_display == null, evsim2 ol_dbl): impatient clicks while a file opens */
await test("impatient", async () => { await py("O.wm.save_as_mainfile(filepath='/tmp/imp.blend', copy=True); r = 1"); let v;
  for (let k = 0; k < 4; k++) { const spots = await py("r = [row(2), row(3), at('PROPERTIES', 100, 60), p3(2, 0, 0), row(1), px(60, w.height - 12)]"); const p = t.py("import time; time.sleep(1.2); " + (k % 2 ? "bpy.ops.wm.read_homefile(use_factory_startup=True)" : "bpy.ops.wm.open_mainfile(filepath='/tmp/imp.blend')") + "; r = 7", 30); await wait(400);
    for (let i = 0; i < 3; i++) for (const s of spots.slice(0, 5)) { await page.mouse.click(...s); await wait(30); if (i === 1) await page.mouse.dblclick(...s); } await p; await wait(1500); v = await t.py("r = 5", 15); if (v !== 5) break; await page.keyboard.press("Escape"); if (k % 2) await py("fresh(); r = 1"); }
  check("clicks while a file opens", v === 5, v); });
await finish("dnd");
