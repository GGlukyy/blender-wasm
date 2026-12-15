# E1 — interactive lessons in the real Blender (idea, Lukáš 13. 12., after klauzury)
Goal: "Unity Learn in-editor tutorial" for Blender, zero install: one link opens Blender + start .blend + lesson panel; each step is checked live in the scene.
MVP (1 lesson, e.g. "Low-poly mug in 10 min", 6–8 steps):
- `?lesson=<url or id>` → lesson JSON: title, start .blend URL, steps [{text cs/en, gif?, check: python expr or named check fn, hint: UI element to highlight}].
- Shell panel (left/top drawer, collapsible, touch friendly): step text, ✓ when check passes (poll ~2×/s via Python), Next, "Show me" (highlight region/button if possible, else text hint), progress.
- Checks via Python (read-only scene queries: modifier exists + value, object count, mode, material assigned, vertex count range).
- Safety: lesson files = data (JSON) + whitelisted check fns, no arbitrary Python from remote URLs (or sandboxed eval of expressions only).
- Depends on F1 "open .blend from link" (`?file=`, CORS hosts, auto-run scripts forced off, confirm dialog with domain + size, size limit).
Later: author mode (record operator history from Info log → draft steps), lesson gallery page, teacher class link, completion export.
Test plan: lesson_win.sh walks the MVP lesson by scripted ops → all steps ✓; wrong action → not ✓.

# E2 — live demos for sellers (idea, Lukáš 15. 12.)
- **Add-on demo on the product page**: iframe/embed `?addon=<url>&file=<demo.blend>&demo=1` → Blender opens with the add-on installed + a prepared scene + optional E1 lesson ("try: select the cube, press Generate"). Only pure-Python add-ons (no compiled .so/.dll on wasm). Must fit iPad memory → small demo scenes.
- **Asset preview in real Blender** (vs three.js approximation): exact EEVEE materials, node trees, modifiers, rigs, topology/wireframe/UVs inspectable before buying.
- Protection reality: anything shown in the browser is downloaded to the client → a determined user can extract it (dev tools). Add-ons for Blender are GPL anyway (bpy code) → sellers already sell support/updates/convenience, not secrecy. Options: dedicated **lite/demo build** of the add-on (feature-limited, watermark, works only on the demo scene), decimated/watermarked asset preview, demo mode hides Save/Export (soft, bypassable). State this honestly to sellers.
- Embed requirements: COOP/COEP isolation inside an iframe (cross-origin isolation needs the host page headers too → may need "open in new tab" fallback), file/add-on from CORS-enabled hosts, size limits, auto-run scripts only for the add-on the seller embeds (explicit, shown to the user).
