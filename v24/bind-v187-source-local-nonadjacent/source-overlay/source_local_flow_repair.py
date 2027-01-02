"""Read-only adjacent local call-order repair; existing GraphMove and Gate.
No new persistent profile or authority. Ordinary preview only.
"""
from pathlib import Path
import copy,importlib
from flat_profile import need,pin,sha,canon,file_sha
PINS={
 'bounded_nonadjacent_call_swap.py':'675f7ccc66b775ab10f5de157197987d6d6b26b6428d4a1b73710fb4e11df0fa',
 'ordinary_locked_call_swap.py':'6c57e602d600f5cd80514f06aab683f6c8d455943aa83ee9efbe8bb32a9f1098',
 'standard_graph_move.py':'78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433',
 'standard_signature_lifecycle.py':'5052a1b241ab12e7d79e1f3c8acd749f17c0dd2cc264cd88a33bbbf4e64fb5c2',
 'source_local_locked.py':'874e319637bd6705273df9684c06b203b9d0adf434728cf45327c0ac4cd4c9f8',
}
OP='standard_statement_move_v1'
def load(here,captured,digest):
 need(all(here/n in captured and digest(captured[here/n][0])==h for n,h in PINS.items()),'E_ENGINE','exact captured existing GraphMove and local planner components')
 mods={n:importlib.import_module(n[:-3])for n in PINS}
 need(all(Path(m.__file__).absolute()==here/n and (here/n).resolve()==here/n and file_sha(here/n)==PINS[n]for n,m in mods.items()),'E_ENGINE','exact imported existing GraphMove and local components')
 swap=mods['ordinary_locked_call_swap.py'];local=mods['source_local_locked.py'];need(swap.original_components()is mods['standard_graph_move.py'],'E_ENGINE','exact original lexical move chain')
 nonadjacent=mods['bounded_nonadjacent_call_swap.py'];need(nonadjacent.original_components()is mods['standard_graph_move.py'],'E_ENGINE','exact original nonadjacent lexical move chain')
 return swap,local,nonadjacent
def plan(profile,s,req,mods):
 swap,local=mods[:2]
 profile.verify_snapshot(s);engine=profile.engine;engine.verify_pins()
 # Exact original adjacent derive, with genuine local execution engine
 # instead of the fixed official engine used by swap.plan.
 need(type(engine)is local.LocalEngine and s['engine_pins']==engine.pins,'E_ENGINE','exact original attested local locked engine')
 proof=swap.scope(s);tr=engine.call(engine.lower(s['source']),s['revision'],'translate')
 need(tr['checked_ir_sha256']==sha(tr['ir'])==s['gate']['checked']['checked_ir_sha256'],'E_PIN','exact original checked source/IR')
 b,r,c=swap.derive(s,req,tr['ir']);rev=s['revision']+1
 prep=engine.prepare(b,rev);tt=engine.call(engine.lower(b),rev,'translate')
 need(tt['checked_ir_sha256']==sha(tt['ir'])==prep['check']['checked_ir_sha256'],'E_PIN','actual original checker for candidate')
 old={q['id']:q for q in tr['ir']['functions']};new={q['id']:q for q in tt['ir']['functions']}
 need(set(old)==set(new)and all(canon(old[k])==canon(new[k])for k in old if k!=c['definition_id']),'E_DIFF','other checked functions unchanged')
 report={'schema':'bind-flat-preview-v1','editor_profile':s['relation_report']['editor_profile'],'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':rev,'change':c,'approval_impact':prep['impact'],'checked_receipt_sha256':sha(prep['check']),'engine_pins':engine.pins,'approved_spec_sha256':profile.policy.hash,'status':'needs_reapproval'if prep['impact']['pending_approval']else'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'library_lock_provenance':copy.deepcopy(proof),'locked_call_swap_editor_sha256':file_sha(Path(swap.__file__)),'source_local_order_preview_only':True}
 report['preview_token']=None if prep['impact']['pending_approval']else sha(report)
 return b,prep,report
def preview_profile(policy,attestation,expected,mods):
 local=mods[1]
 class PreviewOnly(local.LocalProfile):
  def plan(self,s,req):
   need(req.get('op')==OP,'E_SCOPE','exact existing adjacent statement move preview only')
   return plan(self,s,req,mods)
 return PreviewOnly(policy,attestation,expected)
def propose_adjacent(flow,mods,a,profile,s,p,t,cases,actual,policy,rows,by,auth,out,watch,flow_adapter_prepare,flow_adapter_checked):
 ref,life,locks,direct,local,obs=flow
 swap=mods[0]
 base={'status':'UNKNOWN','reason':None,'proposal':None,'candidates':[],'whole_original_gate_reexecuted':False,'approval_granted':False,'database_write':False,'publication':'NOT_PUBLISHED'}
 def stop(reason):return {**base,'reason':reason}
 rq,earlier,later,reason=select(s,t,actual,swap)
 if reason is not None:return stop(reason)
 out.mkdir(mode=0o700);f=obs.save(out/'family-before-runtime.json',{'base_program':p,'actual_earlier_call':earlier,'required_earlier_call':later,'request':rq,'finite_family':'retain or move one immediately adjacent safe app call','original_policy_sha256':s['approved_spec_sha'],'independent_reference_raw_sha256':a.request_sha256})
 fh=file_sha(f)
 def again():
  watch();need(file_sha(f)==fh,'E_STALE','frozen finite family changed')
 base['candidates'].append({'kind':'RETAIN_CURRENT','status':'CONFLICT'})
 again();b,prep,pv=plan(profile,s,rq,mods);profile.require_ready(pv,pv['preview_token']);again()
 proof=s['relation_report']['library_lock_provenance'];old=s['gate'];reg=pv['identity_registry']
 need(pv['program']==p and pv['request']==rq and pv['candidate_source_sha256']==sha(b)and pv['library_lock_provenance']==proof and pv['engine_pins']==old['pins']and pv['approved_spec_sha256']==old['spec_sha'],'E_PIN','exact original local candidate preview authority')
 q=out/'candidate';q.mkdir(mode=0o700);obs.save(q/'original-preview.json',pv);obs.save(q/'detached-source.json',b)
 try:g,_=profile.validate(s,b,prep,pv);again()
 except Exception as e:
  if getattr(e,'code',None)!='E_VALIDATOR':raise
  if getattr(e,'evidence',None)is not None:obs.save(q/'original-gate-refusal.json',e.evidence)
  base['candidates'].append({'kind':'DETACHED_NOT_APPROVED','status':'GATE_REJECTED','reason':str(e),'request':rq})
  return stop('original independent Gate refused exact statement move')
 state,observed,tt,gp,cmap=candidate_check(flow,a,profile,s,b,prep,pv,g,policy,rows,by,auth,cases,q,again,flow_adapter_prepare,flow_adapter_checked)
 base['whole_original_gate_reexecuted']=True
 base['candidates'].append({'kind':'DETACHED_NOT_APPROVED','status':state,'cases':observed,'request':rq,'candidate_source_sha256':sha(b),'candidate_checked_ir_sha256':tt['h'],'original_gate_sha256':file_sha(gp),'original_gate_case_count':len(cmap),'preview_sha256':sha(pv)})
 again()
 if state!='MATCH':return stop('no uniquely matched complete original Gate and independent call-order candidate')
 return {**base,'status':'UNIQUE_DETACHED_LOCAL_ADJACENT_FLOW_ORDER_REPAIR','proposal':{'base_program':p,'request':rq,'candidate_source_sha256':sha(b),'candidate_checked_ir_sha256':tt['h'],'original_gate_sha256':file_sha(gp),'original_gate_case_count':len(cmap),'preview_sha256':sha(pv),'candidate_authority':'NOT_APPROVED_NOT_ACCEPTED','publication':'NOT_PUBLISHED','next':'Replay ordinary source-local preview with exactly this request and current Pin; commit not admitted by this route.'}}

def select(s,t,actual,swap):
 pairs=set()
 for x in actual:
  if x.get('complete_validated_lifecycle')is not True or x.get('actual_source_ir_agreement')is not True or x.get('original_gate_case_result_verified')is not True or any(q['status']!='MATCH'for q in x['occurrence_reference']):return None,None,None,'complete independently selected actual occurrences required'
  if any(q['status']not in ('MATCH','CONFLICT')for q in x['relation_reference']):return None,None,None,'unresolved independent order'
  for q in x['relation_reference']:
   if q['status']=='CONFLICT':
    if q.get('same_direct_parent')is not True or q['left_return_seq']<q['right_activation_seq']:return None,None,None,'not exact same-parent reversed return-before-activation'
    pairs.add((q['to'],q['from']))
 if len(pairs)!=1:return None,None,None,'no unique independently required reversed app pair'
 earlier,later=next(iter(pairs))
 try:
  rq=swap.request_for_sites(s,earlier,later)
  swap.derive(s,rq,t['ir'])
 except Exception as e:
  if getattr(e,'code',None) not in ('E_SCOPE','E_EDIT'):raise
  return None,None,None,'existing adjacent locked statement move safety subset refused: '+str(e)
 return rq,earlier,later,None

def candidate_check(flow,a,profile,s,b,prep,pv,g,policy,rows,by,auth,cases,q,again,flow_adapter_prepare,flow_adapter_checked):
 ref,life,locks,direct,local,obs=flow
 old=s['gate'];reg=pv['identity_registry']
 need(g['status']=='tested'and g['program_sha']==sha(b)and g['spec_sha']==old['spec_sha']and g['pins']==old['pins']and g['checked']==prep['check']and g['projection']==prep['projection']and len(g['cases'])==len(policy),'E_EVIDENCE','actual full original candidate Gate')
 cmap={}
 for (cid,(x,y)),z in zip(policy.items(),g['cases']):
  need(cid==z['id']and x['entry']==z['entry']and z['args_sha256']==y['args_sha256']==sha(x['args'])and z['actual_sha256']==z['expected_sha256']==y['expected_sha256']==sha(x['expected'])==sha(z['actual']['value']),'E_EVIDENCE','exact candidate full original Gate values')
  cmap[cid]=(x,z)
 gp=obs.save(q/'full-original-gate.json',g)
 ss={**s,'source':b,'revision':pv['candidate_revision'],'gate':g,'relation_report':{**s['relation_report'],'identity_registry':reg}}
 tt=flow_adapter_prepare(profile,ss,q/'checked',obs,again)
 cr,cp,cb=ref.catalog(ss,tt['ir'],auth)
 stable=lambda z:{k:v for k,v in z.items()if k not in ('checked_pc','source_path')}
 need(cb==by and set(cr)==set(rows)and all(stable(cr[n])==stable(rows[n])for n in rows),'E_DIFF','original stable callsite identities, content and module ownership preserved')
 observed=[]
 for i,(cid,oc,re)in enumerate(cases):
  x,y=cmap[cid];dest=q/('case-%02d'%i)
  z=ref.observe(tt,x,y,oc,re,cp,cb,auth,dest,a,life,again)
  flow_adapter_checked(ref,z,y,dest,obs)
  z['case_id']=cid;obs.save(dest/'observation.json',z);observed.append(z);again()
 state='MATCH'if all(z['status']=='MATCH'and z.get('complete_validated_lifecycle')is True and z.get('actual_source_ir_agreement')is True and z.get('original_gate_case_result_verified')is True for z in observed)else'CONFLICT'if all(z['status']in ('MATCH','CONFLICT')and z.get('complete_validated_lifecycle')is True for z in observed)else'UNKNOWN'
 return state,observed,tt,gp,cmap

def propose(flow,mods,a,profile,s,p,t,cases,actual,policy,rows,by,auth,out,watch,flow_adapter_prepare,flow_adapter_checked):
 # Adjacent candidate/publication schema and explicit existing commit guard remain exact.
 r,_,_,reason=select(s,t,actual,mods[0])
 if reason is None:
  return propose_adjacent(flow,mods,a,profile,s,p,t,cases,actual,policy,rows,by,auth,out,watch,flow_adapter_prepare,flow_adapter_checked)
 ref,life,locks,direct,local,obs=flow
 nonadj=mods[2]
 base={'status':'UNKNOWN','reason':None,'proposal':None,'candidates':[],'whole_original_gate_reexecuted':False,'approval_granted':False,'database_write':False,'publication':'NOT_PUBLISHED'}
 def stop(why):return {**base,'reason':why}
 pairs=set()
 for x in actual:
  if x.get('complete_validated_lifecycle')is not True or x.get('actual_source_ir_agreement')is not True or x.get('original_gate_case_result_verified')is not True or any(q['status']!='MATCH'for q in x['occurrence_reference']):return stop('complete independently selected actual occurrences required')
  if any(q['status']not in ('MATCH','CONFLICT')for q in x['relation_reference']):return stop('unresolved independent order')
  for q in x['relation_reference']:
   if q['status']=='CONFLICT':
    if q.get('same_direct_parent')is not True or q['left_return_seq']<q['right_activation_seq']:return stop('not exact same-parent reversed return-before-activation')
    pairs.add((q['to'],q['from']))
 if len(pairs)!=1:return stop('no unique independently required reversed app pair')
 earlier,later=next(iter(pairs))
 try:
  requests=nonadj.requests_for_sites(s,earlier,later)
  need(len(requests)==2 and requests[0]!=requests[1],'E_SCOPE','complete exact two endpoint family')
  for rq in requests:nonadj.derive(s,rq,t['ir'])
 except Exception as e:
  if getattr(e,'code',None)not in ('E_SCOPE','E_EDIT'):raise
  return stop('original bounded nonadjacent safety subset refused: '+str(e))
 # Entire bounded family is frozen before runtime. Existing adjacent selector,
 # operation, preview profile and flow-commit continue to use original swap.
 out.mkdir(mode=0o700)
 f=obs.save(out/'family-before-runtime.json',{'base_program':p,'actual_earlier_call':earlier,'required_earlier_call':later,'requests':requests,'finite_family':'retain or move one endpoint across 2..7 safe checked app calls','original_policy_sha256':s['approved_spec_sha'],'independent_reference_raw_sha256':a.request_sha256})
 fh=file_sha(f)
 def again():
  watch();need(file_sha(f)==fh,'E_STALE','frozen finite family changed')
 base['candidates'].append({'kind':'RETAIN_CURRENT','status':'CONFLICT'})
 for i,rq in enumerate(requests):
  again();b,prep,pv=plan(profile,s,rq,(nonadj,mods[1]));profile.require_ready(pv,pv['preview_token']);again()
  proof=s['relation_report']['library_lock_provenance'];old=s['gate']
  need(pv['program']==p and pv['request']==rq and pv['candidate_source_sha256']==sha(b)and pv['library_lock_provenance']==proof and pv['engine_pins']==old['pins']and pv['approved_spec_sha256']==old['spec_sha'],'E_PIN','exact original local candidate preview authority')
  q=out/('candidate-%02d'%i);q.mkdir(mode=0o700);obs.save(q/'original-preview.json',pv);obs.save(q/'detached-source.json',b)
  try:g,_=profile.validate(s,b,prep,pv);again()
  except Exception as e:
   if getattr(e,'code',None)!='E_VALIDATOR':raise
   if getattr(e,'evidence',None)is not None:obs.save(q/'original-gate-refusal.json',e.evidence)
   base['candidates'].append({'kind':'DETACHED_NOT_APPROVED','status':'GATE_REJECTED','request':rq})
   continue
  state,observed,tt,gp,cmap=candidate_check(flow,a,profile,s,b,prep,pv,g,policy,rows,by,auth,cases,q,again,flow_adapter_prepare,flow_adapter_checked)
  base['candidates'].append({'kind':'DETACHED_NOT_APPROVED','status':state,'cases':observed,'request':rq,'candidate_source_sha256':sha(b),'candidate_checked_ir_sha256':tt['h'],'original_gate_sha256':file_sha(gp),'original_gate_case_count':len(cmap),'preview_sha256':sha(pv)})
  again()
 again();base['whole_original_gate_reexecuted']=len(base['candidates'])==3 and all(z['status'] in ('MATCH','CONFLICT') for z in base['candidates'])
 wins=[z for z in base['candidates'] if z['status']=='MATCH']
 if len(wins)!=1 or len(base['candidates'])!=3 or any(z['status']not in ('MATCH','CONFLICT','GATE_REJECTED')for z in base['candidates']):return stop('no unique fully matched complete bounded endpoint family')
 w=wins[0]
 return {**base,'status':'UNIQUE_DETACHED_LOCAL_NONADJACENT_FLOW_ORDER_REPAIR','proposal':{'base_program':p,**{k:w[k]for k in ('request','candidate_source_sha256','candidate_checked_ir_sha256','original_gate_sha256','original_gate_case_count','preview_sha256')},'candidate_authority':'NOT_APPROVED_NOT_ACCEPTED','publication':'NOT_PUBLISHED','next':'Independent detached candidate only; existing normal preview and adjacent reviewed commit do not admit this nonadjacent operation.'}}
