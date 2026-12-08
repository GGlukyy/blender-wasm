# Lov chyb (8. 12.): object ops (join/separate/origin/parent/links/transforms apply/convert/duplicates/vgroups/material slots/data transfer/shape keys) = desktop 5.3.0.
import bpy, sys, math
def out(*a): print(*a); sys.stdout.flush()
def r3(v): return tuple(round(x, 3) + 0.0 for x in v)
def wipe():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for d in list(bpy.data.meshes): bpy.data.meshes.remove(d)
sc = bpy.context.scene
def stat(o, uv=False, nor=False):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    vs = [v.co for v in me.vertices]; n = len(vs)
    r = [n, len(me.polygons)]
    if n:
        r += [r3(tuple(sum(v[i] for v in vs) / n for i in range(3))), r3(tuple(max(v[i] for v in vs) for i in range(3)))]
    if uv and me.uv_layers.active:
        u = [l.uv for l in me.uv_layers.active.data]; r.append(r3((sum(x[0] for x in u) / len(u), sum(x[1] for x in u) / len(u))))
    if nor:
        cn = me.corner_normals; r.append(r3(tuple(sum(c.vector[i] for c in cn) / len(cn) for i in range(3))))
    e.to_mesh_clear(); return r
def grid(n=10, **k):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=2, **k); return bpy.context.object
def case(name, fn):
    try: wipe(); sc.frame_set(1); out('OPS v2ops8', name, fn())
    except Exception as e: out('OPS v2ops8', name, 'ERR', type(e).__name__, str(e)[:60])

def sig(o):
    me = o.data; return [len(me.vertices), len(me.polygons), r3(tuple(o.location)), r3(tuple(o.scale)), r3(tuple(o.rotation_euler)), round(sum(v.co.x + 2 * v.co.y + 3 * v.co.z for v in me.vertices), 3) + 0.0]
def cube(loc=(0, 0, 0)): bpy.ops.mesh.primitive_cube_add(location=loc); return bpy.context.object
def sel(*os):
    bpy.ops.object.select_all(action='DESELECT')
    for o in os: o.select_set(True)
    bpy.context.view_layer.objects.active = os[-1]
def o_join(): a = cube(); b = cube((3, 0, 0)); sel(a, b); bpy.ops.object.join(); return sig(bpy.context.object)
def o_sep():
    a = cube(); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.subdivide(); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for p in a.data.polygons[:5]: p.select = True
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT'); return sorted([len(o.data.polygons) for o in bpy.data.objects])
def o_sep_mat():
    a = cube(); a.data.materials.append(bpy.data.materials.new('A')); a.data.materials.append(bpy.data.materials.new('B'))
    for i, p in enumerate(a.data.polygons): p.material_index = i % 2
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT'); return sorted([len(o.data.polygons) for o in bpy.data.objects])
def o_sep_loose():
    a = cube(); b = cube((4, 0, 0)); sel(a, b); bpy.ops.object.join(); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT'); return len(bpy.data.objects)
def o_origin():
    o = cube((2, 3, 4)); o.scale = (2, 1, 1); res = []
    for t in ('ORIGIN_GEOMETRY', 'ORIGIN_CURSOR', 'ORIGIN_CENTER_OF_VOLUME'):
        bpy.ops.object.origin_set(type=t, center='MEDIAN'); res.append(sig(o))
    return res
def o_apply():
    o = cube((1, 2, 3)); o.scale = (2, 1, 3); o.rotation_euler = (0.3, 0.1, 0.2); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); return sig(o)
def o_apply_prop():
    o = cube(); o.scale = (2, 2, 2); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True, properties=True); return sig(o)
def o_parent():
    a = cube(); b = cube((3, 0, 0)); b.rotation_euler.z = 0.5; sel(b, a); bpy.ops.object.parent_set(type='OBJECT', keep_transform=True); a.location.x = 5; bpy.context.view_layer.update()
    r = [r3(tuple(b.matrix_world.translation))]; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); return r + [r3(tuple(b.matrix_world.translation)), b.parent is None]
def o_parent_inv():
    a = cube(); b = cube((3, 0, 0)); sel(b, a); bpy.ops.object.parent_set(type='OBJECT', keep_transform=False); a.location.x = 5; bpy.context.view_layer.update(); r = r3(tuple(b.matrix_world.translation)); bpy.ops.object.parent_no_inverse_set(); bpy.context.view_layer.update(); return [r, r3(tuple(b.matrix_world.translation))]
def o_dup():
    a = cube(); sel(a); bpy.ops.object.duplicate(linked=False); b = bpy.context.object; sel(a); bpy.ops.object.duplicate(linked=True); c = bpy.context.object
    return [b.data is a.data, c.data is a.data, len(bpy.data.meshes), a.data.users]
def o_makesingle():
    a = cube(); sel(a); bpy.ops.object.duplicate(linked=True); b = bpy.context.object; bpy.ops.object.make_single_user(object=True, obdata=True); return [b.data is a.data, len(bpy.data.meshes)]
def o_links():
    a = cube(); a.data.materials.append(bpy.data.materials.new('M')); b = cube((3, 0, 0)); sel(b, a); bpy.ops.object.make_links_data(type='MATERIAL'); return [len(b.data.materials), b.data.materials[0].name if b.data.materials else '']
def o_modcopy():
    a = cube(); a.modifiers.new('S', 'SUBSURF').levels = 2; a.modifiers.new('B', 'BEVEL'); b = cube((3, 0, 0)); sel(b, a); bpy.ops.object.make_links_data(type='MODIFIERS'); return [m.type for m in b.modifiers]
def o_modstack():
    a = cube(); m1 = a.modifiers.new('S', 'SUBSURF'); m2 = a.modifiers.new('M', 'MIRROR'); m3 = a.modifiers.new('W', 'WIREFRAME'); bpy.ops.object.modifier_move_to_index(modifier='W', index=0); bpy.ops.object.modifier_copy(modifier='S')
    names = [m.name for m in a.modifiers]; bpy.ops.object.modifier_remove(modifier='M'); return names + [m.type for m in a.modifiers]
def o_modapply_all():
    a = cube(); a.modifiers.new('S', 'SUBSURF').levels = 1; a.modifiers.new('B', 'BEVEL').width = 0.1
    bpy.ops.object.convert(target='MESH'); return sig(a)
def o_vg():
    a = cube(); vg = a.vertex_groups.new(name='g'); vg.add([0, 1, 2], 0.7, 'REPLACE'); bpy.ops.object.vertex_group_normalize() if False else None
    bpy.ops.object.vertex_group_copy(); bpy.ops.object.vertex_group_invert(); a.vertex_groups.active_index = 0; return [len(a.vertex_groups), [round(a.vertex_groups[1].weight(i), 3) if i in (0, 1, 2) else None for i in range(4)] ]
def o_matslot():
    a = cube(); [a.data.materials.append(bpy.data.materials.new(n)) for n in 'ABC']; a.active_material_index = 2; bpy.ops.object.material_slot_move(direction='UP'); r = [m.name for m in a.data.materials]; bpy.ops.object.material_slot_remove(); return r + [m.name for m in a.data.materials]
def o_shapekey():
    a = cube(); bpy.ops.object.shape_key_add(from_mix=False); bpy.ops.object.shape_key_add(from_mix=False); k = a.data.shape_keys.key_blocks; [setattr(k[1].data[i], 'co', k[1].data[i].co * 2) for i in range(8)]; k[1].value = 0.5
    bpy.ops.object.shape_key_mirror() if False else None; bpy.ops.object.shape_key_move(type='UP'); dg = bpy.context.evaluated_depsgraph_get(); me = a.evaluated_get(dg).to_mesh(); return [[k.name for k in a.data.shape_keys.key_blocks], r3(tuple(max(v.co[i] for v in me.vertices) for i in range(3)))]
def o_datatransfer():
    a = cube(); b = cube((0, 0, 0)); b.scale = (1.01, 1.01, 1.01); vg = a.vertex_groups.new(name='g'); vg.add([0, 1, 2, 3], 1.0, 'REPLACE'); sel(b, a)
    bpy.ops.object.data_transfer(data_type='VGROUP_WEIGHTS', use_object_transform=True, vert_mapping='NEAREST', layers_select_src='ALL', layers_select_dst='NAME'); return [[g.name for g in b.vertex_groups]]
def o_convert():
    bpy.ops.object.text_add(); t = bpy.context.object; t.data.body = 'Ab'; bpy.ops.object.convert(target='MESH'); return [bpy.context.object.type, len(bpy.context.object.data.vertices) > 0]
def o_empty_inst():
    a = cube(); bpy.ops.object.collection_add() if False else None; c = bpy.data.collections.new('C'); sc.collection.children.link(c); c.objects.link(a); bpy.ops.object.collection_instance_add(collection='C', location=(3, 0, 0)); i = bpy.context.object; return [i.type, i.instance_type, i.instance_collection.name]
def o_align():
    a = cube((1, 2, 3)); b = cube((5, 0, 0)); sel(a, b); bpy.ops.object.align(align_mode='OPT_1', relative_to='OPT_4', align_axis={'X'}); return [r3(tuple(a.location)), r3(tuple(b.location))]
def o_snap():
    a = cube((1.4, 2.6, 3.2)); sel(a); bpy.ops.view3d.snap_selected_to_grid() if False else None; bpy.ops.object.location_clear(clear_delta=False); return sig(a)
def o_rot_scale_clear():
    a = cube(); a.rotation_euler = (1, 2, 3); a.scale = (2, 3, 4); sel(a); bpy.ops.object.rotation_clear(); bpy.ops.object.scale_clear(); return sig(a)
def o_shade():
    a = cube(); bpy.ops.object.shade_smooth(); s = [p.use_smooth for p in a.data.polygons].count(True); bpy.ops.object.shade_flat(); bpy.ops.object.shade_auto_smooth(angle=0.5) if hasattr(bpy.ops.object, 'shade_auto_smooth') else None
    return [s, [p.use_smooth for p in a.data.polygons].count(True), len(bpy.data.node_groups)]
def o_subd_set():
    a = cube(); bpy.ops.object.subdivision_set(level=2, relative=False); return [m.type for m in a.modifiers] + [a.modifiers[0].levels]
def o_quadremesh():
    a = cube(); bpy.ops.object.modifier_add(type='SUBSURF'); bpy.ops.object.modifier_apply(modifier='Subdivision'); bpy.ops.object.voxel_remesh() if False else None
    a.data.remesh_voxel_size = 0.2; bpy.ops.object.voxel_remesh(); return [len(a.data.vertices) > 100, len(a.data.polygons) > 100]
CASES = [(k, v) for k, v in list(globals().items()) if callable(v) and k.startswith('o_')]
for n, f in CASES: case(n, f)
out('OPS_DONE')
