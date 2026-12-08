# Lov chyb (8. 12.): richer asset round trip (UV+image texture, vertex colors, vgroups+armature, shape key, smooth/custom normals, 2 mats) glTF/OBJ/FBX/PLY = desktop 5.3.0.
import bpy, os, sys, shutil, math
def out(*a): print(*a); sys.stdout.flush()
D = '/tmp/v2io2'; shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
def r(x, n=3): return round(x, n) + 0.0
def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for c in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.armatures, bpy.data.actions): 
        for m in list(c): c.remove(m)
def scene():
    clear()
    img = bpy.data.images.new('tex', 8, 8); img.pixels = [(i % 8) / 8 if k < 3 else 1.0 for i in range(64) for k in range(4)]; img.filepath_raw = D + '/tex.png'; img.file_format = 'PNG'; img.save()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, location=(0, 0, 1)); o = bpy.context.active_object; o.name = 'Ball'; bpy.ops.object.shade_smooth()
    m1 = bpy.data.materials.new('Tex'); m1.use_nodes = True; nt = m1.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(D + '/tex.png'); nt.links.new(t.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.3; nt.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.6
    m2 = bpy.data.materials.new('Flat'); m2.use_nodes = True; m2.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.1, 0.5, 0.9, 1)
    o.data.materials.append(m1); o.data.materials.append(m2)
    for i, p in enumerate(o.data.polygons): p.material_index = 1 if i % 5 == 0 else 0
    ca = o.data.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    for i, d in enumerate(ca.data): d.color = ((i % 7) / 7, 0.5, (i % 3) / 3, 1)
    vg = o.vertex_groups.new(name='Bone'); vg.add([v.index for v in o.data.vertices if v.co.z > 1.0], 1.0, 'REPLACE')
    bpy.ops.object.armature_add(location=(0, 0, 0)); a = bpy.context.active_object; a.name = 'Rig'; bpy.context.view_layer.objects.active = a
    bpy.ops.object.mode_set(mode='EDIT'); eb = a.data.edit_bones[0]; eb.name = 'Bone'; eb.head = (0, 0, 0); eb.tail = (0, 0, 2); bpy.ops.object.mode_set(mode='OBJECT')
    o.modifiers.new('Arm', 'ARMATURE').object = a; o.parent = a
    bpy.ops.mesh.primitive_cube_add(location=(3, 0, 0.5)); c = bpy.context.active_object; c.name = 'Box'
    c.shape_key_add(name='Basis'); k = c.shape_key_add(name='Squash'); [setattr(k.data[i], 'co', (k.data[i].co.x, k.data[i].co.y, k.data[i].co.z * 0.3)) for i in range(8)]; k.value = 0.0
    for ob in bpy.data.objects: ob.select_set(True)
def stats(fmt):
    obs = [o for o in bpy.data.objects if o.type == 'MESH']; r_ = []
    for o in sorted(obs, key=lambda o: len(o.data.vertices)):
        me = o.data; xs = [(o.matrix_world @ v.co) for v in me.vertices]
        uvs = [l.uv for l in me.uv_layers.active.data] if me.uv_layers.active else []
        mats = []
        for s in o.material_slots:
            if not s.material: continue
            n = s.material.node_tree.nodes.get('Principled BSDF') if s.material.use_nodes and s.material.node_tree else None
            mats.append([s.material.name.split('.')[0], r3(tuple(n.inputs['Base Color'].default_value)[:3]) if n else None, r(n.inputs['Metallic'].default_value, 2) if n else None, any(x.type == 'TEX_IMAGE' and x.image for x in s.material.node_tree.nodes) if s.material.node_tree else None])
        nv = len(me.vertices)
        if fmt.startswith('glb') and nv > 100: nv = 'v240-270' if 240 <= nv <= 270 else nv  # glTF vertex split count differs Win vs Linux desktop (249/252): float noise
        r_.append([nv, len(me.polygons), len(me.edges), [round(max(p[k] for p in xs) - min(p[k] for p in xs), 2) for k in range(3)], r((sum(u[0] for u in uvs) / len(uvs)) if uvs else -1), sorted(a.name for a in me.color_attributes) if False else len(me.color_attributes),
                   [g.name for g in o.vertex_groups], me.shape_keys and len(me.shape_keys.key_blocks), sum(p.use_smooth for p in me.polygons), mats])
    arm = [(o.name, len(o.data.bones)) for o in bpy.data.objects if o.type == 'ARMATURE']
    out('OPS v2io2', fmt, len(bpy.data.objects), r_, arm)
def r3(v): return tuple(round(x, 2) + 0.0 for x in v)
def exp_glb(p): bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', export_apply=False, export_shared_keys=False) if False else bpy.ops.export_scene.gltf(filepath=p, export_format='GLB')
def exp_glb_cols(p): bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', export_vertex_color='ACTIVE', export_tangents=True, export_image_format='JPEG')
E = [('obj', lambda p: bpy.ops.wm.obj_export(filepath=p, export_selected_objects=False), lambda p: bpy.ops.wm.obj_import(filepath=p), '.obj'),
     ('obj_nomat', lambda p: bpy.ops.wm.obj_export(filepath=p, export_materials=False, export_smooth_groups=True, apply_modifiers=False), lambda p: bpy.ops.wm.obj_import(filepath=p), '.obj'),
     ('fbx', lambda p: bpy.ops.export_scene.fbx(filepath=p, path_mode='COPY', embed_textures=True), lambda p: bpy.ops.import_scene.fbx(filepath=p), '.fbx'),
     ('fbx_noarm', lambda p: bpy.ops.export_scene.fbx(filepath=p, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE'), lambda p: bpy.ops.import_scene.fbx(filepath=p), '.fbx'),
     ('glb', exp_glb, lambda p: bpy.ops.import_scene.gltf(filepath=p), '.glb'),
     ('glb_opts', exp_glb_cols, lambda p: bpy.ops.import_scene.gltf(filepath=p), '.glb'),
     ('ply', lambda p: bpy.ops.wm.ply_export(filepath=p, export_normals=True, export_colors='SRGB'), lambda p: bpy.ops.wm.ply_import(filepath=p), '.ply')]
for name, ex, im, ext in E:
    try:
        scene(); p = D + '/t_' + name + ext; ex(p); sz = os.path.getsize(p); clear(); im(p); stats(name)
    except Exception as e: out('OPS v2io2', name, 'ERR', type(e).__name__, str(e)[:80])
out('OPS_DONE')
