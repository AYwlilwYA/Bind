"""One read-only current-Pin diagnostic entry for existing exact proof tools.
Catalogues existing policy cases and explicitly selected independent GoalStore
references, never creates approval or interprets a trace itself.
"""
from pathlib import Path
from types import SimpleNamespace
import json
from experiments.object_view import Error,need,sha,canon
from standard_goal_workflow import raw,save,prior
import standard_local_closed_revision_flow as rev
import standard_local_closed_catalog_coverage as closed
import standard_locked_catalog_classification as locked
import standard_locked_typed_goal_review as typed
import standard_local_closed_capture_repair as repair
import standard_multi_data_root_flow as multi_data
PINS={'multi_data':'643130507e36b8dba9d30db01cd776e28c24f9eedb415a1c664b97c3c2efd10a','repair':'baf15794f883cd43a2c07a0c5c8bf9c583f85f79bf27d37336890c182affe1a9','closed':'a22aa4a5e107a00f3f440a8bd89c668c46ae699b0063c5fdd54c770482d52270','rev':'c98ddc90352ac7c08089313e61fa06ec0933398b6af08b6f93bf4514c4f584e4','locked':'1d675f38b2a25b66834858e39fcaaf3ac1322802af05158f5439e5d6820dc485','typed':'02fd15bcc091e115b2888bdc410bcffa4d2cbd1a515744998b25ef801fe03213'}
def register(subs):
 p=subs.add_parser('standard-goal-diagnose',help='read-only current project goal/case catalogue and exact supported bounded coverage diagnose; no approval or mutation')
 p.add_argument('action',choices=('catalog','analyze','repair'))
 for k in ('workspace','pin'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--independent-goal-catalog',type=Path,help='explicit existing owner goal references/catalogue (not inferred from program)')
 p.add_argument('--repair-request',type=Path,help='explicit existing erroneous signature or concrete-data same-type leaf draft and finite allowed family, no approval inferred')
 p.add_argument('--goal-binding',type=Path,help='ordinary exact GraphMove existing approved wizard target and origin receipt')
 p.add_argument('--branch-domain',type=Path,help='explicit existing finite domain; print next command unless --execute-coverage is explicitly selected')
 p.add_argument('--execute-coverage',action='store_true',help='ordinary analyze only: explicitly execute original finite coverage; no repair or approval')
 p.add_argument('--coverage-searches',type=int,help='explicit opt-in coverage search limit 0 or 1; default 0')
 p.add_argument('--seed');p.add_argument('--case',action='append',default=[])
 p.add_argument('--offset',type=int,default=0);p.add_argument('--limit',type=int,default=8)
 p.add_argument('--output',type=Path);p.add_argument('--trace-limit',type=int,default=16384)
 p.add_argument('--max-witnesses',type=int,default=4)

def state_page(rows,a):
 need(0<=a.offset<=len(rows)and 1<=a.limit<=16,'E_INPUT','bounded valid catalogue page')
 page=rows[a.offset:a.offset+a.limit];end=a.offset+len(page)
 return {'total':len(rows),'offset':a.offset,'next_offset':end if end<len(rows) else None,'items':page}
def goal_catalog(a,pcs,cli):
 path=a.independent_goal_catalog
 if path is None:return None,None,set(),[]
 need(path.is_file()and path.stat().st_size<=128*1024,'E_INPUT','explicit bounded existing goal catalogue')
 digest=raw(path);g=json.loads(path.read_bytes())
 need(type(g)is dict and set(g)=={'schema','owner_definition','seed_case_id','catalog_case_ids','independent_final_goals'}and g['schema']==locked.SCHEMA,'E_INPUT','existing explicit locked classifier independent goal reference catalogue')
 gs=g['independent_final_goals'];need(type(gs)is list and 1<=len(gs)<=16,'E_INPUT','bounded explicit independent goal references')
 # The original GoalStore view verifies actual current approved revision,
 # expected content digest and every input. File digest here only detects
 # change during this session, not owner authorization.
 views,pins=typed.previous.goal_views(cli,gs)
 by={(c['entry'],sha(c['args'])):i for i,c in pcs.items()}
 need(len(by)==len(pcs),'E_SCOPE','ambiguous duplicate original root/input identity')
 covered={by[(views[z['id']]['root_def_id'],sha(z['args']))]for z in gs if (views[z['id']]['root_def_id'],sha(z['args']))in by}
 ids=g['catalog_case_ids'];need(type(ids)is list and 1<=len(ids)<=8 and all(type(x)is str for x in ids)and len(set(ids))==len(ids) and all(i in covered for i in ids)and g['seed_case_id']in ids,'E_SCOPE','declared catalogue must use actual original policy inputs with explicit independent goal references')
 need(raw(path)==digest,'E_STALE','explicit goal catalogue changed')
 return g,digest,covered,pins

def invoke(a,Workspace,exact_config,read_json,cli):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('closed',closed),('rev',rev),('locked',locked),('typed',typed),('repair',repair),('multi_data',multi_data)]),'E_ENGINE','exact existing diagnostic tools')
 need(1<=a.trace_limit<=16384 and 1<=a.max_witnesses<=4,'E_RESOURCE','bounded diagnostic settings')
 need((a.action in ('analyze','repair'))==(a.output is not None),'E_OUTPUT','analyze/repair needs explicit new local output')
 need((a.repair_request is None or a.action=='repair') and (a.action!='repair' or not a.case and a.seed is None and a.independent_goal_catalog is None),'E_INPUT','repair uses only one explicit original draft/candidate request, not a second catalogue')
 # Original exact_config uses bounded regular nonblocking read. Probe scope before
 # any legacy raw workspace/pin hash; ordinary facade captures canonical locals.
 cfg_probe=exact_config(a.workspace)
 # Old direct callers may use a pre-existing SimpleNamespace without these two optional fields.
 if not hasattr(a,'goal_binding'):a.goal_binding=None
 if not hasattr(a,'branch_domain'):a.branch_domain=None
 if not hasattr(a,'execute_coverage'):a.execute_coverage=False
 if not hasattr(a,'coverage_searches'):a.coverage_searches=None
 if cfg_probe.get('edit_profile')=='standard-0.1-workbench-direct-graph-move':
  import standard_ordinary_goal_diagnose as ordinary
  need(raw(ordinary.__file__)=='bd8df93decd81f214a9c97bcd71e716e7f09d8c81739ef9011ea68d4a82b559e','E_ENGINE','exact ordinary diagnostic facade')
  return ordinary.invoke(a,Workspace,exact_config,read_json,cli,state_page)
 need(a.goal_binding is None and a.branch_domain is None and not a.execute_coverage and a.coverage_searches is None,'E_INPUT','ordinary target binding/domain/coverage cannot be mixed with other diagnostic scopes')
 cfg_hash=raw(a.workspace);pin_hash=raw(a.pin);repair_hash=None;repair_doc=None
 cfg=exact_config(a.workspace);need(cfg==cfg_probe,'E_STALE','workspace scope changed during diagnostic dispatch')
 pin=read_json(a.pin);ws=Workspace(cfg,write=False);gp=None;gh=None;gpin=[];selected=None;route=None;owner=None;root_view=None
 try:
  s=ws.read(pin);g=s['gate'];pcs={c['id']:c for c in ws.impl.policy.doc['cases']};need(len(pcs)==len(g['cases'])and len(pcs)==len(ws.impl.policy.doc['cases']),'E_PIN','exact original policy case catalogue')
  base={'ok':True,'schema':'bind.standard-goal-diagnose-v1','program':pin,'original_policy_sha256':g['spec_sha'],'original_gate_receipt_case_count':len(g['cases']),'whole_gate_reexecuted':False,'publication':'NOT_PUBLISHED','approval_granted':False,'repair':{'status':'UNKNOWN_NOT_REQUESTED','reason':'no explicit current erroneous draft and approved finite repair family; read-only coverage diagnosis'}}
  need(g['spec_sha']==s['approved_spec_sha']==ws.impl.policy.hash,'E_PIN','original independent business approval')
  rows=[{'id':i,'entry':c['entry'],'input_sha256':sha(c['args']),'independent_expected_full_result_sha256':sha(c['expected']),'status':'UNKNOWN_UNSUPPORTED_SCOPE'}for i,c in pcs.items()]
  if a.action=='repair' and cfg.get('edit_profile')==multi_data.PROFILE and cfg.get('multi_data_root_sha256')==multi_data.PINS['data']:
   need(a.offset==0,'E_INPUT','repair is independent of catalogue page offset')
   import standard_multi_data_leaf_repair as leaf
   need(raw(leaf.__file__)=='7cfc3be92a2aa3096b357d3057712174d5da71ea3cb6e796a5c83020ec677479','E_ENGINE','exact existing concrete finite leaf repair')
   for row in rows:row['status']='ELIGIBLE_ORIGINAL_FULL_RESULT_ONLY'
   base.update(route='MULTI_DATA_LEAF_REPAIR',cases=state_page(rows,a),coverage_authority='ORIGINAL_APPROVED_PER_ROOT_TYPED_FULL_RESULT',expected_control_path='UNKNOWN_NOT_INDEPENDENTLY_APPROVED',status='UNKNOWN')
   need(not a.output.exists(),'E_OUTPUT','new local output only');a.output.mkdir();rev.disk_guard(a.output)
   if a.repair_request is None:base['repair']={'status':'UNKNOWN','reason':'explicit detached finite leaf request required','proposal':None,'whole_original_gate_reexecuted':False}
   else:
    need(a.repair_request.is_file()and a.repair_request.stat().st_size<=128*1024,'E_INPUT','bounded explicit repair request');repair_hash=raw(a.repair_request);request=read_json(a.repair_request)
    report,rc=leaf.invoke(ws,s,pin,request,a.output/'actual',a.trace_limit,a.max_witnesses,cli);rp=a.output/'actual'/'standard-multi-data-leaf-repair.json'
    need(rc==0 and report['program']==pin and report['original_policy_sha256']==g['spec_sha']and report['publication']=='NOT_PUBLISHED'and report['approval_granted']is False and canon(read_json(rp))==canon(report),'E_EVIDENCE','actual detached repair authority mismatch')
    base.update(status=report['status'],actual_report_sha256=raw(rp),actual_report_file=str(rp.relative_to(a.output)),selected_case_ids=request['catalog_case_ids'],whole_gate_reexecuted=report['whole_original_gate_reexecuted'],reason=report.get('reason'))
    base['repair']={'status':report['status'],'proposal':report['proposal'],'candidates':report['candidates'],'actual_original_gate_receipts':report['actual_gate_receipts'],'whole_original_gate_reexecuted':report['whole_original_gate_reexecuted'],'scope':'exact finite same-type formal leaf on detached draft; no accepted authority publication; actual original Gate and fresh explicit normal commit still separate'}
   need(ws.read(pin)==s and raw(a.workspace)==cfg_hash and raw(a.pin)==pin_hash and (repair_hash is None or raw(a.repair_request)==repair_hash),'E_STALE','original authority or request changed');save(a.output/'diagnostic.json',base);return base,0
  reason=None
  try:
   h=cfg.get('local_closed_data_engine_sha256')
   if cfg.get('edit_profile')==rev.PROFILE and h in (rev.EDITOR,rev.SIGNATURE_EDITOR,rev.RETIREMENT_EDITOR):
    need(a.independent_goal_catalog is None,'E_SCOPE','closed original policy full result; external target authoring not supported in this adapter')
    import standard_local_closed_editor as editor
    scope=rev.resolve_editor(cfg,editor);p,t=rev.actual_prepare(ws,s,editor,scope);sh=closed.app_shape(t);route='LOCAL_CLOSED_CATALOG'
    for row in rows:
     try:
      need(row['entry']==sh['root'],'E_SCOPE','other root');closed.forecast(pcs[row['id']],sh,32);row['status']='ELIGIBLE_ORIGINAL_FULL_RESULT_AND_CONDITIONAL_ROUTE'
     except Error as e:
      if e.code!='E_SCOPE':raise
      row.update(status='UNKNOWN_OUTSIDE_BOUNDED_PATTERN',reason=str(e))
    eligible=[z['id']for z in rows if z['status']=='ELIGIBLE_ORIGINAL_FULL_RESULT_AND_CONDITIONAL_ROUTE']
    if a.action=='repair' and a.repair_request is not None:
     need(a.repair_request.is_file()and a.repair_request.stat().st_size<=128*1024,'E_INPUT','bounded existing repair request')
     repair_hash=raw(a.repair_request);repair_doc=read_json(a.repair_request)
     need(type(repair_doc)is dict and set(repair_doc)=={'schema','original_policy_sha256','entry','seed_case_id','catalog_case_ids','bad_request','allowed_capture_values'}and repair_doc['schema']==repair.SCHEMA,'E_INPUT','exact existing finite repair request')
     need(repair_doc['original_policy_sha256']==g['spec_sha'],'E_PIN','explicit repair independent policy differs from current approval')
     need(repair_doc['entry']==sh['root'],'E_SCOPE','explicit repair root differs from actual checked root')
     selected=repair_doc['catalog_case_ids'];seed=repair_doc['seed_case_id']
     need(type(selected)is list and all(type(i)is str for i in selected)and seed in selected,'E_INPUT','explicit finite repair approved catalogue and seed')
    else:selected=a.case or eligible
    need(0<len(selected)<=8 and len(set(selected))==len(selected)and all(i in eligible for i in selected),'E_SCOPE','explicit bounded eligible original policy catalogue required')
    if repair_doc is None:seed=a.seed
    # The seed establishes the relative baseline, never a claim of all-Gate coverage.
    if a.action=='analyze':need(seed in selected,'E_INPUT','select an original seed case from catalogue')
    if a.action=='repair':
     route='LOCAL_CLOSED_CAPTURE_REPAIR'
     if cfg.get('local_closed_data_engine_sha256') not in (rev.SIGNATURE_EDITOR,rev.RETIREMENT_EDITOR):reason='exact existing signature editor required for repair'
     elif repair_doc is None:reason='explicit erroneous draft and finite allowed family not supplied'
     else:request=repair_doc
    else:request={'schema':closed.SCHEMA,'original_policy_sha256':g['spec_sha'],'entry':sh['root'],'seed_case_id':seed,'catalog_case_ids':selected}
    base['coverage_authority']='ORIGINAL_APPROVED_POLICY_FULL_RESULT';base['expected_control_path']='UNKNOWN_NOT_INDEPENDENTLY_APPROVED'
   elif cfg.get('edit_profile')==multi_data.PROFILE and cfg.get('multi_data_root_sha256')==multi_data.PINS['data'] and a.action!='repair':
    need(a.seed is None and a.independent_goal_catalog is None,'E_SCOPE','concrete multi-data uses original typed approved results, no independently approved control path or seed forecast')
    import standard_multi_data_project as data
    need(raw(data.__file__)==multi_data.PINS['data'],'E_ENGINE','exact existing concrete multi-data root component')
    # Set only the exact module binding used by the existing observer's own
    # invoke; its accepted authority and certified root receipt verifier owns
    # this decision. No implementation or backend is replaced.
    multi_data.data=data;tt=multi_data.scope(ws,s);route='MULTI_DATA_ROOT_FLOW'
    need(1<=len(tt)<=3 and all(c['entry']in tt for c in pcs.values()),'E_SCOPE','exact bounded certified roots and their original policy')
    groups={f:{}for f in tt};root_view=[]
    for row in rows:
     c=pcs[row['id']];v=c['expected']
     # Select by independently authored expected result tags only. This
     # is representative result-class planning, NOT branch prediction.
     if type(v)is dict and set(v)=={'case','value'}and type(v['case'])is str:
      row.update(status='ELIGIBLE_ORIGINAL_TYPED_RESULT_CLASS',expected_result_case=v['case']);groups[c['entry']].setdefault(v['case'],[]).append(row['id'])
     else:row.update(status='UNKNOWN_NOT_TYPED_RESULT_CLASS')
    representatives=[]
    for f in tt:
     gs=groups[f];rr=[ids[0]for ids in gs.values()]
     root_view.append({'entry':f,'checked_ir_sha256':g['multi_entry']['entries'][f]['checked_ir_sha256'],'original_policy_cases':sum(c['entry']==f for c in pcs.values()),'independently_expected_result_classes':list(gs),'representative_case_ids':rr,'future_branch_prediction':'UNKNOWN_NOT_SUPPORTED','expected_control_path':'UNKNOWN_NOT_INDEPENDENTLY_APPROVED'})
     representatives.extend(rr)
    eligible=[x['id']for x in rows if x['status']=='ELIGIBLE_ORIGINAL_TYPED_RESULT_CLASS']
    selected=a.case or representatives
    need(len(set(selected))==len(selected) and all(i in eligible for i in selected),'E_SCOPE','explicit unique original approved typed root case selection')
    if not a.case:
     need(all(groups[f]for f in tt),'E_SCOPE','at least one independently expected typed result class per certified root')
    need(1<=len(selected)<=6,'E_SCOPE','bounded six representative cases; explicit case subset required for larger catalogue')
    selection=[{'entry':f,'case_ids':[i for i in selected if pcs[i]['entry']==f]}for f in tt if any(pcs[i]['entry']==f for i in selected)]
    need(all(len(x['case_ids'])<=4 for x in selection),'E_SCOPE','bounded four cases per certified root')
    request={'schema':multi_data.SCHEMA,'original_policy_sha256':g['spec_sha'],'selection':selection}
    base['coverage_authority']='ORIGINAL_APPROVED_PER_ROOT_TYPED_FULL_RESULT'
    base['expected_control_path']='UNKNOWN_NOT_INDEPENDENTLY_APPROVED'
    base['future_branch_prediction']='UNKNOWN_NOT_SUPPORTED'
    base['selection_basis']='explicit selected case IDs or first original approved input per distinct expected typed result tag in policy order; no inferred desired path or future reachability'
   elif a.action=='repair':reason='exact supported closed signature capture repair scope only'
   elif cfg.get('edit_profile')==typed.PROFILE and h is None:
    sc=typed.scope(ws,s);route='LOCKED_CLASSIFIER_CATALOG'
    import standard_direct_large as direct
    app=sc['app']['id']+'@'+sc['app']['version'];defs=direct.defs_raw(s['source'])
    owners=[f for f,z in defs.items()if f.split('::')[0]==app and len(list(locked.local_shapes(z)))==1]
    need(len(owners)==1,'E_SCOPE','no unique owned source classifier; cannot infer which business path')
    owner=owners[0];gp,gh,covered,gpin=goal_catalog(a,pcs,cli)
    for row in rows:
     row['status']='ELIGIBLE_EXPLICIT_INDEPENDENT_GOAL'if row['id']in covered and row['id']in gp['catalog_case_ids'] else 'UNKNOWN_NOT_IN_EXPLICIT_APPROVED_CATALOG'
    if gp is None:reason='explicit independent approved GoalStore catalogue not supplied; original Gate cases alone are not an independent branch target'
    else:
     eligible=gp['catalog_case_ids'];selected=a.case or eligible
     need(0<len(selected)<=8 and len(set(selected))==len(selected)and all(i in eligible for i in selected),'E_SCOPE','explicit approved catalog selection required')
     seed=a.seed or gp['seed_case_id'];need(seed in selected,'E_INPUT','seed is selected approved case')
     request={'schema':locked.SCHEMA,'owner_definition':owner,'seed_case_id':seed,'catalog_case_ids':selected,'independent_final_goals':gp['independent_final_goals']}
    base['coverage_authority']='EXPLICIT_INDEPENDENT_FINAL_GOALS_AND_ORIGINAL_POLICY'if gp else 'ORIGINAL_POLICY_ONLY'
    base['expected_control_path']='UNKNOWN_NOT_INDEPENDENTLY_APPROVED'
   else:reason='no exact supported diagnostic adapter for this current authority'
  except Error as e:
   if e.code!='E_SCOPE':raise
   reason=str(e)
  base.update(route=route,discovered_source_owner=owner,cases=state_page(rows,a),selected_case_ids=selected,reason=reason,status='UNKNOWN'if reason else'CATALOG_READY')
  if root_view is not None:base['certified_roots']=root_view
  if a.action=='catalog':
   need(ws.read(pin)==s and raw(a.workspace)==cfg_hash and raw(a.pin)==pin_hash and (gp is None or raw(a.independent_goal_catalog)==gh and typed.previous.goal_views(cli,gp['independent_final_goals'])[1]==gpin),'E_STALE','current accepted authority or independent references changed')
   return base,0
  need(a.offset==0,'E_INPUT','analyze is independent of catalogue page offset')
  need(not a.output.exists(),'E_OUTPUT','new local output only');a.output.mkdir();rev.disk_guard(a.output)
  if a.action=='repair':base['repair']={'status':'UNKNOWN','reason':reason,'proposal':None,'whole_original_gate_reexecuted':False}
  if reason is None:
   rp=save(a.output/'derived-existing-tool-request.json',request);rh=raw(rp)
   # Delegate to exact underlying tool with its full current-Pin checker and
   # independently approved goal verification. Never reinterpret raw trace.
   opts=SimpleNamespace(workspace=a.workspace,pin=a.pin,request=rp,request_sha256=rh,output=a.output/'actual',trace_limit=a.trace_limit,max_witnesses=a.max_witnesses,max_rows=32,max_actual_witnesses=a.max_witnesses,budget=1000000 if route=='MULTI_DATA_ROOT_FLOW'else 4000000)
   tool=repair if a.action=='repair' else closed if route=='LOCAL_CLOSED_CATALOG'else multi_data if route=='MULTI_DATA_ROOT_FLOW'else locked
   report,rc=tool.invoke(opts,Workspace,exact_config,read_json,cli)
   need(rc==0 and report['program']==pin and report['original_policy_sha256']==g['spec_sha']and report['publication']=='NOT_PUBLISHED'and report['approval_granted']is False,'E_EVIDENCE','actual delegated tool authority mismatch')
   result_file=opts.output/('standard-local-closed-capture-repair.json'if tool is repair else'standard-local-closed-catalog-coverage.json'if tool is closed else'standard-multi-data-root-flow.json'if tool is multi_data else'standard-locked-catalog-classification.json')
   need(canon(json.loads(result_file.read_bytes()))==canon(report),'E_EVIDENCE','actual delegated report file mismatch')
   if tool is repair:
    base.update(status=report['status'],actual_report_sha256=raw(result_file),actual_report_file=str(result_file.relative_to(a.output)),derived_request_sha256=rh,whole_gate_reexecuted=report['whole_original_gate_reexecuted'],reason=report.get('reason'))
    first=report['first_local_observed_conflict']
    base['repair']={'status':report['status'],'proposal':report['proposal'],'first_local_observed_conflict':first,'candidates':[{'value':q['value'],'status':q['status'],'actual_case_count':len(q['cases'])}for q in report['candidates']],'whole_original_gate_reexecuted':report['whole_original_gate_reexecuted'],'actual_original_gate_receipts':report.get('actual_gate_receipts',[]),'scope':'finite explicit source intervention only; runtime capture object and unretained values not inferred; normal fresh preview and Gate/CAS required'}
   elif tool is multi_data:
    actual=[]
    for q in report['cases']:
     actual.append({'entry':q['root'],'id':q['case_id'],'full_independent_result':q['final_status'],'flow_status':q['flow_status'],'actual_source_ir_agreement':q.get('actual_source_ir_agreement',False),'observed_decision_count':len(q['flow']['actual_decisions'])if q.get('flow')else None,'diagram':q['diagram'],'expected_control_path':'UNKNOWN_NOT_INDEPENDENTLY_APPROVED'})
    for z in root_view:
     xs=[x for x in actual if x['entry']==z['entry']];z['actual_case_count']=len(xs);z['actual_full_result_status']='NOT_REVALIDATED'if not xs else 'UNKNOWN'if any(x['full_independent_result']=='UNKNOWN'for x in xs)else 'CONFLICT'if any(x['full_independent_result']=='CONFLICT'for x in xs)else'MATCH'
     z['actual_flow_status']='NOT_REVALIDATED'if not xs else 'UNKNOWN'if any(x['flow_status']!='OBSERVED_COMPLETE'for x in xs)else'OBSERVED_COMPLETE'
    base.update(status=report['status'],actual_cases=actual,actual_report_sha256=raw(result_file),actual_report_file=str(result_file.relative_to(a.output)),derived_request_sha256=rh,not_revalidated_original_case_count=len(report['unselected_original_cases']),whole_gate_reexecuted=False,reason=None if report['status']!='UNKNOWN'else'actual selected root flow incomplete; unknown not omitted')
   else:
    actual=[]
    for x in report['actuals']:
     if tool is closed:
      v=x['actual'];actual.append({'id':x['case_id'],'route_status':x['status'],'full_independent_result':v['final_status'],'flow_status':v['flow_status']})
     else:actual.append({'id':x['case_id'],'route_status':x['status'],'full_independent_result':x.get('actual_policy_full_result_status','UNKNOWN'),'independent_goal_status':x.get('actual_independent_final_goal',{}).get('status','UNKNOWN')})
    base.update(status=report['status'],actual_cases=actual,actual_report_sha256=raw(result_file),actual_report_file=str(result_file.relative_to(a.output)),derived_request_sha256=rh,actual_new_coverage_count=len(report['actual_new_features']if tool is closed else report['actual_new_coverage']),diagram=report['diagram']if tool is closed else report['alignment'],whole_gate_reexecuted=False,reason=None if report['status']!='UNKNOWN'else'actual scoped tool could not verify complete coverage; see actual report')
  need(ws.read(pin)==s and raw(a.workspace)==cfg_hash and raw(a.pin)==pin_hash and (repair_hash is None or raw(a.repair_request)==repair_hash) and (gp is None or raw(a.independent_goal_catalog)==gh and typed.previous.goal_views(cli,gp['independent_final_goals'])[1]==gpin),'E_STALE','accepted authority or independent goal references changed')
  save(a.output/'diagnostic.json',base);return base,0
 finally:ws.close()
