"""Bundle-authority proof: exact additive stable-port transaction only.
Resolved graphs are transient linker products, never mutable/persisted heads.
Trusted local compiler/runner/policies; no arbitrary subprocess commands in graph.
"""
from __future__ import annotations
import copy,hashlib,json,sqlite3,subprocess,tempfile,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
RUNNER=ROOT/'bind-selfhost-v2-ir-cli-probe/build/bind'
SEED=ROOT/'bind-selfhost-v2-checked-version-probe/evidence/seed-bind-compiler-ir.json'
LINK=HERE/'origin-linker-ir.json'
MAX_BYTES=32*1024*1024
class Error(Exception):
 def __init__(self,code,message):self.code=code;super().__init__(message)
def need(c,code,msg):
 if not c:raise Error(code,msg)
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def file_sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def at(x,path):
 for k in path:x=x[k]
 return x
def pkg_lock(b):return {p['id']+'@'+p['version']:sha(p) for p in b['packages']}
def locate(b):
 """Independent route check, no name splitting; original package/module IDs."""
 out={}
 for i,p in enumerate(b['packages']):
  layers=[(None,p,['packages',i])]+[(m,v,['packages',i,'modules',m]) for m,v in p.get('modules',{}).items()]
  for m,block,prefix in layers:
   for sect in ('defs','imports'):
    for d in block.get(sect,{}):
     q=p['id']+'@'+p['version']+'::'+d
     need(q not in out,'E_ORIGIN','duplicate source origin '+q)
     out[q]=dict(package=p['id'],version=p['version'],module=m,section=sect,definition=d,path=prefix+[sect,d])
 return out
def validate_map(b,linked):
 actual=linked['origins']; local=locate(b); graph=linked['graph'];need(set(actual)==set(local),'E_ORIGIN','origin coverage mismatch')
 for q,o in local.items():
  expected={**o,'reached':q in graph.get(o['section'],{})}
  need(actual[q]==expected,'E_ORIGIN','origin mismatch '+q)
  need(isinstance(at(b,o['path']),dict),'E_ORIGIN','source not object')
 for sect in ('defs','imports'):
  for q in graph.get(sect,{}):need(q in actual and actual[q]['section']==sect,'E_ORIGIN','linked object missing source')
 return actual
class Gates:
 """External policy/engine pins must be supplied by trusted local launcher.
 No dynamic grants or policy from bundle. Actual Bind-authored compiler produces IR;
 separate checked runner validates and runs required outputs without host grants.
 """
 def __init__(self,cases,*,runner=RUNNER,compiler=SEED,linker=LINK):
  self.runner=Path(runner);self.compiler=Path(compiler);self.linker=Path(linker);self.cases=copy.deepcopy(cases)
  self.pins={'runner':file_sha(self.runner),'compiler_ir':file_sha(self.compiler),'linker_ir':file_sha(self.linker),'policy':sha(self.cases)}
 def verify_pins(self):
  need(self.pins=={'runner':file_sha(self.runner),'compiler_ir':file_sha(self.compiler),'linker_ir':file_sha(self.linker),'policy':sha(self.cases)},'E_ENGINE','trusted gate files changed')
 def run(self,ir,args,entry=None,budget=150_000_000):
  self.verify_pins(); data=canon(args);need(len(data)<=MAX_BYTES,'E_RESOURCE','input too large')
  with tempfile.TemporaryDirectory(dir=HERE) as d:
   p=Path(d)/'args.json';p.write_bytes(data)
   cmd=[str(self.runner),'run-ir',str(ir),'--args-file',str(p),'--budget',str(budget)]
   if entry:cmd+=['--entry',entry]
   try:r=subprocess.run(cmd,capture_output=True,timeout=150)
   except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','compiler/runner timeout') from e
   need(len(r.stdout)<=MAX_BYTES,'E_RESOURCE','runner output too large')
   try:x=json.loads(r.stdout)
   except ValueError:raise Error('E_GATE','runner failed: '+r.stderr.decode(errors='replace')[:300])
   self.verify_pins();need(r.returncode==0 and x.get('ok') is True,'E_GATE',str(x)[:450]);return x
 def link(self,b):
  r=self.run(self.linker,{'source':b},budget=100_000_000);out=r['value']
  need(isinstance(out,dict) and set(out)=={'graph','origins'},'E_LINK',str(out)[:400]);validate_map(b,out)
  return out,r
 def verify(self,linked):
  r=self.run(self.compiler,{'source':linked});ir=r['value']
  need(isinstance(ir,dict) and 'functions' in ir and 'entry' in ir and 'ok' not in ir,'E_COMPILE',str(ir)[:450]);results=[]
  with tempfile.TemporaryDirectory(dir=HERE) as d:
   p=Path(d)/'candidate.ir.json';p.write_bytes(canon(ir))
   # Independent loader gate even if no smoke could execute. Policy is required.
   c=subprocess.run([str(self.runner),'check-ir',str(p)],capture_output=True,timeout=30)
   need(c.returncode==0 and json.loads(c.stdout).get('ok') is True,'E_COMPILE','independent checked IR loader refused')
   need(bool(self.cases),'E_POLICY','nonempty host independent execution cases required')
   for case in self.cases:
    x=self.run(p,case['args'],case['entry'],budget=10_000_000)
    need(x['value']==case['expected'],'E_VALIDATOR',f"independent case {case['id']} mismatch")
    results.append({'id':case['id'],'output_sha':sha(x['value']),'steps':x['steps']})
  return {'mode':'verified_ir_vm','resolved_sha':sha(linked),'ir_sha':sha(ir),'actual_compile_steps':r['steps'],'cases':results,'pins':self.pins}
# Only inspect semantic positions. Literal objects never become references.
def semantic_nodes(node,path=(),kind='definition'):
 if kind in ('block','expr_list','edges'):
  if isinstance(node,list):
   for i,v in enumerate(node):yield from semantic_nodes(v,path+(i,),{'block':'stmt','expr_list':'expr','edges':'edge'}[kind])
  return
 if kind in ('expr_map','type_map'):
  if isinstance(node,dict):
   for k,v in node.items():yield from semantic_nodes(v,path+(k,),{'expr_map':'expr','type_map':'type'}[kind])
  return
 if not isinstance(node,dict):return
 yield path,kind,node
 rules={
  'definition':{'params':'type_map','returns':'type','body':'block'},'type':{'list':'type','cell':'type','record':'type_map','closure':'closure_type'},
  'closure_type':{'params':'type_map','returns':'type'},'edge':{'value':'expr'}}
 expr={'const':{},'ref':{},'call':{'args':'edges'},'closure':{'captures':'edges'},'invoke':{'value':'expr','args':'edges'},'record':{'fields':'expr_map'},'list':{'items':'expr_list'},'prim':{'args':'expr_list'}}
 stmt={'bind':{'value':'expr'},'end':{'value':'expr'},'emit':{'value':'expr','target':'expr'},'activate':{'cond':'expr','body':'block','else':'block'},'atomic':{'body':'block'},'wait':{'timeout':'expr'},'join':{'group':'expr'},'spawn':{'group':'expr','args':'edges'}}
 if kind in ('stmt','expr'):
  table=expr if kind=='expr' else stmt;op=node.get('op');need(isinstance(op,str) and op in table,'E_SCOPE','unsupported semantic op for exact reverse edit: '+str(op));r=table[op]
 else:r=rules[kind]
 for k,t in r.items():
  if k in node:yield from semantic_nodes(node[k],path+(k,),t)
def target_q(owner,target):
 if isinstance(target,str):return owner['package']+'@'+owner['version']+'::'+target
 if isinstance(target,dict) and set(target)=={'package','version','def'}:return target['package']+'@'+target['version']+'::'+target['def']
 raise Error('E_SCOPE','invalid or dynamic semantic target')
def plan(b,linked,request,expected_resolved,expected_sites=None):
 """Supported edit = one new required port copied from an old type and one
 explicit literal append at each direct call; no generic rewrites, no ID guesses.
 expected_resolved is independently generated by actual checked PortEditor (or
 caller's explicit expected result); no authority is granted by this object.
 """
 o=validate_map(b,linked);g=linked['graph'];q=request['definition_id'];port=request['port_id'];from_=request['type_from'];lit=request['default_literal']
 need(request.get('operation')=='add' and request.get('has_default') is True and request.get('type') is None and request.get('new_id') is None and not request.get('site_values') and not request.get('capture_added_in_closures') and not request.get('permit_drop_evaluation') and request.get('replacement_body') is None,'E_SCOPE','only explicit add+type_from+literal supported')
 need(q in o and o[q]['section']=='defs' and o[q]['reached'],'E_ORIGIN','target must be reached source definition')
 need(isinstance(port,str) and bool(port) and isinstance(from_,str),'E_SCOPE','invalid port identity')
 target=at(b,o[q]['path']);need(from_ in target['params'] and port not in target['params'],'E_SCOPE','type_from/new stable port precondition')
 c=copy.deepcopy(b);at(c,o[q]['path'])['params'][port]=copy.deepcopy(target['params'][from_]); projected=copy.deepcopy(g);projected['defs'][q]['params'][port]=copy.deepcopy(g['defs'][q]['params'][from_]); touched={q};sites=[]
 # Include all source objects, including unreachable module definitions. For
 # relevant unwitnessed paths refusal prevents a disabled module surprise.
 for owner,origin in o.items():
  if origin['section']!='defs':continue
  node=at(b,origin['path'])
  for rel,kind,n in semantic_nodes(node):
   op=n.get('op')
   if kind=='expr' and op=='invoke':raise Error('E_DYNAMIC','dynamic invocation in source bundle: '+owner)
   is_target=(kind=='closure_type' and 'target' in n) or (kind=='expr' and op in ('call','closure')) or (kind=='stmt' and op=='spawn')
   if not is_target:continue
   if target_q(origin,n['target'])!=q:continue
   need(kind=='expr' and op=='call','E_DYNAMIC','closure/spawn/type reverse edit is not supported')
   need(origin['reached'],'E_UNREACHED','target reference in unreachable source '+owner)
   resolved_path=['defs',owner,*rel];before=at(g,resolved_path)
   need(before['op']=='call' and before['target']==q,'E_ORIGIN','resolved target route mismatch')
   old_order=[e['port'] for e in n['args']];need(port not in old_order and old_order==[e['port'] for e in before['args']],'E_ORIGIN','source/resolved argument order mismatch')
   new={'port':port,'value':{'op':'const','value':copy.deepcopy(lit)}}
   at(c,origin['path']+list(rel))['args'].append(copy.deepcopy(new));at(projected,resolved_path)['args'].append(copy.deepcopy(new));touched.add(owner)
   sites.append({'owner_def':owner,'path':resolved_path,'source_path':origin['path']+list(rel),'node_hash':sha(before),'source_node_hash':sha(n),'new_source_node_hash':sha(at(c,origin['path']+list(rel))),'eval_order':old_order,'new_eval_order':old_order+[port]})
 if expected_sites is not None:
  def key(s):return canon([s['owner_def'],s['path']])
  expected={key(s):s for s in expected_sites};actual={key(s):s for s in sites}
  need(len(expected)==len(expected_sites) and set(expected)==set(actual),'E_ORIGIN','checked preview call coverage changed')
  for k,s in actual.items():
   e=expected[k];need(e['kind']=='call' and e['target']==q and all(e[field]==s[field] for field in ('node_hash','eval_order','new_eval_order')),'E_ORIGIN','checked preview call precondition changed')
 need(projected==expected_resolved,'E_DIFF','checked resolved candidate differs from supported additive edit')
 # Explicit exact path-preserving mappings for every existing object/data edge
 # in touched source defs; ancestors changed by the known append carry old/new
 # fingerprints. The entire previous structure is retained (no array shift).
 anchors=[]
 def retained(a,z,p):
  if isinstance(a,dict):
   need(isinstance(z,dict) and a.keys()<=z.keys(),'E_DIFF','old object removed')
   for k,v in a.items():retained(v,z[k],p+[k])
  elif isinstance(a,list):
   need(isinstance(z,list) and len(z)>=len(a),'E_DIFF','old edge removed')
   for i,v in enumerate(a):retained(v,z[i],p+[i])
  else:need(a==z,'E_DIFF','old leaf modified')
  # Emit exact migrations only where fingerprint changed; unchanged paths
  # retain identity under this append-only transaction, not arbitrary drift.
  if a!=z:anchors.append({'old_path':p,'new_path':p,'old_sha':sha(a),'new_sha':sha(z),'allow_changed':True})
 for fq in sorted(touched):retained(at(b,o[fq]['path']),at(c,o[fq]['path']),o[fq]['path'])
 return c,{'target':q,'changed_definitions':sorted(touched),'direct_sites':sites,'anchor_migrations':anchors,'base_bundle_sha':sha(b),'candidate_bundle_sha':sha(c),'base_packages':pkg_lock(b),'candidate_packages':pkg_lock(c),'resolved_sha':sha(projected)}
class BundleStore:
 """Single live authority + immutable history in SQLite. Working snapshot
 identity includes package content locks; publishing a released package is NOT
 implemented. Every mutation must explicitly request a local snapshot.
 """
 def __init__(self,path,gates):
  self.db=sqlite3.connect(path,timeout=30,isolation_level=None);self.gates=gates
  self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL')
  self.db.execute('CREATE TABLE IF NOT EXISTS head(single INTEGER PRIMARY KEY CHECK(single=1), id TEXT NOT NULL, rev INTEGER NOT NULL, digest TEXT NOT NULL, snapshot BLOB NOT NULL)')
  self.db.execute('CREATE TABLE IF NOT EXISTS history(rev INTEGER PRIMARY KEY,digest TEXT NOT NULL,snapshot BLOB NOT NULL)')
 def close(self):self.db.close()
 def snapshot(self,b,id,rev,parent,pub,receipt):
  return {'schema':'bind-workspace-snapshot-v1','store_id':id,'revision':rev,'parent':parent,'status':'unpublished_workspace','bundle':b,'package_locks':pkg_lock(b),'original_release_pins':pub,'gate':receipt}
 def init(self,b):
  need(not self.db.execute('SELECT 1 FROM head').fetchone(),'E_STALE','already initialized')
  l,r=self.gates.link(b);v=self.gates.verify(l['graph']);v.update(origin_sha=sha(l['origins']),link_steps=r['steps'])
  s=self.snapshot(b,uuid.uuid4().hex,1,None,pkg_lock(b),v);data=canon(s)
  try:self.db.execute('INSERT INTO head VALUES(1,?,?,?,?)',(s['store_id'],1,sha(s),data))
  except sqlite3.IntegrityError as e:raise Error('E_STALE','initialization raced') from e
  return s
 def head(self,store_id):
  row=self.db.execute('SELECT id,rev,digest,snapshot FROM head WHERE single=1').fetchone();need(row is not None,'E_STORE','no head');id,rev,digest,data=row
  s=json.loads(data);self.gates.verify_pins();need(store_id==id==s['store_id'] and rev==s['revision'] and digest==sha(s) and pkg_lock(s['bundle'])==s['package_locks'] and s['gate']['pins']==self.gates.pins,'E_STORE','snapshot or trusted pin mismatch')
  return s
 def prepare(self,store_id,base_rev,base_sha,request,expected_resolved,expected_sites=None,*,mode):
  need(mode=='workspace-snapshot','E_VERSION','released packages immutable; explicit local snapshot required')
  s=self.head(store_id);need(s['revision']==base_rev and sha(s)==base_sha,'E_STALE','base snapshot changed')
  # Always link from the authoritative bundle, never a persisted resolved copy.
  l,r=self.gates.link(s['bundle']);need(sha(l['graph'])==s['gate']['resolved_sha'] and sha(l['origins'])==s['gate']['origin_sha'],'E_ORIGIN','base projection changed')
  c,edit=plan(s['bundle'],l,request,expected_resolved,expected_sites);new,nr=self.gates.link(c)
  need(new['graph']==expected_resolved,'E_RELINK','complete actual linked candidate mismatch')
  need(new['origins']==l['origins'],'E_ORIGIN','origin/reach identity changed by append')
  v=self.gates.verify(new['graph']);v.update(origin_sha=sha(new['origins']),link_steps=nr['steps'],edit=edit)
  return self.snapshot(c,store_id,base_rev+1,base_sha,s['original_release_pins'],v)
 def commit(self,store_id,base_rev,base_sha,request,expected_resolved,expected_sites=None,*,mode,before_cas=None):
  # Candidate never accepted from external serialization. Recompute gates and
  # CAS within one entry point; callback below test-only trusted synchronization,
  # not graph- or IPC-provided.
  new=self.prepare(store_id,base_rev,base_sha,request,expected_resolved,expected_sites,mode=mode)
  if before_cas:before_cas()
  self.gates.verify_pins();self.db.execute('BEGIN IMMEDIATE')
  try:
   row=self.db.execute('SELECT id,rev,digest,snapshot FROM head WHERE single=1').fetchone();need(row[:3]==(store_id,base_rev,base_sha),'E_STALE','head changed after actual gates')
   self.db.execute('INSERT INTO history VALUES(?,?,?)',(base_rev,base_sha,row[3]))
   update=self.db.execute('UPDATE head SET rev=?,digest=?,snapshot=? WHERE single=1 AND id=? AND rev=? AND digest=?',(new['revision'],sha(new),canon(new),store_id,base_rev,base_sha));need(update.rowcount==1,'E_STALE','CAS lost')
   self.db.execute('COMMIT')
  except BaseException:
   self.db.execute('ROLLBACK');raise
  return new
