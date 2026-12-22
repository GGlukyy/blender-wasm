// Small libc gaps of the release link (-sASSERTIONS=0, G2): emscripten's release dlmalloc has no
// malloc_stats(), which Blender's MEM_printmemlist_stats() calls (wm.memory_statistics, --debug-memory).
// Weak, so the debug system libs (ASSERT=1 link) keep their own.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <gmp.h>
#include <malloc.h>

extern "C" __attribute__((weak)) void malloc_stats(void)
{
  const struct mallinfo mi = mallinfo();
  fprintf(stderr, "malloc_stats: arena %zu B, in use %zu B, free %zu B\n",
          size_t(mi.arena), size_t(mi.uordblks), size_t(mi.fordblks));
}

/* P2: exact boolean = millions of tiny GMP limb arrays; dlmalloc has one global lock, so more threads made it slower.
 * Per-thread free lists for blocks <= 512 B (at most GMP_CACHE_MAX per size), everything else goes to malloc.
 * (-sMALLOC=mimalloc is faster still, but takes +0.5 GB on a 2M-face edit; desktop Windows swaps GMP's allocator too, creator.cc.) */

namespace {
constexpr size_t GMP_CLASSES = 32, GMP_CACHE_MAX = 512;
struct GmpCache {
  struct Node { Node *next; };
  Node *head[GMP_CLASSES] = {};
  uint32_t count[GMP_CLASSES] = {};
  ~GmpCache()
  {
    for (size_t c = 0; c < GMP_CLASSES; c++) {
      while (Node *n = head[c]) {
        head[c] = n->next;
        free(n);
      }
      count[c] = GMP_CACHE_MAX; /* frees after the thread's destructors go straight to free() */
    }
  }
};
thread_local GmpCache gmp_cache;

size_t gmp_class(size_t size)
{
  return size ? (size - 1) / 16 : 0;
}

void *gmp_alloc(size_t size)
{
  const size_t c = gmp_class(size);
  void *p;
  if (c < GMP_CLASSES) {
    GmpCache &cache = gmp_cache;
    if (GmpCache::Node *n = cache.head[c]) {
      cache.head[c] = n->next;
      cache.count[c]--;
      return n;
    }
    p = malloc((c + 1) * 16);
  }
  else {
    p = malloc(size);
  }
  if (!p) {
    abort(); /* like GMP's default allocator */
  }
  return p;
}

void gmp_free(void *p, size_t size)
{
  const size_t c = gmp_class(size);
  if (c < GMP_CLASSES) {
    GmpCache &cache = gmp_cache;
    if (cache.count[c] < GMP_CACHE_MAX) {
      GmpCache::Node *n = static_cast<GmpCache::Node *>(p);
      n->next = cache.head[c];
      cache.head[c] = n;
      cache.count[c]++;
      return;
    }
  }
  free(p);
}

void *gmp_realloc(void *p, size_t old_size, size_t new_size)
{
  const size_t c_old = gmp_class(old_size), c_new = gmp_class(new_size);
  if (c_old < GMP_CLASSES && c_old == c_new) {
    return p;
  }
  void *q = gmp_alloc(new_size);
  memcpy(q, p, old_size < new_size ? old_size : new_size);
  gmp_free(p, old_size);
  return q;
}

/* First constructor: a block allocated before this would have GMP's exact size, not the class size. */
__attribute__((constructor(101))) void gmp_cache_init()
{
  mp_set_memory_functions(gmp_alloc, gmp_realloc, gmp_free);
}
}  // namespace
