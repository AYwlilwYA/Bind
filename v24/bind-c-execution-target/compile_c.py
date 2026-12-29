#!/usr/bin/env python3
"""One-way ordinary checked Bind graph -> executable GNU C11 LP64 target.
This is code generation, not a C origin projection, source import, or VM wrapper.
"""
from __future__ import annotations
import argparse,hashlib,json,os,pathlib,re,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parent.parent
CORE=ROOT/'bind-native-v19-gc-resource-runtime-kit/shared/bind-core'
CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
HEADER=ROOT/'bind-c-width-bidir-next/bind_checked_width.h'
HEADER_SHA='2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc'
NUM={s+str(w) for s in ('i','u') for w in (8,16,32,64)}
CTYPE={k:('int' if k[0]=='i' else 'uint')+k[1:]+'_t' for k in NUM}|{'bool':'bool'}
AR={'add','sub','mul','div','mod'};CMP={'eq','ne','lt','le','gt','ge'}
class Reject(Exception):
 def __init__(self,code,msg):self.code=code;super().__init__(msg)
def need(ok,code,msg):
 if not ok:raise Reject(code,msg)
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:
  need(k not in d,'E_SCHEMA','duplicate JSON key '+k);d[k]=v
 return d
def read(p):
 need(p.is_file() and not p.is_symlink(),'E_INPUT','regular source file required')
 need(p.stat().st_size<=4*1024*1024,'E_RESOURCE','source exceeds bound')
 b=p.read_bytes();need(len(b)<=4*1024*1024,'E_RESOURCE','source exceeds bound')
 return json.loads(b,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Reject('E_SCHEMA','non-finite JSON'))),b
def scalar(t):
 if isinstance(t,str) and t in CTYPE:return t
 if t=={'kind':'bool'}:return 'bool'
 for k in NUM:
  if t=={'kind':'int','signed':k[0]=='i','bits':int(k[1:])}:return k
 raise Reject('E_UNSUPPORTED','C target only accepts exact concrete scalar types')
def fields(x,req,opt=()):
 need(isinstance(x,dict) and set(req)<=set(x)<=set(req)|set(opt),'E_UNSUPPORTED','unsupported fields/operation: '+str(x)[:150])
def name(prefix,id):return prefix+sha(id.encode())[:24]
def check(g,raw):
 need(sha(CORE.read_bytes())==CORE_SHA and sha(HEADER.read_bytes())==HEADER_SHA,'E_PIN','pinned compiler/header differs')
 with tempfile.TemporaryDirectory(prefix='bind-c-target-check-') as td:
  p=pathlib.Path(td)/'source.json';p.write_bytes(canon(g))
  r=subprocess.run([str(CORE),'check',str(p),'--expect-source-sha',sha(canon(g))],capture_output=True,text=True,timeout=60)
  j=json.loads(r.stdout)
 need(r.returncode==0 and j.get('ok'),j.get('code','E_CHECK'),j.get('message','actual Bind checker rejected'))
 need(j.get('source_sha256')==sha(canon(g)) and j.get('independent_transport_verified') and j.get('checked_ir_serializable') and j.get('effect_mask')==0 and not j.get('may_pause'),'E_UNSUPPORTED','independent pure checked IR required')
 return j
class Generator:
 def __init__(self,g):
  fields(g,('schema','entry','defs'));need(type(g['schema']) is int and g['schema']==1,'E_UNSUPPORTED','ordinary closed schema1 only; constraints/imports/data/foreign effects cannot be dropped')
  need(isinstance(g['defs'],dict) and g['entry'] in g['defs'],'E_REF','entry absent')
  self.g=g;self.sigs={};self.fn={};self.map={};self.edges={};self.current=None
  for k,d in sorted(g['defs'].items()):
   fields(d,('params','returns','body'),('type_params','exits'))
   need(d.get('type_params',[])==[] and d.get('exits',['value'])==['value'],'E_UNSUPPORTED','generic/multi-exit unsupported')
   self.sigs[k]=({p:scalar(t) for p,t in sorted(d['params'].items())},scalar(d['returns']))
   self.fn[k]=name('bind_fn_',k);self.edges[k]=set()
  need(len(set(self.fn.values()))==len(self.fn),'E_REF','function identity collision')
 def fresh(self,k,p,line,code):
  n='bt'+str(self.temp);self.temp+=1
  line.append(f'{CTYPE[k]} {n} = {code};')
  self.details.append({'path':p,'temporary':n,'type':k})
  return n,k
 def expr(self,x,p,out):
  op=x.get('op')
  if op=='ref':
   fields(x,('op','id'));need(x['id'] in self.locals,'E_REF','unknown local');return name('bl_',x['id']),self.locals[x['id']]
  if op=='const':
   fields(x,('op','value'));v=x['value']
   if type(v)==bool:return self.fresh('bool',p,out,'true' if v else 'false')
   need(type(v)==int and -(1<<63)<=v<(1<<63),'E_UNSUPPORTED','legacy i64/Bool constants only')
   return self.fresh('i64',p,out,f'bindw_i64_const(UINT64_C(0x{v%(1<<64):016x}))')
  if op=='const_int':
   fields(x,('op','type','bits_hex'));k=scalar(x['type']);h=x['bits_hex']
   need(k in NUM and re.fullmatch('[0-9a-f]{'+str(int(k[1:])//4)+'}',h),'E_TYPE','exact bit constant')
   return self.fresh(k,p,out,f'bindw_{k}_const(UINT64_C(0x{h}))')
  if op=='call':
   fields(x,('op','target','args'));f=x['target'];need(f in self.sigs,'E_REF','closed function target');self.edges[self.current].add(f)
   ps,t=self.sigs[f];by={};order=[]
   for j,e in enumerate(x['args']):
    fields(e,('port','value'));port=e['port'];need(port in ps and port not in by,'E_PORT','unknown/duplicate port')
    a,k=self.expr(e['value'],p+'/args/'+str(j)+'/value',out);need(k==ps[port],'E_TYPE','call argument type')
    by[port]=a;order.append(port)
   need(set(by)==set(ps),'E_PORT','missing port')
   self.calls.append({'path':p,'target':f,'evaluation_order':order,'C_parameter_order':list(ps)})
   return self.fresh(t,p,out,self.fn[f]+'('+', '.join(by[z] for z in ps)+')')
  if op=='cast_int':
   fields(x,('op','to','mode','value'));a,k=self.expr(x['value'],p+'/value',out);t=scalar(x['to']);m=x['mode']
   need(k in NUM and t in NUM and m in ('checked','wrap'),'E_TYPE','integer cast')
   return self.fresh(t,p,out,f'bindw_{k}_to_{t}_{m}({a})')
  if op=='prim':
   fields(x,('op','name','args'));n=x['name'];args=x['args']
   if n in ('and','or'):
    need(len(args)==2,'E_PORT','Boolean binary arity');a,k=self.expr(args[0],p+'/args/0',out);need(k=='bool','E_TYPE','Boolean lhs')
    dest,k=self.fresh('bool',p,out,a);rows=[];b,t=self.expr(args[1],p+'/args/1',rows);need(t=='bool','E_TYPE','Boolean rhs')
    out.append('if ('+('!' if n=='or' else '')+dest+') {');out.extend('    '+z for z in rows);out.append('    '+dest+' = '+b+';');out.append('}')
    return dest,k
   a=[self.expr(y,p+'/args/'+str(i),out) for i,y in enumerate(args)];ts=[k for _,k in a];ns=[v for v,_ in a]
   n={'int_add':'add','int_sub':'sub','int_mul':'mul','int_div':'div','int_mod':'mod','less':'lt'}.get(n,n)
   if n in AR:
    need(ts==['i64','i64'],'E_TYPE','ordinary arithmetic requires i64')
    return self.fresh('i64',p,out,f'bindw_i64_{n}_checked('+', '.join(ns)+')')
   if n in CMP:
    need(len(ts)==2 and ts[0]==ts[1] and (ts[0]=='i64' or n in ('eq','ne')),'E_TYPE','ordinary numeric comparison or exact equality')
    return self.fresh('bool',p,out,f'bindw_{ts[0]}_{n}('+', '.join(ns)+')')
   if n=='not':
    need(ts==['bool'],'E_TYPE','Boolean not');return self.fresh('bool',p,out,'!'+ns[0])
   if n=='select':
    need(len(ts)==3 and ts[0]=='bool' and ts[1]==ts[2],'E_TYPE','exact scalar select')
    return self.fresh(ts[1],p,out,ns[0]+' ? '+ns[1]+' : '+ns[2])
   raise Reject('E_UNSUPPORTED','primitive not admitted: '+n)
  need(op in ('int_binary','bit_binary','bit_unary','int_compare','shift'),'E_UNSUPPORTED','expression not admitted: '+str(op))
  fields(x,('op','operator','args')+ (('overflow',) if op=='int_binary' else ('count_policy',) if op=='shift' else ()))
  a=[self.expr(y,p+'/args/'+str(i),out) for i,y in enumerate(x['args'])];ts=[k for _,k in a];ns=[v for v,_ in a]
  need(ts and ts[0] in NUM,'E_TYPE','exact fixed integer');k=ts[0];n=x['operator'];t=k
  if op=='shift':need(ts==[k,'u32'] and n in ('shl','lshr','ashr') and (n!='ashr' or k[0]=='i') and x['count_policy']=='checked','E_TYPE','checked shift')
  elif op=='bit_unary':need(ts==[k] and n=='not','E_TYPE','bit not')
  else:
   need(ts==[k,k],'E_TYPE','fixed operands differ')
   if op=='int_compare':need(n in CMP,'E_UNSUPPORTED','comparison');t='bool'
   elif op=='bit_binary':need(n in ('and','or','xor'),'E_UNSUPPORTED','bit operation')
   else:
    need(n in AR and x['overflow'] in ('checked','wrap'),'E_TYPE','integer arithmetic policy');n+='_'+x['overflow']
  return self.fresh(t,p,out,f'bindw_{k}_{n}('+', '.join(ns)+')')
 def block(self,rows,p,out):
  for i,s in enumerate(rows):
   path=p+'/'+str(i);op=s.get('op')
   if op=='bind':
    fields(s,('op','target','value'));need(s['value'] is not None,'E_UNSUPPORTED','unbind unsupported');a,t=self.expr(s['value'],path+'/value',out);k=s['target'];need(k not in self.locals or self.locals[k]==t,'E_TYPE','local changes type');self.locals[k]=t
    out.append(name('bl_',k)+' = '+a+';')
   elif op=='end':
    fields(s,('op','value'),('reason','target'));need(s.get('reason','value')=='value' and s.get('target','current')=='current','E_UNSUPPORTED','nonlocal/multiexit')
    a,t=self.expr(s['value'],path+'/value',out);need(t==self.sigs[self.current][1],'E_TYPE','return type');out.append('return '+a+';')
   elif op=='activate':
    fields(s,('op','mode','cond','body'),('else',));mode=s['mode'];need(mode in ('once','keep'),'E_UNSUPPORTED','control activation')
    if mode=='keep':
     line=[];a,t=self.expr(s['cond'],path+'/cond',line);need(t=='bool','E_TYPE','loop condition');line.append('if (!'+a+') break;')
     self.block(s['body'],path+'/body',line);out.append('for (;;) {');out.extend('    '+z for z in line);out.append('}')
     self.block(s.get('else',[]),path+'/else',out)
    else:
     a,t=self.expr(s['cond'],path+'/cond',out);need(t=='bool','E_TYPE','branch condition');line=[];self.block(s['body'],path+'/body',line)
     out.append('if ('+a+') {');out.extend('    '+z for z in line);out.append('}')
     if 'else' in s:
      line=[];self.block(s['else'],path+'/else',line);out.append('else {');out.extend('    '+z for z in line);out.append('}')
   else:raise Reject('E_UNSUPPORTED','statement not admitted: '+str(op))
 def proto(self,k):
  ps,t=self.sigs[k]
  return CTYPE[t]+' '+self.fn[k]+'('+(', '.join(CTYPE[v]+' '+name('bl_',p) for p,v in ps.items()) or 'void')+')'
 def generate(self):
  code=['#include "bind_checked_width.h"','#include <inttypes.h>','#include <errno.h>','#include <string.h>','/* Generated from authoritative Bind ProgramPin. No C input or VM required. */','']
  code += [self.proto(k)+';' for k in self.sigs]+['']
  for id,d in sorted(self.g['defs'].items()):
   self.current=id;self.temp=0;ps,ret=self.sigs[id];self.locals=dict(ps);self.details=[];self.calls=[];body=[]
   self.block(d['body'],'$/defs/'+id.replace('~','~0').replace('/','~1')+'/body',body)
   localnames={p:name('bl_',p) for p in self.locals};need(len(set(localnames.values()))==len(localnames),'E_REF','local identity collision')
   code.append(self.proto(id)+' {');code.extend('    '+CTYPE[v]+' '+localnames[p]+';' for p,v in sorted(self.locals.items()) if p not in ps)
   code.extend('    '+z for z in body);code+=['    bw_trap("E_RUNTIME");','}','']
   self.map[id]={'symbol':self.fn[id],'ports':[{'id':p,'symbol':localnames[p],'type':v} for p,v in ps.items()],'returns':ret,'locals':localnames,'temporaries':self.details,'calls':self.calls}
  # Call cycles are intentionally not lowered: host stack/resource limits differ.
  found=set();visiting=set()
  def visit(k):
   need(k not in visiting,'E_UNSUPPORTED','recursive call cycle outside C execution target')
   if k in found:return
   visiting.add(k)
   for v in self.edges[k]:visit(v)
   visiting.remove(k);found.add(k)
  for k in self.fn:visit(k)
  entry=self.g['entry'];ps,t=self.sigs[entry]
  code+=[r'''
static uint64_t bc_parse_u(const char *s, unsigned width) {
    if (!*s || *s=='-' || *s=='+') bw_trap("E_TYPE");
    for(const char *p=s;*p;p++) if(*p<'0'||*p>'9')bw_trap("E_TYPE");
    errno=0; char *end; uintmax_t n=strtoumax(s,&end,10);
    if(errno==ERANGE||*end||n>bw_mask(width))bw_trap("E_OVERFLOW");
    return (uint64_t)n;
}
static int64_t bc_parse_i(const char *s,unsigned width) {
    const char *p=s; if(*p=='-')p++;
    if(!*p)bw_trap("E_TYPE");
    for(;*p;p++)if(*p<'0'||*p>'9')bw_trap("E_TYPE");
    errno=0; char *end; intmax_t n=strtoimax(s,&end,10);
    bw_swide lo=-((bw_swide)1<<(width-1)),hi=((bw_swide)1<<(width-1))-1;
    if(errno==ERANGE||*end||n<lo||n>hi)bw_trap("E_OVERFLOW");
    return (int64_t)n;
}
static bool bc_parse_b(const char *s) {
    if(!strcmp(s,"true"))return true;
    if(!strcmp(s,"false"))return false;
    bw_trap("E_TYPE");
}
''','int main(int argc,char **argv) {',f'    if(argc!={len(ps)+1})bw_trap("E_PORT");']
  args=[]
  for i,k in enumerate(ps.values(),1):
   x='bc_arg'+str(i);a=f'bc_parse_b(argv[{i}])' if k=='bool' else f'({CTYPE[k]})bc_parse_{k[0]}(argv[{i}],{int(k[1:])})';code.append(f'    {CTYPE[k]} {x} = {a};');args.append(x)
  code.append('    '+CTYPE[t]+' result = '+self.fn[entry]+'('+', '.join(args)+');')
  code.append('    puts(result ? "true" : "false");' if t=='bool' else ('    printf("%" PRI'+('d' if t[0]=='i' else 'u')+'64 "\\n", ('+('int64_t' if t[0]=='i' else 'uint64_t')+')result);'))
  code+=['    return 0;','}','']
  return '\n'.join(code),{'schema':'bind-c-execution-map-v1','entry':entry,'source_sha256':sha(canon(self.g)),'functions':self.map,'argument_order':list(ps)}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=pathlib.Path,required=True);ap.add_argument('--output',type=pathlib.Path,required=True);ap.add_argument('--expect-source-sha',help='optional exact canonical ProgramPin source hash');a=ap.parse_args()
 g,b=read(a.source);need(a.expect_source_sha is None or a.expect_source_sha==sha(canon(g)),'E_PIN','requested canonical source identity differs');need(not os.path.lexists(a.output) and a.output.parent.is_dir(),'E_OUTPUT','new output directory required')
 gen=Generator(g);r=check(g,b);c,m=gen.generate()
 need(sha(a.source.read_bytes())==sha(b) and sha(CORE.read_bytes())==CORE_SHA and sha(HEADER.read_bytes())==HEADER_SHA,'E_PIN','input changed before publication')
 # Only create new paths; validation is complete before publication.
 a.output.mkdir()
 for n,v in {'program.c':c.encode(),'bind_checked_width.h':HEADER.read_bytes(),'map.json':canon(m)+b'\n','check.json':canon(r)+b'\n'}.items():
  with (a.output/n).open('xb') as f:f.write(v)
 print(json.dumps({'ok':True,'source_sha256':m['source_sha256'],'core_sha256':CORE_SHA,'checked_ir_sha256':r['checked_ir_sha256'],'independent_transport_verified':True,'outputs':{p.name:sha(p.read_bytes()) for p in a.output.iterdir()},'authority_scope':'derived_executable_c_not_second_authority'}))
if __name__=='__main__':
 try:main()
 except Reject as e:print(json.dumps({'ok':False,'code':e.code,'error':str(e)}));sys.exit(1)
 except (KeyError,ValueError,TypeError,AttributeError,RecursionError,UnicodeError,json.JSONDecodeError) as e:print(json.dumps({'ok':False,'code':'E_SCHEMA','error':str(e)}));sys.exit(1)
