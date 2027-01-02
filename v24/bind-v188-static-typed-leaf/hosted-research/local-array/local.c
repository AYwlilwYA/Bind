typedef unsigned char u8;
unsigned long run(unsigned long flag,unsigned long x,unsigned long idx) {
    u8 a[2];
    a[0]=(u8)x;
    if(flag) a[1]=(u8)(x+1);
    u8 *p=a+idx;
    return (unsigned long)*p;
}
