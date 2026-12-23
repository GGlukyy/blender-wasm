// opfx web side: node opfx_test.mjs run|detail. Reads opfx/ (made by desktop), writes out/opfx_web.json (+ out/opfx_detail/*.txt).
import { readFileSync, writeFileSync, readdirSync, mkdirSync, rmSync } from "node:fs";
import { newTab, url, wait, check, finish } from "./g13_lib.mjs";
const mode = process.argv[2], D = "/tmp/opfx", all = JSON.parse(readFileSync("opfx/tasks.json", "utf8")).tasks;
const ids = mode === "detail" ? JSON.parse(readFileSync("opfx/detail.json", "utf8")) : all.map((_, i) => i);
const res = {}; if (mode !== "detail") rmSync("out/opfx_web.json", { force: true }); let start = +(process.env.OPFX_START || 0), t = null; const T0 = Date.now(), b64 = (f) => readFileSync(f).toString("base64");
if (mode === "detail") { rmSync("out/opfx_detail", { recursive: true, force: true }); mkdirSync("out/opfx_detail", { recursive: true }); }
const put = (p, b) => t.page.evaluate(([q, x]) => window.__fsw(q, Uint8Array.from(atob(x), (c) => c.charCodeAt(0))), [p, b]);
while (start < ids.length) {
  t = await newTab(); await t.go(url("autosave=9000&restore=no&mcp=0")); await wait(2000); await t.input(); await t.page.keyboard.press("Escape");
  await t.py(`os.makedirs('${D}', exist_ok=True)`);
  for (const f of readdirSync("opfx")) if (/\.(blend|json)$/.test(f)) await put(D + "/" + f, b64("opfx/" + f));
  await put(D + "/t.py", b64("opfx_test.py"));
  if (process.env.OPFX_ADDONS) { /* installed once, then the page is loaded again: they have to be there and enabled */
    const G = `import json\ng = {'__name__': 'opfx', 'OPFX_ENV': {'OPFX_DIR': '${D}'}}\nexec(compile(open('${D}/t.py').read(), 'opfx_test.py', 'exec'), g)\n`;
    const have = () => t.py("r = sorted(k.split('.')[-1] for k in bpy.context.preferences.addons.keys() if k.startswith('bl_ext.user_default'))");
    if (!start) { await t.py(`os.makedirs('${D}/addons', exist_ok=True)`); for (const f of readdirSync("opfx/addons")) await put(`${D}/addons/${f}`, b64("opfx/addons/" + f));
      const log = await t.py(G + `g['addons']('${D}/addons'); r = g['ADD']['log']`, 300); for (const [k, v] of Object.entries(log || { NONE: "no answer" })) console.log("ADDON", k, v);
      const a = await have(); await wait(15000); await t.page.close(); t = await newTab(); await t.go(url("autosave=9000&restore=no&mcp=0")); await wait(2000); await t.input(); await t.page.keyboard.press("Escape");
      const b = await have(), miss = (a || []).filter((x) => !(b || []).includes(x)); check("the add-ons survive a reload", a && a.length && !miss.length, miss.length ? miss : (b || []).length);
      await t.py(`os.makedirs('${D}', exist_ok=True)`); for (const f of readdirSync("opfx")) if (/\.(blend|json)$/.test(f)) await put(D + "/" + f, b64("opfx/" + f)); await put(D + "/t.py", b64("opfx_test.py")); }
  }
  let cur = null, end = false, last = Date.now(); const got = [];
  t.page.on("console", (m) => { const s = m.text(); let r = /OPFX_TRY (\d+)/.exec(s); if (r) { cur = +r[1]; last = Date.now(); } r = /^OPFX (\d+)\t([\s\S]*)/.exec(s); if (r) { res[r[1]] = r[2]; if (mode === "detail") got.push(+r[1]); cur = null; } if (s.startsWith("OPFX_END")) end = true; t.lines.length = 0; });
  let msgs = 0; t.page.on("console", () => { msgs++; }); const show = setInterval(() => console.log("at", cur, cur !== null ? all[cur][1] : "", Object.keys(res).length, "done,", msgs, "messages", Math.round((Date.now() - T0) / 1000) + " s"), 30000);
  let dead = false; t.page.on("crash", () => { dead = true; }); t.page.on("pageerror", (e) => { if (/unreachable|out of bounds|Aborted|RuntimeError|null function/.test(String(e))) dead = String(e).slice(0, 200); });
  await t.py(`import types, json
g = {'__name__': 'opfx', 'OPFX_ENV': {'OPFX_DIR': '${D}'}}
exec(compile(open('${D}/t.py').read(), 'opfx_test.py', 'exec'), g)
T = json.load(open('${D}/tasks.json'))['tasks']; ids = ${mode === "detail" ? `json.load(open('${D}/detail.json'))` : "range(len(T))"}; st = [${start}]
g['PASS1'] = ${mode === "detail" ? "False" : "True"}; os.makedirs('${D}/d', exist_ok=True)
def tick():
    import time
    t0 = time.time()
    while time.time() - t0 < 1.0 and st[0] < len(ids):
        i = ids[st[0]]; st[0] += 1
        try: g['step'](T, i, ${mode === "detail" ? `'${D}/d'` : "None"})
        except Exception as e: print('OPFX %d\\tHARNESS %s\\t-\\t0' % (i, e), flush=True)
    if st[0] >= len(ids): print('OPFX_END', flush=True); return None
    return 0.01
bpy.app.timers.register(tick, first_interval=0.1, persistent=True)`);
  const fetchDetail = async () => { while (got.length) { const i = got.shift(); const s = await t.page.evaluate((p) => { try { const r = new TextDecoder().decode(window.Module.FS.readFile(p)); window.Module.FS.unlink(p); return r; } catch (e) { return null; } }, `${D}/d/${i}.txt`).catch(() => null); if (s) writeFileSync(`out/opfx_detail/${i}.txt`, s); } };
  while (!end && !dead && Date.now() - last < 90000) { await wait(500); if (mode === "detail") await fetchDetail(); }
  clearInterval(show); if (mode !== "detail") writeFileSync("out/opfx_web.json", JSON.stringify(res)); if (mode === "detail" && !dead) await fetchDetail();
  if (!end) { if (cur === null) { const n = Object.keys(res).length ? ids.indexOf(Math.max(...Object.keys(res).map(Number))) + 1 : 0; console.log("stopped after", n, dead); if (n <= start) break; start = n; } else { res[cur] = dead ? "CRASH" : "HANG"; console.log(res[cur], cur, JSON.stringify(all[cur]), dead); start = ids.indexOf(cur) + 1; } }
  writeFileSync("out/opfx_web.json", JSON.stringify(res)); console.log("progress", Object.keys(res).length, "of", ids.length, Math.round((Date.now() - T0) / 1000) + " s");
  if (end) break; await Promise.race([t.page.close(), wait(5000)]);
}
console.log("WEB_DONE"); await Promise.race([finish("opfx_web"), wait(8000)]); process.exit(0);
