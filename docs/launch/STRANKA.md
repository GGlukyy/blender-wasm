# STRANKA — landing page (itch + README)

## Část 1 — plán (česky)
- Jedna stránka: itch.io (hlavní) + README na GitHubu (stejný text, kratší).
- **Jméno:** bez slova „Blender". Pravidla a co dnes porušujeme: `STRATEGIE.md` sekce 6.
- „Blender" smí být jen v **popisu** („unofficial port of Blender"), menší než naše jméno.
- Ikona: **vlastní**, ne logo Blenderu.
- 3 návrhy jmen. Rychlé hledání 12. 12.: žádný produkt s tímto jménem jsem nenašel. Ochranné známky, domény, itch/GitHub jména: TODO: ověřit.
  1. **Polyslate** — polygon + slate (tablet). Krátké, dobře se vyslovuje. ← moje doporučení
  2. **Tabula 3D** — „tabule/tablet". Pozor: existuje „TABULA FaçadeSignage" (3D vizualizace fasád) → riziko záměny.
  3. **Wasmodel** — wasm + model. Pro vývojáře, pro artisty nic neříká.
- Podtitul: „Unofficial port of Blender for the browser".
- Odkaz na formulář: placeholder `FEEDBACK_FORM_URL`.

## Část 2 — co natočit (ty)
1. **iPad + Pencil (10–15 s, GIF):** kostka → Tab (lišta) → Edit mode → E extrude → Sculpt tahy Pencil → 2 prsty pan+zoom.
2. **Otevření bez instalace (zrychlit):** Safari → odkaz → úvodní obrazovka → Launch → Blender běží. Pak „Přidat na plochu" + start v režimu letadlo.
3. **PC Chrome (10 s):** Material Preview nebo Geometry Nodes — „stejný Blender, jen v prohlížeči".
- GIF max ~10 s, ≤ 5 MB. Hlavní video 30–60 s.
- Před natáčením: **česká hláška na obrazovce** (banner) by v EN videu mátla → schovat nebo počkat na překlad.

## Část 3 — EN text stránky (draft)

# <NAME>
**Unofficial port of Blender to the browser — WebAssembly + WebGPU. No install. Desktop Chrome/Edge and iPad Safari with touch and Apple Pencil. Beta.**

This is the open-source [Blender](https://www.blender.org) 3D software (5.3), compiled for the web. Not affiliated with or endorsed by the Blender Foundation. Blender is a trademark of the Blender Foundation.

It is a fork of [HeyPuter/blender-wasm](https://github.com/heyputer/blender-wasm), with work on speed, rendering bugs, touch/Pencil input and iPad workflow.

### What works
- Modeling, Edit Mode, Sculpt, UV, Texture Paint, Grease Pencil, Geometry Nodes.
- Viewport: Solid, Material Preview, Rendered (EEVEE).
- Open, save, import, export (.blend, OBJ, FBX, glTF, PLY…).
- Python and add-ons installed from disk.
- Touch: 1-finger orbit, 2-finger pan + pinch zoom, long press = right click, Apple Pencil as the mouse (with pressure and tilt), on-screen key bar, hardware keyboard.
- 2-finger tap = Undo, 3-finger tap = Redo (beta).
- Autosave every 30 s into browser storage. After a crash it reopens your work.
- Offline after the first load ("Add to Home Screen" on iPad).
- Full build (default on computers with more than 4 GB RAM) adds Cycles (CPU), fluid simulation and video export (MP4 without sound). On iPad it is an opt-in "full version (experimental)" — needs more memory.

### Requirements
- **Desktop:** Chrome or Edge with WebGPU and a real GPU. Without a GPU the page warns you (software rendering is extremely slow). Other browsers: not tested.
- **iPad:** iPadOS 26+ with Safari (WebGPU since Safari 26: https://github.com/gpuweb/gpuweb/wiki/Implementation-Status).
- **Tested on:** iPad Air (M1, 8 GB). Blender uses about 2 GB on iPad. iPads with less memory: untested, likely to crash.
- **First load:** about 65 MB download on iPad, 80 MB for the full build. Later starts come from the cache.
- First open of a workspace may show "compiling shaders" for a moment. Cached afterwards.

### Known limitations
- Beta. Expect bugs; please report them.
- Slower than desktop Blender and than native iPad apps.
- No sound. No UI translations (English only). No Alembic/USD, no motion tracking solver, no glTF Draco compression.
- No Cycles on iPad in the default build (EEVEE/Workbench only).
- iPad: heavy scenes (high Subdivision, big Remesh) can crash the tab. A memory meter warns you; save often.
- iPad: "Out of memory" → close the tab completely and open it again.
- Long session → switching to Rendered can freeze. Save first.
- Running it in two tabs doubles memory; the page warns you.
- If desktop Blender does the same thing, it is a Blender bug, not this port's.
- Add-ons written in pure Python work (13 of 14 popular ones tested: LoopTools, Bool Tool, F2, Magic UV…). Add-ons with compiled parts or `ctypes` (UniV) do not.

### FAQ
**Is it official?** No. Independent, unofficial port. Not affiliated with the Blender Foundation.

**Is it free? Licence?** Free, GPL (like Blender). Source: https://github.com/GGlukyy/blender-wasm and https://github.com/GGlukyy/blender.

**Does it save .blend files?** Yes. On iPad, Ctrl+S (💾 on the key bar) downloads the .blend to the Files app. Open with File ▸ Open. Desktop Chrome can also work in a local folder.

**Offline?** Yes, after the first full load. On iPad: Share → Add to Home Screen. Updates install by themselves when you are idle; your scene is saved and restored.

**Privacy — do my files leave my device?** No. Blender runs locally in your browser. Your files stay in browser storage or go where you save them. The published build has no analytics and no telemetry. The host (GitHub Pages / itch.io) sees normal web requests like any website. No third-party requests: the start page font is served by the app itself.

**Why not the native iPad port?** [-=S=-](https://github.com/arshlevon/-S-) runs Blender natively on iPad and is faster — try it if you can sideload. This one needs no install and also runs on PC, Mac and Chromebook from the same link.

### Feedback
Form: `FEEDBACK_FORM_URL` · Issues: https://github.com/GGlukyy/blender-wasm/issues
Please include: device, browser, steps, screenshot.

### Credits and licence
- Blender © Blender Authors (GPL).
- Original web port: [HeyPuter/blender-wasm](https://github.com/heyputer/blender-wasm) and [HeyPuter/blender](https://github.com/heyputer/blender), modified 2026.
- All licence texts and the exact source commits: "Licences and source code" on the start screen.
- Reference for some WebGPU fixes and the OpenSubdiv build: [gessa-ai/blender-web](https://github.com/gessa-ai/blender-web) (GPL-2.0-or-later). Full list incl. libraries: `docs/THIRD_PARTY.md`.
- Touch ideas inspired by [-=S=-](https://github.com/arshlevon/-S-); no code copied.
- Node assets: Blender Essentials (CC0).
