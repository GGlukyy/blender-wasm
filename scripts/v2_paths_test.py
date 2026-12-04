# Lov chyb (4. 12.): External Data — make_paths_relative/absolute, find_missing_files, report_missing_files, pack_all/unpack_all,
# relativní cesta po uložení a znovuotevření .blend vs desktop 5.3.0 (web má jiný souborový systém). DESK=1 cesty na C:.
import bpy, sys, os, shutil
def out(*a): print(*a); sys.stdout.flush()
DESK = os.environ.get('DESK') == '1'
R = 'C:/Users/lukil/p2win/out/v2paths' if DESK else '/tmp/v2paths'
def norm(p): return p.replace('\\', '/').replace(R, '<R>')
def go():
    res = {}
    shutil.rmtree(R, ignore_errors=True); os.makedirs(R + '/tex'); os.makedirs(R + '/moved')
    img = bpy.data.images.new('A', 8, 8); img.pixels = [0.2, 0.4, 0.6, 1.0] * 64
    img.filepath_raw = R + '/tex/a.png'; img.file_format = 'PNG'; img.save()
    img2 = bpy.data.images.load(R + '/tex/a.png'); img2.name = 'L'; img2.use_fake_user = True
    bpy.ops.wm.save_as_mainfile(filepath=R + '/scene.blend')
    bpy.ops.file.make_paths_relative(); res['rel'] = norm(bpy.data.images['L'].filepath)
    bpy.ops.file.make_paths_absolute(); res['abs'] = norm(bpy.data.images['L'].filepath)
    bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()
    bpy.ops.wm.open_mainfile(filepath=R + '/scene.blend'); i = bpy.data.images['L']
    res['reopen_rel'] = (norm(i.filepath), round(sum(i.pixels[:][0::4]), 2), i.has_data)
    shutil.move(R + '/tex/a.png', R + '/moved/a.png'); i.reload()
    res['missing_has_data'] = bpy.data.images['L'].has_data
    bpy.ops.file.find_missing_files(directory=R + '/moved/')
    i = bpy.data.images['L']; i.reload(); res['found'] = (norm(bpy.path.abspath(i.filepath)), i.has_data, round(sum(i.pixels[:][1::4]), 2))
    bpy.ops.file.pack_all(); res['packed'] = [bool(im.packed_file) for im in bpy.data.images if im.name == 'L']
    shutil.rmtree(R + '/moved'); bpy.ops.file.unpack_all(method='WRITE_LOCAL')
    i = bpy.data.images['L']; res['unpacked'] = (norm(i.filepath), os.path.exists(bpy.path.abspath(i.filepath)), bool(i.packed_file))
    for k in sorted(res): out('OPS v2paths', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
