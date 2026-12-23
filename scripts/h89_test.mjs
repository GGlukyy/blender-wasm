// H89: a volume must not flicker while two fingers zoom / pan. Sphere (Quad Sphere like, 56 segments) + Principled Volume + a light, real touch (CDP).
// noise = mean |picture - its blur| inside the sphere, while the gesture runs; orbit (1 finger, a modal operator) is the reference.
import { newTab, url, wait, check, finish, ctx, Q } from "./g13_lib.mjs"; import { mkdirSync, writeFileSync } from "node:fs"; mkdirSync("out/h89", { recursive: true });
const SH = (process.env.SHADING || "MATERIAL,RENDERED").split(","), t = await newTab(), { page } = t; await t.go(url("touch=1&autosave=900&restore=no&perf=1")); await wait(3000); await t.input(); await page.keyboard.press("Escape");
await t.py(`bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
bpy.ops.mesh.primitive_uv_sphere_add(segments=56, ring_count=28, radius=1.6); m = bpy.data.materials.new('V'); n = m.node_tree; n.nodes.remove(n.nodes['Principled BSDF']); v = n.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Density'].default_value = 1.2
n.links.new(v.outputs[0], n.nodes['Material Output'].inputs['Volume']); bpy.context.object.data.materials.append(m); bpy.ops.object.light_add(type='POINT', location=(1.8, -1.6, 1.9)); bpy.context.object.data.energy = 600; bpy.ops.object.select_all(action='DESELECT'); r = 1`, 30);
const box = await page.locator("#canvas").boundingBox(), cdp = await ctx.newCDPSession(page), P = (x, y, id = 0) => ({ x: box.x + x, y: box.y + y, id, radiusX: 4, radiusY: 4, force: 1 });
const touch = (type, pts) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: pts });
/* whole sphere with its outline, blocks of a froxel (8 px) are bigger than the grain of the display: blur 9 px */
const noise = async (b64) => page.evaluate(async (s) => { const i = new Image(); i.src = "data:image/png;base64," + s; await i.decode(); const W = 560, H = 560, g = (f) => { const c = document.createElement("canvas"); c.width = W; c.height = H; const x = c.getContext("2d", { willReadFrequently: true }); x.filter = f; x.drawImage(i, -190, -90); return x.getImageData(20, 20, W - 40, H - 40).data; };
  const a = g("blur(1px)"), b = g("blur(9px)"); let t = 0; for (let k = 0; k < a.length; k += 4) t += Math.abs(a[k] - b[k]) + Math.abs(a[k + 1] - b[k + 1]) + Math.abs(a[k + 2] - b[k + 2]); return t / (a.length / 4) / 3; }, b64);
async function gesture(name, f0, f, n) { /* n steps of 16 ms, a picture every 25 steps; the picture is taken in the middle of the movement */
  await wait(2500); const shots = []; let going = true; await touch("touchStart", f0);
  const w0 = Date.now(), mv = (async () => { for (let i = 1; i <= n; i++) { touch("touchMove", f(i)); const due = w0 + i * 16 - Date.now(); if (due > 0) await wait(due); } going = false; })();
  await wait(500); while (going) { const b = (await page.screenshot({ clip: { x: box.x, y: box.y, width: 1100, height: 780 } })).toString("base64"); if (going) shots.push(b); await wait(150); }
  await mv; const v = []; for (const b of shots) v.push(await noise(b)); await touch("touchEnd", []); if (shots.length) writeFileSync(`out/h89/${name}.png`, Buffer.from(shots[shots.length >> 1], "base64"));
  await wait(3500); const e = (await page.screenshot({ clip: { x: box.x, y: box.y, width: 1100, height: 780 } })).toString("base64"); writeFileSync(`out/h89/${name}_end.png`, Buffer.from(e, "base64"));
  v.sort((a, b) => a - b); const med = v[v.length >> 1] || 0, end = await noise(e); console.log(`H89 ${name} pictures=${v.length} noise median=${med.toFixed(2)} max=${(v.at(-1) || 0).toFixed(2)} at rest=${end.toFixed(2)}`); return { med, end }; }
for (const s of SH) {
  await t.py(`a = max((a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height); s = a.spaces[0]; s.overlay.show_overlays = False; s.show_gizmo = False; s.region_3d.view_perspective = 'PERSP'; s.region_3d.view_distance = 6; s.region_3d.view_location = (0, 0, 0); s.shading.type = '${s}'; r = 1`, 60); await wait(s === SH[0] ? 25000 : 9000);
  const o = await gesture(s + "_orbit", [P(500, 400)], (i) => [P(500 + 60 * Math.sin(i / 30), 400 + 30 * Math.sin(i / 20))], 300);
  const z = await gesture(s + "_pinch", [P(420, 400, 1), P(620, 400, 2)], (i) => { const d = 100 + 14 * Math.sin(i / 25); return [P(520 - d, 400, 1), P(520 + d, 400, 2)]; }, 300);
  const p = await gesture(s + "_pan", [P(420, 400, 1), P(620, 400, 2)], (i) => { const c = 520 + 25 * Math.sin(i / 25); return [P(c - 100, 400, 1), P(c + 100, 400, 2)]; }, 300);
  check(s + ": zoom is as calm as orbit", z.med < o.med * 1.2, [+z.med.toFixed(2), +o.med.toFixed(2)]); check(s + ": pan is as calm as orbit", p.med < o.med * 1.2, [+p.med.toFixed(2), +o.med.toFixed(2)]);
}
check("no Python error", !t.saw(/^Traceback/)); await finish("h89");
