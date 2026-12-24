# Real files: official Blender demo files on the web (Stage 6.1, 23. 12.)
Harness: `scripts/rf_win.sh <name> <file>` (`out/rf_all.sh pc|sim [names]`), files in `out/demo_files/` (blender.org demo files, licences on that page: CC0 / CC-BY / CC-BY-SA per file, NOT in git). Opens the file, Solid + Material Preview + Rendered pictures beside desktop 5.3.1, orbit fps, memory (renderer r / GPU process g / wasm heap, MB), saves it; `rf_dump.py` compares every property (web read vs desktop read, and the file saved on the web read on desktop).
PC = Windows Chrome, RTX, lean build unless said. fps from draw handlers. Times: first Material Preview with an empty shader cache.

| file | what it tests | opens | Solid fps | Material: ready s, fps | peak r / g / heap | data = desktop | note |
|---|---|---|---|---|---|---|---|
| Blender 2.82 splash | 2.8x, curves, Cycles | 1.3 s | - | 7 s | 2.4 / 2.1 / 1.0 GB | yes | |
| Grease Pencil bike | old GP → GP3 | 1.6 s | - | 3 s | 2.4 / 2.8 / 1.0 | yes | |
| 3.5 splash | 1077 objects, subdivision everywhere | 17 s | 87 | 57 s, 105 | 5.2 / 7.5 / 3.8 | dump runs out of memory | **died in Solid before 23. 12.** (1 GB CPU copies of GPU buffers) |
| 4.0 splash | 150 material shaders | 1.3 s | 172 | 120 s in the background (was a 190 s freeze), 99 | 2.3 / 3.5 / 1.0 | yes | longest gap 2.3 s |
| 5.3 splash (337 MB) | sculpt, multires, hair | opens on PC | - | - | desktop needs 5.9 GB | - | second open = message "memory full" + Reload, no silent crash |
| Race spaceship | 2.80, image textures | 3 s | 176 | 19 s, 177 | 2.2 / 2.5 / 1.0 | yes | froze before (shader preview while a view draws) |
| Hair styles | hair curves, hair nodes | 2.8 s | - | 43 s | 3.1 / 3.0 / 1.8 | yes | hair with float attributes was invisible, white patches in reflections |
| Procedural buildings | geometry nodes | 1.3 s | 176 | 5 s, 173 | 2.3 / 1.9 / 1.0 | yes | |
| Jiggly pudding | simulation nodes, bake | 0.7 s | 177 | 3 s, 102 | 2.3 / 2.2 / 1.0 | yes | |
| Tree, leaves, moss | instances (geometry nodes) | 2.3 s | 107 | 150 s, 68 | 2.5 / 7.9 / 1.0 | yes | froze for good before (now background compile); GPU process 6-7 GB = open question |
| Cloth air pressure | cloth cache | 1.5 s | 177 | 5 s, 178 | 2.3 / 2.5 / 1.0 | yes | |
| Multires displacement | multires, sculpt | 3.2 s | 171 | 9 s, 176 | 2.4 / 2.4 / 1.2 | bound box of 4 forks ±0.5 mm | multires cage |
| Custom lighting nodes | 5.3 light nodes | 0.7 s | 177 | 13 s, 170 | 2.2 / 1.9 / 1.0 | yes | |
| Skeleton arm x-ray | compositor nodes in shaders | 0.9 s | 176 | 39 s, 85 | 2.2 / 2.1 / 1.0 | yes | viewport compositor did not work at all before |
| Collision chain | rigid bodies | 1.3 s | 172 | 5 s, 162 | 2.2 / 2.1 / 1.0 | yes | |
| Lone monk | architecture, Cycles | 1.7 s | 97 | 105 s, 46 | 2.5 / 3.0 / 1.2 | yes | |
| Mr. Elephant | EEVEE character | 2.6 s | 170 | 5 s, 154 | 4.8 / 4.9 / 3.4 | yes | too big for the iPad |
| Wasp bot | rig + animation | 1.5 s | 177 | 5 s, 178 | 3.3 / 2.7 / 2.0 | yes | |
| Cowboi Storytools | storyboard, GP, 62 MB | 7.2 s | ok | 8 s, 152 | 5.1 / 1.8 / 3.3 | yes | |
| Hair comb | hair, multires | 2.4 s | 187 | 150 s, 135 | 2.7 / 2.7 / 1.1 | yes | redraws for ever: desktop too (139 draws/s) |

"yes" = the same except: Cycles settings do not exist in the lean build (they stay in the file; **new defaults of an old file were lost before**: samples 128 → 4096 on the next desktop open, fixed `_cy_ver` in main.js), node locations inside frames, float rounding.
Bugs found by these files and fixed: preview panel deadlock, invisible hair, reflections, compile freeze, viewport compositor, border of images, CPU copies of storage buffers, Cycles defaults. 
## iPad simulation (Chrome with the iPad profile: 60 fps cap, 4 threads, no shadows, pipelines one after the other like Safari), final build 24. 12.
| file | Solid fps | Material: ready s, fps | Rendered fps | memory estimate of the page / limit 4.3 GB |
|---|---|---|---|---|
| Blender 2.82 | 54 | 8, first orbit stalls 4 s (compile) | 28 | 2.7 |
| Procedural buildings | 55 | 5, 56 | 56 | 2.5 |
| Jiggly pudding | 56 | 5, 56 | 56 | 2.6 |
| Custom lighting nodes | 56 | 15, 56 | 56 | 2.5 |
| Collision chain | 55 | 5, 56 | 56 | 2.6 |
| Grease Pencil bike | 54 | 5, 54 | 53 | 2.9 |
| Race spaceship | 56 | 20, 56 | 56 | 2.7 |
| Hair styles | 54 | 12, first orbit stalls 1.5 s | 55 | 3.2 |
| Multires displacement | 55 | 24, 55 | 53 | 3.2 |
| Skeleton arm x-ray | 56 | 89, 56 | 56 | 2.5 |
| Lone monk | 45 | 96, 25 | 52 | 3.4 |
| Wasp bot | 55 | 7, 56 | 54 | **4.2 = at the limit, the page warns** |
| Cloth air pressure | 56 | 5, 56 | 56 | 2.7 |
| Tree, leaves, moss | 55 | > 150, single shaders compile up to 32 s, GPU process 4 GB: **expect the iPad to give up** | 51 | 2.8 (does not see the GPU part) |

Data of all of them = desktop (paths of caches, node locations in frames, ±0.5 mm bound boxes of a multires cage differ). The real iPad: not tested. Expected there: the same fps, longer compile times.
