# H50h — RAM: desktop Blender 5.3.0 vs web (measured 2026-12-03)
Default scene (cube), factory startup. Scripts: `scripts/h50h_desktop.sh` (desktop, Windows, RTX 5070 Ti), `scripts/t1_procmem_win.sh mp`,
`scripts/h50e_win.sh`, `scripts/p0js_win.sh` (web Chrome), Mac Safari `footprint` (BACKLOG H50i, Lukáš).

## Totals
| state | desktop 5.3.0 (Win) | web PC Chrome (PC build, 48 workers) | web lean sim iPad profile (8 workers) | Mac Safari (lean, 48 workers) |
|---|---|---|---|---|
| Solid, idle | private 1074 MB / WS 623 MB, 98 threads | renderer priv 2102 + GPU proc 438 | renderer priv 1554 + GPU proc 496 | footprint ~1.8 GB (top) |
| Material Preview | private 2449 MB / WS 725 MB (+1.4 GB vs Solid, mostly driver/shader/pipeline commit) | renderer priv 2219 + GPU proc 1172 | — | footprint 2220 MB (WebKit Malloc 1300, graphics 698, wasm 148, JIT 59) |
| Rendered (EEVEE) | private 2458 MB / WS 731 MB | — | — | top 2384 MB (direct Rendered) |
⇒ **A simple cube in MP costs ~2.4 GB on desktop too** (private commit). Web MP total is the same order of magnitude; it is not a web-only bloat.

## Per item (web extra vs desktop)
| item | desktop | web | note |
|---|---|---|---|
| machine code | exe+dll mapped (shared, in WS) | wasm 116 MB → JIT 59 MB (Safari) | not dominant |
| wasm heap | n/a | 1024 MB reserved; Chrome counts it as private, Safari counts only touched pages (148–213 MB dirty) | INITIAL_MEMORY lowering = no gain on Safari |
| threads | 98 OS threads (≈ small stacks) | each pthread = Web Worker = own JS VM: Chrome ~6–7 MB V8 heap + ~14 MB process/worker (renderer priv 1554 → 2102 for 8 → 48 workers) | **Mac default = 48 workers, iPad = 8** → Mac footprint over-states iPad. Measure Mac with `?ipad=1&pool=8` (`scripts/mac_measure.sh`) |
| JS heap (main + workers) | n/a | Chrome iPad profile MP: 79 MB V8 total in 9 realms (main 9 MB after P0 fix, Blender pthread 17 MB incl. 4.1 MB WGSL cache, idle workers ~7 MB each) + 64 MB ArrayBuffer (assets tar provider on main) | small in Chrome; WebKit Malloc 1.3 GB on Mac must be per-worker JSC cost ×48 and/or JSC wasm metadata (odhad, verify with mac_measure) |
| GPU (textures, buffers, pipelines) | VRAM +~1 GB in MP (nvidia-smi total, noisy) | Chrome GPU proc 1172 MB in MP; Mac graphics 698 MB | similar |
| Python | in private | in wasm heap | — |

## Next
1. Lukáš: `bash scripts/mac_measure.sh` on Mac → WebKit Malloc for 48 vs 8 vs 4 workers. If it drops ~proportionally → workers dominate; iPad (8) is already low, then iPad target = graphics + wasm dirty.
2. If WebKit Malloc stays ~1.3 GB with 8 workers → JSC wasm metadata (module 116 MB: IPInt metadata/BBQ) → test smaller wasm (`wasm-opt -Oz`, strip names) on Mac.
