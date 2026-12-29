#include "order.hpp"
namespace inventory {
long count_flags(bool active,long units,long returns) {
  const bool flags[3]={active,0L<units,returns<0L};
  long count=0L;
  for(const bool flag:flags) {
    if(flag) {
      count=count+1L;
    }
  }
  return count;
}
long total(long mode,long a,long b,long c,long rate,long limit,bool active) {
  if(mode==0L) {
    return sum_batch(a,b,c,rate,limit);
  }
  if(mode==1L) {
    return count_flags(active,a,c);
  }
  const long values[3]={a,b,c};
  long accumulated=0L;
  for(const long value:values) {
    const long pair[2]={value,1L};
    for(const long item:pair) {
      accumulated=accumulated+item;
    }
  }
  return accumulated;
}
}
