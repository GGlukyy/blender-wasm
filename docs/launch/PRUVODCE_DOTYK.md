# Touch & Apple Pencil guide

How to use this unofficial browser port of Blender on an iPad (Safari, iPadOS 26+).
It describes the current build. Items not yet confirmed on a real iPad are marked.

## The basics
| You do | Blender gets |
|---|---|
| **Apple Pencil** touch / drag | Left mouse button: select, draw, sculpt, paint, move gizmos, click buttons. Pressure and tilt are passed to Blender |
| Pencil hover | Mouse move (hover highlights) |
| **1 finger drag** | Orbit the 3D view (middle mouse). Turn on sticky **Shift** in the key bar and the same drag pans |
| **1 finger tap** | Left click (select) |
| **1 finger long press** (0.5 s) | Right click (context menu) |
| **2 fingers** drag + pinch | Pan and zoom at the same time (like a Mac trackpad). Works in the 3D view, UV/Image editor, node editors, Outliner, timeline, graph editor, text editor, Properties (pinch zooms panels) |
| **2-finger tap** (quick, no movement) | Undo (a small "↶ Undo" toast appears) |
| **3-finger tap** | Redo ("↷ Redo" toast) |
| Real mouse / trackpad | Works natively, untouched |

Pinch zoom is exact: spread your fingers 2× and the view gets 2× closer. In camera view (Numpad 0) a pinch scales the camera frame.

Tap gestures do nothing while a modal tool is running (G/R/S…) or while you type in a text field, and they do not fire after a real pan or pinch.
*(2/3-finger taps: tested on PC and in iPad-simulation; real-iPad confirmation pending.)*

## The key bar (bottom of the screen)
Appears on touch devices once Blender is running.
- First row: **Esc, Enter, Tab, A, G, R, S, X, Y, Z, Del, 1, 2, 3, ⌂ (Home = view all), ↶ Undo, ↷ Redo**, and the sticky modifiers **Shift, Ctrl, Alt**.
- **⋯** opens a second row: E, F, B, C, D, H, I, K, M, N, P, T, Q, W, Space, ⌫, **F2** (rename), **F3** (operator search), `.`, `-`, `/`, and 💾 (Ctrl+S save).
- **📁** opens the file manager (upload / download), **⌨** opens the on-screen keyboard (for typing in fields, renaming, F3 search), **✕** collapses the bar.

### Sticky Shift / Ctrl / Alt
Tap **Shift** once: it turns blue and stays "held down" until you tap it again. Use it for Shift+click (add to selection), Shift+A (Add menu: Shift, then A), Ctrl+click, Alt+click, and for panning with 1 finger. Tap it off when done.

### Modal tools (G / R / S / E / B / K …)
Press **G** (or R, S, E…) on the bar: the bar gets a blue outline and **one finger becomes a trackpad** — drag anywhere to move the value, **tap to confirm**, **Esc** to cancel. Other examples: **B** box select (drag as a rectangle), **K** knife (tap points, **Enter** to finish), **Ctrl+R** loop cut (place, then slide). With the Pencil: while a modal tool runs, the Pencil moves the cursor and **lifting it confirms**.

### Hardware keyboard
Connect a keyboard and just type; Blender receives real keys. The first time the page sees a physical key, the key bar **collapses to a small ⌨ pill** and stays collapsed next time; tap the pill to bring the bar back (✕ also collapses it now instead of removing it). Shortcuts like Shift+A, Ctrl+S, Tab, Space work as on desktop.

### F3 search
Open **⋯** → **F3** (or press F3 on a keyboard), then use **⌨** to bring the on-screen keyboard and type the operator name.

## Menus and panels with a finger
- Tap a menu to open it, drag the finger over items (highlighting follows the finger) and release to run an item.
- Menus and popovers over the 3D view do not orbit the view behind them.
- A menu longer than the screen shows an arrow; scroll it with **2 fingers**.
- Number fields and sliders can be dragged with a finger. Tap a field without dragging to type a value (⌨ opens the keyboard).

## Sculpt / Paint tips
- **Pencil paints, fingers navigate.** In Sculpt, Texture Paint, Weight/Vertex Paint, Image Editor paint and Grease Pencil draw, 2-finger pan/zoom creates no stray stroke, and lifting one finger first does not make the view jump.
- Use the **Pencil** for strokes; fingers for the camera.
- Sculpt and Texture Paint are heavy: start with a lower-poly mesh; if the memory label turns red, save.
- First switch to Material Preview / Texture Paint / Sculpting may show "compiling shaders" for a moment — wait for it to finish (cached afterwards).

## Saving and opening files
- **Save:** Ctrl+S (💾 on the bar). On iPad/Safari the file is downloaded → Files app. Chrome desktop can write to a mounted local folder.
- **Open:** File ▸ Open → pick a `.blend` from Files. **File ▸ Import** (OBJ, FBX, glTF, STL…) opens the Files picker at once; you can pick several files. Exports and renders are offered for download (also in 📁).
- **Pictures:** Image ▸ Open, an Image Texture node or Add ▸ Image ▸ Reference open the picker too. You can also drag a picture from Files or Photos (Split View): into the 3D View = reference image, into the Shader Editor = texture node. iPad photos (HEIC) are converted to JPEG. If a picture of the same name is already in the project, Blender asks whether to replace it or keep both.
- **Autosave:** every 30 s (only when the scene changed). After a crash or tab kill, the next start reopens your work by itself (banner with a *Discard* button). If that restore crashed too, it only offers it. The file is `_autosave.blend` in 📁. Work you did not open is kept: **File ▸ Restore autosave from …** (the last 8). A red bar "The autosave does not work" means the browser storage is full: tap *Download a copy now*.
- Safari can kill background tabs: save before switching apps.
- Files kept only in the browser (📁) can be deleted by Safari after 7 days without a visit, unless the app is on the Home Screen. Download what you need.
- A **private window** has no storage: Blender runs, but without autosave.

## Install as an app, offline, updates
- Safari → Share → **Add to Home Screen**: full screen, no Safari bars, and offline after the first full load.
- Updates are checked at startup; if a new version appears while you work, it waits until you are idle, saves your scene to autosave, then reloads and restores it. If you have a finished render or an export you did not download, it asks first (*Update now* saves them to 📁). A short "✅ Updated" note appears.

## Running twice (warning)
If Blender is already open in another tab/window (or the Home Screen app), a warning appears ("⚠️ Blender is already open elsewhere"): two Blenders = double memory on the iPad and may crash. Close the other one (the page can save its work first).

## Good to know
- **Add-ons**: drag the `.zip` into Blender, or Edit ▸ Preferences ▸ Add-ons ▸ ⌄ ▸ Install from Disk. Pure Python add-ons work, ones with compiled parts do not.
- No sound. No Cycles in the default iPad build (opt-in "full version (experimental)" on the start screen has it, but needs more memory). Blender UI in English only. Full list: see the project page.
- Messages of the web page itself (banners, key-bar tooltips, start screen) follow your device language: Czech/Slovak → Czech, anything else → English. Change it in ⚙ Settings on the start screen, or with `?lang=en` / `?lang=cs` at the end of the address (remembered); `?lang=auto` goes back to the device language.
- **Start screen ⚙ Settings**: *Launch automatically* (Blender starts by itself next time; a *Stop* chip shows for 3 s while loading; `?splash=1` always shows the start screen; after a crash during start it switches itself off), page language, and on iPad *Full version (experimental)* + CJK fonts. ⓘ shows build, storage and *Clear data…*.
- "Out of memory" → close the tab completely and reopen.
- Material Preview / Rendered look grainy while you move the view; when you stop, the image cleans up within a second or two (16 samples, then the GPU rests).
- Known: the first touch after a long idle can feel delayed. We are measuring it — please report it (device, how long idle).
