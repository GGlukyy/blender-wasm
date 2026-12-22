# Input Audit (iPad Air M1 / Safari)

## 1. Cross-thread `blender_web_pen` overwrites pressure/tilt mid-frame and zeroes stylus data before stroke-tail events run

- **Status:** certain from code
- **File:** `blender/intern/ghost/intern/GHOST_SystemWeb.cc:36-39`, `85-94`, `120-131`, `434-435`, `444-448`; `demo/src/touch.js:222-225`, `328-330`, `392-393`, `480-481`
- **Event sequence:**
  1. Blender worker thread (`PROXY_TO_PTHREAD`) is busy in a 16–33 ms render/sculpt iteration.
  2. Page thread receives Pencil `pointerdown` (`pressure: 0.1`): `penData(true, e)` (`touch.js:328`) writes `g_pen_pressure = 0.1`, `g_pen_active = 1` directly into shared Wasm atomics; `mouse("mousemove")` and `mouse("mousedown")` (`touch.js:329-330`) only enqueue `EmscriptenMouseEvent`s to the worker's pthread message queue.
  3. Still in the same Blender frame, 240 Hz `pointermove` events (`pressure: 0.4`, `0.8`) overwrite `g_pen_pressure = 0.8` in place (`touch.js:392`).
  4. On stroke end (or within the same frame on a quick dab), `pointerup` (`touch.js:480-481`) enqueues `mouseup` and immediately calls `penData(false, e)`, setting `g_pen_pressure = 0` and `g_pen_active = 0` in shared memory before the worker drains the queued mouse callbacks.
  5. Blender worker yields and runs queued `GHOST_SystemWeb::handleMouse()` callbacks, each calling `web_tablet_data()`.
- **Blender receives:** All `GHOST_EventCursor` / `GHOST_EventButton` events queued during one render frame get the last sample's pressure/tilt; all `mousemove`s queued during the final frame before `pointerup` (and every event of a sub-frame quick dab) read `g_pen_active == 0` and receive `GHOST_TABLET_DATA_NONE` (non-tablet mouse fallback, pressure `1.0`).
- **User sees:** Stepped pressure/tilt during fast strokes, a full-pressure blob at the tapered tail of strokes, and zero pressure sensitivity on quick dabs/dots.
- **Smallest fix:** Replace scalar `g_pen_*` atomics with a mutex-protected FIFO of `{active, pressure, xtilt, ytilt}` pushed once per synthetic mouse event dispatched for pen input and popped inside `handleMouse()` (or pass mouse + tablet fields together through one queued C export drained in `processEvents()`).
- **Synthetic test:** Stall the worker thread for 50 ms (e.g. `bpy.app.timers` `time.sleep(0.05)`), dispatch `PointerEvent("pointerdown", {pointerType:"pen", pointerId:1, clientX:400, clientY:300, pressure:0.15})`, `PointerEvent("pointermove", {..., clientX:430, clientY:300, pressure:0.2})`, and `PointerEvent("pointerup", {..., clientX:430, clientY:300, pressure:0})` on `#canvas`, and assert the resulting Grease Pencil / Sculpt stroke points record `pressure <= 0.25` instead of `1.0`.

---

## 2. `pointercancel` (palm rejection / iPadOS system gestures) fires left-clicks, confirms modal operators, and triggers false 2/3-finger Undo/Redo

- **Status:** certain from code
- **File:** `demo/src/touch.js:335-336`, `472-478`, `492-506`, `524-531`
- **Event sequence:**
  1. **Direct cancel:** Palm or system-gesture edge touch fires `pointerdown` (`pointerType: "touch"`) -> `mode` becomes `"pending"` (`touch.js:348`) or, while a modal operator is active, `"pad"` (`touch.js:342`). Within `< 350 ms` (`TAP_MAX_MS`) and `< 8 px` (`TAP_MAX_PX`), WebKit rejects the palm / claims the gesture and fires `pointercancel` -> `up(e)` (`touch.js:531`). Lines `472` (`penmodal`), `494` (`pad`), and `503` (`pending`) do not check `e.type === "pointerup"`.
  2. **Tap + cancelled palm (`> 1 s` after Pencil):** Finger 1 fires `pointerdown` (`id: 1`, `tapG.n = 1`); resting palm fires `pointerdown` (`id: 2`, `tapG.n = 2` at `touch.js:336`, `mode` becomes `"two"`); WebKit fires `pointercancel` for `id: 2` (`pointers.size === 1`, `tapG` kept with `n === 2`, `mode` becomes `"ignore"`); Finger 1 finishes its tap with `pointerup` (`id: 1`, `< 350 ms`, `!tapG.moved`). Line `526` sees `e.type === "pointerup" && tapG.n === 2` and runs `multiTap(2)`.
- **Blender receives:** Case 1: `mousemove` + `mousedown(LMB)` + `mouseup(LMB)` via `click()`. Case 2: `Ctrl+Z` (`ControlLeft` + `KeyZ` down/up) instead of a selection click (or `Ctrl+Shift+Z` Redo for two cancelled palm contacts).
- **User sees:** Rejected palm touches click UI buttons, deselect objects, add Knife cuts, or prematurely confirm `G`/`R`/`S`/`Bevel`; tapping to select while a palm brushes the bezel undoes the previous action (`↶ Undo`).
- **Smallest fix:** Require `e.type === "pointerup"` before `click(...)` at `touch.js:475`, `495`, and `504` (on `penmodal` `pointercancel`, leave modal unconfirmed); in `up(e)`, when `e.type === "pointercancel"` and `tapG`, set `tapG.moved = true`.
- **Synthetic test:** Dispatch `PointerEvent("pointerdown", {pointerId:1, pointerType:"touch", clientX:500, clientY:400})` then 40 ms later `PointerEvent("pointercancel", {pointerId:1, pointerType:"touch", clientX:500, clientY:400})`; wait 120 ms and assert zero `mousedown` events on `#canvas` (both idle and during `G`). Then dispatch `id:1` `pointerdown` -> `id:2` `pointerdown` -> `id:2` `pointercancel` -> `id:1` `pointerup` within 100 ms and assert `window.__multiTaps` is unchanged.

---

## 3. Simultaneous Pencil + finger/palm contacts (and `blur` / backgrounding) permanently leak pressed `MMB`/`LMB` and active stylus state

- **Status:** certain from code
- **File:** `demo/src/touch.js:321-332`, `378-382`, `470-484`, `508-525`; `demo/src/main.js:1485`, `1497-1499`; `blender/intern/ghost/intern/GHOST_SystemWeb.cc:437-449`
- **Event sequence:**
  1. **Finger drag then Pencil:** Finger 1 enters `orbit` (`MMB` down, `touch.js:412`) or `two` fallback zoom/pan (`Ctrl`/`Shift` + `MMB` down, `touch.js:447`). While Finger 1 stays down, Pencil fires `pointerdown` (`touch.js:326-331`), overwriting `mode = "pen"` without releasing `MMB` and pressing `LMB`. Pencil lifts (`touch.js:480-482`): `LMB` releases and `mode` becomes `"ignore"` (`pointers.size === 1`). Finger 1 lifts (`touch.js:521-525`): `mode` is `"ignore"`, so `MMB` `mouseup` never fires.
  2. **Pencil stroke then 3 palm/finger contacts:** Pencil is drawing (`mode = "pen"`, `LMB` down, `g_pen_active = 1`). Three touch contacts fire `pointerdown` (`touches.length >= 3` at `touch.js:378-382`), overwriting `mode = "ignore"` without releasing `LMB`. Pencil lifts (`touch.js:470-484`): `mode !== "pen"`, so `mouseup(LMB)` and `penData(false, e)` never run.
  3. **Focus loss (`blur` / `visibilitychange`) without `pointercancel`:** App switch or Split View focus transfer happens mid-touch/Pencil drag. `H32` (`main.js:1485, 1497`) tracks only `e.isTrusted` `mousedown`s and `e.pointerType === "mouse"`, and `touch.js` has no `blur` or `visibilitychange` reset.
- **Blender receives:** Unclosed `GHOST_kEventButtonDown` (`GHOST_kButtonMaskMiddle` in sequence 1; `GHOST_kButtonMaskLeft` plus stuck `g_pen_active == 1` and last stroke's pressure/tilt in sequence 2 if no pen `pointermove` fired after `"ignore"`).
- **User sees:** 3D View stays stuck orbiting on every cursor/hover move, or Blender stays stuck sculpting / box-selecting / header-drag-toggling with leftover Pencil pressure/tilt attached to subsequent finger taps.
- **Smallest fix:** Add a `resetGesture()` helper in `touch.js` that sends the matching `mouseup` (`orbit` -> MMB, `uidrag`/`pen` -> LMB, `two` -> `endTwo()`, `pad` with `padBase?.down` -> LMB + `padNoMods = false`), clears `longTimer`, and calls `penData(false, {})`. Call it before entering `pen`/`penmodal`, ignore touch `pointerdown` while `mode === "pen" || mode === "penmodal"`, and call `resetGesture()` + `pointers.clear()` on `window` `blur` and `document.hidden`.
- **Synthetic test:** Dispatch touch `pointerdown` (`id:1`) + `pointermove` after 90 ms to enter `orbit`, then pen `pointerdown` (`id:2`), pen `pointerup` (`id:2`), touch `pointerup` (`id:1`); assert `#canvas` receives `mouseup` with `button === 1`. Repeat with pen `pointerdown` (`id:1`) -> three touch `pointerdown`s (`id:2,3,4`) -> pen `pointerup` (`id:1`), asserting `mouseup` with `button === 0` and `g_pen_active === 0`.

---

## 4. Synthetic touch/Pencil `MouseEvent`s (including Pencil hover) wipe hardware `Shift`/`Ctrl`/`Alt` in GHOST, and `Cmd+Click`/`Cmd+Drag` drops its modifier

- **Status:** certain from code
- **File:** `demo/src/touch.js:191-193`, `204-210`, `389-394`; `blender/intern/ghost/intern/GHOST_SystemWeb.cc:428-430`; `demo/src/main.js:1383-1390`
- **Event sequence:**
  1. **Hardware `Shift`/`Ctrl`/`Alt` + touch or Pencil:** User holds `ShiftLeft` on a hardware keyboard (`GHOST_SystemWeb::handleKey` sets `modifiers_.LeftShift = true` at `GHOST_SystemWeb.cc:493`; `T9b` hides the on-screen touchbar at `touch.js:879`). While holding `Shift`, user taps/drags with a finger or strokes/hovers with Apple Pencil (`PointerEvent.shiftKey === true`). `mouse()` (`touch.js:207-209`) populates `MouseEvent` flags solely from `sticky.*` (`false`) and `extra.*`, ignoring `PointerEvent` / hardware modifier state. `GHOST_SystemWeb::handleMouse` (`GHOST_SystemWeb.cc:428-430`) overwrites `modifiers_.LeftShift = e->shiftKey` (`false`). (Pencil hover `pointermove` at `touch.js:393` also cancels any pending finger `rafMove` at `touch.js:191-193`.)
  2. **Hardware `Cmd` + click/drag:** User holds `Cmd` (`MetaLeft`) and clicks/drags with trackpad, mouse, finger, or Pencil. `main.js:1383` swallows `MetaLeft` `keydown` without asserting `ControlLeft` (`cmdCtrlDown` only activates on `Cmd+<key>` chords at `main.js:1387`), and `GHOST_SystemWeb.cc:428-430` ignores `e->metaKey`.
- **Blender receives:** `LeftShift` `KeyDown`, then `modifiers_` wiped to `false` on the synthetic `mousemove` preceding `mousedown`, so `GHOST_EventButton(Down)` and subsequent drags/keys run unmodified; `Cmd+Click`/`Cmd+Drag` arrives with `LeftControl = false` and `LeftOS = false`.
- **User sees:** Holding physical `Shift` + finger/Pencil tap replaces selection instead of multi-selecting; `Shift` + Pencil sculpts instead of smoothing; `Shift` + 1-finger drag orbits instead of panning; `Cmd+Click` in Outliner/Edit Mode and `Cmd+Drag` in Sculpt/Viewport act as plain unmodified clicks/drags.
- **Smallest fix:** Track live hardware modifier state (or forward `e.shiftKey`, `e.ctrlKey || e.metaKey`, `e.altKey` from the `PointerEvent`) into `mouse()` at `touch.js:207-209`; drop Pencil hover `pointermove` when a touch gesture is active (`mode !== "idle" && mode !== "pen" && mode !== "penmodal"`); map `e->ctrlKey || e->metaKey` to `GHOST_kModifierKeyLeftControl` in `GHOST_SystemWeb.cc:429`.
- **Synthetic test:** Dispatch `KeyboardEvent("keydown", {code:"ShiftLeft", key:"Shift", shiftKey:true})` on `window`, then `PointerEvent("pointerdown", {pointerId:1, pointerType:"pen", clientX:400, clientY:300, shiftKey:true})` on `#canvas`; assert the dispatched `MouseEvent("mousedown")` has `shiftKey === true`. Repeat with `MouseEvent("mousedown", {metaKey:true})` asserting Blender receives `Ctrl` modifier.

---

## 5. `1->2->1->0` and `2->3` finger transitions during modal operators (`mode === "pad"`) cause 120 Hz cursor jumps, premature confirm, leaked `LMB`, and stuck `padNoMods`

- **Status:** certain from code
- **File:** `demo/src/touch.js:141`, `207-209`, `341-345`, `367`, `378-382`, `400-402`, `486-500`
- **Event sequence:**
  1. Modal operator is active (`G`/`R`/`S`/`Bevel` with `blenderModal() === 1` or `modalArmed`, or Box Select `B` / `blenderModal() === 2` with `modalDrag = true`).
  2. Finger 1 (`id: 1`) touches viewport at `(300, 300)` -> `mode = "pad"`, `padNoMods = true`, `padBase = { bx: curX, by: curY, px: 300, py: 300, down: modalDrag }` (`touch.js:342-344`).
  3. **1->2:** Finger 2 (`id: 2`) touches at `(600, 500)`. Line `367` checks only `pending | orbit | uidrag`, so `mode` remains `"pad"`.
  4. **Moves with 2 fingers:** Both `id: 1` and `id: 2` hit `padMove(padBase.bx + (p.x - 300), ...)` (`touch.js:401`), alternating between Finger 1 and Finger 2 offsets (`+300 px` jump every event).
  5. **2->1:** When Finger 2 lifts within `< 350 ms` and `< 8 px` of `(600, 500)`, line `494` calls `click(curX, curY, 0)` (confirming the modal while Finger 1 is still dragging) and sets `mode = "idle"`. Even if Finger 2 moved `>= 8 px`, line `489`/`498` sets `mode = "idle"` (and sends `mouseup` if `padBase.down`), stranding Finger 1.
  6. **2->3:** If Finger 3 (`id: 3`) lands, line `378-381` sets `mode = "ignore"` without releasing `padBase.down` `LMB` and without clearing `padNoMods` (only lines `490` and `499` clear `padNoMods`).
- **Blender receives:** Rapidly oscillating `GHOST_EventCursor` positions on `1->2`; premature `LMB` confirm click (or Box Select `LMB Up`) on `2->1`; on `2->3`, leaked `LMB Down` (for `modalDrag`) and `shiftKey = ctrlKey = altKey = false` forced on all subsequent synthetic `MouseEvent`s (`!padNoMods` at `touch.js:207-209`).
- **User sees:** Brushing a second finger during `G`/`R`/`S`/`Bevel` violently teleports the transform and confirms it at a corrupted value when the second finger lifts; 3 fingers during Box Select leaves `LMB` stuck and breaks sticky `Shift`/`Ctrl`/`Alt` on the key bar afterward.
- **Smallest fix:** Store `padBase.id = e.pointerId` and ignore `pointermove`/`up` from other `pointerId`s while `padBase.id` remains in `pointers`; when `touches.length >= 3` (or whenever leaving `"pad"`), release `LMB` if `padBase?.down` and reset `padNoMods = false`.
- **Synthetic test:** Arm `G`, dispatch touch `pointerdown` (`id:1` at `300,300`), `pointermove` (`id:1` at `340,300`), `pointerdown` (`id:2` at `600,500`), `pointermove` (`id:2` at `601,500`), `pointerup` (`id:2` after 40 ms); assert no `mousemove` jumps near `curX + 300` and no `mousedown` confirm fires while `id:1` is down. Then test `id:1,2,3` down -> all up during `B`, asserting `mouseup(button=0)` fires and sticky `Shift` subsequently sets `MouseEvent.shiftKey === true`.

---

## 6. `cmdCtrlDown` (`ControlLeft`) and `heldRemap` (Czech QWERTZ `Y`/`Z`) bypass `heldKeys` and stay stuck down after `blur` / `visibilitychange`

- **Status:** certain from code
- **File:** `demo/src/main.js:1365`, `1371-1430`, `1458-1469`
- **Event sequence:**
  1. **Cmd chord + focus loss:** User holds `Cmd` (`MetaLeft` `keydown` stopped by `e.stopImmediatePropagation()` at `main.js:1383`) and presses `Z` (`Cmd+Z`): line `1385` calls `e.stopImmediatePropagation()`, lines `1388-1389` set `cmdCtrlDown = true` and dispatch untrusted `keydown("ControlLeft")`. `heldKeys` (`main.js:1459`, registered after line `1380` and guarded by `if (e.isTrusted)`) sees neither `MetaLeft` nor `ControlLeft`. Still holding `Cmd`, user presses `Cmd+Tab` (app switch), `Cmd+Space` (Spotlight), `Cmd+L`/`Cmd+T` (`CMD_KEEP`), or taps a Split View app -> `blur` / `visibilitychange` runs `releaseHeldKeys()` (`main.js:1461-1469`), which does not call `cmdRelease()`. `MetaLeft` is released outside the page.
  2. **Remapped key + focus loss:** User holds Czech `Z` (`code: "KeyY", key: "z"`): line `1413` calls `e.stopImmediatePropagation()`, records `heldRemap.set("KeyY", "KeyZ")`, and dispatches untrusted `keydown("KeyZ")` — also invisible to `heldKeys` — then `blur` fires.
  3. **`Cmd` released before chord key on Czech QWERTZ:** User presses `Cmd + KeyY` (`Ctrl+KeyZ`), releases `MetaLeft` first, then releases `KeyY` within 60 ms (`e.metaKey === false`): line `1403` (`if (e.metaKey && cmdCtrlDown)`) and line `1423` (`!heldRemap.has("KeyY")`) both miss it, leaking `keyup("KeyY")`.
- **Blender receives:** Unclosed `GHOST_kEventKeyDown(GHOST_kKeyLeftControl)` (`modifiers_.LeftControl = true`) in sequence 1; unclosed `GHOST_kEventKeyDown(GHOST_kKeyZ)` in sequence 2; unmatched `GHOST_kEventKeyUp(GHOST_kKeyY)` in sequence 3.
- **User sees:** Returning from `Cmd+Tab`, Spotlight, URL bar, or Split View leaves `Ctrl` permanently stuck (`S` saves instead of scaling, `Tab` switches modes, clicks act as `Ctrl+Click`) until `Cmd` is pressed and released again.
- **Smallest fix:** Call `cmdRelease()` inside `releaseHeldKeys()`, dispatch `keyup` for all entries in `heldRemap` and `heldRemap.clear()` on `blur`/`hidden`, and record active `Cmd`-chord physical codes in a `Set` so their `keyup` is swallowed even after `Meta` is released first.
- **Synthetic test:** Via Playwright `page.keyboard.down("Meta"); page.keyboard.down("z");` (so `e.isTrusted === true`), trigger `window.dispatchEvent(new Event("blur"))` without releasing `Meta`; assert `window` receives `keyup` for `code: "ControlLeft"` and subsequent `"s"` keydown does not trigger `Ctrl+S`. Repeat with `{code:"KeyY", key:"z"}` held across `blur`.

---

## 7. Stale `penModal` flag swallows the entire next Apple Pencil stroke (no `mousedown`, replaced by a click on lift)

- **Status:** certain from code
- **File:** `demo/src/touch.js:133-138`, `321-325`, `472-478`, `492-500`, `735-746`
- **Event sequence:**
  1. With `#canvas` focused, user presses hardware `F`, `G`, `R`, `S`, or `E` in a context that leaves no running modal operator (`G` Grab brush or `S` Smooth brush in Sculpt Mode; `F` Make Edge/Face in Edit Mode; typing `"sphere"` in Text Editor / Python Console / `F2` rename; or starting `G`/`R`/`S` on keyboard and confirming via finger tap at `touch.js:495`, mouse click, or key-bar `Enter`/`Esc` whose untrusted event is ignored at `touch.js:135`).
  2. `touch.js:137` sets `penModal = true` and nothing resets it (`blenderModal()` is now `0`).
  3. User touches Apple Pencil in the 3D Viewport and drags a sculpt/paint/selection stroke.
  4. `touch.js:321` checks `(penModal || modalArmed || blenderModal() === 1)` -> `true`, entering `mode = "penmodal"` instead of `"pen"`.
- **Blender receives:** Only `mousemove` events with `buttons = 0` (no `mousedown`) along the whole stroke, followed on Pencil lift (`touch.js:475`) by `click(x, y, 0)` at the final point.
- **User sees:** After pressing `G` or `S` to pick a Sculpt brush (or confirming a keyboard transform with a finger/trackpad), the next Apple Pencil stroke fails to draw/sculpt at all and only clicks at the lift point.
- **Smallest fix:** When `window.Module?._blender_web_modal_running` exists, use `blenderModal() === 1` instead of `penModal` (and reset `penModal = false` when `blenderModal() === 0` on `pointerdown`, on `pad` confirm, on `mousedown`, and on untrusted `Enter`/`Escape`).
- **Synthetic test:** In Sculpt Mode (or Edit Mode after pressing trusted `F`), verify `_blender_web_modal_running() === 0`, then dispatch pen `pointerdown` at `(400, 300)`, `pointermove` at `(480, 340)`, `pointerup` at `(480, 340)`; assert `mousedown` fires synchronously on `pointerdown` at `(400, 300)`.

---

## 8. Uncancellable `click()` (20/90 ms) and `modalDrag` (20 ms) timers invert `move`/`down`/`up` order across double-taps, fast slider drags, and Pencil strokes

- **Status:** certain from code
- **File:** `demo/src/touch.js:215-219`, `326-331`, `344`, `400-415`, `486-506`
- **Event sequence:**
  1. **Tap then immediate Pencil stroke / UI slider drag (`< 90 ms`):** Finger tap lifts at `T = 0` at `(100, 100)`. `click()` (`touch.js:215-219`) sends `mousemove(100, 100)` and schedules uncancelled `mousedown(100, 100)` at `T = 20 ms` and `mouseup(100, 100)` at `T = 90 ms`. At `T = 45 ms`, Pencil touches `(400, 300)` (`mousedown(400, 300)`, `touch.js:330`) or finger drags a UI slider `> 6 px` (`uidrag` `mousedown`, `touch.js:412`) and moves to `(430, 300)`. At `T = 90 ms`, the tap's timer fires `mouse("mouseup", 100, 100, 0, 0)`.
  2. **Fast double-tap (`< 70 ms` between lifts, e.g. Outliner rename):** Tap 1 lifts at `T = 0` (`down` @ 20, `up` @ 90); Tap 2 touches at `T = 35` and lifts at `T = 65` (`mousemove` @ 65 while Tap 1 `LMB` is held, `down` @ 85, `up` @ 155).
  3. **Box Select `pad` (`modalDrag`, `touch.js:344, 401, 487`):** `pointerdown` sets `padBase.down = true` immediately and schedules `mouse("mousedown", curX, curY, 0, 1)` for `T = 20 ms` using mutable `curX, curY`. Moving at `T = 8..16 ms` sends `mousemove(buttons=1)` *before* `mousedown` and mutates `curX, curY` so `mousedown` lands at the moved point instead of `(padBase.bx, padBase.by)`; lifting at `T = 10 ms` sends `mouseup` with no `mousedown`.
- **Blender receives:** Seq 1: `LMB Down(100,100)` -> `LMB Down(400,300)` -> `CursorMove(430,300)` -> `CursorMove(100,100)` + `LMB Up` mid-drag. Seq 2: `Down -> Down -> Up -> Up` instead of `Down -> Up -> Down -> Up`. Seq 3: `CursorMove` before `LMB Down` (shifted box start) or orphan `LMB Up`.
- **User sees:** A Pencil stroke or slider drag started right after a tap aborts after ~45 ms and snaps back to the tap position; fast double-taps fail to trigger Outliner rename; fast Box Select misses its initial corner.
- **Smallest fix:** Store active `click` timer IDs/payload and flush any pending `mousedown`/`mouseup` immediately when a new `pointerdown` arrives; in `modalDrag` (`touch.js:344`), capture `const { bx, by } = padBase` and flush the pending `mousedown(bx, by)` before the first `padMove` or `up`.
- **Synthetic test:** Dispatch touch tap (`pointerdown` @ `T=0`, `pointerup` @ `T=10` at `100,100`), then pen `pointerdown` @ `T=45` at `(400,300)`, `pointermove` @ `T=70..110`, `pointerup` @ `T=120`; record `#canvas` mouse events and assert strictly `mousedown(100,100) -> mouseup(100,100) -> mousedown(400,300) -> ... -> mouseup(430,300)`.

---

## 9. Final `pointerup` coordinates are dead code on Pencil/orbit/slider drags, and `holdMoves()` drops the initial 3-frame curve of 2D finger strokes

- **Status:** certain from code
- **File:** `demo/src/touch.js:160-174`, `199-202`, `410-415`, `466-467`, `473`, `480`, `509`, `513`
- **Event sequence:**
  1. **Last point lost:** During `pen`, `orbit`, or `uidrag`, `pointermove` updates `p.x, p.y`. On a fast flick-lift, `pointerup` arrives with a new `(e.clientX, e.clientY)`. In `up(e)`, line `466` reads `const p = pointers.get(e.pointerId)` (always truthy) without updating `p.x, p.y`, so `p ? p.x : e.clientX` at lines `473`, `480`, `509`, and `513` always uses stale `p.x, p.y` and never emits a final `mousemove` to `(e.clientX, e.clientY)`.
  2. **Initial 2D stroke curve lost:** In 2D painting editors (`Image Editor`, 2D `Grease Pencil`, where `inViewport()` is `false` -> `area === "ui"` -> `uidrag`), moving `> 6 px` sends `mousedown(p.x0, p.y0)` and starts `holdMoves()` (`touch.js:413`), waiting `3` main-loop steps (up to `250 ms`). Every `mousemove` during that settle window overwrites the single `held = { x, y, buttons }` variable (`touch.js:200`), discarding all intermediate curve samples.
- **Blender receives:** Seq 1: `GHOST_EventButton(Up)` at the previous `pointermove` position with no `GHOST_EventCursor` at `(e.clientX, e.clientY)`. Seq 2: `CursorMove(x0, y0)` -> `ButtonDown` -> single `CursorMove(x_n, y_n)` 3 frames later.
- **User sees:** Fast Pencil flicks and quick slider/orbit releases truncate their final segment; curved 1-finger strokes in 2D Paint / Image Editor begin with a straight chord across the first ~50–250 ms.
- **Smallest fix:** In `up(e)`, when `p && e.type === "pointerup"`, update `p.x = e.clientX; p.y = e.clientY` and emit `mouse("mousemove", p.x, p.y, 0, ...)` before `mouseup` for `pen`, `orbit`, and `uidrag`; buffer `held` moves in an array flushed in order once `PRESS_SETTLE_STEPS` completes.
- **Synthetic test:** Dispatch pen `pointerdown` at `(200, 200)`, `pointermove` at `(230, 200)`, and `pointerup` at `(290, 200)`; assert `#canvas` receives `mousemove` and `mouseup` at `clientX === 290` (currently `230`).

---

## 10. Czech dead keys (`´` / `ˇ`) are aborted in `#kbd-input` and emit `=` on `#canvas`; `Ctrl`/`Cmd` chords poison `kbdSeen`

- **Status:** certain from code (`#canvas` hardware dead-key precomposition: needs a real iPad)
- **File:** `demo/src/touch.js:587-603`; `blender/intern/ghost/intern/GHOST_SystemWeb.cc:221`, `471-489`, `517-527`; `blender/intern/ghost/intern/GHOST_SystemWeb.hh:54`
- **Event sequence:**
  1. **`#kbd-input` focused (after tapping a Blender text field):** User types Czech dead key `´` (`Equal`) or `ˇ` (`Shift+Equal`) followed by a letter (required on Czech layout for `ď, ť, ň, ó` and *all* uppercase accented letters `Č, Ř, Š, Ž, Ě, Á, Í, É, Ú, Ý`). WebKit fires `keydown(code: "Equal", key: "Dead")` and `input(inputType: "insertCompositionText", data: "ˇ")` on `#kbd-input`. `touch.js:596` ignores `"insertCompositionText"` (`d = ""`), and `touch.js:602` executes `inp.value = ""`, cancelling active IME composition (and even completed `"insertFromComposition"` events are ignored by line `596`).
  2. **`#canvas` focused (`F2` rename, trackpad click on field, Text Editor, Python Console):** `keydown(code: "Equal", key: "Dead")` hits `GHOST_SystemWeb::handleKey`, which maps `code: "Equal"` to `GHOST_kKeyEqual` with `utf8 = ""` (line `486` only drops empty `utf8` when `key == GHOST_kKeyUnknown`), and `<canvas>` has no IME composition (`GHOST_kCapabilityInputIME` off at `GHOST_SystemWeb.hh:54`).
  3. **`kbdSeen` leak:** Pressing `Cmd+C` or `Ctrl+A` while `#kbd-input` is focused hits `touch.js:587` (no `!e.ctrlKey && !e.metaKey && !e.altKey` guard), pushing `"c"`/`"a"` into `kbdSeen` without an `input` event to clear it, so the next `input`-only `"c"`/`"a"` insertion is dropped at line `599`.
- **Blender receives:** `GHOST_EventKey(GHOST_kKeyEqual, utf8="")` on the dead key, followed by unaccented ASCII (`"d"`, `"C"`) instead of `"ď"` / `"Č"`; dropped character after `Ctrl`/`Cmd` shortcuts in `#kbd-input`.
- **User sees:** Cannot type `ď, ť, ň, ó` or uppercase `Č, Ř, Š, Ž, Ě, Á…` via dead keys on a Czech keyboard; stray `=` appears in text fields / Text Editor.
- **Smallest fix:** Return `false` in `GHOST_SystemWeb::handleKey` when `strcmp(e->key, "Dead") == 0`; in `touch.js:587-603`, guard `kbdSeen` with `!e.ctrlKey && !e.metaKey && !e.altKey && !e.isComposing`, skip `inp.value = ""` during composition (`e.isComposing || e.inputType.includes("Composition")`), emit composed text on `compositionend`, and auto-focus `#kbd-input` whenever `textEditing()` turns true even without touch `pointerup`.
- **Synthetic test:** Focus `#kbd-input`, dispatch `KeyboardEvent("keydown", {code:"Equal", key:"Dead", isComposing:true})` and `InputEvent("input", {inputType:"insertCompositionText", data:"ˇ", isComposing:true})` (setting `inp.value = "ˇ"`); assert `inp.value` remains `"ˇ"` until `compositionend`, no `GHOST_kKeyEqual` reaches Blender, and `CompositionEvent("compositionend", {data:"Č"})` inserts `"Č"`.

---

## 11. Czech QWERTZ hardware keyboard breaks `Alt+Z` (Toggle X-Ray) and modal numeric `-` / `=` (`G X -2`)

- **Status:** certain from code
- **File:** `demo/src/main.js:1366-1370`, `1384`, `1408-1419`; `blender/intern/ghost/intern/GHOST_SystemWeb.cc:174-244`, `471-522`
- **Event sequence:**
  1. **`Alt+Z`:** User presses `Alt` + physical `Z` (`code: "KeyY"`, `altKey: true`, `key: "z"` or Apple Czech `"°"`) to toggle X-Ray. `fixCode(e)` (`main.js:1367`) exits immediately on `if (e.altKey || ...)` and keeps `code: "KeyY"`.
  2. **Modal numeric `-` / `=`:** During `G` -> `X`, user presses `-` on Czech layout (`code: "Slash", key: "-"`). `fixCode` only remaps `KeyA..KeyZ`, so `GHOST_SystemWeb::handleKey` sends `GHOST_kKeySlash` (`utf8 = "-"`). Pressing Czech `=` (`code: "Minus", key: "="`) sends `GHOST_kKeyMinus`. (Also, `CMD_KEEP.has(e.code)` at `main.js:1384` checks physical `e.code` before `fixCode(e)`, blocking `Cmd+Z` Undo on AZERTY where `Z` is `KeyW`.)
- **Blender receives:** `Alt + GHOST_kKeyY` instead of `Alt + GHOST_kKeyZ`; in modal numinput (which matches `GHOST_TKey`, not `utf8`), `EVT_SLASHKEY` (`1/x` reciprocal) instead of `EVT_MINUSKEY` (negate), and `EVT_MINUSKEY` when `=` was pressed.
- **User sees:** `Alt+Z` does not toggle X-Ray on Czech keyboards despite `Z` and `Cmd+Z` working on that key; typing `G X -2` toggles `1/x` instead of `-2`.
- **Smallest fix:** Cache detected letter remaps (`KeyY -> KeyZ`, `KeyZ -> KeyY`) from unmodified keypresses and apply them even when `e.altKey` is set (and check `CMD_KEEP` against remapped `fc`); outside `textEditing()`, remap ASCII operator punctuation (`"-" -> "Minus"`, `"=" -> "Equal"`, `"/" -> "Slash"`) when `!e.altKey`.
- **Synthetic test:** Dispatch `{code:"KeyY", key:"z"}` once (or directly `{code:"KeyY", key:"z", altKey:true}`) in 3D View and assert `space_data.shading.show_xray` toggles; start `G`, press `X`, dispatch `{code:"Slash", key:"-"}` then `{code:"Digit2", key:"2", shiftKey:true}` + `Enter`, and assert object delta X is `-2.0`.

---

## 12. Missing canvas-offset subtraction, `#kbd-input` at `bottom: 0` under iPadOS soft keyboard, frozen `web_dpr()`, and unclamped `curX`/`curY` shift coordinates on keyboard open, zoom, rotation, or Split View

- **Status:** needs a real iPad (for iOS Safari soft-keyboard `visualViewport` pan; `clientX` vs `targetX`, frozen `web_dpr()`, and unclamped `curX`/`curY` are certain from code)
- **File:** `demo/src/touch.js:139`, `232-257`, `343-344`, `435`, `582`, `605`; `blender/intern/ghost/intern/GHOST_SystemWeb.cc:250-260`, `288`, `341-346`, `424-425`, `532-545`
- **Event sequence:**
  1. **Soft keyboard / non-zero canvas rect:** Focusing `#kbd-input` at `position: fixed; left: 0; bottom: 0` (`touch.js:582`) places the focused input under the ~350 px iPadOS soft keyboard, causing WebKit to pan `visualViewport` upward (`canvas.getBoundingClientRect().top < 0`) without firing `window` `resize` (`GHOST_SystemWeb.cc:288`). `handleMouse` (`GHOST_SystemWeb.cc:424-425`) uses canvas-relative `e->targetX/Y` (`clientX - rect.left`, `clientY - rect.top`), whereas `inViewport()` (`touch.js:232-246`), `gizmoPossible()` (`touch.js:248-257`), and `blender_web_touch_nav()` (`touch.js:435` -> `GHOST_SystemWeb.cc:342`) pass raw viewport `e.clientX/Y`.
  2. **DPR / browser zoom change:** Changing Safari Page Zoom (`AA`) or moving between iPad Retina (`dpr = 2`) and an external Stage Manager display (`dpr = 1`) leaves `web_dpr()` (`GHOST_SystemWeb.cc:250-260`) returning its one-shot `static double v` and `handleResize()` (`GHOST_SystemWeb.cc:532-545`) never updates `window_->set_native_pixel_size(...)`.
  3. **Rotation / Split View narrow:** User taps at `x = 1050` in landscape (`1180 px`), rotates to portrait (`820 px`) or narrows Split View (`500 px`), then taps `B` or `G` on the key bar -> `pad` (`touch.js:343-344`) starts at `curX = 1050` off-canvas (or `(0, 0)` at startup before any tap, `touch.js:139`).
- **Blender receives:** `GHOST_EventTrackpad` pivot and `inViewport` classification offset by `(rect.left, rect.top)` relative to `GHOST_EventCursor`; stale startup `dpr` scaling on resize/mouse coordinates; out-of-bounds `(1050, curY)` or `(0, 0)` `pad` cursor/box-select start.
- **User sees:** Soft keyboard pans the canvas and misaligns 2-finger zoom pivots and viewport/UI hit regions; Page Zoom or external monitor move mis-scales coordinates; `B` / `G` from the key bar after rotating to portrait starts outside the viewport.
- **Smallest fix:** Move `#kbd-input` to `top: 0` (`touch.js:582`) and reset scroll on `visualViewport` `resize`/`scroll`; subtract `canvas.getBoundingClientRect().{left,top}` in `inViewport`, `gizmoPossible`, and `blender_web_touch_nav` (while still passing `clientX/Y` to `MouseEvent`); initialize `curX, curY` to canvas center and clamp on resize; refresh `web_dpr()` and `window_->set_native_pixel_size(...)` in `handleResize()`.
- **Synthetic test:** Offset `#canvas` (`style.top = "-180px"`), dispatch a 2-finger pinch centered at `clientY = 250` (`canvasY = 430`), and assert `inViewport` and `blender_web_touch_nav` receive `y === 430`. Tap at `x = 1050`, resize `#canvas` to `600x800`, arm `B` + touch drag, and assert `mousedown` `clientX <= 600`.

---

## Checked and Found Correct

- **Pure-finger `1->2` and `2->3` during `orbit` and `uidrag` (slider drag):** `1->2` (`touch.js:367-377`) clears `longTimer`, sends `mouseup` for the active button (`0` for `uidrag`, `1` for `orbit`), and starts `two`; `2->3` (`touch.js:378-382`) calls `endTwo()`, which releases fallback `MMB` and sends a modifier-free `mousemove` (`touch.js:305-311`) so temporary `Ctrl`/`Shift` do not leak into subsequent keys, then latches `mode = "ignore"` until all fingers lift.
- **Two-finger trackpad pan/pinch thread sync (`blender_web_touch_nav`):** `GHOST_SystemWeb.cc:102-118, 312-381` protects `g_tnav_*` with `g_tnav_mutex`, accumulates `dx`/`dy`/`mag` across main-thread events between Blender frames, carries sub-pixel remainders (`rest_*`), drops stale remainders after `> 250 ms`, and preserves an already-held `LeftShift`.
- **Palm Undo/Redo guard while drawing with Pencil:** `multiTap` (`touch.js:285-286`) suppresses 2/3-finger Undo/Redo while any `"pen"` pointer is present, within `1000 ms` after Pencil lift, during active modals, or while `<input>`/`<textarea>` is focused.
- **Duplicate WebKit compatibility mouse events on tap:** `touchstart`/`touchmove`/`touchend`/`touchcancel` are cancelled with `{ passive: false }` on `#canvas` (`touch.js:535-537`).
- **Pointer Lock suppression for touch and Pencil:** `touch.js:82-101` exits active Pointer Lock and blocks `requestPointerLock` whenever `lastPointerType !== "mouse"`, keeping synthetic absolute coordinates working during continuous-grab operators.
- **Caps Lock and key repeat:** `GHOST_SystemWeb.cc:231, 476-505, 521` handles `CapsLock` without latching `LeftShift`, extracts multi-byte UTF-8 glyphs (e.g. `ě, š, č, ř, ž`) only on `keydown`, and forwards `e->repeat` (preserved through `fixCode` at `main.js:1416` and `fixKey` at `touch.js:564`).
- **`#kbd-input` shortcut passthrough and paste bridge:** `isEditableTarget` (`main.js:1350-1352`) excludes `#kbd-input` so `Tab`, `Cmd+A/C/V/Z`, and `paste` reach Blender while soft-keyboard editing is active, and `window.__lastCtrlV` (`main.js:1392`, `touch.js:591`) prevents double-pasting on `Cmd+V`.
- **Trusted mouse button and plain hardware key release on focus loss:** `heldKeys` and `H32` (`main.js:1458-1500`) release non-remapped, non-`Cmd` trusted keys and real mouse buttons (`pointerType === "mouse"`) on `blur`, `document.hidden`, off-canvas `mouseup`, `pointercancel`, and `mousemove` with `e.buttons === 0`.
