"""Finite checked-IR atomic prediction and actual independent Goal workflow.
Single accepted standard authority, no scheduler/approval extrapolation.
"""
import copy,json,hashlib
from pathlib import Path
from experiments.object_view import need,Error,sha,canon,at
import atomic_serial_prediction
from atomic_serial_prediction import Model,Unknown
EXEC_SHA='cd2cea9723bf8f12a64068dd210024c0e3948d836d17634b3f40d0b483925002'
DIRECT_SHA='5d8f9aed6195975454eafcf2a0fbabbf14d4c5412852a456896ee0ea9ed3ea1c'
PROFILE='standard-0.1-workbench-direct-atomic'
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_bytes(canon(x));return p
def exact(x,fields):need(type(x)is dict and set(x)==set(fields),'E_INPUT','exact bounded atomic workflow fields')
def register(subs):
 p=subs.add_parser('standard-atomic-goal-workflow',help='finite checked-IR atomic prediction and actual independently approved candidate evidence; no commit')
 for n in ('workspace','pin','request','output'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--request-sha256',required=True)
def sourcepath(f,p):return '$/defs/'+f+'/'+'/'.join(str(k).replace('~','~0').replace('/','~1')for k in p)
def stable_table(snap):
 return {(v['definition_id'],sourcepath(v['definition_id'],v['path'])):(i,v)for i,v in snap['relation_report']['identity_registry']['live'].items()}
def anchors(snap,source,pred,direct):
 table=stable_table(snap);ds=direct.defs_raw(source);root=pred['root'];out=[]
 for t in pred['tasks']:
  found=table.get((root,t['path']));need(found and found[1]['kind']=='stmt','E_PIN','exact checked spawn stable anchor')
  nid,v=found;node=at(ds[root],v['path']);need(node['op']=='spawn'and node['target']==t['target']and len(node['args'])==len(t['port_order']),'E_PIN','exact direct spawn target and argument shape')
  edges=[]
  for j,e in enumerate(node['args']):
   pid=e['port_id'];named=ds[t['target']]['ports'][pid]['abi_name'];need(named==t['port_order'][j],'E_PIN','actual checked ABI names differ from direct PortID order')
   path=sourcepath(root,[*v['path'],'args',j,'value']);arg=table.get((root,path));need(arg and arg[1]['kind']=='expr','E_PIN','actual stable argument expression')
   edges.append({'port_id':pid,'argument_node_id':arg[0],'abi_name':named,'value_prediction':t['args'][named],'evaluation_index':j})
  out.append({'spawn_pc':t['pc'],'spawn_node_id':nid,'definition_id':root,'target_def_id':t['target'],'ordered_ports':edges})
 f=pred['region_def_id'];r=table.get((f,pred['region_path']));need(r and r[1]['kind']=='stmt','E_PIN','actual stable atomic region')
 node=at(ds[f],r[1]['path']);need(node['op']=='atomic'and node['id']==pred['region_id'],'E_PIN','exact AtomicID stable anchor')
 return {'spawns':out,'region':{'node_id':r[0],'definition_id':f,'atomic_id':node['id'],'guard_id':pred['rule_id'],'begin_pc':pred['region_begin_pc']}}
def publication_target(policy,c,ir):
 sc=policy.execution['cases'][c['id']];goal=policy.goal_views[c['id']]['object'];rows=[v for v in goal['cases']if v['input_sha256']==sha(c['args'])and v['virtual_environment']==sc['environment']];need(len(rows)==1,'E_POLICY','exact independently approved finite case')
 rule=ir['constraints'][0];channels=[]
 for ch in goal['channels']:
  x=ch.get('runtime_leaf') or {}
  if x.get('kind')=='atomic_publication'and x.get('def_id')==rule['target']and x.get('atomic')==rule['atomic']and x.get('constraint_id')==rule['id']and x.get('constraint_revision')==rule['revision']:channels.append(ch)
 if len(channels)!=1:raise Unknown('independent goal lacks unique explicit actual publication selector')
 ch=channels[0];obs=rows[0]['observations'][ch['id']];need(all(x['value']=='committed'for x in obs),'E_POLICY','exact independent publication count')
 return len(obs),goal,sc
def actual_path(obs,pred,an,kind='source'):
 a=obs['source'if kind=='source'else'ir'];g=obs['actual_causal_graphs'][0 if kind=='source'else 1];events={e['seq']:e for e in a['trace']['events']};occ={o['id']:events[o['seq']]for o in g['occurrences']};need(g['trace_event_stream_complete']and len(occ)==len(events),'E_EVIDENCE','complete actual causal occurrence correspondence')
 es=g['edges'];root=a['context'];tasks={};by_pc={x['spawn_pc']:x for x in an['spawns']};task_predictions={x['pc']:x for x in pred['tasks']}
 for e in es:
  if e['kind']!='spawn_activation':continue
  q,z=occ[e['from']],occ[e['to']]
  if q['context']!=root:continue
  need(q['kind']=='pause_request'and q['pause_kind']=='spawn'and q['pc']in by_pc and z['kind']=='activation'and z['definition']==by_pc[q['pc']]['target_def_id'] and e['evidence']['child_task']==z['context'],'E_EVIDENCE','actual child activation exact checked spawn')
  n=z['context'];need(n not in tasks and z['inputs_complete'],'E_EVIDENCE','unique actual child inputs')
  av={k:v['value']for k,v in z['inputs'].items()if v['kind']=='i64'}
  need(av==task_predictions[q['pc']]['args'],'E_EVIDENCE','actual child activation input disagrees with prediction')
  tasks[n]={**by_pc[q['pc']],'task_context':n,'spawn_seq':q['seq'],'activation_seq':z['seq'],'actual_inputs':av}
 need(len(tasks)==len(by_pc) and len({x['spawn_pc']for x in tasks.values()})==len(by_pc),'E_EVIDENCE','all exact spawn identities must have actual activation')
 attempts=[];final=[]
 for e in es:
  if e['kind']!='attempt_resolution_disposition':continue
  res,disp=occ[e['from']],occ[e['to']];ev=e['evidence'];n=disp['context']
  if n not in tasks:continue
  need(disp['kind']=='constraint_attempt_disposition'and disp['definition']==an['region']['definition_id']and disp['atomic']==an['region']['atomic_id'] and res['context']==n and disp['attempt']==res['attempt']==ev['attempt']and disp['atomic_begin_step']==res['atomic_begin_step']==ev['atomic_begin_step'],'E_EVIDENCE','exact actual region/attempt resolution')
  ve=[z for z in es if z['kind']=='attempt_verdict_before_resolution'and z['to']==e['from']];need(len(ve)==1,'E_EVIDENCE','exact actual verdict evidence required')
  verdict=occ[ve[0]['from']];need(verdict['constraint']==an['region']['guard_id']and verdict['target_context']==n and verdict['attempt']==disp['attempt'],'E_EVIDENCE','exact independent guard attempt')
  act=[z for z in events.values() if z['kind']=='activation'and z['context']==verdict['context']and z.get('constraint')==verdict['constraint']]
  need(len(act)==1 and act[0]['inputs_complete'],'E_EVIDENCE','actual exact predicate observation inputs')
  av={k:v['value']for k,v in act[0]['inputs'].items()if v['kind']=='i64'};need(len(av)==len(act[0]['inputs']),'E_EVIDENCE','exact i64 guard inputs')
  row={'spawn_node_id':tasks[n]['spawn_node_id'],'spawn_pc':tasks[n]['spawn_pc'],'atomic_node_id':an['region']['node_id'],'atomic_id':disp['atomic'],'guard_id':verdict['constraint'],'task_context':n,'attempt':disp['attempt'],'atomic_begin_step':disp['atomic_begin_step'],'guard_status':verdict['status'],'guard_inputs':av,'disposition':disp['disposition'],'verdict_seq':verdict['seq'],'resolution_seq':res['seq'],'disposition_seq':disp['seq']}
  attempts.append(row)
  if row['disposition']in ('committed','rejected'):final.append(row)
 attempts.sort(key=lambda x:x['disposition_seq']);final.sort(key=lambda x:x['disposition_seq'])
 retry=[]
 for e in es:
  if e['kind']!='transaction_retry':continue
  ev_from,ev_to=occ[e['from']],occ[e['to']];ev=e['evidence']
  x=[r for r in attempts if r['resolution_seq']==ev_from['seq']]
  y=[r for r in attempts if r['verdict_seq']==ev_to['seq']]
  if not x and not y:continue
  need(len(x)==len(y)==1 and x[0]['task_context']==y[0]['task_context'] and x[0]['attempt']==ev['previous_attempt'] and y[0]['attempt']==ev['next_attempt'] and x[0]['disposition']=='conflict','E_EVIDENCE','exact actual transaction retry causal identity')
  retry.append({'task_context':x[0]['task_context'],'previous_attempt':x[0]['attempt'],'next_attempt':y[0]['attempt'],'from_resolution_seq':ev_from['seq'],'to_verdict_seq':ev_to['seq']})

 need(len(final)==len(tasks) and {x['task_context']for x in final}==set(tasks),'E_EVIDENCE','unique terminal resolution for every actual task')
 order=[r['spawn_pc']for r in final];options=[o for o in pred['orders']if o['order']==order]
 need(len(options)==1,'E_EVIDENCE','actual terminal order outside bounded predicted set')
 option=options[0]
 need(all(x['status']==y['disposition'] and x['guard_inputs']==y['guard_inputs']for x,y in zip(option['transitions'],final)) and option['final_cells']==a['cells'] and option['actual_result_projection_prediction']==obs['actual_result'] and option['publication_count_prediction']==len(a['commits']),'E_EVIDENCE','actual terminal transition/guard inputs/cells differ from predicted order')
 return {'actual_terminal_order':order,'actual_tasks':sorted(tasks.values(),key=lambda x:x['spawn_pc']),'actual_attempts':attempts,'actual_retry_edges':retry,'actual_final_cells':a['cells'],'actual_publications':len(a['commits']),'actual_result':obs['actual_result'],'prediction_for_order':option,'prediction_verified':True,'actual_goal_status':obs['status'],'actual_goal_relations':obs['target_observation']['relations'],'scope':'spawn/attempt identity from actual existing causal graph, no event proximity inference'}
def dot(actual,prediction,an):
 quote=lambda x:json.dumps(str(x),ensure_ascii=False);lines=['digraph AtomicGoal {','rankdir=LR;','node [shape=box];','label='+quote('Approved publications '+str(prediction['expected_publication_count'])+' / observed '+str(actual['actual_publications'])+'; actual result '+str(actual['actual_result'])+'; goal '+actual['actual_goal_status'])+';']
 for t in actual['actual_tasks']:
  name='spawn:'+str(t['spawn_pc']);lines.append(quote(name)+' [label='+quote(t['spawn_node_id']+' -> '+t['target_def_id']+'\n'+str(t['actual_inputs']))+'];')
 for r in actual['actual_attempts']:
  n='attempt:'+str(r['task_context'])+':'+str(r['attempt']);v=n+':verdict';end=n+':resolution';lines.append(quote(n)+' [label='+quote(r['atomic_node_id']+' '+r['atomic_id']+'\ncontext '+str(r['task_context'])+' attempt '+str(r['attempt']))+'];')
  lines.append(quote(v)+' [label='+quote(r['guard_id']+' '+r['guard_status']+'\n'+str(r['guard_inputs']))+'];')
  lines.append(quote(end)+' [label='+quote(r['disposition'])+',color="'+('red'if r['disposition']=='rejected'else'orange'if r['disposition']=='conflict'else'green')+'"];')
  lines.append(quote('spawn:'+str(r['spawn_pc']))+' -> '+quote(n)+';')
  lines.append(quote(n)+' -> '+quote(v)+' -> '+quote(end)+';')
 for r in actual['actual_retry_edges']:
  q='attempt:'+str(r['task_context'])+':'+str(r['previous_attempt'])+':resolution'
  z='attempt:'+str(r['task_context'])+':'+str(r['next_attempt'])+':verdict'
  lines.append(quote(q)+' -> '+quote(z)+' [style=dashed,color="orange",label="actual retry"];')
 return '\n'.join(lines+['}'])+'\n'
def invoke(a,Workspace,exact_config,read_json):
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==PROFILE,'E_SCOPE','exact approved canonical atomic standard authority only')
 req=read_json(a.request);rh=raw(a.request);exact(req,('schema','node_id','old_node_sha','baseline','alternatives','max_orders'))
 need(rh==a.request_sha256 and req['schema']=='bind.standard-atomic-goal-workflow-v1'and type(req['max_orders'])is int and 1<=req['max_orders']<=120 and type(req['alternatives'])is list and 1<=len(req['alternatives'])<=6 and len({sha(v)for v in req['alternatives']})==len(req['alternatives']),'E_INPUT','bounded finite explicit candidate family and prediction budget')
 need(not a.output.exists(),'E_OUTPUT','new evidence directory required');a.output.mkdir()
 ws=Workspace(cfg,write=False)
 try:
  import standard_atomic_execution as atomic,standard_atomic_direct as direct
  pins=((atomic.__file__,EXEC_SHA),(direct.__file__,DIRECT_SHA));need(all(raw(p)==h for p,h in pins),'E_ENGINE','exact existing atomic scope/profile components')
  policy=ws.impl.policy;profile=ws.impl.profile;engine=ws.impl.engine;need(type(profile)is atomic.Profile and type(policy)is atomic.Policy and len(policy.doc['cases'])*(1+len(req['alternatives']))<=12,'E_SCOPE','exact existing atomic authority and bounded candidate cases')
  pin=read_json(a.pin);snap=ws.read(pin);src=snap['source'];old=direct.query(snap,{'relation':'node','node_id':req['node_id']})['node'];need(old['kind']=='expr'and old['node_sha']==req['old_node_sha'],'E_STALE','exact stable source leaf pin')
  model_pins={str(Path(p).name):raw(p)for p in (atomic_serial_prediction.__file__,__file__)}
  prepared=[];predictions=[]
  for i,v in enumerate([req['baseline'],*req['alternatives']]):
   out=a.output/('candidate-'+str(i));out.mkdir()
   edit={'op':'standard_replace_leaf_v1','node_id':old['node_id'],'old_node_sha':old['node_sha'],'value':v};row={'index':i,'kind':'rejected_draft_baseline'if i==0 else'explicit_alternative','value':v,'status':'UNKNOWN','edit':edit}
   try:
    b,p,report=profile.plan(snap,edit);profile.require_ready(report,report['preview_token']);need(report['identity_registry']==snap['relation_report']['identity_registry'],'E_PIN','exact preserved registry')
    preds=[]
    for c in policy.doc['cases']:
     count,goal,scope=publication_target(policy,c,p['ir']);model=Model(p['ir']);pred=model.predict(c['args'],scope['environment']['cells'],scope['result_path'],c['expected'],count,req['max_orders']);an=anchors(snap,b,pred,direct)
     need(any(e['argument_node_id']==old['node_id']for z in an['spawns']for e in z['ordered_ports']),'E_SCOPE','only exact direct spawn argument leaf diagnostic family')
     preds.append({'case_id':c['id'],'approved_target_sha256':sha(goal),'model':pred,'stable_anchors':an})
    row.update(status='PREDICTED',candidate_source_sha256=sha(b),checked_ir_sha256=p['projection']['checked_ir_sha256'],predictions=preds);prepared.append((b,p,report))
   except Unknown as e:row.update(reason=str(e));prepared.append(None)
   except Exception as e:
    if not hasattr(e,'code'):raise
    if e.code=='E_STALE':raise
    row.update(status='REFUSED'if e.code in ('E_TYPE','E_REF','E_BIND','E_PORT','E_MATCH')else'UNKNOWN',code=e.code,reason=str(e));prepared.append(None)
   predictions.append(row)
  # Actual runtime occurs only AFTER every prediction is frozen on disk.
  lock={'program':pin,'approved_policy_sha256':policy.hash,'scope_sha256':sha(policy.execution),'request_sha256':rh,'model_components_sha256':model_pins,'candidates':predictions,'scope':'prediction frozen before any candidate execution; no scheduler or universal proof'}
  path=save(a.output/'prediction.json',lock);locked=raw(path);outcomes=[]
  for i,row in enumerate(predictions):
   out=a.output/('candidate-'+str(i));r={'index':i,'value':row['value'],'status':row['status'],'publication':'NOT_PUBLISHED'}
   if prepared[i] is not None:
    b,p,report=prepared[i];actuals=[]
    try:
     for j,(pred,c)in enumerate(zip(row['predictions'],policy.doc['cases'])):
      obs=atomic.observe(engine,p,c,require_match=False);mod,an=pred['model'],pred['stable_anchors'];x=actual_path(obs,mod,an);y=actual_path(obs,mod,an,'ir');need(x==y,'E_EVIDENCE','actual source/IR projected path differs')
      save(out/('actual-'+str(j)+'.json'),obs);save(out/('flow-'+str(j)+'.json'),x);(out/('flow-'+str(j)+'.dot')).write_text(dot(x,mod,an));actuals.append(x)
     sts=[x['actual_goal_status']for x in actuals]
     r.update(status='CONFLICT'if 'conflict'in sts else'MATCH'if all(x=='observed_match'for x in sts)else'UNKNOWN',actuals=actuals,prediction_verified=True)
     # Genuine original candidate validation, not diagnostic status alone.
     try:
      gt,_=profile.validate(snap,b,p,report);need(gt['status']=='tested'and gt['program_sha']==sha(b) and r['status']=='MATCH','E_GATE','actual original gate differs')
      r.update(gate='ACTUAL_GATE_PASSED',edit=row['edit'],preview=report);save(out/'actual-gate.json',gt)
     except Exception as e:
      if not hasattr(e,'code'):raise
      r.update(gate='ACTUAL_GATE_REFUSED',gate_code=e.code)
      if e.code not in ('E_VALIDATOR','E_TYPE','E_RECONFIRM'):r['status']='UNKNOWN'
      if getattr(e,'evidence',None):r['gate_evidence']=e.evidence
    except Exception as e:
     if not hasattr(e,'code'):raise
     r.update(status='UNKNOWN',code=e.code,reason=str(e))
   outcomes.append(r);save(out/'summary.json',r)
  policy.verify();need(ws.read(pin)==snap and raw(a.request)==rh and raw(path)==locked and sha(policy.execution)==lock['scope_sha256'] and all(raw(p)==h for p,h in pins) and model_pins=={str(Path(p).name):raw(p)for p in (atomic_serial_prediction.__file__,__file__)},'E_STALE','exact source, scope, prediction or implementation changed')
  wins=[r for r in outcomes[1:]if r['status']=='MATCH'and r.get('gate')=='ACTUAL_GATE_PASSED'];unique=len(wins)==1 and outcomes[0]['status']=='CONFLICT'and all(r is wins[0]or r['status']in ('CONFLICT','REFUSED')for r in outcomes[1:])
  result={'ok':True,'schema':req['schema'],'status':'VERIFIED_UNIQUE_EXPLICIT_ATOMIC_REPAIR_DRAFT'if unique else'UNKNOWN','program':pin,'prediction_sha256':locked,'approved_policy_sha256':policy.hash,'candidates':outcomes,'proposal':wins[0]if unique else None,'publication':'NOT_PUBLISHED','scope':'only supplied finite draft alternatives; actual Gate plus independent Goal; no new state or approval'}
  save(a.output/'result.json',result);return result,0
 finally:ws.close()
