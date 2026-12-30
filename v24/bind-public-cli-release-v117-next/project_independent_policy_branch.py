"""Explicit new graph authority after independent rule review. Never rewrites old policy."""
import copy,hashlib,os,pathlib,stat
from project_policy_transition_review import capture,parse,canon,sha,db_identity,comparison,need
HELPER_SHA='8801618e55538f04e5d2371703f9f4d06e5114f83c4bc14142e973897858a24f'
REVIEW_SHA='73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
PROFILE='standard-0.1-workbench-direct-graph-move'

def module_pin(module,digest,where):
 p=pathlib.Path(module.__file__).resolve()
 need(p==where and p.is_file()and hashlib.sha256(p.read_bytes()).hexdigest()==digest,'E_ENGINE','exact branch dependency differs')

def invoke(a,result,*,Workspace,exact_config,read_json,publish_files):
 root=pathlib.Path(result['root']).resolve();here=pathlib.Path(result['current_cli']).resolve().parent
 import project_policy_transition_review as review
 core=root/'bind-v37-flow-fix/bind-core-flow-fix'
 need(core.resolve()==core and core.is_file()and hashlib.sha256(core.read_bytes()).hexdigest()==CORE_SHA and stat.S_IMODE(core.stat().st_mode)==0o755,'E_ENGINE','exact selected standard core required')
 w=a.previous_workspace.absolute();pf=a.previous_pin.absolute();pp=a.policy.absolute();af=a.draft.absolute();out=a.directory.absolute()
 need(out.resolve()==out and out.parent.is_dir() and not os.path.lexists(out) and not out.is_relative_to(root),'E_OUTPUT','explicit new distinct branch directory outside kit required')
 cfg=exact_config(w)
 need(cfg.get('kind')=='flat'and cfg.get('edit_profile')==PROFILE and cfg.get('core_sha256')==CORE_SHA and not cfg.get('frozen_head_sha256'),'E_SCOPE','exact original graph-move authority only')
 oldp=cfg['policy'];paths=[w,pf,pp,af,oldp]
 need(len(set(paths))==5 and not os.path.samefile(pp,oldp),'E_POLICY','independent separately supplied new rules required')
 original={p:capture(p)for p in paths};dbbefore=db_identity(cfg['database'])
 program=parse(original[pf][0]);artifact=parse(original[af][0]);doc=parse(original[pp][0]);old_doc=parse(original[oldp][0])
 need(hashlib.sha256(original[af][0]).hexdigest()==a.draft_sha256,'E_PIN','reviewed detached draft raw digest differs')
 need(sha(doc)==a.approved_spec_sha256 and sha(doc)!=sha(old_doc) and hashlib.sha256(original[pp][0]).hexdigest()==a.policy_raw_sha256,'E_POLICY','explicit new independent approval canonical and raw digest required')
 need(set(doc)==set(old_doc)==review.FIELDS and doc.get('schema')==old_doc.get('schema')=='bind-approved-flat-workspace-v1' and doc.get('ordinary_rule_pins') is None and old_doc.get('ordinary_rule_pins') is None and type(doc.get('revision')) is int and doc['revision']>old_doc['revision'],'E_SCOPE','plain finite independently specified new rule document only')
 rows,counts=comparison(old_doc,doc); need(sha(rows)==a.expected_transition_sha256,'E_STALE','explicit reviewed exact policy comparison differs')
 old=Workspace(cfg,write=False,local_query_current=True)
 try:
  from flat_profile import FlatPolicy,Project,new_project,pin
  import standard_graph_move as graph
  import standard_direct_large as base
  import standard_typed_structural_batch_draft as draft
  module_pin(draft,HELPER_SHA,here/'standard_typed_structural_batch_draft.py')
  module_pin(review,REVIEW_SHA,here/'project_policy_transition_review.py')
  policy=FlatPolicy(doc,a.approved_spec_sha256);policy.verify()
  conn=old.impl.db;version=conn.execute('PRAGMA data_version').fetchone()[0];s=old.read(program,False);e=old.impl.engine;e.verify_pins()
  need(s['revision']==1 and s['parent'] is None and old.impl.db.execute('SELECT count(*) FROM history').fetchone()[0]==0 and type(old.impl.profile)is graph.Profile and type(e)is graph.Engine and e.policy.hash==sha(old_doc),'E_SCOPE','initial exact original graph-move authority only; historical branch replay not admitted')
  need(not s['source'].get('constraints') and not s['source'].get('role_scope') and all(not v.get('items')for k,v in s['relation_report'].items()if isinstance(v,dict)and k!='identity_registry'and 'items'in v),'E_SCOPE','pure initial source without prior edit/event history required')
  def guard():
   need(old.read(program,False)==s and conn.execute('PRAGMA data_version').fetchone()[0]==version and db_identity(cfg['database'])==dbbefore and all(capture(p)==v for p,v in original.items()) and exact_config(w)==cfg,'E_STALE','original authority or independently reviewed inputs changed')
   e.verify_pins()
  # Recompute exact original planners + independent checked IR from old Pin.
  # Neither artifact source nor candidate registry supplied by caller is trusted.
  expected=draft.draft(old,program,artifact['request'])
  need(canon(expected)==canon(artifact) and expected['schema']==draft.ARTIFACT,'E_PIN','detached artifact/source/registry/receipt differs from exact authenticated replay')
  source=expected['source'];reg=expected['identity_registry'];r=expected['receipt'];oldreg=s['relation_report']['identity_registry']
  need(set(oldreg['live'])<=set(reg['live']) and reg['retired']==oldreg['retired'] and r['change']['exact_complete_inverse_source'] and r['change']['all_original_call_targets_and_ordered_edges_preserved'],'E_PIN','exact retained graph identity and inverse required')
  wire,ports,_=base.wire_from_direct(source);orig,defs=base.up.views(wire);base.up.verify_nodes(wire,orig,defs,reg)
  profile=graph.Profile(policy,core,CORE_SHA);need(profile.engine.pins==s['engine_pins']==r['engine_pins'],'E_ENGINE','same exact original engine, no migration')
  origin={'schema':'bind-standard-independent-policy-branch-origin-v1','from_program':copy.deepcopy(program),'from_registry_sha256':sha(oldreg),'old_independent_policy_sha256':sha(old_doc),'new_independent_policy_sha256':policy.hash,'new_policy_raw_sha256':a.policy_raw_sha256,'comparison_sha256':a.expected_transition_sha256,'review_counts':counts,'detached_raw_sha256':a.draft_sha256,'request_sha256':r['request_sha256'],'candidate_source_sha256':sha(source),'candidate_registry_sha256':sha(reg),'checked_ir_sha256':r['checked_ir_sha256'],'engine_pins_sha256':sha(profile.engine.pins),'identity_scope':'verified_numeric_ids_in_distinct_store_namespace','history_scope':'original history remains; new independent revision1 has no parent','approval_scope':'explicit separate new independent policy digest and original full Gate'}
  initialize_original=profile.initialize
  def initialize(candidate):
   need(canon(candidate)==canon(source),'E_PIN','new branch source differed')
   gate,report=initialize_original(candidate)
   need(gate['status']=='tested' and gate['program_sha']==sha(source) and gate['spec_sha']==policy.hash and gate['checked']['revision']==1 and gate['checked']['checked_ir_sha256']==r['checked_ir_sha256'] and gate['pins']==e.pins and len(gate['cases'])==len(doc['cases']),'E_PIN','actual original full new Gate or checked IR differs')
   guard();base.up.verify_nodes(wire,orig,defs,reg)
   return gate,{**report,'identity_registry':copy.deepcopy(reg),'fork_origin':copy.deepcopy(origin)}
  guard()
  # New path is exclusively created by this invocation. If Gate fails no
  # accepted workspace config/Pin is published; failed directory remains private.
  out.mkdir(mode=0o700,exist_ok=False);db=out/'program.sqlite';dst_policy=out/'policy.json';ws=out/'workspace.json';npf=out/'pin.json'
  profile.initialize=initialize
  try:new=new_project(db,policy,profile,source)
  finally:profile.initialize=initialize_original
  np=pin(new)
  need(np['store_id']!=program['store_id'] and np['revision']==1 and new['parent'] is None and new['relation_report']['identity_registry']==reg and new['relation_report']['fork_origin']==origin,'E_PIN','new independent identity/registry/lineage differs')
  fresh=Project(db,policy,profile,readonly=True,create=False)
  try:
   actual=fresh.head(np['store_id']);row=fresh.db.execute('SELECT digest,data FROM approved WHERE single=1').fetchone()
   need(canon(actual)==canon(new)and row==(policy.hash,canon(doc))and fresh.db.execute('SELECT count(*) FROM history').fetchone()[0]==0,'E_PIN','fresh original verified independent new Store differs')
  finally:fresh.close()
  guard()
  config={'schema':'bind-public-workspace-v1','kind':'flat','database':str(db),'store_id':np['store_id'],'writable':True,'policy':str(dst_policy),'approved_spec_sha256':policy.hash,'core':str(core),'core_sha256':CORE_SHA,'edit_profile':PROFILE}
  publish_files([(dst_policy,original[pp][0]),(ws,canon(config)+b'\n'),(npf,canon(np)+b'\n')])
  return {'ok':True,'status':'initialized_separate_independent_policy_branch','program':np,'fork_origin':origin,'new_approved_gate_case_count':len(new['gate']['cases']),'gate_sha256':sha(new['gate']),'identity_registry_counts':{'live':len(reg['live']),'retired':len(reg['retired'])},'old_store_read_only':True,'same_store_transition':False,'old_approval_transferred':False,'new_parent':None,'workspace_config':str(ws)},0
 finally:old.close()
