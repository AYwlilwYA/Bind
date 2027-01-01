"""Detached finite same-type formal leaf corrections on exact original concrete-data authority.
No source oracle, new approval, accepted snapshot, token migration or commit.
"""
import copy,itertools,tempfile
from pathlib import Path
from types import SimpleNamespace
from experiments.object_view import Error,need,sha,canon
from standard_goal_workflow import raw,save
import standard_multi_data_project as data
import standard_multi_data_root_flow as md
import standard_multi_data_prefix_coverage as pref
import standard_checked_generic_concrete as model
import standard_multi_data_generic_witness as witness
SCHEMA='bind.standard-multi-data-leaf-repair-v1'
PINS={'data':'a2d4fcb8298351304d8ca9f6b4e02fdf9fba285368551c8c3b3f30163709a995','observer':'ca986e8e76c9e7051456f001f04feee5f135905a08e7fdd5ad4233ec33d17547','prefix':'8a9dbc1696db6a5e113c7e1b7ea27ada40d9272d28385cfd027b905bae47e5da','model':'da14d09ab510fd984f4a7c8f39ca368360e4c8d79aa8e25918dc38e65ed0c913','witness':'123e71679cfb70c0d72ff563a219ed6b45958fd1c65e926933d421fb685d9a39'}
def prepare(root,entry,eng,rev,path):
 path.mkdir();ck=entry['check'];ir=entry['ir'];ih=sha(ir);sp=save(path/'source.json',entry['transport']);ip=save(path/'checked-ir.json',ir)
 need(sha(entry['transport'])==entry['source_sha256']==ck['source_sha256']and ih==ck['checked_ir_sha256']and ck['entry']==root and ck['revision']==rev,'E_PIN','real detached prepared candidate receipt')
 y,rc=md.prior.command(None,'check-ir',[eng.core,'check-ir',ip,'--expect-ir-sha',ih,'--revision',rev]);need(rc==0 and y and y.get('ok')and y['entry']==root and y['revision']==rev and y['checked_ir_sha256']==y['checked_ir_raw_sha256']==ih,'E_PIN','actual independent detached IR receipt')
 f=ir['functions'][ir['entry']];need(f['id']==root and ir['schema']==5 and not f['type_params']and f['exits']==['value']and md.typed.check_type(f['returns']),'E_SCOPE','exact closed root type')
 return {'sp':sp,'ip':ip,'core':eng.core,'root':root,'rev':rev,'h':ih,'s':sha(entry['transport']),'ir':ir,'type':f['returns'],'independent_check_receipt_sha256':sha(y)}
def invoke(ws,s,pin,req,out,trace_limit,max_witnesses,cli):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('data',data),('observer',md),('prefix',pref),('model',model),('witness',witness)]),'E_ENGINE','exact inherited original planner, checker model and observation')
 need(type(req)is dict and set(req)=={'schema','original_policy_sha256','bad_request','allowed_port_ids','catalog_case_ids','max_static_steps'}and req['schema']==SCHEMA,'E_INPUT','exact explicit bounded detached-leaf repair request')
 md.data=data;tt=md.scope(ws,s);eng=ws.impl.engine;profile=ws.impl.profile;g=s['gate'];need(req['original_policy_sha256']==s['approved_spec_sha']==g['spec_sha']==ws.impl.policy.hash,'E_PIN','exact independent approved policy')
 pcs=ws.impl.policy.doc['cases'];by={c['id']:c for c in pcs};ids=req['catalog_case_ids'];family=req['allowed_port_ids'];bad=req['bad_request'];budget=req['max_static_steps']
 need(type(ids)is list and 1<=len(ids)<=3 and all(type(i)is str and i in by for i in ids)and len(set(ids))==len(ids)and len(by)==len(pcs)==len(g['cases'])<=48,'E_SCOPE','exact independently approved selected cases')
 need(type(family)is list and len(family)==2 and all(type(i)is str for i in family)and len(set(family))==2 and type(budget)is int and 1<=budget<=20000,'E_INPUT','exact two same-type formal candidate refs and bounded steps')
 need(type(bad)is dict and set(bad)=={'op','node_id','old_node_sha','value'}and bad['op']=='standard_replace_leaf_v1'and type(bad['value'])is dict and set(bad['value'])=={'op','id'}and bad['value']['op']=='ref'and bad['value']['id']in family,'E_SCOPE','only an explicit original safe leaf ref request')
 reg=s['relation_report']['identity_registry'];need(type(bad['node_id'])is str and type(bad['old_node_sha'])is str,'E_INPUT','exact stable leaf identity');loc=reg['live'].get(bad['node_id']);need(loc and loc['kind']=='expr','E_STALE','exact original live leaf')
 owner=loc['definition_id'];old=data.base.canon_node(s,bad['node_id']);ds=data.base.defs_raw(s['source']);ports=ds[owner]['ports']
 need(type(old)is dict and set(old)=={'op','id'}and old['op']=='ref'and sha(old)==bad['old_node_sha']and old['id']in family and old!=bad['value'],'E_STALE','explicit different current formal leaf draft')
 need(all(p in ports for p in family)and ports[family[0]]['type']==ports[family[1]]['type'],'E_TYPE','two exact same-type existing formal PortIDs of same owner')
 helper=Path(cli).resolve().parents[1]/'bind-v137-checked-generic-proof'/'checked-generic-proof';need(helper.is_file()and raw(helper)==model.HELPER,'E_ENGINE','exact independent checker proof projection')
 need(not out.exists(),'E_OUTPUT','new detached private evidence');out.mkdir();pref.disk(out)
 result={'ok':True,'schema':SCHEMA,'program':pin,'original_policy_sha256':g['spec_sha'],'original_gate_receipt_case_count':len(pcs),'proposal':None,'whole_original_gate_reexecuted':False,'status':'UNKNOWN','reason':None,'publication':'NOT_PUBLISHED','approval_granted':False,'expected_control_path':'UNKNOWN_NOT_INDEPENDENTLY_APPROVED','candidates':[],'actual_gate_receipts':[]}
 plans=[];prepared=[]
 if len(ids)>max_witnesses:
  result['reason']='selected witness budget insufficient';save(out/'standard-multi-data-leaf-repair.json',result);return result,0
 for n,pid in enumerate(family):
  pref.disk(out);rq={**bad,'value':{'op':'ref','id':pid}};b,p,report=profile.plan(s,rq);rh=raw(save(out/f'original-preview-{n}.json',report));need(report['status']=='checked_candidate_execution_pending'and report['runtime_cases']=='not_run_in_preview'and report['approved_spec_sha256']==g['spec_sha']and report['candidate_source_sha256']==sha(b)and report['change']['preserved_node_identity']and not report['change']['allocated_node_ids']and report['identity_registry']==reg,'E_SCOPE','only original safe stable leaf preview, no external owner changes')
  data.approval.require_approved(p['impact']);need(p['revision']==s['revision']+1 and set(p['entries'])==set(tt),'E_PIN','original prepared multi-root candidate scope')
  expected=copy.deepcopy(s['source']);k=data.base.defs_raw(expected)[owner];path=loc['path']
  for t in path[:-1]:k=k[t]
  k[path[-1]]=rq['value'];need(b==expected,'E_DIFF','candidate is only exact stable formal leaf replacement')
  # Only actual projection data, not a fabricated accepted snapshot or Gate.
  ctx={'source':b,'relation_report':{'identity_registry':report['identity_registry']}};ix=pref.anchors(ctx);rows=[];entries={}
  with tempfile.TemporaryDirectory(dir=out)as tmp:
   for j,(root,e)in enumerate(p['entries'].items()):
    t=prepare(root,e,eng,p['revision'],Path(tmp)/str(j));entries[root]={'checked_ir_sha256':t['h'],'transport_source_sha256':t['s'],'same_original_checked_ir':t['h']==g['multi_entry']['entries'][root]['checked_ir_sha256'],'independent_check_receipt_sha256':t['independent_check_receipt_sha256']}
    selected=[by[i]for i in ids if by[i]['entry']==root]
    if not selected:continue
    q,proof=model.checked_proof(helper,t['ip'],t['ir'],t['h']);qh=raw(save(out/f'proof-{n}-{j}.json',q))
    for c in selected:
     row={'case_id':c['id'],'root':root,'checked_ir_sha256':t['h'],'input_sha256':sha(c['args']),'independent_expected_sha256':sha(c['expected']),'checker_proof_sha256':qh,'status':'UNKNOWN'}
     try:
      z=model.predict(t['ir'],c['args'],proof,budget);row.update(status='PREDICTED',predicted_value=z['value'],predicted_steps=z['steps'],predicted_events=witness.predicted_events(z,t['ir'],ix))
     except (model.model.Unknown,KeyError,TypeError,ValueError,Error)as ex:
      if isinstance(ex,Error)and ex.code!='E_SCOPE':raise
      row['reason']=str(ex)
     rows.append(row)
  plans.append({'candidate':n,'value':pid,'candidate_source_sha256':sha(b),'read_only_preview_sha256':rh,'entries':entries,'predictions':rows});prepared.append((b,p,ctx,rq))
 ph=raw(save(out/'frozen-predictions-before-runtime.json',{'program':pin,'original_policy_sha256':g['spec_sha'],'explicit_request':req,'plans':plans,'scope':'detached finite candidate predictions, no execution/approval'}));result['frozen_prediction_sha256']=ph
 for pp,(b,p,ctx,rq)in zip(plans,prepared):
  row={'candidate':pp['candidate'],'value':pp['value'],'cases':[],'status':'UNKNOWN'}
  for z in pp['predictions']:
   if z['status']!='PREDICTED':row['cases'].append({'case_id':z['case_id'],'status':'UNKNOWN','reason':z.get('reason')});continue
   pref.disk(out);need(raw(out/'frozen-predictions-before-runtime.json')==ph,'E_PIN','frozen prediction changed');c=by[z['case_id']];root=c['entry']
   with tempfile.TemporaryDirectory(dir=out)as tmp:
    t=prepare(root,p['entries'][root],eng,p['revision'],Path(tmp)/'checked');need(t['h']==z['checked_ir_sha256'],'E_PIN','exact frozen candidate IR')
    dest=out/f'actual-{pp["candidate"]}-{len(row["cases"])}';x=md.actual(t,ctx,c,dest,SimpleNamespace(trace_limit=trace_limit,budget=1000000));hh=raw(save(dest/'actual-flow.json',x));a={'case_id':c['id'],'status':'UNKNOWN','actual_flow_sha256':hh,'full_independent_result':x['final_status'],'flow_status':x['flow_status']}
    if x['flow_status']=='OBSERVED_COMPLETE'and x['actual_source_ir_agreement']and witness.actual_events(x)==z['predicted_events']and x['actual_steps']==z['predicted_steps']and x['actual_complete_typed_result']==z['predicted_value']:a.update(status=x['final_status'],actual_steps=x['actual_steps'],actual_control_events=len(z['predicted_events']))
    row['cases'].append(a)
  if all(x['status'] in ('MATCH','CONFLICT')for x in row['cases'])and len(row['cases'])==len(ids):row['status']='MATCH'if all(x['status']=='MATCH'for x in row['cases'])else'CONFLICT'
  result['candidates'].append(row)
 winners=[r['candidate']for r in result['candidates']if r['status']=='MATCH'];badrow=next(r for r in result['candidates']if r['value']==bad['value']['id']);result['selected_case_survivors']=winners
 if len(winners)!=1 or badrow['status']!='CONFLICT' or any(r['status']=='UNKNOWN'for r in result['candidates']):result['reason']='selected independent cases ambiguous, not diagnostic of explicit bad draft, or incomplete evidence'
 else:
  # Both explicitly finite type-legal candidates receive the *original* read-only Gate.
  # The original Gate may stop immediately on a proven failed case.
  for n,(b,p,ctx,rq)in enumerate(prepared):
   pref.disk(out);need(raw(out/'frozen-predictions-before-runtime.json')==ph and ws.read(pin)==s,'E_STALE','original authority or plan changed')
   try:
    gt=eng.verify(b,p);need(gt['status']=='tested'and gt['program_sha']==sha(b)and gt['spec_sha']==g['spec_sha']and gt['pins']==eng.pins and [x['id']for x in gt['cases']]==[c['id']for c in pcs] and all(r['expected_sha256']==r['actual_sha256']==sha(c['expected'])for r,c in zip(gt['cases'],pcs)),'E_EVIDENCE','original all-case detached gate receipt')
    hh=raw(save(out/f'full-original-gate-{n}.json',gt));result['actual_gate_receipts'].append({'candidate':n,'status':'TESTED_ALL_ORIGINAL_CASES','actual_case_count':len(gt['cases']),'gate_sha256':hh})
   except data.Error as ex:
    if ex.code!='E_VALIDATOR':raise
    evidence=getattr(ex,'evidence',{});need(evidence.get('candidate_source_sha256')==sha(b)and evidence.get('case')in by and evidence.get('expected')==by[evidence['case']]['expected']and evidence.get('actual')!=evidence.get('expected'),'E_EVIDENCE','actual original independent rejection evidence')
    hh=raw(save(out/f'original-gate-refusal-{n}.json',{'code':ex.code,'evidence':evidence}));result['actual_gate_receipts'].append({'candidate':n,'status':'ORIGINAL_GATE_REFUSED','case_id':evidence['case'],'gate_sha256':hh,'complete_case_count_claimed':False})
  passed=[r['candidate']for r in result['actual_gate_receipts']if r['status']=='TESTED_ALL_ORIGINAL_CASES'];result['whole_original_gate_reexecuted']=len(passed)>0
  if passed==winners and len(result['actual_gate_receipts'])==len(prepared):
   n=passed[0];b,p,_,rq=prepared[n];result.update(status='UNIQUE_VERIFIED_FINITE_DRAFT_CORRECTION',proposal={'corrected_detached_request':rq,'candidate_source_sha256':sha(b),'base_program':pin,'already_equal_to_current_accepted_source':sha(b)==sha(s['source']),'purpose':'correct the explicit rejected/detached draft only; normal fresh preview and explicit approval/Gate/CAS still required for any actual change; no commit needed if accepted source already identical'})
  else:result['reason']='original all-case Gate did not establish same unique selected candidate'
 need(ws.read(pin)==s and raw(out/'frozen-predictions-before-runtime.json')==ph,'E_STALE','original accepted authority or prediction changed');save(out/'standard-multi-data-leaf-repair.json',result);return result,0
