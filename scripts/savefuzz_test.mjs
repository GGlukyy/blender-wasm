// Web part of savefuzz_win.sh: every file of savefuzz/ is opened, dumped (every RNA property) and saved, plain and compressed.
import { readFileSync, writeFileSync, readdirSync } from "node:fs";
import { newTab, url, wait, check, finish } from "./g13_lib.mjs";
const t = await newTab(), { page } = t, dump = readFileSync("a1_round_dump.py").toString("base64");
await t.go(url("autosave=900&restore=no")); await wait(3000); await t.input(); await page.keyboard.press("Escape");
const get = async (p, out) => { const b = await page.evaluate((x) => { try { const d = window.Module.FS.readFile(x); let s = ""; for (let i = 0; i < d.length; i += 32768) s += String.fromCharCode(...d.subarray(i, i + 32768)); return btoa(s); } catch (e) { return null; } }, p); if (b) writeFileSync("savefuzz/" + out, Buffer.from(b, "base64")); return !!b; };
for (const f of readdirSync("savefuzz").filter((n) => /^\d+\.blend$/.test(n))) { const n = f.replace(".blend", ""), t0 = Date.now();
  await page.evaluate(([p, b]) => window.__fsw(p, Uint8Array.from(atob(b), (c) => c.charCodeAt(0))), ["/tmp/" + f, readFileSync("savefuzz/" + f).toString("base64")]);
  let r = await t.py(`bpy.ops.wm.open_mainfile(filepath='/tmp/${f}'); r = 1`, 120); const err = r === 1 ? undefined : r; r = await t.py("r = len(bpy.data.objects)"); check(n + " opens", r > 20, [r, err]); await wait(1000);
  r = await t.py(`r = [str(bpy.ops.wm.save_as_mainfile(filepath='/tmp/${n}w.blend', compress=False, relative_remap=False)), str(bpy.ops.wm.save_as_mainfile(filepath='/tmp/${n}z.blend', compress=True, copy=True, relative_remap=False))]`, 120); check(n + " saved 2x", String(r) === "{'FINISHED'},{'FINISHED'}", r);
  check(n + " files", await get(`/tmp/${n}w.blend`, n + "w.blend") && await get(`/tmp/${n}z.blend`, n + "z.blend"));
  r = await t.py(`bpy.ops.wm.open_mainfile(filepath='/tmp/${f}'); r = 1`, 120); await wait(500);
  r = await t.py(`import base64; os.environ['A1_OUT'] = '/tmp/sfdump.txt'; os.environ['A1_NOEVAL'] = '1'; exec(compile(base64.b64decode('${dump}').decode(), 'dump', 'exec'), {'__name__': 'a1'}); r = os.path.getsize('/tmp/sfdump.txt')`, 240); check(n + " dump", r > 1e6, r); await get("/tmp/sfdump.txt", n + "web.txt"); console.log("time", n, Math.round((Date.now() - t0) / 1000));
}
await finish("savefuzz_web");
