"""Source-only conservative same-type storage coalescing proof.
No C emission/program execution, no typed graph mutation, no resource cap changes.
Retain all original writes and argument/result values; only distinct names
with disjoint live intervals may share a fixed typed C local."""
import pathlib,sys,hashlib,json,collections,itertools
P=pathlib.Path
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(can(x)).hexdigest()
def analyze(Q,E,f,pf,sig):
 """Exact existing render names, actual CFG; all stack-active values and
 simultaneous uses/defs interfere, even if an optimizer could prove dead."""
 params=set(k for k,t in sig[0]);param_names={E.slot(k)for k in params}
 ty={E.slot(k):t for k,t in pf['slottypes'].items()};states=pf['states'];post=pf['post'];pcs=sorted(states)
 for pc in pcs:
  for facts in (states[pc][0],post[pc][0]):
   for i,x in enumerate(facts):
    n=E.stack(i,x[0]);need(ty.get(n,x[0])==x[0],'typed temp identity collision');ty[n]=x[0]
 U={};D={};S={};active={};call_controls=[]
 for pc in pcs:
  z=f['code'][pc];op=z['op'];a,b=z['a'],z['b'];pre=states[pc][0];out=post[pc][0]
  pn=[E.stack(i,t[0])for i,t in enumerate(pre)];on=[E.stack(i,t[0])for i,t in enumerate(out)]
  uses=set();defs=set();succ={pc+1}
  def popped(n):
   need(type(n)is int and 0<=n<=len(pn),'exact typed operand depth')
   return pn[-n:]if n else []
  def push():
   need(on,'actual result slot');return on[-1]
  if op in ('const','const_int'):defs.add(push())
  elif op=='load':
   need(states[pc][1][a]is not None and ty[E.slot(a)]==states[pc][1][a][0],'actual original Q definite local use')
   uses.add(E.slot(a));defs.add(push())
  elif op=='bind':uses.update(popped(1));defs.add(E.slot(a));need(ty[E.slot(a)]==pre[-1][0],'actual typed bind value')
  elif op in ('record','list'):uses.update(popped(a));defs.add(push())
  elif op=='prim':
   uses.update(popped(b));defs.add(push())
   # Existing put/slice mutates only popped value temp after checked guard;
   # treat all operands/result as simultaneous, including memmove lifetime.
  elif op in ('int_binary','int_compare','bit_binary','shift'):uses.update(popped(2));defs.add(push())
  elif op=='cast_int':uses.update(popped(1));defs.add(push())
  elif op=='call':
   args=popped(b);uses.update(args);defs.add(push())
   need(len(args)==len(z['edges'])and sorted(z['edges'])==list(range(b)),'original ordered static call complete')
   call_controls.append({'pc':pc,'callee_index':a,'ordered_edges':z['edges'],'arg_names':args,'result_name':push(),'same_original_name_only':push()in args})
  elif op=='jump':succ={a}
  elif op=='jump_false':uses.update(popped(1));succ={pc+1,a}
  elif op=='end':uses.update(popped(1));succ=set()
  else:raise ValueError('unsupported actual opcode '+op)
  need(uses|defs<=set(ty)and succ<=set(pcs),'closed actual variable/control inventory')
  # All active pre/post stack temps are considered live even if dead by
  # backwards analysis; conservative no alias of simultaneous logical values.
  active[pc]=set(pn)|set(on);U[pc]=uses;D[pc]=defs;S[pc]=succ
 pred={pc:set()for pc in pcs}
 for pc,ss in S.items():
  for k in ss:pred[k].add(pc)
 li={pc:set()for pc in pcs};lo={pc:set()for pc in pcs}
 pending=collections.deque(reversed(pcs));inq=set(pcs);updates=0
 while pending:
  pc=pending.popleft();inq.remove(pc)
  out=set().union(*(li[k]for k in S[pc]))if S[pc]else set()
  inn=U[pc]|(out-D[pc])
  need(li[pc]<=inn and lo[pc]<=out,'monotone least fixed point')
  if out!=lo[pc]or inn!=li[pc]:
   lo[pc]=out;li[pc]=inn;updates+=1
   need(updates<=2*len(pcs)*max(1,len(ty)),'bounded monotone proof')
   for k in sorted(pred[pc]):
    if k not in inq:pending.append(k);inq.add(k)
 # Independently re-evaluate all static equations after least fixpoint.
 for pc in pcs:
  out=set().union(*(li[k]for k in S[pc]))if S[pc]else set()
  need(out==lo[pc] and U[pc]|(out-D[pc])==li[pc],'actual CFG liveness fixed-point equation')
 # Conservative clique: every simultaneously live, used, defined or
 # active typed stack value conflicts. Parameters stay separate regardless.
 adj={n:set()for n in ty};simultaneous={}
 for pc in pcs:
  group=li[pc]|lo[pc]|U[pc]|D[pc]|active[pc];simultaneous[pc]=group
  for x,y in itertools.combinations(sorted(group),2):adj[x].add(y);adj[y].add(x)
 # First and only allocator: same exact type coalescing, no C union/type
 # aliasing. Deterministic DSATUR by actual graph degree then lexical name.
 # Original parameter objects are never coalesced. Each original logical
 # write remains, including unused writes, as future emitter must do.
 groups=[];assigned={}
 for t in sorted(set(ty.values()),key=can):
  todo={n for n,v in ty.items()if v==t and n not in param_names};colored=[]
  while todo:
   n=min(todo,key=lambda n:(-len({assigned[x]for x in adj[n]if x in assigned}),-len(adj[n]),n))
   dest=None
   for g in colored:
    if not adj[n]&set(groups[g]['members']):dest=g;break
   if dest is None:
    dest=len(groups);groups.append({'type':t,'members':[]});colored.append(dest)
   groups[dest]['members'].append(n);assigned[n]=dest;todo.remove(n)
 need(set(assigned)==set(ty)-param_names,'complete nonparam typed storage allocation')
 for g in groups:
  for x,y in itertools.combinations(g['members'],2):need(y not in adj[x]and ty[x]==ty[y]==g['type'],'no distinct overlapping or cross-type reused members')
 # Per-PC independently verify actual simultaneity mapping injective. No
 # other liveness shortcut can authorize coalescing across this check.
 def mapped(n):return ('param',n)if n in param_names else('storage',assigned[n])
 for pc,g in simultaneous.items():need(len({mapped(n)for n in g})==len(g),'same storage for simultaneously live/operand/result names')
 for c in call_controls:
  nodes=set(c['arg_names'])|{c['result_name']};need(len({mapped(n)for n in nodes})==len(nodes),'distinct original call arguments/result not aliased')
  c['allocated_args']=[mapped(n)for n in c['arg_names']];c['allocated_result']=mapped(c['result_name'])
 original=sum(E.model_bytes(t)for t in ty.values());param_bytes=sum(E.model_bytes(ty[n])for n in param_names)
 estimate=param_bytes+sum(E.model_bytes(g['type'])for g in groups)
 need(estimate<=original,'same-type allocator must not increase accounting')
 proof={'definition_index':f['index'],'instruction_count':len(f['code']),'reachable_pcs':len(pcs),'original_variable_count':len(ty),'param_symbols':sorted(param_names),'typed_storage_groups':groups,'original_to_storage':assigned,'liveness_updates':updates,'all_original_reads_writes_retained':True,'all_actual_successor_joins_rechecked':True,'all_per_pc_simultaneous_original_names_injective':True,'no_cross_type_or_parameter_reuse':True,'nonoverlap_all_group_pairs_verified':True,'original_model_frame_bytes':original,'new_model_frame_bytes':estimate,'parameter_bytes_retained':param_bytes,'reused_groups':sum(len(g['members'])>1 for g in groups),'actual_call_argument_result_storage_controls':call_controls,'liveness_equations_sha256':sha({str(pc):[sorted(U[pc]),sorted(D[pc]),sorted(S[pc]),sorted(li[pc]),sorted(lo[pc]),sorted(active[pc])]for pc in pcs}),'interference_sha256':sha({n:sorted(v)for n,v in adj.items()})}
 return proof
