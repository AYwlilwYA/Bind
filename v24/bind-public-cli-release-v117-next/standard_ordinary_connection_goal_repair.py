"""Finite exact consumer connection repair on the existing ordinary GraphMove
authority. Old V83 authority and helpers are unchanged: reuse exact locator,
candidate lexical family, actual provenance anchor, original typed observer
and original Project plan/validate. This is only a read-only outer adapter.
No approval, source mutation, new language rule or globally unique inference.
"""
from pathlib import Path
from experiments.object_view import need,sha,canon
import standard_connection_goal_repair as old
import standard_goal_workflow as flow
import standard_ordinary_goal_scope as ordinary
from standard_connection_goal_repair import exact,locator,family,actual_anchor
from standard_goal_workflow import raw,save,read,prior,ev
OLD_CONNECTION='c613b5603fe00da07c49315a844069a0992b008d2593bbce8c1001310d68a88f'
ORDINARY_SCOPE='7bd3fd6a95f71eeef5f737cf5a98b46693ccbe29b32962a9e2d245c07f2bac97'
SCHEMA=old.SCHEMA

def register(subs):
 p=subs.add_parser('standard-ordinary-connection-goal-repair',help='ordinary GraphMove finite explicit consumer connection repair vs original independent typed goal; read only')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=4096)

def invoke(a,Workspace,exact_config,read_json,cli):
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==ordinary.GRAPH,'E_SCOPE','exact current ordinary GraphMove only')
 need(1<=a.trace_limit<=16384,'E_RESOURCE','bounded actual trace')
 req=read_json(a.request);rh=raw(a.request);exact(req,('schema','node_id','old_node_sha','allowed_binding_node_ids','allowed_input_port_ids','goals'))
 need(rh==a.request_sha256 and req['schema']==SCHEMA and type(req['goals'])is list and 1<=len(req['goals'])<=8,'E_INPUT','exact frozen connection repair request')
 need(not a.output.exists(),'E_OUTPUT','new evidence directory');out=a.output;out.mkdir()
 ws=Workspace(cfg,write=False)
 try:
  import standard_direct_large as direct
  pins=((old.__file__,OLD_CONNECTION),(flow.__file__,old.FLOW),(ordinary.__file__,ORDINARY_SCOPE))
  need(all(raw(p)==h for p,h in pins),'E_ENGINE','exact original connection observer and ordinary scope components')
  comp=prior.components();pin=read_json(a.pin);snap=ws.read(pin);scope=ordinary.verify(ws,snap);src=snap['source']
  need(scope['editor_profile']==ordinary.GRAPH,'E_SCOPE','exact role-free ordinary GraphMove profile')
  ds=direct.canonical_defs(snap);reg=snap['relation_report']['identity_registry'];pr=direct.wire_from_direct(src)[1]
  trace=Path(cli).resolve().parents[1]/'bind-v60-variant-observer/bind-core-typed-match-flow'
  need(raw(trace)==ev.CORE_VARIANT and raw(ws.impl.engine.core)==prior.FIXED,'E_ENGINE','exact actual and observer native core pins')
  views,gpins=prior.goal_views(cli,req['goals'],out);policy=ws.impl.policy.hash;need(policy==snap['approved_spec_sha'],'E_PIN','original policy unchanged')
  t=flow.transport(ws,src,pin['revision'],flow.expected_wire(snap),out/'accepted',trace)
  need(t is not None,'E_SCOPE','exact typed source/IR observer unavailable')
  root=next(f['id']for f in t['ir']['functions']if f['index']==t['ir']['entry']);need(all(v['object']['root_def_id']==root for v in views.values()),'E_SCOPE','approved goal root mismatch')
  loc=locator(ds,reg,req,t['ir']);choices=family(ds,reg,req,loc)
  need((len(choices)+1)*len(req['goals'])<=40,'E_RESOURCE','bounded actual verification')
  save(out/'explicit-candidate-family.json',choices);save(out/'exact-consumer-locator.json',loc)
  bdir=out/'baseline';bdir.mkdir();baseline=[];anchors=[]
  for g in req['goals']:
   path=bdir/g['id'];row,_=flow.actual(t,path,g['args'],views[g['id']]['object'],a.trace_limit);base_row={'goal_id':g['id'],**row};baseline.append(base_row)
   if row['status']=='conflict':anchors.extend({'goal_id':g['id'],**p}for p in actual_anchor(t,path,row,loc)if p['relation']['status']=='conflict')
  rows=[]
  for k,ch in enumerate(choices):
   ed={'op':'standard_replace_leaf_v1','node_id':req['node_id'],'old_node_sha':req['old_node_sha'],'value':ch['value']}
   p=out/f'candidate-{k}';p.mkdir();row={'choice':ch,'edit':ed,'status':'unknown','actual_cases':[],'anchors':[]}
   try:
    b,prep,report=ws.impl.profile.plan(snap,ed);ws.impl.profile.require_ready(report,report['preview_token'])
    need(sha(report['identity_registry'])==sha(reg) and sha(direct.wire_from_direct(b)[1])==sha(pr),'E_GATE','candidate stable registry changed')
    save(p/'preview.json',report);gt,_=ws.impl.profile.validate(snap,b,prep,report);save(p/'actual-gate.json',gt)
    need(gt['status']=='tested'and gt['spec_sha']==policy and gt['program_sha']==sha(b),'E_GATE','actual independent candidate Gate differs')
    tr=flow.transport(ws,b,pin['revision']+1,flow.candidate_wire(prep),p/'transport',trace)
    if tr:
     # The exact same stable consumer with a new leaf; rederive checked slot
     # from independent candidate IR, never reuse old PC or compare values only.
     rr={**req,'old_node_sha':sha(ch['value'])};newloc=locator(direct.defs_raw(b),reg,rr,tr['ir'])
     need(all(newloc[k]==loc[k]for k in ('owner','path','target','port_id','abi_name')),'E_DIFF','candidate changed consumer semantic identity')
     for g in req['goals']:
      pp=p/g['id'];x,_=flow.actual(tr,pp,g['args'],views[g['id']]['object'],a.trace_limit)
      row['actual_cases'].append({'goal_id':g['id'],**x});row['anchors'].extend({'goal_id':g['id'],**z}for z in actual_anchor(tr,pp,x,newloc)if z['relation']['status']=='observed_match')
     sts=[x['status']for x in row['actual_cases']];row['status']='conflict'if'conflict'in sts else'all_match'if all(x=='observed_match'for x in sts)else'unknown'
     row.update(candidate_source_sha256=sha(b),candidate_transport=tr['receipt'],actual_gate=gt,preview=report)
   except Exception as e:
    if not hasattr(e,'code'):raise
    row.update(status='refused'if e.code in ('E_TYPE','E_REF','E_MATCH','E_VALIDATOR')else'unknown',error_code=e.code,reason=str(e))
   rows.append(row)
  wins=[x for x in rows if x['status']=='all_match'];result={'ok':True,'schema':'bind.standard-connection-goal-repair-report-v1','program':pin,'approved_goal_pins':gpins,'approved_policy_sha256':policy,'accepted_transport':t['receipt'],'identity_registry_sha256':sha(reg),'port_registry_sha256':sha(pr),'authority_module_sha256':scope['authority_module_sha256'],'authority_profile':ordinary.GRAPH,'workflow_components':comp,'connection_workflow_sha256':raw(__file__),'baseline':baseline,'baseline_exact_consumer_conflicts':anchors,'candidates':rows,'proposal':None,'status':'UNKNOWN','publication':'NOT_PUBLISHED','approval_granted':False,'scope':'finite explicitly permitted exact consumer ref candidates; no global uniqueness or independent approval changes'}
  def key(z):r=z['relation'];return z['goal_id'],r['from'],r['to'],r['kind']
  if anchors and all(x['status']in ('conflict','observed_match')for x in baseline) and {x['goal_id']for x in baseline if x['status']=='conflict'}<={x['goal_id']for x in anchors} and len(wins)==1 and all(x['status']in ('conflict','all_match','refused')for x in rows)and {key(a)for a in anchors}<={key(a)for a in wins[0]['anchors']}:
   result.update(status='VERIFIED_STANDARD_UNIQUE_CONNECTION_REPAIR_DRAFT',proposal=wins[0])
  need(all(raw(p)==h for p,h in pins)and prior.components()==comp and ws.read(pin)==snap and ordinary.verify(ws,snap)==scope and raw(a.request)==rh and prior.goal_views(cli,req['goals'])[1]==gpins,'E_STALE','accepted authority or independent approval changed')
  save(out/'standard-connection-goal-repair.json',result);return result,0
 finally:ws.close()
