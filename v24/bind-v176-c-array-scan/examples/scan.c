#include "inventory.h"
long scan(struct Bin *s,long stop,long delta){long i=0L;long total=0L;for(i=0L;i<8L;++i){if(i>=stop){break;}if(s->rows[i]<0L){break;}if(s->rows[i]==8L){break;}s->rows[i]=s->rows[i]+delta;total=total+s->rows[i];}s->matched=i;return total;}
