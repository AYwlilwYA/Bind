"""Independent checked-schema2 typed32 direct-target verifier and numeric emitter.

Canonical wire Type is {kind:int,bits:32,signed:bool} or {kind:bool}.
Internal 64-bit carriers contain a zero high word and typed low32 bit
pattern; i32 signedness is interpretation, NOT a change to carrier.
No source checker or graph reconstruction here; consume actual Bind
compiler checked IR. No VM evaluation or ELF writer. The shared whole
program encoder owns ticks, labels, control, ABI frames and artifact link.
"""
from collections import deque
import json,re
from x86_operands import X86,Reg,Imm,Mem,R,I,EncodeError
SCALAR={'u32','i32','bool'};INTS={'u32','i32'}
INT_BIN={'add','sub','mul','div','mod'}
BIT_BIN={'and','or','xor'}
CMPS={'eq','ne','lt','le','gt','ge'}
SHIFTS={'shl','lshr','ashr'}
NUMERIC={'const_int','int_binary','bit_binary','bit_unary','shift','int_compare','cast_int'}
OLD={'const','load','bind','unbind','prim','call','jump','jump_false','end'}
FIELDS={'id','index','ports','locals','returns','exits','type_params','effect_mask','requires_atomic','may_pause','code'}
COMMON={'pc','op','a','b','path'}
EXTRAS={'const':{'literal'},'const_int':{'literal'},'int_binary':{'operator','overflow'},'bit_binary':{'operator'},
        'bit_unary':{'operator'},'shift':{'operator','count_policy'},'int_compare':{'operator'},
        'cast_int':{'to','mode'},'call':{'edges'},'prim':{'primitive'}}
BOOL_PRIM={'and':(11,2),'or':(12,2),'not':(13,1)}
class Reject(ValueError):pass
def need(ok,message):
 if not ok:raise Reject('E_TYPED_IR: '+message)
def num(x):return type(x)is int
def typename(t):
 need(isinstance(t,dict),'noncanonical scalar type')
 if t=={'kind':'bool'}:return 'bool'
 need(set(t)=={'kind','bits','signed'}and t['kind']=='int' and num(t['bits'])and t['bits']==32 and type(t['signed'])is bool,'unsupported typed32 scalar type')
 return 'i32'if t['signed']else'u32'
def valid_id(x):return isinstance(x,str)and 0<len(x.encode('utf-8'))<=4096 and '\x00'not in x
def bitliteral(x):
 need(isinstance(x,dict)and set(x)=={'type','bits_hex'},'invalid const_int literal')
 t=typename(x['type']);need(t in INTS,'const_int requires integer type')
 h=x['bits_hex'];need(isinstance(h,str)and re.fullmatch(r'[0-9a-f]{8}',h)is not None,'const_int requires canonical eight lowercase hex digits')
 return t,int(h,16)
def shape(row,pc,n,fs):
 need(isinstance(row,dict)and row.get('op')in NUMERIC|OLD,'unknown typed32 opcode')
 op=row['op'];need(set(row)==COMMON|EXTRAS.get(op,set()),'wrong instruction fields for '+op)
 need(num(row['pc'])and row['pc']==pc and num(row['a'])and num(row['b']),'invalid instruction index/operands')
 need(valid_id(row['path']),'invalid source path')
 a,b=row['a'],row['b']
 if op in NUMERIC:
  need(a==b==0,'typed numeric instruction reserved a/b must be zero')
  if op=='const_int':bitliteral(row['literal'])
  elif op=='int_binary':need(row['operator']in INT_BIN and row['overflow']in ('checked','wrap'),'invalid integer operator/policy')
  elif op=='bit_binary':need(row['operator']in BIT_BIN,'invalid bit operator')
  elif op=='bit_unary':need(row['operator']=='not','invalid bit unary')
  elif op=='shift':need(row['operator']in SHIFTS and row['count_policy']=='checked','unsupported shift policy/operator')
  elif op=='int_compare':need(row['operator']in CMPS,'invalid integer comparison')
  elif op=='cast_int':need(typename(row['to'])in INTS and row['mode']in ('checked','wrap'),'invalid cast target/mode')
 elif op=='const':need(a==b==0 and type(row['literal'])is bool,'old const is bool only')
 elif op in ('load','bind','unbind'):need(0<=a<n and b==0,'bad local slot')
 elif op in ('jump','jump_false'):need(b==0,'invalid jump flags')
 elif op=='end':need(a==b==0,'only single value exit')
 elif op=='call':
  need(0<=a<len(fs),'invalid function target')
  edges=row['edges'];arity=len(fs[a]['ports'])
  need(isinstance(edges,list)and all(num(x)for x in edges) and b==arity and sorted(edges)==list(range(arity)),'incomplete/duplicate stable port edges')
 elif op=='prim':
  name=row['primitive'];need(name in BOOL_PRIM and (a,b)==BOOL_PRIM[name],'invalid boolean primitive ordinal/arity')

def analyze_typed(p,target='i386'):
 if target in ('x86_64','x64'):target='amd64'
 need(target in ('i386','amd64'),'unsupported typed32 target')
 need(isinstance(p,dict)and set(p)=={'schema','entry','functions','imports'}and num(p['schema'])and p['schema']==2 and p['imports']==[],'expected closed typed32 checked IR schema2')
 fs=p['functions'];need(isinstance(fs,list)and 0<len(fs)<=64 and num(p['entry'])and 0<=p['entry']<len(fs),'invalid function table')
 ids=[]
 for j,f in enumerate(fs):
  need(isinstance(f,dict)and set(f)==FIELDS,'function metadata fields')
  need(num(f['index'])and f['index']==j and valid_id(f['id']),'invalid stable function identity')
  ids.append(f['id']);typename(f['returns'])
  need(f['type_params']==[]and f['exits']==['value']and num(f['effect_mask'])and f['effect_mask']==0 and f['may_pause'] is False and f['requires_atomic']is False,'pure single-exit scalar subset only')
  ls=f['locals'];ps=f['ports'];code=f['code']
  need(isinstance(ls,list)and isinstance(ps,list)and len(ps)<=len(ls)<=64 and all(valid_id(x)for x in ls)and len(set(ls))==len(ls),'invalid local/parameter IDs')
  need(target!='amd64' or len(ps)<=4,'first AMD64 checked ABI max four scalar ports')
  need(isinstance(code,list)and 0<len(code)<=8192,'function code bound')
  port_ids=[]
  for i,port in enumerate(ps):
   need(isinstance(port,dict)and set(port)=={'id','slot','type'}and valid_id(port['id'])and num(port['slot'])and port['slot']==i and port['id']==ls[i],'invalid stable port layout')
   typename(port['type']);port_ids.append(port['id'])
  need(port_ids==sorted(set(port_ids)),'noncanonical port order')
 need(ids==sorted(set(ids)),'noncanonical/duplicate function IDs')
 need(sum(len(f['code'])for f in fs)<=200000,'total code resource bound')
 calls=[set()for f in fs];states_all=[];peaks=[]
 for j,f in enumerate(fs):
  code=f['code'];localcount=len(f['locals'])
  for pc,row in enumerate(code):
   shape(row,pc,localcount,fs)
   if row['op']in ('jump','jump_false'):need(0<=row['a']<len(code),'jump target outside function')
   if row['op']=='call':calls[j].add(row['a'])
  pts=[typename(p['type'])for p in f['ports']]
  states={};q=deque([(0,(),tuple(pts+[None]*(localcount-len(pts))))]);peak=0
  while q:
   pc,stack,loc=q.popleft();need(0<=pc<len(code),'reachable fallthrough')
   if pc in states:
    prev,old=states[pc];need(prev==stack,'operand stack conflict at join')
    merged=[]
    for x,y in zip(old,loc):
     need(x is None or y is None or x==y,'local type conflict at join')
     merged.append(x if x==y else None)
    loc=tuple(merged)
    if loc==old:continue
   states[pc]=(stack,loc);st=list(stack);ls=list(loc)
   r=code[pc];op=r['op'];a,b=r['a'],r['b'];succ=[pc+1]
   def pop():
    need(st,'operand stack underflow');return st.pop()
   if op=='const_int':st.append(bitliteral(r['literal'])[0])
   elif op=='const':st.append('bool')
   elif op=='load':need(ls[a] in SCALAR,'load uninitialized local');st.append(ls[a])
   elif op=='bind':
    v=pop();need(ls[a]in(None,v),'local type changed without unbind');ls[a]=v
   elif op=='unbind':ls[a]=None
   elif op in ('int_binary','bit_binary','int_compare'):
    right,left=pop(),pop();need(right==left and left in INTS,'mixed/noninteger binary operand')
    st.append('bool'if op=='int_compare'else left)
   elif op=='bit_unary':
    v=pop();need(v in INTS,'bit_not expects integer');st.append(v)
   elif op=='shift':
    count,v=pop(),pop();need(count=='u32'and v in INTS,'shift count must be u32 and value integer')
    need(r['operator']!='ashr'or v=='i32','ashr requires signed i32');st.append(v)
   elif op=='cast_int':
    need(pop()in INTS,'integer cast source');st.append(typename(r['to']))
   elif op=='prim':
    need(pop()=='bool','boolean operand type')
    if r['primitive']!='not':need(pop()=='bool','boolean operand type')
    st.append('bool')
   elif op=='call':
    values=[pop()for k in range(b)][::-1];pts2=fs[a]['ports']
    need(all(values[k]==typename(pts2[edge]['type'])for k,edge in enumerate(r['edges'])),'stable port argument type mismatch')
    st.append(typename(fs[a]['returns']))
   elif op=='jump':succ=[a]
   elif op=='jump_false':need(pop()=='bool','branch requires bool');succ=[pc+1,a]
   elif op=='end':need(pop()==typename(f['returns'])and not st,'return type or stack mismatch');succ=[]
   peak=max(peak,len(stack),len(st));need(peak<=64,'operand stack bound')
   for dst in succ:q.append((dst,tuple(st),tuple(ls)))
  states_all.append(states);peaks.append(peak)
 # No recursive native machine call stack until a separate checked frame/
 # continuation resource scheme. Each target measures its own ABI stack.
 active=set();done={}
 def frame(j):
  need(j not in active,'recursive direct machine call graph unsupported')
  if j in done:return done[j]
  active.add(j);f=fs[j]
  if target=='i386':
   own=8*(len(f['locals'])+peaks[j]+1)+4
   children=[8+8*len(fs[c]['ports'])+4+frame(c)for c in calls[j]]
  else:
   own=((8*(len(f['locals'])+peaks[j]+3)+15)//16)*16+16
   children=[frame(c)for c in calls[j]]
  result=own+max(children,default=0);active.remove(j);done[j]=result;return result
 bound=max(frame(j)for j in range(len(fs)));need(bound<=4096,'direct native static stack resource bound')
 return states_all,peaks,bound

def decode_checked_ir(raw,target='i386'):
 need(isinstance(raw,(bytes,bytearray))and len(raw)<=4*1024*1024,'typed IR transport bound')
 def unique(pairs):
  d={}
  for k,v in pairs:need(k not in d,'duplicate JSON key '+k);d[k]=v
  return d
 def invalid(x):raise Reject('E_TYPED_IR: invalid JSON constant '+x)
 p=json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)
 return p,analyze_typed(p,target)

def emit_numeric(c,ins,types,operand_disp_fn,prefix,target):
 """Emit one typed numeric op into existing direct Code API.

 The caller owns exact tick, all control/ABI and error labels. Returns
 False for non-numeric op (caller must handle or explicitly refuse).
 """
 op=ins['op']
 if op not in NUMERIC:return False
 from x86_operands import X86,R,I,Mem
 if target in ('x86_64','x64'):target='amd64'
 need(target in ('i386','amd64'),'numeric target unsupported')
 mode=32 if target=='i386'else 64
 enc=X86(mode);eax,ecx,edx=R(0),R(1),R(2);al,cl=R(0,8),R(1,8);base=R(5,mode)
 def emit(*seq):
  for obj in seq:
   need(not obj.fixups,'unexpected external numeric relocation');c.out(obj.data)
 def mem(k,bits=32,delta=0):return Mem(bits,base,disp=operand_disp_fn(k)+delta)
 def load(k,r=eax):emit(enc.mov(r,mem(k)))
 def store(k):
  if mode==32:emit(enc.mov(mem(k),eax),enc.mov(mem(k,delta=4),I(0)))
  else:emit(enc.mov(mem(k,64),R(0,64)))
 def fail(cc,label):c.cond(cc,prefix+label)
 h=len(types)
 if op=='const_int':
  _,bits=bitliteral(ins['literal']);emit(enc.mov(eax,I(bits)));store(h);return True
 if op=='bit_unary':
  need(h>=1,'numeric emitter stack underflow');load(h-1);emit(enc.unary('not',eax));store(h-1);return True
 if op=='cast_int':
  need(h>=1,'numeric emitter stack underflow');load(h-1)
  if ins['mode']=='checked'and types[-1]!=typename(ins['to']):
   emit(enc.binary('cmp',eax,I(0)));fail('88','overflow') # high bit means outside other domain
  store(h-1);return True
 need(h>=2,'numeric emitter binary stack underflow')
 k=h-2;lhs=types[k];rhs=types[k+1];signed=lhs=='i32';name=ins['operator'];load(k)
 if op=='bit_binary':emit(enc.binary(name,eax,mem(h-1)))
 elif op=='shift':
  load(h-1,ecx);emit(enc.binary('cmp',ecx,I(31)));fail('87','bounds') # unsigned above
  emit(enc.shift({'shl':'shl','lshr':'shr','ashr':'sar'}[name],eax,cl,dynamic_count_checked=True))
 elif op=='int_compare':
  emit(enc.binary('cmp',eax,mem(h-1)))
  condition=name if name in ('eq','ne')else ('s'if signed else'u')+name
  emit(enc.setcc(condition,al),enc.extend(eax,al,False))
 elif op=='int_binary':
  checked=ins['overflow']=='checked'
  if name in ('add','sub'):
   emit(enc.binary(name,eax,mem(h-1)))
   if checked:fail('80'if signed else '82','overflow')
  elif name=='mul':
   if not checked or signed:
    emit(enc.imul_low(eax,mem(h-1)))
    if checked:fail('80','overflow')
   else:
    emit(enc.accumulator_mul(mem(h-1),signed=False),enc.binary('cmp',edx,I(0)));fail('85','overflow')
  else:
   load(h-1,ecx);emit(enc.binary('cmp',ecx,I(0)));fail('84','divzero')
   if signed:
    # Avoid hardware #DE for min/-1 even when mathematical remainder is 0.
    normal,finished=c.gensym(),c.gensym()
    emit(enc.binary('cmp',eax,I(0x80000000)));c.cond('85',normal)
    emit(enc.binary('cmp',ecx,I(0xffffffff)));c.cond('85',normal)
    if name=='mod':emit(enc.mov(eax,I(0)));c.jmp(finished)
    elif checked:c.jmp(prefix+'overflow')
    else:c.jmp(finished) # eax already canonical min bit pattern
    c.label(normal);emit(enc.accumulator_sign_extend(32),enc.accumulator_div(ecx,signed=True,prechecked=True))
    if name=='mod':emit(enc.mov(eax,edx))
    c.label(finished)
   else:
    emit(enc.mov(edx,I(0)),enc.accumulator_div(ecx,signed=False,prechecked=True))
    if name=='mod':emit(enc.mov(eax,edx))
 store(k);return True
