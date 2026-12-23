// G16 #6 big images, #7 click inside of a circle without faces, #8 Depth pass with grease pencil, #9 #10 buttons without a library say so, #11 kept preferences.
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs";
const t = await newTab(), { page } = t; await t.go(url("autosave=900&restore=no")); await wait(3000); await t.input(); await page.keyboard.press("Escape"); await wait(500);
const CT = "w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height); rg = next(x for x in a.regions if x.type == 'WINDOW')\n";
let r = await t.py("i = bpy.data.images.new('m', 16384, 8192); i.pixels[0:4]; r = len(i.pixels); bpy.data.images.remove(i)", 60); check("16384 x 8192 image: pixels do not end the page", r === 0 && (await t.py("r = 1")) === 1, r);
check("a normal image has its pixels", (await t.py("i = bpy.data.images.new('n', 64, 64); r = len(i.pixels)")) === 16384);
r = await t.py(CT + `from bpy_extras.view3d_utils import location_3d_to_region_2d as P
from mathutils import Vector
r = []
with bpy.context.temp_override(window=w, area=a, region=rg):
    bpy.ops.mesh.primitive_circle_add(radius=4); c = bpy.context.object
    for co in ((0, 0, 0), (-2.6, -1.2, 0), (4, 0, 0)):
        bpy.ops.object.select_all(action='DESELECT'); p = P(rg, a.spaces[0].region_3d, Vector(co)); bpy.ops.view3d.select(location=(int(p.x), int(p.y)), deselect_all=True); r.append([o.name for o in bpy.context.selected_objects])`, 30);
check("Mesh > Circle: cube in it, empty space, its line", JSON.stringify(r) === '[["Cube"],[],["Circle"]]', r);
r = await t.py("try: r = str(bpy.ops.sound.mixdown(filepath='/tmp/o.wav'))\nexcept Exception as e: r = 'ERR ' + str(e)"); check("Render Audio says that there is no sound", /sound support/.test(r || ""), r);
r = await t.py(CT + `i = bpy.data.images.new('f', 64, 64); i.filepath_raw = '/tmp/f.png'; i.file_format = 'PNG'; i.save(); c = bpy.data.movieclips.load('/tmp/f.png'); a.type = 'CLIP_EDITOR'; a.spaces[0].clip = c; r = []
for op in (bpy.ops.clip.detect_features, bpy.ops.clip.track_markers):
    with bpy.context.temp_override(window=w, area=a, region=next(x for x in a.regions if x.type == 'WINDOW')):
        try: r.append(str(op()))
        except Exception as e: r.append('ERR ' + str(e)[:120])
a.type = 'VIEW_3D'`, 30); check("motion tracking says that it is missing", Array.isArray(r) && /without motion tracking/.test(r[0]), r);
await t.py("p = bpy.context.preferences; p.view.render_display_type = 'NONE'; p.filepaths.file_preview_type = 'NONE'; bpy.ops.wm.save_userpref(); bpy.ops.wm.read_userpref(); r = 1"); await wait(1500);
r = await t.py("p = bpy.context.preferences; r = [p.view.render_display_type, p.filepaths.file_preview_type]"); check("Render In and File Preview are kept", JSON.stringify(r) === '["NONE","NONE"]', r);
await t.py("p = bpy.context.preferences; p.view.render_display_type = 'SCREEN'; p.filepaths.file_preview_type = 'AUTO'; bpy.ops.wm.save_userpref(); r = 1");
/* Depth pass next to a grease pencil object: written as an image of the Depth pass by the compositor */
r = await t.py(`s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = 160, 90; s.eevee.taa_render_samples = 4; bpy.context.view_layer.use_pass_z = True; bpy.ops.object.grease_pencil_add(type='STROKE')
g = bpy.data.node_groups.new('Z', 'CompositorNodeTree'); s.compositing_node_group = g; g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); rl = g.nodes.new('CompositorNodeRLayers'); o = g.nodes.new('NodeGroupOutput'); m = g.nodes.new('ShaderNodeMath'); m.operation = 'DIVIDE'; m.inputs[1].default_value = 20; m.use_clamp = True
g.links.new(rl.outputs['Depth'], m.inputs[0]); g.links.new(m.outputs[0], o.inputs[0]); s.view_settings.view_transform = 'Raw' if 'Raw' in str(s.view_settings.bl_rna.properties['view_transform'].enum_items.keys()) else 'Standard'
s.render.filepath = '/tmp/z.png'; s.render.image_settings.file_format = 'PNG'; r = str(bpy.ops.render.render(write_still=True))`, 120); await wait(6000);
r = await t.py(`import numpy as np
i = bpy.data.images.load('/tmp/z.png'); v = np.array(i.pixels[:]).reshape(90, 160, 4)[:, :, 0]; r = [round(float(v[45, 80]), 3), round(float(v[3, 3]), 3)]`, 30); check("Depth pass survives grease pencil (cube nearer than the background)", Array.isArray(r) && r[0] < .95 && r[0] > .05 && r[1] > .95, r);
check("no Python error", !t.saw(/^Traceback/)); await finish("g16_misc");
