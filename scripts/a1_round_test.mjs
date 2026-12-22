// A1 matrix, web part: the project made by desktop Blender (a1proj/) is copied into the browser storage, opened, dumped (every RNA
// property, a1_round_dump.py) and saved in all the ways the web has. Files come back to out/a1/ for desktop Blender (a1_round_win.sh).
import { readFileSync, writeFileSync, readdirSync, statSync, mkdirSync, rmSync } from "node:fs";
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs";
const t = await newTab(), { page } = t, H = "/opfs/home/a1";
rmSync("out/a1", { recursive: true, force: true }); mkdirSync("out/a1", { recursive: true });
const files = []; const walk = (d) => { for (const n of readdirSync("a1proj" + d)) if (statSync("a1proj" + d + "/" + n).isDirectory()) walk(d + "/" + n); else files.push(d + "/" + n); }; walk("");
await t.go(url("autosave=900&restore=no")); await wait(3000); await t.input(); await page.keyboard.press("Escape");
await t.py(`for d in ${JSON.stringify([...new Set(files.map((f) => f.replace(/\/[^/]*$/, "")))])}: os.makedirs('${H}' + d, exist_ok=True)`);
for (const f of files) await page.evaluate(([p, b]) => window.__fsw(p, Uint8Array.from(atob(b), (c) => c.charCodeAt(0))), ["/tmp/a1in", readFileSync("a1proj" + f).toString("base64")]).then(() => t.py(`import shutil; shutil.copyfile('/tmp/a1in', '${H + f}')`)); /* by Python: a file the page writes into the browser storage cannot be renamed later (WasmFS JS API; the page itself never does it) */
const get = async (p, out) => { const b = await page.evaluate((x) => { try { const d = window.Module.FS.readFile(x); let s = ""; for (let i = 0; i < d.length; i += 32768) s += String.fromCharCode(...d.subarray(i, i + 32768)); return btoa(s); } catch (e) { return null; } }, p); if (b) writeFileSync("out/a1/" + out, Buffer.from(b, "base64")); return !!b; };
const dump = readFileSync("a1_round_dump.py").toString("base64");
const open = async (p) => { const r = await t.py(`bpy.ops.wm.open_mainfile(filepath='${p}'); r = [len(bpy.data.objects), bpy.data.filepath]`, 90); await wait(1500); return r; };
const sums = async () => t.py(`import base64; os.environ['A1_OUT'] = '/tmp/a1dump.txt'; exec(compile(base64.b64decode('${dump}').decode(), 'dump', 'exec'), {'__name__': 'a1'}); r = os.path.getsize('/tmp/a1dump.txt')`, 180);
let r = await open(H + "/scene.blend"); check("the desktop project opens", !!r && r[0] > 20, r);
/* save first (the dump steps through frames), each variant from a fresh open */
r = await t.py("r = str(bpy.ops.wm.save_mainfile())", 60); check("Ctrl+S", /FINISHED/.test(r || ""), r); check("got it", await get(H + "/scene.blend", "ctrls.blend"));
await open(H + "/scene.blend"); r = await t.py(`r = str(bpy.ops.wm.save_as_mainfile(filepath='${H}/lib/moved.blend', compress=True))`, 60); check("Save As into another folder", /FINISHED/.test(r || ""), r); check("got it", await get(H + "/lib/moved.blend", "moved.blend"));
await open(H + "/scene.blend"); await t.py("bpy.ops.ed.undo_push(message='x')"); await wait(800); check("autosave", await t.hide()); check("got it", await get("/opfs/home/_autosave.blend", "autosave.blend"));
r = await t.py("bpy.ops.wm.recover_auto_save(filepath='/opfs/home/_autosave.blend'); r = bpy.data.filepath", 90); check("the autosave opens, with the original path", r === H + "/scene.blend", r); await wait(1500);
r = await t.py("r = str(bpy.ops.wm.save_mainfile())", 60); check("saved again after the recovery", /FINISHED/.test(r || ""), r); check("got it", await get(H + "/scene.blend", "again.blend"));
await open(H + "/scene.blend"); r = await sums(); check("dump of the file on the web", r > 1e6, r); check("got it", await get("/tmp/a1dump.txt", "web.txt"));
check("no Python error", !t.lines.some((l) => /^Traceback/.test(l)));
await finish("a1_round_web");
