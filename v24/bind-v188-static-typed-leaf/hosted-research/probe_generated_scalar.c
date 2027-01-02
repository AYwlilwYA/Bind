/* Own test-only caller: includes the actual derived C translation unit without
   copying any body. Rename its unrelated CLI entry solely for this harness. */
#define main generated_cli_main
#include "program.c"
#undef main
int main(int argc,char **argv) {
    if(argc!=2)return 2;
    char *end=0;
    unsigned long b=strtoul(argv[1],&end,10);
    if(!end||*end||b>255)return 3;
    unsigned v=bm_hex_nibble((char)(unsigned char)b);
    printf("%u\n",v);
    return 0;
}
