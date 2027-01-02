#include "inventory.h"
long quote(const struct Bin *s,long subtotal){return subtotal+s->matched+s->debt+s->rows[0]+s->rows[3]+s->rows[4];}
