#include "inventory.hpp"
namespace inventory {
long saleValue(Batch batch, long limit) {
  long sum = batch.adjustment;
  for (const long item : batch.values) {
    if (item < limit) { sum = sum + item; } else { sum = sum + 1L; }
  }
  return sum;
}
long returnValue(Returns batch, long limit) {
  long sum = batch.adjustment;
  for (const long item : batch.values) {
    if (item < limit) { sum = sum + item; } else { sum = sum + 2L; }
  }
  return sum;
}
}
