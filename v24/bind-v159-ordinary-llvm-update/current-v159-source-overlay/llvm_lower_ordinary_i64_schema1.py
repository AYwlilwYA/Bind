"""Actual ordinary checked schema1 -> LLVM signed i64 scalar DAG.
The input remains exact original checked graph IR; no re-encoding as schema4.
The original independent check-ir receipt must be from the actual current revision.
"""
import hashlib,json,pathlib,sys
H=lambda b:hashlib.sha256(b).hexdigest()
assert len(sys.argv)==4 and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
root=pathlib.Path(sys.argv[1]).resolve();expected=sys.argv[2];revision=int(sys.argv[3])
raw=pathlib.Path('checked.json').read_bytes()
assert 0<revision<2**63 and H(raw)==expected and len(raw)<=1<<20
ck=json.loads(pathlib.Path('check-ir.json').read_bytes())
assert ck['ok'] is True and ck['independent_transport_verified'] is True and ck['revision']==revision and ck['effect_mask']==0 and ck['requires_atomic'] is False and ck['may_pause'] is False and ck['checked_ir_sha256']==ck['checked_ir_raw_sha256']==ck['input_raw_sha256']==expected and ck['input_schema']==1 and ck['source_kind']=='checked_ir_only' and ck['source_sha256'] is None and ck['source_schema'] is None
base=root/'bind-native-scalar-next/src';old=root/'bind-freestanding-i386-probe/src'
pins={base/'abi64.py':'fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a',
 base/'legacy_admission.py':'2d9e774eddbda0784710c0250f36cdb0a95abe6070e877f53507b535d8ef0b5f',
 old/'i386.py':'ffcccc3fc779c729c2b44d8ceef1d0eb38bed7f0937ad5858883b92a2ac0fd36'}
for q,h in pins.items():assert q.resolve()==q and q.is_file() and H(q.read_bytes())==h
sys.path.insert(0,str(old));sys.path.insert(0,str(base))
import legacy_admission,abi64,i386
assert pathlib.Path(legacy_admission.__file__)==base/'legacy_admission.py' and pathlib.Path(abi64.__file__)==base/'abi64.py' and pathlib.Path(i386.__file__)==old/'i386.py'
def unique(xs):
 d={}
 for k,v in xs:assert k not in d;d[k]=v
 return d
p=json.loads(raw,object_pairs_hook=unique)
assert type(p)is dict and set(p)=={'schema','entry','functions','imports'} and type(p['schema'])is int and p['schema']==1 and p['imports']==[]
fs=p['functions'];entry=p['entry']
assert type(entry)is int and 0<=entry<len(fs) and 1<=len(fs)<=5 and sum(len(f['code'])for f in fs)<=1024
assert ck['entry']==fs[entry]['id'] and ck['functions']==len(fs)
assert [(q['id'],q['type'])for q in ck['ports']]==[(q['id'],q['type'])for q in fs[entry]['ports']] and ck['returns']==fs[entry]['returns']=='i64'
states_all,peaks,bound=legacy_admission.analyze(p)
calls=[{r['a']for r in f['code']if r['op']=='call'}for f in fs];seen=set()
def depth(j,active):
 assert j not in active;seen.add(j)
 return 1+max((depth(k,active|{j})for k in calls[j]),default=0)
d=depth(entry,set());assert d<=5 and len(seen)==len(fs) and 0<bound<=4096
for j,f in enumerate(fs):
 assert 1<=len(f['ports'])<=(4 if j==entry else 3) and f['returns']=='i64' and all(q['type']=='i64'for q in f['ports'])
 assert set(states_all[j])==set(range(len(f['code']))),'first optimizer requires all validated instructions reachable'
 for pc,r in enumerate(f['code']):
  op=r['op'];st,loc=states_all[j][pc]
  assert all(t in ('i64','bool',None)for t in (*st,*loc))
  if op=='const':assert type(r['literal'])is int and -(1<<63)<=r['literal']<(1<<63)
  elif op=='load':assert loc[r['a']] in ('i64','bool')
  elif op=='bind':assert st[-1] in ('i64','bool')
  elif op=='prim':
   assert r['primitive'] in ('add','sub','mul','lt','le','gt','ge','eq','ne') and st[-2:]==('i64','i64'),'unsupported ordinary primitive '+r['path']
  else:assert op in ('call','jump','jump_false','end'),'unsupported ordinary opcode '+r['path']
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
 w=width[port['type']]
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
 emit(' br label %tick0');emit('budget:');emit(' ret i32 2');emit('overflow:');emit(' ret i32 1')
 for pc,r in enumerate(f['code']):
  st,loc=states_all[j][pc];n=len(st);op=r['op'];a=r['a'];prefix=f'%v{pc}'
  proof.append({'function_index':j,'function_id':f['id'],'pc':pc,'path':r['path'],'op':op,'primitive':r.get('primitive'),'stack_before':st,'tick':'volatile load/check/store'})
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
  if op=='const':store(n,str(r['literal']&((1<<64)-1)))
  elif op=='load':store(n,val(f'load i64, ptr {local(a)}, align 8'))
  elif op=='bind':v=load(n-1);emit(f' store i64 {v}, ptr {local(a)}, align 8')
  elif op=='prim':
   left=load(n-2);right=load(n-1);operator=r['primitive'];dst=n-2
   if operator in ('lt','le','gt','ge','eq','ne'):
    pred={'lt':'slt','le':'sle','gt':'sgt','ge':'sge','eq':'eq','ne':'ne'}[operator]
    store(dst,canonical(val(f'icmp {pred} i64 {left}, {right}'),1))
   else:
    assert operator in ('add','sub','mul')
    x=val(f'sext i64 {left} to i128');y=val(f'sext i64 {right} to i128');wide=val(f'{operator} i128 {x}, {y}')
    lo=val(f'icmp slt i128 {wide}, {-1<<63}');hi=val(f'icmp sgt i128 {wide}, {(1<<63)-1}');bad=val(f'or i1 {lo}, {hi}')
    emit(f' br i1 {bad}, label %overflow, label %safe{pc}');emit(f'safe{pc}:')
    store(dst,val(f'trunc i128 {wide} to i64'))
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
pathlib.Path('lower-proof.json').write_text(json.dumps({'scope':'accepted_pure_checked_ordinary_i64_schema1_call_dag','ir_sha256':expected,'revision':revision,'symbol':sym,'entry':entry,'static_max_depth':d,'independent_original_static_stack_bound':bound,'ops':proof},sort_keys=True,separators=(',',':'))+'\n')
