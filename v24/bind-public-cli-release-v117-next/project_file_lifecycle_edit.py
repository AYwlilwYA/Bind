"""Selected independent finite-file business/resource comparison of an
original static leaf preview. Never commit, approve, migrate or live publish."""
import copy,hashlib,json,os,pathlib,re,shutil,tempfile
from project_file_recipe import need,sha,canon,load,write
PRIOR='54dbf1053663b5b8ef749d9b3cb4fea4e5c9ec533d5de9280935fcde72d26de4'
FILE_ENTRY='d8c62ad44b26c80829e3d526c08f23df3b23addef375effb17969a5f1400c19f'
def invoke(a,root,cli,A,*,Workspace,exact_config,read_json):
 need(Workspace is not None and exact_config is not None and read_json is not None,'E_SCOPE','original current Project dispatch required')
 need(a.grant=='stdlib-stream','E_FFI_DENIED','exact explicit single-stream grant required')
 need(type(a.value_i64)is int and -(2**63)<=a.value_i64<2**63 and type(a.node_id)is str and re.fullmatch(r'N[1-9][0-9]*',a.node_id),'E_INPUT','exact i64 literal and stable NodeID required')
 def raw(p):return hashlib.sha256(p.read_bytes()).hexdigest()
 module=cli.parent/'project_file_lifecycle.py';file_entry=cli.parent/'standard_file_entry.py'
 need(module.is_file()and module.resolve()==module and raw(module)==PRIOR and file_entry.is_file()and file_entry.resolve()==file_entry and raw(file_entry)==FILE_ENTRY,'E_ENGINE','exact original file diagnostic and original private byte reader')
 import project_file_lifecycle as v
 need(pathlib.Path(v.__file__).resolve()==module,'E_ENGINE','exact original lifecycle helper loaded')
 d=a.directory.absolute();need(d.is_dir()and d.resolve()==d and not d.is_relative_to(root),'E_INPUT','ordinary local project directory required')
 workspace=d/'workspace.json';pinfile=(a.pin or d/'pin.json').absolute();dest=a.evidence.absolute()
 need(dest.parent.is_dir()and dest.parent.resolve()==dest.parent and not dest.is_relative_to(root)and not os.path.lexists(dest),'E_OUTPUT','new diagnostic directory outside installed kit required')
 core,render=v.installed(root,cli)
 fixed=[workspace,pinfile,cli,cli.parent/'PACK-MANIFEST.json',core,render,module,file_entry,pathlib.Path(__file__).resolve(),cli.parent/'standard_file_project.py',cli.parent/'standard_file_source.py']
 need(v.file_guard(fixed[-2])[1]==v.FILE_ENGINE_SHA and v.file_guard(fixed[-1])[1]==v.FILE_SOURCE_SHA,'E_ENGINE','exact original file engine')
 cfg=exact_config(workspace);pin=read_json(pinfile)
 need(cfg.get('kind')=='flat'and cfg.get('edit_profile')==v.PROFILE and cfg.get('core_sha256')==v.CORE and not cfg.get('frozen_head_sha256'),'E_SCOPE','exact current original file-locked workspace only')
 fixed.extend((cfg['policy'],cfg['core'],pathlib.Path(A.__file__).resolve(),cli.parent/'project_file_recipe.py',cli.parent/'project_quickstart.py'))
 before={str(p):v.file_guard(p)for p in fixed};db_before=v.db_guard(cfg['database'])
 def check_guards():
  need({str(p):v.file_guard(p)for p in fixed}==before and v.db_guard(cfg['database'])==db_before and exact_config(workspace)==cfg and read_json(pinfile)==pin,'E_STALE','original authority or diagnostic component changed')
 ws=Workspace(cfg,write=False,local_query_current=True)
 try:
  s=ws.read(pin,False);eng=ws.impl.engine;profile=ws.impl.profile
  import standard_file_project as f
  import standard_file_entry as old_file
  need(pathlib.Path(old_file.__file__).resolve()==file_entry,'E_ENGINE','exact original file byte reader loaded')
  from flat_profile import at
  need(type(profile)is f.Profile and type(eng)is f.Engine and eng.core_sha==v.CORE and eng.policy.hash==s['approved_spec_sha']==cfg['approved_spec_sha256'],'E_PIN','exact original accepted file project/engine/policy required')
  eng.verify_pins();scope=eng.policy.execution;g=s['gate'];need(scope['grant']==a.grant,'E_FFI_DENIED','grant differs from original approved scope')
  cs=[c for c in eng.policy.doc['cases']if c['id']==a.case];need(len(cs)==1,'E_POLICY','exact independently approved finite case required')
  case=cs[0];row=scope['cases'][case['id']];oldrows=[z for z in g['cases']if z['id']==case['id']];need(len(oldrows)==1,'E_PIN','original selected Gate evidence required');oldrow=oldrows[0]
  reg=s['relation_report']['identity_registry'];lock=s['relation_report']['library_lock_provenance'];loc=f.fs.direct.tn.resolve(reg,a.node_id);fid,path=f.fs.direct.tn.loc(loc)
  need(fid.split('::')[0]==lock['app']['id']+'@'+lock['app']['version'],'E_LIBRARY_LOCK','locked dependency cannot be changed')
  old=at(f.fs.all_raw(s['source'])[fid],path)
  need(loc['kind']=='expr'and type(old)is dict and set(old)=={'op','value'}and old['op']=='const'and type(old['value'])is int and -(2**63)<=old['value']<2**63 and old['value']!=a.value_i64,'E_EDIT','existing app-owned distinct i64 constant only')
  req={'op':'standard_replace_leaf_v1','node_id':a.node_id,'old_node_sha':sha(old),'value':{'op':'const','value':a.value_i64}}
  # Same existing Profile.plan that original Project.preview calls. It checks
  # source/registry/lock and prepares the original candidate. No candidate is
  # inserted into Store or given a ProgramPin; full Gate/CAS still mandatory.
  b,prep,pv=profile.plan(s,req);profile.require_ready(pv,pv['preview_token'])
  need(pv['program']==pin and pv['candidate_revision']==s['revision']+1 and pv['candidate_source_sha256']==sha(b)and pv['checked_receipt_sha256']==sha(prep['check'])and pv['engine_pins']==s['engine_pins']and pv['approved_spec_sha256']==eng.policy.hash and pv['identity_registry']==reg and pv['library_lock_provenance']==lock and pv['runtime_cases']=='not_run_in_preview','E_PIN','original static preview/source/lock identity differs')
  inv=copy.deepcopy(b);at(f.fs.all_raw(inv)[fid],path[:-1])[path[-1]]=copy.deepcopy(old);need(inv==s['source'],'E_DIFF','draft changed more than one original leaf')
  base=eng.prepare(s['source'],s['revision']);need(base['check']==g['checked']and base['projection']==g['projection'],'E_PIN','original fresh checked source differs')
  inp=A.approved_input_snapshot(a.input,row['input_hex']);check_guards()
  renderer=load(render,'bind_file_lifecycle_edit_offline_inspector');need(pathlib.Path(renderer.__file__).resolve()==render,'E_ENGINE','exact installed lifecycle projection')
  expected_out=None if row['output_hex']is None else bytes.fromhex(row['output_hex']);expected_h=None if expected_out is None else hashlib.sha256(expected_out).hexdigest()
  def observe(label,source,p,revision):
   w=eng.lower(source);wire=p['ir'];wsha=sha(w);irsha=sha(wire)
   need(wsha==p['transport_source_sha256']and irsha==p['check']['checked_ir_sha256']and p['check']['revision']==revision,'E_PIN','exact original prepared transport identity')
   source_bytes,wire_bytes=canon(w),canon(wire);need(len(source_bytes)+len(wire_bytes)+len(inp)*2+len(canon(case['args']))*2<=1536*1024,'E_RESOURCE','bounded private review transport')
   rows=[]
   with tempfile.TemporaryDirectory(prefix='bind-file-edit-compare-private-')as td:
    t=pathlib.Path(td);sp=t/'source.json';ip=t/'checked.json';sp.write_bytes(source_bytes);ip.write_bytes(wire_bytes)
    for mode in ('source','ir'):
     check_guards();q=t/mode;q.mkdir(mode=0o700);i=q/'input';i.write_bytes(inp);arg=q/'args.json';arg.write_bytes(canon(case['args']));out=q/'private-output'
     x,rsha=v.subprocess_receipt(core,sp if mode=='source'else ip,mode=mode,revision=revision,args=arg,inp=i,out=out,budget=row['budget'],expected=wsha if mode=='source'else irsha)
     identity=x.get('source_sha256')==wsha if mode=='source'else x.get('checked_ir_raw_sha256')==irsha
     need(identity and x.get('checked_ir_sha256')==irsha and x.get('revision')==revision and x.get('entry')==case['entry']and x.get('mode')=='interpreted'and x.get('independent_transport_verified')is True and i.read_bytes()==inp,'E_PIN','candidate actual source/IR identity or input differs')
     output=old_file.input_bytes(out) if os.path.lexists(out)else None
     match_value=x['value']==case['expected'];match_output=output==expected_out
     if label=='accepted_base':need(match_value and match_output and x['steps']==oldrow['actual']['steps']and x['atomic_output']==oldrow['actual']['atomic_output'],'E_VALIDATOR','accepted base mismatch with original independent case')
     ins=renderer.summarize(x);h=None if output is None else hashlib.sha256(output).hexdigest()
     need(bool(output is not None)==x['atomic_output']['published'],'E_VALIDATOR','actual private file/publication receipt differs')
     val=x['value'];outcome=val.get('case') if type(val)is dict else None
     need(outcome in ('Ok','Error'),'E_SCOPE','exact original typed result expected')
     # Only finite typed variant identifiers, never arbitrary values.
     reason=val.get('value',{});reasons=[]
     if outcome=='Error':
      while type(reason)is dict and set(reason)=={'case','value'}:
       name=reason['case'];need(len(reasons)<4 and type(name)is str and re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}',name),'E_SCOPE','bounded typed reason identifiers required');reasons.append(name);reason=reason['value']
     rows.append({'mode':mode,'actual_candidate_stdout_sha256':rsha,'actual_result_sha256':sha(val),'actual_result_case':outcome,'actual_error_cases':reasons,'actual_private_output_sha256':h,'value_match_original':match_value,'output_match_original':match_output,'actual_steps':x['steps'],'actual_host_receipt':x['atomic_output'],'actual_owned_runtime_observation':'captured_here_from_pinned_candidate_process','inspection':ins})
   cmp=lambda r:{k:v for k,v in r.items()if k not in ('mode','actual_candidate_stdout_sha256')}
   need(cmp(rows[0])==cmp(rows[1]),'E_VALIDATOR','actual source/independent IR comparison differs')
   return {'kind':label,'caller_revision_label':revision,'accepted_program_pin':pin if label=='accepted_base'else None,'checked_ir_sha256':irsha,'source_sha256':sha(source),'original_selected_case_status':'MATCH'if rows[0]['value_match_original']and rows[0]['output_match_original']else'CONFLICT','actual_modes':rows}
  accepted=observe('accepted_base',s['source'],base,s['revision']);draft=observe('unaccepted_static_preview',b,prep,s['revision']+1)
  check_guards();need(ws.read(pin,False)==s,'E_STALE','accepted current snapshot changed during comparison');eng.verify_pins();check_guards()
  report={'ok':True,'schema':'bind.project-file-edit-lifecycle-comparison-v1','program':pin,'original_approved_spec_sha256':eng.policy.hash,'selected_case':case['id'],'expected_result_sha256':sha(case['expected']),'expected_output_sha256':expected_h,'explicit_grant':a.grant,'approved_input_snapshot_sha256':hashlib.sha256(inp).hexdigest(),'candidate_interpreter_sha256':v.CANDIDATE_SHA,'original_static_preview':{'request':req,'definition_id':fid,'candidate_source_sha256':pv['candidate_source_sha256'],'candidate_revision_label':pv['candidate_revision'],'static_preview_sha256':sha(pv),'stable_registry_sha256':sha(reg),'original_lock_sha256':sha(lock),'inverse_source_exact':True,'all_other_graph_facts_unchanged':True,'status':'checked_candidate_execution_pending','commit_token_not_granted':True},'accepted_base':accepted,'draft':draft,'original_full_gate_reexecuted':False,'all_other_cases_not_revalidated':[c['id']for c in eng.policy.doc['cases']if c['id']!=case['id']],'candidate_authority_created':False,'candidate_accepted':False,'live_business_output_published':False,'private_outputs_compared_and_removed':True,'scope':'only selected original independent case; actual local candidate runtime; no all-input equivalence, approval, Gate/CAS or Store commit; offline evidence unverified'}
  from project_quickstart import exclusive_publish
  stage=pathlib.Path(tempfile.mkdtemp(prefix='.bind-file-edit-diagnostic-',dir=dest.parent));published=False
  try:
   need(len(canon(report))<=512*1024,'E_RESOURCE','bounded diagnostic comparison')
   write(stage/'report.json',report)
   for vset in (accepted,draft):
    for r in vset['actual_modes']:
     dot=renderer.to_dot(r['inspection']).replace('UNVERIFIED SUPPLIED RECEIPT | reported events only','Actual pinned local diagnostic process | offline reload unverified')
     need(len(dot.encode())<=256*1024,'E_RESOURCE','bounded diagnostic timeline')
     (stage/(vset['kind']+'-'+r['mode']+'.dot')).write_text(dot,encoding='utf-8')
   check_guards();need(not os.path.lexists(dest),'E_OUTPUT','new destination required')
   exclusive_publish(stage,dest);published=True
  finally:
   if not published and stage.exists():shutil.rmtree(stage)
  return {'ok':True,'schema':report['schema'],'program':pin,'selected_case':case['id'],'draft_selected_case_status':draft['original_selected_case_status'],'base_resource_counts':accepted['actual_modes'][0]['actual_host_receipt'],'draft_resource_counts':draft['actual_modes'][0]['actual_host_receipt'],'base_successful_closes':accepted['actual_modes'][0]['inspection']['reported_successful_close_count'],'draft_successful_closes':draft['actual_modes'][0]['inspection']['reported_successful_close_count'],'report_sha256':sha(report),'candidate_accepted':False,'live_business_output_published':False,'original_full_gate_reexecuted':False}
 finally:ws.close()
