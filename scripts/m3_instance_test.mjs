// M3: two Blender tabs. A runs + has unsaved work; B (iPad profile) gets the blocking warning, "Zavřít druhý Blender"
// → A saves into the autosave and leaves for closed.html → B starts and auto-restores A's work.
// PASS line: "M3 PASS" (warning shown, A closed, B restored the marker object).
const { chromium } = await import(process.env.PW || "playwright");
const Q = process.env.Q || "cycles=0&webkit_sim=1&ipad=1";
const br = await chromium.launch({ headless: false, executablePath: process.env.CHROME, args: ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist"] });
const ctx = await br.newContext({ viewport: { width: 1200, height: 800 } });
const lines = [];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const exprA = `import bpy
def _t():
    bpy.ops.mesh.primitive_monkey_add(location=(3, 0, 0)); bpy.context.object.name = 'M3_MARK'; bpy.ops.ed.undo_push(message='M3')
    print('M3A marked dirty', bpy.data.is_dirty, flush=True)
bpy.app.timers.register(_t, first_interval=6.0)`;
const exprB = `import bpy
_n = [0]
def _t():
    _n[0] += 1
    if 'M3_MARK' in bpy.data.objects or _n[0] > 20:
        print('M3B mark', 'M3_MARK' in bpy.data.objects, bpy.data.filepath, flush=True); return None
    return 2.0
bpy.app.timers.register(_t, first_interval=5.0, persistent=True)`;
async function open(tag, expr, extra) {
  const p = await ctx.newPage();
  p.on("console", (m) => { const t = m.text(); if (/M3|RESTORE|WEB_RESTORED|AUTOSAVE|O1D|L6B|abort|Uncaught/.test(t)) lines.push(tag + ": " + t.slice(0, 200)); });
  await p.addInitScript((e) => { window.__BARGS = ["--python-expr", e]; }, expr);
  await p.goto("http://localhost:5173/?" + Q + "&instguard=1" + (extra || ""), { waitUntil: "load" });
  await p.locator("#gpu-ack").check({ timeout: 2000 }).catch(() => {});
  for (let i = 0; i < 120 && !(await p.getByRole("button", { name: /Launch Blender/ }).isEnabled().catch(() => false)); i++) await sleep(500);
  /* M3AUTO=1 (L6b, 13. 12.): B is not clicked — auto-launch (set by A) must start it and hit the same warning */
  if (!(tag === "B" && process.env.M3AUTO)) await p.getByRole("button", { name: /Launch Blender/ }).click();
  return p;
}
const pa = await open("A", exprA);
for (let i = 0; i < 120 && !lines.some((l) => /M3A marked/.test(l)); i++) await sleep(1000);
if (process.env.M3AUTO) await pa.evaluate(() => localStorage.setItem("autolaunch", "1"));
const pb = await open("B", exprB, "&restore=auto");
let warn = false;
for (let i = 0; i < 20 && !(warn = await pb.locator("#inst-warn").isVisible().catch(() => false)); i++) await sleep(500);
await pb.screenshot({ path: "out/m3_warn.png" });
let closedA = false;
if (warn) {
  await pb.getByRole("button", { name: /Zavřít druhý Blender|Close the other Blender/ /* L2: cs or en browser */ }).click();
  for (let i = 0; i < 40 && !(closedA = /closed\.html/.test(pa.url())); i++) await sleep(1000);
}
for (let i = 0; i < 150 && !lines.some((l) => /M3B mark/.test(l)); i++) await sleep(1000);
await pb.screenshot({ path: "out/m3_b.png" });
lines.forEach((l) => console.log(l));
const restored = lines.some((l) => /M3B mark True/.test(l));
console.log(`warn=${warn} closedA=${closedA} (${pa.url().replace(/\?.*/, "")}) restored=${restored}`);
const autoN = lines.filter((l) => /^B: L6B auto-launch$/.test(l)).length;
if (process.env.M3AUTO) console.log(`auto-launch starts in B: ${autoN} (want 1)`);
console.log(warn && closedA && restored && (!process.env.M3AUTO || autoN === 1) ? "M3 PASS" : "M3 FAIL");
await br.close();
