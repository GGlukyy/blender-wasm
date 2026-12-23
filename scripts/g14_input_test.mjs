// G14 input audit (docs/INPUT_AUDIT.md): synthetic Pencil / finger / keyboard sequences. The canvas' MouseEvents are recorded (what the
// page tells Blender) and a small modal operator logs what Blender got.
import { newTab, url, wait, until, check, finish } from "./g13_lib.mjs";
const t = await newTab(), { page } = t; await t.go(url("touch=1&autosave=900&restore=no")); await wait(2500); await t.input(); await page.keyboard.press("Escape"); await wait(500);
await page.evaluate(() => {
  const c = document.getElementById("canvas"); window.__M = []; window.__K = [];
  for (const n of ["mousedown", "mouseup", "mousemove"]) c.addEventListener(n, (e) => window.__M.push([n.slice(5), e.button, Math.round(e.clientX), Math.round(e.clientY), e.buttons, (e.shiftKey ? "S" : "") + (e.ctrlKey ? "C" : "")]), true);
  for (const n of ["keydown", "keyup"]) window.addEventListener(n, (e) => { if (!e.isTrusted) window.__K.push(n.slice(3) + " " + e.code); });
  window.P = (type, id, kind, x, y, o = {}) => c.dispatchEvent(new PointerEvent("pointer" + type, { pointerId: id, pointerType: kind, clientX: x, clientY: y, pressure: type === "up" ? 0 : 0.5, bubbles: true, cancelable: true, ...o }));
  c.setPointerCapture = () => {}; c.releasePointerCapture = () => {};
  window.Z = (ms) => new Promise((r) => setTimeout(r, ms));
});
/* runs in the page, returns the recorded mouse events (moves only with all=true) */
const seq = async (body, all = false) => { const r = await page.evaluate(async ([b, a]) => { window.__M.length = 0; await new Function("P", "Z", "return (async () => {" + b + "})()")(window.P, window.Z); await window.Z(250); return window.__M.filter((m) => a || m[0] !== "move"); }, [body, all]); await wait(150); return r; };
const s = (r) => r.map((m) => m[0] + m[1] + "@" + m[2] + "," + m[3]).join(" ");
const V = await page.evaluate(() => { const M = window.Module, a = new Int32Array(M.HEAPU8.buffer, M._blender_web_viewport_rects(), 33); return [a[1], a[2], a[3], a[4]]; });
const X = Math.round((V[0] + V[2]) / 2) - 150, Y = Math.round((V[1] + V[3]) / 2) + 60; let r;
const at = (b) => b.replace(/\bX\b/g, X).replace(/\bY\b/g, Y);

/* #2 cancel is not a click */
r = await seq(at(`P("down",1,"touch",X,Y); await Z(40); P("cancel",1,"touch",X,Y);`)); check("#2 cancelled palm touch does not click", r.length === 0, s(r));
const mt = () => page.evaluate(() => window.__multiTaps || 0); let m0 = await mt();
r = await seq(at(`P("down",1,"touch",X,Y); P("down",2,"touch",X+200,Y); await Z(20); P("cancel",2,"touch",X+200,Y); await Z(20); P("up",1,"touch",X,Y);`)); check("#2 a tap with a cancelled palm does not undo", (await mt()) === m0);
r = await seq(at(`P("down",1,"touch",X,Y); await Z(30); P("up",1,"touch",X,Y);`)); check("a normal tap still clicks", s(r) === `down0@${X},${Y} up0@${X},${Y}`, s(r));
/* #3 buttons are released */
const net = (q) => { const d = {}; for (const m of q) if (m[0] === "down") d[m[1]] = 1; else if (m[0] === "up") delete d[m[1]]; return Object.keys(d).join(); };
r = await seq(at(`P("down",1,"touch",X,Y); await Z(90); P("move",1,"touch",X+20,Y); await Z(30); P("move",1,"touch",X+40,Y); await Z(30); P("down",2,"pen",X+100,Y); await Z(30); P("move",2,"pen",X+120,Y); await Z(30); P("up",2,"pen",X+120,Y); P("up",1,"touch",X+40,Y);`));
check("#3 finger orbit, then Pencil: nothing stays pressed, orbit ends before the stroke", net(r) === "" && /up1@.*down0@/.test(s(r)), s(r));
r = await seq(at(`P("down",1,"pen",X,Y); await Z(30); P("move",1,"pen",X+10,Y); for (const i of [2,3,4]) P("down",i,"touch",X-100+i*60,Y+80); await Z(30); P("move",1,"pen",X+30,Y); P("up",1,"pen",X+30,Y); for (const i of [2,3,4]) P("up",i,"touch",X-100+i*60,Y+80);`));
check("#3 three palm contacts during a stroke: the stroke goes on and ends", s(r) === `down0@${X},${Y} up0@${X + 30},${Y}`, s(r));
r = await seq(at(`P("down",1,"pen",X,Y); await Z(30); P("move",1,"pen",X+10,Y); P("down",2,"touch",X+200,Y+90); await Z(20); window.dispatchEvent(new Event("blur")); await Z(30); P("up",1,"pen",X+10,Y); P("up",2,"touch",X+200,Y+90);`)); check("#3 focus lost with a palm on the glass: the stroke ends at the Pencil", s(r) === `down0@${X},${Y} up0@${X + 10},${Y}`, s(r));
r = await seq(at(`P("down",1,"pen",X,Y); await Z(30); P("move",1,"pen",X+10,Y); window.dispatchEvent(new Event("blur")); await Z(30); P("up",1,"pen",X+10,Y);`)); check("#3 focus lost during a stroke: released", net(r) === "" && r.filter((m) => m[0] === "up").length === 1, s(r));
/* #8 order of tap and the next stroke */
r = await seq(at(`P("down",1,"touch",X,Y); await Z(10); P("up",1,"touch",X,Y); await Z(35); P("down",2,"pen",X+100,Y); await Z(30); P("move",2,"pen",X+130,Y); await Z(60); P("up",2,"pen",X+130,Y);`));
check("#8 stroke right after a tap: tap finished first, stroke not cut", s(r) === `down0@${X},${Y} up0@${X},${Y} down0@${X + 100},${Y} up0@${X + 130},${Y}`, s(r));
r = await seq(at(`P("down",1,"touch",X,Y); await Z(8); P("up",1,"touch",X,Y); await Z(35); P("down",1,"touch",X,Y); await Z(20); P("up",1,"touch",X,Y);`)); check("#8 fast double tap: down up down up", r.map((m) => m[0]).join(" ") === "down up down up", s(r));
/* #9 the last point */
r = await seq(at(`P("down",1,"pen",X,Y); await Z(30); P("move",1,"pen",X+30,Y); await Z(20); P("up",1,"pen",X+90,Y);`), true); check("#9 the end of a fast flick is drawn", r.some((m) => m[0] === "move" && m[2] === X + 90) && r.at(-1)[2] === X + 90, s(r));

/* what Blender gets */
await t.py(`class G14(bpy.types.Operator):
    bl_idname = 'wm.g14'; bl_label = 'g14'; L = []
    def modal(self, c, e):
        if e.type == 'F19': return {'FINISHED'}
        if e.type in {'MOUSEMOVE', 'INBETWEEN_MOUSEMOVE', 'LEFTMOUSE', 'TIMER'} or e.value == 'PRESS': G14.L.append([e.type, e.value, round(e.pressure, 2), e.is_tablet, e.mouse_x, ('S' if e.shift else '') + ('C' if e.ctrl else ''), round(e.tilt[0], 2)])
        return {'RUNNING_MODAL'}
    def invoke(self, c, e): G14.L.clear(); c.window_manager.modal_handler_add(self); return {'RUNNING_MODAL'}
bpy.utils.register_class(G14)`);
const OV = "w = bpy.context.window_manager.windows[0]; a = [a for a in w.screen.areas if a.type == 'VIEW_3D'][0]\nov = dict(window=w, area=a, region=[r for r in a.regions if r.type == 'WINDOW'][0])\n";
const log = async (body) => { await t.py(OV + "with bpy.context.temp_override(**ov): bpy.ops.wm.g14('INVOKE_DEFAULT')"); await wait(300); await seq(at(body)); await wait(200); const l = await t.py("r = bpy.types.WM_OT_g14.L if hasattr(bpy.types, 'WM_OT_g14') and hasattr(bpy.types.WM_OT_g14, 'L') else [c for c in bpy.types.Operator.__subclasses__() if c.__name__ == 'G14'][0].L"); await page.evaluate(() => { for (const n of ["keydown", "keyup"]) window.dispatchEvent(new KeyboardEvent(n, { code: "F19", key: "F19", bubbles: true })); }); await wait(300); return l || []; };
/* #1: the whole stroke arrives within one Blender frame. (a modal is running → "penmodal" sends no press, so use moves + ask through a paint-like press below) */
let l = await log(`window.Module.__noModal = 1; const f = window.Module._blender_web_modal_running; window.Module._blender_web_modal_running = () => 0; P("down",1,"pen",X,Y,{pressure:0.1,tiltX:45}); for (let i=1;i<=6;i++) P("move",1,"pen",X+i*10,Y,{pressure:0.1+i*0.12,tiltX:45}); P("up",1,"pen",X+60,Y); window.Module._blender_web_modal_running = f;`);
const mv = l.filter((e) => /MOUSEMOVE/.test(e[0]) && e[4] > X + 5), pr = mv.map((e) => e[2]);
check("#1 every move has its own pressure", pr.length >= 5 && pr.every((p, i) => Math.abs(p - (0.1 + (i + 1) * 0.12)) < 0.03), l);
check("#1 press at the touch point, press and all moves are Pencil events with tilt", l.filter((e) => e[0] === "LEFTMOUSE" && e[1] === "PRESS").every((e) => e[3] && Math.abs(e[2] - 0.1) < 0.03 && e[4] === X) && mv.every((e) => e[3] && Math.abs(e[6] - 0.5) < 0.05), l.filter((e) => e[0] === "LEFTMOUSE"));
/* #4 hardware modifiers */
await page.keyboard.down("Shift"); l = await log(`const f = window.Module._blender_web_modal_running; window.Module._blender_web_modal_running = () => 0; P("down",1,"touch",X,Y,{shiftKey:true}); await Z(20); P("up",1,"touch",X,Y,{shiftKey:true}); await Z(150); window.Module._blender_web_modal_running = f;`); await page.keyboard.up("Shift");
check("#4 hardware Shift + tap", l.some((e) => e[0] === "LEFTMOUSE" && e[1] === "PRESS" && e[5] === "S"), l.filter((e) => e[0] === "LEFTMOUSE"));
await page.keyboard.down("Meta"); l = await log(`const f = window.Module._blender_web_modal_running; window.Module._blender_web_modal_running = () => 0; P("down",1,"pen",X,Y,{metaKey:true}); await Z(20); P("up",1,"pen",X,Y,{metaKey:true}); await Z(150); window.Module._blender_web_modal_running = f;`); await page.keyboard.up("Meta");
check("#4 Cmd + Pencil = Ctrl", l.some((e) => e[0] === "LEFTMOUSE" && e[1] === "PRESS" && e[5] === "C"), l.filter((e) => e[0] === "LEFTMOUSE"));
/* the key alone, without a click in between: a click would hide a stuck Ctrl */
await page.keyboard.down("Meta"); await seq(at(`P("down",1,"pen",X,Y,{metaKey:true}); await Z(20); P("up",1,"pen",X,Y,{metaKey:true}); await Z(150);`)); await page.keyboard.up("Meta"); await wait(200);
{ await t.py(OV + "with bpy.context.temp_override(**ov): bpy.ops.wm.g14('INVOKE_DEFAULT')"); await wait(300); await page.keyboard.press("k"); await wait(300); const q = await t.py("r = [c for c in bpy.types.Operator.__subclasses__() if c.__name__ == 'G14'][0].L"); await page.evaluate(() => { for (const n of ["keydown", "keyup"]) window.dispatchEvent(new KeyboardEvent(n, { code: "F19", key: "F19", bubbles: true })); }); await wait(300);
  check("#4 Ctrl is gone when Cmd is let go", (q || []).some((e) => e[0] === "K" && e[5] === ""), (q || []).filter((e) => e[0] === "K")); }
await seq(at(`P("down",1,"touch",X,Y); await Z(20); P("up",1,"touch",X,Y);`)); l = await log(`const f = window.Module._blender_web_modal_running; window.Module._blender_web_modal_running = () => 0; P("down",1,"touch",X,Y); await Z(20); P("up",1,"touch",X,Y); await Z(150); window.Module._blender_web_modal_running = f;`);
check("#4 no modifier is left afterwards", l.filter((e) => e[0] === "LEFTMOUSE").every((e) => e[5] === ""), l.filter((e) => e[0] === "LEFTMOUSE"));
/* #7 a key that picks a brush is not a modal operator */
await t.py("bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(); bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=2)\n" + OV + "with bpy.context.temp_override(**ov): bpy.ops.object.mode_set(mode='SCULPT'); bpy.ops.view3d.view_axis(type='FRONT'); bpy.ops.view3d.view_selected()"); await wait(2500);
await page.mouse.move(X, Y); await page.keyboard.press("g"); await wait(1500);
r = await seq(at(`P("down",1,"pen",X,Y,{pressure:0.8}); for (let i=1;i<=10;i++) { await Z(16); P("move",1,"pen",X+i*6,Y,{pressure:0.8}); } P("up",1,"pen",X+60,Y);`)); check("#7 the Pencil draws after G picked a Sculpt brush", s(r).startsWith(`down0@${X},${Y}`) && r.length === 2, s(r));
await wait(800); await t.py(OV + "with bpy.context.temp_override(**ov): bpy.ops.object.mode_set(mode='OBJECT')"); await wait(500);
/* #5 second finger during a modal operator */
await t.py("bpy.context.view_layer.objects.active.location = (0, 0, 0)"); await page.mouse.move(X, Y); await page.keyboard.press("g"); await wait(500);
r = await seq(at(`P("down",1,"touch",X,Y); await Z(20); P("move",1,"touch",X+20,Y); await Z(20); P("down",2,"touch",X+300,Y+200); await Z(20); P("move",2,"touch",X+301,Y+200); await Z(20); P("up",2,"touch",X+301,Y+200); await Z(150); P("move",1,"touch",X+40,Y); await Z(40);`), true);
check("#5 second finger during G: no jump, no confirm", !r.some((m) => m[0] === "down") && r.every((m) => m[2] <= X + 60 && Math.abs(m[3] - Y) < 40) && (await page.evaluate(() => window.Module._blender_web_modal_running())) === 1, s(r));
await seq(at(`P("up",1,"touch",X+40,Y);`)); await page.keyboard.press("Escape"); await wait(300);
/* box select: press at the start point, before the first move */
await page.mouse.move(X, Y); await page.keyboard.press("b"); await wait(500);
r = await seq(at(`P("down",1,"touch",X,Y); await Z(6); P("move",1,"touch",X+30,Y+10); await Z(6); P("move",1,"touch",X+60,Y+30); await Z(200); P("up",1,"touch",X+60,Y+30);`), true); { const i = r.findIndex((m) => m[0] === "down"), mvs = r.findIndex((m) => m[0] === "move" && m[4] === 1);
check("#8 box select starts where the finger went down", i >= 0 && r[i][2] === X && r[i][3] === Y && (mvs < 0 || mvs > i) && net(r) === "", s(r)); }
await page.keyboard.press("Escape"); await wait(200);
/* #6 */
await page.evaluate(() => { window.__K.length = 0; }); await page.keyboard.down("Meta"); await page.keyboard.down("a"); await wait(100); await page.evaluate(() => window.dispatchEvent(new Event("blur"))); await wait(100);
const k = await page.evaluate(() => window.__K.join(",")); await page.keyboard.up("a"); await page.keyboard.up("Meta"); check("#6 Cmd+Tab does not leave Ctrl pressed", /down ControlLeft.*up ControlLeft/.test(k), k);
/* #11 Czech QWERTZ */
const key = (o) => page.evaluate(async (p) => { const c = document.getElementById("canvas"); c.focus(); }, o);
await key(); await page.keyboard.press("Escape"); await t.py("bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0))"); await wait(500); await page.mouse.move(X, Y);
const cdp = await page.context().newCDPSession(page); /* trusted events with a code and a key that do not belong together, like another layout */
const kd = async (code, kk, vk, mods = 0) => { for (const type of ["keyDown", "keyUp"]) await cdp.send("Input.dispatchKeyEvent", { type, code, key: kk, windowsVirtualKeyCode: vk, modifiers: mods, ...(type === "keyDown" && !mods ? { text: kk } : {}) }); await wait(120); };
await kd("KeyG", "g", 71); await wait(300); await kd("KeyX", "x", 88); await kd("Slash", "-", 189); await kd("Digit2", "2", 50); await page.keyboard.press("Enter"); await wait(400);
let v = await t.py("r = [round(x, 3) for x in bpy.context.view_layer.objects.active.location]"); check("#11 G X -2 on a Czech keyboard", !!v && v[0] === -2, v);
const xray = () => t.py("r = [a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == 'VIEW_3D'][0].spaces[0].shading.show_xray"); const x0 = await xray();
await kd("KeyY", "z", 90); await page.keyboard.press("Escape"); await wait(400); await page.mouse.move(X, Y); await page.keyboard.down("Alt"); await kd("KeyY", "z", 90, 1); await page.keyboard.up("Alt"); await wait(500); check("#11 Alt+Z on a Czech keyboard = X-Ray", (await xray()) !== x0);
/* #10 dead key */
l = await log(`window.dispatchEvent(new KeyboardEvent("keydown", { code: "Equal", key: "Dead", bubbles: true }));`); check("#10 a dead key is not '='", !l.some((e) => e[0] === "EQUAL"), l);
await finish("g14_input");
