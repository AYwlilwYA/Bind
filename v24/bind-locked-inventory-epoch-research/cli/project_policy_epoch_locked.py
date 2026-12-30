"""Narrow locked ordinary policy epoch. Original engine, lock, Store and Gate; no profile/core migration. Only scalar literal transitions and read/run/preview."""
import copy,hashlib,os,pathlib,sqlite3,stat,sys
from project_policy_transition_review import capture,parse,canon,sha,comparison,need
SCHEMA='bind-standard-policy-epoch-locator-v1'
EPOCH='bind-standard-independent-policy-epoch-v1'
PROFILE='standard-0.1-workbench-direct-large-locked'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
FLAT_SHA='ac79f4650d95bccec609c90bd89d10d7b4afe37db6f7bbc3277c443273e65137'
CAS_SHA='c5d28742efef77624942a6c10c791b1588b9f2be536bc94711af8d71677a09ae'
LOCKED_SHA='bfb2f9a0907f3fa77e043e1e068c33dfefd40c3952e6e456a039df54d394c14d'
LOCK_IMPORT_SHA='c19bc2ba0e3bb6c943b57aece4a1692dc287c3545c491e390d4c88f6453cb213'
DIRECT_SHA='2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08'
MAX_EPOCHS=32
MAX_REVISIONS=32
TABLE='CREATE TABLE policy_epochs(epoch INTEGER PRIMARY KEY,first_rev INTEGER NOT NULL UNIQUE,spec_sha TEXT NOT NULL,spec_data BLOB NOT NULL,receipt BLOB NOT NULL,chain_sha TEXT NOT NULL UNIQUE)'
LOCATOR_FIELDS={'schema','database','store_id','core','core_sha256','edit_profile','policy','approved_spec_sha256','policy_raw_sha256','epoch_chain_sha256','epoch_adapter_sha256','current_program','allow_policy_transition','database_identity','allow_ordinary_edit'}
PIN_FIELDS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
RECEIPT_FIELDS={'schema','epoch','first_revision','store_id','previous_chain_sha256','previous_program','previous_policy_sha256','policy_sha256','policy_raw_sha256','comparison_sha256','request_sha256','request_raw_sha256','candidate_source_sha256','candidate_registry_sha256','change_sha256','checked_ir_sha256','gate_sha256','engine_pins_sha256'}
RECEIPT_FIELDS|={'library_lock_provenance_sha256','old_preview_token','request','old_checked_receipt_sha256'}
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
 expected={pkg/'flat_profile.py':FLAT_SHA,pkg/'relations.py':CAS_SHA,here/'standard_locked_project.py':LOCKED_SHA,here/'standard_locked_import.py':LOCK_IMPORT_SHA,here/'standard_direct_large.py':DIRECT_SHA}
 need(all(p.resolve()==p and p.is_file()and digest(p)==h for p,h in expected.items()),'E_ENGINE','exact original locked epoch components')
 if str(pkg)not in sys.path:sys.path.insert(0,str(pkg))
 import flat_profile,relations,standard_locked_project,standard_locked_import,standard_direct_large
 for m,p in zip((flat_profile,relations,standard_locked_project,standard_locked_import,standard_direct_large),expected):component(m,p,expected[p])
 core=root/'bind-v37-flow-fix/bind-core-flow-fix';need(core.resolve()==core and core.is_file()and digest(core)==CORE_SHA and stat.S_IMODE(core.stat().st_mode)==0o755,'E_ENGINE','exact core')
 return flat_profile,relations,standard_locked_project,None,core
PLAIN_LOCATOR_FIELDS={'schema','kind','database','store_id','writable','policy','approved_spec_sha256','core','core_sha256','edit_profile'}
def plain_locked_config(cfg,core):
 return (type(cfg)is dict and set(cfg)==PLAIN_LOCATOR_FIELDS and cfg.get('schema')=='bind-public-workspace-v1' and cfg.get('kind')=='flat' and cfg.get('edit_profile')==PROFILE and cfg.get('writable') is True and cfg.get('core_sha256')==CORE_SHA and pathlib.Path(cfg['core'])==core)
def strict_scope(s,graph):
 src=s['source'];g=s['gate'];ck=g['checked'];rep=s['relation_report'];proof=rep.get('library_lock_provenance')
 need(type(proof)is dict and rep.get('editor_profile')==graph.base.PROFILE and not src.get('constraints')and src.get('role_scope')==[] and src.get('types')=={} and ck['effect_mask']==0 and ck['requires_atomic'] is False and ck['may_pause'] is False and ck['independent_transport_verified'] is True and g['observed_guards']==[] and g['projection']['rows']=={},'E_SCOPE','exact ordinary locked pure authority only')
 graph.locks.validate(src,proof,graph.base,initial=s['revision']==1)
 return proof
def check_gate(s,doc):
 g=s['gate'];rows=g['cases'];need(len(rows)==len(doc['cases']),'E_PIN','complete original independent Gate required')
 for got,want in zip(rows,doc['cases']):
  a=got['actual'];need(got['id']==want['id'] and got['entry']==want['entry'] and got['args_sha256']==sha(want['args']) and got['expected_sha256']==got['actual_sha256']==sha(want['expected'])==sha(a['value']) and a['checked_ir_sha256']==g['checked']['checked_ir_sha256'] and type(a['revision'])is int and a['revision']==s['revision'],'E_PIN','exact original stored complete business evidence')
def leaf(graph,s,req):
 need(type(req)is dict and set(req)=={'op','node_id','old_node_sha','value'} and req['op']=='standard_replace_leaf_v1','E_EDIT','one exact scalar literal replacement only')
 old=graph.base.canon_node(s,req['node_id']);new=req['value'];loc=graph.base.tn.resolve(s['relation_report']['identity_registry'],req['node_id'])
 proof=strict_scope(s,graph); app=proof['app']; owner=app['id']+'@'+app['version']+'::'
 need(loc['definition_id'].startswith(owner) and type(old)is dict and type(new)is dict and set(old)==set(new)=={'op','value'} and old['op']==new['op']=='const' and type(old['value']) is type(new['value']) and type(new['value']) in (int,bool,str) and old!=new and sha(old)==req['old_node_sha'],'E_EDIT','exact changed app-owned same-type scalar literal required')
 if type(new['value'])is int:need(-(1<<63)<=new['value']<(1<<63),'E_BOUNDS','signed i64 literal')
 src,reg,change=graph.base.replace(s,req);graph.locks.validate(src,proof,graph.base)
 _,oldports,_=graph.base.wire_from_direct(s['source']);_,ports,_=graph.base.wire_from_direct(src)
 need(reg==s['relation_report']['identity_registry'] and ports==oldports and change['allocated_node_ids']==[],'E_PIN','exact existing node/port identities required')
 return src,reg,change
def watch_engine(raw,engine,db):
 engine.verify_pins()
 core=pathlib.Path(engine.core).resolve()
 if core in raw:need(hashlib.sha256(raw[core][0]).hexdigest()==CORE_SHA,'E_ENGINE','watched core differs')
 else:need(hashlib.sha256(add_input(raw,core)[0]).hexdigest()==CORE_SHA,'E_ENGINE','exact original core bytes')
 for k,p in engine.components.items():
  p=pathlib.Path(p).resolve()
  if p in raw:need(hashlib.sha256(raw[p][0]).hexdigest()==engine.pins[k],'E_ENGINE','watched component pin differs')
  else:need(hashlib.sha256(add_input(raw,p)[0]).hexdigest()==engine.pins[k],'E_ENGINE','exact original engine component bytes')
 distinct_inputs(raw,db)
def checked_policy(flat,doc,h):
 need(type(doc)is dict and doc.get('ordinary_rule_pins')is None and doc.get('schema')=='bind-approved-flat-workspace-v1','E_SCOPE','plain independent finite rule document only')
 q=flat.FlatPolicy(doc,h);q.verify();return q
def verified_snapshot(flat,graph,core,doc,h,row,store):
 need(row is not None,'E_PIN','requested exact snapshot missing')
 rev,dig,blob=row;s=parse(bytes(blob));need(type(rev)is int and rev>=1 and canon(s)==bytes(blob)and sha(s)==dig and type(s['revision'])is int and s['revision']==rev and s['store_id']==store and s['approved_spec_sha']==h,'E_PIN','snapshot identity/policy/bytes differs')
 policy=checked_policy(flat,doc,h);profile=graph.LockedDirectProfile(policy,core,CORE_SHA);profile.engine.verify_pins()
 need(s['engine_pins']==profile.engine.pins,'E_ENGINE','exact snapshot engine differs');profile.verify_snapshot(s);strict_scope(s,graph);check_gate(s,doc)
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
 need(db_inode(loc['database'])==tuple(loc['database_identity']),'E_STALE','declared epoch DB inode changed before chain read');store=loc['store_id'];head=raw_head(c,store);rows=epoch_state(c)
 need(rows is not None and 2<=len(rows)<=MAX_EPOCHS and len(rows)==head[0]<=MAX_REVISIONS,'E_STORE','bounded complete interval policy epoch authority required')
 histories=c.execute('SELECT rev,digest,snapshot FROM history ORDER BY rev').fetchall()
 need([r[0]for r in histories]==list(range(1,head[0])),'E_STORE','exact contiguous complete history required')
 snapshots={r[0]:r for r in histories+[head]}
 oldh,oldb=original_approval(c);prev=None;lastrev=0;decoded=[]
 for i,(n,rev,h,b,r,d) in enumerate(rows,1):
  b=bytes(b);r=bytes(r);doc=parse(b);receipt=parse(r)
  need(type(n)is int and n==i and type(rev)is int and rev==i and lastrev<rev<=head[0] and canon(doc)==b and canon(receipt)==r and sha(doc)==h and chain_digest(prev,receipt)==d,'E_PIN','exact canonical epoch order, document or digest differs')
  checked_policy(flat,doc,h)
  if i==1:need(rev==1 and h==oldh and b==oldb,'E_PIN','immutable original approved genesis differs')
  else:
   prevdoc=decoded[-1][3];review_rows,_=comparison(prevdoc,doc)
   need(type(receipt)is dict and set(receipt)==RECEIPT_FIELDS and type(doc['revision']) is int and doc['revision']>prevdoc['revision'] and sha(review_rows)==receipt.get('comparison_sha256') and all(hexsha(receipt[k])for k in receipt if k.endswith('_sha256')) and hexsha(receipt['old_preview_token']),'E_POLICY','exact locked epoch receipt/comparison and increasing policy revision required')
  decoded.append((n,rev,h,doc,receipt,d));prev=d;lastrev=rev
 need(decoded[-1][2]==loc['approved_spec_sha256'] and prev==loc['epoch_chain_sha256'] and decoded[-1][4]['policy_raw_sha256']==loc['policy_raw_sha256'],'E_POLICY','external current approved policy/raw/chain pin differs')
 starts={r[1]:r for r in decoded};engine=None;prior=None;active=None
 for rev in range(1,head[0]+1):
  beginning=starts.get(rev)
  if beginning:active=beginning
  n,first,h,doc,receipt,d=active;s=verified_snapshot(flat,graph,core,doc,h,snapshots[rev],store);proof=s['relation_report']['library_lock_provenance']
  need(s['revision']==rev and s['parent']==(None if prior is None else flat.pin(prior)['snapshot_sha256']),'E_PIN','complete snapshot parent chain differs')
  if rev==1:
   engine=s['engine_pins'];need(canon(receipt)==canon(genesis(store,h,engine))and 'policy_epoch_transition'not in s['relation_report'],'E_PIN','original genesis receipt differs')
  elif beginning:
   prev_epoch=decoded[n-2]
   need(receipt.get('schema')==EPOCH and type(receipt.get('epoch'))is int and receipt['epoch']==n and type(receipt.get('first_revision'))is int and receipt['first_revision']==rev and receipt.get('store_id')==store and receipt.get('previous_chain_sha256')==prev_epoch[-1] and canon(receipt.get('previous_program'))==canon(flat.pin(prior)) and receipt.get('previous_policy_sha256')==prev_epoch[2] and receipt.get('policy_sha256')==h and receipt.get('candidate_source_sha256')==sha(s['source']) and receipt.get('candidate_registry_sha256')==sha(s['relation_report']['identity_registry']) and receipt.get('checked_ir_sha256')==s['gate']['checked']['checked_ir_sha256'] and receipt.get('gate_sha256')==sha(s['gate']) and receipt.get('engine_pins_sha256')==sha(engine) and canon(s['relation_report'].get('policy_epoch_transition'))==canon(receipt),'E_PIN','exact epoch transition snapshot/lineage differs')
   src,reg,change=leaf(graph,prior,receipt['request'])
   need(sha(receipt['request'])==receipt['request_sha256'] and src==s['source'] and reg==s['relation_report']['identity_registry'] and sha(change)==receipt['change_sha256'] and sha(s['gate']['checked'])==receipt['old_checked_receipt_sha256'] and sha(proof)==receipt['library_lock_provenance_sha256']==sha(prior['relation_report']['library_lock_provenance']),'E_PIN','exact original locked scalar transition lineage')
  else:need(False,'E_STORE','ordinary same-policy revision not admitted by this narrow adapter')
  need(s['engine_pins']==engine and len(s['gate']['cases'])==len(doc['cases']),'E_ENGINE','same original engine and complete stored independent Gate required')
  prior=s
 exact_pin(flat,prior,loc['current_program']);need(db_inode(loc['database'])==tuple(loc['database_identity']),'E_STALE','declared epoch DB inode changed after chain read');return decoded,prior
def adapter_guard(adapter):
 path,raw,expected=adapter;need(path==pathlib.Path(__file__).absolute()and path.resolve()==path and hashlib.sha256(raw[0]).hexdigest()==expected and stat.S_IMODE(raw[1][2])==0o644 and capture(path)==raw,'E_STALE','exact dispatched adapter file identity changed');return expected
def watch_adapter(raw,adapter):
 adapter_guard(adapter);path,captured,_=adapter;need(path not in raw,'E_INPUT','adapter and external authority paths distinct');raw[path]=captured;distinct_inputs(raw)
def load_locator(p,core,adapter):
 adapter_sha=adapter_guard(adapter)
 raw=capture(local_path(p));loc=parse(raw[0]);need(type(loc)is dict and set(loc)==LOCATOR_FIELDS and loc['schema']==SCHEMA and loc['core']==str(core)and loc['core_sha256']==CORE_SHA and loc['edit_profile']==PROFILE and loc['epoch_adapter_sha256']==adapter_sha and type(loc['allow_policy_transition'])is bool and loc['allow_ordinary_edit'] is False and type(loc['current_program'])is dict and set(loc['current_program'])==PIN_FIELDS,'E_PIN','exact explicit epoch locator/component required')
 pp=local_path(loc['policy']);need(pp!=p,'E_INPUT','locator and policy paths distinct');pr=capture(pp);need(raw[1][:2]!=pr[1][:2],'E_INPUT','locator and policy inode distinct');doc=parse(pr[0]);need(sha(doc)==loc['approved_spec_sha256'] and hashlib.sha256(pr[0]).hexdigest()==loc['policy_raw_sha256'],'E_POLICY','external independently approved current policy differs')
 need(type(loc['database_identity']) is list and all(type(x)is int for x in loc['database_identity']) and loc['database_identity']==list(db_inode(loc['database'])),'E_STALE','externally pinned authority DB inode changed; no implicit clone or relocation');return loc,raw,pp,pr,doc
def read(a,result,*,adapter):
 adapter_guard(adapter);flat,rel,graph,draft,core=bootstrap(result);p=local_path(a.locator.absolute());loc,lr,pp,pr,doc=load_locator(p,core,adapter);pf=local_path(a.pin.absolute())if a.pin is not None else None;pinraw=capture(pf)if pf else None
 watch={p:lr,pp:pr};watch_adapter(watch,adapter);need(p!=pp,'E_INPUT','locator/policy paths distinct');
 if pf is not None:need(pf not in watch,'E_INPUT','Pin path distinct');watch[pf]=pinraw
 distinct_inputs(watch,loc['database']);identity=tuple(loc['database_identity']);need(db_inode(loc['database'])==identity,'E_STALE','declared epoch DB inode changed before read');c=open_db(loc['database'],expected=identity);v=c.execute('PRAGMA data_version').fetchone()[0]
 try:
  profile=graph.LockedDirectProfile(checked_policy(flat,doc,loc['approved_spec_sha256']),core,CORE_SHA);watch_engine(watch,profile.engine,loc['database']);c.execute('BEGIN');rows,s=read_chain(c,flat,graph,core,loc)
  selected=s
  if pf:
   pin=parse(pinraw[0]);need(type(pin) is dict and set(pin)==PIN_FIELDS and type(pin['revision'])is int and 1<=pin['revision']<=s['revision'],'E_PIN','exact explicit historical/current Pin')
   if pin['revision']!=s['revision']:
    ep=max((e for e in rows if e[1]<=pin['revision']),key=lambda e:e[1])
    selected=verified_snapshot(flat,graph,core,ep[3],ep[2],row_at(c,loc['store_id'],pin['revision']),loc['store_id'])
   exact_pin(flat,selected,pin)
  ep=max((e for e in rows if e[1]<=selected['revision']),key=lambda e:e[1]);c.execute('COMMIT')
  need(c.execute('PRAGMA data_version').fetchone()[0]==v and db_inode(loc['database'])==identity and all(capture(q)==z for q,z in watch.items()),'E_STALE','authority/locator/engine changed during read');profile.engine.verify_pins();adapter_guard(adapter)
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
 need(type(request)is dict and type(program)is dict and len({oldpath,pf,p,reqp})==4 and hexsha(getattr(a,'preview_token',None)) and not getattr(a,'allow_ordinary_edit',False) and getattr(a,'structural_draft_sha256',None) is None,'E_INPUT','explicit old original preview token; no structural or ordinary-edit grant')
 current_doc=parse(raw[oldpath][0]);legacy=current_doc.get('schema')!='bind-standard-policy-epoch-locator-v1'
 if legacy:
  need(capture(oldpath)==raw[oldpath],'E_STALE','legacy locator changed before original exact parser');cfg=exact_config(oldpath);need(capture(oldpath)==raw[oldpath],'E_STALE','legacy locator changed during original exact parser');need(plain_locked_config(cfg,core),'E_SCOPE','explicit original writable pure locked ordinary authority required')
  db=cfg['database'];identity=db_inode(db);oldp=cfg['policy'];olddoc=parse(add_input(raw,oldp)[0]);distinct_inputs(raw,db);oldh=cfg['approved_spec_sha256'];ws=Workspace(cfg,write=False,local_query_current=True)
  try:s=ws.read(program,False);need(type(ws.impl.profile)is graph.LockedDirectProfile and type(ws.impl.engine)is graph.Engine and s['approved_spec_sha']==oldh,'E_SCOPE','exact original locked authority');need(epoch_state(ws.impl.db)is None,'E_SCOPE','legacy locator cannot transition after epoch adoption')
  finally:ws.close()
  need(db_inode(db)==identity and capture(oldpath)==raw[oldpath],'E_STALE','legacy DB/locator path changed during read')
  oldchain=None;priorrows=None
 else:
  loc,lr,oldp,opr,olddoc=load_locator(oldpath,core,adapter);need(lr==raw[oldpath],'E_STALE','old locator changed during exact parser authentication');need(loc['allow_policy_transition'],'E_READONLY','explicit trusted epoch transition scope required');need(oldp not in raw,'E_INPUT','current and new policy inputs distinct');raw[oldp]=opr;db=local_path(loc['database']);distinct_inputs(raw,db);identity=tuple(loc['database_identity']);need(db_inode(db)==identity,'E_STALE','declared epoch DB inode changed before transition');oldh=loc['approved_spec_sha256'];c=open_db(db,expected=identity)
  try:
   c.execute('BEGIN');priorrows,s=read_chain(c,flat,graph,core,loc);exact_pin(flat,s,program);c.execute('COMMIT')
  finally:c.close()
  need(db_inode(db)==identity,'E_STALE','epoch DB path changed during read')
  oldchain=loc['epoch_chain_sha256']
 need(p!=oldp and not os.path.samefile(p,oldp)and sha(olddoc)==oldh and sha(doc)!=oldh and type(doc.get('revision'))is int and doc['revision']>olddoc['revision'],'E_POLICY','separately provided new independent rules with increasing label required')
 oldpolicy=checked_policy(flat,olddoc,oldh);newpolicy=checked_policy(flat,doc,a.approved_spec_sha256);rows,counts=comparison(olddoc,doc);need(sha(rows)==a.expected_transition_sha256,'E_STALE','explicit exact independently reviewed comparison differs')
 need(not legacy or (s['revision']==1 and s['parent'] is None),'E_SCOPE','first epoch adoption currently requires original initial revision')
 need(not s['source'].get('constraints')and not s['source'].get('role_scope')and s['source'].get('types')=={},'E_SCOPE','pure role-free initial locked route only')
 oldprofile=graph.LockedDirectProfile(oldpolicy,core,CORE_SHA);newprofile=graph.LockedDirectProfile(newpolicy,core,CORE_SHA);need(oldprofile.engine.pins==newprofile.engine.pins==s['engine_pins'],'E_ENGINE','same exact original engine only')
 proof=strict_scope(s,graph);watch_engine(raw,oldprofile.engine,db);watch_engine(raw,newprofile.engine,db)
 source,reg,change=leaf(graph,s,request);candidate,oldprepared,plan=oldprofile.plan(s,request)
 need(candidate==source and plan['identity_registry']==reg and plan['change']==change and plan['library_lock_provenance']==proof and plan['preview_token']==a.preview_token and plan['candidate_source_sha256']==sha(source) and canon(plan['program'])==canon(program) and plan['approved_spec_sha256']==oldh,'E_STALE','exact old original locked preview token/request/source/registry required')
 oldprofile.require_ready(plan,a.preview_token)
 rev=s['revision']+1;lowered=newprofile.engine.lower(source)
 from typed_bundle_profile import eligibility
 eligibility(lowered);need(set(lowered)=={'schema','entry','packages'}and lowered['schema']=='bind-bundle-v1'and newpolicy.doc['ordinary_rule_pins'] is None,'E_SCOPE','original pure checked transport without protected bindings')
 prepared=newprofile.engine.prepare(source,rev)
 need(prepared['projection']['rows']=={} and prepared['check']['effect_mask']==0 and prepared['check']['requires_atomic'] is False and prepared['check']['may_pause'] is False and prepared['check']['independent_transport_verified'] is True and prepared['check']==oldprepared['check'] and prepared['projection']['actual_translate_receipt_sha256']==oldprepared['projection']['actual_translate_receipt_sha256'],'E_PIN','same actual original candidate check/IR/translation under new policy')
 gate=newprofile.engine.verify(source,prepared);need(gate['observed_guards']==[],'E_SCOPE','original no-guard execution only')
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
 receipt.update(library_lock_provenance_sha256=sha(proof),old_preview_token=a.preview_token,request=copy.deepcopy(request),old_checked_receipt_sha256=plan['checked_receipt_sha256'])
 chain=chain_digest(oldchain,receipt);report={k:copy.deepcopy(v) for k,v in s['relation_report'].items() if k not in ('policy_epoch_transition','approval_impact','state','request','change','preview_token')};report.update(identity_registry=reg,policy_epoch_transition=receipt,approval_impact=prepared['impact'],state='all_configured_gates_tested')
 candidate=newprofile.snapshot(source,rev,s['store_id'],program['snapshot_sha256'],gate,report);newprofile.verify_snapshot(candidate);strict_scope(candidate,graph);check_gate(candidate,doc)
 freshloc={'schema':SCHEMA,'database':str(db),'store_id':s['store_id'],'core':str(core),'core_sha256':CORE_SHA,'edit_profile':PROFILE,'policy':str(p),'approved_spec_sha256':newpolicy.hash,'policy_raw_sha256':a.policy_raw_sha256,'epoch_chain_sha256':chain,'epoch_adapter_sha256':adapter_sha,'current_program':flat.pin(candidate),'allow_policy_transition':True,'database_identity':list(identity),'allow_ordinary_edit':False}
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
 return {'ok':True,'schema':'bind-standard-policy-epoch-transition-v1','program':flat.pin(candidate),'previous_program':program,'epoch':n,'policy_epoch_receipt':receipt,'epoch_chain_sha256':chain,'locator':str(locator),'gate_sha256':sha(gate),'actual_gate_cases':len(gate['cases']),'same_store':True,'old_policy_archived':True,'old_approval_not_transferred':True,'old_approved_singleton_unchanged':True,'ordinary_epoch_edit_or_run_supported':False,'ordinary_epoch_run_and_preview_supported':True,'same_policy_commit_supported':False,'output_recovery':'read explicit exact epoch locator to recover current Pin if Pin publication interrupted'},0

def ordinary(a,result,*,publish_files,adapter):
 """Explicit common project run/preview/commit on this exact epoch locator."""
 adapter_guard(adapter);flat,rel,graph,draft,core=bootstrap(result);action=a.project_action
 need(action in ('run','preview')and a.locator is not None and a.pin is not None,'E_INPUT','explicit epoch locator and exact current ProgramPin required')
 lp=local_path(a.locator.absolute());pf=local_path(a.pin.absolute());loc,lr,pp,pr,doc=load_locator(lp,core,adapter);pinraw=capture(pf);program=parse(pinraw[0]);identity=tuple(loc['database_identity']);need(db_inode(loc['database'])==identity,'E_STALE','declared epoch DB inode changed before ordinary operation')
 need(len({lp,pf,pp})==3,'E_INPUT','locator, Pin, policy paths distinct');raw={lp:lr,pf:pinraw,pp:pr};watch_adapter(raw,adapter);distinct_inputs(raw,loc['database']);need(getattr(a,'next_pin',None)is None and getattr(a,'next_locator_directory',None)is None,'E_INPUT','locked epoch read/preview has no publication output')
 def guard():
  profile.engine.verify_pins();need(db_inode(loc['database'])==identity and all(capture(p)==v for p,v in raw.items()),'E_STALE','explicit epoch authority locator/approval/input/engine changed')
 c=open_db(loc['database'],expected=identity);dv=c.execute('PRAGMA data_version').fetchone()[0]
 try:
  policy=checked_policy(flat,doc,loc['approved_spec_sha256']);profile=graph.LockedDirectProfile(policy,core,CORE_SHA);watch_engine(raw,profile.engine,loc['database']);c.execute('BEGIN');rows,s=read_chain(c,flat,graph,core,loc);exact_pin(flat,s,program);need(profile.engine.pins==s['engine_pins'],'E_ENGINE','exact original active engine')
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
  reqp=local_path(a.request_file.absolute());req=parse(add_input(raw,reqp,65536)[0]);distinct_inputs(raw,loc['database'])
  src,reg,change=leaf(graph,s,req);candidate,prepared,report=profile.plan(s,req)
  need(candidate==src and report['identity_registry']==reg and report['change']==change and report['library_lock_provenance']==s['relation_report']['library_lock_provenance'],'E_PIN','exact original locked preview')
  c.execute('COMMIT');guard();need(c.execute('PRAGMA data_version').fetchone()[0]==dv,'E_STALE','authority changed during preview')
  return {'ok':True,**report},0
 finally:c.close()
def initial_review(a,result,*,Workspace,exact_config,read_json,adapter):
 from project_policy_transition_review import invoke
 need(a.previous_workspace is not None and a.previous_pin is not None,'E_INPUT','explicit current workspace and Pin required')
 flat,rel,graph,_,core=bootstrap(result);w=local_path(a.previous_workspace.absolute());pf=local_path(a.previous_pin.absolute());draft=local_path(a.policy.absolute())
 raw={p:capture(p)for p in (w,pf,draft)};need(len(raw)==3,'E_INPUT','distinct review inputs');watch_adapter(raw,adapter);cfg=exact_config(w)
 need(capture(w)==raw[w] and plain_locked_config(cfg,core),'E_SCOPE','exact initial locked authority only')
 db=local_path(cfg['database']);identity=db_inode(db);add_input(raw,cfg['policy']);distinct_inputs(raw,db)
 ws=Workspace(cfg,write=False,local_query_current=True)
 try:
  con=ws.impl.db;dv=con.execute('PRAGMA data_version').fetchone()[0];pin=parse(raw[pf][0]);s=ws.read(pin,False)
  need(type(ws.impl.profile)is graph.LockedDirectProfile and type(ws.impl.engine)is graph.Engine,'E_SCOPE','exact original locked authority')
  ck=s['gate']['checked'];src=s['source']
  eligible=(s['revision']==1 and s['parent'] is None and epoch_state(con)is None and not src.get('constraints') and src.get('role_scope')==[] and src.get('types')=={} and ck['effect_mask']==0 and ck['requires_atomic'] is False and ck['may_pause'] is False and ck['independent_transport_verified'] is True and s['gate']['observed_guards']==[] and s['gate']['projection']['rows']=={})
  if eligible:strict_scope(s,graph);check_gate(s,ws.impl.policy.doc);watch_engine(raw,ws.impl.engine,db)
  rec,rc=invoke(a,result,Workspace=Workspace,exact_config=exact_config,read_json=read_json)
  need(rc==0 and rec['ok'] and canon(rec['program'])==canon(pin) and rec['original_approved_policy_sha256']==s['approved_spec_sha'] and rec['draft_raw_sha256']==hashlib.sha256(raw[draft][0]).hexdigest(),'E_STALE','original review differs')
  need(ws.read(pin,False)==s and con.execute('PRAGMA data_version').fetchone()[0]==dv and db_inode(db)==identity and all(capture(p)==v for p,v in raw.items()),'E_STALE','exact initial authority/review changed')
  if eligible:rec.update(same_store_policy_transition_supported=True,locked_scalar_epoch_only=True,explicit_original_preview_token_required=True)
  return rec,rc
 finally:ws.close()
