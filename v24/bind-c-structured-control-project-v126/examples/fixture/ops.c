#include "ops.h"
long step_after(long value, long limit, long gate) {
  long total = 0L;
  long cursor = value;
  do {
    cursor = cursor + 1L;
    if (cursor < 0L) continue;
    if (cursor >= limit) break;
    total = total + 2L;
  } while ((cursor < limit) && ((10L / gate) > cursor));
  return total;
}
long first_body(long value, long limit) {
  long total = 0L;
  long cursor = value;
  do {
    total = total + 1L;
    cursor = cursor + 1L;
  } while (cursor < limit);
  return total;
}
long early(long value, long limit, long gate) {
  long cursor = value;
  do {
    if (cursor >= limit) return cursor;
    cursor = cursor + 1L;
  } while ((10L / gate) > cursor);
  return cursor;
}
long nested(long value, long limit, long gate) {
  long cursor = value;
  long total = 0L;
  long inner = 0L;
  do {
    inner = 0L;
    do {
      inner = inner + 1L;
      if (inner == 1L) continue;
      if (inner >= limit) break;
      total = total + 3L;
    } while (inner < 4L);
    cursor = cursor + 1L;
    if (cursor >= limit) break;
    if (cursor < 0L) continue;
    total = total + 1L;
  } while ((cursor < limit) && ((10L / gate) > cursor));
  return total;
}
