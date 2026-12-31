#include "scalars.h"
#include <stdbool.h>
size_t own_compact_ascii_line(uint8_t *data, size_t n) {
    size_t w=0;
    bool pending=false;
    for(size_t r=0;r<n;++r){
        uint8_t c=data[r];
        if(c==UINT8_C(32)||c==UINT8_C(9)){
            if(w)pending=true;
            continue;
        }
        if(pending)data[w++]=UINT8_C(32);
        data[w++]=c;
        pending=false;
    }
    return w;
}
