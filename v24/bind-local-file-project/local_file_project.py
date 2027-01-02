"""Independent local file provider adapter for the ORIGINAL Bind Project/CAS.
Never a formal installation, native Gate, or pure source-local authority.
"""
import copy,hashlib,json,os,runpy,subprocess,sys,tempfile
from pathlib import Path
os.environ['PYTHONDONTWRITEBYTECODE']='1'
PROFILE='bind-0.1-local-source-file-project-v1'
CLOSURE='8b941246ed92c0ae06e28e054e1e5f83e9dd63feacde6787043e111cbaf2d8cb'
CURRENT=('e74da824a14642047a4e4a0b4311345570f8056b','09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345','0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd')
LAUNCHER='9fb0b4860516c3d90063e8192085a8574e36d358aee50079fb6cadb53b358c62'
LIMIT=65536
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def original(repo,context):
 """Ask the verified original source-tool resolver, then load actual source components."""
 repo=Path(repo).resolve();context=Path(context).absolute();b=repo/'bindlang'
 require(b.resolve()==b and raw(b)==LAUNCHER and context.resolve()==context,'exact public launcher/context required')
 p=subprocess.run([str(b),'--context',str(context),'tool-info'],capture_output=True,timeout=120,env=os.environ)
 d=json.loads(p.stdout);require(p.returncode==0 and d['ok']is True and d['official_install']is False and d['authority_granted']is False,'original tool-info required')
 cli=Path(d['bind_executable']).absolute();require(cli.resolve()==cli and (d['public_commit'],d['source_aggregate'],raw(cli))==CURRENT,'exact current source graph tooling identity required')
 sys.path.insert(0,str(cli.parent));m=runpy.run_path(str(cli),run_name='bind_file_original_loader')
 m['get_flat_project'](edit_profile='standard-0.1-workbench-direct-file-locked')
 return cli

def make_adapter(cli,receipt,core_sha,receipt_sha):
 """Reuse shared original Policy, authority, stable graph, checker transport."""
 from flat_profile import FlatEngine,FlatProfile,need,sha,canon,file_sha,pin,at,Error,approval,Project
 import standard_file_project as old
 import standard_file_source as fs
 import standard_locked_import as locks,library_lock as lib
 receipt=Path(receipt).absolute();core=receipt.parent/'build/bind-core'
 d=json.loads(receipt.read_bytes());need(receipt.resolve()==receipt and core.resolve()==core and raw(receipt)==receipt_sha and raw(core)==core_sha,'E_PIN','explicit exact new source-build binding required')
 need(d['schema']=='bind-local-file-core-build-v1'and d['source_closure_sha256']==CLOSURE and d['source_file_count']==76 and d['core_sha256']==core_sha and d['core_bytes']==core.stat().st_size and d['fresh_source_build']is True and all(d[k]is False for k in ('authority_granted','official_equivalence_claimed','native_target_admitted')),'E_PIN','only new exact local source-built file core admitted')
 class Policy(old.Policy):
  def __init__(self,doc,expected):
   super().__init__(doc,expected)
   need(self.execution['grant']=='stdlib-stream' and len(self.doc['cases'])<=16 and all(len(old.bytes_field(z['input_hex']))<=LIMIT and (z['output_hex']is None or len(old.bytes_field(z['output_hex']))<=LIMIT) for z in self.execution['cases'].values()),'E_SCOPE','bounded single-input/new-output finite scope only')
 class Engine(old.Engine):
  def __init__(self,policy):
   # Not old.Engine.__init__, which correctly requires an exact formal V44 binary.
   FlatEngine.__init__(self,policy,core,core_sha);self.receipt=receipt;self.cli=cli
   extra={'local_file_adapter':Path(__file__).resolve(),'local_file_build_descriptor':receipt,'original_graph_cli':cli,'standard_file_project':Path(old.__file__).resolve(),'standard_file_source':Path(fs.__file__).resolve(),'standard_direct_port':Path(fs.direct.__file__).resolve(),'standard_node_allocator':Path(fs.bn.__file__).resolve(),'standard_semantic_nodes':Path(fs.bn.semantic_nodes.__code__.co_filename).resolve(),'standard_typed_nodes':Path(fs.direct.tn.__file__).resolve(),'standard_typed_ports':Path(fs.tp.__file__).resolve(),'library_lock':Path(lib.__file__).resolve(),'standard_locked_import':Path(locks.__file__).resolve()}
   self.components.update(extra);self.pins.update({k:file_sha(v)for k,v in extra.items()});self.verify_pins()
  def run_pair(self,source,wire,source_sha,dig,rev,c,row,q):
   inp=old.bytes_field(row['input_hex']);out=old.bytes_field(row['output_hex'])
   q.mkdir(mode=0o700);arg=q/'args.json';arg.write_bytes(canon(c['args']));rs=[];staged=None
   for i,(cmd,target,k,digest)in enumerate((('run',source,'--expect-source-sha',source_sha),('run-ir',wire,'--expect-ir-sha',dig))):
    ip=q/f'in-{i}';ip.write_bytes(inp);op=q/f'out-{i}'
    x=old.actual([self.core,cmd,target,k,digest,'--args-file',arg,'--budget',row['budget'],'--allow-host','stdlib-stream','--stdlib-input',ip,'--stdlib-output',op,'--revision',rev])
    need(x['checked_ir_sha256']==dig and x['independent_transport_verified']is True and x['revision']==rev and x['effect_mask']==64 and x['entry']==c['entry']and x['mode']=='interpreted' and x['requested_mode']=='interpreted','E_PIN','exact source/independent IR/provider receipt')
    need(x['value']==c['expected']and ip.read_bytes()==inp,'E_VALIDATOR','independent file case returned wrong value: '+c['id'])
    h=x.get('atomic_output',{});ha=x.get('host_admission',{})
    need(h.get('graph_path')is False and h.get('read_bytes')==len(inp) and ha.get('profiles')==['stdlib-stream']and ha.get('default_deny')is True and ha.get('input_endpoint_configured')is True and ha.get('output_endpoint_configured')is True,'E_SCOPE','actual exact scoped provider')
    if out is None:need(not op.exists() and h.get('published')is False,'E_VALIDATOR','Error publication refused')
    else:
     need(op.is_file()and not op.is_symlink(),'E_VALIDATOR','missing staged output')
     staged=op.read_bytes();need(staged==out and h.get('published')is True and h.get('staged_bytes')==len(out),'E_VALIDATOR','independent file output mismatch: '+c['id'])
    rs.append(x)
   need(rs[1]['source_kind']=='checked_ir_only' and rs[1]['input_schema']==5 and rs[1]['input_raw_sha256']==dig and rs[0]['steps']==rs[1]['steps']and rs[0]['atomic_output']==rs[1]['atomic_output'],'E_VALIDATOR','source vs independently verified IR host behavior differs')
   return rs,staged
  def verify(self,s,p):
   self.verify_pins();w=self.lower(s);need(p['source_sha256']==sha(s)and p['transport_source_sha256']==sha(w),'E_PIN','candidate transport mismatch')
   approval.require_approved(p['impact']);dig=p['check']['checked_ir_sha256'];rev=p['revision'];cases=[]
   with tempfile.TemporaryDirectory(prefix='local-file-gate-')as td:
    q=Path(td);source=q/'source.json';source.write_bytes(canon(w));wire=q/'checked.json';wire.write_bytes(canon(p['ir']));need(file_sha(wire)==dig,'E_PIN','independent checked IR bytes')
    ck=old.actual([self.core,'check-ir',wire,'--expect-ir-sha',dig,'--revision',rev])
    need(ck['independent_transport_verified']is True and ck['checked_ir_sha256']==dig and ck['source_kind']=='checked_ir_only' and ck['effect_mask']==64,'E_PIN','actual detached IR verification required')
    for i,c in enumerate(self.policy.doc['cases']):
     row=self.policy.execution['cases'][c['id']];rs,out=self.run_pair(source,wire,sha(w),dig,rev,c,row,q/f'case-{i}')
     inp=old.bytes_field(row['input_hex'])
     cases.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(rs[0]['value']),'input_sha256':old.h(inp),'output_sha256':None if out is None else old.h(out),'actual':rs[0],'independent_ir':rs[1]})
   self.verify_pins()
   return {'mode':'local_source_file_dual_checked_ir','status':'tested','program_sha':sha(s),'transport_source_sha256':sha(w),'spec_sha':self.policy.hash,'pins':self.pins,'checked':p['check'],'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':[],'not_all_inputs_proved':True,'file_execution_scope_sha256':sha(self.policy.execution),'file_gate_evidence':{'checked_ir':ck,'native_admitted':False,'formal_installation':False},'external_publication':'private approved finite case snapshots only; no live grant inferred'}
 class Profile(FlatProfile):
  def __init__(self,policy,proof=None):self.policy=policy;self.engine=Engine(policy);self.initial_lock_provenance=proof
  def initialize(self,s):
   fs.validate(s,self.initial_lock_provenance,initial=True);g,rep=super().initialize(s);reg=fs.initial_nodes(s)
   return g,{**rep,'editor_profile':PROFILE,'identity_registry':reg,'library_lock_provenance':copy.deepcopy(self.initial_lock_provenance)}
  def verify_snapshot(self,s):
   need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'}and s['schema']=='bind-workspace-flat-revision-v1'and s['approved_spec_sha']==self.policy.hash and s['relation_report']['editor_profile']==PROFILE and s['status']=='unpublished_workspace'and s['engine_pins']==self.engine.pins,'E_STORE','only exact new local file authority')
   fs.validate(s['source'],s['relation_report']['library_lock_provenance'],initial=s['revision']==1);fs.verify_nodes(s['source'],s['relation_report']['identity_registry']);g=s['gate']
   need(g['mode']=='local_source_file_dual_checked_ir'and g['status']=='tested'and g['program_sha']==sha(s['source'])and g['transport_source_sha256']==sha(fs.lower(s['source']))==g['checked']['source_sha256']and g['checked']['revision']==s['revision']and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins and g['file_execution_scope_sha256']==sha(self.policy.execution),'E_PIN','stored local file Gate/source/version binding')
   dig=g['checked']['checked_ir_sha256'];proj=g['projection'];ev=g['file_gate_evidence'];need(proj['checked_ir_sha256']==dig and proj['source_sha256']==sha(s['source'])and proj['transport_source_sha256']==g['transport_source_sha256']and ev['checked_ir']['checked_ir_sha256']==dig and ev['checked_ir']['independent_transport_verified']is True and ev['native_admitted']is False and ev['formal_installation']is False and len(g['cases'])==len(self.policy.doc['cases']),'E_PIN','stored independent IR evidence')
   for c,z in zip(self.policy.doc['cases'],g['cases']):
    row=self.policy.execution['cases'][c['id']];inp=old.bytes_field(row['input_hex']);out=old.bytes_field(row['output_hex'])
    need(z['id']==c['id']and z['entry']==c['entry']and z['args_sha256']==sha(c['args'])and z['expected_sha256']==z['actual_sha256']==sha(c['expected'])and z['input_sha256']==old.h(inp)and z['output_sha256']==(None if out is None else old.h(out)),'E_PIN','stored finite rule identity differs')
    rows=[z['actual'],z['independent_ir']]
    need(rows[1]['source_kind']=='checked_ir_only'and all(x['checked_ir_sha256']==dig and x['revision']==s['revision']and x['value']==c['expected']and x['steps']==rows[0]['steps']and x['independent_transport_verified']is True and x['mode']=='interpreted'and x['atomic_output']==rows[0]['atomic_output']for x in rows),'E_PIN','stored actual source/IR receipts differ')
  def plan(self,s,req):
   # Original stable leaf planner; move to a DIFFERENT explicit profile identity.
   b,p,r=old.Profile.plan(self,s,req);r['editor_profile']=PROFILE;r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
  def nodes(self,s,definition):
   registry=s['relation_report']['identity_registry'];rows=[]
   for node,loc in registry['live'].items():
    fid,path=fs.direct.tn.loc(loc)
    if fid!=definition or loc['kind']!='expr':continue
    x=at(fs.all_raw(s['source'])[fid],path)
    if fs.direct.up.leaf(x):rows.append({'node_id':node,'definition_id':fid,'old_node_sha':sha(x),'value':x})
   return rows
 return Policy,Profile,Project,pin,fs,lib

def run_live(project,pin_value,case,grant,directory,input_name,output_name):
 """Explicit approved finite file invocation of current ORIGINAL Project Pin.
 No caller file path enters the graph or provider; staged actual bytes only.
 """
 import re,stat,uuid
 from flat_profile import need,sha,canon,file_sha,pin
 import standard_file_project as old
 need(grant=='stdlib-stream','E_SCOPE','explicit exact single-stream grant required')
 for n in (input_name,output_name):need(type(n)is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}',n)and n not in ('.','..'),'E_INPUT','direct child file name required')
 need(input_name!=output_name,'E_OUTPUT','distinct input and output required')
 def current():
  s=project.head(pin_value['store_id']);need(pin(s)==pin_value,'E_STALE','explicit accepted local file Pin not current');return s
 s=current();engine=project.engine;policy=project.policy
 cs=[c for c in policy.doc['cases']if c['id']==case];need(len(cs)==1,'E_POLICY','explicit independently approved finite case required');c=cs[0];row=policy.execution['cases'][case]
 d=Path(directory).absolute();need(d.resolve()==d and d.is_dir(),'E_INPUT','exact explicit work directory required')
 df=os.open(d,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
 def same_dir():
  a=os.fstat(df);b=d.stat();need((a.st_dev,a.st_ino)==(b.st_dev,b.st_ino),'E_STALE','work directory changed')
 def no_output():
  try:os.stat(output_name,dir_fd=df,follow_symlinks=False)
  except FileNotFoundError:return
  need(False,'E_OUTPUT','new output required')
 def rd():
  fd=os.open(input_name,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=df)
  try:
   z=os.fstat(fd);need(stat.S_ISREG(z.st_mode)and z.st_nlink==1 and z.st_size<=LIMIT,'E_RESOURCE','bounded regular single-link input required')
   with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(LIMIT+1)
   key=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mode,st.st_mtime_ns,st.st_ctime_ns,st.st_nlink)
   need(len(b)==z.st_size and key(z)==key(os.fstat(fd))==key(os.stat(input_name,dir_fd=df,follow_symlinks=False)),'E_STALE','input changed during snapshot')
   return b
  finally:os.close(fd)
 try:
  same_dir();no_output();inp=rd();need(inp==old.bytes_field(row['input_hex']),'E_POLICY','live input not exact independent case')
  prepared=engine.prepare(s['source'],s['revision']);gate=engine.verify(s['source'],prepared)
  with tempfile.TemporaryDirectory(prefix='local-file-live-')as td:
   t=Path(td);source=t/'source.json';source.write_bytes(canon(engine.lower(s['source'])));wire=t/'checked.json';wire.write_bytes(canon(prepared['ir']));dig=prepared['check']['checked_ir_sha256'];need(file_sha(wire)==dig,'E_PIN','exact checked IR')
   rs,out=engine.run_pair(source,wire,sha(engine.lower(s['source'])),dig,s['revision'],c,row,t/'live')
  current();engine.verify_pins();same_dir();need(rd()==inp,'E_STALE','live input changed');no_output()
  output_sha=None
  if out is not None:
   name='.bind-local-file-'+uuid.uuid4().hex;created=False
   try:
    fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=df);created=True
    with os.fdopen(fd,'wb')as f:f.write(out);f.flush();os.fsync(f.fileno())
    os.link(name,output_name,src_dir_fd=df,dst_dir_fd=df,follow_symlinks=False);output_sha=old.h(out)
   finally:
    if created:
     try:os.unlink(name,dir_fd=df)
     except OSError:pass
  return {'ok':True,'local_file_pin':pin_value,'profile':PROFILE,'status':'PUBLISHED_AFTER_CURRENT_LOCAL_PROJECT_GATE' if out is not None else 'VERIFIED_ERROR_NO_PUBLICATION','input_sha256':old.h(inp),'output_sha256':output_sha,'case':case,'grant':grant,'gate_cases':len(gate['cases']),'checked_ir_sha256':dig,'source':rs[0],'independent_ir':rs[1],'formal_installation':False,'native_admitted':False,'scope':'current accepted pin rechecked before exclusive publication; not graph/filesystem combined CAS'}
 finally:os.close(df)
