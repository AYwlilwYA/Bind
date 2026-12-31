"""Proposed source-only bounded detached C value protocol generator.
No raw address ABI, no JSON/graph authority, no execution.
"""
import emit_c_value as E
import typed_cfg as Q
RUNTIME=r'''
/* Detached one-case typed value transport. It is not Bind source. */
static bool cv_space(int c){return c==' '||c=='\n'||c=='\r'||c=='\t';}
static void cv_token(char *s, size_t cap){
  size_t n=0; int c;
  do{c=fgetc(stdin);}while(cv_space(c));
  if(c==EOF)bw_trap("E_C_PROTOCOL");
  do{
    if(n+1>=cap || c<33 || c>126)bw_trap("E_C_PROTOCOL");
    s[n++]=(char)c;c=fgetc(stdin);
  }while(c!=EOF&&!cv_space(c));
  s[n]='\0';
}
static void cv_expect(const char *wanted){
  char s[96];cv_token(s,sizeof(s));if(strcmp(s,wanted))bw_trap("E_C_PROTOCOL");
}
static uint64_t cv_unsigned(const char *s){
  uint64_t x=0;if(!*s)bw_trap("E_C_PROTOCOL");
  for(;*s;s++){
    if(*s<'0'||*s>'9')bw_trap("E_C_PROTOCOL");
    unsigned d=(unsigned)(*s-'0');
    if(x>(UINT64_MAX-d)/UINT64_C(10))bw_trap("E_C_PROTOCOL");
    x=x*UINT64_C(10)+d;
  }return x;
}
static uint64_t cv_bits(unsigned w,bool sign){
  char s[96];cv_token(s,sizeof(s));bool minus=s[0]=='-';
  if(minus&&!sign)bw_trap("E_C_PROTOCOL");
  uint64_t x=cv_unsigned(s+(minus?1:0));
  if(sign){
    uint64_t bound=UINT64_C(1)<<(w-1);
    if(x>bound||(!minus&&x==bound))bw_trap("E_C_PROTOCOL");
  }else if(x>bw_mask(w))bw_trap("E_C_PROTOCOL");
  return (minus?UINT64_C(0)-x:x)&bw_mask(w);
}
static bool cv_bool(void){
  char s[96];cv_token(s,sizeof(s));
  if(!strcmp(s,"0"))return false;
  if(!strcmp(s,"1"))return true;
  bw_trap("E_C_PROTOCOL");
}
static size_t cv_length(size_t capacity){
  char s[96];cv_token(s,sizeof(s));uint64_t n=cv_unsigned(s);
  if(n>capacity)bw_trap("E_C_TARGET_CAPACITY");
  return (size_t)n;
}
static void cv_eof(void){
  int c;do{c=fgetc(stdin);}while(cv_space(c));
  if(c!=EOF||ferror(stdin))bw_trap("E_C_PROTOCOL");
}
'''
def emit(ir):
 sigs,pfs,edges=Q.inspect_ir(ir);E.prepare_private_scalar_lists(ir,sigs,pfs);entry=ir['entry'];params,ret=sigs[entry]
 ordered=E.ordered_types(E.types_used(sigs,pfs))
 needed=set()
 def take(t):
  Q.need(t!=Q.TEXT,'protocol text values outside narrow target')
  if t in needed:return
  needed.add(t)
  if t[0]=='record':
   for _,v in t[1]:take(v)
  elif t[0]=='list':take(t[1])
 for _,t in params:take(t)
 take(ret)
 code=[RUNTIME]
 for t in ordered:
  if t not in needed:continue
  ct=E.ctype(t);r=E.io_name(t,True);w=E.io_name(t,False)
  if Q.isint(t):
   code.append(f'static {ct} {r}(void) {{ return bindw_{E.intid(t)}_const(cv_bits({t[1]}, {"true"if t[2]else"false"})); }}')
   fmt='PRId64'if t[2]else'PRIu64';cast='int64_t'if t[2]else'uint64_t'
   code.append(f'static void {w}({ct} v) {{ printf(" %" {fmt}, ({cast})v); }}')
  elif t==Q.BOOL:
   code.append(f'static bool {r}(void) {{ return cv_bool(); }}')
   code.append(f'static void {w}(bool v) {{ printf(" %u", v?1u:0u); }}')
  elif t[0]=='list':
   code.append(f'static {ct} {r}(void) {{ {ct} v={{0}}; v.n=cv_length({E.CAPS[t]}); for(size_t i=0;i<v.n;i++)v.item[i]={E.io_name(t[1],True)}(); return v; }}')
   code.append(f'static void {w}({ct} v) {{ printf(" %zu", v.n); for(size_t i=0;i<v.n;i++){E.io_name(t[1],False)}(v.item[i]); }}')
  elif t[0]=='record':
   fields=['v.'+E.fieldid(k)+'='+E.io_name(v,True)+'();'for k,v in t[1]]
   code.append(f'static {ct} {r}(void) {{ {ct} v={{0}};'+' '.join(fields)+' return v; }')
   code.append(f'static void {w}({ct} v) {{ '+' '.join(E.io_name(v,False)+'(v.'+E.fieldid(k)+');'for k,v in t[1])+' }')
  else:raise ValueError('unsupported protocol descriptor')
 code.append('int main(void) { cv_expect("BIND-C-VALUE-1");')
 args=[]
 for i,(k,t)in enumerate(params):
  n='input_'+str(i);args.append(n);code.append(f'  {E.ctype(t)} {n} = {E.io_name(t,True)}();')
 code.append('  cv_eof();')
 code.append(f'  {E.ctype(ret)} result = {E.fnname(ir["functions"][entry])}('+', '.join(args)+');')
 # No stdout before full checked graph returns; ordinary status==0 is
 # successful language value with its complete state, not a trap.
 code.append('  fputs("BIND-C-VALUE-1", stdout); '+E.io_name(ret,False)+'(result); fputc(\'\\n\',stdout);')
 code.append('  return (fflush(stdout)==EOF || ferror(stdout))?71:0; }')
 return '\n'.join(code)+'\n'
