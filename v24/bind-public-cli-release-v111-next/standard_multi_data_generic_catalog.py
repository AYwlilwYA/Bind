"""Finite original independently approved catalogue: whole-root static concrete
prediction, then exact budgeted representative selection and actual source/IR.
Never an independent expected path or full-domain reachability proof.
"""
from pathlib import Path
from types import SimpleNamespace
import itertools,tempfile
from experiments.object_view import need,sha,Error
from standard_goal_workflow import raw,save
import standard_multi_data_root_flow as md
import standard_multi_data_prefix_coverage as pref
import standard_checked_generic_concrete as model
import standard_multi_data_generic_witness as witness
PINS={'observer':'643130507e36b8dba9d30db01cd776e28c24f9eedb415a1c664b97c3c2efd10a','prefix':'92fe54acb36f15b23d1becf7e9488a66e25f2e222d347f228fe9626b67afd228','model':'da14d09ab510fd984f4a7c8f39ca368360e4c8d79aa8e25918dc38e65ed0c913','witness':'678330a9bd52b4da2ed06d65880e1a2a71acb74c2471b3a0305f8e48d6488f92'}
def register(subs):
 p=subs.add_parser('standard-multi-data-generic-catalog',help='finite whole-root concrete catalogue prediction and budgeted representative actual source/IR verification')
 for k in ('workspace','pin','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--max-case-count',type=int,default=9);p.add_argument('--max-static-steps',type=int,default=12000);p.add_argument('--trace-limit',type=int,default=16384)
def features(events):
 return {(e['definition'],e['node_id'],e['pc'],e['kind'],str(e['actual']).lower()if e['kind']=='branch'else e['actual'])for e in events if e['kind']in ('branch','match')}
def possible(ir,ix):
 out=set()
 for f in ir['functions']:
  for i in f['code']:
   if i['op']=='jump_false':out.update((f['id'],pref.node(ix,f['id'],i,'branch'),i['pc'],'branch',k)for k in ('false','true'))
   elif i['op']=='match':out.update((f['id'],pref.node(ix,f['id'],i,'match'),i['pc'],'match',a['case'])for a in i['arms'])
 return out
def choose_rows(rows):
 """Enumerate all <=12 original-case subsets containing fixed first seed.
 Tags are separate independently declared constraints, never inferred paths.
 For each cardinality retain all optimal counts and one deterministic choice.
 """
 if not rows or len(rows)>12 or any(r['status']!='PREDICTED_WHOLE_ROOT'for r in rows):return None
 def fs(r):return set(map(tuple,r['features']))
 tags={r['independent_expected_result_tag']for r in rows};universe=set().union(*(fs(r)for r in rows));by_count={};base=rows[0]
 for n in range(1,len(rows)+1):
  best=None
  for xs in itertools.combinations(rows[1:],n-1):
   chosen=(base,*xs)
   if {r['independent_expected_result_tag']for r in chosen}!=tags:continue
   union=set().union(*(fs(r)for r in chosen));ids=tuple(r['case_id']for r in chosen)
   if best is None or len(union)>best['covered_count']:best={'selected':list(ids),'covered_count':len(union),'ties':1}
   elif len(union)==best['covered_count']:
    best['ties']+=1
    if ids<tuple(best['selected']):best['selected']=list(ids)
  if best is not None:by_count[n]=best
 full=next((n for n,v in by_count.items()if v['covered_count']==len(universe)),None)
 return {'seed':base['case_id'],'expected_result_tags':sorted(tags),'predicted_feature_count':len(universe),'minimum_full_coverage_case_count':full,'minimum_full_coverage':by_count.get(full),'by_count':by_count}
def select_budget(plans,cap):
 if not plans or any(p is None for p in plans.values()):return None
 roots=list(plans);best=None
 for counts in itertools.product(*(tuple(p['by_count'])for p in plans.values())):
  if sum(counts)>cap:continue
  chosen=[plans[r]['by_count'][n]for r,n in zip(roots,counts)];score=sum(x['covered_count']for x in chosen);key=(score,-sum(counts));ids=tuple(s for x in chosen for s in x['selected'])
  if best is None or key>best['key']:best={'key':key,'ids':ids,'counts':counts,'alternatives':1}
  elif key==best['key']:
   best['alternatives']+=1
   if ids<best['ids']:best.update(ids=ids,counts=counts)
 if best is None:return None
 return {'selected':list(best['ids']),'per_root_selected':{r:plans[r]['by_count'][n]['selected']for r,n in zip(roots,best['counts'])},'root_distinct_covered_count':best['key'][0],'selected_case_count':-best['key'][1],'equal_best_cardinality_allocations':best['alternatives'],'scope':'exact bounded catalogue objective: max predicted root-distinct decision features within cap; fewest cases at same optimum; fixed first seed and every independent expected tag per root; deterministic ties'}
def invoke(a,Workspace,exact_config,read_json,cli):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('observer',md),('prefix',pref),('model',model),('witness',witness)]),'E_ENGINE','exact prior checker and concrete model components')
 need(3<=a.max_case_count<=18 and 1<=a.max_static_steps<=20000 and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded case/static/trace budgets')
 cfg=exact_config(a.workspace);pin=read_json(a.pin);ws=Workspace(cfg,write=False);helper=Path(cli).resolve().parents[1]/'bind-v137-checked-generic-proof'/'checked-generic-proof';need(helper.is_file()and raw(helper)==model.HELPER,'E_ENGINE','exact original checker proof helper')
 try:
  import standard_multi_data_project as data
  need(raw(data.__file__)==md.PINS['data'],'E_ENGINE','exact concrete multi-data authority');md.data=data;s=ws.read(pin);tt=md.scope(ws,s);ix=pref.anchors(s);pcs=ws.impl.policy.doc['cases'];by={x['id']:x for x in pcs}
  need(1<=len(tt)<=3 and len(by)==len(pcs)==len(s['gate']['cases'])<=36 and all(c['entry']in tt for c in pcs)and all(1<=sum(c['entry']==r for c in pcs)<=12 for r in tt),'E_SCOPE','bounded unique original finite case catalogue')
  need(not a.output.exists(),'E_OUTPUT','new private output only');a.output.mkdir();pref.disk(a.output)
  rows=[];roll={};roots={};receipts=[];all_details={}
  for n,(root,b)in enumerate(tt.items()):
   pref.disk(a.output);group=[]
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    t=md.transport(ws,s,b,root,Path(td)/'checked');q,proof=model.checked_proof(helper,t['ip'],t['ir'],t['h']);qh=raw(save(a.output/f'checker-proof-{n}.json',q));receipts.append(t['receipt']);roots[root]={'possible_control_outcomes':[list(x)for x in sorted(possible(t['ir'],ix))],'checker_complete_positive_sites':q['complete_positive_sites'],'checker_proof_sha256':qh}
    for c in pcs:
     if c['entry']!=root:continue
     r={'case_id':c['id'],'entry':root,'input_sha256':sha(c['args']),'independent_expected_full_result_sha256':sha(c['expected']),'independent_expected_result_tag':c['expected'].get('case')if type(c['expected'])is dict else None,'status':'UNKNOWN','checked_ir_sha256':t['h']}
     try:
      need(type(r['independent_expected_result_tag'])is str,'E_SCOPE','exact original typed result tag')
      z=model.predict(t['ir'],c['args'],proof,a.max_static_steps);ev=witness.predicted_events(z,t['ir'],ix);r.update(status='PREDICTED_WHOLE_ROOT',prediction_sha256=sha(z),steps=z['steps'],features=[list(x)for x in sorted(features(ev))],predicted_value_sha256=sha(z['value']),predicted_matches_independent_expected=z['value']==c['expected'],predicted_generic_activations=len(z['predicted_generic_frame_types']),predicted_slice_calls=len(z['predicted_slice_calls']))
      all_details[c['id']]={'events':ev,'value':z['value'],'steps':z['steps'],'prediction_sha256':sha(z)}
     except (model.model.Unknown,KeyError,TypeError,ValueError,Error)as e:
      if isinstance(e,Error)and e.code!='E_SCOPE':raise
      r['reason']=str(e)
     group.append(r)
   rows.extend(group);roll[root]=choose_rows(group)
  selection=select_budget(roll,a.max_case_count);selected=selection['selected']if selection else [];selected_details={i:all_details[i]for i in selected};all_details.clear()
  ph=raw(save(a.output/'frozen-prediction-before-runtime.json',{'program':pin,'original_policy_sha256':s['gate']['spec_sha'],'root_transport_receipts':receipts,'predictions':rows,'root_static_sites':roots,'per_root_minimum_and_budget_frontiers':{r:{**p,'by_count':{str(k):v for k,v in p['by_count'].items()}}if p else None for r,p in roll.items()},'selection':selection,'selected_comparable_predictions':selected_details,'scope':'finite original catalogue; actual independent targets are complete expected results only, not independently approved control route'}));actual=[];ri={x['case_id']:x for x in rows}
  for n,(root,b)in enumerate(tt.items()):
   chosen=[i for i in selected if by[i]['entry']==root]
   if not chosen:continue
   pref.disk(a.output)
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    t=md.transport(ws,s,b,root,Path(td)/'checked');need(t['receipt']==receipts[n],'E_PIN','frozen root receipt unchanged')
    for j,cid in enumerate(chosen):
     pref.disk(a.output);need(raw(a.output/'frozen-prediction-before-runtime.json')==ph,'E_PIN','frozen catalogue changed');dest=a.output/f'root-{n}-case-{j}';x=md.actual(t,s,by[cid],dest,SimpleNamespace(trace_limit=a.trace_limit,budget=1000000));h=raw(save(dest/'actual-flow.json',x));z=selected_details[cid];r={'case_id':cid,'entry':root,'status':'UNKNOWN','actual_final_status':x['final_status'],'actual_flow_status':x['flow_status'],'actual_flow_sha256':h,'runtime_type_or_slice_operands':'UNKNOWN_NOT_OBSERVED','actual_features':[]}
     if x['flow_status']=='OBSERVED_COMPLETE':
      e=witness.actual_events(x);r['actual_control_events']=len(e);r['actual_steps']=x['actual_steps']
      if e==z['events']and z['steps']==x['actual_steps']and z['value']==x['actual_complete_typed_result']and x['actual_source_ir_agreement']:
       r['status']='VERIFIED_SELECTED_WHOLE_ROOT'if x['final_status']=='MATCH'else'CONFLICT_INDEPENDENT_FULL_RESULT';r['actual_features']=[list(y)for y in sorted(features(e))]
      else:r['status']='CONFLICT_OBSERVED_PATH'
     actual.append(r)
  need(ws.read(pin)==s and raw(a.output/'frozen-prediction-before-runtime.json')==ph,'E_STALE','original accepted authority or prediction changed')
  coverage={}
  for root in tt:
   pp=[r for r in rows if r['entry']==root and r['status']=='PREDICTED_WHOLE_ROOT'];aa=[r for r in actual if r['entry']==root and r['status']=='VERIFIED_SELECTED_WHOLE_ROOT'];pred=set().union(*(set(map(tuple,r['features']))for r in pp));obs=set().union(*(set(map(tuple,r['actual_features']))for r in aa));base=set(map(tuple,aa[0]['actual_features']))if aa and roll[root] and aa[0]['case_id']==roll[root]['seed']else None;pot=set(map(tuple,roots[root]['possible_control_outcomes']))
   coverage[root]={'predicted_complete_cases':len(pp),'predicted_control_outcomes':len(pred),'actual_verified_selected_cases':len(aa),'actual_verified_control_outcomes':len(obs),'actual_new_relative_verified_seed':len(obs-base)if base is not None else None,'predicted_not_actual_verified':[list(x)for x in sorted(pred-obs)],'static_outcomes_not_predicted':[list(x)for x in sorted(pot-pred)],'minimum_full_predicted_coverage_case_count':roll[root]['minimum_full_coverage_case_count']if roll[root]else None}
  ok=bool(selection and actual)and len(actual)==len(selected)and all(r['status']=='VERIFIED_SELECTED_WHOLE_ROOT'for r in actual)
  status='VERIFIED_SELECTED_BUDGETED_CATALOG'if ok else'UNKNOWN_OR_CONFLICT'
  result={'ok':True,'schema':'bind.standard-multi-data-generic-catalog-v1','program':pin,'original_policy_sha256':s['gate']['spec_sha'],'original_gate_receipt_case_count':len(pcs),'whole_gate_reexecuted':False,'status':status,'predicted_whole_root_input_count':sum(r['status']=='PREDICTED_WHOLE_ROOT'for r in rows),'unknown_prediction_cases':[r['case_id']for r in rows if r['status']=='UNKNOWN'],'minimum_full_predicted_coverage_case_count':sum(x['minimum_full_coverage_case_count']for x in roll.values())if all(x is not None for x in roll.values())else None,'selection':selection,'selected_actual_cases':selected,'unselected_not_revalidated':[c['id']for c in pcs if c['id']not in selected],'coverage':coverage,'actual':actual,'prediction_sha256':ph,'independent_expected_control':'UNKNOWN_NOT_INDEPENDENTLY_APPROVED','runtime_type_or_slice_operands':'UNKNOWN_NOT_OBSERVED','publication':'NOT_PUBLISHED','approval_granted':False,'scope':'finite explicit catalogue only; unverified outcomes UNKNOWN, never global unreachability or whole Gate'};save(a.output/'standard-multi-data-generic-catalog.json',result);return result,0
 finally:ws.close()
