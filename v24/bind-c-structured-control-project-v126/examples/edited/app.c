#include "ops.h"
long checkout(long start, long limit, long mode, long gate) {
  long total = 0L;
  switch (mode) {
    case 0L: return step_after(start, limit, gate);
    case 1L: return first_body(start, limit);
    case 2L: return early(start, limit, gate);
    case 3L: return nested(start, limit, gate);
    case 4L: {
      long cursor = start;
      do {
        total = total + 1L;
        cursor = cursor + 1L;
        if (cursor < 0L) continue;
        if (cursor >= limit) break;
      } while (cursor < limit);
      break;
    }
    default: return -1L;
  }
  return total;
}
