# A1 matrix: every RNA property of every ID in the file as text (A1_OUT). Same file before and after the web = same text.
import bpy, os, hashlib
out = open(os.environ['A1_OUT'], 'w', encoding='utf8'); seen = set()
SKIP = {'rna_type', 'bl_rna', 'session_uid', 'is_evaluated', 'original', 'users', 'tag', 'is_updated', 'is_updated_data', 'preview', 'bindcode',
        'filepath_raw', 'is_dirty', 'has_data', 'is_loaded', 'pixels', 'icon_id', 'ui_tab', 'depsgraph', 'view_layer_active', 'is_runtime_data', 'edges_extra', 'loop_triangles', 'loop_triangle_polygons', 'execution_time', 'persistent_uid',
        'all_ids', 'window_managers', 'screens', 'workspaces', 'recent_searches', 'point_caches', 'info', 'is_outdated', 'runtime_data', 'asset_library', 'warnings'}
if os.environ.get('A1_NOEVAL'): SKIP |= {'is_external', 'rest_shape_key', 'input_whitepoint', 'output_whitepoint', 'color_srgb'} # random data (savefuzz): the first two crash desktop, white points are uninitialized memory, last: computed, last bit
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
            if not hasattr(v, 'to_dict'):
                try: emit(path + '[' + k + '].ui', str(sorted((a, sc(b)) for a, b in x.id_properties_ui(k).as_dict().items())))
                except Exception: pass
    except Exception: pass
def walk(x, path, depth=0):
    key = (x.as_pointer(), x.bl_rna.identifier)
    if key in seen or depth > 7: return
    seen.add(key)
    if depth == 0 or isinstance(x, (bpy.types.Bone, bpy.types.PoseBone)): idprops(x, path)
    for p in x.bl_rna.properties:
        n = p.identifier
        if n in SKIP: continue
        try: v = getattr(x, n)
        except Exception as e: emit(path + '.' + n, 'EXC'); continue
        if p.type == 'POINTER':
            if v is None: emit(path + '.' + n, 'None')
            elif isinstance(v, bpy.types.ID) and not getattr(v, 'is_embedded_data', False): emit(path + '.' + n, v.bl_rna.identifier + ':' + v.name_full)
            else: walk(v, path + '.' + n, depth + 1)
        elif p.type == 'COLLECTION':
            try: it = list(v)
            except Exception: continue
            emit(path + '.' + n + '#', str(len(it)))
            if len(it) > 60 and it and not isinstance(it[0], bpy.types.ID):
                for q in it[0].bl_rna.properties:
                    if q.identifier in SKIP or q.type in ('POINTER', 'COLLECTION'): continue
                    try: emit(path + '.' + n + '[*].' + q.identifier, ' '.join(sc(getattr(y, q.identifier)) for y in it))
                    except Exception: pass
                continue
            for i, y in enumerate(it):
                if y is None: continue
                if isinstance(y, bpy.types.ID): emit(path + '.%s[%d]' % (n, i), y.name_full)
                else: walk(y, path + '.%s[%d]' % (n, i), depth + 1)
        else: emit(path + '.' + n, sc(v))
for c in sorted(p.identifier for p in bpy.data.bl_rna.properties if p.type == 'COLLECTION'):
    if c in SKIP: continue
    for x in sorted(getattr(bpy.data, c), key=lambda i: i.name_full): walk(x, c + '[' + x.name_full + ']')
for im in sorted(bpy.data.images, key=lambda i: i.name_full):
    if im.source == 'VIEWER': continue
    px = [round(v, 3) for v in list(im.pixels)[:64]]; emit('PIXELS ' + im.name_full, '%s %s %s' % (tuple(im.size), im.packed_file is not None, px))
# simulation results from the caches on disk
s = bpy.data.scenes.get('Main') or bpy.context.scene
if s != bpy.context.scene and bpy.context.window: bpy.context.window.scene = s
for f in (1, 5, 10) if not os.environ.get('A1_NOEVAL') else ():
    s.frame_set(f)
    for o in ('SimCube', 'Cloth', 'Layers'):
        o = s.objects.get(o)
        if o: e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); emit('EVAL %s@%d' % (o.name, f), str([[round(c, 4) for c in e.matrix_world @ v.co] for v in list(e.data.vertices)[::7]]))
emit('SCENE', str([(o.name, [round(v, 4) for r in o.matrix_world for v in r]) for o in sorted(s.objects, key=lambda o: o.name)]))
out.close(); print('A1_DUMPED', bpy.data.filepath)
