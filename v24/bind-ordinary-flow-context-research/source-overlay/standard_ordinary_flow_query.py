"""Current ordinary GraphMove structural flow, read-only, no target inference."""
from pathlib import Path
import hashlib, json, os, stat, tempfile, sqlite3
from experiments.object_view import need, Error, sha, canon
import standard_ordinary_goal_scope as scope
import standard_goal_workflow as workflow
import standard_ordinary_goal_diagnose as guard
import flow_view

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
GRAPH=scope.GRAPH
OBSERVER='993ae5dbf5b29b02e45b89eecdaad2ffcd17ade46d5be130f45d4ada5d316811'
FIXED='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
FORBID=('package_entry','library_lock','library_dir','connection_gate','context_goal_store','core','core_sha256','root','checked_evidence','flow_output','diagram_output','analysis_output','branch_evidence','branch_evidence_sha256','trace_evidence','trace_evidence_sha256','evidence_dir','approved_target','approved_target_sha256','target_case','target_occurrence','causal_evidence','causal_evidence_sha256','repair_roles','repair_roles_sha256')
FIELDS={'relation','select','detail','section','offset','limit','kind','role','max_bytes','expected_source_sha256','expected_graph_sha256','analysis'}
CAPS=(4*1024*1024,16*1024*1024)
def stamp(path,cap):
 p=Path(path);need(p.is_absolute() and p.resolve()==p,'E_INPUT','canonical regular external authority path required')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size<=cap and a.st_blocks*512<=cap,'E_RESOURCE','bounded independent regular authority file required')
  h=hashlib.sha256();n=0
  while True:
   b=os.read(fd,1024*1024)
   if not b:break
   n+=len(b);need(n<=cap,'E_RESOURCE','authority size changed');h.update(b)
  ident=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
  need(n==a.st_size and ident(a)==ident(os.fstat(fd))==ident(p.stat(follow_symlinks=False)),'E_STALE','authority changed during read')
  return h.hexdigest(),ident(a)
 finally:os.close(fd)
def sidecar_state(db, protected):
 # SQLite read-only WAL-mode sync may create empty WAL and normal SHM.
 # Never recover, delete, checkpoint, tolerate non-empty WAL or aliases.
 need(not os.path.lexists(str(db)+'-journal'),'E_STALE','SQLite journal present; no recovery')
 used=set(protected);total=Path(db).stat(follow_symlinks=False).st_size;out={}
 for name,limit in (('wal',0),('shm',64*1024)):
  q=Path(str(db)+'-'+name)
  if not os.path.lexists(q):out[name]=None;continue
  st=q.stat(follow_symlinks=False)
  need(q.resolve()==q and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and (st.st_dev,st.st_ino) not in used,'E_STALE','SQLite synchronization alias or nonregular sidecar')
  need(st.st_size<=limit and st.st_blocks*512<=limit,'E_STALE','non-empty WAL or unsupported SHM; no recovery')
  used.add((st.st_dev,st.st_ino));total+=st.st_size
  out[name]={'bytes':st.st_size,'dev':st.st_dev,'inode':st.st_ino}
 need(total<=64*1024*1024,'E_RESOURCE','bounded SQLite aggregate')
 return out
def external(p):
 p=Path(p);need(p.is_absolute() and p.resolve()==p and not p.is_relative_to(ROOT),'E_SCOPE','external canonical private working/input path required');return p

def metadata(db,pin,policy):
 # Fixed original columns; no BLOB returned to Python before bounds.
 for table in ('approved','head'):
  z=db.execute('SELECT type,length(sql) FROM main.sqlite_schema WHERE name=?',(table,)).fetchall()
  expect={'approved':'CREATE TABLE approved(single INTEGER PRIMARY KEY CHECK(single=1),digest TEXT,data BLOB)','head':'CREATE TABLE head(single INTEGER PRIMARY KEY CHECK(single=1),id TEXT,rev INTEGER,digest TEXT,snapshot BLOB)'}[table]
  need(len(z)==1 and z[0][0]=='table' and z[0][1]==len(expect) and db.execute('SELECT sql FROM main.sqlite_schema WHERE name=?',(table,)).fetchone()==(expect,),'E_SCOPE','exact original table schema required')
  need(db.execute('SELECT count(*) FROM main.'+table).fetchone()==(1,),'E_STORE','single original current authority row')
 a=db.execute("SELECT typeof(single),single=1,typeof(digest),length(digest),digest=?,typeof(data),CASE WHEN typeof(data)='blob' THEN length(data) ELSE NULL END FROM main.approved WHERE single=1",(policy,)).fetchone()
 b=db.execute("SELECT typeof(single),single=1,typeof(id),length(id),id=?,typeof(rev),rev=?,typeof(digest),length(digest),digest=?,typeof(snapshot),CASE WHEN typeof(snapshot)='blob' THEN length(snapshot) ELSE NULL END FROM main.head WHERE single=1",(pin['store_id'],pin['revision'],pin['snapshot_sha256'])).fetchone()
 need(a is not None and a[:6]==('integer',1,'text',64,1,'blob'),'E_POLICY','exact current independently approved row required')
 need(b is not None and b[:11]==('integer',1,'text',len(pin['store_id']),1,'integer',1,'text',64,1,'blob'),'E_STALE','exact current head required')
 need(type(a[6]) is int and 0<a[6]<=CAPS[0] and type(b[11]) is int and 0<b[11]<=CAPS[1],'E_RESOURCE','bounded approved policy and snapshot BLOB')
 return a,b

def read_current(ws,pin,policy):
 db=ws.impl.db;need(ws.impl.readonly is True and not db.in_transaction and db.execute('PRAGMA query_only').fetchone()==(1,),'E_SCOPE','actual original readonly connection required')
 need(all(r[1]=='main' for r in db.execute('PRAGMA database_list').fetchall()),'E_SCOPE','no attached or temp database')
 before=db.execute('PRAGMA data_version').fetchone();db.execute('BEGIN')
 try:
  rows=metadata(db,pin,policy)
  snap=ws.read(pin,False)
  need(ws.impl.db is db and db.in_transaction and metadata(db,pin,policy)==rows,'E_STALE','read transaction changed')
  scope.verify(ws,snap)
  need(ws.impl.db is db and db.in_transaction,'E_STALE','original snapshot verification lost transaction')
 finally:
  if db.in_transaction:db.execute('ROLLBACK')
 need(db.execute('PRAGMA data_version').fetchone()==before,'E_STALE','same-connection data version changed')
 return snap,before

def fixed_static(ws,snap,pin,out):
 out.mkdir(mode=0o700)
 engine=ws.impl.engine;engine.verify_pins();need(workflow.raw(engine.core)==engine.core_sha==FIXED,'E_ENGINE','exact original fixed core')
 g=snap['gate'];src=engine.lower(snap['source']);wire=sha(src);need(len(canon(src))<=8*1024*1024 and wire==g['transport_source_sha256'],'E_PIN','exact bounded original derived transport')
 ck=engine.call(src,pin['revision'],'check');tr=engine.call(src,pin['revision'],'translate')
 need(ck==g['checked'] and sha(tr)==g['projection']['actual_translate_receipt_sha256'] and tr.get('independent_transport_verified') is True and tr.get('source_sha256')==wire and tr.get('resolved_graph_sha256')==ck['resolved_graph_sha256'] and tr.get('entry')==ck['entry'],'E_PIN','exact original fresh Gate check/translate receipts')
 ir=tr['ir'];ih=sha(ir);need(ih==ck['checked_ir_sha256']==tr['checked_ir_sha256'] and len(canon(ir))<=16*1024*1024,'E_PIN','exact bounded independently checked IR')
 ip=workflow.save(out/'fixed-checked-ir.json',ir)
 q,rc=workflow.command(out,'fixed-independent-check-ir',[engine.core,'check-ir',ip,'--expect-ir-sha',ih,'--revision',pin['revision']])
 need(rc==0 and q and q.get('ok') is True and q.get('independent_transport_verified') is True and q.get('source_kind')=='checked_ir_only' and q.get('checked_ir_raw_sha256')==q.get('checked_ir_sha256')==ih and q.get('entry')==ck['entry'] and q.get('revision')==pin['revision'],'E_PIN','exact independent fixed check-ir receipt')
 engine.verify_pins();need(workflow.raw(engine.core)==FIXED,'E_STALE','fixed core changed during independent check-ir')
 return {'doc':src,'ir':ir,'h':ih,'rev':pin['revision'],'proof':'original_fixed_check_translate_and_independent_check_ir'}

def annotate(graph,snap,t):
 import standard_direct_large as direct
 # Exact origin assured by original snapshot verify and actual engine.lower.
 ds=direct.canonical_defs(snap);wd=direct.defs_raw(t['doc']);fs=t['ir']['functions'];by={f['id']:f for f in fs}
 reg=snap['relation_report']['identity_registry']['live'];need(len(reg)<=50000 and len(ds)<=512 and sum(len(f['code']) for f in fs)<=25000 and all(len(f['code'])<=20000 for f in fs),'E_RESOURCE','bounded complete source registry and IR')
 need(snap['source']['role_scope']==[] and snap['source']['types']=={} and all(f['index']==j and f['type_params']==[] for j,f in enumerate(fs)),'E_SCOPE','role-free closed checked function map only')
 index={};path_budget=0
 for nid,row in reg.items():
  p=row['path'];d=row['definition_id'];need(type(d) is str and len(d.encode())<=512 and type(p) is list and len(p)<=128 and all((type(x) is int and 0<=x<=1000000) or (type(x) is str and len(x)<=256) for x in p),'E_RESOURCE','bounded stable registry path')
  bound=8+len(d.encode())+len(p)+sum(7 if type(x)is int else 2*len(x.encode()) for x in p);path_budget+=bound;need(bound<=4096 and path_budget<=4*1024*1024,'E_RESOURCE','bounded complete stable path index')
  k=(row['definition_id'],workflow.prior.path_text(row['definition_id'],row['path']))
  index.setdefault(k,[]).append((nid,row))
 def anchor(d,pc,path):
  z={'node_id':None,'port_ids':None,'status':'UNKNOWN'}
  try:
   items=index.get((d,path),[])
   if len(items)!=1:return z
   nid,r=items[0];i=by[d]['code'][pc]
   if r['kind']!='expr' or i['pc']!=pc or i['path']!=path or i['op']!='call':return z
   a=ds[d];w=wd[d]
   for k in r['path']:a=a[k];w=w[k]
   if a['op']!='call' or w['op']!='call':return z
   target=fs[i['a']]
   if target['id']!=a['target'] or w['target']!=direct.wire_target(d,a['target']):return z
   # Exact stable source call origin; not persistent IR id or actual event.
   z={'node_id':nid,'port_ids':None,'status':'EXACT_STATIC_SOURCE_CALL_ORIGIN'}
   ps=ds[target['id']]['ports'];ap=[x['port_id'] for x in a['args']];wp=[x['port'] for x in w['args']];cp=[target['ports'][j] for j in i['edges']]
   if len(ap)==len(wp)==len(cp)==len(ps) and len(set(ap))==len(ap) and set(ap)==set(ps) and all(ps[p]['abi_name']==wn==c['id'] and (t['ir']['schema']==1 or type(ps[p]['type']) is str and ps[p]['type'] in ('i64','bool','text','unit')) and canon(ps[p]['type'])==canon(c['type']) for p,wn,c in zip(ap,wp,cp)):
    z['port_ids']=ap
   return z
  except (KeyError,TypeError,IndexError,ValueError,AttributeError):return z
 for e in graph['edges']:
  if e.get('role')=='direct_call' and 'site' in e:
   x=e['site'];e['stable_callsite']=anchor(x['def_id'],x['pc'],x['path'])
 for n in graph['nodes']:
  if n.get('op')=='call':n['stable_callsite']=anchor(n['def_id'],n['pc'],n['path'])
 graph['coverage']['stable_identity']='exact original canonical static call source anchors only; unsupported UNKNOWN; not persistent instructions'
 graph['coverage']['independent_business_requirement']='unavailable_in_structural_query'
 graph['coverage']['actual_runtime']='not_run'

def try_dispatch(args,parse,config_doc,Workspace):
 # Immutable inline selector only. Old request-file/nonflow untouched.
 if args.command!='query' or args.standard!='bind-0.1' or not args.workspace or not args.pin or not args.request or args.historical:return None
 try:req=parse(args.request)
 except Exception:return None
 if type(req) is not dict or req.get('relation')!='flow':return None
 # Existing non-GraphMove scope stays legacy. Capture exact new input only.
 try:cfg=guard.capture_input(args.workspace)
 except (Error,OSError,ValueError,TypeError):return None
 raw=cfg['doc']
 if type(raw) is not dict or raw.get('kind')!='flat' or raw.get('edit_profile')!=GRAPH:return None
 need(not any(getattr(args,k,None) is not None for k in FORBID) and not args.refine_roles,'E_SCOPE','structural flow accepts no target/runtime/export options')
 need(set(req)<=FIELDS and req.get('analysis','none')=='none' and (req.get('select') or req.get('detail','overview')=='overview'),'E_QUERY','bounded structural overview or selected definition only')
 external(cfg['path']);cap=guard.capture_input(args.pin);external(cap['path']);pin=cap['doc'];guard.pin_shape(pin)
 need(len(pin['store_id'].encode())<=128 and pin['revision']<2**63,'E_PIN','bounded exact typed Pin')
 cfg2=config_doc(cfg['path'],raw.copy());need(not cfg2.get('frozen_head_sha256') and cfg2['store_id']==pin['store_id'],'E_SCOPE','current exact ordinary authority required')
 dbp=external(cfg2['database']);pp=external(cfg2['policy']);
 for field in ('database','policy','core'):
  q=cfg['path'].parent/Path(raw[field]);need(q.is_absolute() and q.resolve()==q,'E_INPUT','canonical authority config reference')
 installed=Path(cfg2['core']).parent.parent;need(all(not p.is_relative_to(installed) for p in (cfg['path'],cap['path'],dbp,pp)),'E_SCOPE','authority inputs external to installed components')
 pol=guard.capture(pp,CAPS[0]);need(sha(pol['doc'])==cfg2['approved_spec_sha256'],'E_POLICY','independent policy differs')
 paths=(cfg['path'],cap['path'],dbp,pp);stamps={p:stamp(p,64*1024*1024 if p==dbp else CAPS[0]) for p in paths};need(len({v[1][:2] for v in stamps.values()})==4,'E_INPUT','authority inputs must be distinct')
 protected={v[1][:2] for v in stamps.values()};sync=[]
 def check_sync(label):sync.append({'phase':label,**sidecar_state(dbp,protected)})
 check_sync('before_open')
 cwd=external(Path.cwd());tempbase=external(Path(tempfile.gettempdir()));need(not cwd.is_relative_to(dbp.parent) and not tempbase.is_relative_to(dbp.parent) and not cwd.is_relative_to(installed) and not tempbase.is_relative_to(installed),'E_SCOPE','working space must be external to authority')
 trace=ROOT/'bind-v60-variant-observer/bind-core-typed-match-flow'
 ws=None
 try:
  ws=Workspace(cfg2,write=False,local_query_current=True)
  check_sync('after_open')
  snap,version=read_current(ws,pin,cfg2['approved_spec_sha256']);check_sync('after_read_transaction')
  need(len(canon(snap['source']))<=8*1024*1024,'E_RESOURCE','bounded canonical source')
  with tempfile.TemporaryDirectory(prefix='bind-ordinary-flow-',dir=tempbase) as work:
   fixed=fixed_static(ws,snap,pin,Path(work)/'original-fixed')
   if fixed['ir']['schema']==1:
    need(workflow.raw(trace)==OBSERVER,'E_ENGINE','exact original variant observer');workflow.prior.components()
    t=workflow.transport(ws,snap['source'],pin['revision'],workflow.expected_wire(snap),Path(work)/'checked',trace)
    need(t is not None and t['ir'].get('schema')==1 and t['rev']==pin['revision'] and t['h']==fixed['h'] and t['doc']==fixed['doc'],'E_SCOPE','actual independently checked schema1 dual proof required')
   elif fixed['ir']['schema']==5:t=fixed
   else:raise Error('E_SCOPE','bounded static schema1 or schema5 only')
   gate=snap['gate'];g=gate['checked'];resolved=g['resolved_graph_sha256'];entry=g['entry'];h=t['h'];wire=sha(t['doc'])
   need(sha(snap['source'])==pin['source_sha256']==gate['program_sha'] and wire==gate['transport_source_sha256'] and sha(t['ir'])==h==g['checked_ir_sha256'],'E_PIN','exact canonical/checked transport origin')
   for tag in (() if t['ir']['schema']==5 else ('fixed','trace')):
    x=workflow.read(Path(work)/'checked'/(tag+'-translate.stdout'))
    y=workflow.read(Path(work)/'checked'/(tag+'-actual-revision-check-ir.stdout'))
    need(x.get('resolved_graph_sha256')==resolved and x.get('source_sha256')==wire and x.get('entry')==entry and x.get('independent_transport_verified') is True and y.get('entry')==entry and y.get('checked_ir_sha256')==h and y.get('checked_ir_raw_sha256')==h and y.get('revision')==pin['revision'],'E_PIN','actual fresh translation/check-ir provenance differs')
   import standard_direct_large as direct
   ir=t['ir'];need(sum(len(f['code']) for f in ir['functions'])<=25000 and all(len(f['code'])<=20000 for f in ir['functions']) and len(ir['functions'])<=512 and len(direct.defs_raw(t['doc']))<=512,'E_RESOURCE','complete bounded checked graph')
   checked={'program':pin,'checked_ir_sha256':h,'checked_ir_raw_sha256':h,'resolved_graph_sha256':resolved,'scope_root_def_id':entry,'compiler_sha256':FIXED,'checker_sha256':FIXED,'standard_source_sha256':pin['source_sha256'],'derived_transport_sha256':wire,**({'observer_core_sha256':OBSERVER,'proof':'original_fixed_and_variant_observer_checked'} if ir['schema']==1 else {'proof':'original_fixed_check_translate_and_independent_check_ir','observer_not_used':True})}
   need(req.get('expected_source_sha256',pin['source_sha256'])==pin['source_sha256'],'E_STALE','source changed')
   graph=flow_view.Graph(t['doc'],ir,pin,checked,req.get('select'),req.get('detail','full' if req.get('select') else 'overview')).build();annotate(graph,snap,t)
   page=flow_view.page(graph,req)
   ws.impl.engine.verify_pins();need(workflow.raw(ws.impl.engine.core)==FIXED,'E_STALE','fixed core changed before result')
   check_sync('after_transport');need(ws.impl.db.execute('PRAGMA data_version').fetchone()==version and (ir['schema']==5 or workflow.raw(trace)==OBSERVER),'E_STALE','actual authority/observer changed')
 finally:
  if ws is not None:ws.close()
 check_sync('after_close');need(all(stamp(p,64*1024*1024 if p==dbp else CAPS[0])==v for p,v in stamps.items()),'E_STALE','authority inputs changed')
 page['read_admission']={'original_current_read_transaction':True,'authoritative_input_identity_unchanged':True,'sqlite_sync_samples':sync,'sidecar_policy':'bounded empty WAL and SHM synchronization only; sampled not continuous; no recovery'}
 need(len(canon(page))+1<=req.get('max_bytes',8192),'E_RESOURCE','bounded page incl read admission receipt')
 return page,0
