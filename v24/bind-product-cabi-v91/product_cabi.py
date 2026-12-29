"""Direct fixed-product library boundary for original checked ProductFrame.
No C/asm algorithms. All external memory copied through verified POD views.
"""
import hashlib,json,re
from i386 import Code,align,u32,sym,canon
from x86_64 import elf,u64
from abi64 import stack_bytes,MAX_PORTS
from direct_product import ProductFrame
import product_plan as P
import product_io_plan as Q
class Refusal(ValueError):
 def __init__(self,code,message):super().__init__(message);self.code=code
def need(x,msg,code='E_TARGET_UNSUPPORTED'):
 if not x:raise Refusal(code,msg)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def portkey(k):
 need(isinstance(k,str)and re.fullmatch(r'port:[1-9][0-9]*',k),'exact canonical PortID')
 return int(k[5:])
KEYS=set('alignas alignof and and_eq asm auto bitand bitor bool break case catch char char8_t char16_t char32_t class compl concept const consteval constexpr constinit const_cast continue co_await co_return co_yield decltype default delete do double dynamic_cast else enum explicit export extern false float for friend goto if inline int long mutable namespace new noexcept not not_eq nullptr operator or or_eq private protected public register reinterpret_cast requires return short signed sizeof static static_assert static_cast struct switch template this thread_local throw true try typedef typeid typename union unsigned using virtual void volatile wchar_t while xor xor_eq restrict _Bool _Complex _Imaginary _Alignas _Alignof _Atomic _Generic _Noreturn _Static_assert _Thread_local'.split())
def field_symbol(k):
 return k if re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}',k)and k not in KEYS and not k.startswith('bind_field_') else 'bind_field_'+hashlib.sha256(k.encode()).hexdigest()[:24]
def shape(t):
 z=Q.shape_type(t);need(P.shape_type(t)==z and P.layout(z)==Q.layout(z),'original product renderer and actual IO-layout plan differ','E_PIN');return z
def leaves(t,off=0,path=()):
 if Q.scalar(t):return [{'field_path':list(path),'offset':off,'type':t,'bytes':8}]
 return [l for n,o,v in Q.layout(t)[1]for l in leaves(v,off+o,path+(n,))]
def type_desc(t):
 if Q.scalar(t):return t
 return {'record':{k:type_desc(v)for k,v in t[1]}}
def tag(x):
 h=digest(x);return {'schema_sha256':h,'tag_hi':int(h[:16],16),'tag_lo':int(h[16:32],16)}
class Header:
 def __init__(self):
  self.types={};self.rows=['#include <stdint.h>','#include <stddef.h>','#ifdef __cplusplus','#define BIND_LAYOUT_ASSERT static_assert','#define BIND_ALIGNOF alignof','extern "C" {','#else','#define BIND_LAYOUT_ASSERT _Static_assert','#define BIND_ALIGNOF _Alignof','#endif','/* All fields are private-copy, 8-byte carriers. Bool is uint64_t exactly 0/1. */','#ifndef BIND_PRODUCT_STATUS_V1','#define BIND_PRODUCT_STATUS_V1','enum { BIND_PRODUCT_OK=0, BIND_PRODUCT_E_OVERFLOW=1, BIND_PRODUCT_E_DIV_ZERO=2, BIND_PRODUCT_E_TYPE=3, BIND_PRODUCT_E_OUTPUT=4, BIND_PRODUCT_E_BUDGET=5, BIND_PRODUCT_E_RUNTIME=6, BIND_PRODUCT_E_LAYOUT=7, BIND_PRODUCT_E_OWNERSHIP=8, BIND_PRODUCT_E_DEPTH=9 };','#endif','']
 def struct(self,n,fields,size):
  need(size>0 and len(fields)==len({f['c_field']for f in fields}),'exact nonempty unique C ABI fields')
  guard='BIND_PRODUCT_LAYOUT_'+hashlib.sha256(n.encode()).hexdigest()[:24].upper() if n.startswith('bind_record_') else None
  if guard:self.rows.extend(['#ifndef '+guard,'#define '+guard])
  self.rows.append('typedef struct '+n+' {')
  self.rows.extend('    '+f['c_type']+' '+f['c_field']+';'for f in fields)
  self.rows.append('} '+n+';')
  self.rows.append('BIND_LAYOUT_ASSERT(sizeof('+n+') == '+str(size)+', "exact record size");')
  self.rows.append('BIND_LAYOUT_ASSERT(BIND_ALIGNOF('+n+') == 8, "exact record alignment");')
  self.rows.extend('BIND_LAYOUT_ASSERT(offsetof('+n+', '+f['c_field']+') == '+str(f['offset'])+', "exact field offset");'for f in fields)
  if guard:self.rows.append('#endif')
  self.rows.append('')
 def ctype(self,t):
  if Q.scalar(t):return {'i64':'int64_t','bool':'uint64_t'}[t]
  n='bind_record_'+digest(type_desc(t))[:24]
  if n in self.types:
   need(self.types[n]['type']==type_desc(t),'derived C record type hash collision','E_PIN');return n
  rows=[{'field':k,'c_field':field_symbol(k),'c_type':self.ctype(v),'offset':o,'type':type_desc(v)}for k,o,v in Q.layout(t)[1]]
  self.struct(n,rows,Q.layout(t)[0]);self.types[n]={'type':type_desc(t),'size':Q.layout(t)[0],'fields':rows,'leaves':leaves(t)}
  return n
 def finish(self):
  guard='BIND_PRODUCT_CABI_'+digest(self.rows)[:24].upper()+'_H'
  return '\n'.join(['#ifndef '+guard,'#define '+guard]+self.rows+['#ifdef __cplusplus','}','#endif','#undef BIND_LAYOUT_ASSERT','#undef BIND_ALIGNOF','#endif',''])
def abi_layout(defs,exports,ir):
 need(1<=len(exports)<=32 and len(exports)==len(set(exports.values())),'explicit distinct public exported DefIDs','E_SCOPE')
 byid={f['id']:f for f in ir['functions']};need(set(byid)==set(defs),'root union must cover every original definition','E_SCOPE')
 H=Header();abi={};seen_tags={}
 for alias,f in sorted(exports.items()):
  need(re.fullmatch(r'bind_[A-Za-z][A-Za-z0-9_]{0,50}',alias)and f in byid,'explicit safe public C ABI symbol','E_SCOPE')
  x=defs[f];q=byid[f];ports=x['ports'];need(1<=len(ports)<=MAX_PORTS,'one or more bounded exact canonical ports')
  rows=[];offset=0;input_leaves=[]
  for i,(pid,z)in enumerate(sorted(ports.items(),key=lambda r:portkey(r[0]))):
   t=shape(z['type']);n=Q.layout(t)[0];field='p'+str(i)
   rows.append({'port_id':pid,'abi_name':z['abi_name'],'c_field':field,'c_type':H.ctype(t),'type':type_desc(t),'offset':offset,'bytes':n})
   input_leaves.extend(leaves(t,offset,(pid,)));offset+=n
  names={r['abi_name']:r for r in rows};checked=q['ports']
  need(len(names)==len(rows)==len(checked)and set(names)=={p['id']for p in checked}and all(shape(names[p['id']]['type'])==shape(p['type'])for p in checked),'exact canonical PortID to checked carrier name/type bijection','E_PIN')
  t=shape(x['returns']);need(t==shape(q['returns']),'checked return type differs','E_PIN')
  outsize=Q.layout(t)[0];need(0<offset<=256 and 0<outsize<=256,'external input/output fixed max32 leaves each')
  iname=alias+'_input';oname=alias+'_output';H.struct(iname,rows,offset)
  if Q.scalar(t):H.struct(oname,[{'c_field':'value','c_type':H.ctype(t),'offset':0}],8)
  else:H.rows.append('typedef '+H.ctype(t)+' '+oname+';')
  ti=tag({'schema':'bind-direct-product-input-layout-v1','def_id':f,'ports':[{k:r[k]for k in ('port_id','abi_name','type','offset','bytes')}for r in rows]});to=tag({'schema':'bind-direct-product-output-layout-v1','def_id':f,'returns':type_desc(t)})
  for a in (ti,to):
   k=(a['tag_hi'],a['tag_lo']);need(k not in seen_tags or seen_tags[k]==a['schema_sha256'],'128-bit derived exact layout tag collision','E_PIN');seen_tags[k]=a['schema_sha256']
  # Generated declarations only; all behavior emitted by machine veneer.
  for n,lay in [('INPUT',ti),('OUTPUT',to)]:
   prefix=alias.upper()+'_'+n
   H.rows.append('#define '+prefix+'_TAG_HI UINT64_C(0x%016x)'%lay['tag_hi'])
   H.rows.append('#define '+prefix+'_TAG_LO UINT64_C(0x%016x)'%lay['tag_lo'])
  H.rows.append('int32_t '+alias+'(const '+iname+' *input, uint64_t input_bytes, uint64_t input_tag_hi, uint64_t input_tag_lo, '+oname+' *output, uint64_t output_bytes, uint64_t output_tag_hi, uint64_t output_tag_lo);');H.rows.append('')
  abi[alias]={'definition_id':f,'input_c_type':iname,'output_c_type':oname,'input_bytes':offset,'output_bytes':outsize,'input_layout':ti,'output_layout':to,'input_ports':rows,'input_leaves':input_leaves,'output_type':type_desc(t),'output_leaves':leaves(t),'checked_carrier_order':[{'name':p['id'],'offset':names[p['id']]['offset'],'type':names[p['id']]['type']}for p in checked]}
 need(any(any(not Q.scalar(shape(p['type']))for p in x['input_ports'])or not Q.scalar(shape(x['output_type']))for x in abi.values()),'pure scalar use existing c-abi-native; product required')
 # Avoid C macro collisions for case-different aliases.
 need(len({a.upper()for a in abi})==len(abi),'case-insensitive ABI layout macro collision','E_SCOPE')
 need(not set(abi)&(set(H.types)|{a+s for a in abi for s in ('_input','_output')}),'C alias and generated struct typename collision','E_SCOPE')
 return H.finish(),abi,H.types

def veneer(c,f,lay,index,fuel,depth):
 # Public ABI fixed eight integer/pointer args. No external pointer is
 # ever placed in original private carrier; copy bounded POD first.
 PFX='pod:'+str(index)+':';slot=lambda k:-8*(k+1)
 saved=-72;fuelp=-80;ctx=-96;ins=lay['input_bytes'];outs=lay['output_bytes'];inbase=ctx-ins;outbase=inbase-outs;frame=align(-outbase,16)
 def mem(op,d):c.out(op,u32(d))
 def load(d):mem('488b85',d)
 def store(d):mem('488985',d)
 def imm(v):c.out('48b8',u64(v))
 def checkeq(k,v):
  imm(v);mem('483b85',slot(k));c.cond('85',PFX+'layout')
 def jump(label):c.jmp(PFX+label)
 c.out('55','4889e5','4881ec',u32(frame));mem('4c89bd',saved)
 regs=['4889bd','4889b5','488995','48898d','4c8985','4c898d']
 for k in range(8):
  if k<6:mem(regs[k],slot(k))
  else:load(16+8*(k-6));store(slot(k))
 load(slot(4));c.out('4885c0');c.cond('84',PFX+'null')
 load(slot(0));c.out('4885c0');c.cond('84',PFX+'type')
 for k,v in [(1,ins),(2,lay['input_layout']['tag_hi']),(3,lay['input_layout']['tag_lo']),(5,outs),(6,lay['output_layout']['tag_hi']),(7,lay['output_layout']['tag_lo'])]:checkeq(k,v)
 for k in (0,4):load(slot(k));c.out('48a907000000');c.cond('85',PFX+'layout')
 # Exact unsigned range arithmetic; no dereference before validating both.
 load(slot(0));c.out('4889c1','4805',u32(ins));c.cond('82',PFX+'ownership')
 mem('488b95',slot(4));c.out('4989d0','4881c2',u32(outs));c.cond('82',PFX+'ownership')
 disjoint=c.gensym();c.out('4c39c0');c.cond('86',disjoint);c.out('4839ca');c.cond('86',disjoint);jump('ownership');c.label(disjoint)
 mem('4c8b9d',slot(0))
 for r in lay['input_leaves']:
  c.out('498b83',u32(r['offset']))
  if r['type']=='bool':c.out('4883f801');c.cond('87',PFX+'type')
  store(inbase+r['offset'])
 for off,v in [(fuelp,fuel),(ctx,depth),(ctx+4,0),(ctx+8,depth)]:mem('c785',off);c.out(u32(v))
 mem('4c8dbd',ctx)
 order=lay['checked_carrier_order'];n=len(order);extra=stack_bytes(n)
 if extra:
  c.out('4881ec',u32(extra))
  for k in range(4,n):
   o=order[k];d=inbase+o['offset']
   if Q.product(shape(o['type'])):mem('488d85',d)
   else:load(d)
   c.out('48898424',u32(8*(k-4)))
 addr=['488d95','488d8d','4c8d85','4c8d8d'];val=['488b95','488b8d','4c8b85','4c8b8d']
 for k in range(min(4,n)):
  o=order[k];mem(addr[k]if Q.product(shape(o['type']))else val[k],inbase+o['offset'])
 mem('488dbd',outbase);mem('488db5',fuelp);c.call(f['index'])
 if extra:c.out('4881c4',u32(extra))
 mem('81bd',ctx);c.out(u32(depth));c.cond('85',PFX+'runtime')
 c.out('85c0');c.cond('84',PFX+'success')
 for code,label in [(1,'overflow'),(2,'budget'),(3,'type'),(4,'divzero'),(8,'depth')]:
  c.out('83f8',bytes([code]));c.cond('84',PFX+label)
 jump('runtime')
 c.label(PFX+'success')
 # Check full output first. Only then publish complete result to caller.
 for r in lay['output_leaves']:
  if r['type']=='bool':load(outbase+r['offset']);c.out('4883f801');c.cond('87',PFX+'runtime')
 mem('4c8b9d',slot(4))
 for r in lay['output_leaves']:load(outbase+r['offset']);c.out('498983',u32(r['offset']))
 c.out('31c0');jump('return')
 for label,value in [('overflow',1),('divzero',2),('type',3),('null',4),('budget',5),('runtime',6),('layout',7),('ownership',8),('depth',9)]:
  c.label(PFX+label);c.out('b8',u32(value));jump('return')
 c.label(PFX+'return');mem('4c8bbd',saved);c.out('c9c3')
 return frame+extra+16

def build(ir,defs,exports,fuel):
 need(type(fuel)is int and 1<=fuel<=10_000_000,'explicit bounded private fuel','E_INPUT')
 p,states,peaks,plans=Q.parse_plan(canonical(ir));need(p==ir,'actual original product IO planner changed checked IR','E_PIN')
 header,abi,types=abi_layout(defs,exports,ir)
 fs=ir['functions'];need(len(fs)<=64 and len({sym(f['id'])for f in fs})==len(fs),'bounded unique stable direct symbols')
 need(not set(abi)&{sym(f['id'])for f in fs},'public/internal native symbol collision','E_SCOPE')
 byid={f['id']:f for f in fs};done={};busy=set()
 def bound(i):
  need(i not in busy,'recursive product public ABI not admitted')
  if i in done:return done[i]
  busy.add(i);calls={r['a']for r in fs[i]['code']if r['op']=='call'}
  sub=[bound(k)for k in calls];busy.remove(i)
  d=1+max((x[0]for x in sub),default=0);n=plans[i]['activation_bytes']+max((x[1]for x in sub),default=0)
  done[i]=(d,n);return d,n
 for k in range(len(fs)):bound(k)
 c=Code();entries=[]
 for f,s,k,plan in zip(fs,states,peaks,plans):
  while len(c.b)%16:c.out('90')
  a=len(c.b);ProductFrame(c,f,fs,k,plan).emit(s);entries.append((sym(f['id']),a,len(c.b)-a))
 oldtext=c.finish();oldobj=elf(oldtext,entries,c.reloc);wrap=[]
 for index,(alias,lay) in enumerate(sorted(abi.items())):
  while len(c.b)%16:c.out('90')
  f=byid[lay['definition_id']];d,n=done[f['index']];at=len(c.b);w=veneer(c,f,lay,index,fuel,d)
  need(w+n<=16384,'explicit static native product stack bound16KiB')
  entries.append((alias,at,len(c.b)-at));wrap.append({'symbol':alias,'private_depth_limit':d,'original_product_frame_stack_bound':n,'veneer_stack_bound':w,'total_stack_bound':n+w})
 text=c.finish();need(text[:len(oldtext)]==oldtext,'original product machine body changed while appending veneer','E_PIN')
 obj=elf(text,entries,c.reloc)
 return obj,header,{'schema':'bind-direct-native-product-c-abi-map-v1','exports':abi,'record_types':types,'functions':{f['id']:{'internal_symbol':sym(f['id'])}for f in fs},'original_product_activation_layouts':plans,'original_product_object_sha256':hashlib.sha256(oldobj).hexdigest(),'original_product_machine_text_sha256':hashlib.sha256(oldtext).hexdigest(),'per_call_fuel':fuel,'private_copy_ownership':'exact input/output ranges disjoint, aligned and layout-tag verified; caller provides valid memory; no input pointer reaches graph','wrapper_resources':wrap,'no_c_or_assembly_codegen':True,'no_embedded_vm':True}
