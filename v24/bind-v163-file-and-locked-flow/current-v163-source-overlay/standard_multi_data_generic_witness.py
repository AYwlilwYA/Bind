"""Current approved concrete data roots, selected original cases only.
Frozen whole-root finite prediction from exact independent checker seeds;
real source/IR lifecycle verification, not a business-path approval.
"""
import tempfile
from pathlib import Path
from types import SimpleNamespace
from experiments.object_view import sha,canon,Error,need
from standard_goal_workflow import raw,save
import standard_multi_data_root_flow as md
import standard_multi_data_prefix_coverage as pref
import standard_checked_generic_concrete as model
PINS={'observer':'ca986e8e76c9e7051456f001f04feee5f135905a08e7fdd5ad4233ec33d17547','prefix':'8a9dbc1696db6a5e113c7e1b7ea27ada40d9272d28385cfd027b905bae47e5da'}
def register(subs):
 p=subs.add_parser('standard-multi-data-generic-witness',help='bounded whole-root prediction of selected original approved concrete cases using exact independently checked generic seeds, then actual source/IR control')
 for k in ('workspace','pin','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--case',action='append',required=True,help='original approved case ID (1..3 distinct)')
 p.add_argument('--max-static-steps',type=int,default=12000);p.add_argument('--trace-limit',type=int,default=16384)
def predicted_events(z,ir,ix):
 fs={f['id']:f for f in ir['functions']};out=[]
 for r in z['events']:
  a=r.copy()
  if r['kind']=='activation'and 'caller'in r:
   f=fs[r['caller']];i=f['code'][r['checked_call_pc']];a['call_node_id']=pref.node(ix,f['id'],i,'call')
  if r['kind']in ('branch','match'):
   f=fs[r['definition']];i=f['code'][r['pc']];a['node_id']=pref.node(ix,f['id'],i,r['kind'])
  out.append(a)
 return out
def actual_events(x):
 return [{k:v for k,v in r.items()if k in ('kind','definition','caller','checked_call_pc','call_node_id','pc','actual','successor_pc','node_id','exit')}for r in x['flow']['actual_lifecycle_events']]
def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(md.__file__)==PINS['observer']and raw(pref.__file__)==PINS['prefix'] and raw(model.__file__)=='da14d09ab510fd984f4a7c8f39ca368360e4c8d79aa8e25918dc38e65ed0c913','E_ENGINE','exact previous actual observer/anchor component')
 need(1<=len(a.case)<=3 and len(set(a.case))==len(a.case)and 1<=a.max_static_steps<=20000 and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded distinct case and trace/step budget')
 helper=Path(cli).resolve().parents[1]/'bind-v137-checked-generic-proof'/'checked-generic-proof';need(helper.is_file() and raw(helper)==model.HELPER,'E_ENGINE','exact independent checker projection tool')
 cfg=exact_config(a.workspace);pin=read_json(a.pin)
 ws=Workspace(cfg,write=False)
 try:
  import standard_multi_data_project as data
  need(raw(data.__file__)==md.PINS['data'],'E_ENGINE','exact concrete multi-data authority')
  md.data=data;s=ws.read(pin);tt=md.scope(ws,s);ix=pref.anchors(s);pcs=ws.impl.policy.doc['cases'];cases={c['id']:c for c in pcs};need(len(cases)==len(pcs)==len(s['gate']['cases'])<=48 and all(cid in cases and cases[cid]['entry']in tt for cid in a.case),'E_SCOPE','only exact original independently approved cases')
  need(not a.output.exists(),'E_OUTPUT','new private output directory');a.output.mkdir();pref.disk(a.output)
  plans=[]
  for n,cid in enumerate(a.case):
   pref.disk(a.output);c=cases[cid];root=c['entry']
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    t=md.transport(ws,s,tt[root],root,Path(td)/'checked');ir=t['ir'];q,p=model.checked_proof(helper,t['ip'],ir,t['h']);qh=raw(save(a.output/f'checker-proof-{n}.json',q))
    r={'case_id':cid,'root':root,'original_ir_sha256':t['h'],'input_sha256':sha(c['args']),'independent_expected_full_result_sha256':sha(c['expected']),'checker_proof_sha256':qh,'checker_positive_site_count':q['complete_positive_sites']}
    try:
     z=model.predict(ir,c['args'],p,a.max_static_steps);r.update(status='PREDICTED_WHOLE_ROOT',prediction=z,predicted_comparable_events=predicted_events(z,ir,ix))
    except (model.model.Unknown,KeyError,TypeError,ValueError,Error)as e:
     if isinstance(e,Error)and e.code!='E_SCOPE':raise
     r.update(status='UNKNOWN',reason=str(e))
    plans.append(r)
  plan=save(a.output/'frozen-prediction-before-runtime.json',{'program':pin,'plans':plans,'original_policy_sha256':s['gate']['spec_sha'],'scope':'exact selected original independently approved cases; static concrete prediction only before actual, no independent desired control path'})
  ph=raw(plan);actual=[]
  for n,pp in enumerate(plans):
   if pp['status']!='PREDICTED_WHOLE_ROOT':continue
   pref.disk(a.output);need(raw(plan)==ph,'E_PIN','frozen prediction changed');cid=pp['case_id'];c=cases[cid]
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    t=md.transport(ws,s,tt[c['entry']],c['entry'],Path(td)/'checked');need(t['h']==pp['original_ir_sha256'],'E_PIN','original checked forecast transport changed')
    dest=a.output/f'actual-{n}';x=md.actual(t,s,c,dest,SimpleNamespace(trace_limit=a.trace_limit,budget=1000000));hh=raw(save(dest/'actual-flow.json',x));z=pp['prediction']
    r={'case_id':cid,'actual_flow_sha256':hh,'actual_final_status':x['final_status'],'actual_flow_status':x['flow_status'],'status':'UNKNOWN','runtime_generic_witness':'UNKNOWN_NOT_OBSERVED','runtime_slice_operands':'UNKNOWN_NOT_OBSERVED'}
    if x['flow_status']=='OBSERVED_COMPLETE':
     ae=actual_events(x);r.update(actual_control_events=len(ae),actual_steps=x['actual_steps'],predicted_generic_activations=len(z['predicted_generic_frame_types']),predicted_slice_calls=z['predicted_slice_calls'])
     comparison=ae==pp['predicted_comparable_events']and z['steps']==x['actual_steps']and z['value']==x['actual_complete_typed_result']and x['actual_source_ir_agreement']
     r['status']='VERIFIED_SELECTED_ROOT'if comparison and x['final_status']=='MATCH'else'CONFLICT_INDEPENDENT_RESULT_OR_OBSERVED_PATH'
    actual.append(r)
  need(ws.read(pin)==s and raw(plan)==ph,'E_STALE','original authority or frozen prediction changed')
  ok=len(actual)==len(plans) and all(x['status']=='VERIFIED_SELECTED_ROOT'for x in actual)
  result={'ok':True,'schema':'bind.standard-multi-data-generic-witness-v1','program':pin,'status':'VERIFIED_SELECTED_WHOLE_ROOT_PREDICTIONS'if ok else'UNKNOWN_OR_CONFLICT','original_gate_receipt_case_count':len(pcs),'whole_gate_reexecuted':False,'selected_cases':a.case,'unselected_not_revalidated':[c['id']for c in pcs if c['id']not in a.case],'predicted_count':sum(x['status']=='PREDICTED_WHOLE_ROOT'for x in plans),'unknown_predictions':[{'case_id':x['case_id'],'reason':x['reason']}for x in plans if x['status']=='UNKNOWN'],'frozen_prediction_sha256':ph,'actual':actual,'independent_expected_control':'UNKNOWN_NOT_INDEPENDENTLY_APPROVED','runtime_type_or_slice_payload':'UNKNOWN_NOT_OBSERVED','publication':'NOT_PUBLISHED','approval_granted':False}
  save(a.output/'standard-multi-data-generic-witness.json',result);return result,0
 finally:ws.close()
