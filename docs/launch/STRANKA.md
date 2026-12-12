# STRANKA — plán landing page (itch + README)

## Část 1 — plán (česky)
- Stránka je jedna: itch.io (hlavní) + README na GitHubu (stejný text, kratší).
- **Název — trademark:** Blender Foundation: "Blender" nesmí být v názvu produktu, appky ani domény; nesmí se naznačovat schválení; logo nepoužívat (https://www.blender.org/about/logo/ , https://www.blender.org/?p=94341; úplná policy blender.org/about/trademark-policy — TODO: otevřít a přečíst). V textu lze pravdivě psát "neoficiální port Blenderu".
- 3 návrhy jmen (nekolidují se slovem Blender; TODO: ověřit dostupnost na itch/GitHub/Google a cizí ochranné známky):
  1. **Tabula 3D** — "modeling v tabletu/prohlížeči".
  2. **Wasmodel** — wasm + model (nápadné pro vývojáře).
  3. **Polyslate** — polygon + slate (tabule), pro iPad.
  Podtitul (povoleno textem): "Unofficial port of the open-source Blender to the browser".
- Co natočit (3 záběry, viz sekce 2). GIF max ~10 s, ≤ 5 MB; hlavní video 30–60 s.
- Do README doplnit odkaz na formulář (placeholder `FEEDBACK_FORM_URL`).
- Odstranit z README shields s logem Blenderu (`logo=blender`) před big launchem.

## Část 2 — záběry k natočení (Lukáš)
1. **iPad + Pencil:** výchozí kostka → Tab (lišta) → Edit mode → extrude (E) → Sculpt tahy Pencil, prsty 2× pan+zoom. (10–15 s, GIF)
2. **Otevření z odkazu bez instalace:** Safari → klepnutí na odkaz → úvodní obrazovka → Launch → Blender běží (zrychlit video). Ukázat "Add to Home Screen" a offline start.
3. **Material Preview + Shading/Texture Paint** nebo Geometry Nodes na PC v Chrome — "stejný Blender, jen v prohlížeči". (10 s)

## Část 3 — EN text stránky (draft)

# <NAME> — Blender in the browser (unofficial)
**Real Blender, compiled to WebAssembly + WebGPU. No install. Works on desktop Chrome/Edge and on iPad Safari with touch and Apple Pencil.**

Unofficial port of the open-source [Blender](https://www.blender.org) software. Not affiliated with or endorsed by the Blender Foundation. "Blender" is a trademark of the Blender Foundation.

### What you get
(true per `README.md`, `docs/INVENTURA.md`, `docs/STATUS.md`; re-check before publishing)
- Modeling, Edit Mode, Sculpt, UV, Texture Paint, Grease Pencil, Geometry Nodes.
- Viewport: Solid, Material Preview, Rendered (EEVEE).
- Open, save, import, export (.blend, OBJ, FBX, glTF, PLY…; checked against desktop 5.3 in tests).
- Add-ons from disk.
- Touch: 1-finger orbit, 2-finger pan + zoom, long-press right click, Apple Pencil as the mouse, on-screen key bar, hardware keyboard supported. Tapping with 2 fingers = Undo, 3 fingers = Redo (iPad feel test pending → TODO: ověřit na iPadu před publikací).
- Autosave every 30 s into browser storage; offline after the first load (Add to Home Screen / installable).
- Desktop Chrome build also includes Cycles (CPU), fluid simulation and video export (on iPad: opt-in "Full version (experimental)").

### Requirements
- **Desktop:** a browser with WebGPU — current Chrome or Edge. Needs a real GPU (software rendering is warned about).
- **iPad:** iPadOS 26 or newer with Safari (WebGPU shipped in Safari 26: https://github.com/gpuweb/gpuweb/wiki/Implementation-Status). Tested on iPad Air (M1). Other iPads: TODO: ověřit.
- **RAM:** iPad kills tabs that use too much memory; heavy scenes (high Subdivision, big remesh) can crash the tab. A memory meter is shown; autosave helps. Exact minimum RAM: TODO: ověřit.
- HTTPS site with isolation headers (handled by the site itself; first load may reload once).
- Download size: TODO: změřit z `manifest.json` (tens of MB).

### Known limitations (honest list)
- No Cycles on iPad lean build (EEVEE/Workbench only); Cycles only in desktop build.
- No sound (VSE audio, speakers), no motion tracking solver, no Alembic/USD export, no Draco glTF compression, English UI only (`docs/INVENTURA.md`).
- Heavy scenes in Material Preview / Rendered can be slow on iPad; long sessions → switch to Rendered may freeze → save first (README).
- "Out of memory" on iPad → close the tab completely and open again.
- Wireframe shader node shows no lines (STATUS).
- Running Blender in two tabs at once doubles memory; the page warns you.
- First open compiles shaders (a "compiling shaders" note appears); later opens are cached.
- Some results differ between Windows and Linux desktop Blender too (UPSTREAM.md) — those are Blender's, not ours.
- iPad Pencil/touch feel is still being tuned; please report.

### FAQ
**Is it official?** No. Independent port, not affiliated with the Blender Foundation.
**Is it free? Licence?** GPL (same as Blender). Source: https://github.com/GGlukyy/blender-wasm and fork https://github.com/GGlukyy/blender.
**Does it save .blend files?** Yes. On iPad/Safari, Ctrl+S downloads the file (Files app); open via File ▸ Open (upload dialog). Chrome desktop can mount a local folder (File System Access). Autosave copy: `/opfs/home/_autosave.blend` (📁 button).
**Offline?** Yes after the first full load (service worker); on iPad use Add to Home Screen. Updates apply on next start/automatically when idle.
**Privacy — do my files leave my device?** Files stay in the browser/your device; Blender runs locally in WebAssembly. Telemetry is off unless `?tel=1` (`docs/`, `telemetry.js` — TODO: ověřit co přesně a zda je analytika v Pages buildu: ADR-O1b říká "bez Puter analytiky"). If itch.io hosts it, itch's own page analytics may apply (TODO: ověřit).
**Why not the native iOS port?** Different approach: this needs no install or App Store and also runs on PC/Chromebook.
**Does Python/add-ons work?** Python yes; add-ons from disk (README). MCP server exists in the repo (`mcp/`), not a launch feature.

### Feedback
Form: `FEEDBACK_FORM_URL` · Issues: https://github.com/GGlukyy/blender-wasm/issues · Include device, browser, steps, screenshot.

### Credits and licence
- Blender © Blender Foundation and contributors (GPL).
- Original WebAssembly port: [HeyPuter/blender-wasm](https://github.com/heyputer/blender-wasm).
- Reference for WebGPU solutions and OpenSubdiv build: [gessa-ai/blender-web](https://github.com/gessa-ai/blender-web) (GPL-2.0-or-later), see `docs/THIRD_PARTY.md` (also numpy, FFTW, FFmpeg/x264, libwebp, OpenJPEG, libharu, SQLite, bzip2, GMP, Manifold, coi-serviceworker idea).
- Touch ideas inspired by -=S=- ([arshlevon/-S-](https://github.com/arshlevon/-S-)); no code copied (`docs/T8_SHARIT.md`).
- Node assets: Blender essentials (CC0).
