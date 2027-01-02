"""Read-only independent call-flow comparison on a genuine current local locked Project.
No formal fixed-core wrapper, GoalStore approval, migration or host grant. Optional detached adjacent proposal via exact original guarded planner.
"""
from pathlib import Path
import importlib,sys,os
from experiments.object_view import need,sha,canon
# Exact original lower-level observer, reference catalogue, lifecycle and
# imports of those components. No new evaluator or source-to-IR algorithm.
PINS={
 'approved_symbolic_coverage.py':'d0e3a16beeadbe1ea840cb30307bd428f049ee01a0f769a96356274c8b232a30',
 'branch_witness.py':'0161d9b83e5cbbc4de04e126e2a56ac4234d3827c715944e65f6b971e21ab4dd',
 'call_flow_evidence.py':'14733febac403e748ebbed71499412bc2f2366e786f5fd74b2d40d319c150abf',
 'composed_role_profile.py':'b2a14ae15eaca126976d65270cf8c1b687cf0f83075db08fba07cbed28ac4ee1',
 'goal_leaf_profile.py':'54cdc51fe7298b7c6d03a4934b6d892e2535e802809c74271839cb6184ae6e08',
 'library_lock.py':'79dcd6a149814b855eb46c9e5e814bd1f61d165296469449f70014a28274459b',
 'role_workbench_profile.py':'2e8d856efa3629e8bffa6a7fc68651320766f648a357f9e017a8ff940c0eea50',
 'shared_role_lifecycle.py':'cd05e9abb8970b5590a3a755a9cf4c72959a43d0a37939c9ef550c5cebd9a18a',
 'source_core_build.py':'79d783401d9fefd4dca8d6dda2c3e823edb119bc0b2e598a0365ccd82d7cbfa6',
 'source_local_locked.py':'874e319637bd6705273df9684c06b203b9d0adf434728cf45327c0ac4cd4c9f8',
 'standard_bundle_nodes.py':'64d4dac83c8a11438666f7174a74e1655f1946e088c3319b3ccf0e2e06dde9f9',
 'standard_direct_context_observer.py':'c23834c23dfb2f6660315957b0b192a490d293aec2eb134761011976188584b5',
 'standard_direct_large.py':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08',
 'standard_goal_workflow.py':'07c365c179799afc969834e2c8f370245214ba9f5afd5cbd7f4cb8fd95cfb087',
 'standard_large_project.py':'8313dd3fe0b03535e23ed60cfecf8d9e7e023bb624f6d8be8a1fe4fd667644ae',
 'standard_locked_call_flow_reference.py':'816d2cc5578310aa5ee81d4ea0e105283b9072fbd0407805f497180a0a7bab1e',
 'standard_locked_import.py':'c19bc2ba0e3bb6c943b57aece4a1692dc287c3545c491e390d4c88f6453cb213',
 'standard_locked_project.py':'bfb2f9a0907f3fa77e043e1e068c33dfefd40c3952e6e456a039df54d394c14d',
 'standard_locked_typed_goal_review.py':'02fd15bcc091e115b2888bdc410bcffa4d2cbd1a515744998b25ef801fe03213',
 'standard_locked_workflow_goal_review.py':'c6590afa6c7583a3def512d275bfb0678347e1573c32109731365a76d8e42e12',
 'standard_ordinary_goal_scope.py':'7bd3fd6a95f71eeef5f737cf5a98b46693ccbe29b32962a9e2d245c07f2bac97',
 'standard_pure_transport.py':'8e8d5f959965af26a1fe03d1a9872adaacb769e13717694b40ff5c9093904e86',
 'standard_semantic_nodes.py':'4fb2c2ad4e7f5f5d18c95469705245e2a4f24524fd0f3b2fb4e96d2c5098e4c8',
 'standard_structured_root_goal_repair.py':'5a6adc4d821e2b0dea56c053801288ce782dd5abf05eab1facd6c4268af3fd45',
 'typed_bundle_node_profile.py':'8de28cebade8c805ca6f050ab1b527b96a6248c7c82133c9da6ada846ade1714',
 'typed_bundle_profile.py':'3214767dae7849b7681659bda7ac974a562a55f523d66a630f51f50c33beaf94',
 'typed_case_witness.py':'56add74964003554977a33a7961b039a8aa8366c7ba2aa25656f25fcf0ae4d88',
 'typed_control_witness.py':'13ead50a33a2c0d8e170f4381e0491d3bc0f6d5ede613853efe13a3c3c2817f0',
 'typed_goal_alignment.py':'1c39da80d18a2b97ac2d8f2a697e740cc45ad3cfd69d43045dc030874434ae50',
 'typed_goal_diagram.py':'4e97b524ba0d4dd0c95a980e83105bc1cab6ddd1a73537b50d70ec339388846b',
 'typed_goal_profile.py':'66a6f386066e0cb313325bffaee5bbae642d5ef73735218bba3ab1e501b80853',
 'typed_match_evidence.py':'efe46f33bb1e429c1f21d1aff7bcbf5ab34215695b874b8d3b9cabd3765ad286',
 'typed_match_observer.py':'b9b09a4bdc2a0a1213ebadd7417b2d57440a8c482fd8d0c2e55d4af52c4d9be6',
 'typed_node_goal_repair.py':'54736f975b5a6b1bddf3dda88bf47f57d8c20907296979c90cfad543a9464c37',
 'typed_node_profile.py':'3236523acac5eb729739e24f84de1733ef043185e14b6b08adf470c49b223944',
 'typed_pattern_workbench.py':'edb446af477ed6b6b2fdb5a0f73fbc741ff4c35bf15f9e704db5305151e8287c',
 'typed_port_profile.py':'7b3aa4c71125b225d577a47a5f9c58fa9881561deca42df910bdc56e8d84dd1c',
 'typed_signature.py':'e0b0b1c38925369d9109f3b95df3dcbaff0c7fb5c52d8f1c06f57ddf20134904',
 'typed_signature_delete.py':'4de57869fed9e76e0e35a2168688f327df0960f0694311fb25e6e710aa6d51f9',
 'typed_symbolic_witness.py':'cbd8504484c86051b20a6540a0172f66377fc75591ae3f307d8a6d6e524915f3',
}
def load(here,captured,digest):
 need(all(p in captured and digest(captured[p][0])==h for n,h in PINS.items()for p in (here/n,)),'E_ENGINE','exact captured original local flow component closure')
 names=('standard_locked_call_flow_reference','standard_locked_workflow_goal_review','standard_goal_workflow','typed_node_goal_repair','standard_locked_import','standard_direct_large','source_local_locked','standard_direct_context_observer')
 ms={n:importlib.import_module(n)for n in names}
 for n,h in PINS.items():
  p=here/n;m=sys.modules.get(n[:-3])
  need(m is not None and Path(m.__file__).absolute()==p and p.resolve()==p and digest(p.read_bytes())==h,'E_ENGINE','exact imported local flow component '+n)
 ref=ms[names[0]];w=ms[names[1]];prior=ms[names[3]];obs=ms[names[7]]
 need(ref.prior is prior and ms[names[2]].prior is prior and w.prior is prior,'E_ENGINE','exact original low-level scope and lifecycle')
 return ref,w.lifecycle,ms[names[4]],ms[names[5]],ms[names[6]],obs
def authority(profile,snap,selected,locks,direct,local,obs):
 e=profile.engine;g=snap['gate'];src=snap['source'];r=snap['relation_report'];proof=r.get('library_lock_provenance')
 need(type(profile)is local.LocalProfile and type(e)is local.LocalEngine and r.get('editor_profile')==direct.PROFILE and type(proof)is dict,'E_SCOPE','exact current ordinary local locked Profile only')
 e.verify_pins();profile.verify_snapshot(snap);locks.validate(src,proof,direct,initial=snap['revision']==1)
 need(not src['types']and not src['role_scope']and getattr(profile.policy,'execution',None)is None and g['pins']==e.pins==snap['engine_pins'] and g['program_sha']==sha(src)==selected['source_sha256']and g['spec_sha']==snap['approved_spec_sha']==profile.policy.hash and obs.raw(e.core)==e.core_sha==e.pins['core_sha256'],'E_PIN','exact local checked scope, original lock, current Gate, policy and attested Core')
 return {'app':proof['app'],'locked_dependencies':proof['locked_dependencies'],'original_lock_provenance_sha256':sha(proof),'approved_policy_sha256':g['spec_sha']}
def prepare(profile,snap,out,obs,watch):
 # Same original lower/check/translate/check-ir receipt checks used by
 # local branch exploration; here exact locked schema5, not scalar schema1.
 e=profile.engine;g=snap['gate'];rev=snap['revision'];src=snap['source'];core=e.core
 wire=e.lower(src);s=sha(wire);h=g['checked']['checked_ir_sha256']
 need(len(canon(wire))<=8*1024*1024 and s==g['transport_source_sha256'],'E_PIN','exact bounded original local Gate transport')
 out.mkdir(mode=0o700);sp=obs.save(out/'transport.json',wire)
 def run(name,argv):watch();z=obs.command(out,name,argv);watch();e.verify_pins();return z
 base=[sp,'--expect-source-sha',s,'--revision',rev]
 ck=run('source-check',[core,'check',*base]);tr=run('source-translate',[core,'translate',*base])
 need(ck==g['checked']and tr is not None and sha(tr)==g['projection']['actual_translate_receipt_sha256']and tr['checked_ir_sha256']==h and tr['source_sha256']==s and tr['resolved_graph_sha256']==ck['resolved_graph_sha256']and tr['entry']==ck['entry']and ck['effect_mask']==0 and not ck['may_pause']and not ck['requires_atomic'] and ck['independent_transport_verified'] is True,'E_PIN','exact original local pure fresh check/translate receipt differs')
 ir=tr['ir'];need(sha(ir)==h and len(canon(ir))<=16*1024*1024 and ir['schema']==5,'E_SCOPE','bounded original local checked schema5 only')
 ip=obs.save(out/'checked-ir.json',ir)
 ic=run('independent-check-ir',[core,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev])
 need(ic is not None and ic['source_kind']=='checked_ir_only'and ic['checked_ir_raw_sha256']==ic['checked_ir_sha256']==ic['input_raw_sha256']==h and ic['source_sha256']is None and ic['entry']==ck['entry']and ic['revision']==rev and ic['ports']==ck['ports']and ic['returns']==ck['returns']and ic['exits']==ck['exits']and ic['independent_transport_verified'] is True and ic['effect_mask']==0 and not ic['may_pause']and not ic['requires_atomic'],'E_PIN','exact independent local checked IR receipt differs')
 return {'ir':ir,'sp':sp,'ip':ip,'s':s,'h':h,'core':core,'rev':rev,'root':ck['entry']}
def checked_run_pair(ref,r,gate,out,obs):
 # Original call-flow observer validates full actual lifecycle. Also bind
 # complete normal result to exact stored independent Gate source receipt,
 # local no-host execution and source/IR receipt identity.
 if r.get('actual_source_ir_agreement')is not True:return
 x,y=(ref.read(out/(k+'.stdout'))for k in ('source','ir'))
 need(canon({k:v for k,v in x.items()if k!='trace'})==canon(gate['actual']),'E_EVIDENCE','actual source receipt differs from original current Gate')
 diff={'admission_profile','checked_ir_raw_sha256','input_raw_sha256','input_schema','resolved_graph_sha256','source_kind','source_schema','source_sha256','trace'}
 need(canon({k:v for k,v in x.items()if k not in diff})==canon({k:v for k,v in y.items()if k not in diff})and all(v['effect_mask']==0 and v['may_pause']is False and v['requires_atomic']is False and v['independent_transport_verified']is True and v['host_admission']==obs.HOST for v in (x,y)),'E_EVIDENCE','exact local pure actual source/independent IR normal outcome mismatch')
 need(all(not (out/(k+'.stderr')).read_bytes()for k in ('source','ir')),'E_EVIDENCE','actual runtime diagnostic stream not empty')
def observe(a,profile,snap,pin,req,raw_request_sha,out,parent_id,modules,watch0,repair_adapter=None,repair_modules=None,replay_context=None):
 ref,life,locks,direct,local,obs=modules
 need(type(a.budget)is int and 1<=a.budget<=5000000 and type(a.trace_limit)is int and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded original synchronous flow execution and trace')
 need(req is None or type(req)is dict and set(req)=={'schema','cases'},'E_INPUT','explicit independent occurrence/order reference only; no repair, approval or inferred target')
 auth=authority(profile,snap,pin,locks,direct,local,obs);watch0()
 need(ref.output_identity(out.parent)==parent_id and not os.path.lexists(out),'E_OUTPUT','new exact local flow evidence directory')
 out_id=ref.new_output(out)
 def watch():
  watch0();profile.engine.verify_pins();need(ref.output_identity(out)==out_id and ref.output_identity(out.parent)==parent_id,'E_STALE','private local flow evidence path changed')
 t=prepare(profile,snap,out/'checked',obs,watch);watch()
 g=snap['gate'];policy={}
 for x,y in zip(profile.policy.doc['cases'],g['cases']):
  need(x['id']==y['id'] and x['entry']==y['entry'] and y['args_sha256']==sha(x['args'])and y['actual_sha256']==y['expected_sha256']==sha(x['expected']),'E_PIN','exact original local independent Gate cases')
  policy[x['id']]=(x,y)
 need(len(policy)==len(g['cases'])==len(profile.policy.doc['cases']),'E_PIN','complete original local Gate catalogue')
 rows,pcs,by=ref.catalog(snap,t['ir'],auth);watch()
 static={'program':pin,'checked_ir_sha256':t['h'],'app':auth['app'],'locked_dependencies':auth['locked_dependencies'],'original_lock_provenance_sha256':auth['original_lock_provenance_sha256'],'anchors':list(rows.values()),'scope':'static checked local app call origins and locked boundary only; not actual execution'}
 obs.save(out/'catalog.json',static)
 request={'schema':ref.SCHEMA,'cases':[]}if req is None else req
 cases=ref.validate_reference(request,rows,policy,t['root']);actual=[]
 for i,(cid,oc,re) in enumerate(cases):
  x,y=policy[cid];p=out/('case-%02d'%i)
  r=ref.observe(t,x,y,oc,re,pcs,by,auth,p,a,life,watch)
  checked_run_pair(ref,r,y,p,obs);r['case_id']=cid;obs.save(p/'observation.json',r);actual.append(r);watch()
 if replay_context is not None:replay_context.update(t=t,cases=cases,actual=actual,policy=policy,rows=rows,by=by,auth=auth)
 states=[r['status']for r in actual];status='STATIC_CATALOG_ONLY'if not actual else'UNKNOWN'if'UNKNOWN'in states else'CONFLICT'if'CONFLICT'in states else'MATCH'
 need(authority(profile,snap,pin,locks,direct,local,obs)==auth,'E_STALE','original exact local lock scope changed');watch()
 result={'ok':True,'schema':'bind.source-local-call-flow-reference-report-v1','program':pin,'status':status,'catalog':static,'independent_reference_sha256':raw_request_sha,'independent_reference_authority':'NOT_SUPPLIED'if req is None else'SEPARATE_EXPLICIT_NOT_APPROVED','actual_cases':actual,'execution_performed':bool(actual),'approval_granted':False,'database_write':False,'publication':'NOT_PUBLISHED','source_local_read_only':True,'local_core_sha256':profile.engine.core_sha,'local_build_attestation_sha256':profile.engine.pins['local_source_attestation'],'official_equivalence_claimed':False,'host_granted':False,'native_admitted':False,'all_inputs_proved':False}
 if repair_adapter is not None:
  need(req is not None and a.propose_order and repair_modules is not None,'E_INPUT','explicit independent flow reference required for proposal')
  result['order_repair']=repair_adapter.propose(modules,repair_modules,a,profile,snap,pin,t,cases,actual,policy,rows,by,auth,out/'order-repair',watch,prepare,checked_run_pair)
  watch()
 need(len(canon(result))<=12*1024*1024 if repair_adapter is not None else len(canon(result))<=4*1024*1024,'E_RESOURCE','bounded local flow report');obs.save(out/'call-flow-reference.json',result);watch()
 return result
