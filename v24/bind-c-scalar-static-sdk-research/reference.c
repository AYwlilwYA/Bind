#include "scalars.h"
#include <stdint.h>
void own_reference(int64_t left,int64_t right,uint8_t choose,int64_t* selected,uint8_t* less) {
    *selected=own_select_value(left,choose!=0,right);
    *less=own_signed_lt(*selected,right)?1:0;
}
