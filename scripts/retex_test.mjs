// A texture picked again under the same name (painted further in another app) replaces the old picture, also after a restore. TEST=retex scripts/asyncpipe_win.sh
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs"; import { readFileSync, writeFileSync, mkdirSync } from "node:fs"; import { deflateSync, crc32 } from "node:zlib";
const png = (r, g, b) => { const u = (n) => { const x = Buffer.alloc(4); x.writeUInt32BE(n >>> 0); return x; }, ch = (t, d) => { const c = Buffer.concat([Buffer.from(t), d]); return Buffer.concat([u(d.length), c, u(crc32(c))]); };
  const row = Buffer.from([0, ...Array(8).fill([r, g, b]).flat()]); return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), ch("IHDR", Buffer.concat([u(8), u(8), Buffer.from([8, 2, 0, 0, 0])])), ch("IDAT", deflateSync(Buffer.concat(Array(8).fill(row)))), ch("IEND", Buffer.alloc(0))]); };
mkdirSync("retex", { recursive: true }); const F = "retex/wood.png", t = await newTab(), { page } = t;
await t.go(url("u4=1&autosave=900&restore=no")); await wait(3000); await page.keyboard.press("Escape"); await wait(500);
const px = () => t.py("i = bpy.data.images.get('wood.png'); r = [round(x, 2) for x in i.pixels[:3]] + [len([x for x in bpy.data.images if x.source == 'FILE']), bool(i.packed_file), i.is_dirty] if i else None");
const pick = async (rgb) => { writeFileSync(F, png(...rgb)); await page.mouse.click(700, 843); const p = page.waitForEvent("filechooser", { timeout: 5000 });
  await t.py("w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height); a.type = 'IMAGE_EDITOR'\nwith bpy.context.temp_override(window=w, area=a, region=next(x for x in a.regions if x.type == 'WINDOW')): r = str(bpy.ops.image.open('INVOKE_DEFAULT'))");
  const fc = await p; await page.mouse.move(700, 400); await wait(200); await fc.setFiles(F); await newer(); await wait(4000); return px(); };
/* 27. 12.: the page asks before it replaces a picture that is in use (samename_test): here always the new version */
const newer = async () => { const b = page.locator('#same-name button', { hasText: /Replace/ }).first(); if (await until(() => b.isVisible().catch(() => false), 2)) await b.click(); };
const near = (v, rgb) => v && rgb.every((c, i) => Math.abs(v[i] - c / 255) < .02);
let v = await pick([255, 0, 0]); check("first picture", near(v, [255, 0, 0]), v);
v = await pick([0, 255, 0]); check("the same name again: new picture, one image", near(v, [0, 255, 0]) && v[3] === 1, v);
await t.py("i = bpy.data.images['wood.png']; i.pack() if not i.packed_file else None; r = 1"); await t.py("os.remove('/uploads/wood.png'); r = 1"); await wait(1500); /* like after a restore: the picture is only in the .blend */
v = await px(); check("packed picture stays when the file is gone", near(v, [0, 255, 0]), v);
v = await pick([0, 0, 255]); check("picked again after a restore", near(v, [0, 0, 255]), v);
const drop = async (rgb) => { await page.evaluate(([n, d]) => { const dt = new DataTransfer(); dt.items.add(new File([new Uint8Array(d)], n, { type: "image/png" })); const c = document.getElementById("canvas"); for (const e of ["dragenter", "dragover", "drop"]) c.dispatchEvent(new DragEvent(e, { dataTransfer: dt, bubbles: true, cancelable: true, clientX: 700, clientY: 400 })); }, ["wood.png", [...png(...rgb)]]); await newer(); await wait(4000); return px(); };
v = await drop([255, 255, 0]); check("dropped on Blender under the same name", near(v, [255, 255, 0]) && v[3] === 1, v);
await page.evaluate(([d]) => window.__upl(window.Module.FS, "/uploads/wood.png", new Uint8Array(d)), [[...png(0, 255, 255)]]); await wait(1500); v = await px(); check("uploaded in the Files panel / with a model", near(v, [0, 255, 255]), v);
await t.py("i = bpy.data.images['wood.png']; i.pixels[0:3] = (1, 1, 0); i.update(); r = 1"); await page.evaluate(([d]) => window.__upl(window.Module.FS, "/uploads/wood.png", new Uint8Array(d)), [[...png(9, 9, 9)]]); await wait(1500); v = await px(); check("an upload does not throw unsaved painting away", v && v[0] === 1 && v[1] === 1 && v[5] === true, v);
/* an image dropped on an editor does what it does on desktop */
const D = "o = [x for x in bpy.data.objects if x.type == 'EMPTY']; w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height)\n";
await t.py(D + "a.type = 'VIEW_3D'; a.spaces.active.region_3d.view_perspective = 'PERSP'; r = 1"); await wait(500); await drop([200, 10, 10]);
v = await t.py(D + "r = [len(o), o[0].data.name if o else None, o[0].empty_display_type if o else None]"); check("3D View: reference image", v && v[0] === 1 && v[1] === "wood.png" && v[2] === "IMAGE", v);
await t.py(D + "m = bpy.data.materials.new('M'); m.use_nodes = True; bpy.context.view_layer.objects.active = bpy.data.objects['Cube']; bpy.data.objects['Cube'].data.materials.clear(); bpy.data.objects['Cube'].data.materials.append(m); a.ui_type = 'ShaderNodeTree'; r = 1"); await wait(800); await drop([10, 200, 10]);
v = await t.py("r = [n.image.name for n in bpy.data.materials['M'].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]"); check("Shader Editor: texture node", JSON.stringify(v) === '["wood.png"]', v);
await t.py(D + "a.type = 'IMAGE_EDITOR'; a.spaces.active.image = None; r = 1"); await wait(500); await drop([10, 10, 200]); v = await t.py(D + "r = a.spaces.active.image.name if a.spaces.active.image else None"); check("Image Editor: opened", v === "wood.png", v);
await t.py(D + "a.type = 'OUTLINER'; r = 1"); await wait(500); v = await drop([200, 200, 10]); check("other editors: loaded", near(v, [200, 200, 10]) && v[3] === 1 && (await t.py(D + "r = len(o)")) === 1, v);
/* not about textures: a dropped .fbx goes to the importer of File > Import > FBX like on desktop */
await page.evaluate(([d]) => { const dt = new DataTransfer(); dt.items.add(new File([new Uint8Array(d)], "U4_fbx1.fbx")); const c = document.getElementById("canvas"); for (const e of ["dragenter", "dragover", "drop"]) c.dispatchEvent(new DragEvent(e, { dataTransfer: dt, bubbles: true, cancelable: true, clientX: 700, clientY: 400 })); }, [[...readFileSync("u4files/U4_fbx1.fbx")]]); await wait(3000);
check("dropped FBX is imported", (await t.py("r = [o.name for o in bpy.data.objects if o.name.startswith('U4_fbx')]")).length === 1, t.lines.filter((l) => /DROP_REQ/.test(l)));
await finish("retex");
