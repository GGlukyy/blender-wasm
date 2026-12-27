#!/bin/bash
export IN_REGRESS=1  # povolí fuzz skripty s GUARDem
# Celá regresní sada ve Windows Chrome (vyžaduje dev server :5173). Trvá ~25 min. Výstup: out/regress.log
cd "$(dirname "$0")/.."
L=${REGRESS_LOG:-out/regress.log}; : > $L
# Timeout zabije jen cmd.exe; node a Chrome testu zůstanou. Uklízet jen podle příkazové řádky (na PC běží i cizí node.exe).
kill_test_procs() { powershell.exe -NoProfile -c "Get-CimInstance Win32_Process -Filter \"name='node.exe'\" | Where-Object { \$_.CommandLine -like '*_test*.mjs*' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }; Get-CimInstance Win32_Process -Filter \"name='chrome.exe'\" | Where-Object { \$_.CommandLine -like '*enable-unsafe-webgpu*' -and \$_.CommandLine -notlike '*--type=*' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }" >/dev/null 2>&1; }
# Spadlý node (nezachycená výjimka) se dřív tvářil jako úspěch: `bar` takhle padal od 3. 11. a nikdo to neviděl.
run() { echo "=== $1" | tee -a $L; shift; local o; o=$(mktemp); timeout ${RUN_TIMEOUT:-900} "$@" > "$o" 2>&1; local rc=$?; tail -${TAILN:-6} "$o" | tee -a $L; if [ "$rc" = 124 ]; then echo "FAIL timeout ${RUN_TIMEOUT:-900} s: $*" | tee -a $L; kill_test_procs; elif grep -q "^Node.js v\|triggerUncaughtException" "$o"; then echo "FAIL test spadl: $*" | tee -a $L; fi; rm -f "$o"; }
TAILN=30 run parity scripts/parity_win.sh
run ops scripts/ops_win.sh | grep -v PASS
run undo scripts/undo_win.sh
TAILN=14 run interactive scripts/interactive_win.sh
run sculpt scripts/sculpt_win.sh
run touch scripts/touch_win.sh
run t8_twofinger scripts/t8_twofinger_win.sh
run t8_modal scripts/t8_modal_win.sh # 11. 12.: 2-finger gesture during keyboard G: modal survives, Esc cancels, no stuck Shift
run g4_modal scripts/g4_modal_win.sh # 19. 12. G4: 1 finger drives ANY running modal operator (hardware G/Shift+D/Ctrl+B, box select gesture) — C++ blender_web_modal_running
run h85_cursor scripts/h85_cursor_win.sh # 20. 12. H85: software cursor during Bevel/G while pointer lock hides the OS cursor (desktop shows it)
run g5_kbd scripts/g5_kbd_win.sh # 19. 12. G5: iPad text field via soft-keyboard sink: Cmd+A/C = Ctrl, iOS callout paste lands, Tab keeps page focus
TAILN=16 run t8_editors scripts/t8_editors_win.sh # 11. 12.: 2-finger pan/pinch in 12 other editors (lists 1:1, timelines/node/clip pan + exact pinch)
TAILN=9 run t8_modes scripts/t8_modes_win.sh # 11. 12.: 2-finger pan/pinch in Edit/Sculpt/Vertex/Weight/Texture Paint/GP Draw: view moves, no stray stroke, Pencil stroke still works
run cgrab scripts/cgrab_win.sh # 11. 12. (Q1): continuous grab = real Pointer Lock also in headless Chrome (drag past the edge, released after)
run t8_imgpaint scripts/t8_imgpaint_win.sh # 11. 12.: 2-finger nav in Image Editor Paint mode, no stray paint, Pencil paints
run t8_menu scripts/t8_menu_win.sh # 11. 12.: long popup menu over the 3D View: 2-finger scroll + 1-finger LMB drag (fork 0d4470b4efa)
run h78_ws scripts/h78_ws_win.sh # 12. 12.: fresh profile lean sim iPad, Texture Paint -> Shading right after start: 0 live WGSL translations; the cold browser pipeline compile stall (~8 s PC, 0.5 s cached) is covered by the stall note
H78SEQ=Sculpting run h78_sculpt scripts/h78_ws_win.sh # 12. 12.: first Sculpting switch < 2 s (brush preview jobless wait, fork acb24b2c8b1; was 5.95 s)
run t9a_wake scripts/t9a_wake_win.sh # 12. 12.: first touch after 30 s idle / page freeze not slower than a hot drag (+150 ms) + wake probe
run t9b_hwkbd scripts/t9b_hwkbd_win.sh # 12. 12.: hardware keyboard collapses the key bar to the pill, soft keyboard does not, remembered
run t9c_taps scripts/t9c_taps_win.sh # 12. 12.: 2-finger tap = Undo, 3-finger tap = Redo; not after pinch, hold, modal G
run occl scripts/p2_occl_check.sh
run g6_thin scripts/g6_thin_win.sh # 19. 12. G6: Solid box select in ortho/thin parts selects only visible verts (cube/5 cm/1 cm top ortho = 4, sphere front = all facing, no back)
run h86_select scripts/h86_select_win.sh # 20. 12. H86: Edit Mode vertex select (box/circle/click, own/other-object occlusion, X-ray, ortho/persp) = desktop 5.3.1 (opens desktop GUI; DESKTOP=0 reuses out/win/h86_desktop.txt)
TAILN=20 run h67_points scripts/h67_points_win.sh
run ovl_desk scripts/ovl_desk_win.sh # 8. 12.: 23 modeling overlays + Solid options (edit select, statvis, retopology, normals, xray, cavity, shadow, matcap…) = desktop
run mp_desk scripts/mp_desk_win.sh # 8. 12.: Material Preview (default, red, metal, glass, emission, noise, scene world) + Rendered viewport = desktop (PC only)
run paint_desk scripts/paint_desk_win.sh # 8. 12.: weight/vertex paint, sculpt mask, texture paint, UV editor + stretch display = desktop
run tardisk2tab scripts/tardisk2tab_win.sh
run gpfill scripts/gpfill_win.sh
run eyedrop scripts/eyedrop_win.sh
run v2_shot scripts/v2_shot_win.sh
run v2_shotarea scripts/v2_shotarea_win.sh
run v2_qedit scripts/v2_qedit_win.sh # H73 leftover: texture paint Quick Edit (paint.image_from_view) = desktop
run v2_uv2 scripts/v2_uv2_win.sh
run vpr_cmp scripts/vpr_cmp_win.sh
run v2_pass scripts/v2_pass_win.sh
run vc_irrbake env VC_LIM=1.5 scripts/viewcmp_win.sh irrbake # H71: light probe volume baked in the web build = baked on desktop
run blend_thumb scripts/blend_thumb_win.sh # H74c: .blend thumbnail (camera) = desktop
run asset_prev scripts/asset_prev_win.sh # H74c: object asset preview not empty
run thumb_mp scripts/thumb_mp_win.sh # H74c: save in iPad MP adds no GPU memory (thumbnail Solid, autosave without thumbnail)
run h70_timer scripts/h70_timer_win.sh
run blend_open scripts/blend_open_win.sh
run files scripts/files_win.sh
run utf8 scripts/utf8_win.sh
run utf8_outliner scripts/utf8_outliner_win.sh
run templates scripts/templates_win.sh
run addons scripts/addons_win.sh
run addon_custom scripts/addon_custom_win.sh
run addon_persist scripts/addon_persist_win.sh
run mcp scripts/mcp_win.sh
run bincache scripts/bincache_win.sh
run cachecorrupt env Q="webkit_sim=1&cycles=0" scripts/cachecorrupt_win.sh
run memhud_green env EXPECT=green Q="ipad=1&webkit_sim=1&cycles=0" scripts/memhud_win.sh
run memhud_red env EXPECT=red Q="ipad=1&webkit_sim=1&cycles=0&membase=3500" scripts/memhud_win.sh
run memhud_fontbad env FONTBAD=1 EXPECT=green Q="ipad=1&webkit_sim=1&cycles=0" scripts/memhud_win.sh
run memstop env Q="ipad=1&webkit_sim=1&cycles=0&membase=3500" scripts/memstop_win.sh
run h54 env Q="ipad=1&webkit_sim=1&cycles=0" scripts/h54_win.sh
run u3_import env Q="ipad=1&webkit_sim=1&cycles=0" scripts/u3_win.sh
run u3_open scripts/u3_open_win.sh
run g1_localdir scripts/g1_localdir_win.sh # 19. 12. G1 (data loss): save into a picked local folder writes the REAL folder (rename x.blend@ → x.blend, .blend1 backup, overwrite, unlink); desktop opens the last save
run restore_auto scripts/restore_auto_win.sh
run wheel_iframe scripts/wheel_iframe_win.sh
run h42 scripts/h42_win.sh
run vol_blend scripts/vol_blend_win.sh
run mcp_addon scripts/mcp_addon_win.sh
run bar scripts/bar_win.sh
run touch_modal scripts/touch_modal_win.sh
run touch_loopcut scripts/touch_loopcut_win.sh
run touch_boxsel scripts/touch_boxsel_win.sh
run autokbd scripts/autokbd_win.sh
run hidden scripts/hidden_win.sh
run editors scripts/editors_win.sh
run render_write scripts/render_write_win.sh
run bake_probe scripts/bake_probe_win.sh
run render_anim scripts/render_anim_win.sh
run render_anim_compo scripts/render_anim_compo_win.sh
run render_features scripts/render_features_win.sh
run overlay_sweep scripts/overlay_sweep_win.sh
run node_sweep scripts/node_sweep_win.sh
run eevee_sweep scripts/eevee_sweep_win.sh
run wb_sweep scripts/wb_sweep_win.sh
run modifier_sweep scripts/modifier_sweep_win.sh
run mesh_ops_sweep scripts/mesh_ops_sweep_win.sh
run obj_ops_sweep scripts/obj_ops_sweep_win.sh
run curve_ops_sweep scripts/curve_ops_sweep_win.sh
run armature_ops_sweep scripts/armature_ops_sweep_win.sh
run pose_ops_sweep scripts/pose_ops_sweep_win.sh
run uv_ops_sweep scripts/uv_ops_sweep_win.sh
run uv_hang scripts/uv_hang_win.sh
run props_sweep scripts/props_sweep_win.sh
run space_sweep scripts/space_sweep_win.sh
run prefs_sweep scripts/prefs_sweep_win.sh
run rna_sweep scripts/rna_sweep_win.sh
run rna2_sweep scripts/rna2_sweep_win.sh
run gn_sweep scripts/gn_sweep_win.sh
run nodetypes_sweep scripts/nodetypes_sweep_win.sh
run world_sweep scripts/world_sweep_win.sh
run saveload_all scripts/saveload_all_win.sh
run pymods scripts/pymods_win.sh
OPS_MAXS=300 run pystd scripts/pystd_win.sh # F9: všechny stdlib moduly + sqlite3/bz2 = desktop
run data_sweep scripts/data_sweep_win.sh
run fluid scripts/fluid_win.sh
run sculpt_draw_sweep scripts/sculpt_draw_sweep_win.sh
run rna_signatures python3 scripts/check_rna_update_signatures.py
run prefs_input scripts/prefs_input_win.sh
TAILN=25 run ops_sweeps_extra scripts/ops_sweeps_extra_win.sh
run sculpt_ops_sweep scripts/sculpt_ops_sweep_win.sh
export DESKTOP=0; run objpick scripts/objpick_win.sh
run h32 scripts/h32_win.sh
run paint_ops_sweep scripts/paint_ops_sweep_win.sh
run lattice_ops_sweep scripts/lattice_ops_sweep_win.sh
TAILN=16 OPS_MAXS=600 run v2_formats scripts/v2_formats_win.sh # 28. 11.: F12 do 14 formátů (DPX dřív shodil vlákno)
run v2_borderstill scripts/v2_borderstill_win.sh # V2e
OPS_MAXS=600 run v2_variants scripts/v2_variants_win.sh # 28. 11.: EXR kodeky, 16bit PNG/TIFF, BW/RGBA = desktop
run v2_nocam scripts/v2_nocam_win.sh # V2c
run v2g scripts/v2g_win.sh # V2g: lišta při nezapsaném obrázku
run v2_read scripts/v2_read_win.sh # V2h: čtení PNG paleta/16bit/tRNS, PSD, BMP32 = desktop
run v2_io scripts/v2_io_win.sh # V2i: export→import OBJ/FBX/glTF/STL/PLY = desktop
run v2_fluid scripts/v2_fluid_win.sh # F4: Mantaflow bake kapalina+kouř = desktop (lean: jen hláška, P0)
TAILN=3 run cjk scripts/cjk_win.sh # P0: CJK font líně (lean) = PC
run cjk_late scripts/cjk_late_win.sh # H62 23. 12.: iPad build loads the font when a name needs it / when it comes late; not without a reason
run cjk_reload scripts/cjk_reload.sh # H62: 23. 12. root cause (stale FreeType cache, Blender bug UPSTREAM #14): our font reload, 40x
run p0opts scripts/p0opts_win.sh # P0: přepínače Plná verze / CJK, CJK font offline na disk
run v2_stamp scripts/v2_stamp_win.sh # V2h: Burn Into Image = desktop
run v2_bigimg scripts/v2_bigimg_win.sh # F8: obří obrázky + pixels nespadnou
run v2_eevee2 scripts/v2_eevee2_win.sh # H55: F12 EEVEE funkce (objem, Blended, motion blur…) = desktop
run v2_rig2 scripts/v2_rig2_win.sh # constraints, driver, shape keys, lattice, armatura, NLA, particles
run v2_mod3 scripts/v2_mod3_win.sh # modifikátory mimo journey
run v2_vw scripts/v2_vw_win.sh # 8. 12.: Vertex Weight Edit/Mix/Proximity modifiers = desktop
run v2_con scripts/v2_con_win.sh # 8. 12.: object/bone constraints (19) = desktop
run v2_ops5 scripts/v2_ops5_win.sh # 8. 12.: subdivide_edgering, vert_connect_nonplanar, rotate_normal, freestyle mark, drivers = desktop
run v2_ops9 scripts/v2_ops9_win.sh # 11. 12.: auto-merge, X-mirror, slides, proportional falloffs, push/pull, snap, origin_set, skin resize = desktop
run v2_ops10 scripts/v2_ops10_win.sh # 11. 12.: remaining edit-mode ops (connect path, offset slide, merges, select axis/path, attribute_set) = desktop
run v2_ops6 scripts/v2_ops6_win.sh # 8. 12.: normals tools, dissolve, extrude indiv/manifold, planar, relax, symmetry_snap, UV weld/pin/align = desktop
run v2_ops7 scripts/v2_ops7_win.sh # 8. 12.: curve edit ops (subdivide/extrude/split/separate/smooth/tilt/decimate/dissolve/make_segment/convert) = desktop
run v2_ops8 scripts/v2_ops8_win.sh # 8. 12.: object ops join/separate/origin/apply/parent/dup/links/modifiers/vgroups/shapekeys/slots/datatransfer = desktop
run v2_io2 scripts/v2_io2_win.sh # 8. 12.: rich asset (image tex, vcol, armature, shape key) OBJ/FBX/glTF/PLY round trip = desktop
run v2_bmo scripts/v2_bmo_win.sh # 8. 12.: 37 bmesh.ops kernels (bevel/inset/solidify/poke/tri/bisect/hull/spin/mirror/wireframe/...) = desktop
run v2_gns scripts/v2_gns_win.sh # 8. 12.: 212 Geometry Nodes node types default-wired on a grid (evaluated geometry) = desktop
run v2_gn2 scripts/v2_gn2_win.sh # 8. 12.: same GN sweep with perturbed inputs = desktop
run v2_mu scripts/v2_mu_win.sh # 8. 12.: mathutils kernels (noise, kdtree, bvh, geometry, Matrix/Quat/Vector/Color, math) = desktop
run v2_gpm scripts/v2_gpm_win.sh # 8. 12.: 25 Grease Pencil modifiers default+perturbed on monkey GP = desktop
run v2_cmp scripts/v2_cmp_win.sh # 8. 12.: ~50 compositor nodes (default+perturbed) on 16x16 gradient = desktop
run v2_cm2 scripts/v2_cm2_win.sh # 8. 12.: Defocus/Bokeh/Glare/Convolve/Kuwahara/Keying/Levels/Inpaint compositor nodes = desktop (CPU compositor baseline, see UPSTREAM #9)
run v2_mdp scripts/v2_mdp_win.sh # 8. 12.: ~30 mesh modifiers default+perturbed on monkey = desktop
run v2_im scripts/v2_im_win.sh # 8. 12.: image scale/colorspace/alpha/save-load PNG8/16 BMP TGA JPG EXR HDR TIFF WEBP, pack, generated = desktop
run v2_an scripts/v2_an_win.sh # 8. 12.: fcurve interpolation/easing/handles/extrapolation/modifiers + quaternion/euler keys = desktop + NLA strips
run v2_rc scripts/v2_rc_win.sh # 8. 12.: ray_cast, w2c camera view, bmesh volume/area, loop tris, normals, BVH from object, parent matrices = desktop (q_bbox/q_closest split out: H76)
run v2_shn scripts/v2_shn_win.sh # 8. 12.: ~50 shader nodes (default+perturbed) → Emission, EEVEE F12 8x8 = desktop
run v2_t4 scripts/v2_t4_win.sh # 8. 12.: H75 Translucent BSDF ortho-along-normal (persp/tilt/sun/area) = desktop
run v2_t2 scripts/v2_t2_win.sh # 12. 12.: H75 follow-up (Translucent variants) = desktop, PC + lean sim
run v2_t3 scripts/v2_t3_win.sh # 12. 12.: H75 follow-up = desktop, PC + lean sim
run v2_edit3 scripts/v2_edit3_win.sh # edit-mode operátory mimo journey
run v2_ops4 scripts/v2_ops4_win.sh # armature/pose/curve/fcurve/meta/text
run v2_wb2 scripts/v2_wb2_win.sh # F12 Workbench volby = desktop
run v2_probe scripts/v2_probe_win.sh # H56: F12 light probes (planar, sphere) = desktop
run v2_world scripts/v2_world_win.sh # H59: Sky Texture sun lighting = desktop (world safe_color_hdr)
run v2_lights scripts/v2_lights_win.sh # H58: area soft shadows = desktop (2 shadow raster passes in F12)
run v2_mat3 scripts/v2_mat3_win.sh # H57: refraction/thickness = desktop (tier1 RG16Float gbuffer normal)
run v2_nodes2 scripts/v2_nodes2_win.sh # 23 shader nodes F12 = desktop (H57 translucent fixed; Wireframe = known H75)
run v2_cycles2 scripts/v2_cycles2_win.sh # F12 Cycles CPU = desktop (jen PC)
run v2_cam scripts/v2_cam_win.sh # F12 EEVEE typy kamer (ortho, shift, panorama) = desktop
run v2_inst scripts/v2_inst_win.sh # F12 EEVEE instancing (GN, kolekce, vertex, částice) = desktop
run v2_nodesc scripts/v2_nodesc_win.sh # F12 Cycles shader uzly = desktop (jen PC)
run v2_tex scripts/v2_tex_win.sh # H61: F12 obrázkové textury (Clip, Mirror, Closest, Workbench) = desktop
run v2_gnbake scripts/v2_gnbake_win.sh # F5: GN simulation bake na disk = desktop
run v2_exp2 scripts/v2_exp2_win.sh # F6: UV layout, OBJ+MTL, BVH, GP SVG, SVG import
run v2_font scripts/v2_font_win.sh # F7: 3D text s fonty → mesh = desktop
run v2_save scripts/v2_save_win.sh # F10: .blend uložit ve variantách → otevřít = desktop
run web2desk scripts/web2desk_win.sh # 19. 12. H84 RELEASE BLOCKER: web-saved .blend (default, all ID types, character; plain + zstd) opens in desktop 5.3.1 Linux + Windows with the same data
run web2desk_old scripts/web2desk_old_win.sh # 19. 12. H84: .blend saved by the pre-H84 web build still opens on the web with the same data
run desk2web scripts/desk2web_win.sh # 20. 12. A1: desktop 5.3.1 saved .blend (8 files incl. Save Copy, Ctrl+S, shape keys/driver/GN/custom props) opens on the web with the same data
run v2_link scripts/v2_link_win.sh # F11: Append/Link/Override/Reload/Make Local = desktop
RUN_TIMEOUT=1200 run k1 scripts/k1_win.sh # K1: inventory + 276 GN nodes smoke = desktop 5.3.0 (docs/INVENTURA.md)
run v2_gp scripts/v2_gp_win.sh # H60: F12 Grease Pencil = desktop
run v2_gpocc scripts/v2_gpocc_win.sh # H60 follow-up: meshes occlude GP in F12 = desktop (since H74)
run export_ui scripts/export_ui_win.sh # File ▸ Export ▸ glTF via real UI clicks (menu accelerator; PC + lean)
run v2_compo scripts/v2_compo_win.sh # K1: F12 compositor uzly vč. Device=CPU = desktop
run v2_bake2 scripts/v2_bake2_win.sh # Cycles bake Selected to Active normal/emit, AO, roughness = desktop (jen PC)
run v2_bind scripts/v2_bind_win.sh # Surface/Mesh/Laplacian Deform bind, Data Transfer, Shrinkwrap, Corrective Smooth = desktop
run v2_phys scripts/v2_phys_win.sh # cloth kolize/self/pin+wind, hair dynamika, částice + pole = desktop
run v2_img scripts/v2_img_win.sh # operace s obrázky (flip/invert/resize/scale/pack/save/generated/float) = desktop
run v2_fur scripts/v2_fur_win.sh # Quick Fur: Essentials hair node assets present, curves created
run v2_console scripts/v2_console_win.sh # Text editor run/save/open, script.reload (F8), konzole = desktop
run v2_paths scripts/v2_paths_win.sh # External Data: relative/absolute, find missing, pack/unpack = desktop
run v2_graph scripts/v2_graph_win.sh # Graph Editor ops + F-modifiers = desktop
run v2_model scripts/v2_model_win.sh # bisect, symmetrize, merge, normals, origin set, apply, parent, links, duplicates real = desktop
run v2_snap scripts/v2_snap_win.sh # snap/align/randomize/duplicate linked = desktop
run v2_coll scripts/v2_coll_win.sh # kolekce: link, instance + make real, exclude, hide render = desktop
run v2_mats scripts/v2_mats_win.sh # materiálové sloty assign/select/copy/separate/purge = desktop
run v2_arm scripts/v2_arm_win.sh # armatura subdivide/symmetrize/roll/switch/apply rest = desktop
run v2_vg scripts/v2_vg_win.sh # vertex group operátory = desktop
run v2_sk scripts/v2_sk_win.sh # shape key operátory = desktop
run v2_modops scripts/v2_modops_win.sh # operátory modifikátorů = desktop
run v2_curve scripts/v2_curve_win.sh # Bezier křivky edit operátory = desktop
run v2_deform scripts/v2_deform_win.sh # Lattice/Hook/Cast/Warp/Curve/Laplacian Smooth = desktop
run v2_essgn scripts/v2_essgn_win.sh # Shade Auto Smooth (Essentials GN asset) = desktop
run v2_scene scripts/v2_scene_win.sh # scény a view layers = desktop
run v2_attr scripts/v2_attr_win.sh # atributy, color attributes, UV mapy = desktop
run v2_sel scripts/v2_sel_win.sh # výběrové operátory edit mode = desktop
run v2_bm2 scripts/v2_bm2_win.sh # bmesh.ops dávka 2 = desktop
run v2_math2 scripts/v2_math2_win.sh # mathutils BVH/KD/geometry/matrix/noise = desktop
run v2_handlers scripts/v2_handlers_win.sh # app handlers, PropertyGroup, register operátoru = desktop
run dropbad scripts/dropbad_win.sh # neúspěšný import přetaženého souboru (.abc/.usd) ukáže lištu
run recent scripts/recent_win.sh # Open Recent po reloadu: OPFS soubor zůstane, žádné mrtvé položky (Safari /tmp/websave)
run m3_instance scripts/m3_instance_win.sh # M3: 2nd tab warns, "close the other" saves autosave + restores
run m3_auto env M3AUTO=1 WSLENV=M3AUTO scripts/m3_instance_win.sh # L6b: same with auto-launch in tab B (starts once, warning, restore)
run h80_taa scripts/h80_taa_win.sh # H80: MP lite 16 TAA samples (lean sim iPad default Q): static noise vs 64 ref, idle after accumulation
run h82_isnan scripts/h82_isnan_win.sh # H82: isnan/isinf emulation in the WebGPU GLSL preamble = bit tests (NaN/inf/finite, scalar + vector) on the GPU
run h82_nantest scripts/h82_nantest_win.sh # H82: ?nantest=1 page self-test (old x==x vs bit tests); iPad shows whether WebKit folds it
run h82_depth scripts/h82_depth_win.sh # H82: rounding noise in the shading-pass depth (WebKit) loses DEPTH_EQUAL samples; ?depthbias=1 does not, and changes nothing without noise
run g10_safety scripts/g10_safety_win.sh # G10: Ctrl+S / Save As / failed save / beforeunload / autosave on hide / quit
run g10_restore scripts/g10_restore_win.sh # G10: restore after a crash = recovery (path, dirty, Discard)
run g10_disk scripts/g10_disk_win.sh # G10: picked folder, failing close() never replaces the good file
run g10_files scripts/g10_files_win.sh # G10: painted image + sound in the autosave, relative paths, iPad limits not saved, unreadable pick
run g10_bhead scripts/g10_bhead_win.sh # G10: unique 32-bit block addresses in a big .blend
run g13_update scripts/g13_win.sh update # 22. 12. G13.1/.2: update while Blender runs never throws away a render / export / work done during the copy
TAILN=24 run g13_autosave scripts/g13_win.sh autosave # G13.4-.7: unopened autosaves are kept, one autosave per tab, red bar when it fails
run g13_localdir scripts/g13_win.sh localdir # G13.3: picked folder changed by another program (new / deleted files, .blend1)
TAILN=24 run g13_save scripts/g13_win.sh save # 22. 12. review: File > Save from the menu downloads (iPad), same-name files, restore keeps the open scene, undelivered exports
TAILN=20 run evsim scripts/evsim_win.sh # 22. 12.: 119 interactive tools (modal G/R/S, bevel, loop cut, knife, selections, strokes, node / graph editor, undo after reopen) with real events = desktop 5.3.1
EV_SET=2 TAILN=16 RUN_TIMEOUT=2700 run evsim2 scripts/evsim_win.sh # 26. 12.: 344 more cases: toolbar, gizmos, pies, number fields, areas, properties, node drags, paint, sculpt gestures
EV_SEED=1 EV_N=40 TAILN=16 RUN_TIMEOUT=2700 run evsim3 scripts/evsim_win.sh # 27. 12.: random sequences of 12 actions (events), the scene after every action = desktop. New cases: other EV_SEED (from 100: strokes, time, windows)
TAILN=8 run gpuerr scripts/gpuerr_win.sh # 26. 12.: 2086 combinations object type x mode x shading x X-Ray x overlays, no WebGPU error (= dropped frame)
TAILN=12 run v3_frozen scripts/viewcmp_win.sh v3_frozen # 26. 12.: big Light Probes pool, Edit Mode with X-Ray in every shading = desktop
TAILN=16 run v3_scissor env VC_LIM=.15 scripts/viewcmp_win.sh v3_scissor # 26. 12.: curve widgets of nodes, color ramps, scopes, Spreadsheet, Outliner = desktop (clip rectangles were flipped)
TAILN=12 run v3_border env VC_LIM=.6 scripts/viewcmp_win.sh v3_border # 26. 12.: Render Region in the viewport with every Pixel Size (the upper part was missing)
TAILN=10 run v3_fog env VC_NUM=.004 scripts/viewcmp_win.sh v3_fog # 26. 12.: F12 with a World volume: the first sample had no fog
TAILN=8 run gpufuzz scripts/gpufuzz_win.sh 1 30 25 # 26. 12.: random walk over materials x lights x EEVEE x view x overlays x modes, no WebGPU error
TAILN=8 RUN_TIMEOUT=2000 run fuzzcmp env VC_KNOWN="s039 s059" scripts/fuzzcmp_win.sh 2 60 8 # 26. 12.: random scenes, picture = desktop
TAILN=12 RUN_TIMEOUT=2000 run fuzzf12 env TAIL=fuzzf12_tail.py VC_LIM=1.5 scripts/fuzzcmp_win.sh 2 50 6 # 26. 12.: random scenes rendered with F12 (EEVEE / Workbench, film, camera, compositor nodes) = desktop
RUN_TIMEOUT=1500 TAILN=40 run geofuzz scripts/geofuzz_win.sh 1 1000 # 26. 12.: random mesh operators / modifier stacks / Geometry Nodes, numbers after every step = desktop
RUN_TIMEOUT=1500 TAILN=40 run geofuzz2 scripts/geofuzz_win.sh 2 1000 # 27. 12.: 2nd seed (Loop to Region: order of equal elements in qsort)
RUN_TIMEOUT=900 TAILN=30 run imgfuzz env IMG_MAXS=400 scripts/imgfuzz_win.sh 60 # 26. 12.: 5367 good + damaged image files of 13 formats: size, channels, pixels = desktop, no crash
RUN_TIMEOUT=900 TAILN=30 run filefuzz scripts/filefuzz_win.sh 60 # 26. 12.: good + damaged OBJ PLY STL SVG FBX glTF BVH WOFF2 files = desktop, no crash
TAILN=8 run v3_dds env VC_LIM=1 ${SIM_Q:+VC_KNOWN=material} scripts/viewcmp_win.sh v3_dds # 26. 12.: DDS textures (nothing was loaded before). iPad profile: Material Preview takes 16 samples (by design), dithered alpha is grainier (1.00); Solid / Rendered / F12 of the same textures stay strict
EV_SET=2 EV_SHADE=RENDERED EV_LIM=500 EV_ONLY=ob_snapbase,me_box_xray,me_split,me_insetdepth,me_gge,ob_dupgroup,ob_precise TAILN=8 run stale scripts/stale_win.sh # 26. 12.: picture after the action = after a forced full redraw (Rendered, shadows on)
run a1_big scripts/a1_big_win.sh # 23. 12. A1: 129 MB .blend open -> edit -> Ctrl+S -> desktop
run a1_round scripts/a1_round_win.sh # 22. 12. A1: desktop project -> web -> every way to save -> desktop: every RNA property the same (~25000)
RUN_TIMEOUT=900 TAILN=30 run savefuzz scripts/savefuzz_win.sh 1 2 7 8 9 10 12 # 27. 12.: 7 random projects with every ID / node / modifier / strip type (~50000 random properties each): desktop -> web -> saved -> desktop, every property the same
run h87_subdiv scripts/h87_subdiv_win.sh # H87: GPU subdivision (OpenSubdiv compute) = CPU subdivision, 29 scenes; WGSL seed has its shaders
run p2_boolean scripts/p2_boolean_win.sh # P2: exact boolean (per-thread GMP cache) = desktop 5.3.1
run p4_errpath scripts/p4_errpath_win.sh # P4: bad EXR/VDB/OBJ/PLY/STL files = same answers as desktop 5.3.1 (library exceptions still caught)
run skin_resize scripts/skin_resize_win.sh # 5.3.1 fix 66ea4cf8a2e (skin resize OOB write): Ctrl+A radii + eval verts = desktop 5.3.1
run shapekey_basis scripts/shapekey_basis_win.sh # 5.3.1 fix 87a46a9a99f: shape key Apply to Basis (driver on a dependent key) = desktop 5.3.1
run gn_imgcs scripts/gn_imgcs_win.sh # 5.3.1 fix a8fbf5fbdb6: GN Image Texture byte image colorspace (sRGB converted) = desktop 5.3.1
run crash531 scripts/crash531_win.sh # 5.3.1 crash fixes: Convert Rotation Mode with empty Action, UV-less edge select extend (web must not crash)
run jpeg_icc scripts/jpeg_icc_win.sh # JPEG ICC profile segment valid + identical to desktop 5.3.1 (area of 5.3.1 fix 443a31c82cc)
run import_valid scripts/import_valid_win.sh # PLY + FBX export/import round trip counts = desktop 5.3.1 (area of 5.3.1 fix c7d073fd025)
run l2_lang scripts/l2_lang_win.sh # L2: web-shell UI cs/en (navigator.language, ?lang=)
run l2b_nocs scripts/l2b_nocs_win.sh # 19. 12. L2b: Czech browser → launcher Czech, but no Czech in the shell UI while Blender runs (key bar, bars, Files panel)
run t9f_hwbar scripts/t9f_hwbar_win.sh # 19. 12. T9f: HW keyboard pill → compact bar (Esc/numpad/Home/Del/F-keys) each key reaches Blender; ⚙ Emulate Numpad pref
run u4_direct scripts/u4_direct_win.sh # 19. 12. U4: import ops open the system picker at once (activation), cancel closes Blender browser, fallback bar, Append bar only
run l6_splash scripts/l6_splash_win.sh # L6b: launch screen v2 + old, popovers, language, auto-launch + crash guard, clear data (screens out/launch_screen/v2_*)
run l6c_help scripts/l6c_help_win.sh # L6c: Help ▸ Launcher & settings… operator → ?splash=1
[ -n "$NO_JOURNEY" ] || TAILN=20 RUN_TIMEOUT=6000 run journey scripts/journey_win.sh # >30 cest, 900 s nestačí (7. 11.); 22. 11.: 3600 s nestačilo (150 cest) → 6000
run fuzz scripts/fuzz_win.sh
run ui_fuzz scripts/ui_fuzz_win.sh
run fuzz_obj scripts/fuzz_obj_win.sh
run s1_links scripts/s1_links_win.sh # 22. 12. S1: published build: a link / file name / script in a .blend cannot run Python, delete data, connect a relay
run wk_shell env SKIP_BUILD=1 scripts/wk_shell_win.sh # 23. 12.: launcher, service worker, offline, Pencil layer in a REAL WebKit engine (no WebGPU there)
run g15_boot env SKIP_BUILD=1 scripts/g15_boot_win.sh # 22. 12. G15: bad network, no isolation, no WebGPU, phones, offline before Launch
# 23. 12. (Stage 6 + 7)
[ -z "$SIM_Q" ] && for v in vpcomp vpclip volgrey occl; do run "vc_$v" env VC_LIM=$([ $v = volgrey ] || [ $v = occl ] && echo 1 || echo 3) scripts/viewcmp_win.sh $v; done # pictures of the 3D view = desktop: viewport compositor (71 nodes), Clip / border, volumes, hidden surfaces in render passes. PC only: the iPad profile has no shadows.
# 24. 12. (G18): sim too, the iPad has no clip distances, read + write images, texture swizzle, barycentrics
run vc_g18 scripts/viewcmp_win.sh g18 # gray images, 20 textures in a material, clipping region, Edit Mode dots, big hidden meshes = desktop
run vc_g18_probe env VC_LIM=0.5 scripts/viewcmp_win.sh g18_probe # planar light probe
run vc_g18_rw env VC_LIM=1 scripts/viewcmp_win.sh g18_rw # Glare types, Kuwahara, Dilate in the viewport compositor
run vc_g18_vol env VC_LIM=1 scripts/viewcmp_win.sh g18_vol # volume grids used as a color, viewport motion blur, baked light probe
run vc_g18_misc env VC_LIM=0.3 scripts/viewcmp_win.sh g18_misc # Sample Color, F12 motion blur of curves / points, draws without depth test
run vc_wirenode env VC_LIM=1 scripts/viewcmp_win.sh wirenode # Wireframe shader node
TAILN=22 run vc_vppass env VC_LIM=1 VC_KNOWN="${SIM_Q:+shadow diffuse_direct glossy_direct image}" scripts/viewcmp_win.sh vppass # every render pass in the viewport compositor (iPad profile: no shadows)
TAILN=8 run vc_vpfeat env VC_LIM=1.2 VC_KNOWN="${SIM_Q:+hair dither}" scripts/viewcmp_win.sh vpfeat # 42 EEVEE + Solid scenes (iPad profile: half resolution, 16 samples)
TAILN=8 run vc_edfeat env VC_LIM=1 scripts/viewcmp_win.sh edfeat # 38: Grease Pencil, Image / UV / Node / Sequencer / animation editors
TAILN=8 run vc_ovfeat env VC_LIM=1 scripts/viewcmp_win.sh ovfeat # 30: overlays of every object type
TAILN=8 run vc_f12feat env VC_LIM=1 scripts/viewcmp_win.sh f12feat # 13: F12 passes, Cryptomatte, border, panorama, DoF
run vc_shlights env VC_LIM=1 scripts/viewcmp_win.sh shlights # F12 with up to 25 lights: no shadow missing (the loop stops early)
# 26. 12. (side quests 01 + 02)
[ -z "$SIM_Q" ] && for v in v2_cancel v2_export_watch v2_movie_bad; do run $v scripts/${v}_win.sh; done # video: Esc, one download offer after the last frame, red bar for a missing codec
TAILN=30 run s2_anim env TEST=s2_anim scripts/asyncpipe_win.sh # Render Animation + Playblast are jobs (Esc, undo, video, File Output node, scripts, cloth), Shift + click while busy, context
TAILN=12 run s1_gpu env TEST=s1_gpu scripts/asyncpipe_win.sh # depth of the whole viewport (Grease Pencil on surfaces, Shift+T, particle comb), GPUTexture.read, refused pipelines
run s2_websave env Q=webkit_sim=1 TEST=s2_websave scripts/asyncpipe_win.sh # iPad: Save from the menu with painted images keeps the path
TAILN=12 run vc_sidefeat env OPS_BARGS=--enable-event-simulate VC_LIM=1 VC_KNOWN="${SIM_Q:+gs_mat gs_rend}" scripts/viewcmp_win.sh sidefeat # Gaussian splats, brush texture overlays (iPad profile: half resolution, splat shaders are not in the seed = slow first picture)
run vc_gpsurf env OPS_BARGS=--enable-event-simulate VC_LIM=.5 scripts/viewcmp_win.sh gpsurf # Grease Pencil strokes on surfaces / origin / cursor
run vc_shadowtog env VC_LIM=$([ -n "$SIM_Q" ] && echo 1.2 || echo .6) scripts/viewcmp_win.sh shadowtog # shadows switched on later: shadow of the real material
if [ -z "$SIM_Q$NO_SWEEPS" ]; then # long sweeps (45 min), PC only
  TAILN=8 run vc_modefeat env VC_LIM=1 VC_KNOWN="ed_mirror points_edit sc_faces" scripts/viewcmp_win.sh modefeat # modes of every object type (known: GPU subdivision of desktop, random values)
  TAILN=8 run vc_nodefeat env VC_LIM=1.2 VC_KNOWN="Attribute VertexColor LightIterInternalInput" scripts/viewcmp_win.sh nodefeat # every shader node
  TAILN=12 RUN_TIMEOUT=2400 run vc_brushfeat env OPS_BARGS=--enable-event-simulate VC_LIM=.5 VC_NUM=.1 VC_MAXS=2400 VC_KNOWN="cu_Density curves.Density" scripts/viewcmp_win.sh brushfeat # a stroke with each of the 131 brushes: pictures + numbers (hair Density depends on time)
  TAILN=12 RUN_TIMEOUT=2400 run vc_uifeat env OPS_BARGS=--enable-event-simulate VC_LIM=.5 VC_MAXS=2400 VC_KNOWN="m_exp m_imp m_win u_ADDONS u_EXTENSIONS u_INPUT u_SYSTEM" scripts/viewcmp_win.sh uifeat # Properties tabs, Preferences, editors, sidebars, menus (known: formats, add-ons and devices the web does not have)
fi
[ -z "$SIM_Q" ] && run v2_tr scripts/v2_tr_win.sh # H79: SSS plane lit from behind
run previews scripts/previews_win.sh # Preview panels of material / light / world do not freeze Blender
run died scripts/died_win.sh # Blender that dies says so
[ -z "$SIM_Q" ] && run rt_refl scripts/rt_refl_win.sh # raytraced reflections per denoise setting, hair attributes = desktop
[ -z "$SIM_Q" ] && run pipewarm env TEST=pipewarm Q= scripts/asyncpipe_win.sh # 24. 12.: built-in EEVEE pipelines compile in the background after the start
run asyncpipe env TEST=asyncpipe scripts/asyncpipe_win.sh # materials compile in the background, same picture as before
run asyncrisk env TEST=asyncrisk scripts/asyncpipe_win.sh # F12, undo, delete, open a file while they compile
run h89 env TEST=h89 scripts/asyncpipe_win.sh # volumes do not flicker while two fingers zoom
run g16_select scripts/g16_select_win.sh # 484 box / circle / lasso / click selections in Edit Mode + paint masks = desktop
run g16_ui env TEST=g16_ui scripts/asyncpipe_win.sh # Render Animation, Save after a restore, Save Copy, finger on tool settings
run g16_misc env TEST=g16_misc scripts/asyncpipe_win.sh
TAILN=24 run g14_input scripts/g14_input_win.sh # 22. 12. G14: Pencil pressure per event, palm, stuck buttons, tap + stroke, hardware modifiers, Czech keyboard
run s1_mcp_link env -u NODE_OPTIONS node scripts/s1_mcp_link_test.mjs # 22. 12. S1: a ?mcp= LINK may not connect Blender to a remote relay (remote Python)
run l7_licenses scripts/l7_licenses_win.sh # 23. 12. L7: licence texts + exact source commits in the package, packager refuses an unknown library / wrong stamp
run u2 scripts/u2_win.sh # U2 + L7: credit, source and licence links in Blender (status bar, Help menu)
TAILN=16 run exp_ops env TEST=exp_ops scripts/asyncpipe_win.sh # 26. 12.: every exporter / Save As: confirm what Blender proposes, the page offers the file
TAILN=26 run u4_ops env TEST=u4_ops scripts/asyncpipe_win.sh # 26. 12.: 22 ways to open files: system picker at once, one or several files, done in one step
run retex env TEST=retex scripts/asyncpipe_win.sh # 26. 12.: a texture picked / dropped / uploaded again under the same name replaces the old picture
TAILN=14 run dnd env TEST=dnd scripts/asyncpipe_win.sh # 26. 12.: drag and drop inside of Blender with the real mouse (outliner, asset browser, file browser, fields), clicks while a file opens
run samename env TEST=samename scripts/asyncpipe_win.sh # 27. 12.: a picture of the same name from another folder does not replace the one in use without asking (pick, drop, after a restore)
run heic env TEST=heic scripts/asyncpipe_win.sh # 27. 12.: .avif and .heic pictures are converted by the browser (pick, drop), a message when it cannot
run dropany env TEST=dropany scripts/asyncpipe_win.sh # 27. 12.: a dropped .zip installs an add-on like desktop, files Blender cannot load say so
run zip env TEST=zip scripts/asyncpipe_win.sh # 26. 12.: a rendered image sequence = one ZIP from the export bar / Files panel, delete frees it
run wakelock env TEST=wakelock scripts/asyncpipe_win.sh # 26. 12.: the screen of an iPad stays on while a render / bake runs
TAILN=30 run opperf scripts/opperf_win.sh # 26. 12.: ~110 everyday operations on heavy meshes run on the web, SLOW = more than 8x desktop
run seed_verify scripts/wgsl_seed_win.sh verify
echo "=== hotovo" | tee -a $L
