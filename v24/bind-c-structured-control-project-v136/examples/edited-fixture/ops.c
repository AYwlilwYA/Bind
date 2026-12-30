#include "ops.h"
long adjust(long a,long b,long mode) {
  long x = a;
  switch (mode) {
    case 0L: x += b; break;
    case 1L: x -= b; break;
    case 2L: x *= b; break;
    case 3L: x /= b; break;
    case 4L: x %= 5L; break;
    case 5L: x++; break;
    default: --x;
  }
  return x;
}
long stock(long a,long b,long count) {
  long total = a;
  long i = 0L;
  while (i < count) {
    i++;
    if (i == 2L) continue;
    total += b;
    if (total > 100L) break;
  }
  return total;
}
