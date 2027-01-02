#include "billing.h"
long settlement(long amount,long units,long mode){long rate=mode==0L ? 19L : (units==0L ? 17L : unit_rate(amount,units));if(rate<0L){rate=0L;}if(rate>100L)return 100L;return rate;}
