# UPSTREAM — candidate bugs of Blender itself (CLAUDE.md 3b). Desktop 5.3.0 (02f0899d78e3, Windows, `-b --factory-startup`).
Only REPRODUCED get a ready report. Scripts in `scripts/upstream/`.

| # | candidate | verdict | notes |
|---|---|---|---|
| 1 | Edit Mode undo step size 0 → `undo_memory_limit` ignored | NOT REPRODUCED (inconclusive) | Code fact: `editmesh_undo.cc` reads `elem->data.undo_size` (l. 1219) but never writes it. `editmesh_undo_limit.py` (sphere 1024×512, 12× inset + `ed.undo_push`, private bytes via K32GetProcessMemoryInfo): limit 50 vs 0 identical (+134 vs +140 MB), but each step costs only ~4 MB (array-store dedup) → limit never reached; can't show user impact. Next: larger topology change per step (subdivide) or count undo stack length after limit. |
| 2 | `uv.select_edge_ring` endless loop | NOT REPRODUCED | `uv_edge_ring_hang.py` (cube, UV reset, sticky DISABLED / SHARED_LOCATION, edge mode): returns at once. Code: closed ring revisits the start loop, which is selected → terminates. Web freeze (BACKLOG, fixed with step cap) likely web-only. |
| 3 | Boolean Float solver on overlapping cubes | DROPPED | Manual (Boolean modifier, Solver Options): Float "lacks support for overlapping geometry" = documented limitation, not a bug. |
| 4 | Info editor line missing property name | not run (needs GUI) | |
| 5 | Bump + Noise without Texture Coordinate flat | NOT REPRODUCED | 5. 12. `bump_noise_implicit.py` (EEVEE F12, emission = Bump Normal, red = normal.x std): none 0.0017, implicit **0.2847**, explicit 0.2847 → desktop tilts with implicit coords. If web is flat → web bug (BACKLOG kolo 66 note), not upstream. |
| 6 | python paint `stroke=[...]` ignores radius | not run | LESSONS 4. 12.: seen on desktop too, but python stroke harness is a known weak API → low value |
