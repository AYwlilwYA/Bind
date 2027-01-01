"""Finite detached discarded-field candidate selection. No global equivalence or publication."""
import copy,tempfile
from pathlib import Path
from experiments.object_view import Error,need,sha,canon
from standard_goal_workflow import raw,save
import standard_multi_data_workflow_goal_alignment as align
SCHEMA='bind.standard-multi-data-workflow-goal-repair-v1'
ALIGN='95055d2143919bd7486995755975e849ff50bba42b8f137e45edb0ede37d8a21'
FAMILY='retain-or-remove-one-unselected-record-field-v1'
def register(subs):
 p=subs.add_parser('standard-multi-data-workflow-goal-repair',help='finite detached discarded pure field goal diagnosis; no commit')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--max-candidates',type=int,default=2);p.add_argument('--full-original-gate',action='store_true')
def family(bad):
 v=bad['value']
 need(type(v)is dict and set(v)=={'op','name','args'} and v['op']=='prim' and v['name']=='get' and type(v['args'])is list and len(v['args'])==2,'E_SCOPE','explicit record-get wrapper only')
 rec,key=v['args']
 need(type(rec)is dict and set(rec)=={'op','fields'} and rec['op']=='record' and type(rec['fields'])is dict and len(rec['fields'])==2 and type(key)is dict and set(key)=={'op','value'}and key['op']=='const' and type(key['value'])is str and key['value'] in rec['fields'],'E_SCOPE','one literal selected field and one unselected field')
 keep=key['value'];discard=next(k for k in rec['fields']if k!=keep);chosen=rec['fields'][keep];call=rec['fields'][discard]
 need(type(chosen)is dict and set(chosen)=={'op','id'}and chosen['op']=='ref','E_SCOPE','selected formal ref must remain exactly unchanged')
 need(type(call)is dict and set(call)=={'op','target','args'}and call['op']=='call'and type(call['target'])is str and type(call['args'])is list and all(type(a)is dict and set(a)=={'port_id','value'}and type(a['value'])is dict and set(a['value'])=={'op','value'}and a['value']['op']=='const'for a in call['args']),'E_SCOPE','discard field must be explicit static direct constant-argument call')
 fix=copy.deepcopy(bad);del fix['value']['args'][0]['fields'][discard]
 return keep,discard,call,[bad,fix]
def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(align.__file__)==ALIGN,'E_ENGINE','exact inherited workflow observer')
 req=read_json(a.request);rh=raw(a.request);need(rh==a.request_sha256 and type(req)is dict and set(req)=={'schema','original_policy_sha256','goal_refs','case_ids','draft','draft_case_id','candidate_family'}and req['schema']==SCHEMA and req['candidate_family']==FAMILY,'E_INPUT','exact explicit finite repair family')
 need(1<=a.trace_limit<=16384 and 0<=a.max_candidates<=2,'E_RESOURCE','bounded event/candidate budget')
 need(not a.output.exists(),'E_OUTPUT','new private evidence');a.output.mkdir();align.pref.disk(a.output)
 result={'ok':True,'schema':SCHEMA,'status':'UNKNOWN','reason':None,'proposal':None,'whole_original_gate_reexecuted':False,'publication':'NOT_PUBLISHED','approval_granted':False,'candidates':[]}
 def stop(reason):
  result['reason']=reason;save(a.output/'repair.json',result);return result,0
 if a.max_candidates<2:return stop('candidate budget insufficient for complete finite family')
 bad=req['draft'];need(type(bad)is dict and set(bad)=={'op','node_id','old_node_sha','value'}and bad['op']=='standard_replace_node_v1','E_SCOPE','one explicit owned graph draft')
 try:keep,discard,call,candidates=family(bad)
 except Error as ex:
  if ex.code!='E_SCOPE':raise
  return stop(str(ex))
 cfg=exact_config(a.workspace);pin=read_json(a.pin);ws=Workspace(cfg,write=False)
 try:
  import standard_multi_data_project as data
  import standard_multi_data_leaf_repair as detached
  need(raw(data.__file__)==align.md.PINS['data'] and raw(detached.__file__)==align.PINS['detached'],'E_ENGINE','exact original planner and checked IR preparation')
  align.md.data=data;s=ws.read(pin);tt=align.md.scope(ws,s);g=s['gate'];need(req['original_policy_sha256']==g['spec_sha'],'E_PIN','exact old policy')
  pcs={c['id']:c for c in ws.impl.policy.doc['cases']};ids=req['case_ids'];did=req['draft_case_id']
  need(type(ids)is list and 1<=len(ids)<=3 and len(set(ids))==len(ids) and did in ids and all(i in pcs for i in ids),'E_SCOPE','bounded independently selected original cases')
  owner=pcs[did]['entry'];need(all(pcs[i]['entry']==owner for i in ids),'E_SCOPE','all selected cases belong to one edited root')
  loc=s['relation_report']['identity_registry']['live'].get(bad['node_id']);need(loc and loc['kind']=='expr' and loc['definition_id']==owner and sha(data.base.canon_node(s,bad['node_id']))==bad['old_node_sha'],'E_STALE','explicit current owned root leaf')
  need(bad['value']['args'][0]['fields'][keep]['id'] in data.base.defs_raw(s['source'])[owner]['ports'],'E_SCOPE','selected reference is actual owner formal port')
  views=align.goal_views(req['goal_refs'],cli);matched={}
  for i in ids:
   c=pcs[i];wanted=[(v,x)for v in views if v['doc']['root_def_id']==owner for x in v['doc']['cases']if x['input_sha256']==sha(c['args'])]
   if len(wanted)!=1:return stop('missing or ambiguous independent exact root/input target')
   matched[i]=wanted[0]
  plans=[];prepared=[]
  for n,rq in enumerate(candidates):
   b,p,report=ws.impl.profile.plan(s,rq);data.approval.require_approved(p['impact'])
   need(report['status']=='checked_candidate_execution_pending'and report['approved_spec_sha256']==g['spec_sha']and report['candidate_source_sha256']==sha(b)and report['change']['preserved_node_identity'],'E_SCOPE','original detached planner exact owned scope')
   expected=copy.deepcopy(s['source']);k=data.base.defs_raw(expected)[owner]
   for path in loc['path'][:-1]:k=k[path]
   k[loc['path'][-1]]=rq['value'];need(b==expected,'E_DIFF','only exact owned expression replacement')
   ctx={'source':b,'relation_report':{'identity_registry':report['identity_registry']}}
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    t=detached.prepare(owner,p['entries'][owner],ws.impl.engine,p['revision'],Path(td)/'checked');ir=t['ir'];fs={f['id']:f for f in ir['functions']}
    need(not ir['imports']and not ir.get('atomic_regions')and not ir.get('constraints')and all(not f['effect_mask']and not f['may_pause']and not f['requires_atomic']for f in fs.values()),'E_SCOPE','all reachable checked functions pure synchronous; no effects removed')
    # The real original checker determines the candidate's types. Require
    # exact stable source-path call identity before comparing execution.
    call_path=loc['path']+['args',0,'fields',discard]
    nodes=[x for x,r in report['identity_registry']['live'].items() if r['definition_id']==owner and r['path']==call_path and r['kind']=='expr']
    need(len(nodes)==(1 if n==0 else 0),'E_SCOPE','unique exact discarded call path or absence')
    if n==0:
     need(call['target'] in fs,'E_SCOPE','exact reachable discarded called definition')
     call_node=nodes[0]
    plans.append(dict(candidate=n,request=rq,source_sha256=sha(b),ir_sha256=t['h'],discarded_call_node=nodes[0]if nodes else None,root_type=t['type'],preview_sha256=sha(report),independent_check=t['independent_check_receipt_sha256']))
   prepared.append((b,p,ctx))
  need(plans[0]['root_type']==plans[1]['root_type'],'E_TYPE','exact same checked root type')
  plan={'program':pin,'policy':g['spec_sha'],'request_sha256':rh,'family':FAMILY,'plans':plans,'goal_pins':[v['goal_pin']for v in views],'goals':{i:sha(v['doc'])for i,(v,c)in matched.items()},'scope':'finite candidates derived from detached wrong source, before execution; no global effect/trap equivalence'}
  ph=raw(save(a.output/'frozen-before-runtime.json',plan));result['frozen_plan_sha256']=ph
  linked=False
  for n,(b,p,ctx) in enumerate(prepared):
   row={'candidate':n,'cases':[]}
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    t=detached.prepare(owner,p['entries'][owner],ws.impl.engine,p['revision'],Path(td)/'checked');need(t['h']==plans[n]['ir_sha256'],'E_PIN','exact frozen checked candidate')
    for i in ids:
     align.pref.disk(a.output);need(raw(a.output/'frozen-before-runtime.json')==ph,'E_PIN','frozen plan changed')
     v,c=matched[i];dest=a.output/f'candidate-{n}-{i}';x=align.observe(t,ctx,pcs[i],v['doc'],c,dest,a.trace_limit);row['cases'].append(x)
     if n==0 and i==did and x.get('closed_sequence_order_violations'):
      flow=read_json(dest/'actual-flow.json');acts={e['context']:e for e in flow['actual_lifecycle_events']if e['kind']=='activation'}
      for violation in x['closed_sequence_order_violations']:
       z=acts.get(violation['unexpected_early_actual']['context']);seen=set()
       while z and z['context'] not in seen:
        seen.add(z['context'])
        if z.get('call_node_id')==call_node and z.get('definition')==call['target'] and z.get('caller')==owner:linked=True;break
        z=acts.get(z.get('parent_context'))
   result['candidates'].append(row)
  need(ws.read(pin)==s and raw(a.request)==rh and align.goal_views(req['goal_refs'],cli)==views,'E_STALE','current program or independent target changed')
  old,new=result['candidates'];badcase=next(x for x in old['cases']if x['case_id']==did)
  aok=lambda x:x.get('actual_source_ir_agreement') and x.get('actual_full_independent_result')=='MATCH' and x.get('status') in ('MATCH','CONFLICT')
  if linked and badcase['status']=='CONFLICT' and all(aok(x)for x in old['cases']+new['cases']) and all(x['status']=='MATCH'for x in new['cases']) and all(x['actual_result_sha256']==y['actual_result_sha256']for x,y in zip(old['cases'],new['cases'])):
   result.update(status='UNIQUE_SELECTED_TARGET_MATCH_NOT_GATE_VERIFIED',reason='one finite candidate satisfies selected independent process observations; full original read-only Gate required before proposal',linked_unexpected_early_call_node=call_node,selected_survivor=1)
   # The wrong candidate is already excluded by independent process target,
   # irrespective of whether its numerical Gate passes. Never skip Gate
   # on the uniquely selected candidate.
   if a.full_original_gate:
    align.pref.disk(a.output);need(ws.read(pin)==s and raw(a.output/'frozen-before-runtime.json')==ph and align.goal_views(req['goal_refs'],cli)==views,'E_STALE','original authority/plan/goal changed before gate')
    b,p,_=prepared[1]
    try:
     gt=ws.impl.engine.verify(b,p)
     need(gt['status']=='tested'and gt['program_sha']==sha(b)and gt['spec_sha']==g['spec_sha']and gt['pins']==ws.impl.engine.pins and [x['id']for x in gt['cases']]==list(pcs) and all(r['expected_sha256']==r['actual_sha256']==sha(pcs[r['id']]['expected'])for r in gt['cases']),'E_EVIDENCE','original all-case detached gate receipt')
     gh=raw(save(a.output/'full-original-gate.json',gt))
     result.update(status='UNIQUE_VERIFIED_FINITE_DRAFT_CORRECTION',reason=None,whole_original_gate_reexecuted=True,original_gate_receipt={'candidate':1,'case_count':len(gt['cases']),'sha256':gh},proposal={'corrected_detached_request':candidates[1],'candidate_source_sha256':sha(b),'base_program':pin,'scope':'finite target-selected detached repair only; no approval or commit; normal fresh preview/Gate/CAS still required'})
    except data.Error as ex:
     if ex.code!='E_VALIDATOR':raise
     result.update(status='UNKNOWN',reason='original candidate full Gate rejected',original_gate_refusal_sha256=raw(save(a.output/'original-gate-refusal.json',{'code':ex.code,'evidence':getattr(ex,'evidence',{})})))

  else:result['reason']='missing complete distinguishing observation or unique ancestry; no correction'
  need(ws.read(pin)==s and raw(a.request)==rh and align.goal_views(req['goal_refs'],cli)==views,'E_STALE','program or goal changed after gate');save(a.output/'repair.json',result);return result,0
 finally:ws.close()
