// Small libc gaps of the release link (-sASSERTIONS=0, G2): emscripten's release dlmalloc has no
// malloc_stats(), which Blender's MEM_printmemlist_stats() calls (wm.memory_statistics, --debug-memory).
// Weak, so the debug system libs (ASSERT=1 link) keep their own.
#include <cstdio>
#include <malloc.h>

extern "C" __attribute__((weak)) void malloc_stats(void)
{
  const struct mallinfo mi = mallinfo();
  fprintf(stderr, "malloc_stats: arena %zu B, in use %zu B, free %zu B\n",
          size_t(mi.arena), size_t(mi.uordblks), size_t(mi.fordblks));
}
