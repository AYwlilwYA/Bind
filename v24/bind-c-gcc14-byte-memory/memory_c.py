"""Derived GNU C11 execution target for independently checked bounded byte-memory graph.
No source C replay, no GCC dump at inverse, no host ABI pointers in ordinary graph.
"""
import pathlib,sys,hashlib,json,subprocess,tempfile,os,re
from memory_ssa import *
SCALARS={'i8':'int8_t','u8':'uint8_t','i32':'int32_t','u32':'uint32_t','i64':'int64_t','u64':'uint64_t','bool':'bool','unit':'bm_unit'};NUM=set(SCALARS)-{'bool','unit'}
def name(pre,s):return pre+sha(str(s).encode())[:24]
def norm(d):
 if isinstance(d,str):need(d in SCALARS,'unsupported C memory target scalar '+d);return d
 need(isinstance(d,dict),'unknown memory type descriptor')
 if set(d)=={'kind','bits','signed'} and d['kind']=='int' and type(d['signed'])is bool:
  k=('i'if d['signed']else'u')+str(d['bits']);need(k in NUM,'unsupported C integer width');return k
 if set(d)=={'list'}:return ('list',norm(d['list']))
 if set(d)=={'record'}:
  need(isinstance(d['record'],dict)and d['record'],'closed record fields required');return ('record',tuple((k,norm(v))for k,v in sorted(d['record'].items())))
 raise Refuse('unsupported actual graph type in C byte memory target '+str(d))
K_PTR=norm(PTR);K_R=norm(REGION);K_M=norm(MEM);LISTCAP={('list','u8'):MAX_REGION,('list','bool'):MAX_REGION,K_M:MAX_REGIONS}
def allowed(k):
 if isinstance(k,str):return k in SCALARS
 if k in (K_PTR,K_R,K_M)or k in LISTCAP:return True
 return k[0]=='record'and len(k[1])==2 and dict(k[1]).get('memory')==K_M and dict(k[1]).get('value')in SCALARS
class Gen:
 def __init__(self,g):
  need(set(g)=={'schema','entry','defs'}and g['schema']==1 and g['entry']in g['defs'],'exact checked scalar/memory projection');self.g=g;self.types={};self.typeorder=[];self.sigs={};self.fns={};self.edges={};self.mapping={};self.current=None
  for k,d in sorted(g['defs'].items()):
   need(set(d)=={'params','returns','body'},'no hidden function constraint/effect fields');self.sigs[k]=({p:self.register(norm(t))for p,t in sorted(d['params'].items())},self.register(norm(d['returns'])));self.fns[k]=name('bm_fn_',k);self.edges[k]=set()
  need(len(set(self.fns.values()))==len(self.fns),'C function symbol collision')
 def register(self,k):
  need(allowed(k),'unadmitted aggregate in bounded byte memory C target '+str(k))
  if isinstance(k,str):return k
  if k in self.types:return k
  if k[0]=='list':self.register(k[1])
  else:
   for _,v in k[1]:self.register(v)
  self.types[k]=name('bm_t_',repr(k));need(len(set(self.types.values()))==len(self.types),'C type name collision');self.typeorder.append(k);return k
 def ctype(self,k):return SCALARS[k]if isinstance(k,str)else self.types[self.register(k)]
 def field(self,k):return name('f_',k)
 def bn(self,k):return name('bl_',k)
 def fresh(self,k,out,expr):
  self.register(k);self.count+=1;n='bt_'+str(self.count);out.append(self.ctype(k)+' '+n+' = '+expr+';');return n,k
 def fields(self,x,ks):need(set(x)==set(ks),'unsupported ordinary op fields '+str(x)[:200])
 def expr(self,x,out):
  op=x['op']
  if op=='ref':self.fields(x,('op','id'));need(x['id']in self.locals,'unknown C local');return self.bn(x['id']),self.locals[x['id']]
  if op=='const':
   self.fields(x,('op','value'));v=x['value'];
   if v is None:return self.fresh('unit',out,'(bm_unit){0}')
   if type(v)is bool:return self.fresh('bool',out,'true'if v else'false')
   need(type(v)is int and -(1<<63)<=v<(1<<63),'legacy i64 const only');return self.fresh('i64',out,f'bindw_i64_const(UINT64_C(0x{v%(1<<64):016x}))')
  if op=='const_int':
   self.fields(x,('op','type','bits_hex'));k=norm(x['type']);h=x['bits_hex'];need(k in NUM and re.fullmatch('[0-9a-f]{'+str(int(k[1:])//4)+'}',h),'exact fixed bit constant');return self.fresh(k,out,f'bindw_{k}_const(UINT64_C(0x{h}))')
  if op=='cast_int':
   self.fields(x,('op','to','mode','value'));a,k=self.expr(x['value'],out);t=norm(x['to']);need(k in NUM and t in NUM and x['mode']in('checked','wrap'),'actual scalar cast');return self.fresh(t,out,f'bindw_{k}_to_{t}_{x["mode"]}({a})')
  if op=='list':
   self.fields(x,('op','items'));a=[self.expr(vv,out)for vv in x['items']];need(a and all(t==a[0][1]for _,t in a),'homogeneous nonempty bounded list');k=('list',a[0][1]);need(k in LISTCAP and len(a)<=LISTCAP[k],'bounded actual byte memory list');return self.fresh(k,out,'('+self.ctype(k)+'){.len='+str(len(a))+',.data={'+', '.join(n for n,t in a)+'}}')
  if op=='record':
   self.fields(x,('op','fields'));a=[(k,*self.expr(vv,out))for k,vv in sorted(x['fields'].items())];k=('record',tuple((f,t)for f,n,t in a));return self.fresh(k,out,'('+self.ctype(k)+'){'+', '.join('.'+self.field(f)+'='+n for f,n,t in a)+'}')
  if op=='call':
   self.fields(x,('op','target','args'));d=x['target'];need(d in self.sigs,'exact direct function target');self.edges[self.current].add(d);ps,t=self.sigs[d];vals={}
   for e in x['args']:
    self.fields(e,('port','value'));p=e['port'];need(p in ps and p not in vals,'unknown/duplicate actual call port');a,k=self.expr(e['value'],out);need(k==ps[p],'actual call argument type differs');vals[p]=a
   need(set(vals)==set(ps),'missing actual call port');return self.fresh(t,out,self.fns[d]+'('+', '.join(vals[k]for k in ps)+')')
  if op=='prim':
   self.fields(x,('op','name','args'));n=x['name'];xs=x['args']
   if n in('and','or'):
    need(len(xs)==2,'logical arity');a,t=self.expr(xs[0],out);need(t=='bool','Boolean lhs required');dest,_=self.fresh('bool',out,a);r=[];b,t=self.expr(xs[1],r);need(t=='bool','Boolean rhs required');out.append('if ('+('!'if n=='or'else'')+dest+') {');out.extend('    '+z for z in r);out.append('    '+dest+' = '+b+';');out.append('}');return dest,'bool'
   if n in('get','put','len'):
    need(len(xs)==(1 if n=='len'else 2 if n=='get'else 3),'aggregate arity');a,k=self.expr(xs[0],out);need(not isinstance(k,str),'aggregate required')
    if n=='len':need(k[0]=='list','length of list');return self.fresh('i64',out,a+'.len')
    if k[0]=='record':
     need(n=='get'and xs[1].get('op')=='const'and isinstance(xs[1].get('value'),str),'exact record field required');f=xs[1]['value'];t=dict(k[1]).get(f);need(t is not None,'unknown record selector');return self.fresh(t,out,a+'.'+self.field(f))
    need(k in LISTCAP,'unadmitted array value');i,t=self.expr(xs[1],out);need(t=='i64','exact list index type');
    if n=='get':out.append(f'if ({i}<0 || {i}>={a}.len) bw_trap("E_BOUNDS");');return self.fresh(k[1],out,a+'.data['+i+']')
    z,t=self.expr(xs[2],out);need(t==k[1],'exact list write type');out.append(f'if ({i}<0 || {i}>={a}.len) bw_trap("E_BOUNDS");');q,_=self.fresh(k,out,a);out.append(q+'.data['+i+'] = '+z+';');return q,k
   a=[self.expr(vv,out)for vv in xs];ns=[v for v,t in a];ts=[t for v,t in a];
   if n in('add','sub','mul','div','mod'):need(ts==['i64','i64'],'ordinary i64 math');return self.fresh('i64',out,f'bindw_i64_{n}_checked('+', '.join(ns)+')')
   if n in('eq','ne','lt','le','gt','ge'):need(len(ts)==2 and ts[0]==ts[1] and (ts[0]=='i64'or ts[0]=='bool'and n in('eq','ne')),'ordinary scalar comparison');return self.fresh('bool',out,f'bindw_{ts[0]}_{n}('+', '.join(ns)+')')
   if n=='not':need(ts==['bool'],'Boolean not');return self.fresh('bool',out,'!'+ns[0])
   raise Refuse('unsupported ordinary memory primitive '+n)
  need(op in('int_binary','bit_binary','bit_unary','int_compare','shift'),'unsupported ordinary memory expression '+str(op));self.fields(x,('op','operator','args')+(('overflow',)if op=='int_binary'else('count_policy',)if op=='shift'else()));a=[self.expr(vv,out)for vv in x['args']];ns=[v for v,t in a];ts=[t for v,t in a];k=ts[0];n=x['operator'];need(k in NUM,'exact integer op');t=k
  if op=='shift':need(ts==[k,'u32']and n in('shl','lshr','ashr')and (n!='ashr'or k.startswith('i'))and x['count_policy']=='checked','checked exact shift')
  elif op=='bit_unary':need(ts==[k]and n=='not','bit unary')
  else:
   need(ts==[k,k],'same exact integer operand width/sign')
   if op=='int_binary':need(n in('add','sub','mul','div','mod')and x['overflow']in('checked','wrap'),'exact integer policy');n+='_'+x['overflow']
   elif op=='bit_binary':need(n in('and','or','xor'),'bit op')
   else:need(n in('eq','ne','lt','le','gt','ge'),'integer comparison');t='bool'
  return self.fresh(t,out,f'bindw_{k}_{n}('+', '.join(ns)+')')
 def block(self,rows,out):
  for x in rows:
   op=x['op']
   if op=='bind':self.fields(x,('op','target','value'));a,t=self.expr(x['value'],out);k=x['target'];need(k not in self.locals or self.locals[k]==t,'local type differs');self.locals[k]=t;out.append(self.bn(k)+' = '+a+';')
   elif op=='end':self.fields(x,('op','value'));a,t=self.expr(x['value'],out);need(t==self.sigs[self.current][1],'actual return type differs');out.append('return '+a+';')
   elif op=='activate':
    need(set(x)in({'op','mode','cond','body'},{'op','mode','cond','body','else'}),'unsupported control fields');mode=x['mode'];need(mode in('once','keep'),'unsupported activation');
    if mode=='keep':
     r=[];a,t=self.expr(x['cond'],r);need(t=='bool','actual loop bool');r.append('if (!'+a+') break;');self.block(x['body'],r);out.append('for (;;) {');out.extend('    '+z for z in r);out.append('}');self.block(x.get('else',[]),out)
    else:
     a,t=self.expr(x['cond'],out);need(t=='bool','actual branch bool');r=[];self.block(x['body'],r);out.append('if ('+a+') {');out.extend('    '+z for z in r);out.append('}')
     if 'else'in x:r=[];self.block(x['else'],r);out.append('else {');out.extend('    '+z for z in r);out.append('}')
   else:raise Refuse('unsupported ordinary byte-memory statement '+str(op))
 def proto(self,k):
  p,t=self.sigs[k];return self.ctype(t)+' '+self.fns[k]+'('+(', '.join(self.ctype(v)+' '+self.bn(n)for n,v in p.items())or'void')+')'
 def generate(self):
  bodies=[]
  for k,d in sorted(self.g['defs'].items()):
   self.current=k;self.count=0;p,t=self.sigs[k];self.locals=dict(p);body=[];self.block(d['body'],body);need(len({self.bn(n)for n in self.locals})==len(self.locals),'C local symbol collision');bodies.append(self.proto(k)+' {');bodies.extend('    '+self.ctype(v)+' '+self.bn(n)+';'for n,v in sorted(self.locals.items())if n not in p);bodies.extend('    '+z for z in body);bodies+=['    bw_trap("E_RUNTIME");','}',''];self.mapping[k]={'symbol':self.fns[k],'argument_order':list(p)}
  seen=set();active=set()
  def visit(k):
   need(k not in active,'recursive calls outside fixed byte memory C target')
   if k in seen:return
   active.add(k)
   for v in self.edges[k]:visit(v)
   active.remove(k);seen.add(k)
  for k in self.sigs:visit(k)
  code=['#include "bind_checked_width.h"','#include <inttypes.h>','#include <errno.h>','#include <string.h>','/* Current ordinary Bind checked byte memory graph. No original source or memory address API. */','typedef struct { uint8_t dummy; } bm_unit;']
  for k in self.typeorder:
   if k[0]=='list':code.append('typedef struct { int64_t len; '+self.ctype(k[1])+' data['+str(LISTCAP[k])+']; } '+self.ctype(k)+';')
   else:code.append('typedef struct { '+ ' '.join(self.ctype(t)+' '+self.field(f)+';'for f,t in k[1])+' } '+self.ctype(k)+';')
  code+=['']+[self.proto(k)+';'for k in self.sigs]+['']+bodies
  e=self.g['entry'];p,t=self.sigs[e];need(t in NUM and all(v in NUM for v in p.values()),'scalar root ABI only')
  code+=[r'''static uint64_t bm_parse_u(const char *s,unsigned width){if(!*s||*s=='-'||*s=='+')bw_trap("E_TYPE");for(const char*p=s;*p;p++)if(*p<'0'||*p>'9')bw_trap("E_TYPE");errno=0;char*end;uintmax_t n=strtoumax(s,&end,10);if(errno==ERANGE||*end||n>bw_mask(width))bw_trap("E_OVERFLOW");return (uint64_t)n;}
static int64_t bm_parse_i(const char*s,unsigned width){const char*p=s;if(*p=='-')p++;if(!*p)bw_trap("E_TYPE");for(;*p;p++)if(*p<'0'||*p>'9')bw_trap("E_TYPE");errno=0;char*end;intmax_t n=strtoimax(s,&end,10);bw_swide lo=-((bw_swide)1<<(width-1)),hi=((bw_swide)1<<(width-1))-1;if(errno==ERANGE||*end||n<lo||n>hi)bw_trap("E_OVERFLOW");return(int64_t)n;}''','int main(int argc,char**argv){',f'    if(argc!={len(p)+1})bw_trap("E_PORT");']
  args=[]
  for i,k in enumerate(p.values(),1):n=f'arg_{i}';code.append(f'    {self.ctype(k)} {n}=({self.ctype(k)})bm_parse_{k[0]}(argv[{i}],{int(k[1:])});');args.append(n)
  code+=[f'    {self.ctype(t)} result={self.fns[e]}('+', '.join(args)+');','    printf("%" PRI'+('u'if t.startswith('u')else'd')+'64 "\\n", ('+('uint64_t'if t.startswith('u')else'int64_t')+')result);','    return 0;','}',''];return '\n'.join(code),{'entry':e,'argument_order':list(p),'functions':self.mapping,'bounded_list_caps':{'byte':MAX_REGION,'init':MAX_REGION,'regions':MAX_REGIONS}}

if __name__=='__main__':
 # A checked flat projection is not user input: caller must independently prove source wire equality first.
 source,out,core,header=map(pathlib.Path,sys.argv[1:]);need(not out.exists()and out.parent.is_dir(),'new C output dir required');raw=source.read_bytes();g=json.loads(raw);need(raw==can(g),'exact canonical checked projection required');need(sha(core.read_bytes())=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8','exact independent core pin');need(sha(header.read_bytes())=='2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc','exact checked scalar helper pin')
 r=subprocess.run([str(core),'translate',str(source),'--expect-source-sha',sha(raw)],capture_output=True,timeout=60);j=json.loads(r.stdout);need(r.returncode==0 and j['ok']and j['checked_ir_serializable']and j['independent_transport_verified'],'actual independent checked memory source required');code,m=Gen(g).generate();need(source.read_bytes()==raw,'source changed before derived output');out.mkdir();(out/'program.c').write_text(code);(out/'bind_checked_width.h').write_bytes(header.read_bytes());m.update({'source_sha256':sha(raw),'checked_ir_sha256':j['checked_ir_sha256'],'artifact_sha256':sha(code.encode()),'authority':'derived bounded pure byte-memory C source only'});(out/'map.json').write_bytes(can(m));print(json.dumps({'ok':True,**m},sort_keys=True))
