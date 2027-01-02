#include "inventory.h"
long checkout(long stop,long delta){struct Bin s={{2L,4L,6L,8L,-1L,10L},3L};long subtotal=scan(&s,stop,delta);long result=quote(&s,subtotal);return result;}
