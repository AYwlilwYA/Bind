"""Independent finite scalar-reference synthesis on a rejected detached locked draft.
Read-only original checked source/IR/Gate. No supplied repair node/ref/alternatives,
no source or authority write, no accepted result, no general data causality.
"""
from pathlib import Path
from collections import deque
import copy,hashlib,json,os,stat,importlib
from types import SimpleNamespace

SCHEMA='bind.standard-locked-scalar-ref-synthesis-v1'
HERE=Path(__file__).resolve().parent
PINNED={
 'standard_locked_workflow_goal_review':'56e6ab6274c0f81d364ad990bc9fafab52e1a556c87592cadbfcd4207c959e21',
 'standard_locked_typed_goal_review':'02fd15bcc091e115b2888bdc410bcffa4d2cbd1a515744998b25ef801fe03213',
 'standard_locked_branch_goal_review':'ebd96b69d7df8b8403f9d9a53aa917ba0ff9adcbf549696a7b125faaacc0cfee',
 'standard_direct_large':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08',
 'standard_locked_project':'bfb2f9a0907f3fa77e043e1e068c33dfefd40c3952e6e456a039df54d394c14d',
 'standard_locked_import':'c19bc2ba0e3bb6c943b57aece4a1692dc287c3545c491e390d4c88f6453cb213',
 'goal_leaf_profile':'54cdc51fe7298b7c6d03a4934b6d892e2535e802809c74271839cb6184ae6e08',
 'standard_structured_root_goal_repair':'5a6adc4d821e2b0dea56c053801288ce782dd5abf05eab1facd6c4268af3fd45',
 'standard_goal_workflow':'07c365c179799afc969834e2c8f370245214ba9f5afd5cbd7f4cb8fd95cfb087',
}
MAX_BYTES=16*1024*1024
PROFILE='standard-0.1-workbench-direct-large-locked'
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
HEX=set('0123456789abcdef')
class Refusal(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(ok,code,msg):
 if not ok:raise Refusal(code,msg)
def proof(ok,msg):need(ok,'E_UNKNOWN',msg)
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def raw(b):return hashlib.sha256(b).hexdigest()
def sha(v):return raw(canon(v))
def hexsha(v):return type(v)is str and len(v)==64 and set(v)<=HEX
def integer(v):return type(v)is int
def at(o,path):
 for k in path:o=o[k]
 return o
def parse(b):
 def pairs(rows):
  z={}
  for k,v in rows:need(k not in z,'E_INPUT','duplicate JSON key');z[k]=v
  return z
 return json.loads(b.decode('utf-8'),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(Refusal('E_INPUT','nonfinite literal')))
def save(p,v):
 p=Path(p);b=canon(v)+b'\n'
 need(len(b)<=MAX_BYTES,'E_RESOURCE','bounded private evidence')
 with p.open('xb')as f:f.write(b)
def identity(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
def capture(p,limit=MAX_BYTES):
 p=Path(p).absolute();need(p.resolve()==p,'E_INPUT','exact regular nonsymlink input required')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 with os.fdopen(fd,'rb')as f:
  a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode)and 0<=a.st_size<=limit,'E_RESOURCE','bounded regular input required')
  b=f.read(limit+1);z=os.fstat(f.fileno())
 need(len(b)==a.st_size and identity(a)==identity(z)==identity(p.lstat()),'E_STALE','exact input identity changed')
 return b,identity(a)
def path_text(owner,path):
 return '$/defs/'+owner+'/'+('/'.join(str(x).replace('~','~0').replace('/','~1')for x in path))
def closed_type(t,depth=0):
 if depth>32:return False
 if type(t)is str:return t in ('i64','text','bool','unit','any')
 if type(t)is not dict or len(t)!=1:return False
 k,v=next(iter(t.items()))
 if k in ('list','map'):return closed_type(v,depth+1)
 return k in ('record','sum')and type(v)is dict and all(type(n)is str and closed_type(x,depth+1)for n,x in v.items())
def join(a,b):
 # Conservative type abstraction, not a replacement original checker.
 if a==b:return a
 if type(a)is dict and type(b)is dict and len(a)==len(b)==1:
  k,x=next(iter(a.items()));l,y=next(iter(b.items()))
  if k==l and k in ('list','map'):return {k:join(x,y)}
  if k==l and k in ('record','sum')and set(x)==set(y):return {k:{n:join(v,y[n])for n,v in x.items()}}
 return 'any'
def ltype(v):
 if v is None:return 'unit'
 if type(v)is bool:return 'bool'
 if type(v)is int:
  proof(-2**63<=v<2**63,'literal not old i64');return 'i64'
 if type(v)is str:return 'text'
 if type(v)is list:
  t=None
  for q in v:t=ltype(q)if t is None else join(t,ltype(q))
  return {'list':t if t is not None else'any'}
 if type(v)is dict:return {'record':{k:ltype(x)for k,x in v.items()}}
 raise Refusal('E_UNKNOWN','unsupported literal carrier')
# Precise frozen existing checked primitive encodings; source path verifies
# every observed instruction against the corresponding authored operation.
PRIMS={'add':(0,2),'sub':(1,2),'lt':(7,2),'len':(15,1),'get':(16,2),'append':(17,2)}
NO_LITERAL=None
def val(t,v=NO_LITERAL):return (t,v)
def vjoin(a,b):return (join(a[0],b[0]),a[1]if a[1]==b[1]else NO_LITERAL)
def state_join(a,b):
 ae,ast=a;be,bst=b;proof(len(ast)==len(bst),'checked CFG operand stack join differs')
 # Must-definition: intersection includes entry/first loop path, not merely
 # last syntactic assignment or value from an observed later iteration.
 return (tuple(None if x is None or y is None else vjoin(x,y)for x,y in zip(ae,be)),tuple(vjoin(x,y)for x,y in zip(ast,bst)))
def infer_prim(name,values):
 types=[v[0]for v in values]
 if name in ('add','sub','lt'):
  proof(types==['i64','i64'],'arithmetic operands not definitely i64')
  return val('bool'if name=='lt'else'i64')
 if name=='len':
  proof(types[0]=='text'or type(types[0])is dict and set(types[0])&{'list','record','map'},'unknown len receiver');return val('i64')
 if name=='get':
  t,key=types;literal=values[1][1]
  proof(type(t)is dict,'unknown aggregate get type')
  if 'list'in t:proof(key=='i64','list index not definitely i64');return val(t['list'])
  if 'map'in t:proof(key=='text','map key not definitely text');return val(t['map'])
  if 'record'in t:
   proof(key=='text'and type(literal)is str and literal in t['record'],'dynamic or unknown record field');return val(t['record'][literal])
  raise Refusal('E_UNKNOWN','unsupported aggregate get type')
 if name=='append':
  proof(type(types[0])is dict and 'list'in types[0],'unknown append list');return val({'list':join(types[0]['list'],types[1])})
 raise Refusal('E_UNKNOWN','unsupported primitive in caller proof')

def family_from_bad(ir,defs,registry,anchor):
 """Only bad source and exact independent checked IR enter this analysis.
 Caller subset closed/direct, no closures/match/exception/host/effect. Unsupported
 proof/unknown type => UNKNOWN for whole family; never silently omit a slot."""
 proof(type(ir)is dict and ir.get('schema')==5 and not ir.get('imports')and not ir.get('atomic_regions')and not ir.get('constraints'),'not exact pure monomorphic checked schema5')
 fs=ir['functions'];proof(all(f['index']==i and not f['type_params']and not f['effect_mask']and not f['requires_atomic']and not f['may_pause']and f['exits']==['value']for i,f in enumerate(fs)),'not exact pure direct functions')
 owner=anchor['caller_definition'];fn=next((f for f in fs if f['id']==owner),None);proof(fn is not None and owner in defs,'caller absent')
 d=defs[owner];slots=fn['locals'];code=fn['code'];N=len(code);proof(1<=N<=4096 and 1<=len(slots)<=128 and len(set(slots))==len(slots),'caller bounds/ambiguous local table')
 proof(all(type(s)is str and s for s in slots)and all(i['pc']==n for n,i in enumerate(code)),'checked caller PC/local identity')
 locs={}
 for nid,r in registry['live'].items():
  if r['definition_id']!=owner or r['kind']not in ('stmt','expr'):continue
  k=path_text(owner,r['path']);proof(k not in locs,'ambiguous source path registry');locs[k]=(nid,r,at(d,r['path']))
 def source(ins,kind=None):
  a=locs.get(ins['path']);proof(a is not None and (kind is None or a[1]['kind']==kind),'checked path missing exact stable registry')
  return a
 def slot(ins):
  i=ins.get('a');proof(integer(i)and 0<=i<len(slots),'unknown slot');return i
 formal={};seen=set()
 for p in fn['ports']:
  s=p['slot'];proof(integer(s)and 0<=s<len(slots)and s not in formal and slots[s]==p['id']and closed_type(p['type']),'ambiguous formal slot')
  hits=[pid for pid,q in d['ports'].items()if q['abi_name']==p['id']and q['type']==p['type']]
  proof(len(hits)==1 and hits[0]not in seen,'formal stable ABI/PortID mismatch');seen.add(hits[0]);formal[s]=(hits[0],p['type'])
 proof(seen==set(d['ports']),'formal completeness')
 def rname(s):return formal[s][0]if s in formal else slots[s]
 # Verify one exact checked call and corresponding actual argument load through
 # stable source/registry and ordered checked ports, never display positions.
 cp=anchor['checked_call_pc'];proof(integer(cp)and 0<=cp<N,'anchor call PC')
 ci=code[cp];cn,cr,ce=source(ci,'expr');proof(ci['op']=='call'and cn==anchor['call_node_id']and ci['path']==anchor['checked_call_path']and ce['op']=='call'and ce['target']==anchor['consumer_definition'],'exact mismatched checked CALL')
 proof(integer(ci['a'])and 0<=ci['a']<len(fs),'actual checked callee index');target=fs[ci['a']];proof(target['id']==ce['target'],'actual checked callee target')
 matches=[(j,e)for j,e in enumerate(ce['args'])if e['port_id']==anchor['consumer_port_id']];proof(len(matches)==1,'precise call argument')
 j,arg=matches[0];ed=ci['edges'];proof(type(ed)is list and all(integer(x)for x in ed)and len(ed)==len(ce['args'])==len(target['ports'])and sorted(ed)==list(range(len(target['ports']))),'checked ordered call edge table');pd=target['ports'][ed[j]];proof(pd['type']=='i64'and pd['id']==defs[target['id']]['ports'][arg['port_id']]['abi_name'],'actual i64 consumer ABI')
 ap=path_text(owner,cr['path']+['args',j,'value']);hits=[i for i in code if i['path']==ap];proof(len(hits)==1 and hits[0]['op']=='load'and hits[0]['pc']<cp,'precise actual checked argument load')
 target_pc=hits[0]['pc'];nid,_,expr=source(hits[0],'expr');proof(nid==anchor['argument_node_id']and expr=={'op':'ref','id':rname(slot(hits[0]))},'bad leaf is not checked existing lexical ref')
 # Verify complete CFG and type transfer conservatively; all reachable
 # branches are traversed even where a condition appears constant.
 init=tuple(val(formal[i][1])if i in formal else None for i in range(len(slots)))
 states={0:(init,())};queue=deque([0]);updates=0
 while queue:
  pc=queue.popleft();updates+=1;proof(updates<=N*256,'bounded must-def/type fixed point not complete')
  incoming=states[pc];env=list(incoming[0]);stack=list(incoming[1]);ins=code[pc];op=ins['op'];n,r,x=source(ins);nexts=[pc+1]
  def pop(nv):
   proof(integer(nv)and 0<=nv<=len(stack),'checked stack underflow')
   if not nv:return []
   out=stack[-nv:];del stack[-nv:];return out
  if op=='const':
   proof(r['kind']=='expr'and x.get('op')=='const'and canon(x['value'])==canon(ins['literal']),'constant source/IR differs');v=ins['literal'];stack.append(val(ltype(v),v if type(v)is str else NO_LITERAL))
  elif op=='load':
   s=slot(ins);proof(r['kind']=='expr'and x=={'op':'ref','id':rname(s)}and env[s]is not None,'load not exact definitely bound lexical source');stack.append(env[s])
  elif op in ('bind','unbind'):
   s=slot(ins);proof(s not in formal and r['kind']=='stmt'and x.get('op')=='bind'and x['target']==slots[s],'local bind/unbind slot does not match exact source')
   if op=='bind':proof(x['value']is not None,'bind source absent');env[s]=pop(1)[0]
   else:proof(x['value']is None,'unbind source differs');env[s]=None
  elif op=='prim':
   name=x.get('name');proof(r['kind']=='expr'and x.get('op')=='prim'and name in PRIMS and PRIMS[name]==(ins['a'],ins['b'])and len(x['args'])==ins['b'],'unsupported or mismatched checked primitive')
   stack.append(infer_prim(name,pop(ins['b'])))
  elif op=='call':
   q=ins['a'];proof(integer(q)and 0<=q<len(fs)and r['kind']=='expr'and x.get('op')=='call'and x['target']==fs[q]['id'],'not exact closed static call')
   cal=fs[q];ps=cal['ports'];ed=ins['edges'];proof(len(ed)==ins['b']==len(ps)==len(x['args'])and sorted(ed)==list(range(len(ps)))and closed_type(cal['returns']),'exact named call arity/return type')
   for i,e in enumerate(x['args']):proof(defs[cal['id']]['ports'][e['port_id']]['abi_name']==ps[ed[i]]['id'],'checked call ordered stable port differs')
   pop(ins['b']);stack.append(val(cal['returns']))
  elif op=='record':
   fields=x.get('fields');keys=ins['literal'];proof(r['kind']=='expr'and x.get('op')=='record'and 'type'not in x and type(keys)is list and keys==sorted(fields)and len(keys)==ins['a'],'exact ordinary record constructor')
   vs=pop(ins['a']);stack.append(val({'record':{k:v[0]for k,v in zip(keys,vs)}}))
  elif op=='list':
   proof(r['kind']=='expr'and x.get('op')=='list'and len(x['items'])==ins['a'],'exact list constructor')
   vs=pop(ins['a']);t=None
   for v in vs:t=v[0]if t is None else join(t,v[0])
   stack.append(val({'list':t if t is not None else'any'}))
  elif op=='jump_false':
   proof(r['kind']=='stmt'and x.get('op')=='activate'and pop(1)[0][0]=='bool','exact structured Bool branch only');nexts=[pc+1,ins['a']]
  elif op=='jump':
   proof(r['kind']=='stmt'and x.get('op')=='activate','exact structured branch/loop transfer only');nexts=[ins['a']]
  elif op=='end':
   proof(r['kind']=='stmt'and x.get('op')=='end','exact normal return');pop(1);proof(not stack,'nonempty return stack');nexts=[]
  else:raise Refusal('E_UNKNOWN','unsupported checked caller instruction '+str(op))
  for nx in nexts:
   proof(integer(nx)and 0<=nx<N,'checked CFG jump outside function')
   v=(tuple(env),tuple(stack));old=states.get(nx);joined=v if old is None else state_join(old,v)
   if old!=joined:states[nx]=joined;queue.append(nx)
 proof(target_pc in states and cp in states,'checked call argument not reachable')
 env=states[target_pc][0];proof(env[slot(hits[0])]is not None and env[slot(hits[0])][0]=='i64','bad argument is not definitely bound i64')
 family=[];excluded=[]
 for s,v in enumerate(env):
  if v is None:excluded.append({'slot':s,'reason':'not definitely bound on every reachable path incl first loop entry'});continue
  t=v[0];proof(closed_type(t)and t!='any','possibly i64 unknown slot; family incomplete')
  if t=='i64':family.append({'slot':s,'ref':rname(s)})
  else:excluded.append({'slot':s,'type':t,'reason':'known non-i64 carrier'})
 proof(1<=len(family)<=16 and len({x['ref']for x in family})==len(family),'finite family bound/completeness')
 return {'caller':owner,'argument_node_id':nid,'checked_load_pc':target_pc,'checked_call_pc':cp,'candidate_refs':family,'excluded_slots':excluded,'reachable_pc_count':len(states),'first_path_mustdef':True,'complete_in_narrow_checked_caller_scope':True}

def component(name,watched):
 p=HERE/(name+'.py');b,ident=capture(p);need(raw(b)==PINNED[name],'E_ENGINE','exact installed review component '+name);m=importlib.import_module(name);need(Path(m.__file__).absolute()==p and capture(p)==(b,ident),'E_ENGINE','exact actual import differs');watched[p]=(b,ident);return m
def statuses(rows):
 return 'UNKNOWN'if not rows or any(x['status']=='UNKNOWN'for x in rows)else'CONFLICT'if any(x['status']=='CONFLICT'for x in rows)else'MATCH'
def group_key(g):return sorted((q['id'],sha(q['args']))for q in g)
def target_identity(doc,selector):
 # Identity is approved root and exact selected channel semantics, not
 # expected values, case labels, goal-store IDs or prose names.
 rows=[canon({'selector':selector(ch),'cardinality':ch['cardinality'],'endpoint':ch['endpoint'],'role_paths':ch['role_paths']})for ch in doc['channels']]
 proof(rows and len(set(rows))==len(rows),'empty or ambiguous independent target selectors')
 return (doc['root_def_id'],tuple(sorted(rows)))
def case_identity(doc,input_hash,selector):
 # Exact retained approved case content, normalizing only case/channel/
 # occurrence labels by the unique already-bound input and selector identity.
 # Approval author/Store metadata is intentionally not copied or equated.
 found=[c for c in doc['cases']if c['input_sha256']==input_hash];proof(len(found)==1,'input does not identify exactly one original approved goal case')
 c=found[0];chs={ch['id']:raw(canon({'selector':selector(ch),'cardinality':ch['cardinality'],'endpoint':ch['endpoint'],'role_paths':ch['role_paths']}))for ch in doc['channels']}
 proof(len(chs)==len(doc['channels'])==len(set(chs.values())) and set(c['observations'])==set(chs),'ambiguous canonical selector channel mapping')
 proof(all(type(z)is dict and type(z.get('id'))is str and z.get('channel')in chs for z in doc['nodes']),'unmapped approved role channel')
 roles={z['id']:{**z,'channel':chs[z['channel']]}for z in doc['nodes']}
 proof(len(roles)==len(doc['nodes']) and not doc['edges'],'ambiguous role identities or unsupported document edges')
 occurrences={};observations={}
 for ch,items in c['observations'].items():
  key=chs[ch];rows=[]
  for i,z in enumerate(items):
   proof(z['id']not in occurrences and z['role_id']in roles and roles[z['role_id']]['channel']==key and z['value_sha256']==sha(z['value']),'ambiguous occurrence, changed role or value fingerprint')
   occurrences[z['id']]=[key,i];rows.append({k:v for k,v in z.items()if k!='id'})
  observations[key]=rows
 edges=[]
 for e in c['edges']:
  proof(e['from']in occurrences and e['to']in occurrences,'case edge not exact approved occurrence endpoints')
  edges.append({**e,'from':occurrences[e['from']],'to':occurrences[e['to']]})
 return canon({'input_sha256':input_hash,'observations':observations,'roles':roles,'case_edges':edges})
def bound_targets(av,evv,anchor,portreg,defs,ar,evg,selector):
 f=anchor['consumer_definition'];pid=anchor['consumer_port_id'];port=defs[f]['ports'].get(pid)
 proof(port is not None and portreg['live'].get(pid)=={'definition_id':f,'name':port['abi_name']} and port['type']=='i64','exact actual consumer stable PortID/ABI disagreement')
 expected={'schema':'bind.runtime-leaf-selector-v1','kind':'activation_input','def_id':f,'port_id':port['abi_name'],'value_path':[]}
 identities={}
 for kind in ('workflow','branch','typed'):
  prior=[target_identity(d,selector)for d in av[kind].values()]
  proof(prior and all(p==prior[0]for p in prior),'prior independent target identity differs across cases')
  root,channels=prior[0]
  if kind=='workflow':
   proof(all(len(d['channels'])==1 and selector(d['channels'][0])==expected for d in av[kind].values()),'prior workflow target not exact actual consumer ABI')
  proof(all(target_identity(d,selector)==prior[0]for d in evv[kind].values()),'evaluation target differs from original independently approved root/selectors')
  proof({sha(q['args'])for q in evg[kind]}<={sha(q['args'])for q in ar[kind]},'evaluation concrete cases not subset of original observed target cases')
  oldcases={}
  for q in ar[kind]:
   ih=sha(q['args']);p=case_identity(av[kind][q['id']],ih,selector);proof(ih not in oldcases or oldcases[ih]==p,'prior approved expectations or ordered edges disagree for exact input');oldcases[ih]=p
  retained={}
  for q in evg[kind]:
   ih=sha(q['args']);p=case_identity(evv[kind][q['id']],ih,selector)
   proof(oldcases.get(ih)==p,'retained evaluation approved expectations, roles or ordered edges differ from original target case')
   retained[ih]=raw(p)
  identities[kind]={'root_def_id':root,'selector_identity_sha256':raw(b'\n'.join(channels)),'retained_approved_case_identity_sha256':retained}
 proof(len({d['root_def_id']for d in identities.values()})==1,'original target roots differ')
 return {'consumer_definition':f,'consumer_port_id':pid,'consumer_abi_name':port['abi_name'],'approved_target_identities':identities,'evaluation_cases_are_subset':True,'evaluation_expectations_roles_and_edges_exact':True}
def branch_status(rows):
 # Whole-run counters and ordered events are independently required.
 def aggregate(values):
  return 'UNKNOWN'if not values or 'UNKNOWN'in values else'CONFLICT'if 'CONFLICT'in values else'MATCH'
 sequence=[];counts=[]
 for row in rows:
  channels=row['observations'];proof(channels,'branch channels absent')
  for ch in channels:
   want=ch['expected'];have=[e['condition']for e in ch['actual_retained_events']]
   proof(all(type(v)is bool for v in want+have),'nonboolean actual/expected branch')
   expected={'true':sum(want),'false':len(want)-sum(want)};actual={'true':sum(have),'false':len(have)-sum(have)}
   proof(ch['expected_counts']==expected and ch['actual_counts']==actual and ch['status']==('MATCH'if have==want else'CONFLICT') and ch['count_status']==('MATCH'if actual==expected else'CONFLICT'),'actual branch sequence/count status inconsistent')
  proof(row['status']==aggregate([ch['status']for ch in channels]) and row['count_status']==aggregate([ch['count_status']for ch in channels]),'branch aggregate sequence/count status inconsistent')
  sequence.append(row['status']);counts.append(row['count_status'])
 return aggregate(sequence+counts)
def directory_chain(p):
 p=Path(p).absolute();need(p.resolve()==p,'E_OUTPUT','exact nonsymlink output directory chain')
 rows=[]
 for q in reversed([p,*p.parents]):
  s=q.lstat();need(stat.S_ISDIR(s.st_mode),'E_OUTPUT','exact regular directory chain required')
  rows.append((str(q),s.st_dev,s.st_ino,s.st_mode))
 return tuple(rows)
def mismatch_anchor(rows):
 vals=[]
 for r in rows:
  proof(r['status']in ('MATCH','CONFLICT')and r.get('complete_event_stream')is True and r.get('actual_source_ir_agreement')is True,'incomplete actual workflow observation')
  for ch in r['observations']:
   proof(len(ch['actual'])==len(ch['expected']),'mismatched actual activation cardinality')
   for e,v in zip(ch['expected'],ch['actual']):
    if type(e)is type(v['value'])and e==v['value']:continue
    vals.append({k:v[k]for k in ('argument_node_id','call_node_id','caller_definition','consumer_definition','consumer_port_id','checked_call_path','checked_call_pc')})
 proof(vals and all(v==vals[0]for v in vals),'no unique actual mismatched checked argument')
 return vals[0]

def invoke(a,Workspace,exact_config,read_json,cli,detected):
 """Only the exact explicit new request schema reaches this module."""
 watch={};sidecars={};shm_watch={};out=None;out_identity=None;w=None;result=None;guard_ready=False
 def watched(p,limit=MAX_BYTES):
  p=Path(p).absolute();v=capture(p,limit);need(p not in watch or watch[p]==v,'E_STALE','input reread differs');watch[p]=v;return v[0]
 def watch_sidecars(db):
  for suffix in ('-wal','-shm','-journal'):
   q=Path(str(db)+suffix);exists=os.path.lexists(q)
   need(q not in sidecars or sidecars[q]==exists,'E_STALE','SQLite sidecar presence changed')
   sidecars[q]=exists
   if exists:
    if suffix=='-shm':
     v=capture(q,64*1024*1024);need(q not in shm_watch or shm_watch[q]==v,'E_STALE','pre-observation SQLite SHM differs');shm_watch[q]=v
    else:watched(q,64*1024*1024)
 def output_guard():
  if out_identity is not None:
   need(directory_chain(out)==out_identity,'E_OUTPUT','private output directory/ancestor identity changed; no usable proposal')
 def raw_guard():
  output_guard()
  need(all(capture(p,max(MAX_BYTES,len(v[0])))==v for p,v in watch.items())and all(os.path.lexists(p)==exists for p,exists in sidecars.items())and all(identity(p.lstat())[:4]==v[1][:4]for p,v in shm_watch.items()),'E_STALE','exact source/authority/evidence/sidecar input changed')
 def guard():
  raw_guard()
  if guard_ready:
   need(w.impl.db.execute('PRAGMA data_version').fetchone()[0]==dv and w.read(pin,False)==snap and ty.scope(w,snap)==scope and w.impl.db.execute('PRAGMA data_version').fetchone()[0]==dv,'E_STALE','accepted program authority changed')
  raw_guard()
 def finish_guard():
  nonlocal w,guard_ready
  guard()
  if w is not None:w.close();w=None
  guard_ready=False;raw_guard()
  need(all(capture(p,64*1024*1024)[0]==v[0]for p,v in shm_watch.items()),'E_STALE','whole raw SQLite SHM bytes changed after observation close')
 try:
  need(a.trace_limit==16384 and a.budget==5000000,'E_RESOURCE','exact finite reviewed trace/budget')
  rp=Path(a.request).absolute();b=watched(rp);req=parse(b);need(req==detected and raw(b)==a.request_sha256 and type(req)is dict and set(req)=={'schema','evidence','goals'}and req['schema']==SCHEMA,'E_INPUT','exact explicit scalar-ref synthesis request')
  ev=req['evidence'];names={'workflow_request','workflow_report','typed_request','typed_report','branch_request','branch_report'};need(type(ev)is dict and set(ev)==names,'E_INPUT','exact prior detached proof references only')
  docs={};evidence_ids=set()
  for k,z in ev.items():
   need(type(z)is dict and set(z)=={'path','raw_sha256'}and hexsha(z['raw_sha256']),'E_INPUT','exact raw evidence reference')
   ep=Path(z['path']).absolute();rawdoc=watched(ep);ident=watch[ep][1][:2];need(raw(rawdoc)==z['raw_sha256']and ident not in evidence_ids,'E_PIN','prior evidence identity/bytes differ');evidence_ids.add(ident);docs[k]=parse(rawdoc)
  watched(Path(cli),64*1024*1024);watched(Path(__file__));wp=Path(a.workspace).absolute();pp=Path(a.pin).absolute();watched(wp,65536);pin=parse(watched(pp,65536));cfg=exact_config(wp);need(cfg['kind']=='flat'and cfg.get('edit_profile')==PROFILE,'E_SCOPE','original ordinary locked authority only')
  need(set(parse(watch[wp][0]))=={'schema','kind','database','store_id','writable','policy','approved_spec_sha256','core','core_sha256','edit_profile'} and cfg['core_sha256']==CORE and Path(cfg['core']).absolute()==HERE.parent/'bind-v37-flow-fix/bind-core-flow-fix','E_SCOPE','plain locked current exact authority; no epoch/opt-in/old locator')
  need(cfg['writable'] is True,'E_SCOPE','exact writable ordinary accepted origin required; no write requested');watched(Path(cfg['policy']));watched(Path(cfg['core']),64*1024*1024);dbpath=Path(cfg['database']).absolute();watched(dbpath,64*1024*1024);watch_sidecars(dbpath)
  # Original Workspace supplies exact flat profile import path and read authority.
  w=Workspace(cfg,write=False,local_query_current=True);dv=w.impl.db.execute('PRAGMA data_version').fetchone()[0];snap=w.read(pin,False)
  mods={n:component(n,watch)for n in PINNED};wf=mods['standard_locked_workflow_goal_review'];ty=mods['standard_locked_typed_goal_review'];br=mods['standard_locked_branch_goal_review'];direct=mods['standard_direct_large'];locks=mods['standard_locked_import'];scope=ty.scope(w,snap);guard_ready=True
  need(w.head_pin()==pin and scope['approved_policy_sha256']==snap['approved_spec_sha'],'E_STALE','exact current original authority required')
  src=snap['source'];reg=snap['relation_report']['identity_registry'];portreg=direct.wire_from_direct(src)[1];lock=snap['relation_report']['library_lock_provenance'];regsha=sha(reg)
  proposed_output=Path(a.output).absolute();need(not os.path.lexists(proposed_output)and proposed_output.parent.is_dir()and proposed_output.parent.resolve()==proposed_output.parent and not proposed_output.is_relative_to(HERE.parent),'E_OUTPUT','new private evidence directory outside kit')
  parent_identity=directory_chain(proposed_output.parent);proposed_output.mkdir(mode=0o700);captured_output=directory_chain(proposed_output);need(captured_output[:-1]==parent_identity,'E_OUTPUT','private output ancestor changed during creation')
  out=proposed_output;out_identity=captured_output;output_guard()
  # Prior request includes only deliberate bad-draft description, not repair
  # alternatives. Prior receipts are references, not trusted runtime proof.
  ar={k:docs[k+'_request']['goals']for k in ('workflow','branch','typed')}
  wr=docs['workflow_report'];tr=docs['typed_report'];rr=docs['branch_report'];bad=docs['workflow_request']['draft']
  need(type(bad)is dict and set(bad)=={'op','node_id','old_node_sha','value'}and bad['op']=='standard_replace_leaf_v1'and type(bad['value'])is dict and set(bad['value'])=={'op','id'}and bad['value']['op']=='ref'and docs['typed_request']['draft']==bad,'E_SCOPE','exact prior isolated bad ref draft only')
  need(wr['program']==tr['program']==rr['program']==pin and wr['draft']['edit']==tr['draft']['edit']==bad and wr['draft']['original_gate']['status']==tr['draft']['original_gate']['status']=='REJECTED'and wr['draft']['original_gate']['code']==tr['draft']['original_gate']['code']=='E_VALIDATOR' and wr['publication']==tr['publication']==rr['publication']=='NOT_PUBLISHED' and rr['original_workflow_and_typed_gate_rejected'] is True and wr['draft']['candidate_transport']==tr['draft']['candidate_transport']==rr['candidate_transport'],'E_PIN','prior exact rejected detached checked evidence differs')
  evg=req['goals'];need(type(evg)is dict and set(evg)=={'workflow','branch','typed'},'E_INPUT','independent evaluation goal groups only')
  need(group_key(ar['workflow'])==group_key(ar['branch'])==group_key(ar['typed'])and group_key(evg['workflow'])==group_key(evg['branch'])==group_key(evg['typed'])and all([(q['id'],sha(q['args']))for q in group_map[kind]]==[(q['id'],sha(q['args']))for q in group_map['workflow']]for group_map in (ar,evg)for kind in ('branch','typed')),'E_SCOPE','same exact ordered independent inputs within each goal family')
  approved={(x['entry'],sha(x['args']))for x in w.impl.policy.doc['cases']}
  def group(gs,label):
   output_guard();h={};pins={};p=out/label;p.mkdir()
   for kind,func in [('workflow',wf.goal_views),('branch',br.goal_views),('typed',ty.previous.goal_views)]:
    g=gs[kind];need(type(g)is list and 1<=len(g)<=6,'E_RESOURCE','bounded independent goals')
    for q in g:
     pth=Path(q['store']).absolute();watched(pth,64*1024*1024);watch_sidecars(pth)
    output_guard();d=p/kind;d.mkdir();v,ps=func(cli,g,d);output_guard()
    need(all((v[q['id']]['root_def_id'],sha(q['args']))in approved for q in g),'E_SCOPE','independent goal input not original approved policy case')
    h[kind]=v;pins[kind]=ps
   return h,pins
  av,apins=group(ar,'anchor-approved');evv,epins=group(evg,'evaluation-approved')
  need(apins['workflow']==wr['approved_goal_pins'] and apins['typed']==tr['approved_goal_pins'] and apins['branch']==rr['approved_goal_pins'],'E_STALE','prior exact independent approvals changed')
  # Original planner admission only. Never use original accepted leaf value
  # to select/rank the family. Recheck one ref-only app delta after anchor.
  def admitted(b,p,pv):
   w.impl.profile.require_ready(pv,pv['preview_token'])
   need(pv['identity_registry']==reg and pv['library_lock_provenance']==lock and direct.wire_from_direct(b)[1]==portreg,'E_PIN','original locked source/stable identity changed');locks.validate(b,lock,direct)
   return b,p,pv
  def prepare(edit):return admitted(*w.impl.profile.plan(snap,edit))
  def transport(b,p,path):
   output_guard();t=wf.transport(w,b,pv_bad['candidate_revision'],{'standard_source_sha256':sha(b),'transport_source_sha256':p['transport_source_sha256'],'checked_ir_sha256':p['check']['checked_ir_sha256']},path,reg);output_guard();t['reg']=reg;need(raw(watched(t['sp']))==t['s'] and raw(watched(t['ip']))==t['h'],'E_PIN','actual checked source/IR bytes changed')
   rt=t['ir']['functions'][t['ir']['entry']]['returns'];need(ty.check_type(rt)and type(rt)is dict and 'sum'in rt,'E_SCOPE','exact closed root Sum only');t['type']=rt;t['type_sha256']=sha(rt);return t
  def observe(t,gs,vs,path):
   output_guard();path.mkdir();res={}
   for kind,func in [('workflow',wf.observe),('branch',lambda t,g,d,p,a:br.observe(t,reg,g,d,p,a)),('typed',ty.observe)]:
    output_guard();p=path/kind;p.mkdir();res[kind]=[func(t,q,vs[kind][q['id']],p/q['id'],a)for q in gs[kind]];output_guard()
   # All independently checked source/IR scopes must be complete.
   # Incomplete counts/trace, unequal outcome or unsupported witness remains
   # UNKNOWN, not a negative that permits another candidate to win.
   for wrx,brx,tyx in zip(*[res[k]for k in ('workflow','branch','typed')]):
    proof(wrx['goal_id']==brx['goal_id']==tyx['goal_id'],'goal observation identity mismatch')
    complete=(all(x.get('status')in ('MATCH','CONFLICT') for x in (wrx,brx,tyx)) and wrx.get('complete_event_stream')is True and wrx.get('actual_source_ir_agreement')is True and brx.get('complete_event_stream')is True and brx.get('complete_branch_counts')is True and brx.get('actual_source_ir_agreement')is True and brx.get('status') in ('MATCH','CONFLICT') and brx.get('count_status')in ('MATCH','CONFLICT') and tyx.get('actual_source_ir_complete_typed_result_equal')is True and all(x.get('event_stream_complete')is True for x in tyx.get('internal_trace',[])) and len(tyx.get('internal_trace',[]))==2)
    proof(complete and wrx.get('actual_final_result_sha256')==brx.get('actual_final_result_sha256')==tyx.get('actual_final_result_sha256'),'incomplete or differing independently observed actual source/IR scope')
   branch_status(res['branch']);return res
  badsrc,bp,pv_bad=prepare(bad);bt=transport(badsrc,bp,out/'bad-checked');need(bt['receipt']==wr['draft']['candidate_transport'],'E_PIN','prior bad actual checked transport differs')
  ber=observe(bt,ar,av,out/'bad-anchor-observation')
  need(ber['workflow']==wr['draft']['observations'] and ber['typed']==tr['draft']['observations'] and ber['branch']==rr['rows'],'E_EVIDENCE','prior detached actual independent observation differs')
  anchor=mismatch_anchor(ber['workflow']);proof(anchor['argument_node_id']==bad['node_id'],'actual mismatching argument differs from isolated bad draft')
  nid=anchor['argument_node_id'];loc=reg['live'][nid];owner=loc['definition_id'];path=loc['path'];proof(owner.split('::')[0]==lock['app']['id']+'@'+lock['app']['version'],'actual anchor not app owned')
  baddefs=direct.defs_raw(badsrc);olddefs=direct.defs_raw(src);old=at(olddefs[owner],path)
  proof(type(old)is dict and set(old)=={'op','id'}and old['op']=='ref'and sha(old)==bad['old_node_sha']and old!=bad['value'],'original admission not one ref-only delta')
  check=copy.deepcopy(badsrc);at(direct.defs_raw(check)[owner],path[:-1])[path[-1]]=old;proof(canon(check)==canon(src),'bad draft changed more than exact one app ref')
  del old,olddefs,check
  identity_proof=bound_targets(av,evv,anchor,portreg,baddefs,ar,evg,mods['goal_leaf_profile'].selector);output_guard()
  family=family_from_bad(bt['ir'],baddefs,reg,anchor);proof(len(family['candidate_refs'])*len(evg['workflow'])<=48,'finite total candidate-case budget exceeded; no incomplete search');save(out/'complete-family-before-evaluation.json',{'family':family,'actual_anchor':anchor,'evaluation_approved_goal_pins':epins,'target_identity_proof':identity_proof,'scope':'finite must-def i64 source refs derived from BAD checked caller only, no prior good ref ranking'})
  # No candidate gets the original expensive Gate until independent goals
  # select exactly one. Unknown discovery or observation never excludes.
  reports=[];winning=[]
  for i,x in enumerate(family['candidate_refs']):
   output_guard();d=out/('candidate-'+str(i));d.mkdir();z={'slot':x['slot'],'ref':x['ref'],'status':'UNKNOWN','original_gate':'NOT_RUN'}
   edit={'op':'standard_replace_leaf_v1','node_id':nid,'old_node_sha':bad['old_node_sha'],'value':{'op':'ref','id':x['ref']}}
   try:
    bs,p,pv=w.impl.profile.plan(snap,edit)
   except Exception as e:
    if not hasattr(e,'code'):raise
    z.update(code=e.code,reason=str(e),status='STATIC_REFUSED'if e.code in ('E_TYPE','E_REF')else'UNKNOWN')
   else:
    try:
     admitted(bs,p,pv);same=copy.deepcopy(bs);at(direct.defs_raw(same)[owner],path[:-1])[path[-1]]=bad['value'];proof(canon(same)==canon(badsrc),'candidate changed more than one actual ref');del same
     t=transport(bs,p,d/'checked');obs=observe(t,evg,evv,d/'actual')
     ls=[statuses(obs['workflow']),branch_status(obs['branch']),statuses(obs['typed'])];z.update(observations=obs,candidate_source_sha256=sha(bs),checked_ir_sha256=t['h'],status='UNKNOWN'if 'UNKNOWN'in ls else'GOALS_MATCH'if all(q=='MATCH'for q in ls)else'GOALS_CONFLICT')
     if z['status']=='GOALS_MATCH':winning.append((z,bs,p,pv,edit))
    except Exception as e:
     if not hasattr(e,'code'):raise
     # A runtime/transport error is not a proven static exclusion.
     z.update(code=e.code,reason=str(e),status='UNKNOWN')
   output_guard();save(d/'evaluation.json',z);output_guard();reports.append(z)
  proposal=None;reason='no unique independently matched finite reference'
  if len(winning)==1 and all(r['status']in ('GOALS_MATCH','GOALS_CONFLICT','STATIC_REFUSED')for r in reports):
   z,bs,p,pv,edit=winning[0]
   try:
    g,_=w.impl.profile.validate(snap,bs,p,pv)
    need(g['status']=='tested'and g['spec_sha']==snap['approved_spec_sha']and g['program_sha']==sha(bs)and g['checked']['checked_ir_sha256']==z['checked_ir_sha256']and len(g['cases'])==len(snap['gate']['cases']),'E_GATE','original complete independent Gate differs')
    for actual,case in zip(g['cases'],w.impl.policy.doc['cases']):
     need(actual['id']==case['id']and actual['args_sha256']==sha(case['args'])and actual['actual_sha256']==actual['expected_sha256']==sha(case['expected'])and canon(actual['actual']['value'])==canon(case['expected']),'E_GATE','complete independent Gate case identity/value differs')
    output_guard();save(out/'unique-original-full-gate.json',g);output_guard();proposal={'action':'DISCARD_BAD_DRAFT_RESTORE_ACCEPTED'if canon(bs)==canon(src)else'REVIEW_DETACHED_REPLACEMENT','edit':edit,'candidate_source_sha256':sha(bs),'original_gate_sha256':sha(g),'original_full_gate_cases':len(g['cases']),'publication':'NOT_PUBLISHED'}
    reason='exactly one independently matching reference, then fresh original complete Gate'
   except Exception as e:
    if not hasattr(e,'code'):raise
    reason='unique goal match refused/unknown in original Gate';output_guard();save(out/'unique-gate-refusal.json',{'code':e.code,'reason':str(e),'evidence':getattr(e,'evidence',None)})
  elif len(winning)>1:reason='multiple independently matched finite references; no unrelated Gate discriminator, no proposal'
  finish_guard()
  result={'ok':True,'schema':'bind.standard-locked-scalar-ref-synthesis-report-v1','program':pin,'status':'VERIFIED_UNIQUE_FINITE_REF_PROPOSAL'if proposal else'UNKNOWN','reason':reason,'actual_anchor':anchor,'target_identity_proof':identity_proof,'family':family,'candidates':reports,'original_gate_run_only_after_unique_goal_match':True,'proposal':proposal,'publication':'NOT_PUBLISHED','approval_granted':False}
  output_guard();save(out/'result.json',result);output_guard();need(parse(capture(out/'result.json')[0])==result,'E_OUTPUT','private result differs after publication');output_guard();return result,0
 except Refusal as e:
  if e.code=='E_UNKNOWN'and out is not None:
   # No candidate/family completeness asserted after uncertain proof.
   finish_guard();result={'ok':True,'schema':'bind.standard-locked-scalar-ref-synthesis-report-v1','program':pin,'status':'UNKNOWN','reason':str(e),'proposal':None,'publication':'NOT_PUBLISHED','approval_granted':False};output_guard();save(out/'result.json',result);output_guard();need(parse(capture(out/'result.json')[0])==result,'E_OUTPUT','private result differs after publication');output_guard();return result,0
  if guard_ready:finish_guard()
  return {'ok':False,'code':e.code,'error':str(e),'publication':'NOT_PUBLISHED','approval_granted':False},1
 except Exception as e:
  if out is not None:
   output_guard();save(out/'original-adapter-error.json',{'code':getattr(e,'code','E_INTERNAL'),'reason':str(e)})
  if guard_ready:finish_guard()
  if hasattr(e,'code'):return {'ok':False,'code':e.code,'error':str(e),'publication':'NOT_PUBLISHED','approval_granted':False},1
  raise
 finally:
  if w is not None:
   if guard_ready:finish_guard()
   else:w.close()
