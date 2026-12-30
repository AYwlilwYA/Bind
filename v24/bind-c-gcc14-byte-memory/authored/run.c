#include "memory.h"
unsigned long run(unsigned long mode,unsigned long value,unsigned long offset){
    u8 a[2],b[2];
    a[0]=3;
    b[0]=17;
    if(mode&2) return read_byte(b+offset);
    if(mode&1) return write_read(a,a,(u8)value);
    return write_read(a,b,(u8)value);
}
