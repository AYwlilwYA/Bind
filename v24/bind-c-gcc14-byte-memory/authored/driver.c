#include <stdio.h>
unsigned long run(unsigned long,unsigned long,unsigned long);
int main(void){unsigned long m,v,o;while(scanf("%lu %lu %lu",&m,&v,&o)==3)printf("%lu\n",run(m,v,o));return 0;}
