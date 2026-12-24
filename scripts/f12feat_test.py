#VCLIB
# F12 renders shown in the Image Editor (viewcmp_win.sh f12feat, VC_LIM=1), web = desktop: Cryptomatte + passes through the compositor, transparent film, border, panorama, stereo off, DoF, volume, view layers.
def show(name):
    def g(): a = area(); a.type = 'IMAGE_EDITOR'; a.spaces[0].image = bpy.data.images.load(os.path.join(TMP, name + '.png')); a.spaces[0].display_channels = 'COLOR_ALPHA'
    return g
def scene():
    clean('SOLID'); add(M.primitive_plane_add, mat('f', (.5, .5, .5)), size=9, location=(0, 0, -1)); add(M.primitive_monkey_add, mat('A', (.8, .2, .05)), True, size=2.2, location=(-1.3, 0, 0)); add(M.primitive_cube_add, mat('B', (.1, .4, .8)), size=1.6, location=(1.4, 0, 0)); c = camera((5, -6, 3.5)); sc = bpy.context.scene; r = sc.render
    r.resolution_x = 700; r.resolution_y = 440; r.resolution_percentage = 100; sc.eevee.taa_render_samples = 16; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.use_border = False; r.use_compositing = True; r.film_transparent = False; vl = bpy.context.view_layer; vl.use_pass_cryptomatte_object = vl.use_pass_cryptomatte_material = False; vl.pass_cryptomatte_depth = 6; return c
def comp(fn): sc = bpy.context.scene; G = bpy.data.node_groups.new('C', 'CompositorNodeTree'); G.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); sc.compositing_node_group = G; r = G.nodes.new('CompositorNodeRLayers'); fn(G, r, G.nodes.new('NodeGroupOutput'))
def render(name): bpy.context.scene.render.filepath = os.path.join(TMP, name); O.render.render(write_still=True)
def crypto(kind, ident, levels):
    def prep(c):
        vl = bpy.context.view_layer; vl.use_pass_cryptomatte_object = vl.use_pass_cryptomatte_material = True; vl.pass_cryptomatte_depth = levels
        def f(G, r, o): x = G.nodes.new('CompositorNodeCryptomatteV2'); x.scene = bpy.context.scene; x.layer_name = 'ViewLayer.' + kind; x.matte_id = ident; G.links.new(r.outputs['Image'], x.inputs[0]); G.links.new(x.outputs['Image'], o.inputs[0])
        comp(f)
    return prep
def p_pass(sock, flag):
    def prep(c): setattr(bpy.context.view_layer, 'use_pass_' + flag, True); comp(lambda G, r, o: G.links.new(r.outputs[sock], o.inputs[0]))
    return prep
def transp(c): bpy.context.scene.render.film_transparent = True
def border(c): r = bpy.context.scene.render; r.use_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = .2, .7, .3, .9
def pano(c): c.data.type = 'PANO'; c.data.panorama_type = 'EQUIRECTANGULAR'; c.location = (0, -2.5, .5)
def dof(c): c.data.dof.use_dof = True; c.data.dof.focus_distance = 7; c.data.dof.aperture_fstop = .3
def wire(c): m = bpy.data.materials['A' if 'A' in bpy.data.materials else 0]; m = bpy.context.scene.objects['Suzanne'].data.materials[0]; t, n, l, p = nodes(m); w = n('ShaderNodeWireframe'); w.inputs[0].default_value = .03; l(w.outputs[0], p.inputs['Metallic'])
def simplify(c): bpy.context.scene.render.use_simplify = False; bpy.context.scene.render.use_freestyle = False
def glare(c): comp(lambda G, r, o: (lambda x: (setattr(x.inputs['Type'], 'default_value', 'Streaks'), setattr(x.inputs['Threshold'], 'default_value', .2), G.links.new(r.outputs[0], x.inputs[0]), G.links.new(x.outputs[0], o.inputs[0])))(G.nodes.new('CompositorNodeGlare')))
def f12(name, prep): return (lambda: prep(scene()) , lambda: render(name), show(name))
T = [('plain', simplify), ('crypto_obj', crypto('CryptoObject', 'Suzanne', 6)), ('crypto_mat', crypto('CryptoMaterial', 'B', 2)), ('p_mist', p_pass('Mist', 'mist')), ('p_ao', p_pass('Ambient Occlusion', 'ambient_occlusion')), ('p_emit', p_pass('Normal', 'normal')), ('p_diff', p_pass('Diffuse Color', 'diffuse_color')), ('transp', transp), ('border', border), ('pano', pano), ('dof', dof), ('wire', wire), ('glare', glare)]
run([('warm', scene)] + [(n, f12(n, p)) for n, p in T], desk=3, web=3)
