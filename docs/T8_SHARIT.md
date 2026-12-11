# T8 — what -=S=- does for touch navigation, mapped to us

Source: `~/ref/sharit` = github arshlevon/-S- (GPL-3, Blender 5.3 fork, native iOS + Metal), commit d94392df "beta 1.03" (read-only, 11. 12. 2026).
Ported so far: only the IDEA of trackpad events + log-ratio pinch (no code copied; our implementation is our own, see T8(0)). If code is ever copied → `docs/THIRD_PARTY.md`.

| Idea | How -=S=- does it (file) | Us today | Map / cost |
|---|---|---|---|
| **2-finger pan + pinch at once** | Two independent UIKit recognizers (UIPanGestureRecognizer 2-finger + UIPinchGestureRecognizer) fire together; each pushes its own `GHOST_EventTrackpad` every change: pan = `GHOST_kTrackpadEventScroll` (delta px, numFingers=2), pinch = `GHOST_kTrackpadEventMagnify` with `400·ln(d_new/d_old)` rounded, remainder carried (`GHOST_WindowIOS.mm` handlePan2f ~2481, handleZoom ~2629, generateUserInputEvents ~1405/1463). WM → MOUSEPAN / MOUSEZOOM, one-shot operators per event, so they interleave. | was: `touch.js` locked to zoom OR pan, ONE Ctrl/Shift+MMB drag. | **Done T8(0)** fork c94763f601f: `blender_web_touch_nav()` → GHOST trackpad Scroll (+tapped Shift in 3D View) / Magnify per frame. `t8_twofinger_win.sh`. |
| **Pinch = exact finger ratio** | `view3d_touch_zoom()` (`view3d_navigate_view_zoom.cc`, `#ifdef WITH_APPLE_CROSSPLATFORM`): `rv3d->dist *= exp(-log_spread)`, clamped to soft range, CAMOB → PERSP, zoom about view centre. | was: Ctrl+MMB drag by feel, not 1:1 (pinch ×2 → dist ×0.595). | **Done T8(0)** (`#ifdef __EMSCRIPTEN__`): 3D dist, View2D, image editor scale by exactly exp(magnify/125) = finger ratio (×2 → 0.503). Camera view keeps camera zoom. |
| **2-finger pan in 3D view** | `WM_EVENT_MULTITOUCH_TWO_FINGERS` event flag (their wm patch) + own input table (`wm_ios_input_table.cc`) routes it to view3d.move. | Shift+MMB drag. | We use Shift+MOUSEPAN (stock keymap = view3d.move), no new flag needed. |
| **1-finger orbit** | Also a trackpad Scroll event (1 finger) → MOUSEPAN → view3d.rotate one-shot per event. A second finger during the drag stops the orbit until all lift. | MMB drag (modal view3d.rotate). | Keep ours: `nav_perf_win.sh` PC/lean sim orbit = 56 fps = display rate, same as real mouse. Moves now coalesced 1/frame. |
| **Momentum (flick)** | `CADisplayLink` momentum: velocity decays `0.998^ms`, stops < 40 px/s or 4 s; sends 1-finger pan events (`startMomentum`/`momentumTick` ~1785). | none | Optional, JS-only (rAF loop sending more orbit moves). Lukáš decides (feel). |
| **Loop wake on touch** | Display-link loop with 33 ms idle rate; every touch / pushEvent wakes the loop at once (`GHOST_iosPerfWake`, `GHOST_SystemIOS.mm` ~1509). | Blender main loop = `emscripten_set_main_loop` rAF on the pthread; html5 events proxied to it, handled next rAF. | Already every frame (rAF on the Blender pthread); 2-finger nav drained from a mutex at frame start. Latency not measured (odhad ≤1–2 frames). |
| **Coarse mesh while moving** | Sculpt mode only: PBVH node LOD levels (`draw/intern/sharit_dense_lod.cc`, 191 lines), drawn while the view moves; plus fast clay matcap in Sculpt Mode. | none | Big C++ (draw + PBVH), sculpt-only. Not now; note for Lukáš. |
| **Puck** (Shift/Ctrl/Alt/Quick Menu, D-pad layout, starts as a dot) | Native UIKit overlay (`source/blender/editors/sharit/*`). | Key bar with sticky Shift/Ctrl/Alt (`touch.js`). | Proposal only (UI change → Lukáš). Cheap JS version: floating draggable dot that expands to 4 buttons reusing `sticky`. |
| **Confirm/Cancel bar during a tool** | Native bar for every running modal tool; tap in view never ends a tool. | Pencil lift / pad tap confirms (`penModal`, `modalArmed`). | Proposal only. JS version: show ✓/✗ while `penModal||modalArmed` (Enter/Esc keys). |
| 2-finger tap = Undo, 3-finger tap = Redo | gesture table | 2 fingers tap = nothing, ≥3 fingers ignored | Cheap JS (tap detection in `mode==="two"` end with no movement). Proposal → Lukáš. |
| Double tap on empty canvas = frame all | `GHOST_kTouchEventDoubleTap` | none | Cheap JS (`view3d.view_all` via key Home). Proposal. |

Not worth copying: native UIKit panels/menus (our rule: real Blender UI, `docs/T6_TABLET_UI.md`), GPU sculpting (Metal compute), gamepads.

## Proposals for Lukáš (NOT implemented — UI change needs his OK)

1. **Puck** (cheap, JS only, ~1 h): a 44 px dot floating over the canvas (draggable, position in localStorage). Tap = expands into 4 round buttons around it: Shift / Ctrl / Alt (sticky, reuse `sticky` + key bar code) + "☰" = W/Spacebar menu. Long-press dot = hide key bar. Replaces the key bar's modifier buttons for people who keep the bar hidden. Risk: covers viewport content; needs Lukáš's feel test.
2. **[REJECTED by Lukáš 11. 12. — do not implement]** **Confirm/Cancel bar during a modal tool** (cheap, JS only, ~1 h): while `penModal || modalArmed` show ✓ (Enter) and ✗ (Esc) big buttons at the bottom centre; a tap in the viewport then no longer has to confirm. Matches -=S=- and Nomad. Risk: today's "Pencil lift confirms" flow changes → Lukáš decides which one stays default.
3. **[APPROVED 11. 12. → BACKLOG T9c]** **2-finger tap = Undo, 3-finger tap = Redo** (Procreate/Nomad convention, ~30 min in `touch.js` `mode==="two"` end without movement). Conflict: none today (2-finger tap does nothing).
4. **Double-tap empty viewport = Frame Selected/All** (`view3d.view_selected` / Home), ~30 min.
5. **Momentum after a fast orbit flick** (decay like -=S=- `0.998^ms`), JS rAF loop sending more orbit moves, ~1 h. Taste question.
