"""Finite independently approved catalogue selection to distinguish two detached candidate refs.
No new input approval, corrective proposal, Gate rerun, or publication.
"""
import copy,tempfile
from pathlib import Path
from types import SimpleNamespace
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw,save
import standard_multi_data_root_flow as md
import standard_multi_data_prefix_coverage as pref
import standard_checked_generic_concrete as model
import standard_multi_data_generic_witness as witness
SCHEMA='bind.standard-multi-data-distinguishing-witness-v1'
PINS={'observer':'643130507e36b8dba9d30db01cd776e28c24f9eedb415a1c664b97c3c2efd10a','prefix':'92fe54acb36f15b23d1becf7e9488a66e25f2e222d347f228fe9626b67afd228','model':'da14d09ab510fd984f4a7c8f39ca368360e4c8d79aa8e25918dc38e65ed0c913','witness':'678330a9bd52b4da2ed06d65880e1a2a71acb74c2471b3a0305f8e48d6488f92','detached':'7cfc3be92a2aa3096b357d3057712174d5da71ea3cb6e796a5c83020ec677479'}
def register(subs):
 p=subs.add_parser('standard-multi-data-distinguishing-witness',help='predict a minimum new distinguishing original-approved input across two explicit detached same-type candidates, then actual check; no repair/commit')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--max-actual-cases',type=int,default=2)
def invoke(a,Workspace,exact_config,read_json,cli):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('observer',md),('prefix',pref),('model',model),('witness',witness)]),'E_ENGINE','exact original checked model')
 req=read_json(a.request);rh=raw(a.request);need(rh==a.request_sha256 and type(req)is dict and set(req)=={'schema','original_policy_sha256','bad_request','allowed_port_ids','domain_case_ids','seed_case_id','max_static_steps'}and req['schema']==SCHEMA,'E_INPUT','explicit bounded original catalogue and candidate family')
 ids=req['domain_case_ids'];seed=req['seed_case_id'];family=req['allowed_port_ids'];bad=req['bad_request'];budget=req['max_static_steps']
 need(type(ids)is list and 1<=len(ids)<=36 and all(type(i)is str for i in ids)and len(set(ids))==len(ids)and type(seed)is str and seed in ids and type(family)is list and len(family)==2 and all(type(x)is str for x in family)and len(set(family))==2 and type(budget)is int and 1<=budget<=20000 and 1<=a.trace_limit<=16384 and 0<=a.max_actual_cases<=2,'E_RESOURCE','explicit finite two-candidate domain and budgets')
 need(not a.output.exists(),'E_OUTPUT','new private evidence');a.output.mkdir();pref.disk(a.output)
 out={'ok':True,'schema':SCHEMA,'status':'UNKNOWN','reason':None,'suggestion':None,'proposal':None,'publication':'NOT_PUBLISHED','approval_granted':False,'whole_original_gate_reexecuted':False,'actual':[]}
 def done(reason=None):
  out['reason']=reason;save(a.output/'witness.json',out);return out,0
 if a.max_actual_cases<2:return done('need both seed and one new distinguishing case execution budget')
 cfg=exact_config(a.workspace);pin=read_json(a.pin);ws=Workspace(cfg,write=False)
 try:
  import standard_multi_data_project as data
  import standard_multi_data_leaf_repair as detached
  need(raw(data.__file__)==md.PINS['data']and raw(detached.__file__)==PINS['detached'],'E_ENGINE','exact original detached proof and authority');md.data=data;s=ws.read(pin);tt=md.scope(ws,s);g=s['gate'];eng=ws.impl.engine;need(req['original_policy_sha256']==s['approved_spec_sha']==g['spec_sha']==ws.impl.policy.hash,'E_PIN','exact original independent policy')
  pcs={x['id']:x for x in ws.impl.policy.doc['cases']};need(len(pcs)==len(g['cases']) and all(i in pcs for i in ids),'E_SCOPE','only original approved domain case IDs')
  need(type(bad)is dict and set(bad)=={'op','node_id','old_node_sha','value'}and bad['op']=='standard_replace_leaf_v1'and type(bad['value'])is dict and set(bad['value'])=={'op','id'}and bad['value']['op']=='ref'and bad['value']['id']in family,'E_SCOPE','explicit original leaf ref family')
  reg=s['relation_report']['identity_registry'];loc=reg['live'].get(bad['node_id']);need(loc and loc['kind']=='expr','E_STALE','exact original node');owner=loc['definition_id'];old=data.base.canon_node(s,bad['node_id']);ports=data.base.defs_raw(s['source'])[owner]['ports'];need(type(old)is dict and set(old)=={'op','id'} and old['op']=='ref' and sha(old)==bad['old_node_sha']and old['id']in family and old!=bad['value'],'E_STALE','exact different current formal leaf');need(all(p in ports for p in family)and ports[family[0]]['type']==ports[family[1]]['type'],'E_TYPE','two exact same-type existing owner ports')
  helper=Path(cli).resolve().parents[1]/'bind-v137-checked-generic-proof'/'checked-generic-proof';need(helper.is_file()and raw(helper)==model.HELPER,'E_ENGINE','exact independent checker proof helper')
  matrix={i:[]for i in ids};details={};plans=[];prepared=[]
  for n,pid in enumerate(family):
   rq={**bad,'value':{'op':'ref','id':pid}};b,p,report=ws.impl.profile.plan(s,rq);data.approval.require_approved(p['impact'])
   need(report['status']=='checked_candidate_execution_pending'and report['approved_spec_sha256']==g['spec_sha']and report['candidate_source_sha256']==sha(b)and report['change']['preserved_node_identity']and not report['change']['allocated_node_ids']and report['identity_registry']==reg,'E_SCOPE','original stable leaf preview exact')
   exp=copy.deepcopy(s['source']);q=data.base.defs_raw(exp)[owner]
   for k in loc['path'][:-1]:q=q[k]
   q[loc['path'][-1]]=rq['value'];need(b==exp,'E_DIFF','only exact formal leaf replacement')
   ctx={'source':b,'relation_report':{'identity_registry':reg}};ix=pref.anchors(ctx);roots={}
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    for j,root in enumerate(tt):
     chosen=[i for i in ids if pcs[i]['entry']==root]
     if not chosen:continue
     pref.disk(a.output);t=detached.prepare(root,p['entries'][root],eng,p['revision'],Path(td)/str(j));q,proof=model.checked_proof(helper,t['ip'],t['ir'],t['h']);qh=raw(save(a.output/f'checker-proof-{n}-{j}.json',q));roots[root]={'ir_sha256':t['h'],'proof_sha256':qh}
     for i in chosen:
      c=pcs[i];z={'candidate':n,'status':'UNKNOWN','entry':root,'input_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'checked_ir_sha256':t['h']}
      try:
       r=model.predict(t['ir'],c['args'],proof,budget);ev=witness.predicted_events(r,t['ir'],ix);match=canon(r['value'])==canon(c['expected']);z.update(status='PREDICTED_MATCH'if match else'PREDICTED_CONFLICT',value_sha256=sha(r['value']),events_sha256=sha(ev),steps=r['steps']);details[(n,i)]={'value':r['value'],'events':ev,'steps':r['steps']}
      except (model.model.Unknown,KeyError,TypeError,ValueError,Error)as ex:
       if isinstance(ex,Error)and ex.code!='E_SCOPE':raise
       z['reason']=str(ex)
      matrix[i].append(z)
   plans.append({'candidate':n,'port_id':pid,'candidate_source_sha256':sha(b),'preview_sha256':sha(report),'roots':roots});prepared.append((b,p,ctx))
  states=lambda i:sorted(z['status']for z in matrix[i])
  seed_ambiguous=states(seed)==['PREDICTED_MATCH','PREDICTED_MATCH']
  eligible=[i for i in ids if i!=seed and states(i)==['PREDICTED_CONFLICT','PREDICTED_MATCH']]
  complete=all(len(matrix[i])==2 and all(z['status']!='UNKNOWN'for z in matrix[i])for i in ids)
  # Fail closed on incomplete catalogue: no minimum claim with unknown lower-cost rows.
  metric=lambda i:len(canon(pcs[i]['args']));chosen=None;ties=[]
  if complete and seed_ambiguous and eligible:
   minimum=min(map(metric,eligible));ties=sorted(i for i in eligible if metric(i)==minimum);chosen=ties[0]
  selected=[seed,chosen]if chosen else []
  freeze={'program':pin,'request_sha256':rh,'original_policy_sha256':g['spec_sha'],'plans':plans,'prediction_matrix':matrix,'seed':seed,'predicted_seed_ambiguous':seed_ambiguous,'complete_catalogue_predictions':complete,'distinguishing_case_ids':eligible,'selected_new_case_id':chosen,'equal_minimum_input_byte_ties':ties,'selected_predictions':{i:[details[(n,i)]for n in (0,1)]for i in selected},'metric':'fewest new cases (one), then minimum canonical input JSON byte length, then stable case ID; explicit catalogue only'}
  ph=raw(save(a.output/'frozen-prediction-before-runtime.json',freeze));out.update(frozen_plan_sha256=ph,predicted_catalogue_size=len(ids),predicted_complete=complete,predicted_distinguishing_count=len(eligible),selected_case_ids=selected,minimum_ties=ties)
  if not chosen:
   need(ws.read(pin)==s and raw(a.request)==rh,'E_STALE','original project or request changed')
   return done('no complete independently distinguishing minimum within supplied domain or seed not ambiguous')
  for n,(b,p,ctx) in enumerate(prepared):
   for i in selected:
    pref.disk(a.output);need(raw(a.output/'frozen-prediction-before-runtime.json')==ph,'E_PIN','frozen predictions changed');c=pcs[i];root=c['entry']
    with tempfile.TemporaryDirectory(dir=a.output)as td:
     t=detached.prepare(root,p['entries'][root],eng,p['revision'],Path(td)/'checked');need(t['h']==plans[n]['roots'][root]['ir_sha256'],'E_PIN','exact frozen checked candidate')
     dest=a.output/f'actual-{n}-{i}';r=md.actual(t,ctx,c,dest,SimpleNamespace(trace_limit=a.trace_limit,budget=1000000));hh=raw(save(dest/'actual-flow.json',r));z=details[(n,i)];row={'candidate':n,'case_id':i,'status':'UNKNOWN','actual_goal_result':r['final_status'],'actual_flow_status':r['flow_status'],'actual_flow_sha256':hh}
     if r['flow_status']=='OBSERVED_COMPLETE'and r['actual_source_ir_agreement']and witness.actual_events(r)==z['events']and r['actual_steps']==z['steps']and canon(r['actual_complete_typed_result'])==canon(z['value']):row['status']=r['final_status']
     out['actual'].append(row)
  need(ws.read(pin)==s and raw(a.request)==rh and raw(a.output/'frozen-prediction-before-runtime.json')==ph,'E_STALE','original authority or frozen prediction changed')
  obs=lambda i:sorted(z['status']for z in out['actual']if z['case_id']==i)
  if obs(seed)==['MATCH','MATCH']and obs(chosen)==['CONFLICT','MATCH']:
   out.update(status='VERIFIED_MINIMUM_DISTINGUISHING_ORIGINAL_CASE',suggestion={'case_id':chosen,'root':pcs[chosen]['entry'],'input':pcs[chosen]['args'],'independent_original_expected':pcs[chosen]['expected'],'canonical_input_bytes':metric(chosen),'scope':'already original approved input; new only relative to weak selected seed. No new approval, no full Gate, no repair proposal.'})
   return done()
  return done('actual trace/result incomplete or did not confirm frozen distinction')
 finally:ws.close()
