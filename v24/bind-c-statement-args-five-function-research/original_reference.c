/* Own synthetic harness. Future compile/link-GC only selected exact static
 * statement_args closure; no sqlite connection, handle dereference, dynamic
 * loading, arbitrary pointer input or unchecked buffer address. */
#ifndef PROVIDER_SOURCE
#error exact authorized provider source required
#endif
#include PROVIDER_SOURCE
static int digit(unsigned char c) {
 if(c>='0'&&c<='9')return c-'0';
 if(c>='a'&&c<='f')return c-'a'+10;
 return -1;
}
static int input_bytes(unsigned present,size_t n,const char*hex,uint8_t*buf) {
 if(present>1||n>4096)return 0;
 if(!present||n==0)return !strcmp(hex,"-");
 if(strlen(hex)!=2*n)return 0;
 for(size_t i=0;i<n;i++){int a=digit((unsigned char)hex[2*i]),b=digit((unsigned char)hex[2*i+1]);if(a<0||b<0)return 0;buf[i]=(uint8_t)(16*a+b);}
 return 1;
}
int main(void) {
 static uint8_t arena[16384],before[16384];
 uint8_t *sql=arena+64,*params=arena+4352,*sentinel=arena+8704,*dummy=arena+9000;
 int token1=1,token2=2;
 unsigned ap,rp,ek,rk,rdp,rh,hk,hp,sk,sp,pk,pp,k;
 unsigned long long n,rs,ss,ps;
 char sh[8193],ph[8193];
 while(1){
  int rc=scanf("%u %llu %u %u %u %u %llu %u %u %u %u %u %llu %8192s %u %u %llu %8192s %u",
    &ap,&n,&rp,&ek,&rk,&rdp,&rs,&rh,&hk,&hp,&sk,&sp,&ss,sh,&pk,&pp,&ps,ph,&k);
  if(rc==EOF)return feof(stdin)&&!ferror(stdin)?0:90;
  if(rc!=19||ap>1||rp>1||rdp>1||rh>1||hp>1||k>=11||ss>4096||ps>4096)return 91;
  memset(arena,0,sizeof arena);
  if(!input_bytes(sp,(size_t)ss,sh,sql)||!input_bytes(pp,(size_t)ps,ph,params))return 92;
  BindCArg a[3];BindCResult r;Params x;
  memset(a,0,sizeof a);memset(&r,0,sizeof r);memset(&x,0,sizeof x);
  a[0].kind=hk;a[0].handle=hp?&token1:NULL;
  a[1].kind=sk;a[1].data=sp?sql:NULL;a[1].size=(size_t)ss;
  a[2].kind=pk;a[2].data=pp?params:NULL;a[2].size=(size_t)ps;
  r.kind=rk;r.data=rdp?dummy:NULL;r.capacity=1;r.size=(size_t)rs;r.handle=rh?&token2:NULL;
  x.n=(99+k*3)%257;
  for(size_t i=0;i<32;i++){
    Cell*c=&x.values[i];c->tag=(uint8_t)(31+i+k);c->bits=UINT64_C(0xA1B2C3D4E5F60708)+i+257*k;
    c->bytes=(i+k)%3?sentinel+(i+k)%128:NULL;c->size=900+i+k;
  }
  unsigned char acopy[sizeof a],rcopy[sizeof r];memcpy(acopy,a,sizeof a);memcpy(rcopy,&r,sizeof r);memcpy(before,arena,sizeof arena);
  int status=statement_args(ap?a:NULL,(size_t)n,rp?&r:NULL,ek,&x);
  if(memcmp(before,arena,sizeof arena)||memcmp(acopy,a,sizeof a)||memcmp(rcopy,&r,sizeof r)||token1!=1||token2!=2)return 93;
  printf("%d %zu",status,x.n);
  for(size_t i=0;i<32;i++){
    Cell*c=&x.values[i];int region=-1;size_t offset=0;
    if(!c->bytes)region=0;
    else{
      if(pp)for(size_t j=0;j<=ps;j++)if(c->bytes==params+j){region=1;offset=j;break;}
      if(region<0)for(size_t j=0;j<128;j++)if(c->bytes==sentinel+j){region=2;offset=j;break;}
    }
    if(region<0)return 94;
    printf(" %u %llu %d %zu %zu",(unsigned)c->tag,(unsigned long long)c->bits,region,offset,c->size);
  }
  if(puts("")==EOF||fflush(stdout)==EOF||ferror(stdout))return 95;
 }
}
