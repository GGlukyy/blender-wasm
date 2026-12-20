# Data Safety Audit (`blender-wasm` + fork `GGlukyy/blender@a7504de90fe`)

Read-only static audit of save paths, storage durability, lifecycle/update/multi-tab flows, `.blend` format compatibility (wasm32 ↔ desktop 5.3.1), big-file limits, and silent failures.
Scope: `demo/src/` (`main.js`, `instance.js`, `touch.js`, `mcp.js`), `demo/public/sw.js`, `demo/localdir_backend.cpp`, `demo/localdir_lib.js`, `demo/provider_backend.cpp`, `demo/provider-fs.js`, `scripts/.link53.sh`, and `GGlukyy/blender@a7504de90fe` (`wm_files.cc`, `wm_init_exit.cc`, `writefile.cc`, `readfile.cc`, `blo_core_bhead.cc`, `BLO_core_blend_header.hh`, `dna_genfile.cc`, `makesdna.cc`, `storage.cc`, `task_pool.cc`, `creator.cc`).

Findings ranked by **likelihood × damage** (25 total). No unverified claims; every finding cites exact `file:line` code.

---

## Priority Summary

| # | Severity | Area | Short Title | Confidence |
|---|----------|------|-------------|------------|
| 1 | P0 | Save / PC Chrome | Default `File ▸ Open` (U3) drops file handle → `Ctrl+S` writes volatile MEMFS `/uploads`, clears `is_dirty`, disables autosave & guards | high |
| 2 | P0 | Save / iPad+Safari | `wm_web_save_download` passes stack `filepath` to `MAIN_THREAD_ASYNC_EM_ASM` (UAF) → silent download failure while marking saved | high |
| 3 | P0 | Format / wasm32 | `writefile.cc` truncates 64-bit stable IDs to 32-bit `void*` (28-bit space) while checking uniqueness in 64-bit `used_ids` (ADR-D1 write side unfixed) + undo bit-63 stripped | high |
| 4 | P0 | Save / iPad+Safari | `__blenderSaveDownload` unlinks `/tmp/websave` immediately, revokes Blob URL at 15 s, lacks user activation guarantee, spikes RAM 3× | high |
| 5 | P0 | Save / LocalDir PC | `localdir_lib.js` `flushStream` swallows `stream.close()` errors → `move()` overwrites valid `.blend` with 0-byte/stale file & returns success | high |
| 6 | P0 | Lifecycle / U5 | No `beforeunload` confirmation (`U5`) and no autosave on `visibilitychange` (`hidden`) / `pagehide` → tab close or iPad background Jetsam loses work | high |
| 7 | P1 | Lifecycle / SW | `sw.js` `notify({type:"updated"})` broadcasts to ALL tabs → 2nd tab `O1c` update force-reloads Tab 1 mid-work/mid-save without saving | high |
| 8 | P1 | Storage / WasmFS | WasmFS `FS.writeFile` does not truncate → `window.__upl` corrupts re-uploaded smaller files; `saveForQuit`/`runningUpdate` leave stale `/tmp/upd_state.txt` | high |
| 9 | P1 | Format / Zstd | `ZstdWriteWrap::write` calls `compress_task_run(nullptr, frame_p)` → `pool->userdata` reads addr 0 (UB); on Zstd error corrupts memory & saves corrupt `.blend` | high |
| 10 | P1 | Save / LocalDir PC | `flushStream` deletes map entry before awaiting `close()` (concurrent `createWritable` race → `-EIO`) + no flush on POSIX `close()` (250 ms loss window) | high |
| 11 | P1 | Lifecycle / M3 | Multi-tab concurrent OPFS access (PC never blocks; iPad "Continue anyway") → tabs clobber/lock-collide on `_autosave.blend` & `userpref.blend` | high |
| 12 | P1 | Save / Images | Autosave never packs dirty/painted images; `_pack_uploads` skips `/mnt/`, UDIM (`TILED`), sequences, fonts/sounds & blacklists failed packs | high |
| 13 | P1 | Storage / Quota | Silent OPFS write/quota errors in autosave/prefs/O1d, 4× OPFS amplification (`use_save_versions=true` on autosave), `SAFE_MODE` breaks hardcoded `/opfs/home` | high |
| 14 | P1 | Autosave / R1 | R1 opens `_autosave_prev.blend` as active `filepath` (subsequent `Ctrl+S` overwritten on next startup) + manual save never removes `_autosave.blend` | high |
| 15 | P1 | Autosave / Modal+M2 | Python `_autosave`/`_autosave_now` runs mid-modal/sculpt/render; red-RAM banner claims "(autosave just ran)" before 2 s poll & risks triggering Jetsam | high |
| 16 | P1 | Lifecycle / O1d+O1c | `sw.js` deletes offline `CACHE` before reload (offline lockout); `runningUpdate` reloads mid-input after slow save; `?restore=no` & `restoring=1` break restore | high |
| 17 | P2 | Save / Quit | `File ▸ Quit` / `Ctrl+Q` writes `quit.blend` to volatile `/tmp` without updating `/opfs/home/_autosave.blend`; quit banner misleads user | high |
| 18 | P2 | Save / LocalDir PC | `mountViaFileSystemAccess` keys mounts by `dir.name` only → picking another folder with same basename silently overwrites the first folder | high |
| 19 | P2 | Format / Paths | Relative paths rebased to `/tmp/websave/` on iPad Save As/Copy and to `/opfs/home/` on every autosave; iPad Save As/Copy cannot pick filename/compression | high |
| 20 | P2 | Silent failure / UI | Uncaught error in `pickSingleBlend` `onchange` leaves `pickerBusy = true` forever → permanently disables File ▸ Open & File ▸ Save | high |
| 21 | P2 | Storage / Provider | `provider_read` skips `_malloc(n)==0` check (writes to WASM addr 0 on OOM); `materialize()` ignores `err` (0-byte read); `insertMove` mutates `path` before rename succeeds | high |
| 22 | P2 | Storage / Drop FS | `mountDropEntry` reuses `DROP_MOUNT = 1` → dropping 2nd folder in Safari/Firefox redirects lazy reads from 1st folder to 2nd folder | high |
| 23 | P2 | Lifecycle / Clear | `Clear data…` wipes OPFS/`blender-localmount` without checking active Web Locks & ignores `onblocked`/locked entries (destroys other tab / H83 partial state) | high |
| 24 | P2 | Format / >2 GB | wasm32 `BHead4` silently drops blocks > `INT32_MAX` without setting `critical_error`; whole-file `ArrayBuffer`/`FS.readFile` copies cause 3–4× RAM OOM | medium |
| 25 | P3 | Format+Storage | iPad `MP_LITE` permanently bakes lite EEVEE flags into `.blend` if Scene renamed; Safari 7-day non-PWA OPFS eviction (`R1c`) unwarned | high |

### Verified Fixed / Already Safe (Not Listed as Bugs)
- **H84 SDNA padding (`makesdna.cc:626-659`)**: emits explicit `char _pad_wasm<n>[len]` members so desktop 5.3.1 `sdna_struct_size_check` passes and offsets match.
- **ADR-D1 read side (`readfile.cc:652-698, 99-101, 1040-1045, 6839`)**: `BloPtrIntern` maps every 64-bit address/pointer to unique 32-bit keys `(++next)<<4` across BHead, DNA reconstruct, pointer arrays, and `asset_data`. (Minor: `BLO_bhead_truncation_check_begin()` at `readfile.cc:1395` is not ended when `ptr_intern` is active, leaking `g_trunc_seen` until next open.)
- **G1 LocalDir rename/unlink/setSize (`localdir_backend.cpp:49-55, 101-136`)**: `insertMove`, `removeChild`, and `setSize` are now wired to disk (remaining hazards are #5, #10, #18).

---

## Detailed Findings

### 1. PC Chrome Default `File ▸ Open` (U3) Drops File Handle → `Ctrl+S` Saves Only to Volatile MEMFS & Disables Autosave
- **Scenario**:
  1. On PC Chrome/Edge (`HAS_FSACCESS == true`, default `OPEN_CHOOSER == false`), user clicks `File ▸ Open` (`Ctrl+O`) and selects `hero.blend` via `showOpenFilePicker`.
  2. `pickSingleBlendFS()` copies bytes to `/uploads/hero.blend` (MEMFS in RAM), discards the `FileSystemFileHandle`, and opens `/uploads/hero.blend`.
  3. User edits for an hour and presses `Ctrl+S`.
  4. Because `bmain->filepath` is non-empty (`/uploads/hero.blend`), `wm_save_mainfile_invoke` writes straight to `/uploads/hero.blend` (MEMFS), sets `is_dirty = False`, shows green `💾 Saved: hero.blend`, and stops autosave / dirty checks.
  5. User closes tab (or `O1d` auto-update sees `is_dirty == False` → `"clean"` and reloads, or Back gesture sees `/tmp/dirty.txt == "0"`).
- **Evidence**:
  - `demo/src/main.js:1881-1888`:
    ```js
    const [h] = await window.showOpenFilePicker({ multiple: false, types: [{ description: "Blender .blend", accept: { "application/x-blender": [".blend"] } }] });
    const f = await h.getFile();
    ...
    window.__upl(FS, "/uploads/" + f.name, new Uint8Array(await f.arrayBuffer()));
    return "file:/uploads/" + f.name;
    ```
  - `demo/src/main.js:1961-1964, 1975-1976`: `HAS_FSACCESS && !OPEN_CHOOSER` runs `pickSingleBlendFS()` → `openBlendDirect("/uploads/" + f.name)`.
  - `demo/src/main.js:1940-1950`: drag-and-drop `.blend` on PC Chrome hits the exact same `/uploads/<name>` trap.
  - `blender/source/blender/windowmanager/intern/wm_files.cc:4627-4635`:
    ```cpp
    if (blendfile_path[0] != '\0') {
      ...
      ret = wm_save_as_mainfile_exec(C, op);
    }
    ```
  - `demo/src/main.js:2435` (`if bpy.data.is_dirty`), `demo/src/main.js:2497` (`O1d` checks `bpy.data.is_dirty`), `demo/src/main.js:1139-1140` (`showSaved`).
- **Consequence**: Real file on disk is never updated; `is_dirty` becomes `False` so autosave stops saving final edits, `O1d`/`M3` treat session as `"clean"` and reload without autosave, and closing the tab destroys 100% of work in volatile MEMFS.
- **Confidence**: high
- **Verify**: On PC Chrome (mock `showOpenFilePicker`), open `hero.blend`, move cube, press `Ctrl+S`, verify: (a) green `Saved` toast appears, (b) `bpy.data.filepath == "/uploads/hero.blend"`, (c) `bpy.data.is_dirty == False`, (d) original file on disk is unchanged, (e) reload wipes edits.
- **Minimal fix**: Either (a) keep the `FileSystemFileHandle` in a JS map keyed by `/uploads/<name>` and write back via `createWritable()` on `save_post` (or mount a single-file localdir proxy), OR (b) in `wm_save_mainfile_invoke` (`#ifdef __EMSCRIPTEN__`), treat `/uploads/*` like an unsaved path so `Ctrl+S` invokes `wm_web_save_intercept` (pick/write real disk folder) instead of silently writing to MEMFS, and warn if saving inside `/uploads/`.

---

### 2. Stack Use-After-Free in `wm_web_save_download` Breaks iPad/Safari/Firefox Save Downloads
- **Scenario**:
  1. On iPad Safari, Firefox, or itch.io iframe (`g_web_has_fsaccess == 0`), user presses `Ctrl+S`, `Save As`, or `Save Copy`.
  2. `wm_web_save_download` allocates `char filepath[FILE_MAX]` on the Blender pthread stack, writes `/tmp/websave/<name>`, then dispatches `MAIN_THREAD_ASYNC_EM_ASM(..., filepath)` and returns immediately.
  3. The pthread stack frame unwinds and is overwritten by subsequent main-loop calls before the browser main thread runs `UTF8ToString($0)`.
  4. `window.__blenderSaveDownload` reads a corrupted/empty path, `FS.readFile` throws `ENOENT`, caught and logged only to console.
- **Evidence**:
  - `blender/source/blender/windowmanager/intern/wm_files.cc:4256-4273`:
    ```cpp
    char filepath[FILE_MAX];
    BLI_snprintf(filepath, sizeof(filepath), "/tmp/websave/%s", name);
    ...
    const wmOperatorStatus st = wm_save_as_mainfile_exec(C, op);
    if (st == OPERATOR_FINISHED) {
      MAIN_THREAD_ASYNC_EM_ASM(
          {
            if (typeof window !== "undefined" && window.__blenderSaveDownload) {
              window.__blenderSaveDownload(UTF8ToString($0));
            }
          },
          filepath);
    }
    return st;
    ```
  - `demo/src/main.js:1780-1782`:
    ```js
    } catch (e) {
      log("save download failed: " + (e && e.message || e));
    }
    ```
- **Consequence**: Undefined behavior / stack UAF on every Safari/iPad/Firefox save. Download silently fails, no error toast is shown, Blender displays green `💾 Saved:` and clears `is_dirty` (stopping autosave), and the `.blend` stays stranded in volatile `/tmp/websave/`.
- **Confidence**: high
- **Verify**: Instrument `wm_web_save_download` (or test under `-fsanitize=address` / scrub `filepath` with `memset(filepath, 'X', sizeof(filepath))` right before `return st;`): `__blenderSaveDownload` receives `"XXXX..."` and logs `save download failed`.
- **Minimal fix**: Copy `filepath` to a `static char` or heap `strdup(filepath)` freed inside the JS callback (`_free($0)`), or use `MAIN_THREAD_EM_ASM` (sync) / static ring buffer. Surface any `__blenderSaveDownload` error as a red error banner.

---

### 3. wasm32 `writefile.cc` Truncates 64-Bit Stable Address IDs to 32-Bit `void*` Without 32-Bit Uniqueness Check (Unfixed Half of ADR-D1)
- **Scenario**:
  1. User builds a non-trivial scene in web Blender (few hundred objects, materials, node trees, modifiers, or armatures → thousands of BHead blocks) and saves `.blend`.
  2. `get_next_stable_address_id` generates 64-bit `stable_id = hint << 4` and checks uniqueness in 64-bit `Set<uint64_t> used_ids`.
  3. `get_address_id` casts `uint64_t` to `const void *` (32-bit on wasm32), silently dropping bits 32..63; `write_bhead` writes `BHead4.old = uint32_t(uintptr_t(bhead.old))`.
  4. Effective space is 28 bits (`2^28`, low 4 bits always 0): birthday-paradox collision hits 1% at ~2,300 blocks and 50% at ~19,300 blocks (and any hash with low 28 bits == 0 silently becomes `0x00000000` = `nullptr`!).
  5. Additionally, in undo memfiles (`get_address_id_for_undo`), `generated_address_id_on_undo_flag = 1ULL << 63` is stripped on cast to `void*`, allowing generated undo pointers to collide with real 32-bit heap pointers.
- **Evidence**:
  - `blender/source/blender/blenloader/intern/writefile.cc:826-857, 877-880, 891-895`:
    ```cpp
    constexpr uint64_t generated_address_id_on_undo_flag = uint64_t(1) << 63;
    ...
    uint64_t stable_id = hint << 4;
    if (stable_id == 0) { stable_id = (1 << 4); }
    stable_id &= ~generated_address_id_mask;
    ...
    while (!wd.stable_address_ids.used_ids.add(stable_id)) { ... }
    ...
    static const void *get_address_id(WriteData &wd, const void *address)
    {
      return reinterpret_cast<const void *>(get_address_id_int(wd, address));
    }
    ```
  - `blender/source/blender/blenloader/intern/writefile.cc:787-796`: `bh.old = uint32_t(uintptr_t(bhead.old));`
  - `blender/source/blender/blenloader/intern/writefile.cc:775`: `write_at_address_validate` checks runtime pointer `adr`, not truncated `address_id`.
- **Consequence**: Web-saved `.blend` contains duplicate `BHead4.old` addresses or `0` (`nullptr`). Desktop Blender (and web Blender) silently remaps pointers to the wrong block/struct on load → corrupted meshes/materials/links or crash. Undo memfile can falsely alias generated pointers with heap pointers.
- **Confidence**: high
- **Verify**: Save a 1,000-object (or 5,000-block) scene from web Blender; scan `BHead4.old` values with a Python script (e.g. `blend_addr_scan.py`) for duplicates/zeros across IDs and within an ID, and open in desktop 5.3.1 comparing object/data checksums.
- **Minimal fix**: In `stable_id_from_hint` / `get_next_stable_address_id`, when `constexpr (sizeof(void *) == 4)`: mask `stable_id` to `uint32_t` (re-check `== 0` after masking!) BEFORE `used_ids.add(stable_id)` (or use a simple monotonic counter `(++next) << 4` on 32-bit to avoid hash collisions completely). For undo on 32-bit, reserve a non-heap sentinel range or bit 31 if outside wasm heap (or avoid stripping tag by checking against heap bounds / `pointer_map`).

---

### 4. iPad/Safari Download Path Unlinks Immediately, Revokes Blob at 15 s, Risks Popup Block & 3× RAM Spike
- **Scenario**:
  1. On iPad Safari (`!HAS_FSACCESS`), user triggers `Ctrl+S` / `Save As` on a medium/large scene.
  2. `wm_web_save_download` serializes `/tmp/websave/<name>` in MEMFS (1× RAM), prints `Saved "<name>"` (triggering green `💾 Saved:` toast & clearing `is_dirty`), then posts async `__blenderSaveDownload`.
  3. `__blenderSaveDownload` reads full bytes into JS `Uint8Array` (2× RAM), wraps in `Blob` (3× RAM), clicks synthetic `<a>`, immediately `FS.unlink(path)`, and schedules `URL.revokeObjectURL(url)` in 15 s.
  4. On iPad Safari: (a) if serialization took >1–2 s or came from touchbar/keyboard, transient user activation expired and Safari silently blocks the download; (b) if user takes >15 s to tap "Download" in Safari's confirmation sheet, the Blob URL is already revoked; (c) 3× RAM spike can trigger Jetsam mid-download.
- **Evidence**:
  - `demo/src/main.js:1765-1782`:
    ```js
    const data = window.Module.FS.readFile(path); // Uint8Array
    ...
    const url = URL.createObjectURL(blob);
    ...
    a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 15000);
    try { window.Module.FS.unlink(path); } catch (e) {}
    ```
  - `demo/src/touch.js:675-682`: same 15 s `revokeObjectURL` race (and no `try/catch`) in `📁 Files` `⬇`.
  - `demo/src/main.js:1139-1140`: `showSaved` fires on `Saved "..."` before download runs.
- **Consequence**: User gets no downloaded file, `/tmp/websave/<name>` is already deleted (not even recoverable in `📁 Files`), `is_dirty` is `False` (autosave stops), and green toast claims the file is saved.
- **Confidence**: high
- **Verify**: On iPad Safari (or `?webkit_sim=1` with slow 3 s save), trigger `Ctrl+S` and wait 20 s before confirming Safari's download prompt (or inspect `/tmp/websave` immediately after save): file is gone and delayed tap fails.
- **Minimal fix**: Save to `/opfs/home/<name>` (persistent) or keep `/tmp/websave/<name>` until next save instead of unlinking immediately; increase Blob revoke delay (e.g. 5 min or revoke on next download); show an explicit persistent "⬇ Tap to download `<name>`" button with fresh user activation when auto-click may be blocked; only show "Saved" after download starts or persists to OPFS.

---

### 5. `localdir_lib.js` `flushStream` Swallows `stream.close()` Errors → Overwrites Valid `.blend` With 0-Byte/Stale File
- **Scenario**:
  1. User edits `/mnt/proj/scene.blend` on PC Chrome (localdir backend) and presses `Ctrl+S`.
  2. Blender writes `scene.blend@` via `localdir_lib.js` `write()` (writes to `FileSystemWritableFileStream` `.crswap`, returns `length`).
  3. `BLO_write_file_impl` calls `do_history` (`scene.blend` → `scene.blend1`) and then `BLI_rename_overwrite("scene.blend@", "scene.blend")` → `localdir_lib.js` `move()`.
  4. `move()` calls `await flushStream("scene.blend@")`, where `s.stream.close()` commits `.crswap` to disk.
  5. Disk is full (`QuotaExceededError`), antivirus/OneDrive locks the file, or permission was revoked → `s.stream.close()` throws.
  6. `flushStream` catches and swallows the error (`catch (e) {}`). `move()` continues and moves the uncommitted **0-byte** (or stale) `scene.blend@` over `scene.blend`, returning `0` (success).
- **Evidence**:
  - `demo/localdir_lib.js:159-165`:
    ```js
    const flushStream = async (path) => {
      const s = streams.get(path);
      if (!s) return;
      streams.delete(path);
      if (s.timer) { clearTimeout(s.timer); s.timer = null; }
      try { await s.stream.close(); } catch (e) {}
    };
    ```
  - `demo/localdir_lib.js:188-214`:
    ```js
    if (streams.has(from)) await flushStream(from);
    if (streams.has(to)) await flushStream(to);
    ...
    if (src.move) { try { await src.move(dst.d, dst.name); moved = true; } catch (e) {} }
    ...
    return 0;
    ```
- **Consequence**: `scene.blend` on the user's real disk is silently replaced with a 0-byte or stale file while Blender reports `Saved "scene.blend"` and clears `is_dirty`. If `U.versions == 0` (no `.blend1`), previous copy is also destroyed.
- **Confidence**: high
- **Verify**: In Playwright (`g1_localdir_test.mjs` harness), wrap `FileSystemWritableFileStream.prototype.close` to reject once on `scene.blend@`: `save_mainfile` returns `FINISHED` and real `scene.blend` on disk is 0 bytes.
- **Minimal fix**: Propagate `s.stream.close()` errors out of `flushStream` (do not swallow); in `move()`, if `flushStream(from)` rejects, abort and return `-EIO` (or `-ENOSPC` on `QuotaExceededError`) BEFORE moving `from` over `to`.

---

### 6. No `beforeunload` Guard (`U5`) and No Autosave on `visibilitychange` (`hidden`) / `pagehide`
- **Scenario**:
  1. **PC**: User edits scene (dirty) and accidentally presses `Ctrl+W`, `F5`/`Ctrl+R`, clicks tab `×`, or navigates away. No `beforeunload` handler exists → tab closes instantly with zero prompt.
  2. **iPad**: User edits scene, then switches apps or locks screen (`visibilitychange` → `document.hidden === true`). No handler triggers autosave on hide; iOS Jetsam kills the 2–4 GB background tab seconds later.
  3. Compounded by `main.js:2439` (`_as['wait'] = max(_AS_EVERY, dt * 20)`): if a previous autosave took 5–15 s, the interval silently grew to 100–300 s (and never resets on `File ▸ New`!).
- **Evidence**:
  - Zero `beforeunload` listeners anywhere in `demo/src/` (`docs/BACKLOG.md:5-6` item `U5` unchecked).
  - `demo/src/main.js:91, 1429, 1459` & `demo/src/touch.js:611`: `visibilitychange` listeners only ping SW on visible, release keys/buttons, or refocus canvas — never write `/tmp/autosave_req.txt`.
  - `demo/src/main.js:2439`: `_as['wait'] = max(_AS_EVERY, dt * 20); _as['last'] = time.time()` (never reset on `load_post`).
- **Consequence**: 30 s to 5+ minutes of work (or 100% of a <30 s session) lost on every accidental PC tab close/refresh or iPad app switch + background Jetsam.
- **Confidence**: high
- **Verify**: Edit cube (dirty), trigger `page.close()` / `page.reload()` in Playwright and check for `dialog` event (none fires); dispatch `visibilitychange` (`hidden`) and check if `/opfs/home/_autosave.blend` mtime advances (it does not).
- **Minimal fix**: (1) Add `beforeunload` handler that calls `e.preventDefault(); e.returnValue = "";` when `/tmp/dirty.txt === "1"` (or `/uploads/*` is modified) unless our own reload flag is set (`O1d`, `M3`, `Clear data`, `Launcher`). (2) On `visibilitychange` (`document.hidden`) and `pagehide`, write `/tmp/autosave_req.txt` (if dirty & no modal op) and cap `_as['wait']` (e.g. `min(120, max(_AS_EVERY, dt * 10))`) + reset `_as['wait'] = _AS_EVERY` on `load_post`.

---

### 7. Service Worker `notify({ type: "updated" })` Force-Reloads ALL Open Tabs Without Saving
- **Scenario**:
  1. Tab A is actively running Blender with unsaved work (or mid-sculpt / mid-render / mid-OPFS-write).
  2. A new build was deployed to GitHub Pages.
  3. User opens Tab B (still on splash launcher, `!window.__blenderStarted`).
  4. Tab B's `O1c` check receives `{ type: "update-available" }` and immediately posts `{ type: "update" }` to `sw.js`.
  5. `sw.js` deletes `CACHE` and calls `notify({ type: "updated" })` — iterating over **every** client (`self.clients.matchAll()`).
  6. Tab A receives `{ type: "updated" }` and unconditionally executes `location.reload()` without saving.
- **Evidence**:
  - `demo/public/sw.js:26, 77-79`:
    ```js
    const notify = async (msg) => { for (const c of await self.clients.matchAll()) c.postMessage(msg); };
    ...
    } else if (m.type === "update") {
      e.waitUntil(caches.delete(CACHE).then(() => notify({ type: "updated" })));
    }
    ```
  - `demo/src/main.js:59-64, 86`:
    ```js
    else if (t === "update-available" && !window.__blenderStarted && ...) {
      ...
      navigator.serviceWorker.controller && navigator.serviceWorker.controller.postMessage({ type: "update" });
    }
    ...
    } else if (e.data && e.data.type === "updated") location.reload();
    ```
- **Consequence**: Instant unprompted reload of Tab A, destroying all unsaved edits since last autosave (and risking partial OPFS write / torn cache state if Tab A was mid-save).
- **Confidence**: high
- **Verify**: Open Tab A running Blender with unsaved edit (and dirty=1); deploy build B; open Tab B to launcher: Tab B posts `{type:"update"}`, SW broadcasts `{type:"updated"}`, and Tab A immediately reloads without running `_upd_tick`.
- **Minimal fix**: In `sw.js:78`, reply ONLY to the requesting client (`e.source.postMessage({ type: "updated" })`), NOT `notify(...)` to all clients; in `main.js:86`, ignore `{ type: "updated" }` unless this tab initiated the update (`_updRequested === true`).

---

### 8. WasmFS `FS.writeFile` Does Not Truncate Existing Files → Corrupts Re-Uploaded Files & Breaks `M3`/`O1d` IPC
- **Scenario**:
  1. **Re-upload/re-open corruption**: User opens/imports/drops `scene.blend` (5 MB) or `model.obj` (1 MB) → written to `/uploads/<name>` via `window.__upl`. Later user edits externally and re-opens/re-drops a smaller `scene.blend` (3 MB) or `model.obj` (200 KB) with the same filename. `window.__upl` calls `FS.writeFile(path, bytes)` without unlinking first → old trailing bytes (bytes 3M..5M or 200K..1M) remain appended!
  2. **M3 `saveForQuit` skips saving**: Tab A previously wrote `"saved"` or `"clean"` to `/tmp/upd_state.txt` (e.g. an aborted O1d or earlier M3). Later Tab B requests `quit`. Tab A calls `FS.writeFile("/tmp/upd_state.txt", "")` (0 bytes) — does not truncate! Next poll reads stale `"saved"` immediately and calls `location.replace("closed.html")` **without saving Tab A's new work**.
  3. **`O1d` `runningUpdate` reset broken**: `FS.writeFile("/tmp/upd_state.txt", "")` at line 46 fails to clear `"asked"`, permanently stalling update retries.
- **Evidence**:
  - `demo/src/mcp.js:172` (explicit repo proof of WasmFS non-truncation):
    ```js
    /* unlink first: wasmfs writeFile does not truncate, a shorter status would keep the old tail and break json.load */
    ```
  - `demo/src/main.js:1792`: `window.__upl = (FS, path, bytes) => { FS.writeFile(path, bytes); pageWrote.set(path, bytes.length); };`
  - `demo/src/main.js:46`: `else if (performance.now() - _lastInput <= 2000 && st === "asked") { try { FS.unlink("/tmp/upd_req.txt"); FS.writeFile("/tmp/upd_state.txt", ""); } catch (_) {} }`
  - `demo/src/main.js:2017`: `try { FS.writeFile("/tmp/upd_state.txt", ""); FS.writeFile("/tmp/upd_req.txt", "1"); } catch (_) { return "err"; }`
  - `demo/src/touch.js:656`: fallback `M.FS.writeFile("/uploads/" + f.name, ...)` also doesn't unlink.
- **Consequence**: Zstd-compressed `.blend` seekable footer (`0x8F92EAB1` at EOF) is buried behind stale tail bytes (corrupt/unseekable); text/JSON/OBJ/glTF/SVG/ZIP re-uploads get trailing garbage and fail or import ghost geometry; M3 closes Tab A without saving.
- **Confidence**: high
- **Verify**: Call `FS.writeFile("/uploads/t.txt", "1234567890")` then `window.__upl(FS, "/uploads/t.txt", new TextEncoder().encode("abc"))`, read back `FS.readFile("/uploads/t.txt")` → `"abc4567890"`. Repeat for `/tmp/upd_state.txt`: `"saved"` + `FS.writeFile(..., "")` → still `"saved"`.
- **Minimal fix**: Create a helper `fsWriteTrunc(FS, path, data)` that calls `try { FS.unlink(path); } catch {}` before `FS.writeFile(path, data)`, and use it in `window.__upl`, `runningUpdate`, `saveForQuit`, `openBlendDirect`, `drop`, `upload`, `touch.js`, and `autosave_req`.

---

### 9. `ZstdWriteWrap::write` Calls `compress_task_run(nullptr, frame_p)` → Null-Pointer Read Near Address 0 & Silent Corrupt Save on Zstd Error
- **Scenario**:
  1. User performs ANY compressed save (`compress=True`) or ANY autosave (`_as_save` always passes `compress=True` at `main.js:2431`) or `quit.blend`.
  2. Under `#ifdef __EMSCRIPTEN__`, `ZstdWriteWrap::write` calls `compress_task_run(nullptr, frame_p)`.
  3. `compress_task_run` immediately executes `BLI_task_pool_user_data(pool)` which evaluates `pool->userdata` on `pool == nullptr`! Because wasm32 has no hardware guard page at address 0, reading `*(void**)(0 + offsetof(TaskPool, userdata))` returns garbage instead of trapping immediately.
  4. If `ZSTD_compress` returns an error (e.g. OOM on iPad), `ww->write_error = true` writes `1` to a garbage address (memory corruption / wasm trap) and NEVER sets `this->write_error = true` → `write_compressed_frames()` writes `frame->compressed_size == 0` / uninitialized data and `BLO_write_file` can still succeed with a corrupt `.blend`!
- **Evidence**:
  - `blender/source/blender/blenloader/intern/writefile.cc:434-438`:
    ```cpp
    #ifdef __EMSCRIPTEN__
      compress_task_run(nullptr, frame_p);
    #else
      BLI_task_pool_push(pool, compress_task_run, frame_p, false, nullptr);
    #endif
    ```
  - `blender/source/blender/blenloader/intern/writefile.cc:306-331`:
    ```cpp
    void ZstdWriteWrap::compress_task_run(TaskPool *pool, void *taskdata)
    {
      auto *frame = static_cast<ZstdFrame *>(taskdata);
      auto *ww = static_cast<ZstdWriteWrap *>(BLI_task_pool_user_data(pool));
      ...
      if (ZSTD_isError(out_size)) [[unlikely]] {
        ww->write_error = true;
      }
    ```
  - `blender/source/blender/blenlib/intern/task_pool.cc:460-463`:
    ```cpp
    void *BLI_task_pool_user_data(TaskPool *pool)
    {
      return pool->userdata;
    }
    ```
- **Consequence**: Undefined behavior on every compressed `.blend` chunk written on web; on Zstd compression failure, silent memory corruption or crash, and `write_error` stays `false` allowing a corrupt compressed `.blend` to be finalized.
- **Confidence**: high
- **Verify**: Build with `-fsanitize=undefined` or inspect `ww` inside `compress_task_run` via `fprintf(stderr, "ww=%p this=%p\n", ww, this)`: `ww != this` (reads from low linear memory). Force `ZSTD_isError` → crashes or writes corrupted file.
- **Minimal fix**: Pass `this->pool` (already created in `ZstdWriteWrap::open` at line 362) instead of `nullptr`: `compress_task_run(pool, frame_p);`.

---

### 10. `localdir_lib.js` Concurrent Stream Close Race & Missing Flush on POSIX `close()` (250 ms Data-Loss Window)
- **Scenario**:
  1. **Slow-save race**: During a large compressed `.blend` save to `/mnt/<folder>` (inline Zstd compression can pause >250 ms between 1–2 MiB chunks), the 250 ms `scheduleFlush` timer fires `flushStream(path)`. `flushStream` executes `streams.delete(path)` BEFORE `await s.stream.close()` finishes. The next `write()` arrives while `close()` is still committing `.crswap`, sees `!streams.has(path)`, and calls `fh.createWritable({ keepExistingData: true })` concurrently → Chromium throws `NoModificationAllowedError` → `write()` returns `-EIO` and aborts save.
  2. **Non-renamed writes (Export glTF/OBJ/FBX/STL, Image ▸ Save As, F12 Render Save)**: `LocalDirFile` does not override `close()`/`flush()`. POSIX `close(fd)` returns while bytes sit uncommitted in `.crswap` for up to 250 ms. Green `💾 Saved:` toast fires immediately (`main.js:1139-1140`). Closing the tab or crashing within 250 ms leaves a 0-byte or stale file on disk + orphaned `.crswap`.
- **Evidence**:
  - `demo/localdir_lib.js:142-165`:
    ```js
    const flushStream = async (path) => {
      const s = streams.get(path);
      if (!s) return;
      streams.delete(path);
      if (s.timer) { clearTimeout(s.timer); s.timer = null; }
      try { await s.stream.close(); } catch (e) {}
    };
    ```
  - `demo/localdir_lib.js:259`: `scheduleFlush(path); return length;`
  - `demo/localdir_backend.cpp:44-66`: `LocalDirFile` overrides only `setSize()`, never `close()` or `flush()`.
- **Consequence**: Large saves to local folders can spuriously fail with `-EIO` mid-write; exported meshes/renders/images are silently 0 bytes or stale if tab closes within 250 ms of "Saved" toast.
- **Confidence**: high
- **Verify**: (a) Write chunks to `/mnt/proj/a.bin` with a 260 ms delay between chunks while slowing `stream.close()` by 50 ms → 2nd `write` hits `NoModificationAllowedError` (`-EIO`). (b) Export a `.glb` to `/mnt/proj/` and call `page.close()` 50 ms after `Saved` → file on real disk is 0 bytes.
- **Minimal fix**: (1) Track in-flight closing promises (`closing.set(path, p)`) and `await closing.get(path)` in `openStream`/`read`/`getSize`/`move`/`remove` before opening a new stream. (2) Override `LocalDirFile::flush()` / `close()` in `localdir_backend.cpp` to proxy a synchronous `_wasmfs_localdir_flush` call so POSIX `close()`/`fsync()` blocks until `stream.close()` finishes and returns `-EIO` on failure.

---

### 11. Multi-Tab Concurrent OPFS Access Clobbers `_autosave.blend` & `userpref.blend` (PC Unblocked; iPad "Continue Anyway")
- **Scenario**:
  1. On PC Chrome, `instanceGate({ blocking: false })` only shows a 15 s toast and lets Tab B boot alongside Tab A. On iPad, user can tap "Continue anyway" (`instance.js:66`).
  2. Both tabs mount the exact same OPFS `/opfs/home` via Emscripten's OPFS WasmFS backend.
  3. On boot, Tab B runs `os.replace('/opfs/home/_autosave.blend', '/opfs/home/_autosave_prev.blend')` (`main.js:2392`) — hijacking Tab A's active autosave and auto-restoring Tab A's scene.
  4. Both tabs then write `/opfs/home/_autosave.blend` (every 30 s) and `/opfs/home/.config/blender/5.3/config/userpref.blend` (every 30 s, because `_as_save` mutates `pf.file_preview_type` → dirties preferences → `_save_prefs` rewrites `userpref.blend`!).
  5. OPFS `FileSystemSyncAccessHandle` holds exclusive per-file locks across tabs → concurrent opens fail with `NoModificationAllowedError` / `-EIO` (swallowed by `AUTOSAVE ERR` / `USERPREF save ERR`), or tabs silently overwrite each other's autosaves.
- **Evidence**:
  - `demo/src/main.js:2038`: `await instanceGate({ blocking: IPAD_DEVICE, tel: telEvent });`
  - `demo/src/instance.js:47-54`: PC shows bar and returns; `instance.js:66`: iPad `Continue anyway`.
  - `demo/src/main.js:2388-2394, 2429-2432, 2337-2342`: shared fixed paths `_AS = '/opfs/home/_autosave.blend'` and `_UP = .../userpref.blend`; mutating `pf.file_preview_type` dirties `preferences.is_dirty`.
- **Consequence**: Tab A's autosave is silently overwritten by Tab B's different scene (or fails silently due to OPFS lock contention), and `userpref.blend` can fail or corrupt across tabs.
- **Confidence**: high
- **Verify**: Open two PC Chrome tabs with different scenes (Scene A = Cone, Scene B = Torus), wait 35 s, inspect `/opfs/home/_autosave.blend` and console for `AUTOSAVE ERR` / clobbered scene.
- **Minimal fix**: Namespace autosave per tab ID (`/opfs/home/_autosave_<tabId>.blend`, restore newest non-locked one on boot) and avoid mutating `pf.file_preview_type` inside `_as_save` (pass a flag or save/restore `preferences.is_dirty` so `_save_prefs` doesn't rewrite `userpref.blend` every 30 s).

---

### 12. Autosave Drops Painted/Generated Textures & `_pack_uploads` Misses Dropped Folders, UDIMs, Sequences, Fonts & Retries
- **Scenario**:
  1. User paints a texture in Texture Paint / Image Editor (generated or unpacked image, `im.is_dirty == True`) or bakes a texture, without manually clicking `Image ▸ Pack`.
  2. Autosave runs `_as_save()` → `bpy.ops.wm.save_as_mainfile(filepath=_AS, copy=True, compress=True)`. Unlike Blender's native `WM_autosave_write` (`wm_files.cc:2472` calls `ED_image_internal_autosave_flush`), `save_as_mainfile` does NOT pack dirty/generated images unless `G_FILE_AUTOPACK` is enabled!
  3. Separately, `_pack_uploads()` skips: (a) images in `/mnt/<folder>/` (Safari/Firefox drag-dropped folders, gone on reload), (b) UDIM tiled images (`im.source == 'TILED'`) and sequences (`'SEQUENCE'`), (c) fonts/sounds/movie clips in `/uploads/`, and (d) any image whose first `im.pack()` threw once (`_packed_try.add(k)` is never retried or cleared on `load_post`).
- **Evidence**:
  - `demo/src/main.js:2431`: `try: bpy.ops.wm.save_as_mainfile(filepath=_AS, copy=True, compress=True)` (vs `wm_files.cc:2472`: `ED_image_internal_autosave_flush(bmain)`).
  - `demo/src/main.js:2538-2550`:
    ```python
    _packed_try = set()
    def _pack_uploads():
        for im in bpy.data.images:
            if im.source != 'FILE' or im.packed_file is not None or not im.filepath or im.library: continue
            k = (im.name, im.filepath)
            if k in _packed_try: continue
            ...
            if not ap.startswith('/uploads/') or not os.path.isfile(ap): continue
            _packed_try.add(k)
            try: im.pack(); ...
    ```
- **Consequence**: After Jetsam crash, `O1d` auto-update reload, or `M3` switch, all painted/baked textures vanish (blank/black) and Safari dropped-folder textures / UDIMs / fonts turn pink/missing.
- **Confidence**: high
- **Verify**: Create a new image in Texture Paint, paint strokes, wait for autosave, reload page → R1 restores scene, inspect painted image pixels (all zero/blank). Drop a folder with `.blend` + `tex.png` in `?webkit_sim=1`, wait for autosave, reload → texture is missing/pink.
- **Minimal fix**: In `_as_save()`, temporarily pack dirty images (`for im in bpy.data.images: if im.is_dirty and im.has_data: im.pack()`) or run `bpy.ops.file.pack_all()` on dirty/ephemeral assets before writing `_AS`. Extend `_pack_uploads()` to include `/mnt/` when `!HAS_FSACCESS`, handle `TILED` images/fonts/sounds, clear `_packed_try` on `load_post`, and only add to `_packed_try` after `im.pack()` succeeds.

---

### 13. Silent OPFS Quota/Write Failures, 4× OPFS Amplification on Autosave, and Broken Autosave in `SAFE_MODE`
- **Scenario**:
  1. On iPad Safari, per-origin storage is already consumed by double-cached binaries (~140 MB across `blender-web-offline` + `blender-bin-v1`) + 64 MB `tardisk` (`__assets_*.tar`) + user `.blend`s.
  2. `_as_save()` calls `bpy.ops.wm.save_as_mainfile(filepath=_AS, copy=True, compress=True)`. In `wm_file_write` (`wm_files.cc:2347`), `use_save_versions = true` EVEN for `copy=True`! Thus every autosave keeps `_autosave.blend` + `_autosave.blend1` + `_autosave_prev.blend` + `_autosave.blend@` during write = **4× scene size** in OPFS!
  3. `BLI_dir_free_space` returns `-1` on Emscripten (`storage.cc:145-147`). When OPFS fills up (`QuotaExceededError`), `BLO_write_file` fails, `_autosave` / `_autosave_now` / `_save_prefs` / `_upd_tick` catch the exception and only `print(...)` to hidden console.
  4. In `SAFE_MODE` (`?safe=1`), `BLENDER_WEB_OPFS` is unset (so `/opfs` is never mounted), yet `_AS = '/opfs/home/_autosave.blend'` is hardcoded → every autosave fails silently while quit/GPU-lost banners still claim work is in `/opfs/home/_autosave.blend`.
- **Evidence**:
  - `blender/source/blender/windowmanager/intern/wm_files.cc:2347`: `blend_write_params.use_save_versions = true;` (regardless of `use_save_as_copy`).
  - `blender/source/blender/blenlib/intern/storage.cc:145-147`: `#elif defined(__EMSCRIPTEN__) return -1;`
  - `demo/src/main.js:2441, 2454, 2484, 2502, 2340`: `except Exception as e: print('AUTOSAVE ERR', e)` (never scanned in `scan()` to show a UI warning!).
  - `demo/src/main.js:2388, 2679-2680`: `ENV.HOME = SAFE_MODE ? "/tmp" : "/opfs/home"` vs hardcoded `_AS = '/opfs/home/_autosave.blend'`.
- **Consequence**: Autosave silently fails for hours when OPFS is full or in `?safe=1`; user gets zero warning and loses the entire session on crash/reload.
- **Confidence**: high
- **Verify**: Launch with `?safe=1` (or fill OPFS to quota in Playwright), edit scene, wait 35 s → console logs `AUTOSAVE ERR`, no UI banner appears, `/opfs/home/_autosave.blend` does not exist; inspect `/opfs/home` in normal mode after 2 autosaves → `_autosave.blend1` exists (redundant copy).
- **Minimal fix**: (1) In `_as_save()`, temporarily set `pf.save_version = 0` (or unset `use_save_versions` for copy/autosave) so `_autosave.blend1` is not created. (2) Scan `AUTOSAVE ERR` in `main.js:scan()` and display a visible warning banner ("Autosave failed — storage full? Download your .blend now"). (3) In `SAFE_MODE`, show a persistent "No autosave (safe mode)" badge instead of failing silently.

---

### 14. R1 Auto-Restore Makes `_autosave_prev.blend` the Active File & Manual Saves Never Clear `_autosave.blend`
- **Scenario**:
  1. **Overwriting user's `Ctrl+S` on next reload**: After a crash, R1 runs `bpy.ops.wm.open_mainfile(filepath='/opfs/home/_autosave_prev.blend')` (`main.js:2409`). `bpy.data.filepath` is now `/opfs/home/_autosave_prev.blend`. On PC Chrome, user edits and presses `Ctrl+S` → writes directly into `/opfs/home/_autosave_prev.blend`, sets `is_dirty = False`, shows green `💾 Saved: _autosave_prev.blend`. Later the user makes another edit (or opens `File ▸ New` and edits) creating `_autosave.blend`. On next reload, `main.js:2392` executes `os.replace(_AS, '/opfs/home/_autosave_prev.blend')` — **destroying the user's manually saved `_autosave_prev.blend`**.
  2. **Stale autosave overwrites newer manual save**: Session 1 creates `_autosave.blend` at t=4:30. User saves manually to `/mnt/proj/hero.blend` (or downloads on iPad) at t=5:00 (`is_dirty = False`), then closes tab. `_autosave.blend` was NEVER deleted on manual save! Next session rotates that older 4:30 `_autosave.blend` to `_autosave_prev.blend` and auto-opens it — user may keep editing the stale 4:30 version and overwrite their newer 5:00 `hero.blend`!
- **Evidence**:
  - `demo/src/main.js:2391-2394`: `if os.path.exists(_AS): os.replace(_AS, '/opfs/home/_autosave_prev.blend')`
  - `demo/src/main.js:2409`: `bpy.ops.wm.open_mainfile(filepath=_PREV)` (does not clear `bmain->filepath`, unlike Blender's native `wm_recover_auto_save` which sets `bmain->filepath[0] = '\0'` and `bmain->recovered = true`!).
  - No `save_post` handler anywhere removes `/opfs/home/_autosave.blend` after a real manual save.
- **Consequence**: User loses work they thought `Ctrl+S` saved safely, or inadvertently regresses their project by 30+ s after reloading a stale autosave.
- **Confidence**: high
- **Verify**: (a) Restore via R1, press `Ctrl+S` on PC Chrome → saves to `_autosave_prev.blend`; create new scene + edit → autosave writes `_autosave.blend`; reload → `_autosave_prev.blend` is clobbered. (b) Edit, wait for autosave, edit again, `save_as_mainfile('/opfs/home/real.blend')`, reload → R1 auto-opens the older pre-save `_autosave_prev.blend`.
- **Minimal fix**: (1) Open `_PREV` using Blender's recovery semantics (`use_scripts=True` and clear `bmain->filepath` / mark `recovered` via `wm.recover_auto_save` or C++ helper) so `Ctrl+S` prompts for a real destination instead of overwriting `_autosave_prev.blend`. (2) Register a `save_post` handler that unlinks `/opfs/home/_autosave.blend` whenever `filepath != _AS`.

---

### 15. Python Autosave Runs Mid-Modal / Mid-Render & Red-RAM Banner Misleadingly Claims "(autosave just ran)"
- **Scenario**:
  1. Unlike Blender's native `wm_autosave_timer` (`wm_files.cc:2525-2535`), Python `_autosave()` and `_autosave_now()` (`main.js:2433-2459`) do NOT check `w.modal_operators`, `is_job_running('RENDER')`, or `OBJECT_BAKE`.
  2. When the 30 s timer fires while the user is mid-transform/bevel/sculpt stroke or rendering F12, `_as_save()` invokes `bpy.ops.wm.save_as_mainfile` → `ED_editors_flush_edits(bmain)` while modal state is mid-mutation.
  3. On iPad when estimated RAM reaches ≥85% (red, `main.js:980-991`), `memHud` immediately shows `"⚠️ Crash likely — save your work (autosave just ran)"` upon writing `/tmp/autosave_req.txt` — up to 2.0 s BEFORE `_autosave_req` even polls the file (`main.js:2485`), before Zstd save finishes, and regardless of whether it succeeds — while triggering a memory-allocating Zstd save (`2 MiB` buffer + `PointersInDNA` + struct copies) at the exact peak of Jetsam pressure.
- **Evidence**:
  - `demo/src/main.js:2433-2442` & `2447-2454`: checks only `bpy.data.is_dirty` (no `modal_operators` / `is_job_running` check, unlike `_upd_tick` at `main.js:2492-2493`).
  - `demo/src/main.js:984, 990`:
    ```js
    w.append("⚠️ Crash likely — save your work (autosave just ran) and simplify the scene. ");
    ...
    if (now - memHudAsAt > 60000) { memHudAsAt = now; try { FS.writeFile("/tmp/autosave_req.txt", "mem-red"); ... } catch (_) {} }
    ```
  - `demo/src/main.js:2485`: `_autosave_req` timer interval is `2.0` s.
- **Consequence**: Mid-modal/mid-render autosave can freeze/corrupt transient edit state or crash during flush; iPad users trust "(autosave just ran)" and lose work if Jetsam kills the tab during the 2 s delay or during the Zstd memory spike.
- **Confidence**: high
- **Verify**: Start a modal Bevel or Sculpt drag holding mouse down past the 30 s autosave interval (`?autosave=5`): `_as_save()` executes mid-drag. Trigger red RAM (`?memlimit=2300&memhud=1`): banner says "(autosave just ran)" immediately before `AUTOSAVE mem-red` prints.
- **Minimal fix**: Add the same `busy` check from `_upd_tick` (`main.js:2492-2493`: `modal_operators`, `RENDER`, `OBJECT_BAKE`) to `_autosave` and `_autosave_req` (retry in 2 s when busy). Change red-RAM banner text to "saving…" until `scan()` sees `AUTOSAVE mem-red`, then update to "autosave done" (or "autosave FAILED" on `AUTOSAVE ERR`).

---

### 16. `O1d` / `O1c` Update & Restore Lifecycle Hazards (Offline Lockout, Mid-Input Reload, Sticky `?restore=no` / `restoring=1`)
- **Scenario**:
  1. **Offline PWA bricked mid-update**: User on flaky/train Wi-Fi triggers `O1c`/`O1d` after 30-byte `version.json` differs. `sw.js:78` executes `caches.delete(CACHE)` BEFORE fetching the new ~70 MB build, then reloads. Network drops during reload → offline app is completely dead and user cannot even launch Blender to reach OPFS `/opfs/home/_autosave.blend` until online again!
  2. **Reload while actively working**: In `runningUpdate` (`main.js:37-47`), if `_upd_tick` starts a 3 s `_as_save()` and user resumes dragging mid-save, `_upd_tick` finishes and writes `"saved"` to `/tmp/upd_state.txt`. Next tick checks `if (st === "saved")` BEFORE checking `_lastInput` → reloads right in the middle of user input (losing edits made after `_as_save()` started).
  3. **Sticky `?restore=no` & `restoring=1`**: Clicking "Discard" (`main.js:1006`) navigates to `?restore=no` (never removed from URL and never deletes `_autosave_prev.blend`); a later `O1d` reload preserves `?restore=no`, shows `"✅ Updated · your work will be restored"`, and then skips restoring! Conversely, `localStorage.restoring = "1"` (`main.js:1194`) has no `pagehide` cleanup, so a normal reload within 60 s falsely trips `RESTORE_CRASHED`; clicking "Open" sets sticky `?restore=auto` (`main.js:1017`), permanently disabling the crash-loop guard.
- **Evidence**:
  - `demo/public/sw.js:77-79`: `caches.delete(CACHE).then(() => notify({ type: "updated" }))`
  - `demo/src/main.js:38-46`: `if (st === "saved" || st === "clean")` runs before `performance.now() - _lastInput > 2000`.
  - `demo/src/main.js:1006`: `u.searchParams.set("restore", "no"); location.href = u.toString();`
  - `demo/src/main.js:1017`: `u.searchParams.set("restore", "auto"); location.href = u.toString();`
  - `demo/src/main.js:1194`: `localStorage.setItem("restoring", "1"); setTimeout(() => localStorage.removeItem("restoring"), 60000);` (no `pagehide` clear).
- **Consequence**: Offline user locked out of Blender & OPFS files; work done during slow update save lost on surprise reload; `O1d` update fails to restore scene after earlier "Discard".
- **Confidence**: high
- **Verify**: (a) Intercept SW `update`, drop network right after `caches.delete(CACHE)` → reload shows browser offline error. (b) Click "Discard", make edit, trigger `O1d` update → reloads with `?restore=no`, shows "your work will be restored", opens default cube.
- **Minimal fix**: (1) Stage new assets into a versioned cache (e.g. `blender-web-offline-<v>`) and only delete the old cache + reload once critical shell/wasm files succeed (rollback on offline error). (2) In `runningUpdate`, re-check `performance.now() - _lastInput > 2000` (or re-save if dirty again) before reloading. (3) Make "Discard" delete `_autosave_prev.blend` (or use one-shot `sessionStorage` flag instead of sticky `?restore=no` / `?restore=auto`), and clear `localStorage.restoring` on `pagehide` (same as `al_pending`).

---

### 17. `File ▸ Quit` / `Ctrl+Q` Writes `quit.blend` to Volatile `/tmp` Without Updating `/opfs/home/_autosave.blend`
- **Scenario**:
  1. User edits scene and selects `File ▸ Quit` (or presses `Ctrl+Q`) within 30 s of the last autosave (or before the first autosave).
  2. `WM_exit_ex` saves `quit.blend` to `BKE_tempdir_base()` (`/tmp/quit.blend` — volatile MEMFS!) and never invokes Python `_as_save()` into `/opfs/home/_autosave.blend`.
  3. `main.js:921` displays `"Blender quit (File ▸ Quit / Ctrl+Q). Saved files stay in 📁; unsaved work is in /opfs/home/_autosave.blend. [Start again]"`.
  4. User clicks `Start again` (`location.reload()`), wiping `/tmp/quit.blend`.
- **Evidence**:
  - `blender/source/blender/windowmanager/intern/wm_init_exit.cc:541-555`:
    ```cpp
    BLI_path_join(filepath, sizeof(filepath), BKE_tempdir_base(), BLENDER_QUIT_FILE);
    ...
    BLO_write_file(bmain, filepath, fileflags, &blend_file_write_params, nullptr)
    ```
  - `demo/src/main.js:915-923`: `b.innerHTML = "Blender quit (File ▸ Quit / Ctrl+Q). Saved files stay in 📁; unsaved work is in <code>/opfs/home/_autosave.blend</code>. ..."`
- **Consequence**: Up to 30+ s of work (or 100% of a <30 s session) is lost on clicking `Start again`, directly contradicting the quit banner.
- **Confidence**: high
- **Verify**: Boot fresh Blender, add Suzanne at t=10 s (before 30 s autosave), press `Ctrl+Q`, click `Start again` → default cube opens; Suzanne is gone.
- **Minimal fix**: In `wm_init_exit.cc` (`#ifdef __EMSCRIPTEN__`), write `quit.blend` directly to `/opfs/home/_autosave.blend` (when `BLENDER_WEB_OPFS` is set and `bmain` is dirty), or hook `bpy.app.handlers.exit_pre` in `SHADOW_POOL_PY` to call `_as_save()` when `bpy.data.is_dirty`.

---

### 18. `mountViaFileSystemAccess` Keys Local Mounts Only by `dir.name` → Silently Overwrites Wrong Project Folder
- **Scenario**:
  1. On PC Chrome, user opens/mounts `C:\Projects\GameA\scenes` → mounted at `/mnt/scenes`, `mountedNames.add("scenes")`.
  2. Later in the same session, user does `File ▸ Save As` (or `Open the whole folder…`) and picks `C:\Projects\GameB\scenes` (same leaf directory name `scenes`).
  3. `mountViaFileSystemAccess()` checks `if (!mountedNames.has(dir.name))` → `false`! It skips `mountIdbPut` and `wasmfs_mount_localdir`, returning `/mnt/scenes` (still bound to `GameA\scenes`).
  4. User saves `level1.blend` in `/mnt/scenes` → **silently overwrites `GameA\scenes\level1.blend`** instead of `GameB\scenes\level1.blend`.
- **Evidence**:
  - `demo/src/main.js:1576-1599`:
    ```js
    const dir = await window.showDirectoryPicker({ mode: "read" });
    const mountPoint = MOUNT_ROOT + "/" + dir.name;
    if (!mountedNames.has(dir.name)) {
      await mountIdbPut(mountPoint, dir);
      ...
      mountedNames.add(dir.name);
    }
    return mountPoint;
    ```
  - Also `demo/src/main.js:1903-1908` (`offerOpenFolder`) calls `mountViaFileSystemAccess()` without checking/setting `pickerBusy`, allowing concurrent calls to race on single global `g_pending_key[512]` in `demo/localdir_backend.cpp:199, 275`.
- **Consequence**: Silent cross-project file overwrite on the user's real PC disk.
- **Confidence**: high
- **Verify**: Mount folder `dir1/scenes` (`a.txt`), then call `mountViaFileSystemAccess()` picking `dir2/scenes` (`b.txt`): check `dir.isSameEntry` fails yet `/mnt/scenes` still lists `a.txt` and writes go to `dir1/scenes`.
- **Minimal fix**: Store `{ mountPoint, handle }` per mount; check `await existing.handle.isSameEntry(dir)`. If `false`, allocate a disambiguated mount point (`/mnt/scenes_2`, `/mnt/scenes_3`, …). Guard `offerOpenFolder` with `pickerBusy`.

---

### 19. Relative Paths Mangled on iPad `Save As`/`Save Copy` (`/tmp/websave/`) and Every Autosave (`/opfs/home/`)
- **Scenario**:
  1. User opens a `.blend` with relative external paths (`//textures/albedo.png` or `//lib.blend`) from `/mnt/proj/scene.blend` or `/uploads/scene.blend`.
  2. **Autosave**: `_as_save()` calls `bpy.ops.wm.save_as_mainfile(filepath='/opfs/home/_autosave.blend', copy=True, compress=True)`. Default `relative_remap` is `True` (`wm_files.cc:4563`). `BLO_write_file_impl` calls `BKE_bpath_relative_rebase(mainvar, dir_src, "/opfs/home/")` → writes `//../../mnt/proj/textures/albedo.png` into `_autosave.blend`!
  3. **iPad/Safari `Save As` / `Save Copy`**: `wm_save_as_mainfile_invoke` calls `wm_web_save_download` BEFORE setting `relative_remap` (`wm_files.cc:4331-4343`); `filepath` is forced to `/tmp/websave/<name>` with default `relative_remap = True` → writes `//../../uploads/...` or `//../../mnt/...` into the downloaded `.blend`! Also user cannot pick a new filename or toggle `Compress` on iPad `Save As`/`Save Copy`.
- **Evidence**:
  - `demo/src/main.js:2431`: `bpy.ops.wm.save_as_mainfile(filepath=_AS, copy=True, compress=True)` (omits `relative_remap=False`).
  - `blender/source/blender/windowmanager/intern/wm_files.cc:4257-4263, 4331-4343, 4561-4565`: `wm_web_save_download` forces `/tmp/websave/%s` with RNA default `relative_remap=true`.
  - `blender/source/blender/blenloader/intern/writefile.cc:2095-2107`: `BKE_bpath_relative_rebase` / `BKE_bpath_relative_convert`.
- **Consequence**: Downloaded or autosave-restored `.blend` files have broken `//../../tmp/...` / `//../../uploads/...` / `//../../mnt/...` paths when opened on desktop Blender (missing textures & linked libraries).
- **Confidence**: high
- **Verify**: Open `/mnt/proj/scene.blend` containing an unpacked image with `filepath == "//tex.png"`; trigger autosave or iPad `Save As`; inspect `im.filepath` in the saved `.blend` on desktop → `"//../../mnt/proj/tex.png"` instead of `"//tex.png"`.
- **Minimal fix**: Pass `relative_remap=False` in `_as_save()` (`main.js:2431`) and set `RNA_boolean_set(op->ptr, "relative_remap", false)` inside `wm_web_save_download` (`wm_files.cc:4259`).

---

### 20. Uncaught Error in `pickSingleBlend` Permanently Locks `pickerBusy = true` → Disables Save & Open
- **Scenario**:
  1. On a fallback path calling `pickSingleBlend()` (e.g. `showOpenFilePicker` throws non-AbortError, or `?openchooser=1` "Just one file…"), user selects a file that fails `await f.arrayBuffer()` or `FS.writeFile` (OOM, unreadable file, permission error).
  2. `inp.onchange` is an `async` callback with no `try/catch`; the rejection is unhandled and `resolve(...)` is never called.
  3. `__blenderFileOpenHook` awaits `pickSingleBlend()` forever, so `finally { pickerBusy = false; }` never runs.
  4. Both `__blenderFileOpenHook` (`main.js:1954`) and `__blenderSaveHook` (`main.js:1748`) check `if (pickerBusy) return;` and silently no-op for the rest of the session.
- **Evidence**:
  - `demo/src/main.js:1861-1876`:
    ```js
    function pickSingleBlend() {
      return new Promise((resolve) => {
        ...
        inp.onchange = async () => {
          const f = inp.files[0]; inp.remove();
          if (!f) return resolve(null);
          ...
          window.__upl(FS, "/uploads/" + f.name, new Uint8Array(await f.arrayBuffer()));
          resolve("file:/uploads/" + f.name);
        };
    ```
  - `demo/src/main.js:1748`: `window.__blenderSaveHook = async () => { if (pickerBusy) return; ... }`
- **Consequence**: User can no longer invoke `File ▸ Save` (folder picker) or `File ▸ Open` for the rest of the session, with zero error feedback.
- **Confidence**: high
- **Verify**: Stub `File.prototype.arrayBuffer` to reject once, trigger `pickSingleBlend()`, then invoke `window.__blenderSaveHook()`: returns immediately without opening folder picker because `pickerBusy` is stuck `true`.
- **Minimal fix**: Wrap `inp.onchange` body in `try { ... resolve(...); } catch (e) { log("open file failed: " + e); resolve(null); }`, and use separate `openBusy`/`saveBusy` or a timeout/guard.

---

### 21. `provider_read` Writes to WASM Address 0 on `_malloc` OOM; `ProviderFile::materialize` Ignores Read Errors; `insertMove` Corrupts `path` on Failure
- **Scenario**:
  1. **Address-0 corruption**: On Safari/Firefox (drag-dropped folder via `ProviderBackend`) or `/assets`, `provider_read` allocates `p = _malloc(n)` and immediately executes `HEAPU8.set(data, p)` without checking `if (!p)`. Under tight iPad RAM (or large dropped `.blend`/texture), `_malloc` returns `0` → `HEAPU8.set(data, 0)` overwrites WASM linear memory starting at address 0!
  2. **Silent 0-byte read**: In `ProviderFile::materialize()`, `err` returned by `provider_read` is never checked. If `readFile()` fails (revoked handle, truncated/evicted `tardisk` file on iPad, I/O error), `buffer` stays empty and `loaded = true` → Blender reads 0 bytes with no `EIO` error!
  3. **Corrupt path on failed rename**: `ProviderDirectory::insertMove` mutates `f->path = childPath(name)` BEFORE calling `provider_rename`; if `provider_rename` fails, the in-memory `ProviderFile` permanently points to the wrong path.
- **Evidence**:
  - `demo/provider-fs.js:35-37`:
    ```js
    n = data.length;
    if (n > 0) { p = _malloc(n); HEAPU8.set(data, p); }
    ```
  - `demo/provider_backend.cpp:107-119`: `err` is passed to `provider_read(..., &err)` and completely ignored; `loaded = true;`.
  - `demo/provider_backend.cpp:235-251`: `f->path = childPath(name);` executes before `provider_rename(..., &err)`.
- **Consequence**: Silent WASM memory corruption at address 0 on OOM, silent 0-byte file reads (e.g. blank textures/assets/corrupt opens), or desynced node paths on rename errors.
- **Confidence**: high
- **Verify**: Mock `_malloc` to return `0` in `provider_read` → `HEAPU8[0..n]` gets overwritten. Force `assetProvider.readFile` to throw → `open("/assets/...")` + `read()` returns 0 bytes (EOF) instead of `-EIO`.
- **Minimal fix**: In `provider-fs.js:36`, check `if (!p) { n = 0; err = 1; } else HEAPU8.set(data, p);`. In `provider_backend.cpp`, propagate `err` from `materialize()` (return `-EIO` from `open`/`read`/`write` without setting `loaded = true`), and restore `f->path = from` if `provider_rename` returns non-zero.

---

### 22. `mountDropEntry` Reuses Constant `DROP_MOUNT = 1` → Dropping a 2nd Folder Corrupts the 1st Folder's Reads
- **Scenario**:
  1. In Safari or Firefox (no `showDirectoryPicker`), user drags & drops `FolderA` (`/mnt/FolderA`) and opens `scene.blend` referencing external textures or linked libraries inside `/mnt/FolderA/`.
  2. Later user drags & drops `FolderB` (`/mnt/FolderB`).
  3. `mountDropEntry` overwrites `Module.geckoProviders[1] = provider` (`DROP_MOUNT = 1`), while existing WasmFS `ProviderFile`/`ProviderDirectory` nodes under `/mnt/FolderA` still hold `mountId == 1`.
  4. Any subsequent lazy read (unopened texture, linked library, reload) under `/mnt/FolderA/...` queries `FolderB`'s provider instead.
- **Evidence**:
  - `demo/src/main.js:1683, 1735-1739`:
    ```js
    const DROP_MOUNT = 1;
    ...
    Module.geckoProviders[DROP_MOUNT] = provider;
    const rc = window.Module.ccall("blender_web_mount_provider", "number", ["number", "string"], [DROP_MOUNT, mountPoint]);
    ```
- **Consequence**: Missing or wrong textures/libraries read from `FolderB` under `FolderA`'s paths, potentially baked into saved `.blend` files.
- **Confidence**: high
- **Verify**: In `?webkit_sim=1`, drop `FolderA` (`a.png`, `tex.png`), then drop `FolderB` (`tex.png` with different pixels); read `/mnt/FolderA/tex.png` → returns `FolderB/tex.png` bytes, and `/mnt/FolderA/a.png` fails (returns 0 bytes via #21).
- **Minimal fix**: Replace constant `DROP_MOUNT = 1` with an incrementing counter `let nextDropMount = 1; const id = nextDropMount++;` (and disambiguate colliding `rootEntry.name` mount paths).

---

### 23. `Clear data…` Wipes OPFS & `blender-localmount` Without Checking Running Tabs or Lock Failures
- **Scenario**:
  1. User has Blender running in Tab A (or backgrounded on iPad) with files in OPFS `/opfs/home` and/or a mounted local folder (`blender-localmount` IDB).
  2. User opens Tab B (splash), opens `ⓘ About`, clicks `Clear data…` and confirms.
  3. `Clear data…` does NOT check `navigator.locks.query()` for running Blender instances; it immediately deletes all Cache Storage, all IndexedDBs (resolving immediately on `onblocked`), and recursively removes every OPFS entry (swallowing `.catch(() => {})` on locked files).
  4. Tab A's OPFS home, autosave, `userpref.blend`, and `blender-localmount` handle are wiped mid-session; locked files (e.g. `__assets_*.tar`) survive, leaving half-deleted storage (contributing to `H83`).
- **Evidence**:
  - `demo/src/main.js:184-198`:
    ```js
    try { for (const k of await caches.keys()) await caches.delete(k); } catch {}
    try {
      const dbs = indexedDB.databases ? await indexedDB.databases() : [{ name: "blender-fs" }];
      for (const d of dbs) if (d.name) await new Promise((r) => { const q = indexedDB.deleteDatabase(d.name); q.onsuccess = q.onerror = q.onblocked = r; setTimeout(r, 2000); });
    } catch {}
    try { const root = await navigator.storage.getDirectory(); for await (const [n] of root.entries()) await root.removeEntry(n, { recursive: true }).catch(() => {}); } catch {}
    ```
- **Consequence**: Running Tab A silently loses OPFS persistence/autosave and localdir handles, and partial deletion of locked files leaves inconsistent storage.
- **Confidence**: high
- **Verify**: Run Blender in Tab A; open Tab B and click `Clear data…`: OPFS `/opfs/home` is wiped while Tab A is live and `blender-localmount` is deleted/blocked without warning.
- **Minimal fix**: Query `navigator.locks.query()` for `blender-run|*` before clearing and refuse (or offer to save & close other tabs via `M3` first); terminate `zstdWorker` and unregister SW before `location.reload()`; report if any OPFS entry could not be removed.

---

### 24. Big Files (> 2 GiB Blocks / > 4 GiB Memory): `writefile.cc` Silently Drops >2 GiB Blocks & JS Whole-File Copies Cause 3–4× RAM OOM
- **Scenario**:
  1. wasm32 (`sizeof(void*) == 4`) has `SYSTEM_SUPPORTS_WRITING_FILE_VERSION_1 == false` (`BLO_core_blend_header.hh:46`), so it always writes legacy `BHead4` (`int32_t len`, max `INT32_MAX` = 2 GiB - 1).
  2. If any single written block exceeds `INT32_MAX` (huge packed image/array/mesh attribute on PC with 4 GiB `-sMAXIMUM_MEMORY=4294967296`), `writestruct_at_address_nr` (`writefile.cc:919-922`), `writedata` (`writefile.cc:1072-1076`), and `writedata_do_write` (`writefile.cc:484-487`) log/assert and `return;` **WITHOUT setting `wd->validation_data.critical_error = true`**! `BLO_write_file` returns `true` with a missing data block!
  3. On JS upload/open/download (`main.js:1767, 1872, 1887, 1947`, `touch.js:656, 676`), files are loaded via full-file `await f.arrayBuffer()` + `FS.writeFile` (MEMFS) + Blender heap (3–4× RAM) and `/uploads` is never freed; `provider_backend.cpp:62, 149` casts sizes to signed `int` (overflows at 2 GiB).
- **Evidence**:
  - `blender/source/blender/blenloader_core/BLO_core_blend_header.hh:46`: `#define SYSTEM_SUPPORTS_WRITING_FILE_VERSION_1 (ENDIAN_ORDER == L_ENDIAN && sizeof(void *) == 8)`
  - `blender/source/blender/blenloader/intern/writefile.cc:919-922, 1070-1076`:
    ```cpp
    if (len_in_bytes > INT32_MAX) {
      CLOG_ERROR(&LOG, "Cannot write chunks bigger than INT_MAX.");
      return;
    }
    ```
  - `scripts/.link53.sh:159`: `-sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=1073741824 -sMAXIMUM_MEMORY=4294967296`
  - `demo/provider_backend.cpp:62, 149`: `int* outLen`, `(int)buffer.size()`.
- **Consequence**: Any block > 2 GiB is silently omitted from a "successful" `.blend` save (corrupted/unopenable file); opening/saving large files (200–500+ MB on iPad, ~1+ GB on PC) triggers OOM/Jetsam due to 3–4× full-buffer duplication.
- **Confidence**: medium (hard to reach >2 GiB single block inside 4 GiB wasm32 heap, but 3–4× copy OOM is easily hit at 200–600 MB).
- **Verify**: (a) Code inspection + unit test calling `writedata` with `len > INT32_MAX` verifies `critical_error` remains `false`. (b) Open a 200 MB `.blend` via `pickSingleBlendFS` (`U3`) and measure RAM before/after: `/uploads/<name>` stays in MEMFS forever and peak RAM jumps >600 MB.
- **Minimal fix**: Set `wd->validation_data.critical_error = true` in `writefile.cc:485, 920, 1074` so >2 GiB block fails the save explicitly instead of writing a corrupt file. Stream large uploads in chunks via `FS.open`/`FS.write` instead of one `ArrayBuffer` and unlink `/uploads/<name>` after `open_mainfile` (once #1 is fixed so `Ctrl+S` doesn't write back to `/uploads/`).

---

### 25. iPad `MP_LITE` Permanently Corrupts Saved EEVEE Settings on Scene Rename + Unwarned Safari 7-Day OPFS Eviction (`R1c`)
- **Scenario**:
  1. On iPad (`MP_LITE == '1'`), `_mp_lite_eevee()` overwrites `use_shadows=False`, `use_raytracing=False`, `use_volumetric_shadows=False`, `use_gtao=False`, `taa_samples=16`, `preview_pixel_size='2'`, storing originals in `_ml_orig` keyed by `(sc.name, grp, name)`.
  2. If the user renames the Scene (e.g. `Scene` → `HeroScene`) or creates a new Scene, `k not in _ml_orig` in `_ml_save_pre` → originals are NOT restored on save, permanently saving iPad Lite crippled EEVEE settings into the `.blend` file for desktop! (Similarly `_cap_pool_opened()` at `main.js:2095-2106` permanently lowers `shadow_pool_size` to `128` without restoring on save.)
  3. On iPad Safari tabs (not "Add to Home Screen"), Safari can evict all origin OPFS/IDB storage after 7 days of inactivity (`R1c`, `docs/BACKLOG.md:1639`). `navigator.storage.persist()` is called fire-and-forget (`.catch(() => {})` at `main.js:74, 310`), ignoring its `false` return value.
- **Evidence**:
  - `demo/src/main.js:2366-2379`:
    ```python
    k = (sc.name, grp, name)
    if k not in _ml_orig: _ml_orig[k] = getattr(obj, name)
    ...
    if k in _ml_orig and getattr(obj, name) == val: setattr(obj, name, _ml_orig[k])
    ```
  - `demo/src/main.js:74, 310`: `navigator.storage.persist().catch(() => {})` (return value discarded).
- **Consequence**: Desktop Blender opens iPad-saved `.blend` with shadows/raytracing/GTAO silently disabled and 2× viewport pixelation; non-PWA Safari users lose all OPFS-stored `.blend` files after 7 days of non-use without prior warning.
- **Confidence**: high
- **Verify**: Launch with `?ipad=1`, rename `Scene` to `MyScene`, save `.blend`, open on desktop 5.3.1 → `use_shadows == False`, `use_raytracing == False`, `preview_pixel_size == '2'`.
- **Minimal fix**: Key `_ml_orig` by `sc.session_uid` (or `sc.as_pointer()`, stable across renames) and also capture/restore `shadow_pool_size`. Check `await navigator.storage.persisted()` on iPad Safari when not standalone (`!navigator.standalone`) and show a quiet warning in `📁 Files` / launcher to download `.blend` or Add to Home Screen.
