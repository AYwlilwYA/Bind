"""Independent strict schema5 scalar AMD64 direct-target subset verifier.

Canonical signature aliases i64/bool, full unsigned u64 and narrow i32/u32/u8.
Existing fixed-width literal/cast descriptor is retained. Internal carriers
are exact 64-bit patterns; u8/i32/u32/Bool are zero-extended bit carriers.
No source checker or graph reconstruction here; consume actual Bind
compiler checked IR. No VM evaluation or ELF writer. The shared whole
program encoder owns ticks, labels, control, ABI frames and artifact link.
"""
from collections import deque
import json,re
from abi64 import MAX_PORTS,stack_bytes

SCALAR={'u8','i32','u32','u64','i64','bool'};INTS={'u8','i32','u32','u64','i64'}
INT_BIN={'add','sub','mul','div','mod'}
BIT_BIN={'and','or','xor'}
CMPS={'eq','ne','lt','le','gt','ge'}
SHIFTS={'shl','lshr','ashr'}
NUMERIC={'const_int','int_binary','bit_binary','bit_unary','shift','int_compare','cast_int'}
OLD={'const','load','bind','unbind','dup','pop','prim','call','jump','jump_false','end'}
FIELDS={'id','index','ports','locals','returns','exits','type_params','effect_mask','requires_atomic','may_pause','code'}
COMMON={'pc','op','a','b','path'}
EXTRAS={'const':{'literal'},'const_int':{'literal'},'int_binary':{'operator','overflow'},'bit_binary':{'operator'},
        'bit_unary':{'operator'},'shift':{'operator','count_policy'},'int_compare':{'operator'},
        'cast_int':{'to','mode'},'call':{'edges'},'prim':{'primitive'}}
BOOL_PRIM={'and':(11,2),'or':(12,2),'not':(13,1)}
LEGACY_PRIM={n:(i,2) for i,n in enumerate(('add','sub','mul','div','mod','eq','ne','lt','le','gt','ge'))}|{'select':(14,3)}
class Reject(ValueError):pass
def need(ok,message):
 if not ok:raise Reject('E_TYPED_IR: '+message)
def num(x):return type(x)is int
def typename(t):
 if t in ('bool','i64'):return t
 need(isinstance(t,dict)and set(t)=={'kind','bits','signed'}and t['kind']=='int' and num(t['bits'])and t['bits']in (8,32,64) and type(t['signed'])is bool,'noncanonical scalar descriptor')
 need(t['bits']!=8 or not t['signed'],'signed byte excluded from this scope')
 return ('i'if t['signed']else'u')+str(t['bits'])
def signature_type(t):
 v=typename(t)
 need(v not in ('i64','bool')or type(t)is str,'schema5 signature must use alias')
 return v
def descriptor(t):
 need(type(t)is dict,'fixed-width literal/cast descriptor required')
 return typename(t)
def valid_id(x):return isinstance(x,str)and 0<len(x.encode('utf-8'))<=4096 and '\x00'not in x
def bitliteral(x):
 need(isinstance(x,dict)and set(x)=={'type','bits_hex'},'invalid const_int literal')
 t=descriptor(x['type']);need(t in INTS,'const_int requires integer type')
 h=x['bits_hex'];need(isinstance(h,str)and re.fullmatch(r'[0-9a-f]{16}' if t in ('i64','u64') else r'[0-9a-f]{8}' if t in ('i32','u32') else r'[0-9a-f]{2}',h)is not None,'noncanonical fixed-width hex literal')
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
  elif op=='cast_int':need(descriptor(row['to'])in INTS and row['mode']in ('checked','wrap'),'invalid cast target/mode')
 elif op=='const':need(a==b==0 and (type(row['literal'])is bool or num(row['literal']) and -(1<<63)<=row['literal']<(1<<63)),'old const is bool or i64 only')
 elif op in ('load','bind','unbind'):need(0<=a<n and b==0,'bad local slot')
 elif op in ('jump','jump_false'):need(b==0,'invalid jump flags')
 elif op in ('dup','pop','end'):need(a==b==0,'invalid reserved fields or exit')
 elif op=='call':
  need(0<=a<len(fs),'invalid function target')
  edges=row['edges'];arity=len(fs[a]['ports'])
  need(isinstance(edges,list)and all(num(x)for x in edges) and b==arity and sorted(edges)==list(range(arity)),'incomplete/duplicate stable port edges')
 elif op=='prim':
  name=row['primitive'];need(name in (BOOL_PRIM|LEGACY_PRIM) and (a,b)==(BOOL_PRIM|LEGACY_PRIM)[name],'invalid scalar primitive ordinal/arity')

def analyze_typed(p,target='i386'):
 if target in ('x86_64','x64'):target='amd64'
 need(target=='amd64','mixed scalar direct supports AMD64 only')
 need(isinstance(p,dict)and set(p)=={'schema','source_schema','entry','functions','imports','constraints','atomic_regions'}and type(p['schema'])is int and p['schema']==5 and type(p['source_schema'])is int and p['source_schema']==1 and p['imports']==p['constraints']==p['atomic_regions']==[],'expected closed pure schema5 checked IR without guards/atomic/imports')
 fs=p['functions'];need(isinstance(fs,list)and 0<len(fs)<=64 and num(p['entry'])and 0<=p['entry']<len(fs),'invalid function table')
 ids=[]
 for j,f in enumerate(fs):
  need(isinstance(f,dict)and set(f)==FIELDS,'function metadata fields')
  need(num(f['index'])and f['index']==j and valid_id(f['id']),'invalid stable function identity')
  ids.append(f['id']);signature_type(f['returns'])
  need(f['type_params']==[]and f['exits']==['value']and num(f['effect_mask'])and f['effect_mask']==0 and f['may_pause'] is False and f['requires_atomic']is False,'pure single-exit scalar subset only')
  ls=f['locals'];ps=f['ports'];code=f['code']
  need(isinstance(ls,list)and isinstance(ps,list)and len(ps)<=len(ls)<=64 and all(valid_id(x)for x in ls)and len(set(ls))==len(ls),'invalid local/parameter IDs')
  need(len(ps)<=(MAX_PORTS if target=='amd64' else 4),'target scalar ABI port bound')
  need(isinstance(code,list)and 0<len(code)<=8192,'function code bound')
  port_ids=[]
  for i,port in enumerate(ps):
   need(isinstance(port,dict)and set(port)=={'id','slot','type'}and valid_id(port['id'])and num(port['slot'])and port['slot']==i and port['id']==ls[i],'invalid stable port layout')
   signature_type(port['type']);port_ids.append(port['id'])
  need(port_ids==sorted(set(port_ids)),'noncanonical port order')
 need(ids==sorted(set(ids)),'noncanonical/duplicate function IDs')
 need(sum(len(f['code'])for f in fs)<=200000,'total code resource bound')
 calls=[set()for f in fs];states_all=[];peaks=[]
 for j,f in enumerate(fs):
  code=f['code'];localcount=len(f['locals'])
  for pc,row in enumerate(code):
   shape(row,pc,localcount,fs)
   if row['op']in ('jump','jump_false'):need(0<=row['a']<len(code) or (row['op']=='jump' and row['a']==len(code)),'jump target outside function')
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
   elif op=='const':st.append('bool' if type(r['literal']) is bool else 'i64')
   elif op=='load':need(ls[a] in SCALAR,'load uninitialized local');st.append(ls[a])
   elif op=='bind':
    v=pop();need(ls[a]in(None,v),'local type changed without unbind');ls[a]=v
   elif op=='unbind':ls[a]=None
   elif op=='dup':need(st,'dup empty stack');st.append(st[-1])
   elif op=='pop':pop()
   elif op in ('int_binary','bit_binary','int_compare'):
    right,left=pop(),pop();need(right==left and left in INTS,'mixed/noninteger binary operand')
    st.append('bool'if op=='int_compare'else left)
   elif op=='bit_unary':
    v=pop();need(v in INTS,'bit_not expects integer');st.append(v)
   elif op=='shift':
    count,v=pop(),pop();need(count=='u32'and v in INTS,'shift count must be u32 and value integer')
    need(r['operator']!='ashr'or v in ('i32','i64'),'ashr requires a signed integer');st.append(v)
   elif op=='cast_int':
    need(pop()in INTS,'integer cast source');st.append(typename(r['to']))
   elif op=='prim':
    k=r['primitive']
    if k in BOOL_PRIM:
     need(pop()=='bool','boolean operand type')
     if k!='not':need(pop()=='bool','boolean operand type')
     st.append('bool')
    elif k=='select':
     no,yes,cond=pop(),pop(),pop();need(no==yes and cond=='bool','select type mismatch');st.append(yes)
    else:
     right,left=pop(),pop();need(right==left and (k in ('eq','ne') or left=='i64'),'legacy primitive types')
     st.append('i64' if k in INT_BIN else 'bool')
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
   children=[stack_bytes(len(fs[c]['ports']))+frame(c)for c in calls[j]]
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
