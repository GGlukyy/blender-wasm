// G13.4–G13.7: work offered but not opened is kept (3 set-aside autosaves, File menu); two tabs do not share one autosave;
// a failing autosave shows a red bar with a download; a restore does not replace what was made in the first seconds; real time in the banner.
import { newTab, url, wait, until, check, finish, ctx } from "./g13_lib.mjs";
const U = (r, x) => url("autosave=900&restore=" + r + (x ? "&" + x : ""));
const inFile = (t, f) => t.py(`with bpy.data.libraries.load('/opfs/home/${f}') as (a, b): r = sorted(o for o in a.objects if o.startswith('G13'))`);
const a = await newTab(() => { if (/g13early/.test(location.search)) window.__BARGS.push("--python-expr", `import bpy
def _e(): bpy.ops.object.add(location=(1,2,3)); bpy.context.object.name='G13_EARLY'; bpy.ops.ed.undo_push(message='g13')
bpy.app.timers.register(_e, first_interval=1.5)`); });

/* G13.4 */
await a.go(U("no")); await a.edit("G13_LOST"); check("session 1 autosaved", await a.hide());
await wait(61000); /* the banner shows minutes: the time of the save, not of the start */
await a.go(U("ask")); check("session 2: offered", await until(() => a.saw(/^RESTORE_OFFER/), 15));
await a.page.keyboard.press("Escape"); await a.edit("G13_SMALL"); check("session 2 autosaved", await a.hide());
await a.go(U("no")); let h = await a.home(), old = (h || []).filter((f) => f.startsWith("_autosave_old_"));
check("session 3: the work nobody opened is still there", old.length === 1 && ((await inFile(a, old[0])) || []).includes("G13_LOST"), h);
check("its name has the time of the save", !!old[0] && Date.now() - new Date(old[0].replace(/^.*_(\d{4})(\d\d)(\d\d)_(\d\d)(\d\d)(\d\d)\.blend$/, "$1-$2-$3T$4:$5:$6")) > 60000, old[0]);
const ops = await a.py(`import io, contextlib
class L:
    def __init__(s, o): s.o = o
    def __getattr__(s, n): return s
    def __setattr__(s, n, v):
        if n == 'filepath': s.o.append(v)
        object.__setattr__(s, n, v)
    def __call__(s, *x, **k): return s
o = []
class M: layout = L(o)
for f in bpy.types.TOPBAR_MT_file._dyn_ui_initialize():
    if f.__name__ == '_file_menu_restore': f(M, bpy.context)
r = o`);
check("File menu lists both", Array.isArray(ops) && ops.some((p) => p.endsWith("_autosave_prev.blend")) && ops.some((p) => p.endsWith(old[0] || "?")), ops);
await a.py(`bpy.ops.wm.recover_auto_save(filepath='/opfs/home/${old[0]}')`); await wait(1500);
const st = await a.py("r = [bpy.data.filepath, bpy.data.is_dirty, sorted(o.name for o in bpy.data.objects if o.name.startswith('G13'))]");
check("opening it works", !!st && st[0] === "" && st[1] === true && st[2].includes("G13_LOST"), st);
/* restored work lives on in the new autosave: no copy is set aside */
check("session 3 autosaved", await a.hide());
await a.go(U("auto")); await until(() => a.saw(/^WEB_RESTORED/), 15); await wait(1000);
check("session 4 restored", ((await a.objs()) || []).includes("G13_LOST")); check("session 4 autosaved", await a.hide());
await a.go(U("no")); const h2 = await a.home(); const n2 = (h2 || []).filter((f) => f.startsWith("_autosave_old_")).length;
for (let i = 0; i < 3; i++) { await a.edit("G13_N" + i); await a.hide(); await wait(1100); await a.go(U("no")); }
const h3 = await a.home(); check("restored work is not set aside, at most 8 are kept", n2 === 2 && (h3 || []).filter((f) => f.startsWith("_autosave_old_")).length === 5, { h2, h3 });

/* G13.7 */
await a.edit("G13_PREV"); await a.hide(); await a.go(U("auto", "g13early=1")); await wait(9000);
const o7 = await a.objs(); check("work of the first seconds is not replaced by the restore", (o7 || []).includes("G13_EARLY") && !a.saw(/^WEB_RESTORED/) && a.saw(/^RESTORE_OFFER/), o7);
await a.page.keyboard.press("Escape");

/* G13.6 */
const DIR = "/opfs/home/_autosave.blend@"; /* writing the temp file fails, like a full disk */
await a.py(`p = '${DIR}'\nif os.path.isfile(p): os.remove(p)\nos.mkdir(p)`);
check("one failure: no bar yet", (await a.edit("G13_F")) !== undefined && !(await a.hide()) && (await a.page.locator("#autosave-bad").count()) === 0);
await a.hide(); check("failing autosave: red bar", await until(() => a.page.locator("#autosave-bad").isVisible().catch(() => false), 10));
const dl = a.page.waitForEvent("download", { timeout: 20000 }).catch(() => null);
await a.page.locator("#autosave-copy").click({ timeout: 3000 }).catch(() => {});
const d = await dl; check("the bar downloads a copy", !!d && /\.blend$/.test(d.suggestedFilename()), d && d.suggestedFilename());
await a.py(`os.rmdir('${DIR}')`); await a.edit("G13_G"); await a.hide();
check("the bar goes when the autosave works again", await until(async () => (await a.page.locator("#autosave-bad").count()) === 0, 5) && a.saw(/^WEB_AUTOSAVE_OK/));

/* G13.5 */
await a.edit("G13_TAB1"); const s1 = await a.hide();
const b = await newTab(); await b.go(U("no")); await b.edit("G13_TAB2"); const s2 = await b.hide(); await a.edit("G13_TAB1B"); const s3 = await a.hide();
const h5 = await b.home(); check("both tabs autosaved", s1 && s2 && s3, h5);
check("the 2nd tab has its own file", (h5 || []).includes("_autosave.blend") && h5.includes("_autosave_2.blend"), h5);
const f1 = await inFile(b, "_autosave.blend"), f2 = await inFile(b, "_autosave_2.blend");
check("each file has its own tab's work", Array.isArray(f1) && f1.includes("G13_TAB1B") && !f1.includes("G13_TAB2") && Array.isArray(f2) && f2.includes("G13_TAB2"), { f1, f2 });
/* both die; the next start offers the newest, the other one stays */
await b.edit("G13_TAB2B"); await wait(1100); await b.hide(); await a.page.close(); await b.page.close();
const c = await newTab(); await c.go(U("auto")); await until(() => c.saw(/^WEB_RESTORED/), 15); await wait(1000);
const oc = await c.objs(), hc = await c.home(), olds = (hc || []).filter((f) => f.startsWith("_autosave_old_"));
check("next start: the newest work is restored", (oc || []).includes("G13_TAB2B"), oc);
let other = false; for (const f of olds) other = other || ((await inFile(c, f)) || []).includes("G13_TAB1B");
check("next start: the other tab's work is kept", other, hc);
await finish("g13_autosave");
