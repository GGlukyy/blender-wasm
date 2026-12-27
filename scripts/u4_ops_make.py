# Test files for u4_ops_test.mjs: mkdir /tmp/u4f; ~/ref/blender-linux/run.sh scripts/u4_ops_make.py; cp /tmp/u4f/* scripts/testdata/u4/
import bpy, os, struct, wave, zipfile
d='/tmp/u4f/'; O=bpy.ops
O.wm.read_factory_settings(use_empty=False)
def only(n): 
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(); bpy.ops.mesh.primitive_monkey_add(); bpy.context.object.name=n; bpy.context.object.data.name=n
for i in (1,2):
    only('U4_obj%d'%i); O.wm.obj_export(filepath=d+'U4_obj%d.obj'%i)
    only('U4_fbx%d'%i); O.export_scene.fbx(filepath=d+'U4_fbx%d.fbx'%i)
    only('U4_glb%d'%i); O.export_scene.gltf(filepath=d+'U4_glb%d.glb'%i)
    only('U4_stl%d'%i); O.wm.stl_export(filepath=d+'U4_stl%d.stl'%i)
    only('U4_ply%d'%i); O.wm.ply_export(filepath=d+'U4_ply%d.ply'%i)
open(d+'U4_svg1.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><path d="M0 0 L10 0 L10 10 Z" fill="#f00"/></svg>')
w=wave.open(d+'U4_snd1.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b'\0\0'*8000); w.close()
open(d+'U4_txt1.py','w').write('print(1)\n')
for i in (1,2):
    im=bpy.data.images.new('x',8,8); im.filepath_raw=d+'U4_img%d.png'%i; im.file_format='PNG'; im.save()
im=bpy.data.images.new('h',8,4,float_buffer=True); im.filepath_raw=d+'U4_hdr1.hdr'; im.file_format='HDR'; im.save()
open(d+'u4addon.py','w').write('bl_info={"name":"U4 Addon","blender":(4,0,0),"category":"Object"}\ndef register(): print("U4ADDON on")\ndef unregister(): pass\n')
zipfile.ZipFile(d+'U4_add1.zip','w').write(d+'u4addon.py','u4addon/__init__.py')
import shutil; f=[p for p in __import__('glob').glob(os.path.join(os.path.dirname(bpy.app.binary_path),'*/datafiles/fonts/*.ttf'))+__import__('glob').glob(os.path.join(os.path.dirname(bpy.app.binary_path),'*/datafiles/fonts/*.woff2')) if os.path.getsize(p)<900000]; print(f[:3]); shutil.copy(f[0], d+'U4_fnt1'+os.path.splitext(f[0])[1])
import openvdb as v; g=v.FloatGrid(); g.name='density'; g.fill((0,0,0),(4,4,4),1.0); v.write(d+'U4_vdb1.vdb', grids=[g])
for n,col,fmt in (('diff_1k.jpg',(.8,.3,.2,1),'JPEG'),('rough_1k.png',(.5,.5,.5,1),'PNG'),('nor_gl_1k.exr',(.5,.5,1,1),'OPEN_EXR')): # texture set with mixed formats
    im=bpy.data.images.new(n,8,8,float_buffer=n[-1]=='r'); im.pixels[:]=list(col)*64; im.filepath_raw=d+'U4_brick_'+n; im.file_format=fmt; im.save()
