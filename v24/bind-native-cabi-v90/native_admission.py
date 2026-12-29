"""AMD64 independent subset analysis, derived from frozen i386 analyzer. Exact original IR independently checked before use. The one-past sentinel is accepted only when unreachable; worklist rejects reachable fallthrough."""
import collections
from i386 import need,num,align
from abi64 import stack_bytes
SCALAR={'i64','bool'}; COMPS={'eq','ne','lt','le','gt','ge'}
ARITH={'add','sub','mul','div','mod'}
BIN=ARITH|{'and','or'}|COMPS

# Abstract execution: per-PC operand types + definite-initialized local types.
# Every reachable jump target must agree, and all code (including unreachable)
# must meet the supported-subset structural whitelist. Independent checked IR
# validation remains mandatory. Unreachable valid scalar jumps are not emitted.
def analyze(p):
 fs=p['functions'];need(p['schema']==1 and p['imports']==[],'no imports in scalar i386 profile')
 need(0<len(fs)<=64 and num(p['entry']) and 0<=p['entry']<len(fs),'function/entry bound')
 calls=[set() for f in fs];state_maps=[];max_depth=[];supported={'const','load','bind','unbind','dup','pop','prim','call','jump','jump_false','end'}
 for j,f in enumerate(fs):
  need(f['index']==j and isinstance(f['id'],str) and isinstance(f['returns'],str) and f['returns'] in SCALAR and f['type_params']==[] and f['exits']==['value'] and f['effect_mask']==0 and not f['may_pause'] and not f['requires_atomic'],'unsupported signature/effect for '+f['id'])
  n=len(f['locals']);code=f['code'];ports=f['ports'];need(len(ports)<=n<=64 and 0<len(code)<=8192,'function resource bound')
  need(all(isinstance(x['type'],str) and x['type'] in SCALAR and x['slot']==i and f['locals'][i]==x['id'] for i,x in enumerate(ports)),'scalar stable ports only')
  for pc,i in enumerate(code):
   op=i['op'];a=i['a'];b=i['b'];need(i['pc']==pc and op in supported,'unsupported instruction '+op)
   need(num(a) and num(b),'integer instruction fields')
   if op in {'jump','jump_false'}:need(0<=a<len(code) or (op=='jump' and a==len(code)),'invalid jump')
   if op in {'load','bind','unbind'}:need(0<=a<n,'invalid local slot')
   if op=='prim':
    k=i['primitive'];need(k in BIN|{'not','select'} and b==(3 if k=='select' else 1 if k=='not' else 2),'unsupported primitive '+k)
   if op=='const':need(isinstance(i['literal'],bool) or num(i['literal']) and -(1<<63)<=i['literal']<(1<<63),'unsupported literal')
   if op=='call':
    need(0<=a<len(fs),'invalid callee');arity=len(fs[a]['ports'])
    need(b==arity and sorted(i['edges'])==list(range(arity)),'incomplete or duplicate stable ports');calls[j].add(a)
   if op=='end':need(a==0,'multi-exit unsupported')
  # Worklist: join local initialization conservatively (None if any incoming
  # path uninitialized); disagreeing known local types are rejected.
  states={};q=collections.deque([(0,(),tuple([x['type'] for x in ports]+[None]*(n-len(ports))))]);peak=0
  while q:
   pc,st,loc=q.popleft();need(0<=pc<len(code),'reachable fallthrough')
   if pc in states:
    os_,ol=states[pc];need(os_==st,'stack type/height conflict')
    merged=[]
    for x,y in zip(ol,loc):
     need(x is None or y is None or x==y,'local type conflict')
     merged.append(x if x==y else None)
    loc=tuple(merged)
    if loc==ol:continue
   states[pc]=(st,loc);peak=max(peak,len(st));need(peak<=64,'operand stack bound')
   st=list(st);loc=list(loc);i=code[pc];op=i['op'];a=i['a'];b=i['b']
   def pop():
    need(st,'stack underflow');return st.pop()
   succ=[pc+1]
   if op=='const':st.append('bool' if isinstance(i['literal'],bool) else 'i64')
   elif op=='load':need(loc[a] in SCALAR,'uninitialized local');st.append(loc[a])
   elif op=='bind':
    v=pop();need(loc[a] in (None,v),'local type changed');loc[a]=v
   elif op=='unbind':loc[a]=None
   elif op=='dup':need(st,'dup empty');st.append(st[-1])
   elif op=='pop':pop()
   elif op=='prim':
    k=i['primitive'];r=pop()
    if k=='select':
     l=pop();cond=pop();need(cond=='bool' and l==r and r in SCALAR,'select exact condition and arm types');st.append(r)
    elif k=='not':need(r=='bool','not expects bool');st.append('bool')
    else:
     l=pop()
     if k in ARITH|{'lt','le','gt','ge'}:need(l==r=='i64','i64 operand mismatch')
     elif k in ('and','or'):need(l==r=='bool','bool operand mismatch')
     else:need(l==r and l in SCALAR,'comparison type mismatch')
     st.append('i64' if k in ARITH else 'bool')
   elif op=='call':
    target=fs[a];values=[pop() for _ in range(b)][::-1]
    need(all(values[k]==target['ports'][port]['type'] for k,port in enumerate(i['edges'])),'call type mismatch')
    st.append(target['returns'])
   elif op=='jump':succ=[a]
   elif op=='jump_false':need(pop()=='bool','branch expects bool');succ=[pc+1,a]
   elif op=='end':need(pop()==f['returns'] and not st,'return stack/type mismatch');succ=[]
   for x in succ:q.append((x,tuple(st),tuple(loc)))
  state_maps.append(states);max_depth.append(peak)
 # Only finite acyclic native call stack allowed. Budget fuel prevents
 # arbitrary loop divergence, not uncontrolled recursive native stack growth.
 visited={};chain={}
 def measure(j):
  need(visited.get(j)!=1,'recursive call cycle unsupported')
  if visited.get(j)==2:return chain[j]
  visited[j]=1;f=fs[j];frame=align(8*(len(f['locals'])+max_depth[j]+3),16)+16
  child=max((stack_bytes(len(fs[c]['ports']))+measure(c) for c in calls[j]),default=0)
  chain[j]=frame+child;visited[j]=2;return chain[j]
 bound=max(measure(j) for j in range(len(fs)));need(bound<=4096,'native static stack bound')
 return state_maps,max_depth,bound
