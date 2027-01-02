"""Explicit one-time review for an already verified adjacent move.
No ordinary commit authority, new persistent profile, or human signature claim.
"""
from pathlib import Path
import copy
from flat_profile import need,pin,sha,canon,file_sha
SCHEMA='bind-local-adjacent-flow-order-commit-review-v1'
def inputs(rows,digest,skip=None):
 return [{'path':str(q),'raw_sha256':digest(z[0]),'identity':list(z[1])}for q,z in sorted(rows.items(),key=lambda kv:str(kv[0]))if q!=skip]
def preview_identity(pv):
 return {'request':pv['request'],'candidate_source_sha256':pv['candidate_source_sha256'],'candidate_revision':pv['candidate_revision'],'preview_sha256':sha(pv),'preview_token':pv['preview_token'],'checked_receipt_sha256':pv['checked_receipt_sha256'],'identity_registry_sha256':sha(pv['identity_registry'])}
def review(s,pv,result,a,loc,pf,reqpath,req,rows,digest,next_guard,cli):
 q=result['order_repair'];p=q['proposal']
 need(q['status']=='UNIQUE_DETACHED_LOCAL_ADJACENT_FLOW_ORDER_REPAIR'and q['whole_original_gate_reexecuted']and p is not None and p['preview_sha256']==sha(pv)and p['base_program']==pin(s)and p['request']==pv['request']and p['candidate_source_sha256']==pv['candidate_source_sha256']and pv['status']=='checked_candidate_execution_pending'and type(pv['preview_token'])is str,'E_PENDING','unique actual complete independent flow proposal required')
 return {'schema':SCHEMA,'program':pin(s),'locator':str(loc),'local_pin':str(pf),'independent_reference':str(reqpath),'independent_reference_raw_sha256':digest(rows[reqpath][0]),'independent_reference_canonical_sha256':sha(req),'captured_inputs':inputs(rows,digest),'approved_spec_sha256':s['approved_spec_sha'],'base_gate_sha256':sha(s['gate']),'engine_pins_sha256':sha(s['engine_pins']),'locked_provenance_sha256':sha(s['relation_report']['library_lock_provenance']),'cli_sha256':file_sha(cli),'trace_limit':a.trace_limit,'budget':a.budget,'preview':preview_identity(pv),'candidate_checked_ir_sha256':p['candidate_checked_ir_sha256'],'original_gate_case_count':p['original_gate_case_count'],'proof_sha256':sha(result),'base_actual_sha256':sha(result['actual_cases']),'target_case_ids':[z['case_id']for z in result['actual_cases']],'candidate_gate_raw_sha256':p['original_gate_sha256'],'candidate_actual_sha256':sha(q['candidates'][1]['cases']),'next_pin':str(next_guard[0]),'next_pin_parent_identity':list(next_guard[1]),'approval_granted':False,'committed':False}
def prior_review(r,s,a,loc,pf,reqpath,req,rows,digest,reviewpath,next_guard,cli,baseline):
 fields={'schema','program','locator','local_pin','independent_reference','independent_reference_raw_sha256','independent_reference_canonical_sha256','captured_inputs','approved_spec_sha256','base_gate_sha256','engine_pins_sha256','locked_provenance_sha256','cli_sha256','trace_limit','budget','preview','candidate_checked_ir_sha256','original_gate_case_count','proof_sha256','base_actual_sha256','target_case_ids','candidate_gate_raw_sha256','candidate_actual_sha256','next_pin','next_pin_parent_identity','approval_granted','committed'}
 need(type(r)is dict and set(r)==fields and r['schema']==SCHEMA and r['approval_granted']is False and r['committed']is False,'E_INPUT','exact unaccepted reviewed flow proposal')
 need(r['program']==pin(s)and r['locator']==str(loc)and r['local_pin']==str(pf)and r['independent_reference']==str(reqpath)and r['independent_reference_raw_sha256']==digest(rows[reqpath][0])and r['independent_reference_canonical_sha256']==sha(req)and r['captured_inputs']==inputs(rows,digest,reviewpath),'E_STALE','reviewed current Pin/target/input identity differs')
 need(r['approved_spec_sha256']==s['approved_spec_sha']and r['base_gate_sha256']==sha(s['gate'])and r['engine_pins_sha256']==sha(s['engine_pins'])and r['locked_provenance_sha256']==sha(s['relation_report']['library_lock_provenance'])and r['cli_sha256']==file_sha(cli),'E_PIN','reviewed original authority differs')
 need(r['trace_limit']==a.trace_limit and r['budget']==a.budget and r['next_pin']==str(next_guard[0])and r['next_pin_parent_identity']==list(next_guard[1]),'E_PIN','reviewed execution and output scope differs')
 need(r['base_actual_sha256']==sha(baseline['actual_cases'])and r['target_case_ids']==[z['case_id']for z in baseline['actual_cases']]and baseline['status']=='CONFLICT','E_PENDING','reviewed complete original conflict not reproduced')
def commit_profile(base,repair,mods,flow,m,a,r,review_sha,policy,at,expected,ctx,out,watch):
 local=mods[1];ref,life,locks,direct,_,obs=flow;swap=mods[0]
 rq,earlier,later,reason=repair.select(base,ctx['t'],ctx['actual'],swap)
 need(reason is None and r['preview']['request']==rq,'E_PENDING','reviewed unique safe adjacent conflict not reproduced')
 # Independent current re-derivation; original writer will check again.
 class ReviewedCommit(local.LocalProfile):
  receipt_pins=None
  def verify_receipts(self):
   if self.receipt_pins is not None:need(all(ref.stamp(q,cap)==z for q,cap,z in self.receipt_pins),'E_STALE','exact writer flow replay receipts changed')
  def plan(self,s,req):
   watch();need(pin(s)==r['program']and req==rq,'E_STALE','exact reviewed adjacent commit base/request only')
   b,prep,pv=repair.plan(self,s,req,mods)
   need(preview_identity(pv)==r['preview']and prep['check']['checked_ir_sha256']==r['candidate_checked_ir_sha256'],'E_STALE','exact reviewed preview/source/identity differs')
   watch();return b,prep,pv
  def validate(self,s,b,prep,pv):
   watch()
   g,report=super().validate(s,b,prep,pv);watch()
   state,observed,tt,gp,cmap=repair.candidate_check(flow,a,self,s,b,prep,pv,g,ctx['policy'],ctx['rows'],ctx['by'],ctx['auth'],ctx['cases'],out,watch,m.prepare,m.checked_run_pair)
   need(state=='MATCH'and sha(observed)==r['candidate_actual_sha256']and tt['h']==r['candidate_checked_ir_sha256']and file_sha(gp)==r['candidate_gate_raw_sha256']and len(cmap)==r['original_gate_case_count'],'E_PENDING','whole original Gate and complete independently reviewed candidate flow not reproduced')
   evidence={'schema':'bind-local-adjacent-flow-commit-evidence-v1','review_raw_sha256':review_sha,'independent_reference_raw_sha256':r['independent_reference_raw_sha256'],'independent_reference_canonical_sha256':r['independent_reference_canonical_sha256'],'base_program':r['program'],'preview':r['preview'],'checked_ir_sha256':tt['h'],'original_gate_sha256':sha(g),'original_gate_case_count':len(cmap),'independent_cases':[{'case_id':z['case_id'],'status':z['status'],'source_trace_sha256':z['source_trace_sha256'],'ir_trace_sha256':z['ir_trace_sha256'],'actual_result_sha256':z['actual_result_sha256'],'retained_events':z['retained_events']}for z in observed],'all_inputs_proved':False}
   proof_files=[(gp,4*1024*1024)]
   for i in range(len(observed)):
    sub=out/('case-%02d'%i)
    proof_files.extend((sub/k,4*1024*1024)for k in ('observation.json','source.stdout','ir.stdout'))
   self.receipt_pins=[(q,cap,ref.stamp(q,cap))for q,cap in proof_files];self.verify_receipts()
   watch();return g,{**report,'flow_order_commit_evidence':evidence}
 return ReviewedCommit(policy,at,expected),rq
