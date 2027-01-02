#include "billing.h"
long settlement(long amount,long units,long mode){if(mode==0L)return units==0L ? 17L : unit_rate(amount,units);if(mode<0L){if(units==0L)return amount<0L ? 31L : 41L;return amount<0L ? 53L : cap_rate(unit_rate(amount,units),100L);}return amount>=0L ? cap_rate(unit_rate(amount,units),100L) : 7L;}
