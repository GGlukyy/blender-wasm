# Lov chyb (4. 12.): operátory atributů vs desktop 5.3.0: geometry.attribute_add/convert, color_attribute_add/convert/duplicate,
# mesh.uv_texture_add/remove, attribute data hodnoty po konverzi domény.
import bpy, sys
def out(*a): print(*a); sys.stdout.flush()
C = bpy.context
def go():
    res = {}
    try:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2); o = C.object; m = o.data
        bpy.ops.geometry.attribute_add(name='F', domain='POINT', data_type='FLOAT')
        for i, d in enumerate(m.attributes['F'].data): d.value = (i % 7) * 0.5
        m.attributes.active = m.attributes['F']
        bpy.ops.geometry.attribute_convert(mode='GENERIC', domain='FACE', data_type='FLOAT')
        a = m.attributes['F']; res['convert_face'] = (a.domain, len(a.data), round(sum(d.value for d in a.data), 3))
        bpy.ops.geometry.color_attribute_add(name='Col', domain='CORNER', data_type='BYTE_COLOR', color=(0.2, 0.4, 0.6, 1))
        m.color_attributes.active_color = m.color_attributes['Col']
        bpy.ops.geometry.color_attribute_convert(domain='POINT', data_type='FLOAT_COLOR')
        c = m.color_attributes['Col']; res['color_convert'] = (c.domain, c.data_type, round(sum(d.color[2] for d in c.data), 2))
        bpy.ops.geometry.color_attribute_duplicate(); res['color_dup'] = sorted(x.name for x in m.color_attributes)
        bpy.ops.mesh.uv_texture_add(); bpy.ops.mesh.uv_texture_add(); n = len(m.uv_layers); bpy.ops.mesh.uv_texture_remove(); res['uv'] = (n, len(m.uv_layers))
        res['attrs'] = sorted((x.name, x.domain, x.data_type) for x in m.attributes if not x.name.startswith('.'))
    except Exception as e: res['err'] = 'ERR ' + str(e)[-120:].replace('\n', ' ')
    for k in sorted(res): out('OPS v2attr', k, res[k])
    out('OPS_DONE')
if bpy.app.background: go()
else: bpy.app.timers.register(lambda: (go(), None)[1], first_interval=2.0)
