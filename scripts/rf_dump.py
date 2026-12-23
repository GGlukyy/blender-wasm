# Stage 6.1 real files: everything in the open file as text (RF_OUT), like a1_round_dump.py but fast on big meshes (foreach_get + md5) and
# without reading image pixels. Second part = the EVALUATED scene (modifiers, geometry nodes, hair, instances) on two frames.
import bpy, os, hashlib, time
import numpy as np
out = open(os.environ['RF_OUT'], 'w', encoding='utf8'); seen = set(); T0 = time.time()
SKIP = {'rna_type', 'bl_rna', 'session_uid', 'is_evaluated', 'original', 'users', 'tag', 'is_updated', 'is_updated_data', 'preview', 'bindcode', 'filepath_raw', 'is_dirty', 'has_data', 'is_loaded', 'pixels', 'icon_id', 'ui_tab',
        'depsgraph', 'view_layer_active', 'is_runtime_data', 'edges_extra', 'loop_triangles', 'loop_triangle_polygons', 'execution_time', 'persistent_uid', 'all_ids', 'window_managers', 'screens', 'workspaces', 'recent_searches',
        'point_caches', 'info', 'is_outdated', 'runtime_data', 'asset_library', 'warnings',
        'normal', 'normals', 'split_normals', 'vertex_normals', 'corner_normals', 'polygon_normals', 'area', 'center', 'tangent', 'bitangent', 'bitangent_sign', 'edge_keys', 'size', 'channels', 'depth', 'resolution', 'is_float', 'frame_duration'}
def sc(v):
    if isinstance(v, float): return '%.5g' % (v if abs(v) > 1e-6 else 0)
    if isinstance(v, (set, frozenset)): return str(sorted(v))
    if isinstance(v, (str, int, bool, bytes)) or v is None: return repr(v)
    try: return '(' + ','.join(sc(x) for x in v) + ')'
    except TypeError: return repr(v)
def emit(p, v): out.write(p + ' = ' + (v if len(v) < 300 else hashlib.md5(v.encode()).hexdigest() + ' len %d' % len(v)) + '\n')
def idprops(x, path):
    try:
        for k in sorted(x.keys()):
            v = x[k]; emit(path + '[' + k + ']', sc(v.to_dict()) if hasattr(v, 'to_dict') else getattr(v, 'name_full', None) or sc(v.to_list() if hasattr(v, 'to_list') else v))
    except Exception: pass
NPT = {'FLOAT': np.float32, 'INT': np.int32, 'BOOLEAN': bool}
def big(c, n, path):
    for q in c[0].bl_rna.properties:
        i = q.identifier
        if i in SKIP or q.type in ('POINTER', 'COLLECTION'): continue
        try:
            if q.type in NPT:
                a = np.zeros(n * max(1, q.array_length), NPT[q.type]); c.foreach_get(i, a); emit(path + '[*].' + i, hashlib.md5(a.tobytes()).hexdigest() + ' n%d sum %.4g' % (len(a), float(np.abs(np.where(np.abs(a) < 1e-30, 0, a).astype(np.float64)).sum())))
            elif n < 20000: emit(path + '[*].' + i, ' '.join(sc(getattr(y, i)) for y in c))
        except Exception: pass
SMALL = (bpy.types.ID, bpy.types.Node, bpy.types.NodeLink, bpy.types.PoseBone, bpy.types.Bone, bpy.types.FCurve)
def walk(x, path, depth=0):
    key = (x.as_pointer(), x.bl_rna.identifier)
    if key in seen or depth > 7: return
    seen.add(key)
    if depth == 0 or isinstance(x, (bpy.types.Bone, bpy.types.PoseBone)): idprops(x, path)
    for p in x.bl_rna.properties:
        n = p.identifier
        if n in SKIP: continue
        try: v = getattr(x, n)
        except Exception: emit(path + '.' + n, 'EXC'); continue
        if p.type == 'POINTER':
            if v is None: emit(path + '.' + n, 'None')
            elif isinstance(v, bpy.types.ID) and not getattr(v, 'is_embedded_data', False): emit(path + '.' + n, v.bl_rna.identifier + ':' + v.name_full)
            else: walk(v, path + '.' + n, depth + 1)
        elif p.type == 'COLLECTION':
            try: m = len(v)
            except Exception: continue
            emit(path + '.' + n + '#', str(m))
            if m > 60 and v[0] is not None and not isinstance(v[0], SMALL): big(v, m, path + '.' + n); continue
            for i, y in enumerate(v):
                if y is None: continue
                if isinstance(y, bpy.types.ID): emit(path + '.%s[%d]' % (n, i), y.name_full)
                else: walk(y, path + '.%s[%d]' % (n, i), depth + 1)
        else: emit(path + '.' + n, sc(v))
emit('VERSION', str(tuple(bpy.data.version)))
for c in sorted(p.identifier for p in bpy.data.bl_rna.properties if p.type == 'COLLECTION'):
    if c in SKIP: continue
    for x in sorted(getattr(bpy.data, c), key=lambda i: i.name_full): walk(x, c + '[' + x.name_full + ']')
for im in sorted(bpy.data.images, key=lambda i: i.name_full):
    if im.source != 'VIEWER': emit('IMAGE ' + im.name_full, '%s %s' % (tuple(im.size), [p.packed_file.size for p in im.packed_files if p.packed_file]))
print('RF_DATA %.1f s' % (time.time() - T0), flush=True)
def bb(co): return '-' if not len(co) else str([round(float(v), 2) + 0.0 for v in (*co.min(0), *co.max(0))])
def geo(g):
    r = []
    if g.mesh:
        a = np.zeros(len(g.mesh.vertices) * 3, np.float32); g.mesh.vertices.foreach_get('co', a)
        r.append('mesh v%d e%d f%d mat%d %s' % (len(g.mesh.vertices), len(g.mesh.edges), len(g.mesh.polygons), len(g.mesh.materials), bb(a.reshape(-1, 3))))
    for k, at in (('curves', 'position'), ('pointcloud', 'co')):
        c = getattr(g, k)
        if c: a = np.zeros(len(c.points) * 3, np.float32); c.points.foreach_get(at, a); r.append('%s %s p%d %s' % (k, len(c.curves) if k == 'curves' else '', len(c.points), bb(a.reshape(-1, 3))))
    if g.volume: r.append('volume')
    if g.grease_pencil: r.append('gp %s' % [(l.name, len(l.frames)) for l in g.grease_pencil.layers])
    return ' + '.join(r) or 'empty'
s = bpy.context.scene; f0 = s.frame_current
for f in ([f0, f0 + 7] if os.environ.get('RF_EVAL', '1') == '1' else []):
    t = time.time()
    try:
        if f != f0: s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for o in sorted(bpy.context.view_layer.objects, key=lambda o: o.name_full):
            e = o.evaluated_get(dg); m = '%s vis%d %s' % (o.type, o.visible_get(), [round(v, 3) + 0.0 for r in e.matrix_world for v in r][:12])
            if o.type in ('MESH', 'CURVE', 'CURVES', 'POINTCLOUD', 'GREASEPENCIL', 'FONT', 'SURFACE', 'META') and o.visible_get():
                try: m += ' ' + geo(e.evaluated_geometry())
                except Exception as x: m += ' GEOEXC ' + str(x)[:80]
            if e.type == 'MESH' and e.particle_systems: m += ' particles %s' % [(len(p.particles), len(p.child_particles)) for p in e.particle_systems]
            if o.type == 'ARMATURE': m += ' pose ' + hashlib.md5(str([[round(v, 2) + 0.0 for r in b.matrix for v in r] for b in e.pose.bones]).encode()).hexdigest()
            out.write('EVAL@%d %s = %s\n' % (f - f0, o.name_full, m))
        n = {}
        for i in dg.object_instances:
            if i.is_instance: k = i.object.original.name_full + ':' + i.object.type; n[k] = n.get(k, 0) + 1
        out.write('INST@%d = %d %s\n' % (f - f0, sum(n.values()), sorted(n.items())[:400]))
    except Exception as x: out.write('EVALEXC@%d %s\n' % (f - f0, x))
    print('RF_EVAL %.1f s' % (time.time() - t), flush=True)
if s.frame_current != f0: s.frame_set(f0)
out.close(); print('RF_DUMPED', bpy.data.filepath, flush=True)
