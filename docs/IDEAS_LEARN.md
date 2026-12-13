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
