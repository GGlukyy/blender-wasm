// G13.3: another program (desktop Blender, Drive sync) changes a picked folder while the page runs. New files must be seen (list, overwrite
// warning, .blend1), a deleted file is gone, and nothing on disk is replaced silently. An OPFS folder stands in for the picker.
import { newTab, url, wait, check, finish } from "./g13_lib.mjs";
const t = await newTab(), { page } = t; await t.go(url("autosave=900&restore=no")); await t.input();
await page.evaluate(async () => { const root = await navigator.storage.getDirectory(); try { await root.removeEntry("g13", { recursive: true }); } catch (_) {}
  const d = await root.getDirectoryHandle("g13", { create: true }); window.__D = d;
  window.__put = async (p, s) => { const q = p.split("/"); let x = d; while (q.length > 1) x = await x.getDirectoryHandle(q.shift(), { create: true }); const w = await (await x.getFileHandle(q[0], { create: true })).createWritable(); await w.write(s); await w.close(); };
  window.__get = async () => { const o = {}; const walk = async (x, pre) => { for await (const [n, h] of x.entries()) if (h.kind === "directory") await walk(h, pre + n + "/"); else { const f = await h.getFile(); o[pre + n] = f.size < 100 ? await f.text() : f.size; } }; await walk(d, ""); return o; };
  await window.__put("first.txt", "first"); window.showDirectoryPicker = async () => d; });
const mount = async () => { await page.evaluate(() => window.__blenderSaveHook()); await wait(2500); await t.input(); await page.keyboard.press("Escape"); await wait(500); };
const put = (p, s) => page.evaluate(([a, b]) => window.__put(a, b), [p, s]), disk = () => page.evaluate(() => window.__get());
await mount(); check("folder mounted", (await t.py("r = os.listdir('/mnt/g13')") || []).includes("first.txt"));
await put("desktop.blend", "made by desktop"); await put("tex/wood.png", "png");
check("a file made later exists", (await t.py("r = [os.path.exists('/mnt/g13/desktop.blend'), os.path.getsize('/mnt/g13/desktop.blend')]") || [])[1] === 15);
const l = await t.py("r = [sorted(os.listdir('/mnt/g13')), os.listdir('/mnt/g13/tex'), open('/mnt/g13/tex/wood.png').read()]");
check("it is in the list, new folders too", Array.isArray(l) && l[0].includes("desktop.blend") && l[0].includes("tex") && l[1][0] === "wood.png" && l[2] === "png", l);
const s = await t.py("r = str(bpy.ops.wm.save_as_mainfile(filepath='/mnt/g13/desktop.blend', check_existing=False))", 40); await wait(1500);
let d = await disk(); check("saving over it keeps the old one as .blend1", s === "{'FINISHED'}" && d["desktop.blend1"] === "made by desktop" && d["desktop.blend"] > 1000, { s, d });
/* the same with a .blend1 of another program */
await put("b.blend", "B"); await put("b.blend1", "B1");
await t.py("bpy.ops.wm.save_as_mainfile(filepath='/mnt/g13/b.blend', check_existing=False)", 40); await wait(1500);
d = await disk(); check(".blend1 = the version before", d["b.blend1"] === "B" && d["b.blend"] > 1000, d);
/* deleted by another program */
await page.evaluate(async () => { await window.__D.removeEntry("b.blend"); });
check("a deleted file does not exist", (await t.py("r = [os.path.exists('/mnt/g13/b.blend'), 'b.blend' in os.listdir('/mnt/g13')]") || []).join() === "false,false");
const s2 = await t.py("r = str(bpy.ops.wm.save_as_mainfile(filepath='/mnt/g13/b.blend', check_existing=False))", 40); await wait(1500);
d = await disk(); check("saving it again works, the backup stays", s2 === "{'FINISHED'}" && d["b.blend"] > 1000 && d["b.blend1"] === "B", { s2, d });
/* Blender's own work in the folder */
const w = await t.py("os.makedirs('/mnt/g13/out/sub', exist_ok=True)\nl0 = os.listdir('/mnt/g13/out')\nf = open('/mnt/g13/out/sub/a.txt', 'w'); f.write('hello'); f.close()\nf = open('/mnt/g13/out/sub/a.txt'); s = f.read(); f.close()\nos.rename('/mnt/g13/out/sub/a.txt', '/mnt/g13/c.txt'); r = [l0, s, os.listdir('/mnt/g13/out/sub'), os.path.exists('/mnt/g13/c.txt')]"); await wait(800);
d = await disk(); check("folders and files made by Blender", !!w && w[0][0] === "sub" && w[1] === "hello" && w[2].length === 0 && w[3] === true && d["c.txt"] === "hello", { w, c: d["c.txt"] });
await t.py("os.remove('/mnt/g13/c.txt')"); d = await disk(); check("delete", !("c.txt" in d) && (await t.py("r = os.path.exists('/mnt/g13/c.txt')")) === false);
const n = await page.evaluate(async () => { for (let i = 0; i < 300; i++) await window.__put("many/f" + i + ".txt", "x"); return 1; });
const tm = await t.py("import time\nt = time.time(); k = len(os.listdir('/mnt/g13/many')); a = time.time() - t; t = time.time(); [os.path.exists('/mnt/g13/no%d' % i) for i in range(100)]; r = [k, round(a, 3), round((time.time() - t) / 100, 4)]", 60);
check("300 files listed, unknown names answered fast (s, s per name)", !!tm && tm[0] === 300 && tm[1] < 3 && tm[2] < 0.05, tm);
await mount(); check("picked again: same mount", ((await t.py("r = os.listdir('/mnt')")) || []).join() === "g13");
await finish("g13_localdir");
