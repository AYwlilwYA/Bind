"""Public stable C ABI veneer around actual Bind direct AMD64 scalar code.
No C or assembly source generated. Encoder reuses original checked carrier.
"""
from i386 import Code,align,u32,sym
from abi64 import stack_bytes,MAX_PORTS
from x86_64 import elf
import native_emit,native_admission
import hashlib,re
class Refusal(ValueError):
 def __init__(self,code,message):super().__init__(message);self.code=code
def need(x,msg,code='E_TARGET_UNSUPPORTED'):
 if not x:raise Refusal(code,msg)
TYPES={'i64':'int64_t','bool':'uint8_t'}
def scalar(t):
 if t=='i64' or t=={'kind':'int','signed':True,'bits':64}:return 'i64'
 if t=='bool' or t=={'kind':'bool'}:return 'bool'
 raise Refusal('E_TARGET_UNSUPPORTED','exact ordinary i64/Bool scalar only')
def portkey(p):
 need(isinstance(p,str)and re.fullmatch(r'port:[1-9][0-9]*',p),'exact stable PortID')
 return int(p[5:])
def layout(defs,exports,ir):
 need(1<=len(exports)<=32 and len(exports)==len(set(exports.values())),'explicit distinct exported DefID required','E_SCOPE')
 byid={f['id']:f for f in ir['functions']};need(set(byid)==set(defs),'checked root union must cover every original definition','E_SCOPE')
 abi={};functions={}
 for f,x in sorted(defs.items()):
  q=byid[f];ports=x['ports'];need(isinstance(ports,dict)and len(ports)<=MAX_PORTS,'bounded exact formal ports')
  ps=[{'c_parameter':'p'+str(i),'port_id':pid,'abi_name':z['abi_name'],'type':scalar(z['type']),'c_type':TYPES[scalar(z['type'])]}for i,(pid,z)in enumerate(sorted(ports.items(),key=lambda v:portkey(v[0])))]
  byname={p['abi_name']:p for p in ps};wire=[p['id']for p in q['ports']]
  need(len(byname)==len(ps)==len(wire) and set(byname)==set(wire) and all(byname[p['id']]['type']==p['type'] for p in q['ports'])and scalar(x['returns'])==q['returns'],'exact source PortID to checked carrier name/type bijection','E_PIN')
  functions[f]={'definition_id':f,'internal_symbol':sym(f),'ports':ps,'returns':q['returns'],'checked_carrier_port_order':wire,'carrier_source_positions':[ps.index(byname[p])for p in wire]}
 for alias,f in sorted(exports.items()):
  need(isinstance(alias,str)and re.fullmatch(r'bind_[A-Za-z][A-Za-z0-9_]{0,50}',alias)and f in byid,'explicit safe public C ABI alias and checked DefID','E_SCOPE')
  x=functions[f];abi[alias]={'definition_id':f,'parameters':x['ports'],'returns':x['returns'],'output_pointer_type':TYPES[x['returns']]+' *','status_type':'int32_t','checked_carrier_source_positions':x['carrier_source_positions']}
 return abi,functions

def veneer(c,f,layout,index,fuel):
 """SysV veneer; all caller values captured before any register shuffle.
 No C call, no global context, valid aligned live storage caller contract.
 Public args sorted PortID; internal carrier slots follow verified name map.
 """
 ps=layout['parameters'];n=len(ps);slot=lambda k:-8*(k+1);out=slot(n);result=slot(n+1);fuelp=slot(n+2);frame=align(8*(n+3),16)
 prefix='abi:'+str(index)+':'
 def mem(op,d):c.out(op,u32(d))
 def load(d):mem('488b85',d)
 def store(d):mem('488985',d)
 regs=['4889bd','4889b5','488995','48898d','4c8985','4c898d']
 regload=['488b95','488b8d','4c8b85','4c8b8d']
 c.out('55','4889e5','4881ec',u32(frame))
 for k in range(n+1):
  if k<6:mem(regs[k],slot(k))
  else:load(16+8*(k-6));store(slot(k))
 # Check output before bool inputs, preserving V89 wrapper precedence.
 load(out);c.out('4885c0');c.cond('84',prefix+'null')
 for k,p in enumerate(ps):
  if p['type']=='bool':
   mem('0fb685',slot(k));c.out('83f801');c.cond('87',prefix+'type');store(slot(k))
 mem('c785',fuelp);c.out(u32(fuel))
 order=layout['checked_carrier_source_positions'];extra=stack_bytes(n)
 if extra:
  c.out('4881ec',u32(extra))
  for k in range(4,n):load(slot(order[k]));c.out('48898424',u32(8*(k-4)))
 for k in range(min(4,n)):mem(regload[k],slot(order[k]))
 mem('488dbd',result);mem('488db5',fuelp);c.call(f['index'])
 if extra:c.out('4881c4',u32(extra))
 c.out('85c0');c.cond('84',prefix+'success')
 c.out('83f801');c.cond('84',prefix+'overflow')
 c.out('83f802');c.cond('84',prefix+'budget')
 c.out('83f803');c.cond('84',prefix+'type')
 c.out('83f804');c.cond('84',prefix+'divzero')
 c.out('b806000000','c9c3') # unexpected native status, explicit error
 c.label(prefix+'success');load(result);mem('488b8d',out)
 c.out('8801'if layout['returns']=='bool'else'488901','31c0','c9c3')
 for label,value in [('overflow',1),('divzero',2),('type',3),('null',4),('budget',5)]:
  c.label(prefix+label);c.out('b8',u32(value),'c9c3')
 return frame+extra+16

def build(ir,defs,exports,fuel):
 need(type(fuel)is int and 1<=fuel<=10_000_000,'explicit bounded fuel 1..10000000','E_INPUT')
 need(set(ir)=={'schema','entry','functions','imports'}and ir['schema']==1 and ir['imports']==[],'pure ordinary checked schema1 only')
 fs=ir['functions'];need(len(fs)<=64 and len({sym(f['id'])for f in fs})==len(fs),'bounded unique stable machine symbols')
 abi,functions=layout(defs,exports,ir)
 need(not set(abi)&{sym(f['id'])for f in fs},'public/internal native symbol collision','E_SCOPE')
 states,peaks,bound=native_admission.analyze(ir)
 byid={f['id']:f for f in fs};c=Code();entries=[]
 for f,s,k in zip(fs,states,peaks):
  while len(c.b)%16:c.out('90')
  a=len(c.b);native_emit.emit(c,f,fs,s,k);entries.append((sym(f['id']),a,len(c.b)-a))
 wrappers=[]
 for index,(alias,lay) in enumerate(sorted(abi.items())):
  while len(c.b)%16:c.out('90')
  start=len(c.b);n=veneer(c,byid[lay['definition_id']],lay,index,fuel);entries.append((alias,start,len(c.b)-start));wrappers.append({'symbol':alias,'wrapper_stack_bytes':n})
 text=c.finish();blob=elf(text,entries,c.reloc)
 header=['#ifndef BIND_CABI_V1_H','#define BIND_CABI_V1_H','#include <stdint.h>','#ifdef __cplusplus','extern "C" {','#endif',
 '/* ABI v1: status return, output written only on success. Caller owns valid output storage. */',
 'enum { BIND_OK=0, BIND_E_OVERFLOW=1, BIND_E_DIV_ZERO=2, BIND_E_TYPE=3, BIND_E_OUTPUT=4, BIND_E_BUDGET=5, BIND_E_RUNTIME=6 };']
 for alias,v in abi.items():
  params=[p['c_type']+' '+p['c_parameter']for p in v['parameters']]+[v['output_pointer_type']+'output']
  header.append('int32_t '+alias+'('+', '.join(params)+');')
 header+=['#ifdef __cplusplus','}','#endif','#endif','']
 return blob,'\n'.join(header),{'schema':'bind-native-c-abi-execution-map-v1','exports':abi,'functions':functions,'stable_abi_order':'ascending original numeric PortID, independently bijective to checked carrier formal names','native_per_call_fuel':fuel,'carrier_static_stack_bound_bytes':bound,'wrapper_max_stack_bytes':max(w['wrapper_stack_bytes']for w in wrappers),'total_bound_bytes':bound+max(w['wrapper_stack_bytes']for w in wrappers),'wrappers':wrappers,'direct_machine_text_bytes':len(text),'relocations':len(c.reloc),'status':{'0':'value','1':'E_OVERFLOW','2':'E_DIV_ZERO','3':'E_TYPE (ABI bool input)','4':'E_OUTPUT (NULL pointer)','5':'E_BUDGET','6':'E_RUNTIME (unrecognized internal status)'},'no_embedded_vm':True,'no_c_or_assembly_codegen':True}
