/**
 * JS side of the local-directory wasmfs backend (localdir_backend.cpp).
 *
 * The async hooks run on a wasmfs proxy worker. They read file bytes straight
 * from the FileSystemDirectoryHandle the user picked, which the page stashed in
 * a dedicated IndexedDB database ("blender-localmount") — handles survive
 * structured-clone into IDB and can be read back from any worker in the origin,
 * keeping their granted permission for the session. Nothing is copied up front:
 * getSize/read pull only what Blender asks for, on demand.
 *
 * WRITES: the mount is picked read-only, and PROMOTES to read-write lazily the
 * first time Blender writes. On that first write we request 'readwrite'
 * permission on the directory handle; once granted the whole mount is writable
 * for the session. Writes go to disk via FileSystemWritableFileStream. A stream
 * is cached per file and flushed (closed) shortly after the last write — a
 * .blend save is many sequential chunks, and reopening (copying existing data)
 * per chunk would be O(n^2). getSize/read of a file with a pending stream flush
 * it first so reads observe fresh bytes.
 *
 * RENAME / UNLINK (G1): Blender saves to `x.blend@` and renames it over `x.blend`
 * (an older `x.blend` becomes `x.blend1` the same way). move/remove below apply
 * that to the real folder; before, only wasmfs' in-memory tree changed.
 */
addToLibrary({
  /* Proxy-worker hooks called from localdir_backend.cpp; each stores 0/-errno. */
  _wasmfs_localdir_set_size__i53abi: true,
  _wasmfs_localdir_set_size__sig: 'vpppjp',
  _wasmfs_localdir_set_size__deps: ['$wasmFS$backends', 'emscripten_proxy_finish'],
  _wasmfs_localdir_set_size: async function (ctx, backend, file, size, errPtr) {
    var err = await wasmFS$backends[backend].setSize(file, size);
    {{{ makeSetValue('errPtr', 0, 'err', 'i32') }}};
    _emscripten_proxy_finish(ctx);
  },
  _wasmfs_localdir_commit__deps: ['$wasmFS$backends', 'emscripten_proxy_finish'],
  _wasmfs_localdir_commit: async function (ctx, backend, file, errPtr) {
    var err = await wasmFS$backends[backend].commit(file);
    {{{ makeSetValue('errPtr', 0, 'err', 'i32') }}};
    _emscripten_proxy_finish(ctx);
  },
  _wasmfs_localdir_move__deps: ['$wasmFS$backends', 'emscripten_proxy_finish'],
  _wasmfs_localdir_move: async function (ctx, backend, fromPtr, toPtr, errPtr) {
    var err = await wasmFS$backends[backend].move(UTF8ToString(fromPtr), UTF8ToString(toPtr));
    {{{ makeSetValue('errPtr', 0, 'err', 'i32') }}};
    _emscripten_proxy_finish(ctx);
  },
  _wasmfs_localdir_remove__deps: ['$wasmFS$backends', 'emscripten_proxy_finish'],
  _wasmfs_localdir_remove: async function (ctx, backend, pathPtr, errPtr) {
    var err = await wasmFS$backends[backend].remove(UTF8ToString(pathPtr));
    {{{ makeSetValue('errPtr', 0, 'err', 'i32') }}};
    _emscripten_proxy_finish(ctx);
  },

  _wasmfs_localdir_kind__deps: ['$wasmFS$backends', 'emscripten_proxy_finish'],
  _wasmfs_localdir_kind: async function (ctx, backend, pathPtr, kindPtr) {
    var kind = await wasmFS$backends[backend].kind(UTF8ToString(pathPtr));
    {{{ makeSetValue('kindPtr', 0, 'kind', 'i32') }}};
    _emscripten_proxy_finish(ctx);
  },
  _wasmfs_localdir_list__deps: ['$wasmFS$backends', '$stringToNewUTF8', 'emscripten_proxy_finish'],
  _wasmfs_localdir_list: async function (ctx, backend, pathPtr, listPtr) {
    var text = await wasmFS$backends[backend].list(UTF8ToString(pathPtr));
    var ptr = text === null ? 0 : stringToNewUTF8(text);
    {{{ makeSetValue('listPtr', 0, 'ptr', '*') }}};
    _emscripten_proxy_finish(ctx);
  },

  _wasmfs_create_localdir_backend_js__deps: [
    '$wasmFS$backends',
    '_wasmfs_localdir_get_file_path',
    '_wasmfs_localdir_get_pending_key',
  ],
  _wasmfs_create_localdir_backend_js: function (backend) {
    // Each mount stores its handle under its own IDB key (the mount point) —
    // capture ours NOW; the pending-key global is reused by the next mount.
    const idbKey = UTF8ToString(__wasmfs_localdir_get_pending_key()) || 'current';
    // Lazily resolved once per backend, on this proxy worker.
    let dirHandleP = null;
    const getDir = () => {
      if (!dirHandleP) {
        dirHandleP = (async () => {
          const db = await new Promise((res, rej) => {
            const r = indexedDB.open('blender-localmount'); // no version: open current
            r.onsuccess = () => res(r.result);
            r.onerror = () => rej(r.error);
          });
          const get = (key) => new Promise((res, rej) => {
            const t = db.transaction('handles').objectStore('handles').get(key);
            t.onsuccess = () => res(t.result);
            t.onerror = () => rej(t.error);
          });
          const rec = (await get(idbKey)) || (await get('current'));
          return rec ? rec.handle : null;
        })();
      }
      return dirHandleP;
    };

    // Promotion state: 'unknown' until the first write, then 'granted'/'denied'
    // for the session. requestPermission() needs main-thread TRANSIENT USER
    // ACTIVATION, which does NOT exist on this proxy worker — so we ask the
    // page (main thread) to run the prompt, over a BroadcastChannel. The page
    // still has activation for ~5s after the user's Save click. A concurrent
    // save fires many write chunks; they all await one in-flight request.
    let granted = false;
    let promoP = null;
    let lastFail = 0;
    const doPromote = async (dir) => {
      /* Fast path: handle already carries readwrite (e.g. re-mount). */
      try {
        if (dir && dir.queryPermission &&
            (await dir.queryPermission({ mode: 'readwrite' })) === 'granted') {
          return true;
        }
      } catch (e) {}
      /* Ask the main thread to prompt (it has the user activation). */
      if (typeof BroadcastChannel === 'undefined') return false;
      return await new Promise((resolve) => {
        const id = Date.now() + ':' + Math.random();
        const bc = new BroadcastChannel('localdir-perm');
        const done = (g) => { clearTimeout(to); bc.close(); resolve(!!g); };
        const to = setTimeout(() => done(false), 15000); // no answer: retry next write
        bc.onmessage = (e) => {
          if (e.data && e.data.type === 'response' && e.data.id === id) done(e.data.granted);
        };
        bc.postMessage({ type: 'request', id, mountPoint: idbKey });
      });
    };
    const ensureWritable = async (dir) => {
      if (granted) return true;
      /* Cooldown: a single save fires many write chunks. After a failed/denied
       * prompt, suppress re-prompting for 10s so one dismissal doesn't spam a
       * prompt per chunk; a later save can try again (the user may grant then). */
      if (Date.now() - lastFail < 10000) return false;
      if (!promoP) {
        promoP = doPromote(dir).then((g) => {
          promoP = null;
          if (g) { granted = true; } else { lastFail = Date.now(); }
          return g;
        });
      }
      return promoP;
    };

    // Cache resolved FileSystemFileHandles by relative path (Blender reads/writes
    // a file in many small chunks; re-navigating each time would be wasteful).
    const handleCache = new Map();
    const resolve = async (dir, path, create) => {
      if (!create && handleCache.has(path)) return handleCache.get(path);
      const parts = path.split('/').filter(Boolean);
      let d = dir;
      for (let i = 0; i < parts.length - 1; i++) {
        d = await d.getDirectoryHandle(parts[i], { create: !!create });
      }
      const fh = await d.getFileHandle(parts[parts.length - 1], { create: !!create });
      handleCache.set(path, fh);
      return fh;
    };

    // Per-path pending writable stream + debounced flush. Closing a
    // FileSystemWritableFileStream is what actually commits to disk.
    // G10 #5: a failed close() (disk full, permission revoked) means the file on
    // disk is NOT what was written; the error must reach the writer.
    const streams = new Map(); // path -> { stream, timer }
    const closing = new Map(); // path -> Promise of the close() in progress
    const failed = new Map();  // path -> -errno of a failed commit, until the file is rewritten
    const errnoOf = (e) => (e && e.name === 'QuotaExceededError') ? -{{{ cDefs.ENOSPC }}} :
      (e && e.name === 'NotAllowedError') ? -{{{ cDefs.EACCES }}} : -{{{ cDefs.EIO }}};
    const openStream = async (fh, path) => {
      if (closing.has(path)) await closing.get(path);
      let s = streams.get(path);
      if (s) {
        if (s.timer) { clearTimeout(s.timer); s.timer = null; }
        return s.stream;
      }
      const stream = await fh.createWritable({ keepExistingData: true });
      s = { stream, timer: null };
      streams.set(path, s);
      return stream;
    };
    const scheduleFlush = (path) => {
      const s = streams.get(path);
      if (!s) return;
      if (s.timer) clearTimeout(s.timer);
      s.timer = setTimeout(() => { flushStream(path); }, 250);
    };
    // Commit pending writes of `path`; 0 or the -errno of this or an earlier failed commit.
    const flushStream = async (path) => {
      if (closing.has(path)) await closing.get(path);
      const s = streams.get(path);
      if (s) {
        streams.delete(path);
        if (s.timer) { clearTimeout(s.timer); s.timer = null; }
        const p = s.stream.close().catch((e) => {
          console.error('localdir: writing ' + path + ' failed: ' + (e && e.message || e));
          failed.set(path, errnoOf(e));
        });
        closing.set(path, p);
        await p;
        closing.delete(path);
      }
      return failed.get(path) || 0;
    };

    // Parent directory handle + leaf name of a relative path.
    const parentOf = async (dir, path, create) => {
      const parts = path.split('/').filter(Boolean);
      let d = dir;
      for (let i = 0; i < parts.length - 1; i++) {
        d = await d.getDirectoryHandle(parts[i], { create: !!create });
      }
      return { d, name: parts[parts.length - 1] };
    };
    const forget = (path) => {
      for (const k of [...handleCache.keys()]) {
        if (k === path || k.startsWith(path + '/')) handleCache.delete(k);
      }
    };

    wasmFS$backends[backend] = {
      move: async (from, to) => {
        try {
          const dir = await getDir();
          if (!dir) return -{{{ cDefs.EBADF }}};
          if (!(await ensureWritable(dir))) return -{{{ cDefs.EACCES }}};
          /* Never replace a good file with one that did not reach the disk. */
          const err = await flushStream(from);
          if (err) return err;
          await flushStream(to);
          failed.delete(to);
          const dst = await parentOf(dir, to, /*create=*/ true);
          let src;
          try { src = await resolve(dir, from); } catch (e) {
            if (!e || e.name !== 'NotFoundError') throw e;
            /* Created but never written (not on disk yet): the target becomes empty.
             * Never empty a file that has something in it (the source may have been deleted by another program). */
            forget(from); forget(to);
            try {
              if ((await (await dst.d.getFileHandle(dst.name)).getFile()).size > 0) return -{{{ cDefs.ENOENT }}};
            } catch (e2) { if (!e2 || e2.name !== 'NotFoundError') throw e2; }
            await (await (await dst.d.getFileHandle(dst.name, { create: true })).createWritable()).close();
            return 0;
          }
          forget(from); forget(to);
          /* FileSystemHandle.move() replaces an existing target in Chromium; if it is
           * missing or refuses, copy + delete (same end state, not atomic). */
          let moved = false;
          if (src.move) {
            try { await src.move(dst.d, dst.name); moved = true; } catch (e) {}
          }
          if (!moved) {
            const data = await src.getFile();
            const out = await (await dst.d.getFileHandle(dst.name, { create: true })).createWritable();
            await out.write(data);
            await out.close();
            const sp = await parentOf(dir, from);
            await sp.d.removeEntry(sp.name);
          }
          return 0;
        } catch (e) {
          return -{{{ cDefs.EIO }}};
        }
      },

      remove: async (path) => {
        try {
          const dir = await getDir();
          if (!dir) return -{{{ cDefs.EBADF }}};
          if (!(await ensureWritable(dir))) return -{{{ cDefs.EACCES }}};
          await flushStream(path);
          failed.delete(path);
          forget(path);
          const p = await parentOf(dir, path);
          try { await p.d.removeEntry(p.name); } catch (e) {
            if (!e || e.name !== 'NotFoundError') throw e; // created, never written: not on disk
          }
          return 0;
        } catch (e) {
          return -{{{ cDefs.EIO }}};
        }
      },

      kind: async (path) => {
        try {
          const dir = await getDir();
          if (!dir) return 0;
          const p = await parentOf(dir, path);
          try { await p.d.getFileHandle(p.name); return 1; } catch (e) { return e && e.name === 'TypeMismatchError' ? 2 : 0; }
        } catch (e) {
          return 0; // no such parent, name not allowed
        }
      },

      list: async (path) => {
        try {
          let d = await getDir();
          if (!d) return null;
          for (const part of path.split('/').filter(Boolean)) d = await d.getDirectoryHandle(part);
          let text = '';
          for await (const [name, h] of d.entries()) {
            /* .crswap = Chrome's own temporary file of an open writable stream */
            if (!/\n|\.crswap$/.test(name)) text += (h.kind === 'directory' ? 'D' : 'F') + name + '\n';
          }
          return text;
        } catch (e) {
          return null; // e.g. a directory created here with nothing in it yet
        }
      },

      commit: async (file) => {
        try {
          return await flushStream(UTF8ToString(__wasmfs_localdir_get_file_path(file)));
        } catch (e) {
          return errnoOf(e);
        }
      },

      allocFile: async () => {},
      freeFile: async (file) => {
        // File node going away: commit any pending stream.
        try {
          const path = UTF8ToString(__wasmfs_localdir_get_file_path(file));
          await flushStream(path);
        } catch (e) {}
      },

      write: async (file, buffer, length, offset) => {
        if (length <= 0) return 0;
        try {
          const dir = await getDir();
          if (!dir) return -{{{ cDefs.EBADF }}};
          if (!(await ensureWritable(dir))) return -{{{ cDefs.EACCES }}};
          const path = UTF8ToString(__wasmfs_localdir_get_file_path(file));
          const fh = await resolve(dir, path, /*create=*/ true);
          if (offset === 0) failed.delete(path); // rewritten from scratch
          const stream = await openStream(fh, path);
          // Copy out of the wasm heap: the stream write is async and the heap
          // view may be detached/reused by then.
          const data = HEAPU8.slice(buffer, buffer + length);
          await stream.write({ type: 'write', position: offset, data });
          scheduleFlush(path);
          return length;
        } catch (e) {
          return errnoOf(e);
        }
      },

      getSize: async (file) => {
        try {
          const dir = await getDir();
          if (!dir) return 0;
          const path = UTF8ToString(__wasmfs_localdir_get_file_path(file));
          await flushStream(path); // fresh size
          const fh = await resolve(dir, path);
          return (await fh.getFile()).size;
        } catch (e) {
          if (e && e.name === 'NotFoundError') return -{{{ cDefs.ENOENT }}}; // deleted by another program, or not written yet
          return 0;
        }
      },

      setSize: async (file, size) => {
        try {
          const dir = await getDir();
          if (!dir) return -{{{ cDefs.EBADF }}};
          if (!(await ensureWritable(dir))) return -{{{ cDefs.EACCES }}};
          const path = UTF8ToString(__wasmfs_localdir_get_file_path(file));
          const fh = await resolve(dir, path, /*create=*/ true);
          if (size === 0) failed.delete(path); // rewritten from scratch
          const stream = await openStream(fh, path);
          await stream.truncate(size);
          scheduleFlush(path);
          return 0;
        } catch (e) {
          return -{{{ cDefs.EIO }}};
        }
      },

      read: async (file, buffer, length, offset) => {
        if (offset < 0 || length <= 0) return 0;
        try {
          const dir = await getDir();
          if (!dir) return -{{{ cDefs.EBADF }}};
          const path = UTF8ToString(__wasmfs_localdir_get_file_path(file));
          await flushStream(path); // see our own writes
          const fh = await resolve(dir, path);
          const f = await fh.getFile();
          if (offset >= f.size) return 0;
          const end = Math.min(offset + length, f.size);
          const bytes = new Uint8Array(await f.slice(offset, end).arrayBuffer());
          HEAPU8.set(bytes, buffer);
          return bytes.length;
        } catch (e) {
          return -{{{ cDefs.ENOENT }}};
        }
      },
    };
  },
});
