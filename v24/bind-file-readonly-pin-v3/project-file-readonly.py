#!/usr/bin/env python3
"""Independent exact small-file project authority; read-only, original Project/CAS."""
import argparse,copy,hashlib,json,os,runpy,sys,tempfile
from pathlib import Path
os.environ['PYTHONDONTWRITEBYTECODE']='1'
HERE=Path(__file__).resolve().parent
PROFILE='bind-0.1-local-readonly-pure-file-project-v3'
CLOSURE='8b941246ed92c0ae06e28e054e1e5f83e9dd63feacde6787043e111cbaf2d8cb'
CORE='36a0de9e4ff40702cd2afd43e318e5a865fa9275f35ea5429c674a7d81c14247'
COMMIT='799993fc2a7b0e4a8db1aa7a124a3395cdcb146f'
PATHS=['v24/bind-csv-pure-local-research/Bind.Bytes.Pure@1.json','v24/bind-v43-stdlib-input/library/Bind.IO.InputCursor@1.json','v24/bind-text-delimiter-library/Bind.Text.Delimiter@1.json','v24/bind-text-partition-library/Bind.Text.Partition@1.json']
LOCK_RAW='836ccf491047e6c76e64b1cb0c5fe1e91fd41c4d8a5ca015f4cd6b410b523cc8'
H=lambda b:hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 for k in ('repo','learning','build-receipt','build-receipt-sha256','directory'):p.add_argument('--'+k,required=True)
 q=p.add_subparsers(dest='action',required=True)
 for action in ('plan','start'):
  s=q.add_parser(action);s.add_argument('--text-source',required=True);s.add_argument('--policy',required=True);s.add_argument('--review',required=True)
  if action=='start':s.add_argument('--review-sha256',required=True);s.add_argument('--accept-reviewed-rules',required=True,action='store_true')
 q.add_parser('head');recover=q.add_parser('recover-pin');recover.add_argument('--next-pin',required=True)
 for action in ('run','nodes','preview','commit'):
  s=q.add_parser(action);s.add_argument('--pin',required=True)
  if action=='run':s.add_argument('--case',required=True);s.add_argument('--input',required=True);s.add_argument('--grant')
  elif action=='nodes':s.add_argument('--definition',required=True)
  else:s.add_argument('--request',required=True)
  if action=='commit':s.add_argument('--preview-token',required=True);s.add_argument('--next-pin',required=True);s.add_argument('--accept-edit',required=True,action='store_true')
 a=p.parse_args();repo=Path(a.repo).absolute();destination=Path(a.directory).absolute();root=repo/'v24/bind-local-file-project'
 oldsrc=root/'local_file_project.py';wrapper=root/'project-file.py'
 if H(oldsrc.read_bytes())!='2acf53c846a134f38bf81e541d56888c703d38329fd2cce5fadb870cbc034ef4' or H(wrapper.read_bytes())!='f62d86d74ec266ddbce17d11d97c733df741234ab5be4cb56b5251fcf557bb63':raise ValueError('exact original public file adapter required')
 sys.path.insert(0,str(root));import local_file_project as L
 helper=runpy.run_path(str(wrapper),run_name='fixed_file_wrapper_helpers');read=helper['read'];strict=helper['strict'];name=helper['name'];rename_new=helper['rename_new']
 # Reserve in the destination directory, never overwrite or follow the final name.
 def reserve_pin(nextp):
  need(not os.path.lexists(nextp),'E_OUTPUT','new Pin name required')
  fd,temp=tempfile.mkstemp(prefix='.readonly-next-pin-',dir=destination);return fd,Path(temp)
 def discard_pin(fd,temp):
  try:os.close(fd)
  except OSError:pass
  temp.unlink(missing_ok=True)
 def publish_pin(fd,temp,nextp,value):
  with os.fdopen(fd,'wb')as f:f.write(canon(value));f.flush();os.fsync(f.fileno())
  rename_new(temp,nextp) # original Linux RENAME_NOREPLACE; collision never overwrites
  df=os.open(destination,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:os.fsync(df)
  finally:os.close(df)
 learner_path=HERE/'versioned_file_learner.py';learner_raw=read(learner_path)
 if H(learner_raw)!='96e89f937220573adbea8d7f2efdabce30c787c4d8c5b5ec6eb14206e6fe9c04':raise ValueError('exact versioned learner resolver source required')
 learner_ns={'__file__':str(learner_path),'__name__':'bind_versioned_file_learner','__package__':None};exec(compile(learner_raw,str(learner_path),'exec'),learner_ns)
 cli,learner_components=learner_ns['load'](repo,a.learning)
 if read(learner_path)!=learner_raw:raise ValueError('versioned learner resolver changed during verification')
 from flat_profile import FlatEngine,FlatProfile,need,sha,canon,file_sha,pin,at,Error,approval,Project
 import standard_file_project as old,standard_file_source as fs,standard_locked_import as locks,library_lock as lib,project_text_bootstrap as T
 receipt=Path(a.build_receipt).absolute();core=receipt.parent/'build/bind-core';rb=read(receipt);d=strict(rb)
 need(H(rb)==a.build_receipt_sha256 and file_sha(core)==CORE and d['schema']=='bind-local-file-core-build-v1' and d['source_closure_sha256']==CLOSURE and d['source_file_count']==76 and d['core_sha256']==CORE and d['core_bytes']==core.stat().st_size and d['fresh_source_build']is True and all(d[k]is False for k in ('authority_granted','official_equivalence_claimed','native_target_admitted')),'E_PIN','exact real local file-build receipt')
 lr=read(HERE/'small.lock.json');need(H(lr)==LOCK_RAW,'E_LIBRARY_LOCK','exact small readonly allowlist');lock=strict(lr)
 allowed={(z['id'],z['version']):z['sha256']for z in lock['packages']}
 class Policy(old.Policy):
  def __init__(self,doc,expected):
   super().__init__(doc,expected)
   need(self.execution['grant']=='stdlib-readonly'and 1<=len(self.doc['cases'])<=8 and all(z['output_hex']is None and len(old.bytes_field(z['input_hex']))<=1024 for z in self.execution['cases'].values()),'E_SCOPE','read-only finite input fixture scope; no output')
 class Engine(old.Engine):
  def __init__(self,policy):
   FlatEngine.__init__(self,policy,core,CORE);self.cli=cli
   extra={'readonly_adapter':Path(__file__).resolve(),'readonly_allowlist':HERE/'small.lock.json','local_file_build_descriptor':receipt,'original_graph_cli':cli,'original_local_file_adapter':oldsrc,'original_file_wrapper':wrapper,'standard_file_project':Path(old.__file__).resolve(),'standard_file_source':Path(fs.__file__).resolve(),'standard_direct_port':Path(fs.direct.__file__).resolve(),'standard_node_allocator':Path(fs.bn.__file__).resolve(),'standard_typed_ports':Path(fs.tp.__file__).resolve(),'library_lock':Path(lib.__file__).resolve(),'standard_locked_import':Path(locks.__file__).resolve()}
   extra.update(learner_components);self.components.update(extra);self.pins.update({k:file_sha(v)for k,v in extra.items()});self.verify_pins()
  def pair(self,source,wire,source_sha,dig,rev,c,row,q):
   inp=old.bytes_field(row['input_hex']);q.mkdir();arg=q/'args.json';arg.write_bytes(canon(c['args']));ip=q/'in';ip.write_bytes(inp);rs=[]
   for cmd,target,k,digest in (('run',source,'--expect-source-sha',source_sha),('run-ir',wire,'--expect-ir-sha',dig)):
    x=old.actual([self.core,cmd,target,k,digest,'--args-file',arg,'--budget',row['budget'],'--allow-host','stdlib-readonly','--stdlib-input',ip,'--revision',rev])
    h=x.get('readonly_input',{});ha=x.get('host_admission',{})
    need(x['checked_ir_sha256']==dig and x['revision']==rev and x['effect_mask']==64 and x['entry']==c['entry']and x['independent_transport_verified'] and x['mode']=='interpreted' and x['value']==c['expected']and ip.read_bytes()==inp,'E_VALIDATOR','independent readonly case result differs: '+c['id'])
    need(h.get('graph_path')is False and h.get('output_capability')is False and h.get('read_bytes')==len(inp) and ha.get('profiles')==['stdlib-readonly']and ha.get('default_deny')is True and ha.get('input_endpoint_configured')is True and ha.get('output_endpoint_configured')is False and 'atomic_output'not in x,'E_SCOPE','exact original readonly provider admission')
    rs.append(x)
   need(rs[1]['source_kind']=='checked_ir_only' and rs[0]['steps']==rs[1]['steps'] and rs[0]['readonly_input']==rs[1]['readonly_input'],'E_VALIDATOR','actual source/independent IR readonly behavior differs')
   return rs
  def verify(self,s,p):
   self.verify_pins();w=self.lower(s);need(p['source_sha256']==sha(s)and p['transport_source_sha256']==sha(w),'E_PIN','candidate transport differs');approval.require_approved(p['impact']);dig=p['check']['checked_ir_sha256'];rev=p['revision'];cases=[]
   with tempfile.TemporaryDirectory(prefix='readonly-gate-')as td:
    q=Path(td);source=q/'source.json';source.write_bytes(canon(w));wire=q/'checked.json';wire.write_bytes(canon(p['ir']));need(file_sha(wire)==dig,'E_PIN','independent checked IR bytes')
    ck=old.actual([self.core,'check-ir',wire,'--expect-ir-sha',dig,'--revision',rev]);need(ck['independent_transport_verified']and ck['source_kind']=='checked_ir_only'and ck['effect_mask']==64 and ck['checked_ir_sha256']==dig,'E_PIN','actual detached readonly IR')
    for i,c in enumerate(self.policy.doc['cases']):
     row=self.policy.execution['cases'][c['id']];rs=self.pair(source,wire,sha(w),dig,rev,c,row,q/f'case-{i}')
     cases.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(rs[0]['value']),'input_sha256':old.h(old.bytes_field(row['input_hex'])),'actual':rs[0],'independent_ir':rs[1]})
   self.verify_pins()
   return {'mode':'local_readonly_file_dual_checked_ir','status':'tested','program_sha':sha(s),'transport_source_sha256':sha(w),'spec_sha':self.policy.hash,'pins':self.pins,'checked':p['check'],'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':[],'not_all_inputs_proved':True,'file_execution_scope_sha256':sha(self.policy.execution),'file_gate_evidence':{'checked_ir':ck,'native_admitted':False,'formal_installation':False}}
 class Profile(FlatProfile):
  def __init__(self,policy,proof=None):self.policy=policy;self.engine=Engine(policy);self.initial_lock_provenance=proof
  def check_lock(self,s,proof,initial=False):
   need(proof['ordinary_lock']==lock,'E_LIBRARY_LOCK','exact readonly four-package allowlist');fs.validate(s,proof,initial=initial)
  def initialize(self,s):
   self.check_lock(s,self.initial_lock_provenance,True);g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE,'identity_registry':fs.initial_nodes(s),'library_lock_provenance':copy.deepcopy(self.initial_lock_provenance)}
  def verify_snapshot(self,s):
   need(s['schema']=='bind-workspace-flat-revision-v1'and s['status']=='unpublished_workspace'and s['approved_spec_sha']==self.policy.hash and s['engine_pins']==self.engine.pins and s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact independent readonly authority')
   self.check_lock(s['source'],s['relation_report']['library_lock_provenance'],s['revision']==1);fs.verify_nodes(s['source'],s['relation_report']['identity_registry']);g=s['gate'];dig=g['checked']['checked_ir_sha256']
   need(g['mode']=='local_readonly_file_dual_checked_ir'and g['status']=='tested'and g['program_sha']==sha(s['source'])and g['transport_source_sha256']==sha(fs.lower(s['source']))==g['checked']['source_sha256']and g['checked']['revision']==s['revision']and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins and g['file_execution_scope_sha256']==sha(self.policy.execution),'E_PIN','exact stored readonly source/rules/engine')
   ck=g['file_gate_evidence']['checked_ir'];need(ck['source_kind']=='checked_ir_only'and ck['independent_transport_verified']and ck['checked_ir_sha256']==dig and not g['file_gate_evidence']['native_admitted']and not g['file_gate_evidence']['formal_installation']and len(g['cases'])==len(self.policy.doc['cases']),'E_PIN','stored checked IR evidence')
   for c,z in zip(self.policy.doc['cases'],g['cases']):
    row=self.policy.execution['cases'][c['id']];rs=[z['actual'],z['independent_ir']]
    need(z['id']==c['id']and z['entry']==c['entry']and z['args_sha256']==sha(c['args'])and z['expected_sha256']==z['actual_sha256']==sha(c['expected'])and z['input_sha256']==old.h(old.bytes_field(row['input_hex']))and rs[1]['source_kind']=='checked_ir_only'and all(x['checked_ir_sha256']==dig and x['revision']==s['revision']and x['value']==c['expected']and x['effect_mask']==64 and x['independent_transport_verified']and x['steps']==rs[0]['steps']and x['readonly_input']==rs[0]['readonly_input']and x['readonly_input']['output_capability']is False and x['host_admission']['profiles']==['stdlib-readonly']and x['host_admission']['output_endpoint_configured']is False for x in rs),'E_PIN','stored readonly independent case receipt')
  def plan(self,s,req):
   b,p,r=old.Profile.plan(self,s,req);self.check_lock(b,r['library_lock_provenance']);r['editor_profile']=PROFILE;r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
 def materialize(stage):
  target=stage/'library';target.mkdir()
  import subprocess
  for rel in PATHS:
   raw=subprocess.check_output(['git','-C',str(repo),'show',COMMIT+':'+rel],timeout=30);x=strict(raw);need(sha(x)==allowed[(x['id'],x['version'])],'E_LIBRARY_LOCK','exact fixed public source changed');(target/Path(rel).name).write_bytes(raw)
  need(lib.pin(target,sorted(k[0]+'@'+k[1]for k in allowed))==lock,'E_LIBRARY_LOCK','exact original complete lock differs');return target
 def prepare(stage,source,policy_raw):
  policy=Policy(strict(policy_raw),H(policy_raw));library=materialize(stage);app,_,_=T.source_draft(source,'Local.FileTextFields','1','parse_file',lock,library,allow_operator_helpers=False);s,proof=fs.formation(app,'parse_file',lock,library);profile=Profile(policy,proof);profile.check_lock(s,proof,True);p=profile.engine.prepare(s,1)
  review={'schema':'bind-local-readonly-file-review-v1','profile':PROFILE,'draft_sha256':H(source),'rules_sha256':H(policy_raw),'source_sha256':sha(s),'exact_lock':lock,'checked':p['check'],'engine_pins':profile.engine.pins,'independent_cases':policy.doc['cases'],'destination':str(destination),'approval_granted':False,'workspace_created':False}
  return policy,profile,s,review
 locbase={'schema':'bind-local-readonly-file-locator-v1','profile':PROFILE,'core_sha256':CORE,'build_receipt_sha256':a.build_receipt_sha256,'official_installation':False,'native_admitted':False}
 if a.action in ('plan','start'):
  need(destination.parent.resolve()==destination.parent and not destination.exists()and not destination.is_relative_to(repo),'E_OUTPUT','new explicit external directory')
  review_path=Path(a.review).absolute();source=read(a.text_source);policy_raw=read(a.policy);need(canon(strict(policy_raw))==policy_raw,'E_POLICY','exact canonical independent rule file')
  stage=Path(tempfile.mkdtemp(prefix='.readonly-project-',dir=destination.parent));policy,profile,s,review=prepare(stage,source,policy_raw);raw=canon(review)
  if a.action=='plan':
   with review_path.open('xb')as f:f.write(raw)
   for rel in PATHS:(stage/'library'/Path(rel).name).unlink()
   (stage/'library').rmdir();stage.rmdir()
   print(json.dumps({'ok':True,'review_sha256':H(raw),'review':review},ensure_ascii=False));return
  need(read(review_path)==raw and H(raw)==a.review_sha256,'E_STALE','exact rederived review differs')
  db=stage/'program.sqlite';fd=os.open(db,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_CLOEXEC,0o600);os.close(fd);project=Project(db,policy,profile)
  try:accepted=project.init(s)
  finally:project.close()
  pp=pin(accepted);(stage/'pin.json').write_bytes(canon(pp));(stage/'independent-policy.json').write_bytes(policy_raw);(stage/'draft.bind').write_bytes(source);(stage/'library.lock.json').write_bytes(lr);(stage/'work').mkdir();(stage/'locator.json').write_bytes(canon({**locbase,'store_id':pp['store_id'],'approved_rules_sha256':policy.hash}));rename_new(stage,destination)
  print(json.dumps({'ok':True,'profile':PROFILE,'local_file_pin':pp,'gate_cases':len(accepted['gate']['cases']),'host_granted':False,'native_admitted':False},ensure_ascii=False));return
 if a.action=='run':need(a.grant=='stdlib-readonly','E_SCOPE','explicit readonly grant required')
 need(destination.resolve()==destination and destination.is_dir(),'E_STORE','exact established readonly directory');locator=strict(read(destination/'locator.json'));need(set(locator)==set(locbase)|{'store_id','approved_rules_sha256'}and all(locator[k]==v for k,v in locbase.items()),'E_STORE','wrong file authority')
 pb=read(destination/'independent-policy.json');policy=Policy(strict(pb),locator['approved_rules_sha256']);profile=Profile(policy);pp=None if a.action in ('head','recover-pin')else strict(read(destination/name(a.pin)));db=destination/'program.sqlite';need(db.resolve()==db and db.is_file(),'E_STORE','explicit existing real readonly authority')
 project=Project(db,policy,profile,readonly=a.action!='commit',create=False)
 try:
  def current():
   s=project.head(locator['store_id']);need(pin(s)==pp,'E_STALE','exact current readonly Pin');return s
  if a.action in ('head','recover-pin'):
   hpin=pin(project.head(locator['store_id']))
   if a.action=='head':print(json.dumps({'ok':True,'actual_current_head':hpin,'host_granted':False}));return
   nextp=destination/name(a.next_pin);fd,temp=reserve_pin(nextp)
   try:publish_pin(fd,temp,nextp,hpin)
   except OSError as e:
    print(json.dumps({'ok':False,'code':'E_PIN_PUBLICATION','error':str(e),'committed':False,'actual_current_head':pin(project.head(locator['store_id'])),'recovery':'choose another unused next Pin after head query','staged_pin':temp.name if temp.exists()else None}));raise SystemExit(2)
   current_head=pin(project.head(locator['store_id']));print(json.dumps({'ok':True,'recovered_pin':hpin,'actual_current_head':current_head,'head_matches':current_head==hpin,'host_granted':False}));return
  s=current()
  if a.action=='nodes':
   rows=[]
   for node,loc in s['relation_report']['identity_registry']['live'].items():
    fid,path=fs.direct.tn.loc(loc)
    if fid==a.definition and loc['kind']=='expr':
     x=at(fs.all_raw(s['source'])[fid],path)
     if fs.direct.up.leaf(x):rows.append({'node_id':node,'old_node_sha':sha(x),'value':x})
   out={'ok':True,'local_file_pin':pp,'nodes':rows}
  elif a.action in ('preview','commit'):
   req=strict(read(a.request))
   if a.action=='preview':out={'ok':True,'preview':project.preview(pp['store_id'],pp['revision'],pp['snapshot_sha256'],req)}
   else:
    nextp=destination/name(a.next_pin);fd,temp=reserve_pin(nextp)
    try:new=project.commit(pp['store_id'],pp['revision'],pp['snapshot_sha256'],req,preview_token=a.preview_token)
    except BaseException:discard_pin(fd,temp);raise
    newpin=pin(new)
    try:publish_pin(fd,temp,nextp,newpin)
    except OSError as e:
     # The original Store CAS already succeeded. Do not retry or lie about rollback.
     actual_head=pin(project.head(locator['store_id']))
     staged_complete=temp.exists() and temp.read_bytes()==canon(newpin)
     print(json.dumps({'ok':False,'code':'E_PIN_PUBLICATION','error':str(e),'committed':True,'committed_pin':newpin,'actual_current_head':actual_head,'next_pin_published':False if temp.exists()else None,'staged_pin':temp.name if temp.exists()else None,'staged_pin_complete':staged_complete,'recovery':'query head, then recover-pin with unused next Pin; do not retry old Pin'},ensure_ascii=False));raise SystemExit(2)
    out={'ok':True,'local_file_pin':newpin,'gate_cases':len(new['gate']['cases']),'next_pin_published':True,'publication':'atomic_no_replace_fsynced'}
  else:
   rows=[c for c in policy.doc['cases']if c['id']==a.case];need(len(rows)==1,'E_POLICY','explicit approved finite input case required');c=rows[0];row=policy.execution['cases'][a.case];inp=destination/'work'/name(a.input);raw=read(inp,1024);need(raw==old.bytes_field(row['input_hex']),'E_POLICY','live input differs from independent approved case')
   prepared=profile.engine.prepare(s['source'],s['revision']);g=profile.engine.verify(s['source'],prepared)
   with tempfile.TemporaryDirectory(prefix='readonly-live-')as td:
    q=Path(td);source=q/'source.json';source.write_bytes(canon(profile.engine.lower(s['source'])));wire=q/'checked.json';wire.write_bytes(canon(prepared['ir']));rs=profile.engine.pair(source,wire,sha(profile.engine.lower(s['source'])),prepared['check']['checked_ir_sha256'],s['revision'],c,row,q/'live')
   current();need(read(inp,1024)==raw,'E_STALE','live input changed');out={'ok':True,'local_file_pin':pp,'gate_cases':len(g['cases']),'source':rs[0],'independent_ir':rs[1],'host_granted':'stdlib-readonly','output_capability':False}
  print(json.dumps(out,ensure_ascii=False))
 finally:project.close()
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)},ensure_ascii=False));raise SystemExit(2)
