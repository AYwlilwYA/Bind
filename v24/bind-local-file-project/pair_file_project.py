"""Additive existing two-role cursor provider on the same original Project/CAS.
No new core/language profile, no formal/native admission, no single-project migration.
"""
import copy,hashlib,json,os,sys,tempfile
from pathlib import Path
import local_file_project as single
PROFILE='bind-0.1-local-source-pair-file-project-v1'
CLOSURE=single.CLOSURE
PAIR=Path(__file__).resolve().parent/'pair-source'
original=single.original
raw=single.raw
def make_adapter(cli,receipt,core_sha,receipt_sha):
 from flat_profile import FlatEngine,FlatProfile,need,sha,canon,file_sha,pin,at,Error,approval,Project
 # Original explicitly distinct pair source/Policy/transport implementation,
 # not its formal native constructor or compiler.
 refs={'standard_pair_source.py':'2f991ecc1984ba3ec6e7a44d46b01b8ca0f6514d26d5d3ace1f9c588a4285a29','standard_pair_project.py':'04da1d2c8c055adc31da303f4a51fc7edec4053889a2131aa08d7c94d6ba0909'}
 for n,h in refs.items():need(raw(PAIR/n)==h,'E_ENGINE','exact original pair component required')
 sys.path.insert(0,str(PAIR));import standard_pair_source as fs,standard_pair_project as old
 need(Path(fs.__file__).resolve()==PAIR/'standard_pair_source.py'and Path(old.__file__).resolve()==PAIR/'standard_pair_project.py','E_ENGINE','exact pair original source adapter required')
 import standard_locked_import as locks,library_lock as lib
 receipt=Path(receipt).absolute();core=receipt.parent/'build/bind-core';d=json.loads(receipt.read_bytes())
 need(receipt.resolve()==receipt and core.resolve()==core and raw(receipt)==receipt_sha and raw(core)==core_sha and d['schema']=='bind-local-file-core-build-v1'and d['source_closure_sha256']==CLOSURE and d['source_file_count']==76 and d['core_sha256']==core_sha and d['core_bytes']==core.stat().st_size and d['fresh_source_build']is True and all(d[k]is False for k in ('authority_granted','official_equivalence_claimed','native_target_admitted')),'E_PIN','exact new locally source-built core required')
 class Policy(old.Policy):
  def __init__(self,doc,expected):
   super().__init__(doc,expected);need(len(self.doc['cases'])<=16,'E_SCOPE','bounded pair finite cases')
 class Engine(old.Engine):
  def __init__(self,policy):
   FlatEngine.__init__(self,policy,core,core_sha);self.cli=cli;self.receipt=receipt
   extra={'local_pair_adapter':Path(__file__).resolve(),'local_file_build_descriptor':receipt,'original_graph_cli':cli,'original_pair_project':Path(old.__file__).resolve(),'original_pair_source':Path(fs.__file__).resolve(),'standard_direct_port':Path(fs.direct.__file__).resolve(),'standard_node_allocator':Path(fs.bn.__file__).resolve(),'standard_semantic_nodes':Path(fs.bn.semantic_nodes.__code__.co_filename).resolve(),'standard_typed_nodes':Path(fs.direct.tn.__file__).resolve(),'standard_typed_ports':Path(fs.tp.__file__).resolve(),'library_lock':Path(lib.__file__).resolve(),'standard_locked_import':Path(locks.__file__).resolve()}
   self.components.update(extra);self.pins.update({k:file_sha(v)for k,v in extra.items()});self.verify_pins()
  def run_pair(self,source,wire,source_sha,dig,rev,c,row,q):
   inputs=[old.bytes_field(row['first_hex']),old.bytes_field(row['second_hex'])];out=None if row['output_hex']is None else old.bytes_field(row['output_hex'])
   q.mkdir(mode=0o700);arg=q/'args.json';arg.write_bytes(canon(c['args']));rs=[];staged=None
   for i,(cmd,target,k,digest)in enumerate((('run',source,'--expect-source-sha',source_sha),('run-ir',wire,'--expect-ir-sha',dig))):
    paths=[q/f'in-{i}-{j}'for j in range(2)]
    for ip,b in zip(paths,inputs):ip.write_bytes(b)
    op=q/f'out-{i}';x=old.actual([self.core,cmd,target,k,digest,*self.opts(row,paths,op,arg,rev)])
    need(x['checked_ir_sha256']==dig and x['independent_transport_verified']is True and x['revision']==rev and x['effect_mask']==64 and x['entry']==c['entry']and x['mode']=='interpreted'and x['requested_mode']=='interpreted','E_PIN','exact checked original pair receipt')
    need(x['value']==c['expected']and all(ip.read_bytes()==b for ip,b in zip(paths,inputs)),'E_VALIDATOR','independent pair result differs: '+c['id'])
    pr=x['pair_inputs'];need(pr['independent_cursors']==2 and pr['sealed_snapshots']is True and pr['graph_path']is False and [(r['slot'],r['sha256'],r['bytes'])for r in pr['endpoints']]==[(n,old.h(b),len(b))for n,b in zip(('first','second'),inputs)],'E_VALIDATOR','original sealed distinct per-role capture differs')
    h=x.get('atomic_output',{});ha=x.get('host_admission',{})
    need(h.get('graph_path')is False and ha.get('profiles')==['stdlib-pair-stream'] and ha.get('default_deny')is True,'E_SCOPE','actual exact scoped pair provider required')
    if out is None:need(not op.exists()and h.get('published')is False,'E_VALIDATOR','pair Error publication refused')
    else:
     need(op.is_file()and not op.is_symlink(),'E_VALIDATOR','missing pair output')
     staged=op.read_bytes();need(staged==out and h.get('published')is True and h.get('staged_bytes')==len(out),'E_VALIDATOR','independently approved pair file output mismatch: '+c['id'])
    rs.append(x)
   need(rs[1]['source_kind']=='checked_ir_only'and rs[1]['input_schema']==5 and rs[1]['input_raw_sha256']==dig and rs[0]['steps']==rs[1]['steps']and rs[0]['atomic_output']==rs[1]['atomic_output']and rs[0]['pair_inputs']==rs[1]['pair_inputs'],'E_VALIDATOR','source vs independent checked IR pair receipt differs')
   return rs,staged
  def verify(self,s,p):
   self.verify_pins();w=self.lower(s);need(p['source_sha256']==sha(s)and p['transport_source_sha256']==sha(w),'E_PIN','candidate transport mismatch')
   approval.require_approved(p['impact']);dig=p['check']['checked_ir_sha256'];rev=p['revision'];cases=[]
   with tempfile.TemporaryDirectory(prefix='local-pair-gate-')as td:
    q=Path(td);source=q/'source.json';source.write_bytes(canon(w));wire=q/'checked.json';wire.write_bytes(canon(p['ir']));need(file_sha(wire)==dig,'E_PIN','independent checked IR bytes')
    ck=old.actual([self.core,'check-ir',wire,'--expect-ir-sha',dig,'--revision',rev])
    need(ck['independent_transport_verified']is True and ck['checked_ir_sha256']==dig and ck['source_kind']=='checked_ir_only'and ck['effect_mask']==64,'E_PIN','actual detached pair IR verification required')
    for i,c in enumerate(self.policy.doc['cases']):
     row=self.policy.execution['cases'][c['id']];rs,out=self.run_pair(source,wire,sha(w),dig,rev,c,row,q/f'case-{i}')
     cases.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(rs[0]['value']),'input_sha256':{'first':row['first_sha256'],'second':row['second_sha256']},'output_sha256':None if out is None else old.h(out),'actual':rs[0],'independent_ir':rs[1]})
   self.verify_pins()
   return {'mode':'local_source_pair_dual_checked_ir','status':'tested','program_sha':sha(s),'transport_source_sha256':sha(w),'spec_sha':self.policy.hash,'pins':self.pins,'checked':p['check'],'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':[],'not_all_inputs_proved':True,'file_execution_scope_sha256':sha(self.policy.execution),'file_gate_evidence':{'checked_ir':ck,'native_admitted':False,'formal_installation':False},'external_publication':'private approved two-role finite case snapshots; no live grant inferred'}
 class Profile(FlatProfile):
  def __init__(self,policy,proof=None):self.policy=policy;self.engine=Engine(policy);self.initial_lock_provenance=proof
  def initialize(self,s):
   fs.validate(s,self.initial_lock_provenance,initial=True);g,rep=super().initialize(s);reg=fs.initial_nodes(s)
   return g,{**rep,'editor_profile':PROFILE,'identity_registry':reg,'library_lock_provenance':copy.deepcopy(self.initial_lock_provenance)}
  def verify_snapshot(self,s):
   need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'}and s['schema']=='bind-workspace-flat-revision-v1'and s['approved_spec_sha']==self.policy.hash and s['relation_report']['editor_profile']==PROFILE and s['status']=='unpublished_workspace'and s['engine_pins']==self.engine.pins,'E_STORE','only exact new local pair authority')
   fs.validate(s['source'],s['relation_report']['library_lock_provenance'],initial=s['revision']==1);fs.verify_nodes(s['source'],s['relation_report']['identity_registry']);g=s['gate']
   need(g['mode']=='local_source_pair_dual_checked_ir'and g['status']=='tested'and g['program_sha']==sha(s['source'])and g['transport_source_sha256']==sha(fs.lower(s['source']))==g['checked']['source_sha256']and g['checked']['revision']==s['revision']and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins and g['file_execution_scope_sha256']==sha(self.policy.execution),'E_PIN','stored local pair Gate/version binding')
   dig=g['checked']['checked_ir_sha256'];proj=g['projection'];ev=g['file_gate_evidence'];need(proj['checked_ir_sha256']==dig and proj['source_sha256']==sha(s['source'])and proj['transport_source_sha256']==g['transport_source_sha256']and ev['checked_ir']['checked_ir_sha256']==dig and ev['checked_ir']['independent_transport_verified']is True and ev['native_admitted']is False and ev['formal_installation']is False and len(g['cases'])==len(self.policy.doc['cases']),'E_PIN','stored independent pair IR evidence')
   for c,z in zip(self.policy.doc['cases'],g['cases']):
    row=self.policy.execution['cases'][c['id']];out=None if row['output_hex']is None else old.bytes_field(row['output_hex'])
    need(z['id']==c['id']and z['entry']==c['entry']and z['args_sha256']==sha(c['args'])and z['expected_sha256']==z['actual_sha256']==sha(c['expected'])and z['input_sha256']=={'first':row['first_sha256'],'second':row['second_sha256']}and z['output_sha256']==(None if out is None else old.h(out)),'E_PIN','stored approved separate role identity differs')
    rows=[z['actual'],z['independent_ir']]
    need(rows[1]['source_kind']=='checked_ir_only'and all(x['checked_ir_sha256']==dig and x['revision']==s['revision']and x['value']==c['expected']and x['steps']==rows[0]['steps']and x['independent_transport_verified'] is True and x['mode']=='interpreted'and x['atomic_output']==rows[0]['atomic_output']and x['pair_inputs']==rows[0]['pair_inputs']for x in rows),'E_PIN','stored actual pair source/IR receipt differs')
  def plan(self,s,req):
   # Same stable leaf operation as original single-file adapter, applied to
   # pair's exact pinned graph/source validation; no new graph opcode.
   need(set(req)=={'op','node_id','old_node_sha','value'}and req['op']=='standard_replace_leaf_v1','E_EDIT','exact existing stable scalar leaf replacement only')
   proof=s['relation_report']['library_lock_provenance'];reg=s['relation_report']['identity_registry'];loc=fs.direct.tn.resolve(reg,req['node_id']);fid,path=fs.direct.tn.loc(loc)
   need(fid.split('::')[0]==proof['app']['id']+'@'+proof['app']['version'],'E_LIBRARY_LOCK','dependency immutable')
   b=copy.deepcopy(s['source']);fn=fs.all_raw(b)[fid];oldnode=at(fn,path);need(loc['kind']=='expr'and sha(oldnode)==req['old_node_sha']and fs.direct.up.leaf(oldnode)and fs.direct.up.leaf(req['value']),'E_STALE','exact scalar leaf identity')
   at(fn,path[:-1])[path[-1]]=copy.deepcopy(req['value']);fs.validate(b,proof);fs.verify_nodes(b,reg);p=self.engine.prepare(b,s['revision']+1)
   r={'schema':'bind-flat-preview-v1','program':pin(s),'editor_profile':PROFILE,'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':{'node_id':req['node_id'],'definition_id':fid,'preserved_node_identity':True},'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':copy.deepcopy(reg),'library_lock_provenance':copy.deepcopy(proof)}
   r['preview_token']=sha(r);return b,p,r
  def nodes(self,s,definition):
   registry=s['relation_report']['identity_registry'];rows=[]
   for node,loc in registry['live'].items():
    fid,path=fs.direct.tn.loc(loc)
    if fid!=definition or loc['kind']!='expr':continue
    x=at(fs.all_raw(s['source'])[fid],path)
    if fs.direct.up.leaf(x):rows.append({'node_id':node,'definition_id':fid,'old_node_sha':sha(x),'value':x})
   return rows
 return Policy,Profile,Project,pin,fs,lib

def run_live(project,pin_value,case,grant,directory,first_name,second_name,output_name):
 """Two explicit distinct child input files, role-specific approved bytes+digest."""
 import re,stat,uuid
 from flat_profile import need,sha,canon,file_sha,pin
 import standard_pair_project as old
 need(grant=='stdlib-pair-stream','E_SCOPE','explicit exact two-role grant required')
 for n in (first_name,second_name,output_name):need(type(n)is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}',n)and n not in ('.','..'),'E_INPUT','direct child filenames required')
 need(len({first_name,second_name,output_name})==3,'E_INPUT','three distinct child filenames required')
 def current():
  s=project.head(pin_value['store_id']);need(pin(s)==pin_value,'E_STALE','current accepted local pair Pin required');return s
 s=current();engine=project.engine;policy=project.policy
 cs=[c for c in policy.doc['cases']if c['id']==case];need(len(cs)==1,'E_POLICY','explicit independently approved pair case');c=cs[0];row=policy.execution['cases'][case]
 d=Path(directory).absolute();need(d.resolve()==d and d.is_dir(),'E_INPUT','exact explicit work directory required')
 df=os.open(d,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
 def same_dir():
  a=os.fstat(df);b=d.stat();need((a.st_dev,a.st_ino)==(b.st_dev,b.st_ino),'E_STALE','work directory changed')
 def no_output():
  try:os.stat(output_name,dir_fd=df,follow_symlinks=False)
  except FileNotFoundError:return
  need(False,'E_OUTPUT','new output required')
 def rd(n):
  fd=os.open(n,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=df)
  try:
   z=os.fstat(fd);need(stat.S_ISREG(z.st_mode)and z.st_nlink==1 and z.st_size<=65536,'E_RESOURCE','bounded regular single-link role input required')
   with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(65537)
   key=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mode,x.st_mtime_ns,x.st_ctime_ns,x.st_nlink)
   need(len(b)==z.st_size and key(z)==key(os.fstat(fd))==key(os.stat(n,dir_fd=df,follow_symlinks=False)),'E_STALE','role input changed during snapshot')
   return b,key(z)
  finally:os.close(fd)
 try:
  same_dir();no_output();ins=[rd(first_name),rd(second_name)]
  need(ins[0][1][:2]!=ins[1][1][:2],'E_INPUT','distinct role inodes required')
  need([x[0]for x in ins]==[old.bytes_field(row['first_hex']),old.bytes_field(row['second_hex'])]and [old.h(x[0])for x in ins]==[row['first_sha256'],row['second_sha256']],'E_POLICY','exact independently approved separate role bytes/digests required')
  prepared=engine.prepare(s['source'],s['revision']);gate=engine.verify(s['source'],prepared)
  with tempfile.TemporaryDirectory(prefix='local-pair-live-')as td:
   t=Path(td);source=t/'source.json';source.write_bytes(canon(engine.lower(s['source'])));wire=t/'checked.json';wire.write_bytes(canon(prepared['ir']));dig=prepared['check']['checked_ir_sha256'];need(file_sha(wire)==dig,'E_PIN','exact checked IR')
   rs,out=engine.run_pair(source,wire,sha(engine.lower(s['source'])),dig,s['revision'],c,row,t/'live')
  current();engine.verify_pins();same_dir();need([rd(first_name),rd(second_name)]==ins,'E_STALE','live role input identity/bytes changed');no_output()
  output_sha=None
  if out is not None:
   name='.bind-local-pair-'+uuid.uuid4().hex;created=False
   try:
    fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=df);created=True
    with os.fdopen(fd,'wb')as f:f.write(out);f.flush();os.fsync(f.fileno())
    os.link(name,output_name,src_dir_fd=df,dst_dir_fd=df,follow_symlinks=False);output_sha=old.h(out)
   finally:
    if created:
     try:os.unlink(name,dir_fd=df)
     except OSError:pass
  return {'ok':True,'local_file_pin':pin_value,'profile':PROFILE,'status':'PUBLISHED_AFTER_CURRENT_LOCAL_PROJECT_GATE' if out is not None else 'VERIFIED_ERROR_NO_PUBLICATION','input_sha256':{'first':old.h(ins[0][0]),'second':old.h(ins[1][0])},'output_sha256':output_sha,'case':case,'grant':grant,'gate_cases':len(gate['cases']),'checked_ir_sha256':dig,'source':rs[0],'independent_ir':rs[1],'formal_installation':False,'native_admitted':False,'scope':'current accepted pin rechecked before exclusive publication; pair capture is bounded independent role snapshots, not cross-filesystem instantaneous transaction'}
 finally:os.close(df)
