"""Derived portable C ABI source from ordinary checked direct-static Bind.
Reuse V85's actual closed structural validation/ordering. Internal failures
are explicit call-local status, never exit/longjmp/global error state.
"""
import hashlib,re
import java_codegen as base
from java_codegen import Refusal,need,fields,scalar,port_order
I={'i64':'int64_t','bool':'uint8_t'}
class Generator(base.Generator):
 def __init__(self,defs,exports):
  # Base performs same exact concrete type, PortID, symbol, unique export checks.
  super().__init__(defs,exports,'bindc.compat','Exported')
  need(all(re.fullmatch(r'bind_[A-Za-z][A-Za-z0-9_]{0,50}',a) for a in exports),'explicit bind_ ABI symbol required')
  self.symbols={f:'bi_'+hashlib.sha256(f.encode()).hexdigest()[:24]for f in defs}
 def fresh(self,t,out,code,path):
  v='t'+str(self.seq);self.seq+=1
  out.append(I[t]+' '+v+' = '+code+';');self.temps.append({'path':path,'symbol':v,'type':t});return v,t
 def const(self,v):
  if type(v)is bool:return ('UINT8_C(1)'if v else 'UINT8_C(0)'),'bool'
  need(type(v)is int and -(1<<63)<=v<(1<<63),'exact i64/Bool literal')
  return ('INT64_MIN'if v==-(1<<63)else ('(-INT64_C('+str(-v)+'))'if v<0 else 'INT64_C('+str(v)+')')),'i64'
 def expr(self,x,out,path):
  # All inherited cases choose the same original ordered argument temporaries,
  # short-circuit branches, eager select and checked scalar operations.
  op=x.get('op');n=x.get('name')
  if op=='call':
   fields(x,('op','target','args'));f=x['target'];need(f in self.sigs,'unknown static DefID','E_REF');ps,t=self.sigs[f];args={};order=[];self.edges[self.current].add(f)
   need(isinstance(x['args'],list),'exact ordered call edges')
   for i,e in enumerate(x['args']):
    fields(e,('port_id','value'));pid=e['port_id'];need(pid in ps and pid not in args,'unknown/duplicate static PortID','E_BIND')
    a,k=self.expr(e['value'],out,path+['args',i,'value']);need(k==ps[pid],'exact target port type','E_TYPE');args[pid]=a;order.append(pid)
   need(set(args)==set(ps),'missing static argument','E_BIND')
   self.calls.append({'path':path,'target':f,'original_evaluation_order':order,'abi_parameter_order':list(ps)})
   v,t=self.fresh(t,out,self.symbols[f]+'('+', '.join(['status']+[args[k]for k in ps])+')',path)
   out.append('if (*status != BIND_OK) return 0;');return v,t
  n={'int_add':'add','int_sub':'sub','int_mul':'mul','int_div':'div','int_mod':'mod'}.get(n,n)
  if op=='prim'and n in ('add','sub','mul','div','mod'):
   fields(x,('op','name','args'));need(isinstance(x['args'],list),'ordinary scalar args')
   a=[self.expr(y,out,path+['args',i])for i,y in enumerate(x['args'])]
   need([t for _,t in a]==['i64','i64'],'checked i64 arithmetic','E_TYPE')
   v,t=self.fresh('i64',out,'bi_'+n+'('+', '.join(['status']+[v for v,_ in a])+')',path)
   out.append('if (*status != BIND_OK) return 0;');return v,t
  return super().expr(x,out,path)
 def generate(self):
  h=['#ifndef BIND_CABI_V1_H','#define BIND_CABI_V1_H','#include <stdint.h>','#ifdef __cplusplus','extern "C" {','#endif',
  '/* ABI v1: status return, output written only on success. Caller owns valid output storage. */',
  'enum { BIND_OK=0, BIND_E_OVERFLOW=1, BIND_E_DIV_ZERO=2, BIND_E_TYPE=3, BIND_E_OUTPUT=4 };']
  code=['#include "bind_cabi.h"','#include <limits.h>','#include <stdbool.h>','/* Derived checked C11; original Bind remains authority. */',
   '_Static_assert(CHAR_BIT == 8 && sizeof(int64_t)==8 && sizeof(int32_t)==4, "fixed-width ABI");',
   'static int64_t bi_add(int32_t *s,int64_t a,int64_t b){int64_t z; if(__builtin_add_overflow(a,b,&z)){*s=BIND_E_OVERFLOW;return 0;}return z;}',
   'static int64_t bi_sub(int32_t *s,int64_t a,int64_t b){int64_t z; if(__builtin_sub_overflow(a,b,&z)){*s=BIND_E_OVERFLOW;return 0;}return z;}',
   'static int64_t bi_mul(int32_t *s,int64_t a,int64_t b){int64_t z; if(__builtin_mul_overflow(a,b,&z)){*s=BIND_E_OVERFLOW;return 0;}return z;}',
   'static int64_t bi_div(int32_t *s,int64_t a,int64_t b){if(b==0){*s=BIND_E_DIV_ZERO;return 0;}if(a==INT64_MIN&&b==-1){*s=BIND_E_OVERFLOW;return 0;}return a/b;}',
   'static int64_t bi_mod(int32_t *s,int64_t a,int64_t b){if(b==0){*s=BIND_E_DIV_ZERO;return 0;}if(a==INT64_MIN&&b==-1)return 0;return a%b;}']
  def proto(f):
   ps,t=self.sigs[f];return 'static '+I[t]+' '+self.symbols[f]+'('+', '.join(['int32_t *status']+[I[k]+' '+self.local(pid)for pid,k in ps.items()])+')'
  code += [proto(f)+';'for f in sorted(self.defs)]
  for f,d in sorted(self.defs.items()):
   self.current=f;ps,t=self.sigs[f];self.locals=dict(ps);self.seq=0;self.temps=[];self.calls=[];body=[]
   need(self.block(d['body'],body,['body']),'every ordinary function path must explicitly return or diverge')
   locnames={k:self.local(k)for k in self.locals};need(len(set(locnames.values()))==len(locnames),'stable local symbol collision')
   code.append(proto(f)+' {');code.append('    (void)status;')
   code.extend('    '+I[k]+' '+locnames[p]+';'for p,k in sorted(self.locals.items())if p not in ps)
   code.extend('    '+v for v in body);code+=['}','']
   self.map[f]={'internal_symbol':self.symbols[f],'ports':[{'port_id':p,'abi_name':d['ports'][p]['abi_name'],'type':k,'c_symbol':locnames[p]}for p,k in ps.items()],'returns':t,'calls':self.calls,'temporaries':self.temps}
  done=set();busy=set()
  def visit(f):
   need(f not in busy,'recursive C ABI target outside admitted scope')
   if f in done:return
   busy.add(f)
   for g in self.edges[f]:visit(g)
   busy.remove(f);done.add(f)
  for f in self.exports.values():visit(f)
  need(done==set(self.defs),'target cannot silently omit unchecked/unreachable source definitions')
  abi={}
  for alias,f in sorted(self.exports.items()):
   ps,t=self.sigs[f];params=[('p'+str(i),pid,k)for i,(pid,k)in enumerate(ps.items())]
   decl='int32_t '+alias+'('+', '.join([I[k]+' '+p for p,_,k in params]+[I[t]+' *output'])+')'
   h.append(decl+';');code.append(decl+' {');code.append('    if (!output) return BIND_E_OUTPUT;')
   for p,_,k in params:
    if k=='bool':code.append('    if ('+p+'>UINT8_C(1)) return BIND_E_TYPE;')
   code.append('    int32_t status=BIND_OK;');code.append('    '+I[t]+' result='+self.symbols[f]+'('+', '.join(['&status']+[p for p,_,_ in params])+');')
   code+=['    if (status != BIND_OK) return status;','    *output=result;','    return BIND_OK;','}','']
   abi[alias]={'definition_id':f,'parameters':[{'c_parameter':p,'port_id':pid,'abi_name':self.defs[f]['ports'][pid]['abi_name'],'type':k,'c_type':I[k]}for p,pid,k in params],'returns':t,'output_pointer_type':I[t]+' *','status_type':'int32_t'}
  h+=['#ifdef __cplusplus','}','#endif','#endif','']
  return '\n'.join(code),'\n'.join(h),{'schema':'bind-c-abi-execution-map-v1','exports':abi,'functions':self.map,'stable_abi_order':'ascending original numeric PortID, never mutable display order','no_embedded_vm':True,'status':{'0':'value','1':'E_OVERFLOW','2':'E_DIV_ZERO','3':'E_TYPE (ABI bool input)','4':'E_OUTPUT (NULL pointer)'}}
