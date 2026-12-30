/* Own test-only input/output transport for the selected static function.
 * No importer input, no old graph/map. Valid values bounded by C representation. */
#include "program.c"
#include <ctype.h>
static void token(char *out,size_t cap) {
  size_t n=0;int ch;
  do{ch=fgetc(stdin);}while(ch!=EOF&&isspace((unsigned char)ch));
  if(ch==EOF)bw_trap("E_C_PROTOCOL");
  do{
    if(n+1>=cap||ch<33||ch>126)bw_trap("E_C_PROTOCOL");
    out[n++]=(char)ch;ch=fgetc(stdin);
  }while(ch!=EOF&&!isspace((unsigned char)ch));
  out[n]='\0';
}
static uint64_t uval(void) {
  char s[64];token(s,sizeof(s));if(s[0]<'0'||s[0]>'9')bw_trap("E_C_PROTOCOL");
  errno=0;char *end;uintmax_t v=strtoumax(s,&end,10);
  if(errno||*end||v>UINT64_MAX)bw_trap("E_C_PROTOCOL");
  return (uint64_t)v;
}
static int64_t ival(void) {
  char s[64];token(s,sizeof(s));errno=0;char *end;intmax_t v=strtoimax(s,&end,10);
  if(errno||*end||v<INT64_MIN||v>INT64_MAX)bw_trap("E_C_PROTOCOL");
  return (int64_t)v;
}
static uint8_t byte(void){uint64_t v=uval();if(v>UINT8_MAX)bw_trap("E_C_PROTOCOL");return (uint8_t)v;}
int main(void) {
  char magic[64];token(magic,sizeof(magic));if(strcmp(magic,"OWN-AGGREGATE-CALL-1"))bw_trap("E_C_PROTOCOL");
  uint8_t amount1=byte();int64_t count1=ival();uint8_t amount2=byte();int64_t count2=ival();
  tv_bbb74678264ca9315869214f in={0};
  uint64_t n=uval();if(n>16385)bw_trap("E_C_TARGET_CAPACITY");in.n=(size_t)n;
  for(size_t i=0;i<in.n;i++)in.item[i]=byte();
  int ch;do{ch=fgetc(stdin);}while(ch!=EOF&&isspace((unsigned char)ch));
  if(ch!=EOF||ferror(stdin))bw_trap("E_C_PROTOCOL");
  tv_dc5d64b13d1c44bb6bdc897d out=bind_value_7075f9ba9866dc6b81d7eb85(amount1,amount2,in,count1,count2);
  if(out.f_277089d91c0bdf4f2e6862ba.n>16385)bw_trap("E_C_TARGET_CAPACITY");
  printf("OWN-AGGREGATE-CALL-1 %" PRId64 " %zu",out.f_58190ffabf981aa3956f64e7,out.f_277089d91c0bdf4f2e6862ba.n);
  for(size_t i=0;i<out.f_277089d91c0bdf4f2e6862ba.n;i++)printf(" %u",(unsigned)out.f_277089d91c0bdf4f2e6862ba.item[i]);
  putchar('\n');
  return (fflush(stdout)==EOF||ferror(stdout))?71:0;
}
