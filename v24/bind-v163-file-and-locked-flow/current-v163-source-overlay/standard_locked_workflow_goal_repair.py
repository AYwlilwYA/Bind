"""Finite correction of an explicit isolated locked-app draft, under separately
approved synchronous workflow observations and original Project preview/Gate.
Never modifies accepted source, approved intent or authority."""
from pathlib import Path
import tempfile
from experiments.object_view import need,sha,canon
import standard_locked_workflow_goal_review as review
from standard_locked_workflow_goal_review import raw,read,save,prior,locked
SCHEMA='bind.standard-locked-workflow-goal-repair-v1'
REVIEW='d61571201e69639e8d5f16d1fd0c35f1e6063f6fabd2b0793a777b48c6b5d3cf'
PROFILE=review.PROFILE

def register(subs):
 p=subs.add_parser('standard-locked-workflow-goal-repair',help='finite explicitly allowed correction of isolated stable argument draft, complete actual workflow and original Gate; no publication')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=4000000)

def scalar(v):
 return type(v)is dict and set(v)=={'op','value'}and v['op']=='const'and type(v['value'])is int and -2**63<=v['value']<2**63

def literal_expr(v):
 # Narrow candidate carrier. Original checked core, not this admission
 # function, determines arithmetic result, overflow, evaluation and behavior.
 return scalar(v)or(type(v)is dict and set(v)=={'op','name','args'}and v['op']=='prim'and v['name']in ('add','sub')and type(v['args'])is list and len(v['args'])==2 and all(scalar(x)for x in v['args']))

def statuses(rows):
 return 'UNKNOWN'if not rows or any(x['status']=='UNKNOWN'for x in rows)else'CONFLICT'if any(x['status']=='CONFLICT'for x in rows)else'MATCH'

def exact_registry(old,new,root):
 need(all(new['live'].get(k)==v for k,v in old['live'].items())and new['retired']==old['retired'],'E_DIFF','existing stable identity altered')
 extra=set(new['live'])-set(old['live']);r=old['live'][root]
 need(len(extra)<=2 and all(new['live'][k]['definition_id']==r['definition_id']and new['live'][k]['path'][:len(r['path'])]==r['path'] and len(new['live'][k]['path'])>len(r['path'])for k in extra),'E_DIFF','only exact edited argument may allocate children')
 return sorted(extra)

def anchor_rows(before,after,node):
 rows=[]
 for b,a in zip(before,after):
  if b['goal_id']!=a['goal_id']:continue
  for x,y in zip(b.get('observations',[]),a.get('observations',[])):
   if x['channel']!=y['channel']or x['expected']!=y['expected']or len(x['actual'])!=len(y['actual'])or len(x['actual'])!=len(x['expected']):continue
   for i,(want,u,v)in enumerate(zip(x['expected'],x['actual'],y['actual'])):
    if all(u[k]==v[k]for k in ('argument_node_id','call_node_id','consumer_port_id','caller_definition','consumer_definition'))and u['argument_node_id']==node and u['value']!=want and type(v['value'])is type(want)and v['value']==want:
     rows.append({'goal_id':b['goal_id'],'channel':x['channel'],'occurrence_index':i,'expected':want,'before':u,'after':v})
 return rows

def anchor_key(r):return (r['goal_id'],r['channel'],r['occurrence_index'],r['before']['argument_node_id'],r['before']['call_node_id'],r['before']['consumer_port_id'])

def run_observations(ws,src,reg,rev,lock,goals,views,p,a):
 # Raw canonical transports are disposable derived values, never independent
 # authority. Actual read-only review retains original input pins, exact trace
 # digests, stable witnesses and independently replayable transport hashes.
 p.mkdir()
 with tempfile.TemporaryDirectory(prefix='bind-locked-workflow-candidate-',dir=p)as td:
  t=review.transport(ws,src,rev,lock,Path(td)/'transport',reg);t['reg']=reg;ad=p/'actual';ad.mkdir()
  rows=[review.observe(t,g,views[g['id']],ad/g['id'],a)for g in goals]
  save(p/'transport-receipt.json',t['receipt'])
  return rows,t['receipt']

def candidate(ws,snap,sc,reg,pr,edit,goals,views,p,a):
 import standard_direct_large as direct,standard_locked_import as locks
 p.mkdir();z={'edit':edit,'status':'UNKNOWN','original_gate':{'status':'NOT_RUN'},'observations':[],'preview':None}
 proof=snap['relation_report']['library_lock_provenance'];policy=snap['approved_spec_sha'];g=snap['gate'];node=edit['node_id']
 try:
  b,prep,pv=ws.impl.profile.plan(snap,edit);ws.impl.profile.require_ready(pv,pv['preview_token'])
  nr=pv['identity_registry'];extra=exact_registry(reg,nr,node)
  need(pv['library_lock_provenance']==proof and sha(direct.wire_from_direct(b)[1])==sha(pr),'E_PIN','exact original ports and lock preserved')
  locks.validate(b,proof,direct)
  z.update(candidate_source_sha256=sha(b),preview={'preview_token':pv['preview_token'],'preview_sha256':sha(pv),'approval_impact':pv['approval_impact'],'candidate_source_sha256':sha(b),'candidate_revision':pv['candidate_revision']},allocated_node_ids=extra,old_registry_preserved=True,locked_dependencies_preserved=True)
  rr,t=run_observations(ws,b,nr,pv['candidate_revision'],{'standard_source_sha256':sha(b),'transport_source_sha256':prep['transport_source_sha256'],'checked_ir_sha256':prep['check']['checked_ir_sha256']},goals,views,p/'proof',a)
  z.update(observations=rr,workflow_status=statuses(rr),candidate_transport=t)
  try:
   gt,_=ws.impl.profile.validate(snap,b,prep,pv)
   need(gt['status']=='tested'and gt['spec_sha']==policy and gt['program_sha']==sha(b)and gt['checked']['checked_ir_sha256']==t['checked_ir_sha256']and len(gt['cases'])==len(g['cases']),'E_GATE','original complete Gate differs')
   z['original_gate']={'status':'TESTED','cases':len(gt['cases']),'gate_sha256':sha(gt)};save(p/'actual-gate.json',gt)
  except Exception as e:
   if not hasattr(e,'code'):raise
   z['original_gate']={'status':'REJECTED'if e.code=='E_VALIDATOR'else'UNKNOWN','code':e.code,'reason':str(e)}
   ev=getattr(e,'evidence',None)
   if ev is not None:save(p/'actual-gate-rejection-evidence.json',ev);z['original_gate']['evidence_sha256']=sha(ev)
  z['status']='UNKNOWN'if z['workflow_status']=='UNKNOWN'or z['original_gate']['status']=='UNKNOWN'else'ALL_MATCH'if z['workflow_status']=='MATCH'and z['original_gate']['status']=='TESTED'else'REFUSED'
 except Exception as e:
  if not hasattr(e,'code'):raise
  z.update(code=e.code,reason=str(e))
  # Uncertain scope or transport must never exclude a candidate as if
  # disproven. Only actual typed/reference/static rejection is definite.
  if e.code in ('E_TYPE','E_REF','E_MATCH'):z['status']='REFUSED'
 save(p/'candidate-review.json',z);return z

def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(review.__file__)==REVIEW and raw(locked.__file__)==review.PIN,'E_ENGINE','exact frozen locked review components')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==PROFILE,'E_SCOPE','exact locked ordinary project only')
 need(1<=a.budget<=5000000 and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded actual workflow')
 req=read_json(a.request);rh=raw(a.request);need(type(req)is dict and set(req)=={'schema','goals','rejected_draft','allowed_replacements'}and req['schema']==SCHEMA and rh==a.request_sha256,'E_INPUT','exact explicit finite correction request')
 edit=req['rejected_draft'];choices=req['allowed_replacements'];goals=req['goals']
 need(type(edit)is dict and set(edit)=={'op','node_id','old_node_sha','value'}and edit['op']=='standard_replace_leaf_v1'and scalar(edit['value']),'E_SCOPE','exact explicit isolated integer leaf draft')
 need(type(choices)is list and 1<=len(choices)<=4 and all(literal_expr(v)for v in choices)and len({sha(v)for v in choices})==len(choices)and edit['value']not in choices and type(goals)is list and 1<=len(goals)<=6 and (len(choices)+2)*len(goals)<=24,'E_INPUT','explicit finite distinct replacement expressions, no inferred choices')
 need(not a.output.exists(),'E_OUTPUT','new private evidence directory');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  import standard_direct_large as direct,standard_locked_import as locks
  pin=read_json(a.pin);snap=ws.read(pin);sc=locked.scope(ws,snap);src=snap['source'];reg=snap['relation_report']['identity_registry'];g=snap['gate'];pr=direct.wire_from_direct(src)[1];proof=snap['relation_report']['library_lock_provenance'];node=edit['node_id']
  r=reg['live'].get(node);need(r and r['kind']=='expr','E_STALE','exact live original expression')
  f=r['definition_id'];defs=direct.defs_raw(src);old=review.at(defs[f],r['path'])
  need(f.split('::')[0]==proof['app']['id']+'@'+proof['app']['version'] and scalar(old)and sha(old)==edit['old_node_sha']and old!=edit['value'],'E_SCOPE','only exact isolated changed app integer argument, not a locked library')
  views,gpins=review.goal_views(cli,goals,out);approved={(x['entry'],sha(x['args']))for x in ws.impl.policy.doc['cases']};need(all((views[x['id']]['root_def_id'],sha(x['args']))in approved for x in goals),'E_SCOPE','each independent input must also be original Gate case')
  pp=save(out/'explicit-candidate-family-before-actual.json',{'program':pin,'approved_goal_pins':gpins,'request_sha256':rh,'rejected_draft':edit,'allowed_replacements':choices});ph=raw(pp)
  base,t=run_observations(ws,src,reg,pin['revision'],{'standard_source_sha256':sha(src),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']},goals,views,out/'accepted',a)
  bad=candidate(ws,snap,sc,reg,pr,edit,goals,views,out/'rejected-draft',a)
  anchors=anchor_rows(bad['observations'],base,node) # precise incorrect declared input restored by accepted
  rows=[]
  for i,v in enumerate(choices):
   need(raw(pp)==ph,'E_PIN','frozen candidate family changed')
   ed={**edit,'op':'standard_replace_leaf_v1'if scalar(v)else'standard_replace_node_v1','value':v}
   z=candidate(ws,snap,sc,reg,pr,ed,goals,views,out/('candidate-'+str(i)),a);z['restored_anchors']=anchor_rows(bad['observations'],z['observations'],node);rows.append(z)
  wins=[z for z in rows if z['status']=='ALL_MATCH'];reason='finite family does not uniquely prove exact workflow restoration'
  proposal=None
  if statuses(base)=='MATCH'and bad.get('workflow_status')=='CONFLICT'and bad['original_gate']['status']=='REJECTED'and anchors and len(wins)==1 and all(z['status']in ('REFUSED','ALL_MATCH')for z in rows)and {anchor_key(q)for q in anchors}<={anchor_key(q)for q in wins[0]['restored_anchors']}:
   w=wins[0];proposal={'action':'DISCARD_BAD_DRAFT_RESTORE_ACCEPTED'if w['candidate_source_sha256']==sha(src)else'REVIEW_REPLACEMENT_DRAFT','edit':w['edit'],'candidate_source_sha256':w['candidate_source_sha256'],'preview':w['preview'],'original_gate':w['original_gate'],'exact_restored_anchors':w['restored_anchors'],'publication':'NOT_PUBLISHED'}
   reason='one explicitly supplied candidate restores all independently approved workflow observations and original Gate; uniqueness only within supplied family'
  elif len(wins)>1:reason='multiple independently verified candidates; no automatic choice'
  need(ws.read(pin)==snap and locked.scope(ws,snap)==sc and review.goal_views(cli,goals)[1]==gpins and raw(a.request)==rh and raw(pp)==ph,'E_STALE','original authority or approved target changed')
  rep={'ok':True,'schema':'bind.standard-locked-workflow-goal-repair-report-v1','program':pin,'status':'VERIFIED_WORKFLOW_UNIQUE_ISOLATED_DRAFT_CORRECTION'if proposal else'UNKNOWN','reason':reason,'approved_goal_pins':gpins,'original_transport':t,'original_policy_sha256':sc['approved_policy_sha256'],'original_lock_provenance_sha256':sc['original_lock_provenance_sha256'],'accepted':base,'rejected_draft':bad,'actual_conflict_anchors':anchors,'candidates':rows,'proposal':proposal,'publication':'NOT_PUBLISHED','approval_granted':False,'scope':'finite explicit correction of known rejected isolated stable argument draft, synchronous observed order and exact scalar input only; no data causation or global uniqueness'}
  save(out/'standard-locked-workflow-goal-repair.json',rep);return rep,0
 finally:ws.close()
