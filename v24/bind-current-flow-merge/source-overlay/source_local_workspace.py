"""One explicit local source-built development locator, original locked Project authority.

No official config/Pin migration, native/host target, changed dependency or implicit approval.
"""
from pathlib import Path
import argparse,hashlib,json,os
SCHEMA='bind-local-source-development-locator-v1'
def register(q):
 p=q.add_parser('source-local',help='Explicit locally built pure locked project; new authority, no official installation claim')
 s=p.add_subparsers(dest='source_local_action',required=True)
 a=s.add_parser('build',help='Actually rebuild reviewed source, independent compatibility probes; no workspace')
 for v in ('source-root','cc','cxx','directory'):a.add_argument('--'+v,type=Path,required=True)
 a.add_argument('--expect-existing-core',type=Path)
 a=s.add_parser('compile',help='Detached explicit attested local pure scalar -O object; no workspace or native authority')
 for v in ('source','attestation'):a.add_argument('--'+v,type=Path,required=True)
 a.add_argument('--attestation-sha256',required=True);a.add_argument('-O',dest='optimization',choices=('0','1','2','3','s'),required=True)
 a.add_argument('--target',choices=('x86_64','amd64'),required=True);a.add_argument('-o','--output',type=Path,required=True)
 a=s.add_parser('rules',help='Read independently authored policy and canonical digest, no approval');a.add_argument('--policy',type=Path,required=True)
 import source_local_text
 source_local_text.register(s)
 a=s.add_parser("graph-plan",help="Review existing own pure direct graph and independent policy; no Store or approval")
 for n in ("graph-source","graph-policy","attestation","review","directory"):a.add_argument("--"+n,type=Path,required=True)
 a.add_argument("--attestation-sha256",required=True)
 import source_local_text_edit
 source_local_text_edit.register(s)
 a=s.add_parser('start',help='New pure locked ordinary project, explicit original Gate from reviewed text or manually supplied exact materials')
 for v in ('attestation','package','library-dir','library-lock','policy'):a.add_argument('--'+v,type=Path)
 a.add_argument('--directory',type=Path,required=True)
 for v in ('attestation-sha256','entry','approved-spec-sha256'):a.add_argument('--'+v)
 source_local_text.start_options(a)
 a.add_argument("--graph-review",action="store_true",help="Explicit reviewed local own-graph start; no library lock or migration")
 a=s.add_parser('adopt-authoring',help='Explicit current local Pin, one reviewed structural authoring capability; no DB or approval change')
 for v in ('locator','local-pin','output'):a.add_argument('--'+v,type=Path,required=True)
 a.add_argument('--approve-statement-authoring',action='store_true',required=True,help='Explicit local authorization of this limited tool; not business-rule approval')
 a=s.add_parser('flow',help='Read-only exact local locked call-flow catalogue and independent finite occurrence/order comparison; optional adjacent detached repair proposal; no approval or commit')
 for v in ('locator','local-pin','output'):a.add_argument('--'+v,type=Path,required=True)
 a.add_argument('--request-file',type=Path);a.add_argument('--request-sha256');a.add_argument('--trace-limit',type=int,default=16384);a.add_argument('--budget',type=int,default=4000000);a.add_argument('--propose-order',action='store_true',help='Explicit bounded adjacent safe order proposal; requires independent reference; never commits');a.add_argument('--review',type=Path);a.add_argument('--next-pin',type=Path)
 a=s.add_parser('flow-commit',help='Explicit one reviewed adjacent order repair; original Gate, independent replay and CAS')
 for v in ('locator','local-pin','request-file','review','output'):a.add_argument('--'+v,type=Path,required=True)
 a.add_argument('--request-sha256',required=True);a.add_argument('--review-sha256',required=True);a.add_argument('--accept-reviewed-order-repair',action='store_true',required=True)
 a=s.add_parser('branch',help='Read-only local checked scalar branch catalogue and explicit bounded path witness; no approval or edit')
 for v in ('locator','local-pin','output'):a.add_argument('--'+v,type=Path,required=True)
 a.add_argument('--request-file',type=Path);a.add_argument('--searches',type=int,choices=(0,1),default=0);a.add_argument('--trace-limit',type=int,default=640)
 a=s.add_parser('relation',help='Read-only independent finite i64 relationship observation; explicit request digest, no approval')
 for v in ('locator','local-pin','request-file','output'):a.add_argument('--'+v,type=Path,required=True)
 a.add_argument('--request-sha256',required=True)
 for name in ('read','check','run','query','preview','commit','impact'):
  a=s.add_parser(name,help='Exact original local-source graph '+name+'; no ordinary installation or cross-authority migration')
  a.add_argument('--locator',type=Path,required=True);a.add_argument('--local-pin',type=Path,required=name!='read',help='Exact Pin; read-only anchored recovery may omit this')
  if name=='run':
   inputs=a.add_mutually_exclusive_group(required=True)
   inputs.add_argument('--args-file',type=Path,help='Original exact JSON argument file')
   inputs.add_argument('--args-text',type=Path,help='Readable data-only args(name=value, ...) file; no expressions or approval')
  if name in ('query','preview','commit','impact'):a.add_argument('--request-file',type=Path,required=True)
  if name=='impact':a.add_argument('--cases-file',type=Path,help='Optional explicit input cases, independently supplied expected/reference, or bounded i64 domains; no approval')
  if name=='commit':
   a.add_argument('--preview-token',required=True);a.add_argument('--next-pin',type=Path,required=True)
RECOVERY='bind-local-source-development-recovery-v1'
GRAPH_LOCATOR='bind-local-source-own-graph-locator-v1'
GRAPH_RECOVERY='bind-local-source-own-graph-recovery-v1'
GRAPH_SHA='f6ef2a8f217331bf4c89a2bd78e68988e24a536bf9871763bdcf19225ad817c5'
PIN_FIELDS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
FIELDS={'schema','language_standard','local_build_attestation','local_build_attestation_sha256','core_sha256','store_id','approved_spec_sha256','policy_raw_sha256','engine_pins_sha256','program','previous_program','gate_sha256','official_workspace_compatible'}
def captured_inputs_still_exact(unchanged,rows,reviewed):
 # A confirmed committed revision is independent from the late state of
 # the caller's captured draft inputs. Report both truthfully.
 try:
  unchanged(rows)
  if reviewed is not None:reviewed['check_inputs']()
  return True
 except Exception:return False
def readable_args(raw,bootstrap,text,need):
 # Reuse the original text AST and literal reader. Never execute a text file.
 # The only syntax added to this peripheral run-input format is one named
 # argument constructor. All value types remain the original core's types.
 import ast,re
 need(type(raw)is bytes and 0<len(raw)<=1024*1024,'E_RESOURCE','bounded readable argument text')
 tree=bootstrap.parse(raw);source=raw.decode('utf-8')
 need(len(tree.body)==1 and isinstance(tree.body[0],ast.Expr) and isinstance(tree.body[0].value,ast.Call),'E_TEXT','one args(name=value, ...) call only')
 call=tree.body[0].value
 need(isinstance(call.func,ast.Name) and call.func.id=='args' and ast.get_source_segment(source,call.func)=='args' and not call.args and len(call.keywords)<=256,'E_TEXT','one args(...) with explicit unique named arguments, no positional/unpacked values')
 result={}
 for kw in call.keywords:
  name=kw.arg
  # Python AST normalizes identifiers; require the literal spelling itself
  # to match the ASCII key so no Unicode lookalike becomes an implicit alias.
  spelling=ast.get_source_segment(source,kw)
  m=re.match(r'([A-Za-z_][A-Za-z0-9_]*)[ \t]*=',spelling or '')
  need(type(name)is str and m is not None and m.group(1)==name and name.isascii() and name.isidentifier() and not name.startswith('__') and len(name)<=64 and name not in result,'E_TEXT','unique explicit ordinary ASCII input name required')
  # The original literal reader is deliberately recursive; bound its data
  # depth independently and do not allow arbitrary AST expression evaluation.
  stack=[(kw.value,0)]
  while stack:
   node,depth=stack.pop();need(depth<=32,'E_RESOURCE','readable input literal depth bound')
   if isinstance(node,ast.List):stack.extend((x,depth+1)for x in node.elts)
   elif isinstance(node,ast.Dict):
    need(all(k is not None for k in node.keys),'E_TEXT','literal unpacking prohibited')
    stack.extend((x,depth+1)for x in [*node.keys,*node.values])
  result[name]=text.literal(kw.value)
 return result

def validator_mismatch(e,canonical):
 ev=getattr(e,'evidence',None)
 if type(ev)is not dict or not all(k in ev for k in ('case','expected','actual')):return {'available':False}
 try:
  detail={k:ev[k] for k in ('case','expected','actual')};raw=canonical(detail)
  if len(raw)<=4096:return detail
  def summary(v):
   b=canonical(v);return {'sha256':hashlib.sha256(b).hexdigest(),'encoded_bytes':len(b),'omitted':True}
  return {'truncated':True,'encoded_bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'case':detail['case'] if len(canonical(detail['case']))<=256 else summary(detail['case']),'expected':summary(detail['expected']),'actual':summary(detail['actual'])}
 except (TypeError,ValueError,OverflowError,RecursionError):return {'available':False,'reason':'case mismatch evidence is not canonical JSON'}

class FreshStartDirectory:
 # New private sibling only. The original accepted authority never moves
 # until its normal locator and Pin are fully published and confirmed.
 # On uncertain/late state retain the private directory for explicit recovery.
 def __init__(self,target,need):
  import stat,secrets
  self.target=target;self.need=need;self.published=False;self.fd=None
  self.parent=os.open(target.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:
   self.parent_id=self.ident(os.fstat(self.parent))
   need(target.parent.resolve()==target.parent and self.ident(target.parent.stat())==self.parent_id,'E_OUTPUT','output parent changed')
   # Fail closed before creating anything if the platform lacks exclusive rename.
   import ctypes
   self.rename=getattr(ctypes.CDLL(None,use_errno=True),'renameat2',None)
   need(self.rename is not None,'E_OUTPUT','exclusive new-directory publication unavailable')
   self.rename.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];self.rename.restype=ctypes.c_int
   for _ in range(16):
    self.name='.bind-start-'+secrets.token_hex(16)
    try:os.mkdir(self.name,0o700,dir_fd=self.parent);break
    except FileExistsError:continue
   else:raise OSError('cannot reserve new private start directory')
   self.path=target.parent/self.name
   self.fd=os.open(self.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=self.parent)
   self.stage_id=self.ident(os.fstat(self.fd))
   need(stat.S_IMODE(os.fstat(self.fd).st_mode)==0o700,'E_OUTPUT','private start directory mode differs')
   self.guard()
  except BaseException:
   if self.fd is not None:os.close(self.fd)
   os.close(self.parent)
   raise
 @staticmethod
 def ident(s):return s.st_dev,s.st_ino
 def guard(self):
  name=self.target.name if self.published else self.name
  self.need(self.target.parent.resolve()==self.target.parent and self.ident(self.target.parent.stat())==self.parent_id and self.ident(os.stat(name,dir_fd=self.parent,follow_symlinks=False))==self.stage_id and self.ident(os.fstat(self.fd))==self.stage_id,'E_OUTPUT','fresh start directory identity changed')
 def publish(self):
  import ctypes
  self.guard()
  if self.rename(self.parent,os.fsencode(self.name),self.parent,os.fsencode(self.target.name),1)!=0:
   err=ctypes.get_errno();raise OSError(err,os.strerror(err))
  self.published=True
  os.fsync(self.parent)
  self.guard()
 def discard_rejected(self):
  # Called only for original independent Gate refusal before its snapshot
  # callback returned. No original initial insert could have been invoked.
  # Do not follow links, remove a foreign entry, or recursively delete.
  import stat
  try:
   self.guard()
   names=os.listdir(self.fd)
   known={'policy.json','program.sqlite','program.sqlite-wal','program.sqlite-shm','program.sqlite-journal'}
   if self.published or not set(names)<=known:return False
   for n in names:
    st=os.stat(n,dir_fd=self.fd,follow_symlinks=False)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:return False
   if 'program.sqlite' in names:
    # Original new_project has closed its SQLite handle in finally.
    # Additional read-only proof: exact initial schema, no accepted row.
    import sqlite3
    conn=sqlite3.connect((self.path/'program.sqlite').as_uri()+'?mode=ro',uri=True)
    try:
     if {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}!={'approved','head','history'}:return False
     if any(conn.execute('SELECT 1 FROM '+n+' LIMIT 1').fetchone() is not None for n in ('approved','head','history')):return False
    finally:conn.close()
   names=os.listdir(self.fd)
   if not set(names)<=known:return False
   rows={}
   for n in names:
    st=os.stat(n,dir_fd=self.fd,follow_symlinks=False)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:return False
    rows[n]=self.ident(st)
   self.guard()
   for n,identity in rows.items():
    if self.ident(os.stat(n,dir_fd=self.fd,follow_symlinks=False))!=identity:return False
    os.unlink(n,dir_fd=self.fd)
   self.guard();os.rmdir(self.name,dir_fd=self.parent);os.fsync(self.parent)
   return True
  except Exception:return False
 def close(self):
  os.close(self.fd);os.close(self.parent)

def invoke(a,*,root,cli,get_flat_project,read_json,pin_validate,need,publish_files,reviewed=None):
 from source_core_build import build,raw,exact_file,canonical,digest
 import re
 action='text-'+a.local_text_action if a.source_local_action=='text' else a.source_local_action;original_error=ValueError;text_error=ValueError
 def load_graph():
  q=cli.parent/'source_local_own_graph.py';need(q.resolve()==q and raw(q)==GRAPH_SHA,'E_ENGINE','exact own graph source adapter')
  import source_local_own_graph as G
  need(Path(G.__file__).resolve()==q and raw(q)==GRAPH_SHA,'E_ENGINE','exact loaded own graph source adapter');return G
 try:
  own_graph=reviewed is not None and reviewed.get('own_graph') is True
  if not own_graph and (action=='graph-plan' or action=='start' and getattr(a,'graph_review',False)):
   return load_graph().invoke(a,root=root,cli=cli,get_flat_project=get_flat_project,read_json=read_json,pin_validate=pin_validate,need=need,publish_files=publish_files)
  if (action=='plan' and getattr(a,'module_manifest',None) is not None) or (action=='start' and getattr(a,'module_review',False)):
   q=cli.parent/'source_local_multimodule.py';need(q.is_file()and q.resolve()==q and raw(q)=='7377908209d00c8230d5d9ff5c24bb5a3606414c4a32e9ea74bfcdf98c89862f','E_ENGINE','exact source-local module review adapter')
   import source_local_multimodule
   need(Path(source_local_multimodule.__file__).resolve()==q and raw(q)=='7377908209d00c8230d5d9ff5c24bb5a3606414c4a32e9ea74bfcdf98c89862f','E_ENGINE','exact dispatched source-local module review adapter')
   return source_local_multimodule.invoke(a,root=root,cli=cli,get_flat_project=get_flat_project,read_json=read_json,pin_validate=pin_validate,need=need,publish_files=publish_files)
  if action=='plan' or action=='start' and (getattr(a,'review',None) is not None or getattr(a,'review_sha256',None) is not None or getattr(a,'accept_reviewed_rules',False)):
   q=cli.parent/'source_local_text.py';need(q.is_file() and q.resolve()==q and raw(q)=='294cfacaf1fec8a712c5c4045fa11ab24769539bb64ee7e6d7d6868977e5702e','E_ENGINE','exact source-local text review adapter')
   import source_local_text
   return source_local_text.invoke(a,root=root,cli=cli,get_flat_project=get_flat_project,read_json=read_json,pin_validate=pin_validate,need=need,publish_files=publish_files)
  if action=='start' and not own_graph:need(all(getattr(a,k,None)is not None for k in ('attestation','attestation_sha256','package','entry','library_dir','library_lock','policy','approved_spec_sha256')),'E_INPUT','manual exact start requires all original inputs, or explicit reviewed text token')
  if action=='build':return build(a.source_root,a.cc,a.cxx,a.directory,a.expect_existing_core),0
  if action=='rules':
   from project_quickstart import policy_read
   rules,h=policy_read(a.policy);return {'ok':True,'policy':rules,'policy_sha256':h,'approval_granted':False,'scope':'original read-only policy review; no installation or approval'},0
  Policy,_,Project,pin,new_project=get_flat_project('standard-0.1-workbench-direct-large-locked')
  from source_local_locked import LocalProfile,require_scope
  import standard_direct_large as direct,standard_locked_project as locked,standard_locked_import as formation,library_lock
  original_error=direct.Error
  q=cli.parent/'project_policy_transition_review.py';need(raw(q)=='73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a','E_ENGINE','exact original bounded capture and identity helper')
  from project_policy_transition_review import capture,parse,db_identity
  issha=lambda x:type(x)is str and re.fullmatch(r'[0-9a-f]{64}',x)is not None
  bh=lambda b:hashlib.sha256(b).hexdigest()
  def valid_pin(x,actual=None):
   need(type(x)is dict and set(x)==PIN_FIELDS and type(x['store_id'])is str and bool(x['store_id']) and type(x['revision'])is int and x['revision']>0 and issha(x['snapshot_sha256'])and issha(x['source_sha256'])and x['source_schema']=='bind-standard-bundle-v0.1','E_PIN','exact typed local ProgramPin')
   if actual is not None:pin_validate(x,actual)
   return x
  def output(p):
   p=Path(p).absolute()
   need(not p.is_relative_to(root),'E_OUTPUT','output is inside the source checkout; choose a path outside it: '+str(p))
   need(p.parent.is_dir() and p.parent.resolve()==p.parent,'E_OUTPUT','output parent is missing, not an ordinary directory, or not an exact path: '+str(p.parent))
   need(not os.path.lexists(p),'E_OUTPUT','output already exists; no overwrite: '+str(p))
   return p
  def exact_capture(paths,limit=8*1024*1024):
   out={}
   for v in paths:
    p=exact_file(v);z=capture(p,limit)
    need(p not in out and all(z[1][:2]!=r[1][:2] for r in out.values()),'E_INPUT','distinct explicit captured files required')
    out[p]=z
   return out
  def unchanged(rows):need(all(capture(p)==z for p,z in rows.items()),'E_STALE','captured local input changed')
  def inode(db):return db_identity(db)[:3]
  def core_inputs(path):
   t=exact_file(path).parent
   return [t/'attestation.json',t/'compatibility.json',t/'vm.cpp']
  def add_capture(rows,paths,limit=8*1024*1024):
   extra=exact_capture(paths,limit)
   need(not set(rows)&set(extra)and not ({v[1][:2]for v in rows.values()}&{v[1][:2]for v in extra.values()}),'E_INPUT','distinct original captured inputs required')
   rows.update(extra)
  class GuardedPolicy(Policy):
   guard=None
   def verify(self):
    super().verify()
    if self.guard is not None:self.guard()
  def config_for(p,pr,profile,s,previous,*,recovery):
   x=valid_pin(pin(s))
   return {'schema':(GRAPH_RECOVERY if recovery else GRAPH_LOCATOR) if getattr(profile,'local_own_graph',False) else (RECOVERY if recovery else SCHEMA),'language_standard':'bind-0.1','local_build_attestation':str(p),'local_build_attestation_sha256':profile.engine.pins['local_source_attestation'],'core_sha256':profile.engine.core_sha,'store_id':x['store_id'],'approved_spec_sha256':profile.policy.hash,'policy_raw_sha256':bh(pr[0]),'engine_pins_sha256':digest(profile.engine.pins),'program':x,'previous_program':previous,'gate_sha256':digest(s['gate']),'official_workspace_compatible':False}
  def confirmed(db,dbnode,policy,profile,staged):
   # Check actual immutable current OR historical accepted candidate; never
   # substitute a later head or use candidate evidence as accepted.
   need(inode(db)==dbnode,'E_STALE','authority DB inode changed')
   p=Project(db,policy,profile,readonly=True,create=False)
   try:
    v=p.db.execute('PRAGMA data_version').fetchone()[0];x=staged['program'];h=p.head(x['store_id']);z=p.historical(x['store_id'],x['revision'],x['snapshot_sha256']);valid_pin(x,pin(z))
    need(digest(z['gate'])==staged['gate_sha256']and digest(z['engine_pins'])==staged['engine_pins_sha256'],'E_PIN','accepted Gate/engine identity differs')
    prev=staged['previous_program']
    if prev is not None:
     y=p.historical(prev['store_id'],prev['revision'],prev['snapshot_sha256']);valid_pin(prev,pin(y));need(z['parent']==prev['snapshot_sha256'] and x['revision']==prev['revision']+1,'E_PIN','accepted candidate predecessor differs')
     if getattr(profile,'local_own_graph',False):need(z['relation_report']['local_graph_origin']==y['relation_report']['local_graph_origin'],'E_PIN','own-graph predecessor origin differs')
    else:need(z['parent']is None and x['revision']==1,'E_PIN','initial candidate ancestry differs')
    need(p.db.execute('PRAGMA data_version').fetchone()[0]==v and inode(db)==dbnode and canonical(h)==canonical(p.head(x['store_id'])),'E_STALE','authority changed during actual accepted confirmation')
    return z,valid_pin(pin(h))
   finally:p.close()
  def late_result(error,db,dbnode,policy,profile,staged,recovery,rows):
   policy.guard=None;profile.before_snapshot=None
   try:z,h=confirmed(db,dbnode,policy,profile,staged)
   except Exception:
    return {'ok':False,'code':'E_LOCAL_COMMIT_UNCONFIRMED','status':'commit_unconfirmed','cause_code':getattr(error,'code','E_OUTPUT'),'error':str(error),'candidate_program_not_accepted_claim':staged['program'],'previous_program':staged['previous_program'],'recovery_locator':str(recovery),'do_not_retry':True},1
   inputs_ok=captured_inputs_still_exact(unchanged,rows,reviewed)
   return {'ok':False,'code':'E_ACCEPTED_LOCATOR_NOT_PUBLISHED'if staged['previous_program'] is None else 'E_PIN_PUBLISH_AFTER_COMMIT','status':'accepted_revision_recoverable','cause_code':getattr(error,'code','E_OUTPUT'),'error':str(error),'committed':True,'program':valid_pin(pin(z)),'previous_program':staged['previous_program'],'actual_current_head':h,'current_head_matches':h==staged['program'],'gate_sha256':digest(z['gate']),'recovery_locator':str(recovery),'captured_inputs_still_exact':inputs_ok,'normal_output_publication_complete':False,'do_not_retry':True},1
  if action=='start':
   if own_graph:
    G=load_graph();GP,_,_,_,_=G.load(need,GRAPH_SHA)
    dest=output(a.directory);at=exact_file(reviewed['attestation']);src=reviewed['graph_source'];doc=reviewed['graph_policy']
    rows=exact_capture([*core_inputs(at),cli,cli.parent/'source_local_own_graph.py'])
    policy=GuardedPolicy(doc,reviewed['policy_sha256']);profile=GP(policy,at,reviewed['attestation_sha256'])
    reviewed['check_inputs']()
    need(digest(src)==reviewed['source_sha256'] and policy.hash==reviewed['policy_sha256'] and digest(profile.engine.pins)==reviewed['engine_pins_sha256'],'E_PIN','exact reviewed own graph initial source and engine')
   else:
    if reviewed is None:need(not any(n.startswith('.bind-catalog-review-') for p in (a.library_dir,a.library_lock) for n in Path(p).absolute().parts),'E_PIN','reserved catalogue stage requires exact original reviewed local start')
    dest=output(a.directory);ap=exact_file(a.package);lf=exact_file(a.library_lock);pp=exact_file(a.policy);at=exact_file(a.attestation)
    rows=exact_capture([ap,lf,pp,*core_inputs(at)])
    lock=parse(rows[lf][0]);app=parse(rows[ap][0]);doc=parse(rows[pp][0])
    policy=GuardedPolicy(doc,a.approved_spec_sha256);profile=LocalProfile(policy,at,a.attestation_sha256)
    lib=Path(a.library_dir).absolute();need(lib.resolve()==lib and lib.is_dir(),'E_INPUT','exact explicit regular library directory')
    add_capture(rows,[lib/(r['id']+'@'+r['version']+'.json')for r in library_lock.validate_lock(lock)])
    src,meta=formation.formation(app,a.entry,lock,lib,direct)
    require_scope(src);unchanged(rows);profile.initial_lock_provenance=meta
    if reviewed is not None:
     reviewed['check_inputs']()
     need(digest(src)==reviewed['source_sha256'] and policy.hash==reviewed['policy_sha256'] and digest(meta)==reviewed['locked_provenance_sha256'] and digest(profile.engine.pins)==reviewed['engine_pins_sha256'],'E_PIN','original local initial formation differs from reviewed text')
   fresh=FreshStartDirectory(dest,need)
   try:
    dest=fresh.path;db=dest/'program.sqlite';stored_policy=dest/'policy.json'
    publish_files([(stored_policy,canonical(doc)+b'\n')]);add_capture(rows,[stored_policy])
    staged={};recovery=dest/'initial-recovery.json';dbnode=None
    def before():
     fresh.guard();unchanged(rows)
     if reviewed is not None:reviewed['check_inputs']()
     if dbnode is not None:need(inode(db)==dbnode,'E_STALE','prospective new authority DB identity changed')
    def stage(s):
     nonlocal dbnode
     need(not staged,'E_PIN','single exact initial candidate')
     dbnode=inode(db);before()
     if reviewed is not None:
      need(digest(s['source'])==reviewed['source_sha256'] and s['approved_spec_sha']==reviewed['policy_sha256'] and s['gate']['checked']['checked_ir_sha256']==reviewed['checked_ir_sha256'] and digest(s['engine_pins'])==reviewed['engine_pins_sha256'] and (s['relation_report'].get('local_graph_origin')==reviewed['graph_origin'] if own_graph else digest(s['relation_report']['library_lock_provenance'])==reviewed['locked_provenance_sha256']),'E_PIN','actual prospective original Gate differs from exact reviewed local text')
     loc=config_for(at,rows[stored_policy],profile,s,None,recovery=True)
     publish_files([(recovery,canonical(loc)+b'\n')]);add_capture(rows,[recovery]);need(parse(rows[recovery][0])==loc,'E_PIN','exact prospective recovery locator')
     staged.update(loc);before()
    profile.before_snapshot=stage;policy.guard=before
    try:snap=new_project(db,policy,profile,src)
    except Exception as e:
     if not staged:
      if getattr(e,'code',None)=='E_VALIDATOR':
       cleaned=fresh.discard_rejected()
       mismatch=validator_mismatch(e,canonical)
       return {'ok':False,'code':'E_VALIDATOR','error':str(e),'status':'initial_gate_rejected','acceptance_state':'not_accepted','requested_directory':str(fresh.target),'requested_directory_not_published':True,'failed_stage_removed':cleaned,'retained_stage':None if cleaned else str(fresh.path),'retry_with_fresh_review_if_rules_or_draft_change':True,'independent_case_mismatch':mismatch},2
      raise
     return late_result(e,db,dbnode,policy,profile,staged,recovery,rows)
    policy.guard=None;profile.before_snapshot=None
    try:
     before();z,h=confirmed(db,dbnode,policy,profile,staged);need(canonical(z)==canonical(snap),'E_PIN','original accepted snapshot differs')
     config=config_for(at,rows[stored_policy],profile,z,None,recovery=False)
     publish_files([(dest/'locator.json',canonical(config)+b'\n'),(dest/'pin.json',canonical(staged['program'])+b'\n')])
    except Exception as e:return late_result(e,db,dbnode,policy,profile,staged,recovery,rows)
    try:fresh.publish()
    except Exception as e:
     # A collision or late fsync failure cannot destroy the accepted Store.
     # If exclusive rename succeeded, confirm using its new actual path.
     current=fresh.target if fresh.published else fresh.path
     moved_rows={(current/p.name if p.parent==fresh.path else p):v for p,v in rows.items()}
     out,rc=late_result(e,current/'program.sqlite',dbnode,policy,profile,staged,current/'initial-recovery.json',moved_rows)
     return {**out,'requested_directory':str(fresh.target),'retained_authority_directory':str(current),'directory_publication_complete':fresh.published,'directory_publication_durable':False},rc
    dest=fresh.target;recovery=dest/'initial-recovery.json'
    return {'ok':True,'status':'local_source_project_initialized','program':staged['program'],'gate':z['gate'],'locator':str(dest/'locator.json'),'pin':str(dest/'pin.json'),'recovery_locator':str(recovery),'native_admitted':False,'host_granted':False,'official_equivalence_claimed':False},0
   except Exception as e:
    return {'ok':False,'code':getattr(e,'code','E_OUTPUT' if isinstance(e,OSError) else 'E_INPUT'),'error':str(e),'status':'initial_start_incomplete','requested_directory':str(fresh.target),'requested_directory_not_published':not fresh.published,'retained_stage':str(fresh.target if fresh.published else fresh.path),'acceptance_state':'unconfirmed','do_not_retry_retained_stage':True},2
   finally:fresh.close()
  input_locator=exact_file(a.locator);rows=exact_capture([input_locator]);d=parse(rows[input_locator][0]);loc=input_locator;cap=None;authoring=None;planner=None
  if action=='adopt-authoring' or (type(d)is dict and d.get('schema')=='bind-local-source-statement-authoring-locator-v1'):
   planner=exact_file(cli.parent/'source_local_statement_authoring.py');planner_sha='398f6348fea99007a9b1c561e61b9c88adbfd916c8cf111eb34c27ff12215343';need(raw(planner)==planner_sha,'E_ENGINE','exact additive reviewed statement authoring component')
   import source_local_statement_authoring as authoring
   need(Path(authoring.__file__).resolve()==planner,'E_ENGINE','exact active authoring module path');authoring.exact_components();add_capture(rows,[planner,cli.parent/'standard_statement_project.py'])
   if d.get('schema')==authoring.SCHEMA:
    need(action in ('text-preview','text-commit'),'E_SCOPE','capability is only explicit current text insertion preview/commit')
    cap=d;need(type(cap.get('original_locator'))is str,'E_INPUT','exact original normal locator reference');loc=exact_file(cap['original_locator']);add_capture(rows,[loc]);d=parse(rows[loc][0])
   else:need(action=='adopt-authoring' and a.approve_statement_authoring is True,'E_READONLY','explicit local authoring authorization required')
  need(type(d)is dict and set(d)==FIELDS and d['schema']in (SCHEMA,RECOVERY,GRAPH_LOCATOR,GRAPH_RECOVERY)and d['language_standard']=='bind-0.1'and d['official_workspace_compatible']is False and type(d['local_build_attestation'])is str and type(d['store_id'])is str and bool(d['store_id'])and all(issha(d[k])for k in ('local_build_attestation_sha256','core_sha256','approved_spec_sha256','policy_raw_sha256','engine_pins_sha256','gate_sha256')),'E_SCOPE','strict exact local source locator; no official authority')
  anchored=valid_pin(d['program']);previous=d['previous_program'];need(anchored['store_id']==d['store_id'],'E_PIN','local locator StoreID')
  if previous is not None:valid_pin(previous);need(previous['store_id']==anchored['store_id']and previous['revision']+1==anchored['revision'],'E_PIN','exact predecessor')
  own_graph=d['schema']in (GRAPH_LOCATOR,GRAPH_RECOVERY);recovery=d['schema']in (RECOVERY,GRAPH_RECOVERY);need(not recovery or action=='read','E_SCOPE','recovery locator permits historical confirmation only')
  pp=exact_file(loc.parent/'policy.json');at=exact_file(d['local_build_attestation']);pf=exact_file(a.local_pin)if a.local_pin else None
  need(pf is not None or recovery,'E_PIN','exact separate current Pin required except anchored recovery')
  add_capture(rows,[pp,*core_inputs(at),*([pf]if pf else [])])
  doc=parse(rows[pp][0]);need(bh(rows[pp][0])==d['policy_raw_sha256'],'E_PIN','exact raw project policy differs')
  policy=GuardedPolicy(doc,d['approved_spec_sha256'])
  if own_graph:
   need(action in ('read','check','run','query','preview','commit','branch') and authoring is None and cap is None,'E_SCOPE','own graph has no locked-only authoring, text, impact or library capability')
   G=load_graph();GP,_,own_query,_,_=G.load(need,GRAPH_SHA)
   add_capture(rows,[cli,cli.parent/'source_local_own_graph.py'])
   profile=GP(policy,at,d['local_build_attestation_sha256'])
  else:profile=LocalProfile(policy,at,d['local_build_attestation_sha256'])
  need(profile.engine.core_sha==d['core_sha256']and digest(profile.engine.pins)==d['engine_pins_sha256'],'E_PIN','exact original local engine differs')
  db=exact_file(loc.parent/'program.sqlite');dbnode=inode(db)
  selected=valid_pin(parse(rows[pf][0]),anchored if recovery else None) if pf else anchored
  if recovery:
   z,h=confirmed(db,dbnode,policy,profile,d);unchanged(rows)
   return {'ok':True,'status':'accepted_revision_confirmed','program':valid_pin(pin(z)),'previous_program':previous,'actual_current_head':h,'current_head_matches':h==anchored,'gate_sha256':digest(z['gate']),'read_only':True},0
  need(loc.name=='locator.json' and previous is None and anchored['revision']==1,'E_PIN','exact initial normal project locator')
  need(authoring is None or not recovery,'E_SCOPE','recovery does not grant authoring')
  if cap is not None:
   profile=authoring.AuthorizedStatementProfile(policy,at,d['local_build_attestation_sha256'],cap,planner_sha)
   need(profile.engine.core_sha==d['core_sha256']and digest(profile.engine.pins)==d['engine_pins_sha256'],'E_PIN','original execution engine unchanged')
  text_flow=action.startswith('text-');text_review=None;text_draft=None;text_expected=None;text_review_path=None;text_result=None;text_destination=None;text_out_guard=None;view_guard=None
  if text_flow:
   helper=cli.parent/'source_local_text_edit.py';need(raw(helper)=='8daa440172cd5a45b07802ce029d48740b2b847efe0d9b3fa2c3ba9d2054fc60','E_ENGINE','exact local structural text adapter')
   import source_local_text_edit as te
   renderer,leaf=te.load(cli,raw,need);text_error=leaf.TextRefusal
   add_capture(rows,[cli,helper,cli.parent/'standard_structural_text.py',cli.parent/'standard_text_leaf_edit.py'])
   if action=='text-view':
    view_guard=leaf.pin_destination(output(a.output),root)
   elif action=='text-preview':
    text_draft=exact_file(a.text_file);add_capture(rows,[text_draft]);text_review_path=output(a.review);view_guard=leaf.pin_destination(text_review_path,root)
    text_out_guard=leaf.pin_destination(output(a.next_pin),root);need(text_review_path!=text_out_guard[0],'E_OUTPUT','distinct review and next Pin')
   else:
    text_review_path=exact_file(a.review);add_capture(rows,[text_review_path]);need(issha(a.review_sha256) and bh(rows[text_review_path][0])==a.review_sha256,'E_PIN','exact reviewed text edit token required')
    text_expected=parse(rows[text_review_path][0]);need(type(text_expected)is dict and text_expected.get('schema')==(authoring.REVIEW if cap is not None else te.SCHEMA) and text_expected.get('approval_granted')is False and text_expected.get('committed')is False and text_expected.get('cli_sha256')==raw(cli)and text_expected.get('locator')==str(input_locator) and text_expected.get('local_pin')==str(pf),'E_PIN','exact original local text edit review identity')
    text_draft=exact_file(text_expected['text_file']);add_capture(rows,[text_draft]);text_out_guard=leaf.pin_destination(output(Path(text_expected['next_pin'])),root)
    need(list(text_out_guard[1])==text_expected.get('next_pin_parent_identity'),'E_OUTPUT','reviewed next Pin destination identity differs')
  args_text_path=getattr(a,'args_text',None)if action=='run'else None
  if action=='run':need((args_text_path is None)!=(getattr(a,'args_file',None)is None),'E_INPUT','exactly one JSON or readable argument file required')
  argpath=exact_file(args_text_path if args_text_path is not None else a.args_file)if action=='run'else None
  reqpath=exact_file(a.request_file)if action in ('query','preview','commit','impact','relation')or(action in ('branch','flow','flow-commit')and a.request_file is not None)else None
  impactpath=exact_file(a.cases_file)if action=='impact' and a.cases_file is not None else None
  if argpath:
   # The new text route has a smaller real capture limit, not just a
   # pre-read stat check. The historical JSON allowance stays unchanged.
   add_capture(rows,[argpath],1024*1024 if args_text_path is not None else 8*1024*1024)
  if reqpath:add_capture(rows,[reqpath],128*1024 if action in ('branch','relation','flow','flow-commit')else 8*1024*1024)
  if impactpath:add_capture(rows,[impactpath],64*1024)
  if args_text_path is not None:
   bootstrap_path=cli.parent/'project_text_bootstrap.py';literal_path=cli.parent/'text_projection.py';workspace_path=cli.parent/'source_local_workspace.py'
   add_capture(rows,[q for q in (cli,workspace_path,bootstrap_path,literal_path)if q not in rows])
   need(bh(rows[bootstrap_path][0])=='12ff10582e045901f77ab816aa12f597761ca8746fb14a409b44561d45d52103' and bh(rows[literal_path][0])=='56715ea957217f40624fdba927c42cdca2b9e19fad4e0e6a2fe97a699cc84bd7','E_ENGINE','exact original text AST and literal parser components')
   import project_text_bootstrap as bootstrap,text_projection as literal_reader
   need(Path(bootstrap.__file__).absolute()==bootstrap_path and Path(literal_reader.__file__).absolute()==literal_path and bootstrap.text is literal_reader,'E_ENGINE','actual exact original parser modules')
   text_error=literal_reader.TextRefusal;unchanged(rows)
   args=readable_args(rows[argpath][0],bootstrap,literal_reader,need)
   # Validate exact captured identity also after derivation, then retain the
   # same watch across original checked run and authenticated head verification.
   need(len(canonical(args))<=1024*1024,'E_RESOURCE','bounded canonical readable argument data');unchanged(rows)
  else:args=parse(rows[argpath][0])if argpath else None
  req=parse(rows[reqpath][0])if reqpath else None
  impact_cases=parse(rows[impactpath][0])if impactpath else None
  graph_ops=None;find_ops=None;dev_ops=None
  dependency_ops=None
  if not own_graph and action=='query' and type(req)is dict and req.get('relation')=='standard-affected-definitions':
   need(cap is None and not recovery and type(profile)is LocalProfile,'E_SCOPE','exact ordinary current source-local profile only')
   dep=exact_file(cli.parent/'source_local_dependency.py')
   add_capture(rows,[q for q in (cli,dep)if q not in rows])
   need(bh(rows[dep][0])=='a1e7aa58b3078b6477b0cadc2a4beeed5afcd909f208062677cb305007548b9f','E_ENGINE','exact additive read-only dependency adapter')
   import source_local_dependency as dependency_ops
   need(Path(dependency_ops.__file__).resolve()==dep and dependency_ops.direct is direct,'E_ENGINE','exact active original direct graph adapter');unchanged(rows)

  if not own_graph and type(req)is dict and (action=='query'and req.get('relation')in ('standard-development-capabilities','standard-development-options','standard-signature-recipe','standard-signature-delete-draft','standard-signature-draft')or action in ('preview','commit')and req.get('op')in ('standard_replace_expression_v1','standard_signature_add_recipe_v1','standard_signature_delete_v1','standard_signature_add_v1','standard_port_display_rename_v1')):
   # Exact existing locked expression and compact signature algorithms, original local engine only.
   # Do not widen source-local generic impact or authoring capability routes.
   need(cap is None and type(profile)is LocalProfile,'E_SCOPE','exact normal source-local locator and original profile required')
   pins={'ordinary_graph_development': '4de0c9f4ffb920983ce18adbfea6c4294da25f3cde35bf4bf85a09ad94de183b', 'ordinary_graph_operator': '4602dc82683b844fcf7bcc55b0401eee0070677ebee6e10470754f0d7d8951a3', 'source_local_graph_ops': 'ae0134ad8261bd0232106324931a469b01d0ca27921c02f69d22ad916355798d', 'source_local_locked': '874e319637bd6705273df9684c06b203b9d0adf434728cf45327c0ac4cd4c9f8', 'standard_direct_large': '2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08', 'standard_graph_move': '78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433', 'standard_locked_project': 'bfb2f9a0907f3fa77e043e1e068c33dfefd40c3952e6e456a039df54d394c14d', 'standard_statement_project': '91582ac7dba4257077942bce860122c33b7c15f4b56914a10ce7a1406d4778ba'}
   delete_scope=req.get('op')=='standard_signature_delete_v1'or req.get('relation')in ('standard-signature-delete-draft','standard-development-capabilities')
   explicit_scope=req.get('op')=='standard_signature_add_v1'or req.get('relation')=='standard-signature-draft'
   if delete_scope:pins.update({'standard_signature_lifecycle': '5052a1b241ab12e7d79e1f3c8acd749f17c0dd2cc264cd88a33bbbf4e64fb5c2', 'standard_control_clipboard_project': '2b19ae194a1acba0bdc0da963832dd9e3a95c2fd89babba6c2d441f800f5e07e', 'standard_definition_project': '36953f3c615b35971af3a9a5e9c60b2ee1561d8710e8f51fcb21d033b46d5a88', 'standard_existing_definition_project': '26be3628ef4d4e17d7311b7969b20c13dd8e6d4bb8b445e182cfeb4dbd9a5dcc', 'standard_large_project': '8313dd3fe0b03535e23ed60cfecf8d9e7e023bb624f6d8be8a1fe4fd667644ae'})
   if explicit_scope:pins['standard_large_project']='8313dd3fe0b03535e23ed60cfecf8d9e7e023bb624f6d8be8a1fe4fd667644ae'
   paths={n:exact_file(cli.parent/(n+'.py'))for n in pins}
   add_capture(rows,[p for p in [cli,*paths.values()]if p not in rows])
   need(all(bh(rows[p][0])==pins[n]for n,p in paths.items()),'E_ENGINE','exact existing locked graph planner components')
   import ordinary_graph_development as dev_ops
   modules={'ordinary_graph_development':dev_ops,'ordinary_graph_operator':dev_ops.prior,'source_local_graph_ops':dev_ops.prior.graph,'standard_graph_move':dev_ops.move,'standard_statement_project':dev_ops.statements,'source_local_locked':dev_ops.prior.graph.old,'standard_direct_large':dev_ops.direct,'standard_locked_project':dev_ops.prior.locked}
   if delete_scope:
    lifecycle=dev_ops.move.prev;modules.update({'standard_signature_lifecycle':lifecycle,'standard_control_clipboard_project':lifecycle.prev,'standard_definition_project':lifecycle.v,'standard_existing_definition_project':lifecycle.previous,'standard_large_project':lifecycle.base.up})
   if explicit_scope:modules['standard_large_project']=dev_ops.direct.up
   need(all(Path(m.__file__).absolute()==paths[n]for n,m in modules.items())and modules['source_local_locked'].LocalProfile is LocalProfile,'E_ENGINE','exact original graph and local profile modules');unchanged(rows)
   if action in ('preview','commit'):
    profile=dev_ops.LocalExpressionPlanner(policy,at,d['local_build_attestation_sha256'])
    need(type(profile.engine)is modules['source_local_locked'].LocalEngine and profile.engine.core_sha==d['core_sha256']and digest(profile.engine.pins)==d['engine_pins_sha256'],'E_PIN','original local execution engine unchanged')
  if not own_graph and action=='query' and type(req)is dict and req.get('relation')=='standard-find-expression':
   # Reuse the exact existing ordinary read-only finder on the original
   # fully verified local locked graph. No installed engine/profile change.
   need(cap is None,'E_SCOPE','exact local structural search uses the normal current locator')
   paths={n:exact_file(cli.parent/(n+'.py'))for n in ('ordinary_graph_find','ordinary_graph_operator','source_local_graph_ops','standard_graph_move')}
   pins={'ordinary_graph_find':'4f55a4db8df8707d3f132ac706ac65b330ea44707ae5122f2b2d28f9fc435797','ordinary_graph_operator':'4602dc82683b844fcf7bcc55b0401eee0070677ebee6e10470754f0d7d8951a3','source_local_graph_ops':'ae0134ad8261bd0232106324931a469b01d0ca27921c02f69d22ad916355798d','standard_graph_move':'78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433'}
   add_capture(rows,[p for p in [cli,*paths.values()]if p not in rows]);need(all(bh(rows[p][0])==pins[n]for n,p in paths.items()),'E_ENGINE','exact existing structural locator and components')
   import ordinary_graph_find as find_ops
   modules={'ordinary_graph_find':find_ops,'ordinary_graph_operator':find_ops.prior,'source_local_graph_ops':find_ops.prior.graph,'standard_graph_move':find_ops.prior.move}
   need(all(Path(m.__file__).absolute()==paths[n]for n,m in modules.items()),'E_ENGINE','exact dispatched original structural locator modules');unchanged(rows)
  if not own_graph and type(req)is dict and (action=='query'and req.get('relation')in ('standard-definitions','standard-edit-options')or action in ('preview','commit','impact')and req.get('op')=='standard_replace_operator_v1'):
   gp=exact_file(cli.parent/'source_local_graph_ops.py');gp_sha='ae0134ad8261bd0232106324931a469b01d0ca27921c02f69d22ad916355798d'
   add_capture(rows,[cli,gp]);need(bh(rows[gp][0])==gp_sha,'E_ENGINE','exact graph discovery/operator adapter')
   import source_local_graph_ops as graph_ops
   need(Path(graph_ops.__file__).resolve()==gp,'E_ENGINE','exact active graph adapter module');unchanged(rows)
   if action in ('preview','commit','impact'):
    need(cap is None,'E_SCOPE','explicit graph transaction uses normal local locator')
    profile=graph_ops.OperatorPlanner(policy,at,d['local_build_attestation_sha256'],gp_sha)
    need(profile.engine.core_sha==d['core_sha256']and digest(profile.engine.pins)==d['engine_pins_sha256'],'E_PIN','original execution engine unchanged')
  if action=='impact':
   need(cap is None,'E_SCOPE','read-only impact uses the original current local locator')
   impact_helper=exact_file(cli.parent/'source_local_impact.py')
   add_capture(rows,[impact_helper,*([cli]if cli not in rows else [])]);need(bh(rows[impact_helper][0])=='0ab2a934da9ce66054f786575f6814f022fb710c0864d3a0c35d0523debde8d8','E_ENGINE','exact read-only impact adapter')
   import source_local_impact
   need(Path(source_local_impact.__file__).resolve()==impact_helper,'E_ENGINE','exact active impact adapter');unchanged(rows)
  repair_adapter=None;repair_modules=None
  move_preview=action=='preview'and type(req)is dict and req.get('op')=='standard_statement_move_v1'
  if move_preview or action=='flow-commit' or (action=='flow'and a.propose_order):
   need(not own_graph and cap is None and authoring is None and not recovery and type(profile)is LocalProfile,'E_SCOPE','exact normal local locked preview only')
   need(move_preview or reqpath is not None,'E_INPUT','explicit independent flow reference required for order proposal')
   helper=exact_file(cli.parent/'source_local_flow_repair.py')
   add_capture(rows,[q for q in (cli,helper)if q not in rows]);need(bh(rows[helper][0])=='471ee78dd533f2bb8a1bf960d4eeeb38b195df575c8abdd418084891e551abf6','E_ENGINE','exact active local adjacent flow proposal adapter')
   import source_local_flow_repair as repair_adapter
   need(Path(repair_adapter.__file__).resolve()==helper,'E_ENGINE','exact imported local order proposal adapter')
   add_capture(rows,[q for n in repair_adapter.PINS for q in (exact_file(cli.parent/n),)if q not in rows])
   repair_modules=repair_adapter.load(cli.parent,rows,bh);unchanged(rows)
   if move_preview:
    profile=repair_adapter.preview_profile(policy,at,d['local_build_attestation_sha256'],repair_modules)
    need(profile.engine.core_sha==d['core_sha256']and digest(profile.engine.pins)==d['engine_pins_sha256'],'E_PIN','original preview-only local engine unchanged')
  branch_modules=None;flow_modules=None;branch_dest=None;branch_parent=None;branch_db_before=None;branch_protected=None;wal_read=None;wal_summary=None
  if action=='branch':
   need(cap is None and authoring is None and not recovery,'E_SCOPE','exact normal source-local read-only branch locator')
   helper=exact_file(cli.parent/'source_local_branch.py')
   add_capture(rows,[q for q in (cli,helper)if q not in rows]);need(bh(rows[helper][0])=='5ee2679c914a4fd8a7412fb4b09c5b0115f715411f4c46d5577d7cf165cc3e64','E_ENGINE','exact active source-local branch adapter')
   import source_local_branch as local_branch
   need(Path(local_branch.__file__).resolve()==helper,'E_ENGINE','exact imported local branch adapter')
   paths=[exact_file(cli.parent/n)for n in local_branch.PINS]
   add_capture(rows,[q for q in [*paths,profile.engine.core]if q not in rows]);need(bh(rows[profile.engine.core][0])==profile.engine.core_sha,'E_PIN','exact captured attested local core')
   branch_modules=local_branch.load(cli.parent,rows,bh);unchanged(rows)
   branch_dest=output(a.output);need(not branch_dest.is_relative_to(db.parent)and not branch_dest.is_relative_to(at.parent),'E_OUTPUT','new evidence directory external to original authority and local build')
   branch_parent=branch_modules[0].dirid(branch_dest.parent);branch_db_before=capture(db,64*1024*1024)
   branch_protected={v[1][:2]for v in rows.values()};need(branch_db_before[1][:2]not in branch_protected,'E_INPUT','original local DB aliases captured branch input');branch_protected.add(branch_db_before[1][:2])
   branch_modules[-1].sidecar_state(db,branch_protected)
  if action=='relation':
   need(not own_graph and cap is None and authoring is None and not recovery and type(profile)is LocalProfile,'E_SCOPE','exact current normal locked source-local locator only')
   need(issha(a.request_sha256)and bh(rows[reqpath][0])==a.request_sha256,'E_PIN','explicit independent relation request raw digest required')
   relation_path=exact_file(cli.parent/'source_local_relation.py')
   rpins={relation_path:'d9e3a06813c3dc86f9d765e8e2e32f3d76ab6904613e84fc057e488ffc5c4932',exact_file(cli.parent/'source_local_impact.py'):'0ab2a934da9ce66054f786575f6814f022fb710c0864d3a0c35d0523debde8d8',exact_file(cli.parent/'standard_ordinary_flow_query.py'):'e05585b958830faa1058cb5a11661103db4839be6f389c95f9b6d6cab6e2a73b'}
   add_capture(rows,[q for q in [cli,*rpins,profile.engine.core]if q not in rows]);need(all(bh(rows[p][0])==h for p,h in rpins.items())and bh(rows[profile.engine.core][0])==profile.engine.core_sha,'E_ENGINE','exact local relation, observer and attested core')
   import source_local_relation as relation,standard_ordinary_flow_query as relation_flow
   need(Path(relation.__file__).resolve()==relation_path and Path(relation.obs.__file__).resolve()==cli.parent/'source_local_impact.py'and Path(relation_flow.__file__).resolve()==cli.parent/'standard_ordinary_flow_query.py','E_ENGINE','exact active relation components')
   branch_dest=output(a.output);need(not branch_dest.is_relative_to(db.parent)and not branch_dest.is_relative_to(at.parent),'E_OUTPUT','new relation evidence external to authority/local build')
   branch_parent=relation.dirid(branch_dest.parent);branch_db_before=capture(db,64*1024*1024)
   branch_protected={v[1][:2]for v in rows.values()};need(branch_db_before[1][:2]not in branch_protected,'E_INPUT','original local DB aliases captured relation input');branch_protected.add(branch_db_before[1][:2]);relation_flow.sidecar_state(db,branch_protected);unchanged(rows)
  if action in ('flow','flow-commit'):
   need(cap is None and authoring is None and not recovery and not own_graph and type(profile)is LocalProfile,'E_SCOPE','exact normal current local locked read-only flow locator')
   need((reqpath is None and a.request_sha256 is None)or(reqpath is not None and issha(a.request_sha256)and bh(rows[reqpath][0])==a.request_sha256),'E_PIN','exact independent flow reference raw SHA required')
   helper=exact_file(cli.parent/'source_local_flow.py')
   add_capture(rows,[q for q in (cli,helper)if q not in rows]);need(bh(rows[helper][0])=='4314ef4c10a90c087ee4b161fa04e91c01dc4b2c73f2a433061266a994031c04','E_ENGINE','exact active source-local flow adapter')
   import source_local_flow as local_flow
   need(Path(local_flow.__file__).resolve()==helper,'E_ENGINE','exact imported local flow adapter')
   paths=[exact_file(cli.parent/n)for n in local_flow.PINS]
   add_capture(rows,[q for q in [*paths,profile.engine.core]if q not in rows]);need(bh(rows[profile.engine.core][0])==profile.engine.core_sha,'E_PIN','exact captured attested local flow Core')
   flow_modules=local_flow.load(cli.parent,rows,bh);unchanged(rows)
   branch_dest=output(a.output);need(not branch_dest.is_relative_to(db.parent)and not branch_dest.is_relative_to(at.parent),'E_OUTPUT','new evidence directory external to original authority and local build')
   branch_parent=flow_modules[0].output_identity(branch_dest.parent);branch_db_before=capture(db,64*1024*1024)
   branch_protected={v[1][:2]for v in rows.values()};need(branch_db_before[1][:2]not in branch_protected,'E_INPUT','original local DB aliases captured flow input');branch_protected.add(branch_db_before[1][:2])
   walpath=Path(str(db)+'-wal')
   if action=='flow' and not a.propose_order and os.path.lexists(walpath) and walpath.stat(follow_symlinks=False).st_size>0:
    wh=exact_file(cli.parent/'source_local_wal_read_guard.py');add_capture(rows,[wh])
    need(bh(rows[wh][0])=='12959be25c110c8f3f07d564a37215b5d0b874756f6c2f9a1b2e5cb3787d9e83','E_ENGINE','exact normal committed WAL readonly guard')
    import source_local_wal_read_guard as wr
    need(Path(wr.__file__).resolve()==wh,'E_ENGINE','exact imported WAL readonly guard')
    branch_protected={v[1][:2]for v in rows.values()};need(branch_db_before[1][:2]not in branch_protected,'E_INPUT','no main alias');branch_protected.add(branch_db_before[1][:2])
    wal_read,wal_summary=wr.admit(db,branch_db_before,branch_protected,flow_modules[0],capture,bh)
   else:flow_modules[0].sidecar_state(db,branch_protected)
  flow_review=action=='flow'and (a.review is not None or a.next_pin is not None)
  flow_commit=action=='flow-commit';flow_review_path=None;flow_next_guard=None;flow_expected=None
  if flow_review or flow_commit:
   need(flow_commit or (a.propose_order and a.review is not None and a.next_pin is not None),'E_INPUT','review and next Pin together require explicit flow proposal')
   cp=exact_file(cli.parent/'source_local_flow_commit.py');leafp=exact_file(cli.parent/'standard_text_leaf_edit.py')
   add_capture(rows,[q for q in (cp,leafp,cli.parent/'source_local_workspace.py')if q not in rows])
   need(bh(rows[cp][0])=='ea907bd9c6ce29bf5ebdd8c0a471b691781fff94c931a1238a16762871758f07' and bh(rows[leafp][0])=='4aa641019b38220d510afd56aa79855cae4044028e5ebc0af551871f9a29fde3','E_ENGINE','exact explicit flow review and original Pin guard')
   import source_local_flow_commit as fc,standard_text_leaf_edit as fl
   need(Path(fc.__file__).resolve()==cp and Path(fl.__file__).resolve()==leafp,'E_ENGINE','exact flow review and Pin guard modules')
   if flow_commit:
    flow_review_path=exact_file(a.review);add_capture(rows,[flow_review_path],128*1024)
    need(issha(a.review_sha256)and bh(rows[flow_review_path][0])==a.review_sha256 and a.accept_reviewed_order_repair is True,'E_PIN','explicit exact reviewed order repair confirmation required')
    flow_expected=parse(rows[flow_review_path][0]);a.trace_limit=flow_expected['trace_limit'];a.budget=flow_expected['budget'];a.propose_order=False
    flow_next_guard=fl.pin_destination(output(Path(flow_expected['next_pin'])),root)
   else:
    flow_review_path=output(a.review);flow_review_guard=fl.pin_destination(flow_review_path,root)
    flow_next_guard=fl.pin_destination(output(a.next_pin),root)
   need(flow_next_guard[0]!=flow_review_path and not flow_next_guard[0].is_relative_to(branch_dest) and not flow_review_path.is_relative_to(branch_dest)and not flow_review_path.is_relative_to(db.parent)and not flow_review_path.is_relative_to(at.parent),'E_OUTPUT','distinct external review, replay and next Pin paths')
   need(not flow_next_guard[0].is_relative_to(at.parent)and not flow_next_guard[0].is_relative_to(db.parent),'E_OUTPUT','next Pin outside local build and authority')
   branch_protected={v[1][:2]for v in rows.values()};need(branch_db_before[1][:2]not in branch_protected,'E_INPUT','no DB aliases');branch_protected.add(branch_db_before[1][:2]);flow_modules[0].sidecar_state(db,branch_protected)
  out=flow_next_guard[0]if flow_commit else output(a.next_pin)if action=='commit'else text_out_guard[0] if action=='text-commit' else None
  p=Project(db,policy,profile,readonly=True,create=False);wal_watcher=None
  try:
   if wal_read is not None:
    need(action=='flow'and not a.propose_order and not flow_review and not flow_commit,'E_SCOPE','committed WAL observation only')
    second_policy=Policy(doc,d['approved_spec_sha256']);second_profile=LocalProfile(second_policy,at,d['local_build_attestation_sha256']);need(second_profile.engine.pins==profile.engine.pins,'E_PIN','same exact original local observer engine')
    wal_watcher=Project(db,second_policy,second_profile,readonly=True,create=False);need(wal_watcher.db.execute('PRAGMA query_only').fetchone()==(1,),'E_SCOPE','actual independent original readonly watcher')
    wal_version=wal_watcher.db.execute('PRAGMA data_version').fetchone()[0];wal_read();p.db.execute('BEGIN');flow_modules[0].metadata(p.db,selected,policy.hash);need(p.db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'E_STALE','actual current SQLite integrity check failed')
   # Keep this watcher open BEFORE the first authenticated head read and
   # through writer CAS. Its data_version detects external commits.
   v=p.db.execute('PRAGMA data_version').fetchone()[0];initial_identity=db_identity(db)
   def watch():
    unchanged(rows);need(inode(db)==dbnode and p.db.execute('PRAGMA data_version').fetchone()[0]==v,'E_STALE','local current authority changed during operation')
    if action in ('branch','relation','flow','flow-commit'):
     need(p.readonly is True and p.db.execute('PRAGMA query_only').fetchone()==(1,),'E_SCOPE','actual original readonly source-local Project required');need(capture(db,64*1024*1024)==branch_db_before,'E_STALE','exact original local DB changed')
     if wal_read is None:(branch_modules[-1]if action=='branch'else relation_flow if action=='relation'else flow_modules[0]).sidecar_state(db,branch_protected)
     else:
      wal_read();need(wal_watcher.db.execute('PRAGMA data_version').fetchone()[0]==wal_version and pin(wal_watcher.head(d['store_id']))==selected,'E_STALE','independent actual current read watcher head changed');wal_read()
    if flow_next_guard is not None:fl.pin_destination_guard(flow_next_guard)
    if flow_review:fl.pin_destination_guard(flow_review_guard)
    if text_flow:
     if view_guard is not None:leaf.pin_destination_guard(view_guard)
     if text_out_guard is not None:leaf.pin_destination_guard(text_out_guard)
   policy.guard=watch;watch()
   snap=p.head(d['store_id']);valid_pin(selected,pin(snap))
   base=p.historical(anchored['store_id'],anchored['revision'],anchored['snapshot_sha256']);valid_pin(anchored,pin(base));need(digest(base['gate'])==d['gate_sha256'],'E_PIN','initial locator Gate differs')
   if own_graph:need(snap['relation_report'].get('local_graph_origin')==base['relation_report'].get('local_graph_origin'),'E_PIN','own-graph current origin differs from anchored initial graph')
   if cap is not None:authoring.cap_verify(cap,loc,rows[loc][0],dbnode,snap,planner_sha);watch()
   if action=='adopt-authoring':
    # Reuse the original bounded exact text output and parent-inode guards.
    helper=exact_file(cli.parent/'source_local_text_edit.py');need(raw(helper)=='8daa440172cd5a45b07802ce029d48740b2b847efe0d9b3fa2c3ba9d2054fc60','E_ENGINE','exact original local text output adapter')
    import source_local_text_edit as te
    renderer,leaf=te.load(cli,raw,need);text_error=leaf.TextRefusal
    add_capture(rows,[cli,helper,cli.parent/'standard_structural_text.py',cli.parent/'standard_text_leaf_edit.py'])
    dest_guard=leaf.pin_destination(output(a.output),root);dest=dest_guard[0]
    newcap=authoring.cap_doc(loc,rows[loc][0],dbnode,snap,planner_sha);watch();need(canonical(p.head(d['store_id']))==canonical(snap) and db_identity(db)==initial_identity,'E_STALE','current authority changed before adoption');watch();leaf.pin_destination_guard(dest_guard)
    payload=canonical(newcap)+b'\n';publish_files([(dest,payload)])
    te.verify_published(leaf,dest_guard,payload,need);published=capture(dest);watch()
    need(canonical(p.head(d['store_id']))==canonical(snap)and db_identity(db)==initial_identity,'E_STALE','current authority changed during adoption; capability unusable');watch()
    te.verify_published(leaf,dest_guard,payload,need);need(capture(dest)==published,'E_STALE','published capability identity changed; do not use it')
    return {'ok':True,'program':selected,'authoring_locator':str(dest),'authoring_locator_raw_sha256':bh(payload),'database_write':False,'business_approval_granted':False,'original_engine_unchanged':True,'scope':authoring.SCOPE},0
   def current_check(x):
    stored=snap['gate']['checked']
    fields=('entry','source_sha256','source_kind','source_schema','revision','resolved_graph_sha256','checked_ir_sha256','effect_mask','requires_atomic','may_pause','independent_transport_verified')
    need(all(k in x and k in stored and canonical(x[k])==canonical(stored[k])for k in fields),'E_PIN','actual checked source/revision/entry/graph/IR/admission differs from accepted Gate')
   if action=='text-view':result=te.view(renderer,snap,selected,a.definition,a.max_bytes,need)
   elif action in ('text-preview','text-commit'):
    need(len(rows[text_draft][0])<=leaf.MAX_TEXT,'E_RESOURCE','bounded reviewed structural text')
    edited=rows[text_draft][0].decode('utf8');definition=a.definition if action=='text-preview'else text_expected['definition']
    review_rows={q:v for q,v in rows.items()if q!=text_review_path}
    if cap is None:text_review,req,prior,candidate=te.derive(leaf,renderer,p,snap,selected,definition,edited,cli,loc,pf,text_draft,review_rows,text_out_guard[0],text_out_guard[1],canonical,digest,need)
    else:text_review,req,prior,candidate=authoring.derive(renderer,p,snap,selected,definition,edited,cli,input_locator,pf,text_draft,review_rows,text_out_guard[0],text_out_guard[1],cap)
    watch()
    if action=='text-commit':
     need(canonical(text_review)==canonical(text_expected),'E_STALE','reviewed text, Pin, inputs or exact original local preview changed')
     result=None
    else:result={'ok':True,**text_review,'preview':prior}
   elif action=='read':result={'ok':True,'program':selected,'source':snap['source'],'gate':snap['gate'],'official_equivalence_claimed':False}
   elif action=='check':
    x=profile.engine.prepare(snap['source'],snap['revision']);current_check(x['check']);result={'ok':True,'program':selected,'core':x['check'],'business_approval_changed':False}
   elif action=='run':
    if args_text_path is not None:
     # Names must be the exact already checked ABI parameter identities.
     # Original core remains the single authority for all input value types.
     ports=snap['gate']['checked']['ports'];names=[r['id']for r in ports]
     need(type(ports)is list and all(type(n)is str for n in names)and len(set(names))==len(names)and set(args)==set(names),'E_INPUT','readable arguments must name each exact current checked input once')
     watch()
    x=profile.engine.call(profile.engine.lower(snap['source']),snap['revision'],'run',args=args);current_check(x)
    # The old JSON receipt stays exactly unchanged; new raw text is never
    # labeled as raw JSON or accepted business material.
    arg_receipt={'args_raw_sha256':bh(rows[argpath][0]),'args_sha256':digest(args)}if args_text_path is None else {'args_input_format':'bind-readable-args-v1','args_text_raw_sha256':bh(rows[argpath][0]),'args_canonical_json_sha256':bh(canonical(args)),'args_sha256':digest(args)}
    result={'ok':True,'program':selected,'core':x,**arg_receipt,'host_granted':False}
   elif action=='query':
    if own_graph:result=own_query(snap,req)
    elif dependency_ops is not None:
     need(p.readonly is True and p.db.execute('PRAGMA query_only').fetchone()==(1,),'E_SCOPE','actual original readonly project required');watch()
     result=dependency_ops.query(snap,req);watch()
    elif dev_ops is not None:result=dev_ops.local_development_query(snap,req)
    elif find_ops is not None:result=find_ops.query(snap,req)
    elif graph_ops is not None:result=graph_ops.query(snap,req)
    else:
     need(req.get('relation')in ('standard-project','standard-definition','standard-ports','standard-refs','node','node-list'),'E_SCOPE','local-source graph query only');result=locked.query(snap,req)
   elif action=='preview':result={'ok':True,'program':selected,'preview':p.preview(d['store_id'],selected['revision'],selected['snapshot_sha256'],req)}
   elif action=='impact':result=source_local_impact.impact(snap,profile,req,impact_cases);watch()
   elif action=='branch':result=local_branch.observe(a,profile,snap,selected,req,bh(rows[reqpath][0])if reqpath else None,branch_dest,branch_parent,branch_modules,watch)
   elif action=='flow':
    result=local_flow.observe(a,profile,snap,selected,req,bh(rows[reqpath][0])if reqpath else None,branch_dest,branch_parent,flow_modules,watch,repair_adapter,repair_modules)
    if flow_review:
     proposal=result['order_repair']['proposal'];need(proposal is not None,'E_PENDING','no unique bounded reviewed order proposal')
     need(result['order_repair']['status']=='UNIQUE_DETACHED_LOCAL_ADJACENT_FLOW_ORDER_REPAIR','E_SCOPE','nonadjacent candidate is detached only; existing adjacent review does not authorize it')
     _,_,pv=repair_adapter.plan(profile,snap,proposal['request'],repair_modules);watch()
     review=fc.review(snap,pv,result,a,loc,pf,reqpath,req,rows,bh,flow_next_guard,cli)
     payload=canonical(review)+b'\n';need(len(payload)<=128*1024,'E_RESOURCE','bounded explicit flow review')
   elif action=='flow-commit':
    ctx={};baseline=local_flow.observe(a,profile,snap,selected,req,bh(rows[reqpath][0]),branch_dest,branch_parent,flow_modules,watch,None,None,ctx)
    fc.prior_review(flow_expected,snap,a,loc,pf,reqpath,req,rows,bh,flow_review_path,flow_next_guard,cli,baseline);watch()
    cand=branch_dest/'commit-candidate';cand.mkdir(mode=0o700);ci=flow_modules[0].output_identity(cand);bi=flow_modules[0].output_identity(branch_dest)
    def replay_watch():
     watch();need(flow_modules[0].output_identity(cand)==ci and flow_modules[0].output_identity(branch_dest)==bi and flow_modules[0].output_identity(branch_dest.parent)==branch_parent,'E_STALE','exact fresh flow replay directory identities')
     if hasattr(profile,'verify_receipts'):profile.verify_receipts()
    profile,req=fc.commit_profile(snap,repair_adapter,repair_modules,flow_modules,local_flow,a,flow_expected,a.review_sha256,policy,at,d['local_build_attestation_sha256'],ctx,cand,replay_watch)
    need(profile.engine.core_sha==d['core_sha256']and digest(profile.engine.pins)==d['engine_pins_sha256'],'E_PIN','original reviewed local engine unchanged');policy.guard=replay_watch;replay_watch();result=None
   elif action=='relation':result=relation.observe(profile,snap,selected,req,bh(rows[reqpath][0]),branch_dest,branch_parent,watch)
   else:result=None
   if action not in ('commit','text-commit','flow-commit'):
    need(db_identity(db)==initial_identity and canonical(p.head(d['store_id']))==canonical(snap),'E_STALE','current local authority changed');watch()
    if action=='text-view':
     payload=result['text'].encode('utf8');need(bh(payload)==result['view_sha256'],'E_PIN','actual structural view raw hash')
     publish_files([(view_guard[0],payload)])
     te.verify_published(leaf,view_guard,payload,need)
     return {**result,'output':str(view_guard[0]),'source_local_read_only':True},0
    if action=='text-preview':
     b=canonical(text_review)+b'\n';publish_files([(text_review_path,b)])
     te.verify_published(leaf,view_guard,b,need);token=bh(b)
     return {**result,'review_file':str(text_review_path),'review_sha256':token,'commit_command':te.start_command(text_review,text_review_path,token,cli)},0
    if flow_review:
     publish_files([(flow_review_path,payload)]);need(raw(flow_review_path)==bh(payload)and flow_review_path.parent.resolve()==flow_review_path.parent and (flow_review_path.parent.stat().st_dev,flow_review_path.parent.stat().st_ino,flow_review_path.parent.stat().st_mode)==flow_review_guard[1],'E_OUTPUT','exact review bytes and parent written');result={**result,'review_file':str(flow_review_path),'review_sha256':bh(payload)}
    if wal_read is not None:p.db.execute('ROLLBACK');watch();result={**result,'current_readonly_wal_observation':wal_summary}
    return result,0
   # Before and INSIDE original CAS, policy.verify invokes this watcher;
   # original Project.commit, _publish and require_policy are not replaced.
   need(canonical(p.head(d['store_id']))==canonical(snap),'E_STALE','base changed before writer');watch()
   staged={};recovery_path=None
   def stage(s):
    nonlocal recovery_path
    watch();need(not staged and s['parent']==selected['snapshot_sha256']and s['revision']==selected['revision']+1,'E_PIN','exact prospective commit ancestry')
    if flow_commit:
     replay_watch();proof=s['relation_report'].get('flow_order_commit_evidence');need(type(proof)is dict and proof['review_raw_sha256']==a.review_sha256 and proof['independent_reference_raw_sha256']==a.request_sha256 and proof['base_program']==selected,'E_PIN','exact prospective reviewed flow evidence')
    if action=='text-commit':
     te.check_snapshot(s,text_review,digest,need)
     if cap is not None:authoring.check_snapshot(s,text_review)
    item=config_for(at,rows[pp],profile,s,selected,recovery=True)
    recovery_path=loc.parent/('commit-recovery-r'+str(s['revision'])+'-'+item['program']['snapshot_sha256']+'.json')
    publish_files([(recovery_path,canonical(item)+b'\n')]);add_capture(rows,[recovery_path]);need(parse(rows[recovery_path][0])==item,'E_PIN','exact prospective commit recovery locator')
    staged.update(item);watch()
    if flow_commit:replay_watch()
   profile.before_snapshot=stage
   try:
    w=Project(db,policy,profile,readonly=False,create=False)
    try:
     watch();result=w.commit(d['store_id'],selected['revision'],selected['snapshot_sha256'],req,preview_token=flow_expected['preview']['preview_token']if flow_commit else text_review['original_preview_token']if action=='text-commit' else a.preview_token)
    finally:w.close()
   except Exception as e:
    if not staged:raise
    return late_result(e,db,dbnode,policy,profile,staged,recovery_path,rows)
   policy.guard=None;profile.before_snapshot=None
   try:
    unchanged(rows);z,h=confirmed(db,dbnode,policy,profile,staged);need(canonical(z)==canonical(result),'E_PIN','actual committed candidate differs')
    if action=='text-commit':
     te.check_snapshot(z,text_review,digest,need)
     if cap is not None:authoring.check_snapshot(z,text_review)
     leaf.pin_destination_guard(text_out_guard)
    if flow_commit:
     fl.pin_destination_guard(flow_next_guard);need(z['relation_report']['flow_order_commit_evidence']['review_raw_sha256']==a.review_sha256,'E_PIN','actual accepted flow evidence differs')
    publish_files([(out,canonical(staged['program'])+b'\n')])
    if flow_commit:need(raw(out)==bh(canonical(staged['program'])+b'\n') and out.parent.resolve()==out.parent and (out.parent.stat().st_dev,out.parent.stat().st_ino,out.parent.stat().st_mode)==flow_next_guard[1],'E_OUTPUT','exact accepted flow Pin bytes/destination')
    if action=='text-commit':need(raw(out)==bh(canonical(staged['program'])+b'\n') and out.parent.resolve()==out.parent and (out.parent.stat().st_dev,out.parent.stat().st_ino,out.parent.stat().st_mode)==text_out_guard[1],'E_OUTPUT','actual exclusive text Pin bytes or destination differs')
   except Exception as e:return late_result(e,db,dbnode,policy,profile,staged,recovery_path,rows)
   return {'ok':True,'status':'committed','committed':True,'previous_program':selected,'program':staged['program'],'actual_current_head':h,'current_head_matches':h==staged['program'],'gate':z['gate'],'next_pin_written':True,'recovery_locator':str(recovery_path),**({'flow_order_commit_evidence':z['relation_report']['flow_order_commit_evidence']}if flow_commit else {}),**({'review_file':str(text_review_path),'review_sha256':a.review_sha256,'text_delta':text_review['text_delta'],'next_pin_file':str(out)}if action=='text-commit' else {})},0
  finally:
   policy.guard=None
   if wal_watcher is not None:
    if p.db.in_transaction:p.db.execute('ROLLBACK')
    wal_watcher.close()
   p.close()
 except (ValueError,OSError,KeyError,TypeError,original_error,text_error)as e:
  out={'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)}
  if action in ('commit','text-commit','flow-commit') and out['code']=='E_VALIDATOR':out['independent_case_mismatch']=validator_mismatch(e,canonical)
  return out,2
