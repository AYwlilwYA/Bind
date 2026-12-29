#include "order.hpp"
namespace inventory {
long price(long units,long rate) {
  return units*rate;
}
long sum_batch(long a,long b,long c,long rate,long limit) {
  const long values[4]={price(a,rate),price(b,rate),price(c,rate),2L};
  long total=0L;
  for(const long item:values) {
    if(item<limit) {
      total=total+item;
    } else {
      total=total+1L;
    }
  }
  return total;
}
}
