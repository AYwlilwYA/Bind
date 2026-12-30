"""Exact mixed control-event projection over independently checked typed IR.

The user states the selected sites and every visit within those sites, in order.
Unselected sites are intentionally omitted, never confused with a full path.
Prediction is frozen before any real execution; actual source and IR traces
must agree on complete control/dispatch/values, not just selected events.
"""
from pathlib import Path
from experiments.object_view import Error,need,canon,sha
import typed_pattern_workbench as tw
import typed_case_witness as model
import typed_match_evidence as ev
import typed_match_observer as observer
TW='edb446af477ed6b6b2fdb5a0f73fbc741ff4c35bf15f9e704db5305151e8287c'
raw=tw.raw;read=tw.read;save=tw.save;command=tw.command
def register(subs):
 p=subs.add_parser('typed-control-witness',help='finite mixed branch/loop/match ordered projection, verified actual source and independent IR')
 for k in ('source','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--max-inputs',type=int,default=64);p.add_argument('--max-static-steps',type=int,default=30000);p.add_argument('--trace-limit',type=int,default=2048);p.add_argument('--verify-all-for-unreachable',action='store_true')
def table(ir):
 t={}
 for f in ir['functions']:
  for i in f['code']:
   if i['op']not in ('jump_false','match'):continue
   k=(f['id'],i['pc'],i['path']);need(k not in t,'E_ENGINE','checked site identity repeats');t[k]=i
 return t
def key(x):return (x['def_id'],x['pc'],x['source_path'])
def validate_target(req,sites):
 need(type(req)is list and 1<=len(req)<=64,'E_INPUT','explicit ordered 1..64 mixed control visits required')
 for x in req:
  need(type(x)is dict and set(x)=={'def_id','pc','source_path','kind','value'}and type(x['def_id'])is str and type(x['pc'])is int and type(x['source_path'])is str,'E_INPUT','exact checked control site')
  i=sites.get(key(x));need(i is not None,'E_SCOPE','unknown checked branch/match location')
  need((i['op']=='jump_false'and x['kind']=='branch'and type(x['value'])is bool)or(i['op']=='match'and x['kind']=='match'and type(x['value'])is str and x['value']in {a['case']for a in i['arms']}),'E_TYPE','branch requires Bool; match requires declared case')
 return {key(x) for x in req}
def ordered(p,sites):
 """Consume every branch/match occurrence in exact full dispatch order.
 Separate typed evidence lists are never zipped by approximate step/time."""
 b=p['branches'];m=p['matches'];bi=mi=0;out=[]
 for ordinal,row in enumerate(p['dispatch_path']):
  k=tuple(row[:3]);i=sites.get(k)
  if i is None:continue
  d,pc,path=k;x={'def_id':d,'pc':pc,'source_path':path,'dispatch_index':ordinal}
  if i['op']=='jump_false':
   need(bi<len(b)and tuple(b[bi][:3])==k,'E_EVIDENCE','branch dispatch event identity differs');r=b[bi];bi+=1
   need(type(r[3])is bool and r[4]==(pc+1 if r[3]else i['a']),'E_EVIDENCE','actual branch successor differs')
   x.update(kind='branch',value=r[3],successor_pc=r[4])
  else:
   need(mi<len(m)and (m[mi]['definition'],m[mi]['pc'],m[mi]['path'])==k,'E_EVIDENCE','match dispatch event identity differs');r=m[mi];mi+=1
   arm=next((a for a in i['arms']if a['case']==r['case']),None);need(arm and arm['target_pc']==r['successor_pc']and arm['bind_slot']==r['bind_slot'],'E_EVIDENCE','actual match target/payload binding differs')
   x.update(kind='match',value=r['case'],successor_pc=r['successor_pc'],payload=r['payload'],bind_slot=r['bind_slot'])
  out.append(x)
 need(bi==len(b)and mi==len(m),'E_EVIDENCE','unconsumed branch/match occurrence');return out
def project(rows,selected):
 return [{k:r[k]for k in ('def_id','pc','source_path','kind','value')}for r in rows if key(r)in selected]
def run(cli,source,request,out,cap=64,budget=30000,trace=2048,verify_all=False):
 root=Path(cli).resolve().parents[1];core=root/'bind-v39-typed-match-flow/bind-core-typed-match-flow'
 need(raw(core)==ev.CORE and raw(tw.__file__)==TW and raw(model.__file__)==tw.MODEL and raw(ev.__file__)==tw.EVIDENCE and raw(observer.__file__)==tw.OBSERVER,'E_ENGINE','exact frozen V39/V44/V45 components required')
 need(1<=cap<=128 and 1<=budget<=50000 and 1<=trace<=16384,'E_RESOURCE','bounded mixed path prediction resources')
 need(not out.exists(),'E_INPUT','new evidence directory required')
 doc=read(source);req=read(request);sr,rr=raw(source),raw(request)
 need(type(req)is dict and set(req)=={'schema','baseline','axes','target','goal'}and req['schema']=='bind.typed-control-witness-v1','E_INPUT','finite domain and explicit exact projected path required')
 inputs,why,count=tw.domain(req,cap);out.mkdir(parents=True)
 goal=req['goal'];gp=None;gr=None;approved={};gs=None
 if goal is not None:
  need(type(goal)is dict and set(goal)=={'store','revision','approved_sha256','case_id'}and type(goal['revision'])is int and goal['revision']>0 and (goal['case_id'] is None or type(goal['case_id'])is str),'E_INPUT','exact independently approved goal pin/case selection required')
  gs=Path(goal['store']);gr=raw(gs);x,rc=command(out,'approved-view',[cli,'goal','view','--store',gs,'--approved','--revision',goal['revision']])
  need(rc==0 and x and x.get('ok')and x['value']['pin']['approved_sha256']==goal['approved_sha256']==sha(x['value']['object']),'E_PIN','independent approval differs')
  gp=x['value']['object'];from typed_goal_profile import validate_common
  validate_common(gp);need(gp['root_def_id']==doc['entry'],'E_SCOPE','approved root differs')
  need(goal['case_id'] is None or any(c['id']==goal['case_id']for c in gp['cases']),'E_REF','unknown independent approved case')
  for c in gp['cases']:approved.setdefault(c['input_sha256'],[]).append(c['id'])
 t,rc=command(out,'translate',[core,'translate',source,'--expect-source-sha',sha(doc)])
 need(rc==0 and t and t.get('ok')and t['independent_transport_verified'],'E_TARGET_UNSUPPORTED','actual checked typed IR admission failed')
 ir=t['ir'];h=sha(ir);need(t['checked_ir_sha256']==h,'E_PIN','checked IR pin differs');ip=out/'checked-ir.json';save(ip,ir)
 c,rc=command(out,'check-ir',[core,'check-ir',ip,'--expect-ir-sha',h,'--revision',1]);need(rc==0 and c and c['checked_ir_sha256']==c['checked_ir_raw_sha256']==h,'E_PIN','independent checked IR differs')
 sites=table(ir);selected_sites=validate_target(req['target'],sites);rows=[];left=budget
 for args in inputs or []:
  step=min(4096,left)
  if step<=0:p={'status':'UNKNOWN','reason':'aggregate static budget exhausted'}
  else:
   try:p=model.predict(ir,args,step);left-=p['steps']
   except (model.Unknown,KeyError,IndexError,TypeError)as e:p={'status':'UNKNOWN','reason':str(e)};left-=step
  control=ordered(p,sites)if p['status']=='predicted_normal'else []
  rows.append({'args':args,'args_sha256':sha(args),'prediction':p,'mixed_control':control,'projection_matches':p['status']=='predicted_normal'and project(control,selected_sites)==req['target']})
 matching=[r for r in rows if r['projection_matches']];complete=inputs is not None and all(r['prediction']['status']=='predicted_normal'for r in rows)
 chosen=None;approved_case=None;reason=why;approval_candidates=[]
 if gp:
  for r in matching:
   ids=approved.get(r['args_sha256'],[])
   if len(ids)==1 and goal['case_id']in (None,ids[0]):approval_candidates.append((r,ids[0]))
  if len(approval_candidates)==1:chosen,approved_case=approval_candidates[0]
  elif len(approval_candidates)>1:reason='multiple independently approved matching inputs; select exact case id'
  elif matching:reason='no uniquely approved matching input; no business goal inferred'
 else:
  if matching:chosen=matching[0] # deterministic path witness only, no business approval
 if not chosen and not reason:reason='no matching path in explicit finite static model; not proof of absence'
 plan={'schema':'bind.typed-control-prediction-v1','source_raw_sha256':sr,'request_raw_sha256':rr,'checked_ir_sha256':h,'approved_target_sha256':goal['approved_sha256']if goal else None,'goal_store_raw_sha256':gr,'projection_rule':'exact_order_all_visits_to_selected_sites_no_skips','target':req['target'],'rows':rows,'domain_count':count,'static_model_complete':complete,'selected_input':chosen['args']if chosen else None,'selected_approved_case_id':approved_case,'reason':reason}
 pp=out/'prediction.json';save(pp,plan);ph=raw(pp)
 result={'ok':True,'schema':'bind.typed-control-witness-v1','status':'UNKNOWN','approved_goal_status':'UNKNOWN'if gp else 'not_requested','prediction_raw_sha256':ph,'projection_rule':plan['projection_rule'],'domain_count':count,'static_model_complete':complete,'path_candidates':len(matching),'approved_path_candidates':len(approval_candidates),'selected_input':plan['selected_input'],'approved_case_id':approved_case,'reason':reason,'actual_observation_pair_attempts':0,'complete_actual_domain_checked':False}
 def actual(tag,row):
  need(raw(pp)==ph and raw(source)==sr and (gs is None or raw(gs)==gr),'E_PIN','frozen evidence/source/approval changed')
  p=out/tag;result['actual_observation_pair_attempts']+=1
  try:
   observer.run(core,source,row['args'],p,trace);need(read(p/'checked-ir.json')==ir,'E_PIN','actual checked wire differs')
   a=model.actual_path(read(p/'source-journal.json'),ir);b=model.actual_path(read(p/'checked-ir-journal.json'),ir);need(a==b,'E_EVIDENCE','actual source/IR path differs')
   if not model.verify_prediction(row['prediction'],a):return None
   o=ordered(a,sites);need(o==row['mixed_control'],'E_EVIDENCE','actual mixed ordered path differs');return a,o
  except (ValueError,OSError,KeyError,TypeError):return None
 if chosen:
  a=actual('candidate-actual',chosen)
  if a and project(a[1],selected_sites)==req['target']:
   result.update(status='VERIFIED_PROJECTED_CONTROL_PATH',actual=a[0],actual_mixed_control=a[1],actual_projection=project(a[1],selected_sites),reason=None)
   if gp:
    result['actual_observation_pair_attempts']+=1;q=out/'approved-goal-actual';x,rc=command(out,'typed-goal-check',[cli,'goal','typed-match-check','--store',gs,'--approved','--revision',goal['revision'],'--approved-target-sha256',goal['approved_sha256'],'--source',source,'--args',canon(chosen['args']).decode(),'--trace-limit',trace,'--output',q])
    need(x and x.get('code')in (None,'E_FLOW_CONFLICT','E_FLOW_UNKNOWN')and q.is_dir(),'E_TARGET','independent actual goal unavailable')
    for n in ('source-journal.json','checked-ir-journal.json','checked-ir.json'):need(read(q/n)==read(out/'candidate-actual'/n),'E_EVIDENCE','independent goal actual witness differs')
    v=x['value'];al=v['alignment'];need(v['actual_source_ir_agreement']and al['target_sha256']==goal['approved_sha256']and al['checked_ir_sha256']==h and (al['case_id']==approved_case or (al['status']=='unknown'and al['case_id']is None)),'E_PIN','independent goal case/checked IR pin differs')
    result['approved_goal_status']=al['status'];result['approved_goal_alignment']=al
  else:result['reason']='actual candidate failed complete mixed path verification; unknown'
 elif not matching and complete and verify_all and count<=16:
  # A bounded absence proof requires independently verified *every* legal
  # concrete input, not just static predictions. No proof on any truncation.
  all_ok=True
  for i,r in enumerate(rows):
   a=actual('domain-actual-'+str(i),r)
   if not a or project(a[1],selected_sites)==req['target']:all_ok=False;break
  if all_ok:
   result.update(status='PROVEN_UNREACHABLE_UNDER_EXPLICIT_FINITE_DOMAIN',complete_actual_domain_checked=True,reason='all explicit finite input executions independently verified; no exact projected path')
  else:result['reason']='complete actual finite-domain proof not verified; unknown'
 need(raw(pp)==ph and raw(source)==sr and raw(request)==rr and raw(core)==ev.CORE and (gs is None or raw(gs)==gr),'E_PIN','frozen source/request/goal/evidence changed')
 save(out/'witness.json',result);return result
def summary(v,out):
 r={k:x for k,x in v.items()if k not in ('actual','actual_mixed_control','approved_goal_alignment')}
 if 'actual'in v:r.update(actual_value=v['actual']['value'],actual_steps=v['actual']['steps'],actual_control_event_count=len(v['actual_mixed_control']))
 if 'approved_goal_alignment'in v:
  a=v['approved_goal_alignment'];r['approved_observation_counts']={s:sum(x['status']==s for x in a['observations'])for s in ('observed_match','conflict','unknown')};r['approved_relation_counts']={s:sum(x['status']==s for x in a['relations'])for s in ('observed_match','conflict','unknown')}
 r['evidence']=str(out/'witness.json');return r
def invoke(cli,a):return summary(run(cli,a.source,a.request,a.output,a.max_inputs,a.max_static_steps,a.trace_limit,a.verify_all_for_unreachable),a.output),0
