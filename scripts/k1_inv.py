# K1 inventory: dump what this Blender has (desktop 5.3.0 / web PC / web lean) as one JSON.
# Desktop: blender -b --factory-startup --python k1_inv.py -- out.json ; web: --python-expr (prints K1INV chunks).
import bpy, sys, json

def enum_items(struct, prop):
    try:
        return sorted(i.identifier for i in getattr(bpy.types, struct).bl_rna.properties[prop].enum_items)
    except Exception as e:
        return ['ERR ' + str(e)]

def subclasses(base):
    out = set()
    for name in dir(bpy.types):
        c = getattr(bpy.types, name, None)
        try:
            if isinstance(c, type) and issubclass(c, base) and c is not base:
                out.add(name)
        except Exception:
            pass
    return sorted(out)

d = {}
bo = bpy.app.build_options
d['build_options'] = {k: bool(getattr(bo, k)) for k in dir(bo) if not k.startswith('_') and isinstance(getattr(bo, k), bool)}
libs = {}
for k in ('ocio', 'oiio', 'opensubdiv', 'openvdb', 'usd', 'alembic', 'ffmpeg', 'sdl', 'materialx'):
    m = getattr(bpy.app, k, None)
    if m is None:
        libs[k] = None
        continue
    libs[k] = {a: str(getattr(m, a)) for a in ('supported', 'version_string', 'available') if hasattr(m, a)}
d['libs'] = libs
ops = []
for mod in dir(bpy.ops):
    if mod.startswith('_'):
        continue
    for op in dir(getattr(bpy.ops, mod)):
        if not op.startswith('_'):
            ops.append(mod + '.' + op)
d['ops'] = sorted(ops)
for base in ('ShaderNode', 'GeometryNode', 'CompositorNode', 'TextureNode', 'FunctionNode'):
    d['nodes_' + base] = subclasses(getattr(bpy.types, base))
d['modifiers'] = enum_items('Modifier', 'type')
d['gp_modifiers'] = enum_items('GreasePencilModifier', 'type') if hasattr(bpy.types, 'GreasePencilModifier') else []
d['constraints'] = enum_items('Constraint', 'type')
d['object_types'] = enum_items('Object', 'type')
d['image_formats'] = enum_items('ImageFormatSettings', 'file_format')
d['ffmpeg_formats'] = enum_items('FFmpegSettings', 'format')
d['ffmpeg_codecs'] = enum_items('FFmpegSettings', 'codec')
d['render_engines'] = sorted(set(getattr(c, 'bl_idname', c.__name__) for c in bpy.types.RenderEngine.__subclasses__()) | {'BLENDER_EEVEE', 'BLENDER_WORKBENCH'})
d['effects'] = enum_items('ShaderFx', 'type')
d['sequence_types'] = enum_items('Strip', 'type') if hasattr(bpy.types, 'Strip') else enum_items('Sequence', 'type')
try:
    import addon_utils
    d['addons'] = sorted(m.__name__ for m in addon_utils.modules())
except Exception as e:
    d['addons'] = ['ERR ' + str(e)]
d['version'] = bpy.app.version_string

s = json.dumps(d, sort_keys=True)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if argv:
    open(argv[0], 'w').write(s)
    print('K1INV written', argv[0], len(s))
else:
    n = 8000
    parts = [s[i:i + n] for i in range(0, len(s), n)]
    for i, p in enumerate(parts):
        print('K1INV %d/%d %s' % (i, len(parts), p))
    sys.stdout.flush()
