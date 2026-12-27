// 27. 12.: a picture of the same name from another folder (second texture set, "image.jpg" of the iPad camera) must not replace the one in use without asking. TEST=samename scripts/asyncpipe_win.sh
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs"; import { writeFileSync, mkdirSync } from "node:fs"; import { deflateSync, crc32 } from "node:zlib";
const png = (r, g, b) => { const u = (n) => { const x = Buffer.alloc(4); x.writeUInt32BE(n >>> 0); return x; }, ch = (t, d) => { const c = Buffer.concat([Buffer.from(t), d]); return Buffer.concat([u(d.length), c, u(crc32(c))]); };
  const row = Buffer.from([0, ...Array(8).fill([r, g, b]).flat()]); return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), ch("IHDR", Buffer.concat([u(8), u(8), Buffer.from([8, 2, 0, 0, 0])])), ch("IDAT", deflateSync(Buffer.concat(Array(8).fill(row)))), ch("IEND", Buffer.alloc(0))]); };
const RED = [255, 0, 0], BLUE = [0, 0, 255], GREEN = [0, 255, 0], YEL = [255, 255, 0]; mkdirSync("samename/a", { recursive: true });
const t = await newTab(), { page } = t; await t.go(url("u4=1&autosave=900&restore=no")); await wait(3000); await page.keyboard.press("Escape"); await wait(500);
const imgs = () => t.py("r = {i.name: [round(x, 1) for x in i.pixels[:3]] + [bool(i.packed_file)] for i in bpy.data.images if i.source == 'FILE'}");
const near = (v, rgb) => !!v && rgb.every((c, i) => Math.abs(v[i] - c / 255) < .06);
/* answer: "" = nothing may be asked, else the text of the button to press */
const answer = async (re, what) => { const q = page.locator("#same-name"); const seen = await until(() => q.isVisible().catch(() => false), re ? 6 : 2);
  if (!re) { check(what + ": no question", !seen); return; } check(what + ": asks", !!seen); if (!seen) return; mkdirSync("out", { recursive: true }); await page.screenshot({ path: "out/samename.png" }); await page.locator("#same-name button", { hasText: re }).first().click(); };
const pick = async (files, re, what) => { const paths = files.map(([n, c]) => { writeFileSync("samename/a/" + n, png(...c)); return "samename/a/" + n; });
  await page.mouse.click(700, 843); const p = page.waitForEvent("filechooser", { timeout: 5000 });
  await t.py("w = bpy.context.window_manager.windows[0]; a = max(w.screen.areas, key=lambda a: a.width * a.height); a.type = 'IMAGE_EDITOR'\nwith bpy.context.temp_override(window=w, area=a, region=next(x for x in a.regions if x.type == 'WINDOW')): r = str(bpy.ops.image.open('INVOKE_DEFAULT'))");
  const fc = await p; await page.mouse.move(700, 400); await wait(200); await fc.setFiles(paths); await answer(re, what); await wait(3500); return imgs(); };
let v = await pick([["BaseColor.png", RED], ["Normal.png", GREEN]], null, "first set"); check("first set loaded", near(v["BaseColor.png"], RED) && near(v["Normal.png"], GREEN), v);
v = await pick([["BaseColor.png", RED]], null, "the same file again"); check("the same file again: nothing new", Object.keys(v).length === 2 && near(v["BaseColor.png"], RED), v);
v = await pick([["BaseColor.png", BLUE], ["Normal.png", YEL]], /Keep both/, "second set"); check("second set: both are there", Object.keys(v).length === 4 && near(v["BaseColor.png"], RED) && near(v["Normal.png"], GREEN) && near(v["BaseColor.png.001"], BLUE) && near(v["Normal.png.001"], YEL), v);
check("all packed (survive a reload)", Object.values(v).every((x) => x[3]), v);
v = await pick([["BaseColor.png", GREEN]], /BaseColor\.png\.001/, "second one painted further"); check("only the chosen one is replaced", Object.keys(v).length === 4 && near(v["BaseColor.png"], RED) && near(v["BaseColor.png.001"], GREEN), v);
v = await pick([["BaseColor.png", YEL]], /Replace .BaseColor\.png.$/, "first one painted further"); check("the first one replaced", Object.keys(v).length === 4 && near(v["BaseColor.png"], YEL) && near(v["BaseColor.png.001"], GREEN), v);
/* a saved project keeps relative paths */
await t.py("os.makedirs('/tmp/websave', exist_ok=True); r = str(bpy.ops.wm.save_as_mainfile(filepath='/tmp/websave/p.blend'))"); await wait(1500);
await t.py("i = bpy.data.images['BaseColor.png.001']; i.filepath = bpy.path.relpath(i.filepath); r = i.filepath"); await wait(1000);
v = await pick([["BaseColor.png", RED]], /BaseColor\.png\.001/, "relative path"); check("relative path: the chosen one is replaced", Object.keys(v).length === 4 && near(v["BaseColor.png"], YEL) && near(v["BaseColor.png.001"], RED), v);
/* after a restore the picture is only packed in the .blend, the file is gone */
await t.py("import shutil; shutil.rmtree('/uploads', ignore_errors=True); r = 1"); await wait(1500);
v = await pick([["BaseColor.png", BLUE]], /Keep both/, "after a restore"); check("after a restore: the old one stays", near(v["BaseColor.png"], YEL) && Object.values(v).some((x) => near(x, BLUE)), v);
const drop = async (n, rgb, re, what) => { await page.evaluate(([n, d]) => { const dt = new DataTransfer(); dt.items.add(new File([new Uint8Array(d)], n, { type: "image/png" })); const c = document.getElementById("canvas"); for (const e of ["dragenter", "dragover", "drop"]) c.dispatchEvent(new DragEvent(e, { dataTransfer: dt, bubbles: true, cancelable: true, clientX: 700, clientY: 400 })); }, [n, [...png(...rgb)]]); await answer(re, what); await wait(3000); return imgs(); };
v = await drop("Normal.png", RED, /Keep both/, "dropped"); check("dropped: the old one stays", near(v["Normal.png"], GREEN) && Object.keys(v).length === 6, v);
v = await drop("other.png", RED, null, "other name"); check("other name loaded", near(v["other.png"], RED), v);
/* a new project does not know the old pictures */
await t.py("bpy.ops.wm.read_homefile(use_empty=False); r = 1"); await wait(2500);
v = await drop("Normal.png", BLUE, null, "new project"); check("new project: loaded without a question", near(v["Normal.png"], BLUE), v);
await finish("samename");
