# UPSTREAM — candidate bugs of Blender itself (CLAUDE.md 3b). Desktop 5.3.0 (02f0899d78e3, Windows, `-b --factory-startup`).
Only REPRODUCED get a ready report. Scripts in `scripts/upstream/`.

| # | candidate | verdict | notes |
|---|---|---|---|
| 1 | Edit Mode undo step size 0 → `undo_memory_limit` ignored | **REPRODUCED** (6. 12.) | `editmesh_undo_count.py` (12 steps, each moves all 33k verts) limit 0 → 12 undos, **limit 1 MB → still 12 undos**; control `objmode_undo_count.py` (same moves in Object Mode): limit 1 MB → 1 undo. Code: `editmesh_undo.cc` never sets `undo_size`. Report below. |
| 2 | `uv.select_edge_ring` endless loop | NOT REPRODUCED | `uv_edge_ring_hang.py` (cube, UV reset, sticky DISABLED / SHARED_LOCATION, edge mode): returns at once. Code: closed ring revisits the start loop, which is selected → terminates. Web freeze (BACKLOG, fixed with step cap) likely web-only. |
| 3 | Boolean Float solver on overlapping cubes | DROPPED | Manual (Boolean modifier, Solver Options): Float "lacks support for overlapping geometry" = documented limitation, not a bug. |
| 4 | Info editor line missing property name | not run (needs GUI) | |
| 5 | Bump + Noise without Texture Coordinate flat | NOT REPRODUCED | 5. 12. `bump_noise_implicit.py` (EEVEE F12, emission = Bump Normal, red = normal.x std): none 0.0017, implicit **0.2847**, explicit 0.2847 → desktop tilts with implicit coords. If web is flat → web bug (BACKLOG kolo 66 note), not upstream. |
| 6 | python paint `stroke=[...]` ignores radius | not run | LESSONS 4. 12.: seen on desktop too, but python stroke harness is a known weak API → low value |


## Report #1 (ready to paste, projects.blender.org)
**Title:** Edit Mode undo steps ignore "Undo Memory Limit" (step size is always 0)

**System:** Windows 11, Blender 5.3.0 (02f0899d78e3), also reproduces in background mode.

**Description:** Preferences ▸ System ▸ Undo Memory Limit has no effect on Edit Mode (mesh) undo steps. `editmesh_undo.cc` reads `us->step.data_size`/`undo_size` when the stack is limited but never sets it for mesh undo steps, so they count as 0 bytes and are never trimmed. Object Mode (memfile) steps are trimmed correctly.

**Steps (scripted):** `blender -b --factory-startup --python editmesh_undo_count.py -- 1`
1. Undo Memory Limit = 1 MB, Undo Steps = 256.
2. UV sphere 256×128, Edit Mode, 12× (select all, move +0.1 X, undo push).
3. Undo until nothing changes.

**Expected:** like Object Mode with the same limit (`objmode_undo_count.py -- 1`): only ~1 step undoable.
**Actual:** all 12 Edit Mode steps undoable (limit 0 and 1 give the same result). Edit Mode undo memory is then capped only by Undo Steps, so on big meshes it can exceed the configured limit many times over (measured: 98k faces, ~4–5 MB per step).

Scripts: `scripts/upstream/editmesh_undo_count.py`, `scripts/upstream/objmode_undo_count.py`.
- iPad impact (6. 12.): 98k-face mesh, all-vert moves: ~4–5 MB/step, plateau +78 MB at the 16-step cap (`editmesh_undo_stepsize.py`).
