# Damaged mesh / font / sound / volume files: OBJ, PLY, STL, SVG, FBX, glTF, BVH, USD-less build. Good files made here (pure Python or Blender's exporters), then cut / changed at random.
# Import, print result and evaluated counts. Nothing may crash the page; good files = desktop (scripts/filefuzz_win.sh). '@N@' = damaged copies per file, '@ONLY@' = names.
import bpy, os, random, tempfile, time, hashlib, struct, math, wave, json, base64
def out(*a): print('OPS', *a, flush=True)
N = int('@N@'.replace('@N@', '25')); ONLY = '@ONLY@'.split(); D = tempfile.mkdtemp(); F = {}; O = bpy.ops
def clean():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for c in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.armatures, bpy.data.actions, bpy.data.images, bpy.data.cameras, bpy.data.lights, bpy.data.grease_pencils, bpy.data.pointclouds, bpy.data.collections):
        for x in list(c): c.remove(x)
def rd(p): return open(p, 'rb').read()
clean(); O.mesh.primitive_monkey_add(); o = bpy.context.object; m = bpy.data.materials.new('M'); m.diffuse_color = (1, 0, 0, 1); o.data.materials.append(m); O.mesh.primitive_cube_add(location=(3, 0, 0)); o.keyframe_insert('location', frame=1); o.location.z = 2; o.keyframe_insert('location', frame=9)
P = lambda n: os.path.join(D, n)
O.wm.obj_export(filepath=P('a.obj')); O.wm.ply_export(filepath=P('a.ply'), ascii_format=False); O.wm.ply_export(filepath=P('ascii.ply'), ascii_format=True); O.wm.stl_export(filepath=P('a.stl')); O.wm.stl_export(filepath=P('ascii.stl'), ascii_format=True)
O.export_scene.fbx(filepath=P('a.fbx'), bake_anim=True); O.export_scene.gltf(filepath=P('a.glb')); O.export_scene.gltf(filepath=P('a.gltf'), export_format='GLTF_SEPARATE')
O.object.armature_add(); O.object.mode_set(mode='EDIT'); O.armature.extrude_move(TRANSFORM_OT_translate={'value': (0, 0, 1)}); O.object.mode_set(mode='POSE'); b = bpy.context.object.pose.bones[1]; b.rotation_mode = 'XYZ'; b.keyframe_insert('rotation_euler', frame=1); b.rotation_euler.x = 1; b.keyframe_insert('rotation_euler', frame=5); O.object.mode_set(mode='OBJECT'); O.export_anim.bvh(filepath=P('a.bvh'), frame_end=5)
open(P('a.svg'), 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="90" height="90" viewBox="0 0 90 90"><g transform="rotate(10) scale(2,1)"><path d="M10 10 C 20 20, 40 20, 50 10 A 5 9 0 0 1 60 20 Q 3 4 5 6 T 7 8 Z" fill="#f00" stroke="blue" stroke-width="2"/></g><rect x="5" y="5" width="20" height="9" rx="3"/><circle cx="40" cy="50" r="9"/><polygon points="1,2 30,4 5,60"/></svg>')
w = wave.open(P('a.wav'), 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(22050); w.writeframes(b''.join(struct.pack('<hh', int(9000 * math.sin(i / 9)), int(5000 * math.sin(i / 5))) for i in range(9000))); w.close()
F = {n: rd(P(n)) for n in ('a.obj', 'a.ply', 'ascii.ply', 'a.stl', 'ascii.stl', 'a.fbx', 'a.glb', 'a.gltf', 'a.bvh', 'a.svg')} # no sound in the web build: a.wav left out
bf = bpy.data.fonts.load('<builtin>') if hasattr(bpy.data, 'fonts') else None; fp = os.path.join(bpy.utils.system_resource('DATAFILES'), 'fonts')
for f in sorted(os.listdir(fp)) if os.path.isdir(fp) else ():
    if f.startswith(('DejaVuSansMono', 'Inter')) and len(F) < 13: F['f_' + ('w' if f.endswith('woff2') else 't') + '.' + f.split('.')[-1]] = rd(os.path.join(fp, f))
def res():
    dg = bpy.context.evaluated_depsgraph_get(); nv = nf = 0; s = 0.
    for x in bpy.data.objects:
        if x.type in ('MESH', 'CURVE', 'FONT'):
            e = x.evaluated_get(dg); me = e.to_mesh()
            if me: nv += len(me.vertices); nf += len(me.polygons); s += sum(min(abs(v.co.x) + abs(v.co.y) + abs(v.co.z), 1e6) for v in me.vertices)
            e.to_mesh_clear()
    return 'objects %d %s verts %d faces %d sum %.4g mats %d actions %d' % (len(bpy.data.objects), ''.join(sorted(x.type[0] for x in bpy.data.objects))[:20], nv, nf, s, len(bpy.data.materials), len(bpy.data.actions))
def msg(t): L = [q for q in t.replace(D, '').strip().split('\n') if 'Location:' not in q and q.strip()]; return L[-1].split("': '")[0][:90] if L else '' # the FBX library has no detailed texts in the web build
def load(n, d):
    clean(); p = P('x_' + n); open(p, 'wb').write(d); e = n.rsplit('.', 1)[1]; t0 = time.time()
    try:
        if e == 'obj': r = O.wm.obj_import(filepath=p)
        elif e == 'ply': r = O.wm.ply_import(filepath=p)
        elif e == 'stl': r = O.wm.stl_import(filepath=p)
        elif e == 'fbx': r = O.wm.fbx_import(filepath=p)
        elif e in ('glb', 'gltf'): r = O.import_scene.gltf(filepath=p)
        elif e == 'bvh': r = O.import_anim.bvh(filepath=p)
        elif e == 'svg': r = O.import_curve.svg(filepath=p)
        elif e == 'wav':
            q = bpy.data.sounds.load(p); r = '%d Hz ch %s' % (q.samplerate, q.channels); se = bpy.context.scene.sequence_editor_create()
            try: z = se.strips.new_sound('s', p, 1, 1); r += ' strip %d' % z.frame_duration; se.strips.remove(z)
            finally: bpy.data.sounds.remove(q)
        else:
            q = bpy.data.fonts.load(p); O.object.text_add(); t = bpy.context.object; t.data.body = 'Ahoj 12 čř'; t.data.font = q; r = 'font ' + q.name.split('.')[0]
        s = '%s | %s' % (''.join(sorted(r)) if isinstance(r, set) else r, res())
    except Exception as x: s = 'ERR %s | %s' % (msg(str(x)), res())
    os.remove(p); return s + (' SLOW %.0f' % (time.time() - t0) if time.time() - t0 > 8 else '')
J = []
for k in F:
    J.append((k, F[k])); R0 = random.Random(int(hashlib.md5(k.encode()).hexdigest()[:8], 16))
    for i in range(N):
        d = bytearray(F[k]); m = R0.choice(('cut', 'byte', 'byte', 'many', 'head', 'head', 'ff', 'digit'))
        if m == 'cut': d = d[:R0.randint(4, len(d) - 1)]
        elif m in ('byte', 'many'):
            for _ in range(R0.randint(1, 6) if m == 'byte' else 80): d[R0.randrange(len(d))] = R0.randrange(256)
        elif m == 'head': d[R0.randrange(4, min(len(d), 300))] = R0.choice((0, 1, 2, 127, 128, 255, 57, 45))
        elif m == 'digit':
            q = [j for j, c in enumerate(d[:4000]) if 48 <= c <= 57]
            if q: j = R0.choice(q); d[j:j + 1] = R0.choice((b'99999999', b'-1', b'4294967295', b'1e39', b'nan'))
        else: o = R0.randrange(4, len(d)); d[o:o + 4] = R0.choice((b'\xff\xff\xff\xff', b'\x7f\xff\xff\xff', b'\0\0\0\0', b'\xff\xff\xff\x7f'))[:len(d) - o]
        J.append((k.replace('.', '_%02d.' % i), bytes(d)))
if ONLY and ONLY[0][0] != '@': J = [j for j in J if j[0] in ONLY]
def tick():
    t0 = time.time()
    while J and time.time() - t0 < .4: k, d = J.pop(0); out('try', k, hashlib.md5(d).hexdigest()[:6]); out('file', k, load(k, d))
    if J: return .02
    clean(); print('OPS_DONE', flush=True)
if bpy.app.background:
    while tick(): pass
else: bpy.context.preferences.view.show_splash = False; bpy.app.timers.register(tick, first_interval=1)
