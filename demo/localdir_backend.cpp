// Local-directory wasmfs backend for the demo.
//
// A real, lazy (no-copy) mount of a folder the user picks on their machine via
// the File System Access API (showDirectoryPicker). Modeled directly on
// emscripten's fetch backend (system/lib/wasmfs/backends/fetch_backend.cpp):
// the directory tree lives in Wasm memory (MemoryDirectory) but each file's
// *contents* are read on demand by async JS hooks that run on a proxy worker
// (ProxiedAsyncJSBackend). The JS side (localdir_lib.js) reads bytes straight
// from the picked FileSystemDirectoryHandle — nothing is copied up front.
//
// Each file stores its path relative to the mount root; the JS read/getSize
// hooks fetch that path via _wasmfs_localdir_get_file_path and navigate the
// directory handle to the file. Writes, truncation, rename and unlink go to the
// real folder too (G1: Blender saves to `x.blend@` then renames it over `x.blend`;
// a rename only in the in-memory tree left the folder with `x.blend@` and no
// `x.blend`).
//
// The tree built at mount time is only a start: other programs (desktop Blender, Drive sync) add and delete files in the
// folder meanwhile. A name the tree does not know is looked up on disk, listing a directory reads it again, a deleted file
// is ENOENT (G13.3: otherwise Save As overwrites a file Blender never heard of, without a warning and without .blend1).

#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <emscripten/emscripten.h>
#include <emscripten/wasmfs.h>
#include <fcntl.h>
#include <set>
#include <string>
#include <sys/stat.h>
#include <unistd.h>

#include "backend.h"
#include "memory_backend.h"
#include "proxied_async_js_impl_backend.h"
#include "support.h"
#include "wasmfs.h"

extern "C" {
// Implemented in localdir_lib.js (see _wasmfs_create_localdir_backend_js).
void _wasmfs_create_localdir_backend_js(wasmfs::backend_t);
// Async hooks on the backend's proxy worker; each writes 0 or -errno to *err.
void _wasmfs_localdir_set_size(em_proxying_ctx* ctx, void* backend, void* file, off_t size, int* err);
void _wasmfs_localdir_commit(em_proxying_ctx* ctx, void* backend, void* file, int* err);
void _wasmfs_localdir_move(em_proxying_ctx* ctx, void* backend, const char* from, const char* to, int* err);
void _wasmfs_localdir_remove(em_proxying_ctx* ctx, void* backend, const char* path, int* err);
// What is `path` on disk: 0 = nothing, 1 = file, 2 = directory.
void _wasmfs_localdir_kind(em_proxying_ctx* ctx, void* backend, const char* path, int* kind);
// Entries of a directory on disk, "F<name>\n" / "D<name>\n", malloc'ed; null = could not be read.
void _wasmfs_localdir_list(em_proxying_ctx* ctx, void* backend, const char* path, char** list);
}

namespace wasmfs {

// Set on the mount thread while it builds the tree from the page's listing: the nodes are on disk, no need to look.
static thread_local bool t_from_disk = false;

class LocalDirFile : public ProxiedAsyncJSImplFile {
  std::string filePath;
  emscripten::ProxyWorker& proxy;

  bool written = false; // since the last close()
  bool onDisk = t_from_disk; // false = created here, nothing written yet

  // close() commits the pending stream, so a full disk / revoked permission is reported to the writer (G10 #5).
  int close() override {
    if (!written) {
      return 0;
    }
    written = false;
    int err = 0;
    proxy([&](auto ctx) {
      _wasmfs_localdir_commit(ctx.ctx, getBackend(), static_cast<ProxiedAsyncJSImplFile*>(this), &err);
    });
    return err;
  }

  ssize_t write(const uint8_t* buf, size_t len, off_t offset) override {
    ssize_t result;
    written = true;
    proxy([&](auto ctx) {
      _wasmfs_jsimpl_async_write(ctx.ctx,
                                 js_index_t(getBackend()),
                                 js_index_t(static_cast<ProxiedAsyncJSImplFile*>(this)),
                                 buf,
                                 len,
                                 offset,
                                 &result);
    });
    onDisk = onDisk || result >= 0;
    return result;
  }

  off_t getSize() override {
    off_t size = 0;
    proxy([&](auto ctx) {
      _wasmfs_jsimpl_async_get_size(
        ctx.ctx, js_index_t(getBackend()), js_index_t(static_cast<ProxiedAsyncJSImplFile*>(this)), &size);
    });
    return size == -ENOENT && !onDisk ? 0 : size;
  }

  // ProxiedAsyncJSImplFile traps here; open(O_TRUNC) of an existing file needs it.
  int setSize(off_t size) override {
    int err = 0;
    written = true;
    proxy([&](auto ctx) {
      _wasmfs_localdir_set_size(ctx.ctx, getBackend(), static_cast<ProxiedAsyncJSImplFile*>(this), size, &err);
    });
    onDisk = onDisk || err == 0;
    return err;
  }

public:
  LocalDirFile(const std::string& path,
               mode_t mode,
               backend_t backend,
               emscripten::ProxyWorker& proxy)
    : ProxiedAsyncJSImplFile(mode, backend, proxy), filePath(path), proxy(proxy) {}

  const std::string& getPath() const { return filePath; }
  void setPath(const std::string& path) { filePath = path; }
  bool isOnDisk() const { return onDisk; }
};

class LocalDirDirectory : public MemoryDirectory {
  std::string dirPath;
  emscripten::ProxyWorker& proxy;
  const bool onDisk = t_from_disk; // false = mkdir() here; on disk once a file is written into it

  static bool isOnDisk(const std::shared_ptr<File>& file) {
    if (file->is<DataFile>()) {
      return std::static_pointer_cast<LocalDirFile>(file)->isOnDisk();
    }
    return !file->is<Directory>() || std::static_pointer_cast<LocalDirDirectory>(file)->onDisk;
  }

  std::shared_ptr<File> insertFromDisk(const std::string& name, bool isDir) {
    t_from_disk = true;
    std::shared_ptr<File> child;
    if (isDir) {
      child = insertDirectory(name, 0777);
    } else {
      child = insertDataFile(name, 0644);
    }
    t_from_disk = false;
    return child;
  }

  std::string getChildPath(const std::string& name) const {
    return dirPath + '/' + name;
  }

public:
  LocalDirDirectory(const std::string& path,
                    mode_t mode,
                    backend_t backend,
                    emscripten::ProxyWorker& proxy)
    : MemoryDirectory(mode, backend), dirPath(path), proxy(proxy) {}

  std::shared_ptr<DataFile> insertDataFile(const std::string& name,
                                           mode_t mode) override {
    auto child =
      std::make_shared<LocalDirFile>(getChildPath(name), mode, getBackend(), proxy);
    insertChild(name, child);
    return child;
  }

  std::shared_ptr<Directory> insertDirectory(const std::string& name,
                                             mode_t mode) override {
    auto child = std::make_shared<LocalDirDirectory>(
      getChildPath(name), mode, getBackend(), proxy);
    insertChild(name, child);
    return child;
  }

  // Asked only for names the directory cache does not know.
  std::shared_ptr<File> getChild(const std::string& name) override {
    auto child = MemoryDirectory::getChild(name);
    if (child || t_from_disk) {
      return child;
    }
    const std::string path = getChildPath(name);
    int kind = 0;
    proxy([&](auto ctx) { _wasmfs_localdir_kind(ctx.ctx, getBackend(), path.c_str(), &kind); });
    return kind ? insertFromDisk(name, kind == 2) : nullptr;
  }

  Directory::MaybeEntries getEntries() override {
    char* list = nullptr;
    proxy([&](auto ctx) { _wasmfs_localdir_list(ctx.ctx, getBackend(), dirPath.c_str(), &list); });
    if (!list) {
      return MemoryDirectory::getEntries();
    }
    std::set<std::string> disk;
    for (char *line = list, *end; (end = strchr(line, '\n')); line = end + 1) {
      const std::string name(line + 1, end);
      disk.insert(name);
      if (!MemoryDirectory::getChild(name)) {
        insertFromDisk(name, *line == 'D');
      }
    }
    free(list);
    // Not on disk (any more): hide it, unless it was created here and is not written yet.
    auto entries = MemoryDirectory::getEntries();
    std::vector<Directory::Entry> result;
    for (auto& entry : *entries) {
      if (disk.count(entry.name) || !isOnDisk(MemoryDirectory::getChild(entry.name))) {
        result.push_back(entry);
      }
    }
    return {result};
  }

  // rename(): move on disk first, then in the tree. Files only (the save path);
  // a directory rename would have to re-path every child.
  int insertMove(const std::string& name, std::shared_ptr<File> file) override {
    if (!file->is<DataFile>()) {
      return -EBUSY;
    }
    auto ldFile = std::static_pointer_cast<LocalDirFile>(file); // same backend (EXDEV checked)
    const std::string to = getChildPath(name);
    int err = 0;
    proxy([&](auto ctx) {
      _wasmfs_localdir_move(ctx.ctx, getBackend(), ldFile->getPath().c_str(), to.c_str(), &err);
    });
    if (err) {
      return err;
    }
    ldFile->setPath(to);
    // The base removes an existing `name` via removeChild(): that file was just
    // replaced on disk, so it must leave the tree only.
    treeOnly = true;
    err = MemoryDirectory::insertMove(name, file);
    treeOnly = false;
    return err;
  }

  // unlink()/rmdir() (wasmfs only rmdirs empty directories).
  int removeChild(const std::string& name) override {
    if (!treeOnly && getChild(name)) {
      const std::string path = getChildPath(name);
      int err = 0;
      proxy([&](auto ctx) {
        _wasmfs_localdir_remove(ctx.ctx, getBackend(), path.c_str(), &err);
      });
      if (err) {
        return err;
      }
    }
    return MemoryDirectory::removeChild(name);
  }

private:
  bool treeOnly = false;
};

class LocalDirBackend : public ProxiedAsyncJSBackend {
public:
  LocalDirBackend(std::function<void(backend_t)> setupOnThread)
    : ProxiedAsyncJSBackend(setupOnThread) {}

  std::shared_ptr<DataFile> createFile(mode_t mode) override {
    return std::make_shared<LocalDirFile>("", mode, this, proxy);
  }

  std::shared_ptr<Directory> createDirectory(mode_t mode) override {
    return std::make_shared<LocalDirDirectory>("", mode, this, proxy);
  }
};

extern "C" {

const char* _wasmfs_localdir_get_file_path(void* ptr) {
  auto* file = reinterpret_cast<LocalDirFile*>(ptr);
  return file ? file->getPath().data() : nullptr;
}

backend_t wasmfs_create_localdir_backend() {
  // ProxyWorker cannot be spawned from the main browser thread (see
  // thread_utils.h); wasmfs_mount_localdir runs us on a helper pthread.
  return wasmFS.addBackend(std::make_unique<LocalDirBackend>(
    [](backend_t backend) { _wasmfs_create_localdir_backend_js(backend); }));
}

} // extern "C"

} // namespace wasmfs

// ---------------------------------------------------------------------------
// Mount entry point, called via ccall from the page after the user picks a
// folder. `listing` is the enumerated tree (built in JS, no file contents
// read): one entry per line, "<D|F>\t<relative/path>". Directories and files
// are created as empty nodes; their contents load lazily on first read.
//
// The heavy lifting runs on a DETACHED helper pthread, and wasmfs_mount_localdir
// returns immediately. This is essential: ccall invokes us on the real main
// browser thread, and creating the backend spins up a proxy worker — which
// needs the main thread's event loop to stay free. Blocking here (join) would
// deadlock. The page polls wasmfs_localdir_mount_status() for completion.
// (creator.cc can join for OPFS only because it runs before the main loop.)
// ---------------------------------------------------------------------------

namespace {

// 0 = idle/in-progress, 1 = done, -1 = failed.
volatile int g_mount_status = 0;

// IndexedDB key of the directory handle for the mount being created. Each
// mount stores its handle under its own key (the mount point path) so that
// mounting a second folder does not repoint earlier backends' lazy "current"
// lookup at the wrong handle. Read by localdir_lib.js at backend-creation
// time via _wasmfs_localdir_get_pending_key (wasm memory is shared across
// threads/workers). Mounts are serialized by the page (one picker at a time).
char g_pending_key[512] = {0};

void mkdir_p(const std::string& path) {
  for (size_t i = 1; i < path.size(); i++) {
    if (path[i] == '/') {
      std::string sub = path.substr(0, i);
      mkdir(sub.c_str(), 0777); // EEXIST is fine.
    }
  }
  mkdir(path.c_str(), 0777);
}

struct MountArgs {
  std::string mountPoint;
  std::string listing;
};

void* mount_thread_fn(void* p) {
  auto* a = static_cast<MountArgs*>(p);
  int status = -1;

  wasmfs::backend_t backend = wasmfs::wasmfs_create_localdir_backend();
  // The internal wasmfs::backend_t and the public C backend_t are distinct
  // pointer types for the same object; bridge them for the public C API.
  if (backend != nullptr &&
      wasmfs_create_directory(
        a->mountPoint.c_str(), 0777, reinterpret_cast<::backend_t>(backend)) == 0) {
    const std::string& root = a->mountPoint;
    wasmfs::t_from_disk = true;
    size_t pos = 0;
    while (pos < a->listing.size()) {
      size_t nl = a->listing.find('\n', pos);
      std::string line = a->listing.substr(pos, nl == std::string::npos ? std::string::npos : nl - pos);
      pos = nl == std::string::npos ? a->listing.size() : nl + 1;
      if (line.size() < 3 || line[1] != '\t') {
        continue;
      }
      char kind = line[0];
      std::string full = root + "/" + line.substr(2);
      if (kind == 'D') {
        mkdir_p(full);
      } else if (kind == 'F') {
        size_t slash = full.find_last_of('/');
        if (slash != std::string::npos) {
          mkdir_p(full.substr(0, slash));
        }
        // O_CREAT without O_TRUNC: create the node without touching contents.
        // 0644 (not 0444): the mount is read-only until a write promotes it
        // (localdir_lib.js requests 'readwrite' FS-Access permission on first
        // write); the FS layer must permit write-opens for that path to run.
        int fd = open(full.c_str(), O_CREAT | O_WRONLY, 0644);
        if (fd >= 0) {
          close(fd);
        }
      }
    }
    wasmfs::t_from_disk = false;
    status = 1;
  }

  delete a;
  g_mount_status = status;
  return nullptr;
}

} // namespace

extern "C" {

// Called by localdir_lib.js (on the backend's proxy worker) to learn which
// IndexedDB key holds this mount's directory handle.
EMSCRIPTEN_KEEPALIVE const char* _wasmfs_localdir_get_pending_key() {
  return g_pending_key;
}

EMSCRIPTEN_KEEPALIVE int wasmfs_mount_localdir(const char* mountPoint,
                                               const char* listing) {
  g_mount_status = 0;
  snprintf(g_pending_key, sizeof(g_pending_key), "%s", mountPoint ? mountPoint : "current");
  auto* args = new MountArgs{mountPoint ? mountPoint : "", listing ? listing : ""};
  pthread_t th;
  if (pthread_create(&th, nullptr, mount_thread_fn, args) != 0) {
    delete args;
    g_mount_status = -1;
    return -1;
  }
  pthread_detach(th);
  return 0; // spawned; poll wasmfs_localdir_mount_status() for completion
}

EMSCRIPTEN_KEEPALIVE int wasmfs_localdir_mount_status() {
  return g_mount_status;
}

} // extern "C"
