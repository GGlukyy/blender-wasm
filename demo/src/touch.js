/* Touch + Apple Pencil input for Blender-wasm (iPad Safari).
 *
 * Safari fires compatibility mouse events only for TAPS, never for finger/Pencil drags, and
 * Blender (GHOST_SystemWeb) only listens to mouse events. So we translate Pointer Events into
 * synthetic MouseEvents on the canvas (GHOST reads shift/ctrl/alt from the event flags):
 *
 *   Pencil (pointerType "pen")   = left mouse button (draw / select / transform), hover = mouse move
 *   1 finger drag                = orbit   (middle mouse drag; with sticky Shift = pan)
 *   1 finger tap                 = left click (select)
 *   1 finger long press (0.5 s)  = right click (context menu)
 *   2 fingers drag + pinch       = pan + zoom together (trackpad events via blender_web_touch_nav)
 *   real mouse / trackpad        = untouched (native mouse events)
 *
 * Plus a floating key bar (Esc/Enter/Tab/A/G/R/S/X/Y/Z/Del/Undo/Redo + sticky Shift/Ctrl/Alt) for
 * shortcuts a touch screen has no keyboard for. Shown on touch devices or with ?touch=1;
 * hidden with ?touch=0.
 */

import { sequences } from "./zip.js";
import { telEvent } from "./telemetry.js";

const TAP_MAX_MS = 350;
const TAP_MAX_PX = 8;
const LONG_PRESS_MS = 500;
const MOVE_START_PX = 6;
const GESTURE_START_PX = 10;
/* A drag starts with move+press at the touch-down point and then the current finger position, all in
 * one JS task. Blender takes the press position from the newest move it has already received, so the
 * press landed where the finger is now (6+ px off): a 2–4 px area edge or a small button was missed.
 * Hold the drag moves until Blender has handled the press (60 ms measured OK, journey touchmisc).
 * P5: counted in main loop steps (3 = the press was surely handled), the time is for old builds. */
const PRESS_SETTLE_MS = 60, PRESS_SETTLE_STEPS = 3, PRESS_SETTLE_MAX_MS = 250;
/* A drag in a 3D View waits this long for Blender to highlight a gizmo under the finger; without a gizmo
 * there only a moment, so that a second finger can still start a two-finger gesture (P5). */
const GIZMO_WAIT_MS = 80, ORBIT_WAIT_MS = 35;
/* Top right corner of a 3D View with the navigation gizmo and its buttons, CSS px. */
const NAV_GIZMO_W = 160, NAV_GIZMO_H = 360;
/* Pixels of synthetic Ctrl+MMB drag per e-fold of pinch scale (tuned by feel; sign checked in the
 * test: pinch-out must zoom in). */
const PINCH_PX_PER_LN_IN = 120;
const PINCH_PX_PER_LN_OUT = 210;

/* T9a (iPad: "first touch after idle/sleep is delayed"; PC/sim shows no idle penalty, t9a_wake): first pointer/key
 * input after >= 3 s without input → how long until the main thread's next rAF and until the Blender loop
 * iterates (blender_web_main_steps export). window.__WAKE__ + telemetry event "wake" (?tel=1 session). */
function installWakeProbe() {
  let lastInput = performance.now();
  const probe = () => {
    const now = performance.now(), idle = now - lastInput;
    lastInput = now;
    const M = window.Module;
    if (idle < 3000 || !M || !M._blender_web_main_steps) return;
    const s0 = M._blender_web_main_steps();
    const r = { idle_s: +(idle / 1000).toFixed(1), raf_ms: -1, step_ms: -1, step3_ms: -1, vis: document.visibilityState };
    requestAnimationFrame(() => { r.raf_ms = Math.round(performance.now() - now); });
    const poll = () => {
      const d = M._blender_web_main_steps() - s0, t = Math.round(performance.now() - now);
      if (d >= 1 && r.step_ms < 0) r.step_ms = t;
      if (d >= 3 && r.step3_ms < 0) r.step3_ms = t;   /* event handled + redrawn: ~3 iterations */
      if ((r.step3_ms >= 0 && r.raf_ms >= 0) || t > 5000) {
        (window.__WAKE__ = window.__WAKE__ || []).push(r);
        telEvent("wake", r);
        return;
      }
      setTimeout(poll, 2);
    };
    poll();
  };
  for (const ev of ["pointerdown", "keydown"]) addEventListener(ev, probe, true);
}

export function installTouch(canvas) {
  const qs = new URLSearchParams(location.search);
  installWakeProbe();
  const sticky = { shift: false, ctrl: false, alt: false };
  let updateArmed = () => {};
  const pointers = new Map(); /* id -> {x, y, type, x0, y0, t0} */

  window.__touchDebug = () => ({ mode, pointers: [...pointers.entries()].map(([k, v]) => k + ":" + v.type), modalArmed, penAge: Math.round(performance.now() - lastPen) });
  /* Continuous grab (GHOST asks for Pointer Lock on Wrap/Hide grabs) only makes sense for a real mouse:
   * finger / Pencil drive Blender through synthetic mouse events with absolute coordinates, and a lock
   * would freeze them (value drags, modal pad). */
  let lastPointerType = "mouse";
  for (const ev of ["pointerdown", "pointermove"]) {
    addEventListener(ev, (e) => {
      lastPointerType = e.pointerType;
      /* the lock may have been taken earlier (G with the keyboard) - a finger/Pencil gets it released */
      if (e.pointerType !== "mouse" && document.pointerLockElement) document.exitPointerLock();
    }, true);
  }
  const origLock = Element.prototype.requestPointerLock;
  if (origLock) {
    Element.prototype.requestPointerLock = function (...args) {
      if (lastPointerType !== "mouse") return undefined;
      /* refused locks (window not focused, no user gesture…) reject: not an error for us */
      try {
        const r = origLock.apply(this, args);
        if (r && r.catch) r.catch(() => {});
        return r;
      } catch (_) { return undefined; }
    };
  }
  /* H85: a pointer lock hides the OS cursor, but desktop Blender keeps it visible (warped at the
   * edges) during editing modals (Bevel, Inset, G/R/S…). Draw a software arrow there: lock-start
   * position + movement, wrapped inside the canvas. Value drags (no modal operator) stay hidden. */
  const softCursor = document.createElement("div");
  softCursor.id = "soft-cursor";
  softCursor.style.cssText = "position:fixed;left:0;top:0;width:12px;height:19px;pointer-events:none;z-index:50;display:none;" +
    "background:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='19'%3E%3Cpath d='M.5.5v16l4-4 3 6 2.5-1-3-6h5.5z' fill='%23fff' stroke='%23000'/%3E%3C/svg%3E\")";
  document.body.appendChild(softCursor);
  let mouseX = 0, mouseY = 0, softX = 0, softY = 0;
  const placeSoft = () => {
    const r = canvas.getBoundingClientRect();
    const wrap = (v, a, n) => a + ((((v - a) % n) + n) % n);
    softX = wrap(softX, r.left, r.width); softY = wrap(softY, r.top, r.height);
    softCursor.style.transform = `translate(${softX}px,${softY}px)`;
    softCursor.style.display = document.pointerLockElement === canvas && blenderModal() === 1 ? "block" : "none";
  };
  addEventListener("mousemove", (e) => {
    if (document.pointerLockElement === canvas) { softX += e.movementX; softY += e.movementY; placeSoft(); }
    else { mouseX = e.clientX; mouseY = e.clientY; softCursor.style.display = "none"; }
  }, true);
  document.addEventListener("pointerlockchange", () => {
    if (document.pointerLockElement === canvas) { softX = mouseX; softY = mouseY; }
    placeSoft();
  });
  /* Modal operators started from the key bar (G/R/S/E…): a finger would orbit instead of moving the
   * cursor, so while "armed" one finger is a TRACKPAD (relative cursor move, tap = confirm click). */
  let modalArmed = false;
  let penBtn = 0;           /* button the Pencil holds (barrel button = right) */
  let modalDrag = false;    /* B (box select) needs press-drag-release: pad finger acts as the left button */
  let modalTaps = 1;        /* taps that confirm before the pad switches off (loop cut = 2, knife = until Enter) */
  /* H11b: a modal operator is running (key bar OR hardware keyboard F/G/R/S/E). Pencil down must not press
   * LMB (= confirm at a jumped cursor position, size/transform jumps); it moves the cursor and confirms on lift. */
  let penModal = false;
  window.addEventListener("keydown", (e) => {
    if (!e.isTrusted || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.code === "Escape" || e.code === "Enter") penModal = false;
    else if (/^Key[FGRSE]$/.test(e.code) && !/^(INPUT|TEXTAREA)$/.test(e.target.tagName || "")) penModal = true;
  }, true);
  let curX = innerWidth / 2, curY = innerHeight / 2;   /* last cursor position we sent to Blender */
  window.addEventListener("resize", () => { curX = Math.min(curX, innerWidth - 1); curY = Math.min(curY, innerHeight - 1); });   /* rotation, Split View */
  canvas.addEventListener("mousemove", (e) => { if (e.isTrusted) { curX = e.clientX; curY = e.clientY; } }, true);   /* real mouse/trackpad */
  let padNoMods = false;    /* pad moves/taps must not carry the sticky Ctrl/Shift used to start the operator */
  let padBase = null;       /* {bx, by, px, py} for the current trackpad drag */
  /* K2: during a trackpad drag (modal G/R/S…) every pointermove would redraw the edited mesh and allocate
   * ~1000 GPU buffers/s (docs/MEMORY.md K1) — iPad's GPU process died. P5: with the buffer pool (K3) it is
   * 3/s (nav_perf padmove), so now one move per frame like orbit; `?movecap=33` = the old 30 fps cap. */
  const MOVE_CAP_MS = qs.has("movecap") ? +qs.get("movecap") : 0;
  let padPending = null, padTimer = 0, padLast = 0;
  const flushPad = () => {
    padTimer = 0;
    if (!padPending) return;
    const q = padPending; padPending = null; padLast = performance.now();
    mouse("mousemove", q.x, q.y, 0, q.buttons, {}, true);
  };
  const padMove = (x, y, buttons) => {
    if (!MOVE_CAP_MS) { dragMove(x, y, buttons); return; }
    padPending = { x, y, buttons };
    if (!padTimer) padTimer = setTimeout(flushPad, Math.max(0, MOVE_CAP_MS - (performance.now() - padLast)));
  };
  let held = null, heldTimer = 0;
  const holdMoves = () => {
    const steps = window.Module && window.Module._blender_web_main_steps;
    if (!steps) { heldTimer = setTimeout(flushHeld, PRESS_SETTLE_MS); return; }
    const s0 = steps(), t0 = performance.now();
    const poll = () => {
      if (steps() - s0 >= PRESS_SETTLE_STEPS || performance.now() - t0 >= PRESS_SETTLE_MAX_MS) flushHeld();
      else heldTimer = setTimeout(poll, 4);
    };
    heldTimer = setTimeout(poll, 4);
  };
  const flushHeld = () => {
    clearTimeout(heldTimer); heldTimer = 0;
    const q = held; held = null;
    for (const m of q || []) mouse("mousemove", m.x, m.y, 0, m.buttons, {}, false, true);
  };
  /* T8(b): finger drags (orbit, UI drag) send at most one move per animation frame, like Chrome does
   * for a real mouse. Uncoalesced 120 Hz touch moves halved Blender's frame rate (Solid orbit 28 fps vs
   * 56 fps with a mouse, scripts/nav_perf_win.sh). `?movecoalesce=0` turns it off. */
  const RAF_MOVES = qs.get("movecoalesce") !== "0";
  let rafMove = null, rafId = 0;
  const flushRaf = () => {
    rafId = 0;
    const q = rafMove; rafMove = null;
    if (q) mouse("mousemove", q.x, q.y, 0, q.buttons, q.extra, false, false, true);
  };
  const dragMove = (x, y, buttons, extra = {}) => {
    if (!RAF_MOVES) { mouse("mousemove", x, y, 0, buttons, extra); return; }
    rafMove = { x, y, buttons, extra };
    if (!rafId) rafId = requestAnimationFrame(flushRaf);
  };
  /* G14 #4: the hardware Shift/Ctrl/Alt really held now (Cmd = Ctrl). GHOST takes the modifiers from every mouse event, so without
   * them a finger or Pencil would switch a held Shift off. */
  const hw = { Shift: false, Control: false, Alt: false };
  for (const n of ["keydown", "keyup"]) window.addEventListener(n, (e) => { if (e.isTrusted && e.key in hw) hw[e.key] = n === "keydown"; }, true);
  const pm = { s: false, c: false, a: false };   /* the same from the finger / Pencil event (Cmd never gets to the listener above) */
  window.addEventListener("keyup", (e) => { if (e.key === "Shift") pm.s = false; else if (e.key === "Control") pm.c = false; else if (e.key === "Alt") pm.a = false; }, true);
  window.__touchMods = () => { pm.c = false; };   /* Cmd let go (main.js) */
  const setMods = (e) => { pm.s = e.shiftKey; pm.c = e.ctrlKey || e.metaKey; pm.a = e.altKey; };
  /* G14 #1: the Pencil sample (pressure, tilt) goes into the event itself (screenX/Y, GHOST does not use them otherwise; whole numbers
   * under 2^24, they pass through a float). Blender reads several events per frame: a shared "latest sample" gave all of them the last
   * pressure, and none to the end of a stroke. Decoded in web_tablet_data(), GHOST_SystemWeb.cc. */
  let pen = null;
  const penXY = () => {
    if (!pen) return {};
    const t = (deg) => 256 + Math.round(Math.max(-1, Math.min(1, (deg || 0) / 90)) * 255);
    return { screenX: -1000000 - Math.round(Math.max(0, Math.min(1, pen.pressure || 0)) * 4095), screenY: t(pen.tiltX) + t(pen.tiltY) * 512 };
  };
  const mouse = (type, x, y, button, buttons, extra = {}, fromPad = false, fromHeld = false, fromRaf = false) => {
    if (rafMove && !fromRaf) {   /* a press/release (or other move) must see the latest drag position first */
      cancelAnimationFrame(rafId); rafId = 0;
      if (type === "mousemove") rafMove = null; else flushRaf();
    }
    if (padPending && !fromPad) {   /* anything else (press/release/other move) must see the latest pad position first */
      clearTimeout(padTimer); padTimer = 0;
      if (type === "mousemove") padPending = null; else flushPad();
    }
    if (heldTimer && !fromHeld) {   /* press still settling: keep the moves (a 2D brush stroke needs its curve), send them before anything else */
      if (type === "mousemove") { (held = held || []).push({ x, y, buttons }); return; }
      flushHeld();
    }
    curX = x; curY = y;
    canvas.dispatchEvent(new MouseEvent(type, {
      bubbles: true, cancelable: true, view: window,
      clientX: x, clientY: y, button, buttons,
      shiftKey: !padNoMods && sticky.shift || !!extra.shift || hw.Shift || pm.s,
      ctrlKey: !padNoMods && sticky.ctrl || !!extra.ctrl || hw.Control || pm.c,
      altKey: !padNoMods && sticky.alt || hw.Alt || pm.a,
      ...penXY(),
    }));
  };

  /* A click needs real time between press and release: Blender derives CLICK vs DRAG from the
   * press/release events, and events dispatched in one JS tick can be handled as one batch. */
  let clickRun = null;   /* the release of a click still to come: {x, y, button, down, timer} */
  const clickStep = () => {
    const c = clickRun; if (!c) return;
    clearTimeout(c.timer);
    if (!c.down) { c.down = true; c.timer = setTimeout(clickStep, 70); mouse("mousedown", c.x, c.y, c.button, 1 << c.button); }
    else { clickRun = null; mouse("mouseup", c.x, c.y, c.button, 0); }
  };
  /* G14 #8: the next touch ends a running click first, else its release would cut the new stroke */
  const flushClick = () => { while (clickRun) clickStep(); };
  const click = (x, y, button) => {
    flushClick();
    mouse("mousemove", x, y, 0, 0);
    clickRun = { x, y, button, down: false, timer: setTimeout(clickStep, 20) };
  };

  /* Pencil pressure/tilt for the following mouse events (builds before 23. 12. read the shared blender_web_pen instead). */
  const penData = (active, e) => {
    pen = active ? { pressure: e.pressure, tiltX: e.tiltX, tiltY: e.tiltY } : null;
    const f = window.Module && window.Module._blender_web_pen;
    if (f) f(active ? 1 : 0, active ? (e.pressure || 0) : 0, (e.tiltX || 0) / 90, (e.tiltY || 0) / 90);
  };

  /* Where are the 3D viewports? Published by Blender (wm_web_publish_viewports in wm_draw.cc).
   * Over a viewport finger gestures navigate; over UI regions (properties, outliner, timeline,
   * headers...) one finger is the LEFT mouse button (drag sliders, resize, box select) and two
   * fingers scroll/zoom the editor (middle mouse drag). Unknown (old build) = viewport. */
  /* strict: only a real 3D viewport counts (no 3D View on screen = false instead of true). */
  const inViewport = (x, y, strict = false) => {
    const M = window.Module;
    if (!M || !M._blender_web_viewport_rects || !M.HEAPU8) return true;
    const a = new Int32Array(M.HEAPU8.buffer, M._blender_web_viewport_rects(), 33);
    const n = a[0];
    if (n === 0) return !strict;
    const cr = canvas.getBoundingClientRect(); x -= cr.left; y -= cr.top;   /* Blender's rectangles count from the canvas; iPadOS moves it for the soft keyboard */
    if (M._blender_web_viewport_holes) { /* T3: Adjust Last Operation panel over the viewport = UI (drag its values) */
      const h = new Int32Array(M.HEAPU8.buffer, M._blender_web_viewport_holes(), 33);
      for (let i = 0; i < h[0]; i++) if (x >= h[1 + 4 * i] && y >= h[2 + 4 * i] && x <= h[3 + 4 * i] && y <= h[4 + 4 * i]) return false;
    }
    for (let i = 0; i < n; i++) {
      if (x >= a[1 + 4 * i] && y >= a[2 + 4 * i] && x <= a[3 + 4 * i] && y <= a[4 + 4 * i]) return true;
    }
    return false;
  };
  /* P5: can there be a gizmo under a finger at x, y in a 3D View? (old build = yes) */
  const gizmoPossible = (x, y) => {
    const M = window.Module;
    if (!M || !M._blender_web_gizmo_any || !M._blender_web_viewport_rects || !M.HEAPU8 || M._blender_web_gizmo_any() !== 0) return true;
    const a = new Int32Array(M.HEAPU8.buffer, M._blender_web_viewport_rects(), 33);
    const cr = canvas.getBoundingClientRect(); x -= cr.left; y -= cr.top;
    for (let i = 0; i < a[0]; i++) {
      const x1 = a[3 + 4 * i], y0 = a[2 + 4 * i];
      if (x <= x1 && x >= x1 - NAV_GIZMO_W && y >= y0 && y <= y0 + NAV_GIZMO_H) return true;
    }
    return false;
  };
  let area = "view"; /* "view" | "ui" for the current touch gesture */
  let gizmoWait = GIZMO_WAIT_MS;

  /* ---- gesture state ---- */
  let mode = "idle"; /* idle | pending | orbit | uidrag | pen | two | pad | ignore */
  let longTimer = 0;
  let longFired = false;
  let two = null; /* {d0, cx0, cy0, kind: null|"nav"|"zoom"|"pan", ax, ay, dragY}; "zoom"/"pan" = old builds without _blender_web_touch_nav */
  /* T9c: one finger-gesture from the first touch down to the last lift: {t0, n (max fingers), moved, nav}.
   * 2-finger tap = Undo, 3-finger tap = Redo (Procreate/Nomad convention, Lukáš 11. 12.). */
  let tapG = null;
  const toast = (text) => {
    let t = document.getElementById("touch-toast");
    if (!t) {
      t = document.createElement("div");
      t.id = "touch-toast";
      t.style.cssText = "position:fixed;left:50%;top:64px;transform:translateX(-50%);z-index:99990;pointer-events:none;" +
        "background:rgba(20,20,20,.85);color:#fff;font:600 15px system-ui,sans-serif;padding:6px 14px;border-radius:8px;transition:opacity .2s";
      document.body.appendChild(t);
    }
    t.textContent = text; t.style.opacity = "1"; t.style.display = "block";
    clearTimeout(t.__h); t.__h = setTimeout(() => { t.style.opacity = "0"; }, 500);
  };
  let lastPen = -1e9;   /* palm resting while drawing with the Pencil must not undo */
  const blenderModal = () => (window.Module && window.Module._blender_web_modal_running ? window.Module._blender_web_modal_running() : 0);   /* G4 */
  /* #7: F/G/R/S/E on a hardware keyboard may only pick a brush; Blender knows whether an operator runs (old builds: guess by the key) */
  const modalRuns = () => (window.Module && window.Module._blender_web_modal_running ? blenderModal() === 1 : penModal);
  const multiTap = (n) => {
    const a = document.activeElement;
    if (modalArmed || blenderModal() || (a && (a.tagName === "INPUT" || a.tagName === "TEXTAREA"))) return;
    if (performance.now() - lastPen < 1000 || [...pointers.values()].some((q) => q.type === "pen")) return;
    const k = (type, code, key) => window.dispatchEvent(new KeyboardEvent(type, { code, key, bubbles: true, cancelable: true }));
    const mods = n === 2 ? [["ControlLeft", "Control"]] : [["ControlLeft", "Control"], ["ShiftLeft", "Shift"]];
    mods.forEach(([c, kk]) => k("keydown", c, kk));
    k("keydown", "KeyZ", "z");
    setTimeout(() => { k("keyup", "KeyZ", "z"); mods.forEach(([c, kk]) => k("keyup", c, kk)); }, 60);
    toast(n === 2 ? "↶ Undo" : "↷ Redo");
    window.__multiTaps = (window.__multiTaps || 0) + 1;
  };

  const centroid = () => {
    const p = [...pointers.values()];
    return { x: p.reduce((s, q) => s + q.x, 0) / p.length, y: p.reduce((s, q) => s + q.y, 0) / p.length };
  };
  const dist = () => {
    const [a, b] = [...pointers.values()];
    return Math.hypot(a.x - b.x, a.y - b.y);
  };
  const endTwo = () => {
    if (two && (two.kind === "zoom" || two.kind === "pan")) {
      const extra = two.kind === "zoom" ? { ctrl: true } : { shift: area === "view" };
      mouse("mouseup", two.ax, two.ay, 1, 0, extra);
      /* GHOST takes shift/ctrl/alt from the LAST mouse event: clear the gesture's temporary
       * Ctrl/Shift so later keyboard shortcuts (Tab, Ctrl+Z...) are not seen as Ctrl+Tab etc. */
      mouse("mousemove", two.ax, two.ay, 0, 0);
    }
    if (two && two.kind === "nav" && window.Module && window.Module._blender_web_touch_nav_end) window.Module._blender_web_touch_nav_end();
    two = null;
  };

  /* G14 #2/#3/#5: ends the running gesture without a click and lets go of the button it holds: a Pencil takes over from a finger,
   * the browser cancels a touch (palm, system gesture), the page loses the focus. */
  const flushPress = () => { if (padBase && padBase.press) { clearTimeout(padBase.press); padBase.press = 0; mouse("mousedown", padBase.bx, padBase.by, 0, 1); holdMoves(); } };
  const endPad = () => { mode = "idle"; setTimeout(() => { if (mode !== "pad") padNoMods = false; }, 150); };
  const resetGesture = () => {
    clearTimeout(longTimer); flushClick();
    const all = [...pointers.values()], p = (mode === "pen" && all.find((q) => q.type === "pen")) || all.pop(), x = p ? p.x : curX, y = p ? p.y : curY;
    if (mode === "pen") { mouse("mouseup", x, y, penBtn, 0); penData(false, {}); }
    else if (mode === "penmodal") penData(false, {});
    else if (mode === "orbit") mouse("mouseup", x, y, 1, 0);
    else if (mode === "uidrag") mouse("mouseup", x, y, 0, 0);
    else if (mode === "two") endTwo();
    else if (mode === "pad") {
      if (padBase.down) { flushPress(); mouse("mouseup", curX, curY, 0, 0); modalArmed = false; modalDrag = false; updateArmed(); }
      endPad();
    }
    if (tapG) tapG.moved = true;
    mode = "ignore";
  };
  const loseFocus = () => { resetGesture(); pointers.clear(); tapG = null; mode = "idle"; for (const k in hw) hw[k] = false; pm.s = pm.c = pm.a = false; };
  window.addEventListener("blur", loseFocus);
  document.addEventListener("visibilitychange", () => { if (document.hidden) loseFocus(); });

  canvas.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse") return;
    e.preventDefault();
    canvas.setPointerCapture(e.pointerId);
    flushClick(); setMods(e);
    if (e.pointerType === "pen" && mode !== "idle" && mode !== "ignore") resetGesture();
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY, type: e.pointerType, x0: e.clientX, y0: e.clientY, t0: performance.now() });

    if (e.pointerType === "pen" && (modalRuns() || modalArmed) && !modalDrag && inViewport(e.clientX, e.clientY)) {
      mode = "penmodal"; penData(true, e);
      mouse("mousemove", e.clientX, e.clientY, 0, 0);
      return;
    }
    if (e.pointerType === "pen") {
      mode = "pen"; penBtn = e.button === 1 || e.button === 2 ? e.button : 0;
      penData(true, e);
      mouse("mousemove", e.clientX, e.clientY, 0, 0);
      mouse("mousedown", e.clientX, e.clientY, penBtn, penBtn === 1 ? 4 : penBtn === 2 ? 2 : 1);
      return;
    }
    /* touch */
    if (mode === "pen" || mode === "penmodal") return;   /* a hand on the glass while drawing */
    const touches = [...pointers.values()].filter((p) => p.type === "touch");
    if (touches.length === 1 || !tapG) tapG = { t0: performance.now(), n: 0, moved: false };
    tapG.n = Math.max(tapG.n, touches.length);
    /* G4: Blender reports a running modal operator, however it was started (menu, hardware keyboard,
     * tool): 1 = transform-like (finger moves the cursor, tap confirms), 2 = box/lasso gesture (drag). */
    const cppModal = !modalArmed && touches.length === 1 && mode === "idle" ? blenderModal() : 0;
    if (cppModal) { modalTaps = 1; modalDrag = cppModal === 2; }
    if (touches.length === 1 && mode === "idle" && (modalArmed || cppModal) && inViewport(e.clientX, e.clientY)) {
      mode = "pad"; padNoMods = true;
      padBase = { id: e.pointerId, bx: curX, by: curY, px: e.clientX, py: e.clientY, down: false, press: 0 };
      if (modalDrag) { mouse("mousemove", curX, curY, 0, 0); padBase.down = true; padBase.press = setTimeout(flushPress, 20); }
      return;
    }
    if (mode === "pad") return;   /* #5: more fingers while one drives the operator do nothing */
    if (touches.length === 1 && mode === "idle") {
      mode = "pending"; longFired = false;
      area = inViewport(e.clientX, e.clientY) ? "view" : "ui";
      /* Let Blender hover-highlight a gizmo under the finger (nav hand/zoom icons, move handles);
       * if one is hot when the drag starts, the drag goes to it (left button) instead of orbiting. */
      if (area === "view") {
        gizmoWait = gizmoPossible(e.clientX, e.clientY) ? GIZMO_WAIT_MS : ORBIT_WAIT_MS;
        mouse("mousemove", e.clientX, e.clientY, 0, 0);
        /* 3D gizmo highlight resolves one event late (pending until the next mouse event) → repeat the move. */
        setTimeout(() => { if (mode === "pending") mouse("mousemove", e.clientX, e.clientY, 0, 0); }, 35);
      }
      clearTimeout(longTimer);
      longTimer = setTimeout(() => {
        const p = [...pointers.values()][0];
        if (mode === "pending" && p) {
          longFired = true;
          click(p.x, p.y, 2);
        }
      }, LONG_PRESS_MS);
    }
    else if (touches.length === 2 && (mode === "pending" || mode === "orbit" || mode === "uidrag")) {
      clearTimeout(longTimer);
      if (mode === "orbit" || mode === "uidrag") {
        const p = [...pointers.values()][0];
        mouse("mouseup", p.x, p.y, mode === "uidrag" ? 0 : 1, 0, {});
      }
      const c = centroid();
      area = inViewport(c.x, c.y) ? "view" : "ui";
      two = { d0: dist(), cx0: c.x, cy0: c.y, kind: null, ax: c.x, ay: c.y, dragY: c.y };
      mode = "two";
    }
    else if (touches.length >= 3) {
      clearTimeout(longTimer);
      if (mode === "two") endTwo();
      mode = "ignore";
    }
  }, { passive: false });

  canvas.addEventListener("pointermove", (e) => {
    if (e.pointerType === "mouse") return;
    e.preventDefault(); setMods(e);
    const p = pointers.get(e.pointerId);
    if (e.pointerType === "pen") {
      if (p) { p.x = e.clientX; p.y = e.clientY; }
      /* Hover (no contact) moves the cursor too. */
      if (!p && mode !== "idle") return;   /* hover while a finger works */
      penData(mode === "pen" || mode === "penmodal", e);
      mouse("mousemove", e.clientX, e.clientY, 0, mode !== "pen" ? 0 : penBtn === 1 ? 4 : penBtn === 2 ? 2 : 1);
      return;
    }
    if (!p) return;
    p.x = e.clientX; p.y = e.clientY;
    if (tapG && Math.hypot(p.x - p.x0, p.y - p.y0) >= TAP_MAX_PX) tapG.moved = true;

    if (mode === "pad") {
      if (e.pointerId !== padBase.id) return;
      flushPress();
      padMove(padBase.bx + (p.x - padBase.px), padBase.by + (p.y - padBase.py), padBase.down ? 1 : 0);
      return;
    }
    if (mode === "pending") {
      /* In a viewport give Blender time to hover-highlight a gizmo under the finger before deciding orbit vs gizmo drag. */
      if (Math.hypot(p.x - p.x0, p.y - p.y0) > MOVE_START_PX && (area !== "view" || performance.now() - p.t0 >= gizmoWait)) {
        clearTimeout(longTimer);
        const gizmoHot = area === "view" && window.Module && window.Module._blender_web_gizmo_hot && window.Module._blender_web_gizmo_hot() === 1;
        const left = area === "ui" || gizmoHot;
        mode = left ? "uidrag" : "orbit";
        mouse("mousemove", p.x0, p.y0, 0, 0);
        mouse("mousedown", p.x0, p.y0, left ? 0 : 1, left ? 1 : 4);
        if (left) holdMoves();   /* orbit does not care about a few px */
        mouse("mousemove", p.x, p.y, 0, left ? 1 : 4);
      }
    }
    else if (mode === "orbit") {
      dragMove(p.x, p.y, 4);
    }
    else if (mode === "uidrag") {
      dragMove(p.x, p.y, 1);
    }
    else if (mode === "two" && two && pointers.size === 2) {
      const c = centroid();
      const d = dist();
      const nav = window.Module && window.Module._blender_web_touch_nav;
      if (nav && two.kind !== "zoom" && two.kind !== "pan") {
        /* T8: pan AND pinch in one gesture. GHOST turns the deltas into trackpad Scroll/Magnify
         * events (summed until Blender's next frame), magnify = 125 * ln(distance ratio). */
        if (!two.kind) {
          if (Math.abs(d - two.d0) <= GESTURE_START_PX && Math.hypot(c.x - two.cx0, c.y - two.cy0) <= GESTURE_START_PX) return;
          two.kind = "nav";   /* keep the touch-down baseline: the first event carries the movement so far */
          two.v3d = inViewport(two.cx0, two.cy0, true);   /* 3D View: pan = Shift + trackpad pan (plain = orbit) */
        }
        const cr = canvas.getBoundingClientRect();
        nav(c.x - cr.left, c.y - cr.top, c.x - two.cx0, c.y - two.cy0, 125 * Math.log(d / two.d0), two.v3d ? 1 : 0);
        two.d0 = d; two.cx0 = c.x; two.cy0 = c.y;
        return;
      }
      if (!two.kind) {
        const dd = Math.abs(d - two.d0);
        const dc = Math.hypot(c.x - two.cx0, c.y - two.cy0);
        if (dd > GESTURE_START_PX || dc > GESTURE_START_PX) {
          two.kind = dd > dc ? "zoom" : "pan";
          two.ax = c.x; two.ay = c.y; two.dragY = c.y; two.d0 = d; two.cx0 = c.x; two.cy0 = c.y;
          const extra = two.kind === "zoom" ? { ctrl: true } : { shift: area === "view" };
          mouse("mousemove", c.x, c.y, 0, 0, extra);
          mouse("mousedown", c.x, c.y, 1, 4, extra);
        }
      }
      else if (two.kind === "zoom") {
        /* pinch out (d grows) -> Ctrl+MMB drag toward ZOOM-IN direction (sign set by test). */
        /* Blender's Ctrl+MMB zoom accelerates when dragging up (in) and is slower going down (out). */
        const ln = Math.log(d / two.d0);
        const y = two.ay - (ln > 0 ? PINCH_PX_PER_LN_IN : PINCH_PX_PER_LN_OUT) * ln;
        mouse("mousemove", two.ax, y, 0, 4, { ctrl: true });
      }
      else {
        mouse("mousemove", c.x, c.y, 0, 4, { shift: area === "view" });
      }
    }
  }, { passive: false });

  const up = (e) => {
    if (e.pointerType === "mouse") return;
    e.preventDefault(); setMods(e);
    const p = pointers.get(e.pointerId), lifted = e.type === "pointerup";   /* else pointercancel: never a click */
    pointers.delete(e.pointerId);
    if (tapG && !lifted) tapG.moved = true;
    /* #9: the last part of a fast flick comes only with the lift */
    if (p && lifted && (e.clientX !== p.x || e.clientY !== p.y)) {
      p.x = e.clientX; p.y = e.clientY;
      if (mode === "pen" && e.pointerType === "pen") mouse("mousemove", p.x, p.y, 0, penBtn === 1 ? 4 : penBtn === 2 ? 2 : 1);
      else if (e.pointerType !== "pen" && (mode === "orbit" || mode === "uidrag")) mouse("mousemove", p.x, p.y, 0, mode === "orbit" ? 4 : 1);
    }
    try { canvas.releasePointerCapture(e.pointerId); } catch (_) { /* already released */ }

    if (e.pointerType === "pen") {
      lastPen = performance.now();
      if (mode === "penmodal") {
        const x = p ? p.x : e.clientX, y = p ? p.y : e.clientY;
        penData(false, e);
        if (lifted) { click(x, y, 0); penModal = false; modalArmed = false; modalDrag = false; updateArmed(); }   /* lift = confirm the modal operator where the Pencil is */
        mode = pointers.size ? "ignore" : "idle";
      }
      else if (mode === "pen") {
        mouse("mouseup", p ? p.x : e.clientX, p ? p.y : e.clientY, penBtn, 0);
        penData(false, e);
        mode = pointers.size ? "ignore" : "idle";
      }
      return;
    }
    if (mode === "pad" && e.pointerId !== padBase.id) { /* another finger: the operator goes on */ }
    else if (mode === "pad" && padBase.down) {
      flushPress();
      mouse("mouseup", curX, curY, 0, 0);
      modalArmed = false; modalDrag = false; updateArmed();
      endPad(); if (pointers.size) mode = "ignore";
    }
    else if (mode === "pad") {
      /* tap = confirm the modal operator (LMB click at the current cursor); a drag just moved it */
      if (p && lifted && performance.now() - p.t0 < TAP_MAX_MS && Math.hypot(p.x - p.x0, p.y - p.y0) < TAP_MAX_PX) {
        click(curX, curY, 0);
        if (--modalTaps <= 0) { modalArmed = false; updateArmed(); }
      }
      endPad(); if (pointers.size) mode = "ignore";
    }
    else if (mode === "pending") {
      clearTimeout(longTimer);
      if (p && lifted && !longFired && performance.now() - p.t0 < TAP_MAX_MS && Math.hypot(p.x - p.x0, p.y - p.y0) < TAP_MAX_PX) {
        click(p.x0, p.y0, 0);
      }
      mode = "idle";
    }
    else if (mode === "orbit") {
      mouse("mouseup", p ? p.x : e.clientX, p ? p.y : e.clientY, 1, 0);
      mode = "idle";
    }
    else if (mode === "uidrag") {
      mouse("mouseup", p ? p.x : e.clientX, p ? p.y : e.clientY, 0, 0);
      mode = "idle";
    }
    else if (mode === "two") {
      if (two && two.kind && tapG) tapG.moved = true;   /* a real pan/pinch started */
      endTwo();
      mode = pointers.size ? "ignore" : "idle";
    }
    else if (pointers.size === 0) {
      mode = "idle";
    }
    if (pointers.size === 0) {
      mode = "idle";
      if (tapG && e.type === "pointerup" && (tapG.n === 2 || tapG.n === 3) && !tapG.moved && performance.now() - tapG.t0 < TAP_MAX_MS) multiTap(tapG.n);
      tapG = null;
    }
  };
  canvas.addEventListener("pointerup", up, { passive: false });
  canvas.addEventListener("pointercancel", up, { passive: false });

  /* Belt and braces for Safari: cancelling the touch events guarantees it does NOT synthesize its
   * own compatibility mouse events/click after a tap (they would double our synthetic click). */
  for (const t of ["touchstart", "touchmove", "touchend", "touchcancel"]) {
    canvas.addEventListener(t, (e) => e.preventDefault(), { passive: false });
  }


  /* ---- on-screen keyboard (iPad has none unless an <input> is focused) ----
   * iOS soft-keyboard keydown events usually have an EMPTY `code`; GHOST maps keys by `code`, so
   * such events are dropped. Re-dispatch them with a code derived from `key`. */
  const SYMBOLS = { " ": "Space", "-": "Minus", "_": "Minus", "=": "Equal", "+": "Equal", "[": "BracketLeft", "{": "BracketLeft",
    "]": "BracketRight", "}": "BracketRight", "\\": "Backslash", "|": "Backslash", ";": "Semicolon", ":": "Semicolon",
    "'": "Quote", "\"": "Quote", "`": "Backquote", "~": "Backquote", ",": "Comma", "<": "Comma", ".": "Period", ">": "Period",
    "/": "Slash", "?": "Slash" };
  const NAMED = { Tab: "Tab", Enter: "Enter", Escape: "Escape", Backspace: "Backspace", Delete: "Delete",
    ArrowLeft: "ArrowLeft", ArrowRight: "ArrowRight", ArrowUp: "ArrowUp", ArrowDown: "ArrowDown", Home: "Home", End: "End" };
  const SHIFTED_DIGITS = { "!": "1", "@": "2", "#": "3", "$": "4", "%": "5", "^": "6", "&": "7", "*": "8", "(": "9", ")": "0" };
  const codeFromKey = (k) => {
    if (NAMED[k]) return NAMED[k];
    if (k.length !== 1) return "";
    if (/[a-z]/i.test(k)) return "Key" + k.toUpperCase();
    if (/[0-9]/.test(k)) return "Digit" + k;
    if (SHIFTED_DIGITS[k]) return "Digit" + SHIFTED_DIGITS[k];
    return SYMBOLS[k] || "";
  };
  const fixKey = (e) => {
    if (e.code || e.__fixed || !e.key) return;
    const code = codeFromKey(e.key);
    if (!code) return;
    e.stopImmediatePropagation();
    e.preventDefault();
    const ev = new KeyboardEvent(e.type, { code, key: e.key, bubbles: true, cancelable: true, repeat: e.repeat,
      shiftKey: e.shiftKey, ctrlKey: e.ctrlKey, altKey: e.altKey });
    ev.__fixed = true;
    window.dispatchEvent(ev);
  };
  window.addEventListener("keydown", fixKey, true);
  window.addEventListener("keyup", fixKey, true);
  window.__touchCodeFromKey = codeFromKey;

  const kbdSeen = [];
  const showKeyboard = () => {
    let inp = document.getElementById("kbd-input");
    if (!inp) {
      inp = document.createElement("input");
      inp.id = "kbd-input";
      inp.type = "text";
      inp.autocapitalize = "off"; inp.autocomplete = "off"; inp.autocorrect = "off"; inp.spellcheck = false;
      /* 16px+ font avoids iOS zoom-on-focus; nearly invisible but focusable. At the top: iPadOS moves the page up for a field the soft keyboard would cover. */
      inp.style.cssText = "position:fixed;left:0;top:0;width:1px;height:1px;opacity:.01;font-size:16px;border:0;padding:0;z-index:95";
      document.body.appendChild(inp);
      /* Keys go to Blender via keydown; keep the field empty. Characters that arrive ONLY as text (iOS
       * long-press accents č ř ž, autocorrect) have no keydown: send them as a code-less key carrying
       * the character (GHOST takes it as text). Characters already seen as keydown are skipped. */
      window.addEventListener("keydown", (e) => { if (document.activeElement === inp && e.key && [...e.key].length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey && !e.isComposing) kbdSeen.push(e.key); }, true);
      inp.addEventListener("input", (e) => {
        /* G5: paste from the iOS callout / Edit menu has no keydown. The paste event before it already put
         * the text on Blender's clipboard (main.js bridge) → paste it with Ctrl+V (not after a Cmd+V chord). */
        if (e.inputType === "insertFromPaste" && !(performance.now() - (window.__lastCtrlV || -1e9) < 800)) {
          const k = (t, code, key, ctrlKey) => window.dispatchEvent(new KeyboardEvent(t, { code, key, ctrlKey, bubbles: true, cancelable: true }));
          k("keydown", "ControlLeft", "Control", true); k("keydown", "KeyV", "v", true);
          setTimeout(() => { k("keyup", "KeyV", "v", true); k("keyup", "ControlLeft", "Control", false); }, 40);
        }
        if (e.isComposing) return;   /* #10: a dead key (ˇ + C = Č) in the middle; clearing the field would cancel it, compositionend sends the text */
        const d = e.inputType === "insertText" || e.inputType === "insertReplacementText" ? e.data || "" : "";
        for (const ch of d) {
          const i = kbdSeen.indexOf(ch);
          if (i >= 0) { kbdSeen.splice(0, i + 1); continue; }
          for (const t of ["keydown", "keyup"]) window.dispatchEvent(new KeyboardEvent(t, { key: ch, code: "", bubbles: true, cancelable: true }));
        }
        kbdSeen.length = 0; inp.value = "";
      });
      inp.addEventListener("compositionend", (e) => {
        for (const ch of e.data || "") for (const t of ["keydown", "keyup"]) window.dispatchEvent(new KeyboardEvent(t, { key: ch, code: "", bubbles: true, cancelable: true }));
        kbdSeen.length = 0; setTimeout(() => { inp.value = ""; }, 0);
      });
    }
    inp.focus({ preventScroll: true });
  };


  /* Raise the soft keyboard when Blender starts editing a text/number field (blender_web_text_editing)
   * and lower it when editing ends. iOS only opens the keyboard when focus() runs inside a user
   * gesture; WebKit lets timers started from a gesture (< 1 s) inherit it, so after every tap we poll
   * for ~1 s. Also works for a field that is already being edited when the poll starts. */
  let kbdUp = false;
  /* H7c: touching Module._fn before the runtime is up aborts Emscripten (assertions build), e.g. from a
   * `focus` event fired during startup (seen in a cross-origin iframe) — wait for calledRun. */
  /* G5: also while the cursor is in a region that takes typed text without a field (Text Editor, Python Console,
   * 3D View with a Text object in Edit Mode) — C++ blender_web_text_area (older builds: field editing only). */
  const textEditing = () => { const M = window.Module; const f = M && (M.calledRun || window.__rtInit) && M._blender_web_text_editing; return f ? f() === 1 || (!!M._blender_web_text_area && M._blender_web_text_area() === 1) : false; };
  const watchTextEdit = () => {
    const t0 = performance.now();
    const step = () => {
      const te = textEditing();
      if (te && !kbdUp) { kbdUp = true; showKeyboard(); }
      else if (!te && kbdUp) { kbdUp = false; const i = document.getElementById("kbd-input"); if (i) i.blur(); }
      if (performance.now() - t0 < 950) setTimeout(step, 40);
    };
    setTimeout(step, 40);
  };
  window.__touchTextEditing = textEditing;
  canvas.addEventListener("pointerup", (e) => { if (e.pointerType !== "mouse" && !qs.get("autokbd")?.startsWith("0")) watchTextEdit(); }, true);
  /* H10: after app/tab switches iPadOS sometimes leaves focus on nothing (or on the hidden kbd-input),
   * and the Magic Keyboard stops reaching Blender. Give focus back to the canvas on return and on tap. */
  const refocusCanvas = () => {
    if (document.hidden || kbdUp || (window.Module && textEditing())) return;
    const a = document.activeElement;
    if (a === canvas || (a && a !== document.body && a.id !== "kbd-input" && /^(INPUT|TEXTAREA|SELECT|BUTTON)$/.test(a.tagName))) return;
    if (a && a.id === "kbd-input") a.blur();
    try { canvas.focus({ preventScroll: true }); } catch (_) {}
  };
  document.addEventListener("visibilitychange", () => { if (!document.hidden) setTimeout(refocusCanvas, 50); });
  window.addEventListener("pageshow", () => setTimeout(refocusCanvas, 50));
  window.addEventListener("focus", () => setTimeout(refocusCanvas, 50));
  canvas.addEventListener("pointerdown", () => setTimeout(refocusCanvas, 0), true);
  /* editing can also end without a tap (Enter/Esc on the key bar): drop the keyboard state then */
  setInterval(() => { if (kbdUp && !textEditing()) { kbdUp = false; const i = document.getElementById("kbd-input"); if (i) i.blur(); } }, 500);

  /* ---- file manager: upload files into /uploads, download anything Blender wrote ----
   * iPad has no Blender-visible filesystem; exports (OBJ/FBX/GLB/...) land in the wasm FS, so the
   * page must hand them to the user as downloads, and imports need an upload path. */
  const fsWalk = (FS, dir, depth, out) => {
    let names = [];
    try { names = FS.readdir(dir); } catch (e) { return; }
    for (const n of names) {
      if (n === "." || n === "..") continue;
      const p = (dir === "/" ? "" : dir) + "/" + n;
      let st; try { st = FS.stat(p); } catch (e) { continue; }
      if ((st.mode & 0o170000) === 0o040000) {   /* WasmFS has no FS.isDir */ if (depth > 0) fsWalk(FS, p, depth - 1, out); }
      /* 12. 12.: skip the web shell's own control files in /tmp (dirty flag, update/autosave requests, MCP pipes, test commands) */
      else if (!/(\.index\.json$|\/\.)/.test(p) && !/^\/tmp\/(dirty|upd_req|upd_state|web_pick|cjk_ready|cjk_alt|autosave_req|copy_req|restore_req|open_req|drop_req|mem_red|auto_go|mcp_\w+)(\.txt|\.json)?$|^\/tmp\/\w+_cmd$/.test(p))
        out.push({ path: p, size: st.size, mtime: st.mtime });
    }
  };
  /* G10 #25: a Safari tab loses its storage after 7 days without use, a Home Screen app does not */
  const EVICTS = !navigator.standalone && (qs.get("webkit_sim") === "1" || /AppleWebKit/.test(navigator.userAgent) && !/Chrome|Chromium|Edg|Firefox/.test(navigator.userAgent));
  const openFiles = () => {
    const M = window.Module;
    if (!M || !M.FS) return;
    const ov = document.createElement("div");
    ov.style.cssText = "position:fixed;inset:0;z-index:1000;display:flex;align-items:center;justify-content:center;" +
      "background:rgba(0,0,0,.6);font:15px system-ui,sans-serif;color:#ddd";
    const box = document.createElement("div");
    box.style.cssText = "width:560px;max-width:92vw;max-height:80vh;overflow:auto;padding:18px;border-radius:12px;background:#1c1c1c;border:1px solid #555";
    ov.appendChild(box);
    const render = () => {
      const files = [];
      for (const root of ["/uploads", "/opfs/home", "/home", "/tmp", "/exports"]) fsWalk(M.FS, root, 4, files);
      files.sort((a, b) => b.mtime - a.mtime);   /* newest first */
      box.innerHTML = "<div style='font-size:18px;font-weight:600;margin-bottom:10px'>" + "Files" + "</div>" +
        "<div style='color:#aaa;margin-bottom:12px;line-height:1.4'>" + "Upload files for File ▸ Import (they go to /uploads) and download what Blender saved/exported." + (EVICTS ? "<br><b style='color:#e8a33d'>Safari may delete these files after 7 days without a visit</b> (not when the app is on the Home Screen). Download what you need." : "") + "</div>";
      const up = document.createElement("button");
      up.textContent = "⬆ Upload files…";
      up.style.cssText = "padding:10px 16px;border:0;border-radius:8px;background:#e87d0d;color:#111;font:600 15px system-ui;margin-right:8px";
      const inp = document.createElement("input"); inp.type = "file"; inp.multiple = true; inp.style.display = "none";
      up.onclick = () => inp.click();
      inp.onchange = async () => {
        try { M.FS.mkdir("/uploads"); } catch (e) { /* exists */ }
        const fl = await window.__upFiles(inp.files), up = await window.__upDir(fl); try { M.FS.mkdir(up); } catch (e) { /* exists */ }
        for (const f of fl) window.__upl(M.FS, up + "/" + f.name, new Uint8Array(await f.arrayBuffer()));
        render();
      };
      const close = document.createElement("button");
      close.textContent = "Close";
      close.style.cssText = "padding:10px 16px;border:0;border-radius:8px;background:#333;color:#ddd;font:15px system-ui";
      close.onclick = () => ov.remove();
      box.append(up, inp, close);
      const list = document.createElement("div"); list.style.marginTop = "14px";
      if (!files.length) list.innerHTML = "<div style='color:#888'>" + "No files yet (save/export something in Blender)." + "</div>";
      for (const g of sequences(files)) {
        const f = g.files[0], many = g.files.length > 1, size = g.files.reduce((n, x) => n + x.size, 0);
        const row = document.createElement("div"); row.className = "file-row";
        row.style.cssText = "display:flex;align-items:center;gap:10px;padding:6px 0;border-top:1px solid #333";
        const name = document.createElement("div");
        name.style.cssText = "flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap";
        const kb = size > 1e7 ? (size / 1048576).toFixed(0) + " MB" : (size / 1024).toFixed(0) + " KB";
        name.textContent = many ? g.files.length + " files, " + kb + ": " + g.label.replace(/^.*\/(?=[^/]* … )/, "") : g.label + "  (" + kb + ")"; name.title = g.label;
        const dl = document.createElement("button");
        dl.textContent = "⬇";
        dl.style.cssText = "padding:6px 14px;border:0;border-radius:6px;background:#2a6fd6;color:#fff;font:15px system-ui";
        if (many) dl.textContent = "⬇ ZIP";
        dl.onclick = () => {
          if (many) { window.__zipDownload(g.files.map((x) => x.path), dl); return; }
          const data = M.FS.readFile(f.path);
          const a = document.createElement("a");
          a.href = URL.createObjectURL(new Blob([data], { type: "application/octet-stream" }));
          a.download = f.path.split("/").pop();
          document.body.appendChild(a); a.click(); a.remove();
          setTimeout(() => URL.revokeObjectURL(a.href), 300000); /* G7: the Blob (whole file) stayed alive until reload; G10 #4: 15 s was too short */
        };
        row.append(name, dl);
        if (many) { /* rendered frames stay in the memory of the tab, on the iPad that counts */
          const rm = document.createElement("button"); rm.textContent = "🗑"; rm.title = "Delete here"; rm.style.cssText = "padding:6px 10px;border:0;border-radius:6px;background:#333;color:#ddd;font:15px system-ui";
          rm.onclick = () => { if (!confirm("Delete these " + g.files.length + " files from Blender's memory? Download them first if you need them.")) return; for (const x of g.files) try { M.FS.unlink(x.path); } catch (_) { /* gone */ } render(); };
          row.append(rm);
        }
        list.appendChild(row);
      }
      box.appendChild(list);
    };
    render();
    ov.addEventListener("click", (e) => { if (e.target === ov) ov.remove(); });
    document.body.appendChild(ov);
  };
  window.__openFileManager = openFiles;

  /* ---- floating key bar ---- */
  const show = qs.get("touch") === "1" || (qs.get("touch") !== "0" && (navigator.maxTouchPoints || 0) > 0);
  if (!show) return;

  const KEYS = [
    ["Esc", "Escape", "Escape"], ["Enter", "Enter", "Enter"], ["Tab", "Tab", "Tab"],
    ["A", "KeyA", "a"], ["G", "KeyG", "g"], ["R", "KeyR", "r"], ["S", "KeyS", "s"],
    ["X", "KeyX", "x"], ["Y", "KeyY", "y"], ["Z", "KeyZ", "z"], ["Del", "Delete", "Delete"],
    ["1", "Digit1", "1"], ["2", "Digit2", "2"], ["3", "Digit3", "3"],
    ["⌂", "Home", "Home"],
  ];
  const MODS = [["Shift", "shift", "ShiftLeft"], ["Ctrl", "ctrl", "ControlLeft"], ["Alt", "alt", "AltLeft"]];

  const key = (type, code, k) => window.dispatchEvent(new KeyboardEvent(type, { code, key: k, bubbles: true, cancelable: true }));
  const MODAL_CODES = new Set(["KeyG", "KeyR", "KeyS", "KeyE", "KeyB", "KeyK"]);
  const press = (code, k) => {
    if (code === "KeyR" && sticky.ctrl) { modalArmed = true; modalTaps = 2; updateArmed(); }   /* loop cut: place, then slide */
    else if (code === "KeyK" && !sticky.ctrl) { modalArmed = true; modalTaps = 1e9; updateArmed(); }   /* knife: many clicks, Enter ends */
    else if (code === "KeyB" && !sticky.ctrl) { modalArmed = true; modalDrag = true; modalTaps = 1; updateArmed(); }
    else if (MODAL_CODES.has(code) && !sticky.ctrl && !sticky.shift && !sticky.alt) { modalArmed = true; modalTaps = 1; updateArmed(); }
    else if (code === "Enter" || code === "Escape" || code === "Tab") { modalArmed = false; modalDrag = false; updateArmed(); }
    /* #7: G/S/… picked a brush instead of starting an operator → a finger orbits again */
    if (modalArmed && window.Module && window.Module._blender_web_modal_running) setTimeout(() => { if (modalArmed && !blenderModal() && mode === "idle") { modalArmed = false; modalDrag = false; updateArmed(); } }, 700);
    const ch = k.length === 1 && sticky.shift ? k.toUpperCase() : k;
    key("keydown", code, ch);
    setTimeout(() => key("keyup", code, ch), 40);
  };
  const chord = (mods, code, k) => {
    mods.forEach(([c, kk]) => key("keydown", c, kk));
    key("keydown", code, k);
    setTimeout(() => { key("keyup", code, k); mods.forEach(([c, kk]) => key("keyup", c, kk)); }, 60);
  };

  const bar = document.createElement("div");
  bar.id = "touchbar";
  updateArmed = () => { bar.style.borderColor = modalArmed ? "#2a6fd6" : "#555"; bar.style.boxShadow = modalArmed ? "0 0 0 2px #2a6fd6" : "none"; };
  bar.style.cssText = "position:fixed;left:0;right:0;margin:0 auto;width:fit-content;bottom:30px;z-index:90;display:flex;" +
    "gap:4px;padding:4px;background:rgba(28,28,28,.88);border:1px solid #555;border-radius:10px;" +
    "font:600 14px system-ui,sans-serif;-webkit-user-select:none;user-select:none;touch-action:manipulation;" +
    "flex-wrap:wrap;max-width:98vw;justify-content:center";
  const btn = (label, onTap) => {
    const b = document.createElement("button");
    b.textContent = label;
    b.style.cssText = "min-width:38px;height:36px;padding:0 6px;border-radius:7px;border:1px solid #666;" +
      "background:#3a3a3a;color:#eee;font:inherit;touch-action:manipulation";
    b.addEventListener("pointerdown", (e) => e.preventDefault());   /* don't steal focus from canvas */
    b.addEventListener("click", onTap);
    bar.appendChild(b);
    return b;
  };
  KEYS.forEach(([label, code, k]) => btn(label, () => press(code, k)));
  btn("↶", () => chord([["ControlLeft", "Control"]], "KeyZ", "z")).title = "Undo (Ctrl+Z)";
  btn("↷", () => chord([["ControlLeft", "Control"], ["ShiftLeft", "Shift"]], "KeyZ", "z")).title = "Redo (Ctrl+Shift+Z)";
  MODS.forEach(([label, name, code]) => {
    const b = btn(label, () => {
      sticky[name] = !sticky[name];
      b.style.background = sticky[name] ? "#2a6fd6" : "#3a3a3a";
      key(sticky[name] ? "keydown" : "keyup", code, label);
    });
  });
  /* second row: the rest of the keys modeling needs (E extrude, Space play, F2 rename, Ctrl+S save...) */
  const MORE = [["E", "KeyE", "e"], ["F", "KeyF", "f"], ["B", "KeyB", "b"], ["C", "KeyC", "c"], ["D", "KeyD", "d"],
    ["H", "KeyH", "h"], ["I", "KeyI", "i"], ["K", "KeyK", "k"], ["M", "KeyM", "m"], ["N", "KeyN", "n"], ["P", "KeyP", "p"],
    ["T", "KeyT", "t"], ["Q", "KeyQ", "q"], ["W", "KeyW", "w"], ["Space", "Space", " "], ["⌫", "Backspace", "Backspace"],
    ["F2", "F2", "F2"], ["F3", "F3", "F3"], [".", "Period", "."], ["-", "Minus", "-"], ["/", "Slash", "/"]];
  const more = document.createElement("div");
  more.id = "touchbar-more";
  more.style.cssText = "display:none;flex-basis:100%;flex-wrap:wrap;gap:4px;justify-content:center";
  const moreBtn = (label, onTap) => {
    const b = document.createElement("button");
    b.textContent = label;
    b.style.cssText = "min-width:38px;height:36px;padding:0 6px;border-radius:7px;border:1px solid #666;" +
      "background:#3a3a3a;color:#eee;font:inherit;touch-action:manipulation";
    b.addEventListener("pointerdown", (e) => e.preventDefault());
    b.addEventListener("click", onTap);
    more.appendChild(b);
    return b;
  };
  MORE.forEach(([label, code, k]) => moreBtn(label, () => press(code, k)));
  moreBtn("Launcher", () => window.__openLauncher && window.__openLauncher()).title = "Back to the launcher";
  moreBtn("💾", () => chord([["ControlLeft", "Control"]], "KeyS", "s")).title = "Save (Ctrl+S)";
  const toggleMore = btn("⋯", () => { more.style.display = more.style.display === "none" ? "flex" : "none"; });
  toggleMore.title = "More keys (E, Space, F2, Ctrl+S…)";
  btn("📁", openFiles).title = "Files: upload / download";
  btn("⌨", showKeyboard).title = "Keyboard (typing into fields, renaming)";
  /* T9b: collapsed = only a small ⌨ pill at the bar's place; tap it to open the bar again. */
  const pill = document.createElement("button");
  pill.id = "touchbar-pill";
  pill.textContent = "⌨ ▴";
  pill.title = "Show the key bar";
  pill.style.cssText = "position:fixed;left:50%;transform:translateX(-50%);bottom:30px;z-index:90;display:none;height:30px;padding:0 12px;" +
    "border-radius:15px;border:1px solid #555;background:rgba(28,28,28,.75);color:#ccc;font:600 14px system-ui,sans-serif;touch-action:manipulation";
  pill.addEventListener("pointerdown", (e) => e.preventDefault());
  let ready = false, collapsed = false, userOpened = false;
  const setCollapsed = (c) => {
    collapsed = c;
    if (!ready) return;
    bar.style.display = c ? "none" : "flex";
    pill.style.display = c ? "block" : "none";
  };
  /* T9f: with a hardware keyboard (T9b flag) the pill opens a COMPACT bar with only the keys an iPad keyboard lacks
   * (Esc, numpad views, Home, forward Del, F-keys); "⌨…" in it switches to the full bar. Without the flag: full bar. */
  const hwbar = document.createElement("div");
  hwbar.id = "touchbar-hw";
  hwbar.style.cssText = "position:fixed;left:0;right:0;margin:0 auto;width:fit-content;bottom:30px;z-index:90;display:none;" +
    "gap:4px;padding:4px;background:rgba(28,28,28,.88);border:1px solid #555;border-radius:10px;" +
    "font:600 14px system-ui,sans-serif;-webkit-user-select:none;user-select:none;touch-action:manipulation;" +
    "flex-wrap:nowrap;overflow-x:auto;max-width:98vw";
  const hwBtn = (label, title, onTap) => {
    const b = btn(label, onTap); b.title = title; b.style.flex = "0 0 auto"; hwbar.appendChild(b); return b;
  };
  const num = (d, code, k, title) => hwBtn(d, title, () => press(code, k));
  hwBtn("Esc", "Esc (cancel)", () => press("Escape", "Escape"));
  hwBtn("⌂", "Home: View All", () => press("Home", "Home"));
  num("N.", "NumpadDecimal", ".", "Numpad . : View Selected");
  num("N0", "Numpad0", "0", "Numpad 0: Camera view");
  num("N1", "Numpad1", "1", "Numpad 1: Front (Ctrl: Back)");
  num("N3", "Numpad3", "3", "Numpad 3: Right (Ctrl: Left)");
  num("N7", "Numpad7", "7", "Numpad 7: Top (Ctrl: Bottom)");
  num("N5", "Numpad5", "5", "Numpad 5: Perspective / Orthographic");
  num("N/", "NumpadDivide", "/", "Numpad /: Local View");
  num("N+", "NumpadAdd", "+", "Numpad +: Zoom in");
  num("N−", "NumpadSubtract", "-", "Numpad -: Zoom out");
  hwBtn("Del", "Delete (forward)", () => press("Delete", "Delete"));
  hwBtn("F2", "F2: Rename", () => press("F2", "F2"));
  hwBtn("F3", "F3: Search", () => press("F3", "F3"));
  hwBtn("F12", "F12: Render", () => press("F12", "F12"));
  const hwCtrl = hwBtn("Ctrl", "Sticky Ctrl (Ctrl+Numpad = opposite view)", () => {
    sticky.ctrl = !sticky.ctrl;
    hwCtrl.style.background = sticky.ctrl ? "#2a6fd6" : "#3a3a3a";
    key(sticky.ctrl ? "keydown" : "keyup", "ControlLeft", "Ctrl");
  });
  hwBtn("⌨…", "All keys (full key bar)", () => { userOpened = true; hwbar.style.display = "none"; setCollapsed(false); });
  const hwHide = hwBtn("▾", "Collapse to the ⌨ pill", () => { hwbar.style.display = "none"; userOpened = false; setCollapsed(true); });
  hwHide.setAttribute("aria-label", hwHide.title);
  let hwKbd = false;
  try { hwKbd = localStorage.getItem("hwkbd") === "1"; } catch {}
  pill.addEventListener("click", () => {
    if (hwKbd && autoHide) { pill.style.display = "none"; hwbar.style.display = "flex"; return; }
    userOpened = true; setCollapsed(false);
  });
  /* T9b-2: ▾ (was ✕, which looked like "remove for good") folds the bar back into the ⌨ pill. */
  const hide = btn("▾", () => { userOpened = false; setCollapsed(true); });
  hide.title = "Collapse the bar to the ⌨ pill";
  hide.setAttribute("aria-label", hide.title);
  bar.appendChild(more);   /* last, so the 2nd row wraps below ALL first-row buttons */
  /* T9b: iPad has no API for "a keyboard is attached" → a TRUSTED keydown outside text fields (the iOS soft keyboard
   * only types into a focused input; our bar dispatches untrusted events) means a hardware keyboard: collapse the bar
   * and remember it (localStorage hwkbd=1). After the user opens it again it stays open for this session.
   * Automated tests keep the bar unless ?hwkbd=1 (they type on a "hardware" keyboard all the time); ?hwkbd=0 = off. */
  const autoHide = qs.get("hwkbd") === "1" || (qs.get("hwkbd") !== "0" && !navigator.webdriver);
  try { collapsed = autoHide && localStorage.getItem("hwkbd") === "1"; } catch {}
  window.addEventListener("keydown", (e) => {
    if (!e.isTrusted || !autoHide || userOpened || collapsed || !ready) return;
    const a = document.activeElement;
    if (a && (a.tagName === "INPUT" || a.tagName === "TEXTAREA" || a.isContentEditable)) return;
    try { localStorage.setItem("hwkbd", "1"); } catch {}
    hwKbd = true;
    if (hwbar.style.display !== "none") return;   /* T9f: the compact bar is meant for keyboard users → stays */
    setCollapsed(true);
  }, true);
  /* M6: the bar used to sit on top of the splash / "Launch Blender" screen; show it only once Blender draws. */
  bar.style.display = "none";
  document.body.appendChild(bar);
  document.body.appendChild(pill);
  document.body.appendChild(hwbar);
  const showWhenReady = setInterval(() => {
    if (window.__BGUI__ && window.__BGUI__.window) { ready = true; setCollapsed(collapsed); clearInterval(showWhenReady); }
  }, 300);
}
