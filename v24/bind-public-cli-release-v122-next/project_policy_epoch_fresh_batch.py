"""Explicit interval-aware same-Store rule epochs, original leaf and v2 structural edits.
Preserves old exact adapter; no migration, inferred approval or host effects.
"""
import copy,hashlib,os,pathlib,sqlite3,stat,sys
from project_policy_transition_review import capture,parse,canon,sha,comparison,need
SCHEMA='bind-standard-policy-epoch-locator-v1'
EPOCH='bind-standard-independent-policy-epoch-v1'
PROFILE='standard-0.1-workbench-direct-graph-move'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
FLAT_SHA='ac79f4650d95bccec609c90bd89d10d7b4afe37db6f7bbc3277c443273e65137'
CAS_SHA='c5d28742efef77624942a6c10c791b1588b9f2be536bc94711af8d71677a09ae'
GRAPH_SHA='78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433'
DRAFT_SHA='8801618e55538f04e5d2371703f9f4d06e5114f83c4bc14142e973897858a24f'
DRAFT_V2_SHA='4f20f5be4583d74dad45070b48f3553213cdcd07ef324bac22778af056a0bbd2'
PREVIOUS_INTERVAL_SHA='2929d1d44b76209cae016fc38a511df4798fbd415174c6534d8a7eefcf2e0ec6'
PREVIOUS_V2_EPOCH_SHA='91a6dce18ed3945ba315111ff5135b6e79a408c7c8c0adfcddbb8eb80a9e7193'
PREVIOUS_SCALAR_SHA='7219e694f25f4b45851ead9399cb3887a879823ea22be373a3af64eb90124c23'
FRESH_GATE_SHA='4b269669851f685f9ad4dc0a1bbd49ea70dcc7f8031e1683903286982666136a'
BATCH_DRIVER_SHA='5907caab71ad222debd12704d1874d90ca7ca71f622f457cacc0a0295ec7720f'
AUDIT_GATE_SHA='715e30399fd9fe2865300dfab7302d4f3d8cbda1ed5a6a8fea49963296e87a79'
SCALAR_FORMAL_SHA='6f499897c9ffa92cb142f418f0561b4b31104c03909895991b19007bf1ed4cf7'
MAX_EPOCHS=32
MAX_REVISIONS=128
LEGACY_EPOCH_SHA="be04583f757a0c99c802ccd883da9f58e6bc968cca1fd3e84e977a509e8e3668"
TABLE='CREATE TABLE policy_epochs(epoch INTEGER PRIMARY KEY,first_rev INTEGER NOT NULL UNIQUE,spec_sha TEXT NOT NULL,spec_data BLOB NOT NULL,receipt BLOB NOT NULL,chain_sha TEXT NOT NULL UNIQUE)'
LOCATOR_FIELDS={'schema','database','store_id','core','core_sha256','edit_profile','policy','approved_spec_sha256','policy_raw_sha256','epoch_chain_sha256','epoch_adapter_sha256','current_program','allow_policy_transition','database_identity','allow_ordinary_edit'}
PIN_FIELDS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
RECEIPT_FIELDS={'schema','epoch','first_revision','store_id','previous_chain_sha256','previous_program','previous_policy_sha256','policy_sha256','policy_raw_sha256','comparison_sha256','request_sha256','request_raw_sha256','candidate_source_sha256','candidate_registry_sha256','change_sha256','checked_ir_sha256','gate_sha256','engine_pins_sha256'}
V2_RECEIPT_FIELDS=RECEIPT_FIELDS|{'typed_structural_v2_draft_raw_sha256','typed_structural_v2_planner_sha256'}
SCALAR_RECEIPT_FIELDS=V2_RECEIPT_FIELDS|{'typed_structural_v2_scalar_formal_proof','typed_structural_v2_scalar_formal_proof_sha256'}
BATCH_FIELDS={'batch_gate_execution','batch_gate_execution_sha256'}
OLD_RECEIPT_SHAPES=(RECEIPT_FIELDS,V2_RECEIPT_FIELDS,SCALAR_RECEIPT_FIELDS)
V2_SCHEMA='bind-typed-structural-batch-request-v2'
def hexsha(x):return type(x)is str and len(x)==64 and all(c in '0123456789abcdef'for c in x)
def digest(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def local_path(p):
 p=pathlib.Path(p);need(p.is_absolute()and p.resolve()==p,'E_INPUT','explicit exact regular local path');return p
def db_inode(p):
 p=local_path(p);s=p.stat();need(stat.S_ISREG(s.st_mode),'E_STORE','existing regular authority DB required');return(s.st_dev,s.st_ino,s.st_mode)
def distinct_inputs(raw,db=None):
 identities=[v[1][:2]for v in raw.values()]
 if db is not None:identities.append(db_inode(db)[:2])
 need(len(set(identities))==len(identities),'E_INPUT','locator, Pin, policy, request/args and DB must be distinct regular files/inodes')
def add_input(raw,path,limit=8*1024*1024):
 need(path not in raw,'E_INPUT','explicit input paths must be distinct');v=capture(path,limit);need(v[1][:2]not in [t[1][:2]for t in raw.values()],'E_INPUT','explicit input inode alias');raw[path]=v;return v
def open_db(p,write=False,expected=None):
 p=local_path(p);identity=db_inode(p);need(expected is None or expected==identity,'E_STALE','authority DB path identity changed')
 c=sqlite3.connect(p.as_uri()+('?mode=rw'if write else '?mode=ro'),uri=True,isolation_level=None,timeout=30)
 try:
  if write:
   need(c.execute('PRAGMA journal_mode').fetchone()[0]=='wal','E_STORE','exact original WAL authority required')
   c.execute('PRAGMA synchronous=FULL')
  else:c.execute('PRAGMA query_only=ON')
  need(db_inode(p)==identity,'E_STALE','authority DB path changed during open');return c
 except BaseException:c.close();raise
def component(module,path,h):
 need(pathlib.Path(module.__file__).resolve()==path and digest(path)==h,'E_ENGINE','exact original module differs')
def bootstrap(result):
 root=pathlib.Path(result['root']).resolve();here=pathlib.Path(result['current_cli']).resolve().parent;pkg=root/'bind-flat-authority-next/src'
 expected={pkg/'flat_profile.py':FLAT_SHA,pkg/'relations.py':CAS_SHA,here/'standard_graph_move.py':GRAPH_SHA,here/'standard_typed_structural_batch_draft.py':DRAFT_SHA}
 need(all(p.resolve()==p and p.is_file()and digest(p)==h for p,h in expected.items()),'E_ENGINE','exact original epoch components')
 v2path=here/'standard_typed_structural_batch_draft_v2.py';need(v2path.resolve()==v2path and v2path.is_file()and digest(v2path)==DRAFT_V2_SHA,'E_ENGINE','exact old v2 planner component')
 scalarpath=here/'standard_typed_structural_batch_scalar_formal.py';need(scalarpath.resolve()==scalarpath and scalarpath.is_file()and digest(scalarpath)==SCALAR_FORMAL_SHA,'E_ENGINE','exact new existing-formal v2 proof component')
 if str(pkg)not in sys.path:sys.path.insert(0,str(pkg))
 import flat_profile,relations,standard_graph_move,standard_typed_structural_batch_draft
 for m,p in zip((flat_profile,relations,standard_graph_move,standard_typed_structural_batch_draft),expected):component(m,p,expected[p])
 core=root/'bind-v37-flow-fix/bind-core-flow-fix';need(core.resolve()==core and core.is_file()and digest(core)==CORE_SHA and stat.S_IMODE(core.stat().st_mode)==0o755,'E_ENGINE','exact core')
 return flat_profile,relations,standard_graph_move,standard_typed_structural_batch_draft,core
def watch_v2(result,raw):
 here=pathlib.Path(result['current_cli']).resolve().parent
 for name,h in (('standard_typed_structural_batch_draft_v2.py',DRAFT_V2_SHA),('standard_typed_structural_batch_scalar_formal.py',SCALAR_FORMAL_SHA)):
  path=here/name;r=add_input(raw,path);need(hashlib.sha256(r[0]).hexdigest()==h,'E_ENGINE','exact watched v2 planner selection components')
def structural_v2(result,graph,profile,s,request):
 # This reconstructs the detached v2 artifact, not a second authority. No
 # caller-supplied source, registry, receipt or old approval is trusted.
 here=pathlib.Path(result['current_cli']).resolve().parent
 import standard_typed_structural_batch_draft_v2 as old_v2
 import standard_typed_structural_batch_scalar_formal as scalar_v2
 component(old_v2,here/'standard_typed_structural_batch_draft_v2.py',DRAFT_V2_SHA);component(scalar_v2,here/'standard_typed_structural_batch_scalar_formal.py',SCALAR_FORMAL_SHA)
 # Select only from explicit authenticated stable graph claims, not by catching old refusal.
 use_scalar=scalar_v2.select_existing_scalar_scope(s,request);need(type(use_scalar)is bool,'E_ENGINE','exact helper scope decision')
 v2=scalar_v2 if use_scalar else old_v2;planner_sha=SCALAR_FORMAL_SHA if use_scalar else DRAFT_V2_SHA
 need(v2.SCHEMA==V2_SCHEMA and type(profile)is graph.Profile and type(profile.engine)is graph.Engine,'E_SCOPE','exact original graph engine and explicit structural v2 schema')
 e=profile.engine;e.verify_pins()
 need(e.pins==s['engine_pins']==s['gate']['pins']and s['approved_spec_sha']==e.policy.hash and s['gate']['status']=='tested','E_PIN','exact original old snapshot and policy')
 for key,(module,h)in v2.COMPONENTS.items():
  need(e.pins.get(key)==h,'E_ENGINE','exact old planner component pin');component(module,pathlib.Path(e.components[key]).resolve(),h)
 source,reg,change=v2.compose(s,request);p=e.prepare(source,s['revision']+1);tr=e.call(e.lower(source),s['revision']+1,'translate');ck=p['check']
 if use_scalar:
  oldtr=e.call(e.lower(s['source']),s['revision'],'translate');need(sha(tr)==p['projection']['actual_translate_receipt_sha256'],'E_PIN','actual candidate full translate equals independently prepared original projection')
  change['scalar_formal_assignment_proof']=v2.checked_scalar_bindings(s,source,reg,change,oldtr,tr)
 ids={v['id']for v in tr['ir']['functions']};olddefs=set(v2.direct.canonical_defs(s))
 need(ids==olddefs and len(ids)==s['gate']['checked']['functions']and ck['checked_ir_sha256']==tr['checked_ir_sha256']==sha(tr['ir'])and ck['independent_transport_verified']is True and ck['effect_mask']==0 and ck['requires_atomic'] is False and ck['may_pause'] is False and p['source_sha256']==sha(source),'E_PIN','actual independently checked pure fully linked v2 candidate')
 need(p['projection']['rows']=={} and not source.get('constraints')and not source.get('role_scope') and source.get('types')=={},'E_SCOPE','no additional host, role or constraint authority')
 e.verify_pins()
 receipt={'schema':'bind-typed-structural-draft-receipt-v2','planner_source_sha256':planner_sha,'source_program':v2.pin(s),'prospective_revision':s['revision']+1,'original_gate_sha256':sha(s['gate']),'old_approved_spec_sha256':e.policy.hash,'engine_pins':copy.deepcopy(e.pins),'request_sha256':sha(request),'candidate_source_sha256':sha(source),'candidate_identity_registry_sha256':sha(reg),'checked_ir_sha256':ck['checked_ir_sha256'],'checked_receipt_sha256':sha(ck),'change':change,'status':'checked_candidate_execution_pending','runtime_cases':'not_run_in_preview','approval_granted':False,'business_accepted':False,'committed':False,'scope':'detached exact old Pin structural draft; old policy unchanged, no approval/commit or new Store'}
 artifact={'schema':v2.ARTIFACT,'source_program':v2.pin(s),'source_sha256':sha(source),'identity_registry_sha256':sha(reg),'source':source,'identity_registry':reg,'request':copy.deepcopy(request),'receipt':receipt}
 raw=canon(artifact)+b'\n';need(len(raw)<=v2.MAX_ARTIFACT,'E_BUDGET','bounded exact reconstructed detached artifact')
 binding={'typed_structural_v2_draft_raw_sha256':hashlib.sha256(raw).hexdigest(),'typed_structural_v2_planner_sha256':planner_sha}
 if use_scalar:
  proof=change['scalar_formal_assignment_proof'];binding.update(typed_structural_v2_scalar_formal_proof=proof,typed_structural_v2_scalar_formal_proof_sha256=sha(proof))
 # No raw artifact retained; independently replayable hash is bound to the
 # actual full Pin, exact checked source, stable registry and request.
 return source,reg,change,p,binding

def bind_fresh_batch(result,raw,db,graph,profile,source,rev,core):
 # This existing transition is pure; do not invoke any other target on
 # an unsupported or failed batch. Original fresh Gate wrapper only.
 here=pathlib.Path(result['current_cli']).resolve().parent;root=pathlib.Path(result['root']).resolve()
 path=here/'fresh_gate.py';r=add_input(raw,path)
 need(hashlib.sha256(r[0]).hexdigest()==FRESH_GATE_SHA and stat.S_IMODE(r[1][2])==0o644,'E_ENGINE','exact fresh detached Gate wrapper required')
 import fresh_gate as fresh
 component(fresh,path,FRESH_GATE_SHA);need(capture(path)==r and fresh.DRIVER==BATCH_DRIVER_SHA and fresh.AUDIT==AUDIT_GATE_SHA and fresh.CORE==CORE_SHA,'E_ENGINE','exact dispatched batch helper identity')
 runner=root/'bind-v137-detached-pure-batch/bind-detached-pure-batch';paths={n:here/(n+'.py')for n in fresh.COMPONENTS}
 # Capture the identical exact old core/driver/dependency bytes outside
 # the detached computation too. Watch them through original epoch CAS.
 def merge_watch(p,r0):
  if p in raw:need(raw[p]==r0,'E_STALE','already captured dependency changed')
  else:raw[p]=r0
 for p,r0 in fresh.captures(paths,core,runner).items():merge_watch(p,r0)
 for name,p in profile.engine.components.items():
  p=local_path(pathlib.Path(p));r0=capture(p);need(hashlib.sha256(r0[0]).hexdigest()==profile.engine.pins[name],'E_ENGINE','exact original semantic dependency required');merge_watch(p,r0)
 distinct_inputs(raw,db)
 need(all(capture(p)==r0 for p,r0 in raw.items()),'E_STALE','exact transition inputs changed before actual fresh batch')
 out=fresh.compute(graph,profile.engine,source,rev,profile.policy,core,runner,paths)
 need(out['authority_write'] is False and out['new_approval_granted'] is False,'E_PIN','detached fresh computation is not another authority')
 proof={**out['proof'],'fresh_wrapper_sha256':FRESH_GATE_SHA}
 need(all(capture(p)==r0 for p,r0 in raw.items()),'E_STALE','exact transition inputs changed during actual fresh batch')
 return out['prepared'],out['gate'],proof

def batch_receipt_proof(s,doc,receipt):
 proof=receipt.get('batch_gate_execution');gate=s['gate'];ck=gate['checked']
 fields={'schema','adapter_sha256','driver_sha256','core_sha256','engine_pins_sha256','source_sha256','source_transport_sha256','policy_sha256','revision','resolved_graph_sha256','checked_ir_sha256','case_count','batch_raw_sha256','source_batch_output_sha256','ir_batch_output_sha256','actual_original_gate_sha256','fresh_vm_each_case','both_actual','fresh_wrapper_sha256'}
 need(type(proof)is dict and set(proof)==fields and receipt.get('batch_gate_execution_sha256')==sha(proof)and proof['schema']=='bind-epoch-fresh-pure-batch-evidence-v1'and proof['fresh_wrapper_sha256']==FRESH_GATE_SHA and proof['adapter_sha256']==AUDIT_GATE_SHA and proof['driver_sha256']==BATCH_DRIVER_SHA and proof['core_sha256']==CORE_SHA and proof['fresh_vm_each_case'] is True and proof['both_actual'] is True and all(hexsha(proof[k])for k in fields if k.endswith('_sha256')),'E_PIN','exact fresh batch execution proof schema/hash/pins required')
 need(type(proof['revision'])is int and proof['revision']==s['revision'] and type(proof['case_count'])is int and 0<proof['case_count']==len(doc['cases'])==len(gate['cases'])<=256 and proof['source_sha256']==sha(s['source'])==gate['program_sha'] and proof['source_transport_sha256']==ck['source_sha256'] and proof['policy_sha256']==sha(doc)==gate['spec_sha'] and proof['engine_pins_sha256']==sha(s['engine_pins'])==sha(gate['pins']) and proof['resolved_graph_sha256']==ck['resolved_graph_sha256'] and proof['checked_ir_sha256']==ck['checked_ir_sha256']and proof['actual_original_gate_sha256']==sha(gate)==receipt['gate_sha256'],'E_PIN','fresh batch proof exact accepted original Gate/source/policy/revision')
 manifest={'schema':'bind-pure-case-batch-v1','cases':[{k:c[k]for k in ('id','entry','args')}for c in doc['cases']]}
 need(proof['batch_raw_sha256']==sha(manifest)and gate['status']=='tested'and gate['observed_guards']==[],'E_PIN','exact complete archived independent policy manifest')
 for row,case in zip(gate['cases'],doc['cases']):
  run=row['actual'];need(type(row)is dict and set(row)=={'id','entry','args_sha256','expected_sha256','actual_sha256','actual'}and row['id']==case['id']and row['entry']==case['entry']and row['args_sha256']==sha(case['args'])and row['expected_sha256']==sha(case['expected'])and row['actual_sha256']==sha(run['value'])==sha(case['expected'])and canon(run['value'])==canon(case['expected'])and run['ok'] is True and run['status']=='returned'and type(run['revision'])is int and run['revision']==s['revision']and run['entry']==case['entry']and run['source_sha256']==ck['source_sha256']and run['checked_ir_sha256']==ck['checked_ir_sha256']and run['resolved_graph_sha256']==ck['resolved_graph_sha256']and run['independent_transport_verified'] is True and type(run['effect_mask'])is int and run['effect_mask']==0 and run['requires_atomic'] is False and run['may_pause'] is False,'E_PIN','exact original accepted ordered fresh case receipt')
 # Source and independent IR response raw SHA values are provenance only.
 # Raw batch responses are not persisted as another authority in snapshot.

def checked_policy(flat,doc,h):
 need(type(doc)is dict and doc.get('ordinary_rule_pins')is None and doc.get('schema')=='bind-approved-flat-workspace-v1','E_SCOPE','plain independent finite rule document only')
 q=flat.FlatPolicy(doc,h);q.verify();return q
def verified_snapshot(flat,graph,core,doc,h,row,store):
 need(row is not None,'E_PIN','requested exact snapshot missing')
 rev,dig,blob=row;s=parse(bytes(blob));need(type(rev)is int and rev>=1 and canon(s)==bytes(blob)and sha(s)==dig and type(s['revision'])is int and s['revision']==rev and s['store_id']==store and s['approved_spec_sha']==h,'E_PIN','snapshot identity/policy/bytes differs')
 policy=checked_policy(flat,doc,h);profile=graph.Profile(policy,core,CORE_SHA);profile.engine.verify_pins()
 need(s['engine_pins']==profile.engine.pins,'E_ENGINE','exact snapshot engine differs');profile.verify_snapshot(s)
 return s
def raw_head(c,store):
 row=c.execute('SELECT id,rev,digest,snapshot FROM head WHERE single=1').fetchone()
 need(row and row[0]==store,'E_STORE','exact current authority StoreID required');return row[1:]
def row_at(c,store,rev):
 h=raw_head(c,store)
 if h[0]==rev:return h
 r=c.execute('SELECT rev,digest,snapshot FROM history WHERE rev=?',(rev,)).fetchone()
 need(r is not None and 1<=rev<h[0],'E_PIN','exact historical revision missing');return r
def original_approval(c):
 r=c.execute('SELECT digest,data FROM approved WHERE single=1').fetchone();need(r and sha(parse(bytes(r[1])))==r[0] and canon(parse(bytes(r[1])))==bytes(r[1]),'E_POLICY','original genesis approval differs');return r[0],bytes(r[1])
def epoch_state(c):
 r=c.execute("SELECT type,sql FROM sqlite_master WHERE name='policy_epochs'").fetchall()
 if not r:return None
 need(r==[('table',TABLE)],'E_STORE','unknown or partial epoch schema')
 return c.execute('SELECT epoch,first_rev,spec_sha,spec_data,receipt,chain_sha FROM policy_epochs ORDER BY epoch').fetchall()
def chain_digest(prev,receipt):return sha({'previous_chain_sha256':prev,'receipt':receipt})
def genesis(store,oldh,eng):
 return {'schema':EPOCH,'epoch':1,'first_revision':1,'store_id':store,'policy_sha256':oldh,'engine_pins_sha256':sha(eng),'previous_chain_sha256':None}
def exact_pin(flat,s,p):
 need(type(p)is dict and set(p)==PIN_FIELDS and canon(flat.pin(s))==canon(p),'E_STALE','exact explicit ProgramPin differs')
def scalar_receipt_proof(s,prior,report):
 # Old full source/IR proof was checked before actual acceptance and the
 # exact proof bytes are now pinned by the external complete snapshot Pin.
 proof=report.get('typed_structural_v2_scalar_formal_proof')
 need(type(proof)is dict and set(proof)=={'original_translate_receipt_sha256','candidate_translate_receipt_sha256','original_checked_ir_sha256','candidate_checked_ir_sha256','direct_closed_scalar_activation','all_existing_formal_writes_exact','all_original_and_candidate_formal_reads_exact','witnesses'} and report.get('typed_structural_v2_planner_sha256')==SCALAR_FORMAL_SHA and report.get('typed_structural_v2_scalar_formal_proof_sha256')==sha(proof),'E_PIN','exact recorded scalar formal assignment proof differs')
 need(prior is not None and proof['original_translate_receipt_sha256']==prior['gate']['projection']['actual_translate_receipt_sha256'] and proof['candidate_translate_receipt_sha256']==s['gate']['projection']['actual_translate_receipt_sha256'] and proof['original_checked_ir_sha256']==prior['gate']['checked']['checked_ir_sha256'] and proof['candidate_checked_ir_sha256']==s['gate']['checked']['checked_ir_sha256'] and proof['direct_closed_scalar_activation']is True and proof['all_existing_formal_writes_exact']is True and proof['all_original_and_candidate_formal_reads_exact']is True and type(proof['witnesses'])is list and 1<=len(proof['witnesses'])<=16,'E_PIN','recorded scalar proof exact previous/current checked translation and IR required')
def read_chain(c,flat,graph,core,loc):
 store=loc['store_id'];head=raw_head(c,store);rows=epoch_state(c)
 need(rows is not None and 2<=len(rows)<=MAX_EPOCHS and len(rows)<=head[0]<=MAX_REVISIONS,'E_STORE','bounded complete interval policy epoch authority required')
 histories=c.execute('SELECT rev,digest,snapshot FROM history ORDER BY rev').fetchall()
 need([r[0]for r in histories]==list(range(1,head[0])),'E_STORE','exact contiguous complete history required')
 snapshots={r[0]:r for r in histories+[head]}
 oldh,oldb=original_approval(c);prev=None;lastrev=0;decoded=[]
 for i,(n,rev,h,b,r,d) in enumerate(rows,1):
  b=bytes(b);r=bytes(r);doc=parse(b);receipt=parse(r)
  need(type(n)is int and n==i and type(rev)is int and lastrev<rev<=head[0] and canon(doc)==b and canon(receipt)==r and sha(doc)==h and chain_digest(prev,receipt)==d,'E_PIN','exact canonical epoch order, document or digest differs')
  checked_policy(flat,doc,h)
  if i==1:need(rev==1 and h==oldh and b==oldb,'E_PIN','immutable original approved genesis differs')
  else:
   prevdoc=decoded[-1][3];review_rows,_=comparison(prevdoc,doc)
   need(type(receipt)is dict,'E_POLICY','exact epoch receipt object');fields=set(receipt);oldfields=fields-BATCH_FIELDS if BATCH_FIELDS<=fields else fields
   need(oldfields in OLD_RECEIPT_SHAPES and (fields==oldfields or fields==oldfields|BATCH_FIELDS) and (oldfields==RECEIPT_FIELDS or (oldfields==V2_RECEIPT_FIELDS and receipt['typed_structural_v2_planner_sha256']==DRAFT_V2_SHA) or (oldfields==SCALAR_RECEIPT_FIELDS and receipt['typed_structural_v2_planner_sha256']==SCALAR_FORMAL_SHA)) and doc['revision']>prevdoc['revision'] and sha(review_rows)==receipt.get('comparison_sha256')and all(hexsha(receipt[k])for k in receipt if k.endswith('_sha256')),'E_POLICY','exact epoch receipt/comparison and increasing policy revision required')
  decoded.append((n,rev,h,doc,receipt,d));prev=d;lastrev=rev
 need(decoded[-1][2]==loc['approved_spec_sha256'] and prev==loc['epoch_chain_sha256'] and decoded[-1][4]['policy_raw_sha256']==loc['policy_raw_sha256'],'E_POLICY','external current approved policy/raw/chain pin differs')
 starts={r[1]:r for r in decoded};engine=None;prior=None;active=None
 for rev in range(1,head[0]+1):
  beginning=starts.get(rev)
  if beginning:active=beginning
  n,first,h,doc,receipt,d=active;s=verified_snapshot(flat,graph,core,doc,h,snapshots[rev],store)
  need(s['revision']==rev and s['parent']==(None if prior is None else flat.pin(prior)['snapshot_sha256']),'E_PIN','complete snapshot parent chain differs')
  if rev==1:
   engine=s['engine_pins'];need(canon(receipt)==canon(genesis(store,h,engine))and 'policy_epoch_transition'not in s['relation_report'],'E_PIN','original genesis receipt differs')
  elif beginning:
   prev_epoch=decoded[n-2]
   need(receipt.get('schema')==EPOCH and type(receipt.get('epoch'))is int and receipt['epoch']==n and type(receipt.get('first_revision'))is int and receipt['first_revision']==rev and receipt.get('store_id')==store and receipt.get('previous_chain_sha256')==prev_epoch[-1] and canon(receipt.get('previous_program'))==canon(flat.pin(prior)) and receipt.get('previous_policy_sha256')==prev_epoch[2] and receipt.get('policy_sha256')==h and receipt.get('candidate_source_sha256')==sha(s['source']) and receipt.get('candidate_registry_sha256')==sha(s['relation_report']['identity_registry']) and receipt.get('checked_ir_sha256')==s['gate']['checked']['checked_ir_sha256'] and receipt.get('gate_sha256')==sha(s['gate']) and receipt.get('engine_pins_sha256')==sha(engine) and canon(s['relation_report'].get('policy_epoch_transition'))==canon(receipt),'E_PIN','exact epoch transition snapshot/lineage differs')
   if set(receipt) in (SCALAR_RECEIPT_FIELDS,SCALAR_RECEIPT_FIELDS|BATCH_FIELDS):scalar_receipt_proof(s,prior,receipt)
   if BATCH_FIELDS<=set(receipt):batch_receipt_proof(s,doc,receipt)
  else:
   need('policy_epoch_transition'not in s['relation_report'],'E_PIN','ordinary revision must not masquerade as new policy epoch')
   report=s['relation_report']
   if report.get('typed_structural_v2_planner_sha256')==SCALAR_FORMAL_SHA:
    scalar_receipt_proof(s,prior,report);need(canon(report['change']['scalar_formal_assignment_proof'])==canon(report['typed_structural_v2_scalar_formal_proof']),'E_PIN','ordinary exact current scalar proof differs')
  need(s['engine_pins']==engine and len(s['gate']['cases'])==len(doc['cases']),'E_ENGINE','same original engine and complete stored independent Gate required')
  prior=s
 exact_pin(flat,prior,loc['current_program']);return decoded,prior
def adapter_guard(adapter):
 path,raw,expected=adapter;need(path==pathlib.Path(__file__).absolute()and path.resolve()==path and hashlib.sha256(raw[0]).hexdigest()==expected and stat.S_IMODE(raw[1][2])==0o644 and capture(path)==raw,'E_STALE','exact dispatched adapter file identity changed');return expected
def watch_adapter(raw,adapter):
 adapter_guard(adapter);path,captured,_=adapter;need(path not in raw,'E_INPUT','adapter and external authority paths distinct');raw[path]=captured;distinct_inputs(raw)
def load_locator(p,core,adapter):
 adapter_sha=adapter_guard(adapter)
 raw=capture(local_path(p));loc=parse(raw[0]);need(type(loc)is dict and set(loc)==LOCATOR_FIELDS and loc['schema']==SCHEMA and loc['core']==str(core)and loc['core_sha256']==CORE_SHA and loc['edit_profile']==PROFILE and loc['epoch_adapter_sha256']==adapter_sha and type(loc['allow_policy_transition'])is bool and type(loc['allow_ordinary_edit'])is bool and type(loc['current_program'])is dict and set(loc['current_program'])==PIN_FIELDS,'E_PIN','exact explicit epoch locator/component required')
 pp=local_path(loc['policy']);need(pp!=p,'E_INPUT','locator and policy paths distinct');pr=capture(pp);need(raw[1][:2]!=pr[1][:2],'E_INPUT','locator and policy inode distinct');doc=parse(pr[0]);need(sha(doc)==loc['approved_spec_sha256'] and hashlib.sha256(pr[0]).hexdigest()==loc['policy_raw_sha256'],'E_POLICY','external independently approved current policy differs')
 need(loc['database_identity']==list(db_inode(loc['database'])),'E_STALE','externally pinned authority DB inode changed; no implicit clone or relocation');return loc,raw,pp,pr,doc
def read(a,result,*,adapter):
 adapter_guard(adapter);flat,rel,graph,draft,core=bootstrap(result);p=local_path(a.locator.absolute());loc,lr,pp,pr,doc=load_locator(p,core,adapter);pf=local_path(a.pin.absolute())if a.pin is not None else None;pinraw=capture(pf)if pf else None
 watch={p:lr,pp:pr};watch_adapter(watch,adapter);need(p!=pp,'E_INPUT','locator/policy paths distinct');
 if pf is not None:need(pf not in watch,'E_INPUT','Pin path distinct');watch[pf]=pinraw
 distinct_inputs(watch,loc['database']);identity=db_inode(loc['database']);c=open_db(loc['database'],expected=identity);v=c.execute('PRAGMA data_version').fetchone()[0]
 try:
  c.execute('BEGIN');rows,s=read_chain(c,flat,graph,core,loc)
  selected=s
  if pf:
   pin=parse(pinraw[0]);need(type(pin) is dict and set(pin)==PIN_FIELDS and type(pin['revision'])is int and 1<=pin['revision']<=s['revision'],'E_PIN','exact explicit historical/current Pin')
   if pin['revision']!=s['revision']:
    ep=max((e for e in rows if e[1]<=pin['revision']),key=lambda e:e[1])
    selected=verified_snapshot(flat,graph,core,ep[3],ep[2],row_at(c,loc['store_id'],pin['revision']),loc['store_id'])
   exact_pin(flat,selected,pin)
  ep=max((e for e in rows if e[1]<=selected['revision']),key=lambda e:e[1]);c.execute('COMMIT')
  need(c.execute('PRAGMA data_version').fetchone()[0]==v and db_inode(loc['database'])==identity and capture(p)==lr and capture(pp)==pr and (pf is None or capture(pf)==pinraw),'E_STALE','authority/locator changed during read');adapter_guard(adapter)
  return {'ok':True,'schema':'bind-standard-policy-epoch-read-v1','program':flat.pin(selected),'current_program':flat.pin(s),'selected_policy_sha256':ep[2],'selected_epoch':ep[0],'current_epoch':rows[-1][0],'epoch_chain_sha256':loc['epoch_chain_sha256'],'gate_sha256':sha(selected['gate']),'stored_gate_cases':len(selected['gate']['cases']),'source_sha256':sha(selected['source']),'registry_sha256':sha(selected['relation_report']['identity_registry']),'checked_ir_sha256':selected['gate']['checked']['checked_ir_sha256'],'historical':selected['revision']!=s['revision'],'read_only':True,'run_edit_or_approval_granted':False,'original_full_gate_reexecuted':False},0
 finally:c.close()
def staged_capture(path,doc):
 raw=capture(path);need(raw[0]==canon(doc)+b'\n','E_STALE','staged recovery locator bytes differ');return raw
def staged_guard(path,raw):
 need(capture(path)==raw,'E_STALE','staged recovery locator changed before/after CAS')
def verify_committed(flat,graph,core,loc,candidate,adapter):
 adapter_guard(adapter);identity=tuple(loc['database_identity']);c=open_db(loc['database'],expected=identity)
 try:
  v=c.execute('PRAGMA data_version').fetchone()[0];c.execute('BEGIN');rows,actual=read_chain(c,flat,graph,core,loc);need(actual==candidate,'E_STALE','actual current committed snapshot differs');c.execute('COMMIT')
  need(c.execute('PRAGMA data_version').fetchone()[0]==v and db_inode(loc['database'])==identity,'E_STALE','authority changed during committed readback');adapter_guard(adapter);return rows
 finally:c.close()
def late_result(error,flat,graph,core,loc,candidate,locator,staged,adapter):
 # Once publication was attempted, never invent rollback or encourage resubmit.
 # A failed file write is not a failed database transaction.
 verified=False;anchor=False
 try:verify_committed(flat,graph,core,loc,candidate,adapter);verified=True
 except Exception:pass
 if verified:
  try:
   staged_guard(locator,staged);loaded,_,_,_,_=load_locator(locator,core,adapter);need(loaded==loc,'E_PIN','recovery locator differs');anchor=True
  except Exception:pass
 return {'ok':False,'code':'E_POSTCOMMIT'if verified else 'E_COMMIT_UNCONFIRMED','error':str(error)[:500],'schema':'bind-standard-epoch-publication-outcome-v1','status':'committed_recovery_required'if verified else 'commit_state_unconfirmed','committed':True if verified else None,'program':flat.pin(candidate)if verified else None,'candidate_program':flat.pin(candidate),'recovery_locator':str(locator)if anchor else None,'recovery_locator_verified':anchor,'expected_recovery_locator_sha256':hashlib.sha256(staged[0]).hexdigest(),'retry_same_proposal':False,'next':'Use only the exact verified recovery locator to recover current Pin; if unavailable or commit unconfirmed, inspect actual authority before any new edit. Never resubmit the prior operation.'},1
def transition(a,result,*,Workspace,exact_config,publish_files,adapter):
 adapter_sha=adapter_guard(adapter);flat,rel,graph,draft,core=bootstrap(result);oldpath=local_path(a.previous_workspace.absolute());pf=local_path(a.previous_pin.absolute());p=local_path(a.policy.absolute());reqp=local_path(a.request.absolute());out=local_path(a.directory.absolute())
 root=pathlib.Path(result['root']).resolve();need(out.parent.is_dir()and not os.path.lexists(out)and not out.is_relative_to(root),'E_OUTPUT','explicit new absent locator directory required (same existing Store)')
 need(len({oldpath,pf,p,reqp})==4,'E_INPUT','explicit input paths distinct');raw={q:capture(q)for q in (oldpath,pf,p,reqp)};watch_adapter(raw,adapter);distinct_inputs(raw);program=parse(raw[pf][0]);doc=parse(raw[p][0]);request=parse(raw[reqp][0]);need(sha(doc)==a.approved_spec_sha256 and hashlib.sha256(raw[p][0]).hexdigest()==a.policy_raw_sha256 and hashlib.sha256(raw[reqp][0]).hexdigest()==a.request_raw_sha256,'E_POLICY','explicit independently reviewed candidate/policy canonical/raw digests required')
 need(type(request)is dict and type(program)is dict and len({oldpath,pf,p,reqp})==4,'E_INPUT','distinct explicit locator, Pin, rules, request required')
 current_doc=parse(raw[oldpath][0]);legacy=current_doc.get('schema')!='bind-standard-policy-epoch-locator-v1';need(not legacy,'E_SCOPE','fresh batch epoch transition only after explicit exact prior epoch adoption')
 if legacy:
  need(capture(oldpath)==raw[oldpath],'E_STALE','legacy locator changed before original exact parser');cfg=exact_config(oldpath);need(capture(oldpath)==raw[oldpath],'E_STALE','legacy locator changed during original exact parser');need(cfg['kind']=='flat'and cfg.get('edit_profile')==PROFILE and cfg.get('core_sha256')==CORE_SHA and cfg['writable'] and not cfg.get('frozen_head_sha256'),'E_SCOPE','explicit original writable pure graph-move authority required')
  db=cfg['database'];identity=db_inode(db);oldp=cfg['policy'];olddoc=parse(add_input(raw,oldp)[0]);distinct_inputs(raw,db);oldh=cfg['approved_spec_sha256'];ws=Workspace(cfg,write=False,local_query_current=True)
  try:s=ws.read(program,False);need(type(ws.impl.profile)is graph.Profile and type(ws.impl.engine)is graph.Engine and s['approved_spec_sha']==oldh,'E_SCOPE','exact original graph authority');need(epoch_state(ws.impl.db)is None,'E_SCOPE','legacy locator cannot transition after epoch adoption')
  finally:ws.close()
  need(db_inode(db)==identity and capture(oldpath)==raw[oldpath],'E_STALE','legacy DB/locator path changed during read')
  oldchain=None;priorrows=None
 else:
  loc,lr,oldp,opr,olddoc=load_locator(oldpath,core,adapter);need(lr==raw[oldpath],'E_STALE','old locator changed during exact parser authentication');need(loc['allow_policy_transition'],'E_READONLY','explicit trusted epoch transition scope required');need(oldp not in raw,'E_INPUT','current and new policy inputs distinct');raw[oldp]=opr;db=local_path(loc['database']);distinct_inputs(raw,db);identity=db_inode(db);oldh=loc['approved_spec_sha256'];c=open_db(db,expected=identity)
  try:
   c.execute('BEGIN');priorrows,s=read_chain(c,flat,graph,core,loc);exact_pin(flat,s,program);c.execute('COMMIT')
  finally:c.close()
  need(db_inode(db)==identity,'E_STALE','epoch DB path changed during read')
  oldchain=loc['epoch_chain_sha256']
 need(p!=oldp and not os.path.samefile(p,oldp)and sha(olddoc)==oldh and sha(doc)!=oldh and type(doc.get('revision'))is int and doc['revision']>olddoc['revision'],'E_POLICY','separately provided new independent rules with increasing label required')
 oldpolicy=checked_policy(flat,olddoc,oldh);newpolicy=checked_policy(flat,doc,a.approved_spec_sha256);rows,counts=comparison(olddoc,doc);need(sha(rows)==a.expected_transition_sha256,'E_STALE','explicit exact independently reviewed comparison differs')
 need(not legacy or (s['revision']==1 and s['parent'] is None),'E_SCOPE','first epoch adoption currently requires original initial revision')
 need(not s['source'].get('constraints')and not s['source'].get('role_scope')and s['source'].get('types')=={},'E_SCOPE','pure role-free initial graph route only')
 oldprofile=graph.Profile(oldpolicy,core,CORE_SHA);newprofile=graph.Profile(newpolicy,core,CORE_SHA);need(oldprofile.engine.pins==newprofile.engine.pins==s['engine_pins'],'E_ENGINE','same exact original engine only')
 # Only original typed structural composer or existing exact scalar leaf edit:
 # no supplied candidate source, no guessed business values.
 v2_binding=None;v2_prepared=None
 if request.get('schema')==V2_SCHEMA:
  expected=getattr(a,'structural_draft_sha256',None);need(hexsha(expected),'E_PIN','explicit original checked detached v2 draft raw SHA required')
  watch_v2(result,raw);distinct_inputs(raw,db);source,reg,change,v2_prepared,v2_binding=structural_v2(result,graph,oldprofile,s,request)
  need(expected==v2_binding['typed_structural_v2_draft_raw_sha256'],'E_STALE','reconstructed actual v2 draft raw SHA differs')
  report=copy.deepcopy(s['relation_report']);report['identity_registry']=reg
 elif request.get('schema')==draft.SCHEMA:
  need(getattr(a,'structural_draft_sha256',None)is None,'E_EDIT','v2 draft digest not accepted on v1 request')
  source,reg,change=draft.compose(s,request);report=copy.deepcopy(s['relation_report']);report['identity_registry']=reg
 elif request.get('op')=='standard_replace_leaf_v1':
  need(getattr(a,'structural_draft_sha256',None)is None,'E_EDIT','v2 draft digest not accepted on leaf request')
  source,_,plan=oldprofile.plan(s,request);reg=plan['identity_registry'];change=plan['change'];report=copy.deepcopy(s['relation_report']);report['identity_registry']=reg
 else:need(False,'E_EDIT','explicit original typed structural batch or scalar leaf only')
 need(type(report)is dict and not source.get('constraints')and not source.get('role_scope'),'E_SCOPE','no host/constraint/role authority change')
 from standard_direct_large import wire_from_direct,up
 wire,ports,_=wire_from_direct(source);orig,defs=up.views(wire);up.verify_nodes(wire,orig,defs,reg)
 oldwire,oldports,_=wire_from_direct(s['source']);need(canon(oldports)==canon(ports)and set(s['relation_report']['identity_registry']['live'])<=set(reg['live'])and s['relation_report']['identity_registry']['retired']==reg['retired'],'E_PIN','all original ports and numeric node identities retained')
 rev=s['revision']+1;lowered=newprofile.engine.lower(source)
 from typed_bundle_profile import eligibility
 eligibility(lowered);need(set(lowered)=={'schema','entry','packages'}and lowered['schema']=='bind-bundle-v1'and newpolicy.doc['ordinary_rule_pins'] is None,'E_SCOPE','complete original admitted pure lowered bundle has no protected bindings/manifest');prepared,gate,batch_binding=bind_fresh_batch(result,raw,db,graph,newprofile,source,rev,core);need(prepared['projection']['rows']=={} and prepared['check']['effect_mask']==0 and prepared['check']['requires_atomic'] is False and prepared['check']['may_pause'] is False,'E_SCOPE','actual original checked bundle confirms no protected bindings/effects');need(v2_prepared is None or prepared['check']['checked_ir_sha256']==v2_prepared['check']['checked_ir_sha256'],'E_PIN','new policy cannot alter independently replayed v2 checked IR');need(v2_binding is None or v2_binding['typed_structural_v2_planner_sha256']!=SCALAR_FORMAL_SHA or prepared['projection']['actual_translate_receipt_sha256']==v2_prepared['projection']['actual_translate_receipt_sha256'],'E_PIN','new policy cannot alter actual scalar proof candidate translation');need(gate['observed_guards']==[],'E_SCOPE','original no-guard execution only')
 from constraint_approval import before_publish_approved_constraints
 seal=before_publish_approved_constraints(base_pin=program,candidate_source=lowered,candidate_bindings=lowered.get('constraints',{}),gate=gate,approved_document=newpolicy.doc,external_approved_sha256=newpolicy.hash);need(seal is None,'E_SCOPE','only original no-binding prepublication hook admitted')
 need(gate['status']=='tested'and gate['spec_sha']==newpolicy.hash and gate['program_sha']==sha(source)and gate['checked']['revision']==rev and len(gate['cases'])==len(doc['cases']),'E_PIN','actual complete new independent Gate differs')
 if legacy:
  # Initial scope requires verified original rev1, no history ambiguity.
  need(s['revision']==1 and s['parent'] is None,'E_SCOPE','first epoch adoption currently requires original initial revision')
  g=genesis(s['store_id'],oldh,s['engine_pins']);oldchain=chain_digest(None,g);n=2
 else:n=len(priorrows)+1
 need(n<=MAX_EPOCHS and rev<=MAX_REVISIONS,'E_RESOURCE','bounded epoch/revision count')
 receipt={'schema':EPOCH,'epoch':n,'first_revision':rev,'store_id':s['store_id'],'previous_chain_sha256':oldchain,'previous_program':program,'previous_policy_sha256':oldh,'policy_sha256':newpolicy.hash,'policy_raw_sha256':a.policy_raw_sha256,'comparison_sha256':a.expected_transition_sha256,'request_sha256':sha(request),'request_raw_sha256':a.request_raw_sha256,'candidate_source_sha256':sha(source),'candidate_registry_sha256':sha(reg),'change_sha256':sha(change),'checked_ir_sha256':gate['checked']['checked_ir_sha256'],'gate_sha256':sha(gate),'engine_pins_sha256':sha(s['engine_pins'])}
 if v2_binding is not None:receipt={**receipt,**v2_binding}
 receipt.update(batch_gate_execution=batch_binding,batch_gate_execution_sha256=sha(batch_binding))
 chain=chain_digest(oldchain,receipt);history_keys=('editor_profile','definition_lifecycle','original_definition_retirements','clipboard_pastes','static_port_retirements','graph_edits');report={**{k:copy.deepcopy(s['relation_report'][k]) for k in history_keys},'identity_registry':reg,'policy_epoch_transition':receipt,'approval_impact':prepared['impact'],'state':'all_configured_gates_tested'}
 candidate=newprofile.snapshot(source,rev,s['store_id'],program['snapshot_sha256'],gate,report);newprofile.verify_snapshot(candidate);batch_receipt_proof(candidate,doc,receipt)
 if v2_binding is not None and v2_binding['typed_structural_v2_planner_sha256']==SCALAR_FORMAL_SHA:scalar_receipt_proof(candidate,s,receipt)
 freshloc={'schema':SCHEMA,'database':str(db),'store_id':s['store_id'],'core':str(core),'core_sha256':CORE_SHA,'edit_profile':PROFILE,'policy':str(p),'approved_spec_sha256':newpolicy.hash,'policy_raw_sha256':a.policy_raw_sha256,'epoch_chain_sha256':chain,'epoch_adapter_sha256':adapter_sha,'current_program':flat.pin(candidate),'allow_policy_transition':True,'database_identity':list(identity),'allow_ordinary_edit':bool(getattr(a,'allow_ordinary_edit',False)) if legacy else loc['allow_ordinary_edit']}
 # Stage recovery locator before CAS, never overwrite old config.
 out.mkdir(mode=0o700,exist_ok=False);locator=out/'epoch-locator.json';publish_files([(locator,canon(freshloc)+b'\n')]);staged=staged_capture(locator,freshloc)
 attempted=False
 c=open_db(db,True,expected=identity)
 try:
  c.execute('BEGIN IMMEDIATE')
  try:
   staged_guard(locator,staged);need(db_inode(db)==identity and all(capture(q)==r for q,r in raw.items()),'E_STALE','explicit approval/request/config changed before CAS');oldprofile.engine.verify_pins();newprofile.engine.verify_pins()
   rawh=raw_head(c,s['store_id']);need(rawh==(s['revision'],program['snapshot_sha256'],canon(s)),'E_STALE','original head CAS lost')
   if legacy:
    need(epoch_state(c)is None and original_approval(c)==(oldh,canon(olddoc)) and c.execute('SELECT count(*) FROM history').fetchone()[0]==0,'E_STALE','original initial authority changed')
    c.execute(TABLE);c.execute('INSERT INTO policy_epochs VALUES(?,?,?,?,?,?)',(1,1,oldh,canon(olddoc),canon(g),oldchain))
   else:
    currentrows,actual=read_chain(c,flat,graph,core,loc);need(currentrows==priorrows and actual==s,'E_STALE','prior epoch chain changed')
   c.execute('INSERT INTO policy_epochs VALUES(?,?,?,?,?,?)',(n,rev,newpolicy.hash,canon(doc),canon(receipt),chain));c.execute('INSERT INTO history VALUES(?,?,?)',(s['revision'],program['snapshot_sha256'],canon(s)))
   update=c.execute('UPDATE head SET rev=?,digest=?,snapshot=? WHERE single=1 AND id=? AND rev=? AND digest=?',(rev,sha(candidate),canon(candidate),s['store_id'],s['revision'],program['snapshot_sha256']))
   need(update.rowcount==1,'E_STALE','original head CAS lost')
   rr,actual=read_chain(c,flat,graph,core,freshloc);need(actual==candidate and rr[-1][-1]==chain,'E_PIN','transactional epoch verification differs')
   staged_guard(locator,staged);need(db_inode(db)==identity and all(capture(q)==r for q,r in raw.items()),'E_STALE','authority/approval changed before COMMIT');attempted=True;c.execute('COMMIT')
  except BaseException:
   if c.in_transaction:c.execute('ROLLBACK')
   raise
 except Exception as e:
  try:c.close()
  except Exception:pass
  if attempted:return late_result(e,flat,graph,core,freshloc,candidate,locator,staged,adapter)
  raise
 try:c.close()
 except Exception as e:
  if attempted:return late_result(e,flat,graph,core,freshloc,candidate,locator,staged,adapter)
  raise
 # DB and locator files aren't crash-atomic: the prepublished exact locator
 # permits read-only verified recovery of the committed current Pin.
 try:
  rows=verify_committed(flat,graph,core,freshloc,candidate,adapter);staged_guard(locator,staged);need(all(capture(q)==r for q,r in raw.items()),'E_STALE','original approval/request/config changed after durable CAS')
  pp=out/'pin.json';publish_files([(pp,canon(flat.pin(candidate))+b'\n')]);staged_guard(locator,staged);need(capture(pp)[0]==canon(flat.pin(candidate))+b'\n','E_STALE','published Pin differs');adapter_guard(adapter)
 except Exception as e:return late_result(e,flat,graph,core,freshloc,candidate,locator,staged,adapter)
 return {'ok':True,'schema':'bind-standard-policy-epoch-transition-v1','program':flat.pin(candidate),'previous_program':program,'epoch':n,'policy_epoch_receipt':receipt,'epoch_chain_sha256':chain,'locator':str(locator),'gate_sha256':sha(gate),'actual_gate_cases':len(gate['cases']),'same_store':True,'old_policy_archived':True,'old_approval_not_transferred':True,'old_approved_singleton_unchanged':True,'ordinary_epoch_edit_or_run_supported':True,'output_recovery':'read explicit exact epoch locator to recover current Pin if Pin publication interrupted'},0

def adopt(a,result,*,publish_files,adapter):
 """Explicit exact locator reissue, not a Store/engine/policy migration."""
 adapter_sha=adapter_guard(adapter);flat,rel,graph,draft,core=bootstrap(result)
 import project_policy_epoch_scalar_formal as old
 here=pathlib.Path(result['current_cli']).resolve().parent
 oldpath=here/'project_policy_epoch_scalar_formal.py';oldraw=capture(oldpath);component(old,oldpath,PREVIOUS_SCALAR_SHA);need(hashlib.sha256(oldraw[0]).hexdigest()==PREVIOUS_SCALAR_SHA,'E_ENGINE','exact previous scalar-formal epoch reader identity');oldadapter=(oldpath,oldraw,PREVIOUS_SCALAR_SHA);old.adapter_guard(oldadapter)
 lp=local_path(a.locator.absolute());pf=local_path(a.pin.absolute());initial_lr=capture(lp);pr=capture(pf);doc=parse(initial_lr[0])
 oldcore=local_path(doc['core']);need(oldcore.is_file()and digest(oldcore)==CORE_SHA and stat.S_IMODE(oldcore.stat().st_mode)==0o755,'E_ENGINE','explicit previous installed core still exact required')
 loc,lr,pp,praw,policy=old.load_locator(lp,oldcore,oldadapter);need(lr==initial_lr,'E_STALE','old locator changed during exact parser authentication')
 need(type(a.allow_ordinary_edit)is bool and (not a.allow_ordinary_edit or loc['allow_ordinary_edit']),'E_READONLY','no upgrade of prior readonly authority')
 need(len({lp,pf,pp})==3,'E_INPUT','locator, Pin, policy paths distinct');watch={lp:lr,pf:pr,pp:praw};watch_adapter(watch,adapter);need(oldpath not in watch and capture(oldpath)==oldraw,'E_STALE','previous interval reader identity changed');watch[oldpath]=oldraw;distinct_inputs(watch,loc['database'])
 identity=db_inode(loc['database']);c=open_db(loc['database'],expected=identity);dv=c.execute('PRAGMA data_version').fetchone()[0]
 def watch_guard():
  need(c.execute('PRAGMA data_version').fetchone()[0]==dv and all(capture(q)==v for q,v in watch.items()) and db_inode(loc['database'])==identity,'E_STALE','original authority changed during explicit locator reissue')
 try:
  c.execute('BEGIN');rows,s=old.read_chain(c,flat,graph,core,loc);exact_pin(flat,s,parse(pr[0]))
  out=local_path(a.directory.absolute());root=pathlib.Path(result['root']).resolve();need(out.parent.is_dir()and not os.path.lexists(out)and not out.is_relative_to(root),'E_OUTPUT','fresh absent locator directory required')
  newloc={**loc,'core':str(core),'epoch_adapter_sha256':adapter_sha,'allow_ordinary_edit':loc['allow_ordinary_edit']}
  rows2,s2=read_chain(c,flat,graph,core,newloc);need(s==s2 and rows==rows2,'E_PIN','new exact interval verifier differs from previous original');c.execute('COMMIT');watch_guard()
  out.mkdir(mode=0o700,exist_ok=False);publish_files([(out/'epoch-locator.json',canon(newloc)+b'\n'),(out/'pin.json',canon(flat.pin(s))+b'\n')]);watch_guard()
 finally:c.close()
 return {'ok':True,'schema':'bind-standard-epoch-ordinary-locator-reissued-v1','program':flat.pin(s),'locator':str(out/'epoch-locator.json'),'epoch_chain_sha256':loc['epoch_chain_sha256'],'same_store':True,'database_write':False,'new_policy_approval':False,'ordinary_edit_explicitly_enabled':loc['allow_ordinary_edit'],'scope':'same exact previous verified current Pin, core bytes, epoch chain, policy and DB inode; explicit locator reissue only'},0

def ordinary(a,result,*,publish_files,adapter):
 """Explicit common project run/preview/commit on this exact epoch locator."""
 adapter_guard(adapter);flat,rel,graph,draft,core=bootstrap(result);action=a.project_action
 need(action in ('run','preview','commit')and a.locator is not None and a.pin is not None,'E_INPUT','explicit epoch locator and exact current ProgramPin required')
 lp=local_path(a.locator.absolute());pf=local_path(a.pin.absolute());loc,lr,pp,pr,doc=load_locator(lp,core,adapter);pinraw=capture(pf);program=parse(pinraw[0]);identity=db_inode(loc['database'])
 need(len({lp,pf,pp})==3,'E_INPUT','locator, Pin, policy paths distinct');raw={lp:lr,pf:pinraw,pp:pr};watch_adapter(raw,adapter);distinct_inputs(raw,loc['database']);need(getattr(a,'next_pin',None)is None,'E_INPUT','epoch never accepts batch/legacy next-pin output')
 def guard():
  need(db_inode(loc['database'])==identity and all(capture(p)==v for p,v in raw.items()),'E_STALE','explicit epoch authority locator/approval/input changed')
 c=open_db(loc['database'],expected=identity);dv=c.execute('PRAGMA data_version').fetchone()[0]
 try:
  c.execute('BEGIN');rows,s=read_chain(c,flat,graph,core,loc);exact_pin(flat,s,program)
  policy=checked_policy(flat,doc,loc['approved_spec_sha256']);profile=graph.Profile(policy,core,CORE_SHA);need(profile.engine.pins==s['engine_pins'],'E_ENGINE','exact original active engine')
  if action=='run':
   need(getattr(a,'next_locator_directory',None)is None,'E_INPUT','run has no locator output')
   need(a.entry is None or(type(a.entry)is str and bool(a.entry)),'E_INPUT','explicit empty entry not admitted');entry=a.entry or (s['source']['entry']['package']+'@'+s['source']['entry']['version']+'::'+s['source']['entry']['def'])
   need(entry in {q['entry']for q in policy.doc['cases']},'E_SCOPE','only exact independently observed pure entry; run is not additional approval')
   if a.args_file is not None:
    ap=local_path(a.args_file.absolute());args=parse(add_input(raw,ap,65536)[0]);distinct_inputs(raw,loc['database'])
   else:args=parse(a.args.encode())if a.args is not None and len(a.args.encode())<=65536 else None
   need(type(args)is dict and len(canon(args))<=65536,'E_INPUT','explicit bounded JSON arguments required')
   lowered=profile.engine.lower(s['source'])
   try:
    run=profile.engine.call(lowered,s['revision'],'run',entry=entry,args=args)
    ck=s['gate']['checked'];need(run['checked_ir_sha256']==ck['checked_ir_sha256'] and run['resolved_graph_sha256']==ck['resolved_graph_sha256'] and type(run['revision'])is int and run['revision']==s['revision'] and run['source_sha256']==sha(lowered) and run['entry']==entry,'E_PIN','actual original run differs from accepted checked source')
   except Exception:
    c.execute('COMMIT');guard();need(c.execute('PRAGMA data_version').fetchone()[0]==dv,'E_STALE','authority changed during actual runtime failure');raise
   c.execute('COMMIT');guard();need(c.execute('PRAGMA data_version').fetchone()[0]==dv,'E_STALE','authority changed during actual run')
   return {'ok':True,'schema':'bind-standard-epoch-ordinary-run-v1','program':program,'policy_sha256':policy.hash,'epoch':rows[-1][0],'epoch_chain_sha256':loc['epoch_chain_sha256'],'core':run,'value':run['value'],'runtime_execution':True,'new_approval_or_gate':False},0
  need(loc['allow_ordinary_edit'],'E_READONLY','explicit trusted ordinary edit scope required')
  reqp=local_path(a.request_file.absolute());req=parse(add_input(raw,reqp,65536)[0]);distinct_inputs(raw,loc['database'])
  need(type(req)is dict,'E_EDIT','explicit original ordinary leaf or typed structural v2 request')
  is_v2=req.get('schema')==V2_SCHEMA
  if is_v2:
   watch_v2(result,raw);distinct_inputs(raw,loc['database']);source,reg,change,prepared,binding=structural_v2(result,graph,profile,s,req)
   report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':program,'request':copy.deepcopy(req),'candidate_source_sha256':sha(source),'candidate_revision':s['revision']+1,'change':change,'approval_impact':prepared['impact'],'checked_receipt_sha256':sha(prepared['check']),'engine_pins':profile.engine.pins,'approved_spec_sha256':policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':reg,'definition_lifecycle':copy.deepcopy(graph.v.metadata(s)),'original_definition_retirements':copy.deepcopy(graph.previous.history(s)),'clipboard_pastes':copy.deepcopy(graph.clip.history(s)),'static_port_retirements':copy.deepcopy(graph.prev.history(s)),'graph_edits':copy.deepcopy(graph.history(s)),**binding}
   report['preview_token']=sha(report)
  else:
   need(req.get('op')=='standard_replace_leaf_v1','E_EDIT','exact original ordinary scalar leaf replacement or explicit v2 schema only');source,prepared,report=profile.plan(s,req)
  profile.require_ready(report,report['preview_token'])
  # preserve original planner and exact original registry/port identities.
  from standard_direct_large import wire_from_direct,up
  wr,ports,_=wire_from_direct(source);oldwr,oldports,_=wire_from_direct(s['source']);orig,defs=up.views(wr);reg=report['identity_registry'];up.verify_nodes(wr,orig,defs,reg)
  oldreg=s['relation_report']['identity_registry']
  need(canon(ports)==canon(oldports) and s['revision']<MAX_REVISIONS,'E_SCOPE','same original stable ports and bounded history required')
  if is_v2:
   need(set(reg['live'])==set(oldreg['live'])|set(change['allocated_node_ids']) and not(set(oldreg['live'])&set(change['allocated_node_ids']))and oldreg['retired']==reg['retired'],'E_PIN','exact v2 preserved old IDs, explicit allocated IDs and tombstones')
  else:need(reg==oldreg,'E_SCOPE','same original stable leaf identities required')
  original_token=report['preview_token'];token=sha({'schema':'bind-standard-epoch-ordinary-preview-token-v1','program':program,'epoch_chain_sha256':loc['epoch_chain_sha256'],'current_independent_policy_sha256':policy.hash,'original_preview_token':original_token,'request_raw_sha256':hashlib.sha256(raw[reqp][0]).hexdigest(),'locator_raw_sha256':hashlib.sha256(lr[0]).hexdigest()})
  c.execute('COMMIT');guard();need(c.execute('PRAGMA data_version').fetchone()[0]==dv,'E_STALE','authority changed during exact original preview')
 finally:c.close()
 if action=='preview':
  need(getattr(a,'next_locator_directory',None)is None,'E_INPUT','preview has no locator output')
  return {'ok':True,'schema':'bind-standard-epoch-ordinary-preview-v1','program':program,'preview':{**report,'original_preview_token':original_token,'preview_token':token,'epoch_chain_sha256':loc['epoch_chain_sha256'],'policy_epoch':rows[-1][0]},'business_accepted':False,'committed':False},0
 need(a.preview_token==token,'E_STALE','explicit prior exact same-epoch preview token differs')
 out=local_path(a.next_locator_directory.absolute())if a.next_locator_directory is not None else None;root=pathlib.Path(result['root']).resolve()
 need(out is not None and out.parent.is_dir()and not os.path.lexists(out)and not out.is_relative_to(root),'E_OUTPUT','fresh explicit next locator directory required; existing locator immutable')
 # Reuse actual original Profile.validate, including actual complete existing
 # Gate + original prepublication hook, then actual original Project._publish.
 gate,final=profile.validate(s,source,prepared,report)
 need(gate['status']=='tested'and gate['spec_sha']==policy.hash and gate['program_sha']==sha(source)and gate['checked']['revision']==s['revision']+1 and len(gate['cases'])==len(policy.doc['cases'])and gate['checked']['checked_ir_sha256']==prepared['check']['checked_ir_sha256'] and 'policy_epoch_transition'not in final,'E_PIN','actual same-policy complete original candidate gate required')
 snap=profile.snapshot(source,s['revision']+1,s['store_id'],program['snapshot_sha256'],gate,final);profile.verify_snapshot(snap)
 if final.get('typed_structural_v2_planner_sha256')==SCALAR_FORMAL_SHA:
  scalar_receipt_proof(snap,s,final);need(canon(final['change']['scalar_formal_assignment_proof'])==canon(final['typed_structural_v2_scalar_formal_proof']),'E_PIN','prospective ordinary exact current scalar proof differs')
 nextloc={**loc,'current_program':flat.pin(snap)};guard()
 out.mkdir(mode=0o700,exist_ok=False);dst=out/'epoch-locator.json';publish_files([(dst,canon(nextloc)+b'\n')]);staged=staged_capture(dst,nextloc)
 class EpochProject(rel.Project):
  # Do not rewrite original Project/engine or immutable genesis approved row.
  # _publish invokes require_policy under its original BEGIN IMMEDIATE.
  def require_policy(self):
   guard();staged_guard(dst,staged);self.policy.verify();actual,current=read_chain(self.db,flat,graph,core,loc)
   need(actual==rows and current==s and self.policy.hash==loc['approved_spec_sha256'],'E_STALE','exact prior epoch authority changed before original CAS');guard();staged_guard(dst,staged)
 project=EpochProject(loc['database'],policy,profile,readonly=False,create=False);published=False
 try:
  guard();staged_guard(dst,staged)
  actual=project._publish(s,snap);published=True
 except Exception as e:
  try:project.close()
  except Exception:pass
  if published or isinstance(e,sqlite3.Error):return late_result(e,flat,graph,core,nextloc,snap,dst,staged,adapter)
  raise
 try:project.close()
 except Exception as e:return late_result(e,flat,graph,core,nextloc,snap,dst,staged,adapter)
 try:
  need(actual==snap,'E_PIN','original Project CAS candidate differs');guard();staged_guard(dst,staged)
  newrows=verify_committed(flat,graph,core,nextloc,snap,adapter);need(newrows==rows,'E_PIN','same unchanged policy epoch required')
  guard();staged_guard(dst,staged);publish_files([(out/'pin.json',canon(flat.pin(snap))+b'\n')]);staged_guard(dst,staged);need(capture(out/'pin.json')[0]==canon(flat.pin(snap))+b'\n','E_STALE','published Pin differs');adapter_guard(adapter)
 except Exception as e:return late_result(e,flat,graph,core,nextloc,snap,dst,staged,adapter)
 return {'ok':True,'schema':'bind-standard-epoch-ordinary-commit-v1','program':flat.pin(snap),'previous_program':program,'locator':str(dst),'policy_epoch':rows[-1][0],'epoch_chain_sha256':loc['epoch_chain_sha256'],'approved_spec_sha256':policy.hash,'actual_gate_cases':len(gate['cases']),'gate_sha256':sha(gate),'new_policy_epoch_created':False,'original_project_cas':True,'old_locator_unchanged':True,'original_approval_unchanged':True},0
