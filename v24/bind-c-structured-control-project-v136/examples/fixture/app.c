#include "ops.h"
long checkout(long a,long b,long mode,long count) {
  long total = 0L;
  if (mode < 7L) {
    total = adjust(a,b,mode);
  } else {
    total = stock(a,b,count);
  }
  return total;
}
