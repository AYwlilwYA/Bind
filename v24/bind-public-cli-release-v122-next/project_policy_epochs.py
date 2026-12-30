"""Explicit same-Store independent policy epochs, narrow graph-move authority.
Initial version: transition and authenticated read only. Ordinary edit/run
using an epoch locator is NOT admitted; original locator fails closed.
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
MAX_EPOCHS=32
TABLE='CREATE TABLE policy_epochs(epoch INTEGER PRIMARY KEY,first_rev INTEGER NOT NULL UNIQUE,spec_sha TEXT NOT NULL,spec_data BLOB NOT NULL,receipt BLOB NOT NULL,chain_sha TEXT NOT NULL UNIQUE)'
LOCATOR_FIELDS={'schema','database','store_id','core','core_sha256','edit_profile','policy','approved_spec_sha256','policy_raw_sha256','epoch_chain_sha256','epoch_adapter_sha256','current_program','allow_policy_transition','database_identity'}
PIN_FIELDS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
RECEIPT_FIELDS={'schema','epoch','first_revision','store_id','previous_chain_sha256','previous_program','previous_policy_sha256','policy_sha256','policy_raw_sha256','comparison_sha256','request_sha256','request_raw_sha256','candidate_source_sha256','candidate_registry_sha256','change_sha256','checked_ir_sha256','gate_sha256','engine_pins_sha256'}
def hexsha(x):return type(x)is str and len(x)==64 and all(c in '0123456789abcdef'for c in x)
def digest(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def local_path(p):
 p=pathlib.Path(p);need(p.is_absolute()and p.resolve()==p,'E_INPUT','explicit exact regular local path');return p
def db_inode(p):
 p=local_path(p);s=p.stat();need(stat.S_ISREG(s.st_mode),'E_STORE','existing regular authority DB required');return(s.st_dev,s.st_ino,s.st_mode)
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
 if str(pkg)not in sys.path:sys.path.insert(0,str(pkg))
 import flat_profile,relations,standard_graph_move,standard_typed_structural_batch_draft
 for m,p in zip((flat_profile,relations,standard_graph_move,standard_typed_structural_batch_draft),expected):component(m,p,expected[p])
 core=root/'bind-v37-flow-fix/bind-core-flow-fix';need(core.resolve()==core and core.is_file()and digest(core)==CORE_SHA and stat.S_IMODE(core.stat().st_mode)==0o755,'E_ENGINE','exact core')
 return flat_profile,relations,standard_graph_move,standard_typed_structural_batch_draft,core
def checked_policy(flat,doc,h):
 need(type(doc)is dict and doc.get('ordinary_rule_pins')is None and doc.get('schema')=='bind-approved-flat-workspace-v1','E_SCOPE','plain independent finite rule document only')
 q=flat.FlatPolicy(doc,h);q.verify();return q
def verified_snapshot(flat,graph,core,doc,h,row,store):
 need(row is not None,'E_PIN','requested exact snapshot missing')
 rev,dig,blob=row;s=parse(bytes(blob));need(type(rev)is int and rev>=1 and canon(s)==bytes(blob)and sha(s)==dig and s['revision']==rev and s['store_id']==store and s['approved_spec_sha']==h,'E_PIN','snapshot identity/policy/bytes differs')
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
def read_chain(c,flat,graph,core,loc):
 store=loc['store_id'];head=raw_head(c,store);rows=epoch_state(c)
 need(rows is not None and 2<=len(rows)<=MAX_EPOCHS and head[0]==len(rows),'E_STORE','exact consecutive epoch authority required; ordinary intervening revisions not admitted')
 history=c.execute('SELECT rev FROM history ORDER BY rev').fetchall();need(history==[(i,)for i in range(1,head[0])],'E_STORE','exact consecutive history only')
 oldh,oldb=original_approval(c);prev=None;lastrev=0;checked=[];engine=None
 for i,(n,rev,h,b,r,d) in enumerate(rows,1):
  b=bytes(b);r=bytes(r);doc=parse(b);receipt=parse(r)
  need(n==i and type(rev)is int and rev==i and lastrev<rev<=head[0] and canon(doc)==b and canon(receipt)==r and sha(doc)==h and chain_digest(prev,receipt)==d,'E_PIN','exact canonical epoch order, document or digest differs')
  checked_policy(flat,doc,h)
  s=verified_snapshot(flat,graph,core,doc,h,row_at(c,store,rev),store)
  if i==1:
   need(rev==1 and s['parent'] is None and h==oldh and b==oldb and receipt==genesis(store,h,s['engine_pins']),'E_PIN','immutable original approved genesis differs');engine=s['engine_pins']
  else:
   pn,pr,ph,pb,_,pd=checked[-1];need(type(receipt)is dict and set(receipt)==RECEIPT_FIELDS and doc['revision']>pb['revision'] and all(hexsha(receipt[k])for k in RECEIPT_FIELDS if k.endswith('_sha256')),'E_POLICY','exact epoch receipt and increasing policy revision required');review_rows,_=comparison(pb,doc);need(sha(review_rows)==receipt.get('comparison_sha256'),'E_POLICY','epoch comparison context differs');old=verified_snapshot(flat,graph,core,pb,ph,row_at(c,store,rev-1),store)
   need(s['parent']==flat.pin(old)['snapshot_sha256'] and receipt.get('schema')==EPOCH and receipt.get('epoch')==i and receipt.get('first_revision')==rev and receipt.get('store_id')==store and receipt.get('previous_chain_sha256')==prev and receipt.get('previous_program')==flat.pin(old) and receipt.get('previous_policy_sha256')==ph and receipt.get('policy_sha256')==h and receipt.get('candidate_source_sha256')==sha(s['source']) and receipt.get('candidate_registry_sha256')==sha(s['relation_report']['identity_registry']) and receipt.get('checked_ir_sha256')==s['gate']['checked']['checked_ir_sha256'] and receipt.get('gate_sha256')==sha(s['gate']) and receipt.get('engine_pins_sha256')==sha(engine) and s['relation_report'].get('policy_epoch_transition')==receipt,'E_PIN','exact epoch transition snapshot/lineage differs')
  need(s['engine_pins']==engine,'E_ENGINE','engine transition not authorized');checked.append((n,rev,h,doc,receipt,d));prev=d;lastrev=rev
 need(checked[-1][1]==head[0] and checked[-1][2]==loc['approved_spec_sha256'] and prev==loc['epoch_chain_sha256'] and checked[-1][4]['policy_raw_sha256']==loc['policy_raw_sha256'],'E_POLICY','external current approved policy/raw/chain pin differs')
 current=verified_snapshot(flat,graph,core,checked[-1][3],checked[-1][2],head,store)
 need(current['engine_pins']==engine,'E_ENGINE','current engine differs');exact_pin(flat,current,loc['current_program'])
 return checked,current
def load_locator(p,core):
 raw=capture(local_path(p));loc=parse(raw[0]);need(type(loc)is dict and set(loc)==LOCATOR_FIELDS and loc['schema']==SCHEMA and loc['core']==str(core)and loc['core_sha256']==CORE_SHA and loc['edit_profile']==PROFILE and loc['epoch_adapter_sha256']==digest(pathlib.Path(__file__).resolve()) and type(loc['allow_policy_transition'])is bool and type(loc['current_program'])is dict and set(loc['current_program'])==PIN_FIELDS,'E_PIN','exact explicit epoch locator/component required')
 pp=local_path(loc['policy']);pr=capture(pp);doc=parse(pr[0]);need(sha(doc)==loc['approved_spec_sha256'] and hashlib.sha256(pr[0]).hexdigest()==loc['policy_raw_sha256'],'E_POLICY','external independently approved current policy differs')
 need(loc['database_identity']==list(db_inode(loc['database'])),'E_STALE','externally pinned authority DB inode changed; no implicit clone or relocation');return loc,raw,pp,pr,doc
def read(a,result):
 flat,rel,graph,draft,core=bootstrap(result);p=local_path(a.locator.absolute());loc,lr,pp,pr,doc=load_locator(p,core);pf=local_path(a.pin.absolute())if a.pin is not None else None;pinraw=capture(pf)if pf else None
 identity=db_inode(loc['database']);c=open_db(loc['database'],expected=identity);v=c.execute('PRAGMA data_version').fetchone()[0]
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
  need(c.execute('PRAGMA data_version').fetchone()[0]==v and db_inode(loc['database'])==identity and capture(p)==lr and capture(pp)==pr and (pf is None or capture(pf)==pinraw),'E_STALE','authority/locator changed during read')
  return {'ok':True,'schema':'bind-standard-policy-epoch-read-v1','program':flat.pin(selected),'current_program':flat.pin(s),'selected_policy_sha256':ep[2],'selected_epoch':ep[0],'current_epoch':rows[-1][0],'epoch_chain_sha256':loc['epoch_chain_sha256'],'gate_sha256':sha(selected['gate']),'stored_gate_cases':len(selected['gate']['cases']),'source_sha256':sha(selected['source']),'registry_sha256':sha(selected['relation_report']['identity_registry']),'checked_ir_sha256':selected['gate']['checked']['checked_ir_sha256'],'historical':selected['revision']!=s['revision'],'read_only':True,'run_edit_or_approval_granted':False,'original_full_gate_reexecuted':False},0
 finally:c.close()
def transition(a,result,*,Workspace,exact_config,publish_files):
 flat,rel,graph,draft,core=bootstrap(result);oldpath=local_path(a.previous_workspace.absolute());pf=local_path(a.previous_pin.absolute());p=local_path(a.policy.absolute());reqp=local_path(a.request.absolute());out=local_path(a.directory.absolute())
 root=pathlib.Path(result['root']).resolve();need(out.parent.is_dir()and not os.path.lexists(out)and not out.is_relative_to(root),'E_OUTPUT','explicit new absent locator directory required (same existing Store)')
 raw={q:capture(q)for q in (oldpath,pf,p,reqp)};program=parse(raw[pf][0]);doc=parse(raw[p][0]);request=parse(raw[reqp][0]);need(sha(doc)==a.approved_spec_sha256 and hashlib.sha256(raw[p][0]).hexdigest()==a.policy_raw_sha256 and hashlib.sha256(raw[reqp][0]).hexdigest()==a.request_raw_sha256,'E_POLICY','explicit independently reviewed candidate/policy canonical/raw digests required')
 need(type(request)is dict and type(program)is dict and len({oldpath,pf,p,reqp})==4,'E_INPUT','distinct explicit locator, Pin, rules, request required')
 current_doc=parse(raw[oldpath][0]);legacy=current_doc.get('schema')!='bind-standard-policy-epoch-locator-v1'
 if legacy:
  cfg=exact_config(oldpath);need(cfg['kind']=='flat'and cfg.get('edit_profile')==PROFILE and cfg.get('core_sha256')==CORE_SHA and cfg['writable'] and not cfg.get('frozen_head_sha256'),'E_SCOPE','explicit original writable pure graph-move authority required')
  db=cfg['database'];identity=db_inode(db);oldp=cfg['policy'];raw[oldp]=capture(oldp);olddoc=parse(raw[oldp][0]);oldh=cfg['approved_spec_sha256'];ws=Workspace(cfg,write=False,local_query_current=True)
  try:s=ws.read(program,False);need(type(ws.impl.profile)is graph.Profile and type(ws.impl.engine)is graph.Engine and s['approved_spec_sha']==oldh,'E_SCOPE','exact original graph authority');need(epoch_state(ws.impl.db)is None,'E_SCOPE','legacy locator cannot transition after epoch adoption')
  finally:ws.close()
  need(db_inode(db)==identity,'E_STALE','legacy DB path changed during read')
  oldchain=None;priorrows=None
 else:
  loc,lr,oldp,opr,olddoc=load_locator(oldpath,core);need(loc['allow_policy_transition'],'E_READONLY','explicit trusted epoch transition scope required');raw[oldp]=opr;db=local_path(loc['database']);identity=db_inode(db);oldh=loc['approved_spec_sha256'];c=open_db(db,expected=identity)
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
 if request.get('schema')==draft.SCHEMA:
  source,reg,change=draft.compose(s,request);report=copy.deepcopy(s['relation_report']);report['identity_registry']=reg
 elif request.get('op')=='standard_replace_leaf_v1':
  source,_,plan=oldprofile.plan(s,request);reg=plan['identity_registry'];change=plan['change'];report=copy.deepcopy(s['relation_report']);report['identity_registry']=reg
 else:need(False,'E_EDIT','explicit original typed structural batch or scalar leaf only')
 need(type(report)is dict and not source.get('constraints')and not source.get('role_scope'),'E_SCOPE','no host/constraint/role authority change')
 from standard_direct_large import wire_from_direct,up
 wire,ports,_=wire_from_direct(source);orig,defs=up.views(wire);up.verify_nodes(wire,orig,defs,reg)
 oldwire,oldports,_=wire_from_direct(s['source']);need(canon(oldports)==canon(ports)and set(s['relation_report']['identity_registry']['live'])<=set(reg['live'])and s['relation_report']['identity_registry']['retired']==reg['retired'],'E_PIN','all original ports and numeric node identities retained')
 rev=s['revision']+1;lowered=newprofile.engine.lower(source)
 from typed_bundle_profile import eligibility
 eligibility(lowered);need(set(lowered)=={'schema','entry','packages'}and lowered['schema']=='bind-bundle-v1'and newpolicy.doc['ordinary_rule_pins'] is None,'E_SCOPE','complete original admitted pure lowered bundle has no protected bindings/manifest');prepared=newprofile.engine.prepare(source,rev);need(prepared['projection']['rows']=={} and prepared['check']['effect_mask']==0 and prepared['check']['requires_atomic'] is False and prepared['check']['may_pause'] is False,'E_SCOPE','actual original checked bundle confirms no protected bindings/effects');gate=newprofile.engine.verify(source,prepared);need(gate['observed_guards']==[],'E_SCOPE','original no-guard execution only')
 from constraint_approval import before_publish_approved_constraints
 seal=before_publish_approved_constraints(base_pin=program,candidate_source=lowered,candidate_bindings=lowered.get('constraints',{}),gate=gate,approved_document=newpolicy.doc,external_approved_sha256=newpolicy.hash);need(seal is None,'E_SCOPE','only original no-binding prepublication hook admitted')
 need(gate['status']=='tested'and gate['spec_sha']==newpolicy.hash and gate['program_sha']==sha(source)and gate['checked']['revision']==rev and len(gate['cases'])==len(doc['cases']),'E_PIN','actual complete new independent Gate differs')
 if legacy:
  # Initial scope requires verified original rev1, no history ambiguity.
  need(s['revision']==1 and s['parent'] is None,'E_SCOPE','first epoch adoption currently requires original initial revision')
  g=genesis(s['store_id'],oldh,s['engine_pins']);oldchain=chain_digest(None,g);n=2
 else:n=len(priorrows)+1
 need(n<=MAX_EPOCHS,'E_RESOURCE','bounded epoch count')
 receipt={'schema':EPOCH,'epoch':n,'first_revision':rev,'store_id':s['store_id'],'previous_chain_sha256':oldchain,'previous_program':program,'previous_policy_sha256':oldh,'policy_sha256':newpolicy.hash,'policy_raw_sha256':a.policy_raw_sha256,'comparison_sha256':a.expected_transition_sha256,'request_sha256':sha(request),'request_raw_sha256':a.request_raw_sha256,'candidate_source_sha256':sha(source),'candidate_registry_sha256':sha(reg),'change_sha256':sha(change),'checked_ir_sha256':gate['checked']['checked_ir_sha256'],'gate_sha256':sha(gate),'engine_pins_sha256':sha(s['engine_pins'])}
 chain=chain_digest(oldchain,receipt);report={**report,'identity_registry':reg,'policy_epoch_transition':receipt,'approval_impact':prepared['impact'],'state':'all_configured_gates_tested'}
 candidate=newprofile.snapshot(source,rev,s['store_id'],program['snapshot_sha256'],gate,report);newprofile.verify_snapshot(candidate)
 freshloc={'schema':SCHEMA,'database':str(db),'store_id':s['store_id'],'core':str(core),'core_sha256':CORE_SHA,'edit_profile':PROFILE,'policy':str(p),'approved_spec_sha256':newpolicy.hash,'policy_raw_sha256':a.policy_raw_sha256,'epoch_chain_sha256':chain,'epoch_adapter_sha256':digest(pathlib.Path(__file__).resolve()),'current_program':flat.pin(candidate),'allow_policy_transition':True,'database_identity':list(identity)}
 # Stage recovery locator before CAS, never overwrite old config.
 out.mkdir(mode=0o700,exist_ok=False);locator=out/'epoch-locator.json';publish_files([(locator,canon(freshloc)+b'\n')])
 c=open_db(db,True,expected=identity)
 try:
  c.execute('BEGIN IMMEDIATE')
  try:
   need(db_inode(db)==identity and all(capture(q)==r for q,r in raw.items()),'E_STALE','explicit approval/request/config changed before CAS');oldprofile.engine.verify_pins();newprofile.engine.verify_pins()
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
   need(db_inode(db)==identity,'E_STALE','authority DB path changed before COMMIT');c.execute('COMMIT')
  except BaseException:c.execute('ROLLBACK');raise
 finally:c.close()
 # DB and locator files aren't crash-atomic: the prepublished exact locator
 # permits read-only verified recovery of the committed current Pin.
 c=open_db(db,expected=identity)
 try:
  c.execute('BEGIN');rows,x=read_chain(c,flat,graph,core,freshloc);need(x==candidate and db_inode(db)==identity,'E_STALE','current epoch changed after actual commit');c.execute('COMMIT')
 finally:c.close()
 pp=out/'pin.json';publish_files([(pp,canon(flat.pin(candidate))+b'\n')])
 return {'ok':True,'schema':'bind-standard-policy-epoch-transition-v1','program':flat.pin(candidate),'previous_program':program,'epoch':n,'policy_epoch_receipt':receipt,'epoch_chain_sha256':chain,'locator':str(locator),'gate_sha256':sha(gate),'actual_gate_cases':len(gate['cases']),'same_store':True,'old_policy_archived':True,'old_approval_not_transferred':True,'old_approved_singleton_unchanged':True,'ordinary_epoch_edit_or_run_supported':False,'output_recovery':'read explicit exact epoch locator to recover current Pin if Pin publication interrupted'},0
