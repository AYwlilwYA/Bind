"""Find an independently approved concrete input in an explicit finite domain.

Goal input identity is not a goal ordering. Freeze the checked-IR prediction
prior to any source execution, then compare source/IR and the independent goal.
"""
from pathlib import Path
from experiments.object_view import Error,need,sha,canon
import typed_pattern_workbench as tw
import typed_case_witness as model
import typed_match_evidence as ev
import typed_match_observer as observer
TW='edb446af477ed6b6b2fdb5a0f73fbc741ff4c35bf15f9e704db5305151e8287c'
raw=tw.raw;read=tw.read;save=tw.save;command=tw.command

def register(subs):
 p=subs.add_parser('approved-input-witness',help='find explicit finite-domain input by independently approved hash, then predict and verify actual typed path')
 for k in ('source','request','store','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--revision',type=int,required=True);p.add_argument('--approved-target-sha256',required=True)
 p.add_argument('--max-inputs',type=int,default=64);p.add_argument('--max-static-steps',type=int,default=4096);p.add_argument('--trace-limit',type=int,default=2048)

def run(cli,source,request,store,revision,approval,out,cap=64,budget=4096,trace=2048):
 root=Path(cli).resolve().parents[1];core=root/'bind-v39-typed-match-flow/bind-core-typed-match-flow'
 need(raw(core)==ev.CORE and raw(tw.__file__)==TW and raw(model.__file__)==tw.MODEL and raw(ev.__file__)==tw.EVIDENCE and raw(observer.__file__)==tw.OBSERVER,'E_ENGINE','exact frozen prediction/observer required')
 need(1<=cap<=128 and 1<=budget<=50000 and 1<=trace<=16384,'E_RESOURCE','bounded finite input and execution evidence budgets')
 need(type(revision)is int and revision>0 and type(approval)is str and len(approval)==64,'E_INPUT','explicit approved goal revision/hash required')
 need(not out.exists(),'E_INPUT','new witness evidence directory required')
 doc=read(source);req=read(request);sr,rr,gr=raw(source),raw(request),raw(store)
 need(set(req)=={'schema','baseline','axes','case_id','match'}and req['schema']=='bind.approved-input-witness-v1'and (req['case_id'] is None or type(req['case_id'])is str),'E_INPUT','explicit finite domain, optional exact approved case id and checked match location required')
 loc=req['match'];need(type(loc)is dict and set(loc)=={'def_id','source_path'}and all(type(v)is str for v in loc.values()),'E_INPUT','exact checked match locator required')
 out.mkdir(parents=True)
 x,rc=command(out,'approved-view',[cli,'goal','view','--store',store,'--approved','--revision',revision])
 need(rc==0 and x and x.get('ok')and x['value']['pin']['approved_sha256']==approval==sha(x['value']['object']),'E_PIN','exact independent approved goal differs')
 target=x['value']['object']
 from typed_goal_profile import validate_common
 validate_common(target);need(target['root_def_id']==doc['entry'],'E_SCOPE','approved root differs')
 cases=target['cases'];need(req['case_id'] is None or any(c['id']==req['case_id']for c in cases),'E_REF','unknown approved case id')
 inputs,reason,count=tw.domain(req,cap)
 rows=[{'args':a,'args_sha256':sha(a)}for a in inputs or []]
 grouped={}
 for c in cases:grouped.setdefault(c['input_sha256'],[]).append(c['id'])
 eligible=[{'case_id':c['id'],'input_sha256':c['input_sha256'],'domain_match_count':sum(r['args_sha256']==c['input_sha256']for r in rows),'approved_hash_case_count':len(grouped[c['input_sha256']])}for c in cases if req['case_id'] in (None,c['id'])]
 selected=None;chosen=None
 if inputs is None:reason=reason or 'incomplete finite domain'
 else:
  found=[c for c in eligible if c['domain_match_count']]
  if len(found)!=1:reason='no approved concrete input in explicit domain'if not found else 'multiple approved cases in explicit domain; select exact case id'
  elif found[0]['domain_match_count']!=1 or found[0]['approved_hash_case_count']!=1:reason='ambiguous approved input hash occurrence'
  else:chosen=found[0];selected=next(r for r in rows if r['args_sha256']==chosen['input_sha256']);reason=None
 t,rc=command(out,'translate',[core,'translate',source,'--expect-source-sha',sha(doc)])
 need(rc==0 and t and t.get('ok')and t['independent_transport_verified'],'E_TARGET_UNSUPPORTED','actual checked typed IR admission failed')
 ir=t['ir'];h=sha(ir);need(t['checked_ir_sha256']==h,'E_PIN','checked IR pin differs');ip=out/'checked-ir.json';save(ip,ir)
 c,rc=command(out,'check-ir',[core,'check-ir',ip,'--expect-ir-sha',h,'--revision',1]);need(rc==0 and c and c['checked_ir_sha256']==c['checked_ir_raw_sha256']==h,'E_PIN','independent checked IR differs')
 sites=[i for f in ir['functions']if f['id']==loc['def_id']for i in f['code']if i['op']=='match'and i['path']==loc['source_path']]
 need(len(sites)==1,'E_SCOPE','exact unique checked match site required')
 prediction=None
 if selected:
  try:prediction=model.predict(ir,selected['args'],budget)
  except (model.Unknown,KeyError,IndexError,TypeError)as e:reason=str(e)
 plan={'schema':'bind.approved-input-prediction-v1','source_raw_sha256':sr,'request_raw_sha256':rr,'goal_store_raw_sha256':gr,'approved_target_sha256':approval,'approved_revision':revision,'checked_ir_sha256':h,'explicit_domain_count':count,'domain_input_hashes':[r['args_sha256']for r in rows],'eligible_approved_cases':eligible,'selected_approved_case':chosen,'selected_input':selected,'checked_match':loc,'predicted_order_source':'checked_ir_not_approved_order','approved_cross_case_order':'UNKNOWN','prediction':prediction,'predicted_case_sequence':tw.sequence(prediction,loc)if prediction else None,'reason':reason}
 pp=out/'prediction.json';save(pp,plan);ph=raw(pp)
 result={'ok':True,'schema':'bind.approved-input-witness-v1','status':'UNKNOWN','approved_goal_status':'UNKNOWN','approved_target_sha256':approval,'approved_revision':revision,'approved_case_id':chosen['case_id']if chosen else None,'approved_input_sha256':chosen['input_sha256']if chosen else None,'domain_count':count,'eligible_approved_cases':eligible,'selected_input':selected['args']if selected else None,'prediction_raw_sha256':ph,'predicted_case_sequence':plan['predicted_case_sequence'],'predicted_order_source':plan['predicted_order_source'],'approved_cross_case_order':'UNKNOWN','actual_observation_pair_attempts':0,'reason':reason}
 if prediction:
  need(raw(pp)==ph and raw(source)==sr and raw(store)==gr,'E_PIN','frozen prediction/source/goal changed')
  result['actual_observation_pair_attempts']+=1;qpath=out/'candidate-actual'
  try:
   observer.run(core,source,selected['args'],qpath,trace)
   need(read(qpath/'checked-ir.json')==ir,'E_PIN','actual checked wire differs')
   a=model.actual_path(read(qpath/'source-journal.json'),ir);b=model.actual_path(read(qpath/'checked-ir-journal.json'),ir)
   need(a==b,'E_EVIDENCE','source/IR actual path differs')
   result['actual']=a
   if model.verify_prediction(prediction,a):
    result['status']='VERIFIED_PREDICTED_ACTUAL_PATH';result['actual_case_sequence']=tw.sequence(a,loc);result['actual_observation_pair_attempts']+=1
    gp=out/'approved-goal-actual'
    v,rc=command(out,'typed-goal-check',[cli,'goal','typed-match-check','--store',store,'--approved','--revision',revision,'--approved-target-sha256',approval,'--source',source,'--args',canon(selected['args']).decode(),'--trace-limit',trace,'--output',gp])
    need(v and v.get('code')in (None,'E_FLOW_CONFLICT','E_FLOW_UNKNOWN')and gp.is_dir(),'E_TARGET','independent goal witness missing')
    for n in ('source-journal.json','checked-ir-journal.json','checked-ir.json'):
     need(read(gp/n)==read(qpath/n),'E_EVIDENCE','approved check actual witness differs')
    alignment=v['value']['alignment'];need(v['value']['actual_source_ir_agreement'] and alignment['target_sha256']==approval and alignment['checked_ir_sha256']==h,'E_PIN','independent actual goal pin differs')
    need(alignment['case_id']==chosen['case_id'] or (alignment['status']=='unknown' and alignment['case_id'] is None),'E_PIN','independent goal case selection differs')
    result['approved_goal_status']=alignment['status'];result['approved_goal_alignment']=alignment;result['reason']=None
   else:result['reason']='actual source/IR differs, truncated or unsupported'
  except (ValueError,OSError,KeyError,TypeError)as e:result['reason']=str(e)
 need(raw(pp)==ph and raw(source)==sr and raw(request)==rr and raw(store)==gr and raw(core)==ev.CORE,'E_PIN','frozen source/request/goal/prediction changed')
 save(out/'witness.json',result);return result

def summary(v,out):
 r={k:x for k,x in v.items()if k not in ('actual','approved_goal_alignment')}
 if 'actual'in v:r.update(actual_value=v['actual'].get('value'),actual_steps=v['actual'].get('steps'))
 if 'approved_goal_alignment'in v:
  a=v['approved_goal_alignment'];r['approved_observation_counts']={s:sum(x['status']==s for x in a['observations'])for s in ('observed_match','conflict','unknown')};r['approved_relation_counts']={s:sum(x['status']==s for x in a['relations'])for s in ('observed_match','conflict','unknown')}
 r['evidence']=str(out/'witness.json');return r
def invoke(cli,a):
 return summary(run(cli,a.source,a.request,a.store,a.revision,a.approved_target_sha256,a.output,a.max_inputs,a.max_static_steps,a.trace_limit),a.output),0
