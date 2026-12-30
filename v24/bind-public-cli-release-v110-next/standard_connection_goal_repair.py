"""Read-only finite explicit consumer connection correction in exact control
clipboard authority. Reuses existing independent GoalStore, actual typed
observer and original Project Gate. No new language semantics or approval."""
from pathlib import Path
from experiments.object_view import need,sha,canon
import standard_goal_workflow as flow
from standard_goal_workflow import raw,save,read,prior,ev
def at(x,p):
 for k in p:x=x[k]
 return x
CONTROL='2b19ae194a1acba0bdc0da963832dd9e3a95c2fd89babba6c2d441f800f5e07e'
FLOW='07c365c179799afc969834e2c8f370245214ba9f5afd5cbd7f4cb8fd95cfb087'
PROFILE='standard-0.1-workbench-direct-control-clipboard'
SCHEMA='bind.standard-connection-goal-repair-v1'
def register(subs):
 p=subs.add_parser('standard-connection-goal-repair',help='finite explicit stable consumer reference repair against existing approved typed goal; read only')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=4096)
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'E_INPUT','exact standard connection repair request required')
def node(s,reg,i):
 need(i in reg['live'],'E_STALE','exact live semantic node ID required');q=reg['live'][i];f=q['definition_id'];p=q['path'];return f,p,q['kind'],at(s[f],p)
def locator(ds,reg,req,ir):
 f,p,k,x=node(ds,reg,req['node_id'])
 need(k=='expr'and x.get('op')=='ref'and sha(x)==req['old_node_sha'],'E_STALE','exact existing ref leaf fingerprint')
 need(len(p)==6 and p[0]=='body'and type(p[1])is int and p[2]=='value'and p[-3]=='args'and type(p[-2])is int and p[-1]=='value','E_SCOPE','initial explicit root body direct call argument only')
 call=at(ds[f],p[:-3]);j=p[-2];need(call.get('op')=='call'and 0<=j<len(call['args']),'E_SCOPE','exact existing static call edge only')
 port=call['args'][j]['port_id'];target=call['target'];need(target in ds and port in ds[target]['ports'],'E_REFERENCE','exact canonical static target and port')
 abi=ds[target]['ports'][port]['abi_name'];fn=next((z for z in ir['functions']if z['id']==f),None);tf=next((z for z in ir['functions']if z['id']==target),None);need(fn and tf,'E_SCOPE','actual checked direct caller/target must link')
 xp=prior.path_text(f,p);cp=prior.path_text(f,p[:-3]);loads=[i for i in fn['code']if i['path']==xp and i['op']=='load'];calls=[i for i in fn['code']if i['path']==cp and i['op']=='call']
 need(len(loads)==len(calls)==1 and calls[0]['a']==tf['index']and tf['ports'][calls[0]['edges'][j]]['id']==abi,'E_EVIDENCE','exact checked consumer edge locator')
 old=x['id'];name=ds[f]['ports'][old]['abi_name']if old in ds[f]['ports']else old
 need(fn['locals'][loads[0]['a']]==name,'E_EVIDENCE','checked load slot differs from explicit current ref')
 return {'owner':f,'path':p,'source_path':xp,'call_path':cp,'target':target,'port_id':port,'abi_name':abi,'load_pc':loads[0]['pc'],'call_pc':calls[0]['pc'],'slot':loads[0]['a'],'reference':old}
def family(ds,reg,req,loc):
 a,b=req['allowed_binding_node_ids'],req['allowed_input_port_ids']
 need(type(a)is list and type(b)is list and 1<=len(a)+len(b)<=6 and all(type(i)is str for i in a+b)and len(set(a+b))==len(a+b),'E_INPUT','explicit finite distinct source binding and input PortID set')
 f=loc['owner'];rows=[]
 for i in a:
  owner,p,k,x=node(ds,reg,i)
  need(owner==f and k=='stmt'and len(p)==2 and p[0]=='body'and type(p[1])is int and p[1]<loc['path'][1]and x.get('op')=='bind' and isinstance(x.get('target'),str),'E_SCOPE','exact earlier root declaration binding required')
  name=x['target'];need(name not in ds[f]['ports'] and sum(1 for z in ds[f]['body'][:loc['path'][1]]if z.get('op')=='bind'and z.get('target')==name)==1,'E_SCOPE','unique explicit dominating declaration only')
  rows.append({'id':i,'kind':'binding','value':{'op':'ref','id':name}})
 for i in b:
  need(i in ds[f]['ports'],'E_SCOPE','exact current owner input PortID only');rows.append({'id':i,'kind':'port','value':{'op':'ref','id':i}})
 return rows
def actual_anchor(t,path,row,loc):
 """Every positive/mismatching relation must be the actual load at this
 exact checked caller argument, not just an earlier same numeric value."""
 if row.get('status')not in ('conflict','observed_match'):return []
 j=read(path/'source-journal.json');events={x['seq']:x for x in j['actual']['trace']['events']}
 fn=next(z for z in t['ir']['functions']if z['id']==loc['owner']);out=[]
 for rel in row.get('alignment',{}).get('relations',[]):
  if rel.get('kind')not in ('typed_return_to_port','typed_match_to_port')or rel.get('status') not in ('conflict','observed_match'):continue
  p=rel.get('actual_port_evidence'); 
  if not p:continue
  x,y=events.get(p['from']),events.get(p['to'])
  if not x or not y or x.get('kind')!='typed_flow_instruction'or x['definition']!=loc['owner'] or x['pc']!=loc['load_pc']or x['path']!=loc['source_path']:continue
  i=fn['code'][x['pc']]
  if i['op']!='load'or i['a']!=loc['slot']or y.get('kind')!='activation'or y['definition']!=loc['target']or y.get('parent_context')!=x['context']or y.get('callsite',{}).get('pc')!=loc['call_pc']or y.get('callsite',{}).get('path')!=loc['call_path']or p['evidence'].get('port_id')!=loc['abi_name']:continue
  out.append({'reference':loc['reference'],'canonical_port_id':loc['port_id'],'actual_load_pc':x['pc'],'actual_load_slot':i['a'],'actual_load_seq':x['seq'],'actual_consumer_context':y['context'],'actual_consumer_seq':y['seq'],'relation':rel})
 return out
def invoke(a,Workspace,exact_config,read_json,cli):
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==PROFILE,'E_SCOPE','explicit current pure control clipboard authority only')
 need(1<=a.trace_limit<=16384,'E_RESOURCE','bounded actual trace')
 req=read_json(a.request);rh=raw(a.request);exact(req,('schema','node_id','old_node_sha','allowed_binding_node_ids','allowed_input_port_ids','goals'))
 need(rh==a.request_sha256 and req['schema']==SCHEMA and type(req['goals'])is list and 1<=len(req['goals'])<=8,'E_INPUT','exact frozen connection repair request')
 need(not a.output.exists(),'E_OUTPUT','new evidence directory');out=a.output;out.mkdir()
 ws=Workspace(cfg,write=False)
 try:
  import standard_control_clipboard_project as cp
  import standard_direct_large as direct
  import standard_large_project as base
  pins=((cp.__file__,CONTROL),(direct.__file__,flow.DIRECT_ADAPTER),(base.__file__,flow.DIRECT_BASE_ADAPTER),(flow.__file__,FLOW))
  need(all(raw(p)==h for p,h in pins)and type(ws.impl.profile)is cp.Profile,'E_ENGINE','exact existing standard control authority and observer required')
  need(getattr(ws.impl.policy,'execution',None)is None,'E_SCOPE','pure exact scope only')
  comp=prior.components();pin=read_json(a.pin);snap=ws.read(pin);src=snap['source'];need(src['role_scope']==[]and src['types']=={},'E_SCOPE','ordinary role-free exact project only')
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
  wins=[x for x in rows if x['status']=='all_match'];result={'ok':True,'schema':'bind.standard-connection-goal-repair-report-v1','program':pin,'approved_goal_pins':gpins,'approved_policy_sha256':policy,'accepted_transport':t['receipt'],'identity_registry_sha256':sha(reg),'port_registry_sha256':sha(pr),'authority_module_sha256':CONTROL,'workflow_components':comp,'connection_workflow_sha256':raw(__file__),'baseline':baseline,'baseline_exact_consumer_conflicts':anchors,'candidates':rows,'proposal':None,'status':'UNKNOWN','publication':'NOT_PUBLISHED','scope':'finite explicitly permitted exact consumer ref candidates; no global uniqueness or independent approval changes'}
  def key(z):r=z['relation'];return z['goal_id'],r['from'],r['to'],r['kind']
  if anchors and all(x['status']in ('conflict','observed_match')for x in baseline) and {x['goal_id']for x in baseline if x['status']=='conflict'}<={x['goal_id']for x in anchors} and len(wins)==1 and all(x['status']in ('conflict','all_match','refused')for x in rows)and {key(a)for a in anchors}<={key(a)for a in wins[0]['anchors']}:
   result.update(status='VERIFIED_STANDARD_UNIQUE_CONNECTION_REPAIR_DRAFT',proposal=wins[0])
  need(all(raw(p)==h for p,h in pins)and prior.components()==comp and ws.read(pin)==snap and raw(a.request)==rh and prior.goal_views(cli,req['goals'])[1]==gpins,'E_STALE','accepted authority or independent approval changed')
  save(out/'standard-connection-goal-repair.json',result);return result,0
 finally:ws.close()
