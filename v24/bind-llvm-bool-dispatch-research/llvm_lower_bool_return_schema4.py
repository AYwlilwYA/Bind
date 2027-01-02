"""Prospective exact checked signed-i64 arithmetic call-DAG LLVM lowering (source-only).
No source evaluation, expected values, host grants, or current authority. Caller must obtain genuine original check/translate/check-ir.
"""
import hashlib,json,pathlib,sys
H=lambda b:hashlib.sha256(b).hexdigest()
root=pathlib.Path(sys.argv[1]).resolve();expected=sys.argv[2];raw=pathlib.Path('checked.json').read_bytes()
assert H(raw)==expected
ck=json.load(open('check-ir.json'))
assert ck['ok'] is True and ck['independent_transport_verified'] is True and ck['revision']==1 and ck['effect_mask']==0 and ck['requires_atomic'] is False and ck['may_pause'] is False and ck['checked_ir_sha256']==ck['checked_ir_raw_sha256']==ck['input_raw_sha256']==expected and ck['input_schema']==4 and ck['source_kind']=='checked_ir_only' and ck['source_sha256']is None and ck['source_schema']is None
abi=root/'bind-native-scalar-next/src/abi64.py';mixed=root/'bind-native-mixed-next/src/mixed_admission.py'
assert H(abi.read_bytes())=='fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a'
assert mixed.resolve()==mixed and H(mixed.read_bytes())=='79cdfaad72f00de888b1988261c5e07437b34d3b2c6058a84f8cd70c8558c41b'
assert abi.resolve()==abi
sys.path.insert(0,str(abi.parent));sys.path.insert(0,str(mixed.parent))
import mixed_admission,abi64
assert pathlib.Path(mixed_admission.__file__)==mixed and pathlib.Path(abi64.__file__)==abi
from mixed_admission import decode_checked_ir,typename,bitliteral
assert len(sys.argv)==3 and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
p,(states_all,peaks,bound)=decode_checked_ir(raw,'amd64')
assert p['schema']==4 and set(p)=={'schema','entry','functions','imports'} and p['imports']==[]
fs=p['functions'];entry=p['entry']
assert 2<=len(fs)<=8 and sum(len(f['code']) for f in fs)<=1024 and all(len(f['ports'])<=6 for f in fs)
# The independent verifier proved no recursive call graph and typed stable port edges.
# Independently enforce all entries reachable from the chosen root and static depth.
calls=[{r['a'] for r in f['code'] if r['op']=='call'}for f in fs]
seen=set()
def depth(j,active):
 assert j not in active;seen.add(j)
 return 1+max((depth(k,active|{j}) for k in calls[j]),default=0)
d=depth(entry,set());assert d<=8 and len(seen)==len(fs)
for j,f in enumerate(fs):assert set(states_all[j])==set(range(len(f['code'])))
# Separate initial signed-i64 scope. No legacy schema fallback, no external calls, no cast/shift/wrap.
# Independent research scope: only a closed all-bool-return predicate DAG,
# signed-i64 input carriers, and original typed LT/call/return operations.
assert all(typename(f['returns'])=='bool' for f in fs),'research closed bool returns only'
assert all(r['op'] in ('load','int_compare','call','end') for f in fs for r in f['code']),'research predicate operations only'
assert 1<=len(fs[entry]['ports'])<=4 and typename(fs[entry]['returns'])=='bool' and all(typename(x['type'])=='i64' for x in fs[entry]['ports']),'signed DAG predicate root ABI'
for j,f in enumerate(fs):
 if j!=entry:assert 1<=len(f['ports'])<=3 and typename(f['returns'])=='bool' and all(typename(x['type'])=='i64' for x in f['ports']),'signed DAG callee ABI'
 for pc,r in enumerate(f['code']):
  op=r['op'];st,loc=states_all[j][pc]
  assert all(t in ('i64','bool',None) for t in (*st,*loc))
  if op=='const_int':assert bitliteral(r['literal'])[0]=='i64','unsupported literal at '+r['path']
  elif op=='load':assert loc[r['a']]=='i64','unsupported load at '+r['path']
  elif op=='bind':assert st[-1]=='i64','unsupported bind at '+r['path']
  elif op=='int_binary':assert r['overflow']=='checked' and st[-2:]==('i64','i64') and r['operator'] in ('add','sub','mul','div','mod'),'unsupported integer variant at '+r['path']
  elif op=='int_compare':assert r['operator']=='lt' and st[-2:]==('i64','i64'),'unsupported comparison at '+r['path']
  else:assert op in ('call','jump','jump_false','end'),'unsupported operation at '+r['path']
sym='bind_'+H(fs[entry]['id'].encode())[:24]
width={'i32':32,'u32':32,'i64':64,'u64':64,'u8':8,'bool':1}
L=['target triple = "x86_64-unknown-linux-gnu"'];proof=[]
def emit(s):L.append(s)
def local(n):return f'%l{n}'
def stack(n):return f'%s{n}'
def typ(n,t):return f'i{width[t]}'
def fnname(j):return f'@closed_{j}'
def argspec(f):return ', '.join(['ptr %out','ptr %fuel',*(f'i64 %arg{i}'for i in range(len(f['ports'])))])
rootf=fs[entry]
# Only exposed root owns caller carrier/pointer checks. Each private callee gets
# checker-proved canonical i64 carriers and a distinct stack scratch output.
emit(f'define i32 @{sym}({argspec(rootf)}) {{')
for line in ('entry:',' %ap = ptrtoint ptr %out to i64',' %bp = ptrtoint ptr %fuel to i64',' %a0 = and i64 %ap, 7',' %b0 = and i64 %bp, 3',' %an = icmp eq i64 %ap, 0',' %bn = icmp eq i64 %bp, 0',' %aa = icmp ne i64 %a0, 0',' %ba = icmp ne i64 %b0, 0',' %same = icmp eq i64 %ap, %bp',' %a4 = add i64 %ap, 4',' %half = icmp eq i64 %a4, %bp',' %q0 = or i1 %an, %bn',' %q1 = or i1 %aa, %ba',' %q2 = or i1 %same, %half',' %q3 = or i1 %q0, %q1',' %bad0 = or i1 %q3, %q2'):emit(line)
last='%bad0'
for i,port in enumerate(rootf['ports']):
 w=width[typename(port['type'])]
 if w<64:
  emit(f' %too{i} = icmp ugt i64 %arg{i}, {(1<<w)-1}')
  emit(f' %bad{i+1} = or i1 {last}, %too{i}');last=f'%bad{i+1}'
emit(f' br i1 {last}, label %badarg, label %go')
emit('badarg:');emit(' ret i32 3');emit('go:')
callargs=', '.join(['ptr %out','ptr %fuel',*(f'i64 %arg{i}'for i in range(len(rootf['ports'])))])
emit(f' %status = call i32 {fnname(entry)}({callargs})');emit(' ret i32 %status');emit('}')
for j,f in enumerate(fs):
 emit(f'define internal i32 {fnname(j)}({argspec(f)}) {{');emit('entry:')
 for i in range(len(f['locals'])):emit(f' {local(i)} = alloca i64, align 8')
 for i in range(peaks[j]):emit(f' {stack(i)} = alloca i64, align 8')
 if calls[j]:emit(' %childout = alloca i64, align 8')
 for i in range(len(f['ports'])):emit(f' store i64 %arg{i}, ptr {local(i)}, align 8')
 emit(' br label %tick0');emit('budget:');emit(' ret i32 2');emit('overflow:');emit(' ret i32 1');emit('divzero:');emit(' ret i32 4')
 for pc,r in enumerate(f['code']):
  st,loc=states_all[j][pc];n=len(st);op=r['op'];a=r['a'];prefix=f'%v{pc}'
  proof.append({'function_index':j,'function_id':f['id'],'pc':pc,'path':r['path'],'op':op,'stack_before':st,'tick':'volatile load/check/store'})
  emit(f'tick{pc}:');emit(f' %fuel{pc} = load volatile i32, ptr %fuel, align 4');emit(f' %zero{pc} = icmp eq i32 %fuel{pc}, 0');emit(f' br i1 %zero{pc}, label %budget, label %op{pc}');emit(f'op{pc}:');emit(f' %dec{pc} = sub i32 %fuel{pc}, 1');emit(f' store volatile i32 %dec{pc}, ptr %fuel, align 4')
  seq=[0]
  def new():seq[0]+=1;return prefix+'_'+str(seq[0])
  def val(line):v=new();emit(f' {v} = {line}');return v
  def load(k):assert 0<=k<n;return val(f'load i64, ptr {stack(k)}, align 8')
  def store(k,v):assert 0<=k<peaks[j];emit(f' store i64 {v}, ptr {stack(k)}, align 8')
  def narrow(v,w):
   if w==64:return v
   return val(f'trunc i64 {v} to i{w}')
  def canonical(v,w):
   if w==64:return v
   return val(f'zext i{w} {v} to i64')
  if op=='const_int':t,v=bitliteral(r['literal']);store(n,str(v))
  elif op=='const':v=r['literal'];store(n,str(int(v)&((1<<64)-1)))
  elif op=='load':store(n,val(f'load i64, ptr {local(a)}, align 8'))
  elif op=='bind':v=load(n-1);emit(f' store i64 {v}, ptr {local(a)}, align 8')
  elif op in ('unbind','pop'):pass # checker proves future loads initialized; ticks preserved.
  elif op=='dup':store(n,load(n-1))
  elif op in ('int_binary','int_compare','bit_binary','bit_unary'):
   unary=op=='bit_unary';t=st[-1];assert t!='bool';w=width[t];signed=t.startswith('i')
   left=narrow(load(n-(1 if unary else 2)),w)
   right=None if unary else narrow(load(n-1),w)
   dst=n-(1 if unary else 2);operator=r['operator']
   if op=='int_compare':
    pred={'eq':'eq','ne':'ne','lt':'slt' if signed else 'ult','le':'sle' if signed else 'ule','gt':'sgt' if signed else 'ugt','ge':'sge' if signed else 'uge'}[operator]
    store(dst,canonical(val(f'icmp {pred} i{w} {left}, {right}'),1))
   elif op=='bit_unary':assert operator=='not';store(dst,canonical(val(f'xor i{w} {left}, {(1<<w)-1}'),w))
   elif op=='bit_binary':assert operator in ('and','or','xor');store(dst,canonical(val(f'{operator} i{w} {left}, {right}'),w))
   elif r['overflow']=='wrap':
    assert operator in ('add','sub','mul');store(dst,canonical(val(f'{operator} i{w} {left}, {right}'),w))
   elif operator in ('div','mod'):
    assert t=='i64' and r['overflow']=='checked'
    zero=val(f'icmp eq i64 {right}, 0')
    emit(f' br i1 {zero}, label %divzero, label %divcheck{pc}');emit(f'divcheck{pc}:')
    ismin=val(f'icmp eq i64 {left}, -9223372036854775808')
    isnegone=val(f'icmp eq i64 {right}, -1');special=val(f'and i1 {ismin}, {isnegone}')
    if operator=='div':
     emit(f' br i1 {special}, label %overflow, label %divsafe{pc}');emit(f'divsafe{pc}:')
     store(dst,val(f'sdiv i64 {left}, {right}'))
    else:
     # LLVM srem INT_MIN,-1 is not executed; Bind mathematical remainder is zero.
     emit(f' br i1 {special}, label %modspecial{pc}, label %modsafe{pc}');emit(f'modspecial{pc}:');emit(f' br label %moddone{pc}')
     emit(f'modsafe{pc}:');rem=val(f'srem i64 {left}, {right}');emit(f' br label %moddone{pc}')
     emit(f'moddone{pc}:');store(dst,val(f'phi i64 [ 0, %modspecial{pc} ], [ {rem}, %modsafe{pc} ]'))
   else:
    assert r['overflow']=='checked' and operator in ('add','sub','mul')
    ww=2*w;ext='sext' if signed else 'zext'
    x=val(f'{ext} i{w} {left} to i{ww}');y=val(f'{ext} i{w} {right} to i{ww}');wide=val(f'{operator} i{ww} {x}, {y}')
    if signed:
     lo=val(f'icmp slt i{ww} {wide}, {-1<<(w-1)}');hi=val(f'icmp sgt i{ww} {wide}, {(1<<(w-1))-1}');bad=val(f'or i1 {lo}, {hi}')
    else:bad=val(f'icmp ugt i{ww} {wide}, {(1<<w)-1}')
    emit(f' br i1 {bad}, label %overflow, label %safe{pc}');emit(f'safe{pc}:')
    store(dst,canonical(val(f'trunc i{ww} {wide} to i{w}'),w))
  elif op=='call':
   proof[-1]['target_index']=a;proof[-1]['stable_port_edges']=r['edges']
   target=a;arity=r['b'];vs=[load(n-arity+k)for k in range(arity)];ordered=[None]*arity
   for v,e in zip(vs,r['edges']):assert ordered[e]is None;ordered[e]=v
   assert all(v is not None for v in ordered)
   actual=', '.join(['ptr %childout','ptr %fuel',*(f'i64 {v}'for v in ordered)])
   status=val(f'call i32 {fnname(target)}({actual})');good=val(f'icmp eq i32 {status}, 0')
   emit(f' br i1 {good}, label %childok{pc}, label %childfail{pc}');emit(f'childfail{pc}:');emit(f' ret i32 {status}');emit(f'childok{pc}:')
   store(n-arity,val('load i64, ptr %childout, align 8'))
  elif op=='jump':emit(f' br label %tick{a}');continue
  elif op=='jump_false':
   c=val(f'icmp ne i64 {load(n-1)}, 0');emit(f' br i1 {c}, label %tick{pc+1}, label %tick{a}');continue
  elif op=='end':
   v=load(n-1);emit(f' store i64 {v}, ptr %out, align 8');emit(' ret i32 0');continue
  else:raise ValueError('unsupported checked opcode '+op+' at '+r['path'])
  assert pc+1 in states_all[j];emit(f' br label %tick{pc+1}')
 emit('}')
assert len(proof)==sum(len(f['code'])for f in fs)
pathlib.Path('input.ll').write_text('\n'.join(L)+'\n')
pathlib.Path('lower-proof.json').write_text(json.dumps({'scope':'detached_pure_checked_bool_return_schema4_call_dag_research','ir_sha256':expected,'symbol':sym,'entry':entry,'static_max_depth':d,'independent_original_static_stack_bound':bound,'ops':proof},sort_keys=True,separators=(',',':'))+'\n')
