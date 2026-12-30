"""Exact multi-root ordinary typed connection review; no publication or approval."""
from pathlib import Path
import importlib
from experiments.object_view import need,sha
import standard_connection_goal_repair as old
import standard_goal_workflow as flow
from standard_goal_workflow import raw,save,read,prior,ev
PINS={'standard_multi_edit':'0fd1df51c9e329c959f3fdbb0d44be3ca4681a2f6cb53c46f37176c2937344d3',
'standard_multi_entry_exported':'bf0034a08b561b0d14522809fc9302a9d9f13f9f9967081a6bf3ce74428f302e',
'standard_direct_large':flow.DIRECT_ADAPTER,'standard_large_project':flow.DIRECT_BASE_ADAPTER,
'standard_connection_goal_repair':'c613b5603fe00da07c49315a844069a0992b008d2593bbce8c1001310d68a88f','standard_goal_workflow':old.FLOW}
SCHEMA='bind.standard-multi-connection-goal-repair-v1'
def register(subs):
 p=subs.add_parser('standard-multi-connection-goal-repair',help='explicit finite typed consumer repair across all ordinary independently approved roots; read-only')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=4096)
def scope(ws,snap):
 import standard_multi_edit as me
 need(ws.c['kind']=='flat'and ws.c.get('edit_profile')==me.PROFILE and type(ws.impl.profile)is me.Profile and type(ws.impl.engine)is me.Engine,'E_SCOPE','exact ordinary multi-entry editing authority required')
 need(all(raw(importlib.import_module(m).__file__)==v for m,v in PINS.items()),'E_ENGINE','exact original components')
 e=ws.impl.engine;g=snap['gate']; e.verify_pins();ws.impl.profile.verify_snapshot(snap)
 need(not snap['source']['types']and not snap['source']['role_scope']and getattr(ws.impl.policy,'execution',None)is None and raw(e.core)==e.core_sha==prior.FIXED and g['pins']==e.pins and g['spec_sha']==snap['approved_spec_sha']==ws.impl.policy.hash and g['program_sha']==sha(snap['source']),'E_SCOPE','ordinary pure all-root exact Gate and core required')
 return {'profile':me.PROFILE,'engine_pins':e.pins,'policy_sha256':g['spec_sha']}
def transports(ws,src,rev,g,p,trace):
 import standard_multi_entry_exported as exported
 p.mkdir(); _,primary,common,tt=exported.transports(src,ws.impl.policy);m=g['multi_entry'];core=ws.impl.engine.core
 need(2<=len(tt)<=16 and m['primary']==primary and m['entry_graph_sha256']==common and set(m['entries'])==set(tt)and g['program_sha']==sha(src),'E_PIN','exact original all-root transport and Gate identity')
 ts={}
 for n,(f,b) in enumerate(sorted(tt.items())):
  d=p/f'root-{n}';d.mkdir();h=m['entries'][f]['checked_ir_sha256'];s=sha(b)
  need(m['entries'][f]['transport_source_sha256']==s,'E_PIN','actual selected root source')
  st,sp,ip,v=prior.admit(d,b,core,trace)
  need(st=='checked' and h==v,'E_SCOPE','exact typed root observer unavailable')
  ir=read(ip);entry=ir['functions'][ir['entry']]
  need(entry['id']==f and ir['schema'] in (1,5) and not ir['imports'] and not ir.get('constraints') and not ir.get('atomic_regions') and all(not fn['effect_mask']and not fn['may_pause']and not fn['requires_atomic']for fn in ir['functions']),'E_SCOPE','pure actual root typed IR only')
  for tag,co in [('fixed',core),('observer',trace)]:
   x,rc=flow.command(d,tag+'-revision-check-ir',[co,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev])
   need(rc==0 and x and x.get('ok') and x['entry']==f and x['checked_ir_raw_sha256']==x['checked_ir_sha256']==h and x['revision']==rev,'E_PIN','independent exact actual root checked IR')
  receipt={'root':f,'standard_source_sha256':sha(src),'derived_transport_sha256':s,'actual_checked_ir_sha256':h,'actual_program_revision':rev,'entry_graph_sha256':common,'observer_core_sha256':raw(trace)}
  save(d/'receipt.json',receipt);ts[f]={'sp':sp,'ip':ip,'ir':ir,'h':h,'doc':b,'core':core,'trace':trace,'rev':rev,'receipt':receipt}
 return ts
def status(rows):
 return 'CONFLICT' if any(x['status']=='conflict'for x in rows) else 'MATCH'if rows and all(x['status']=='observed_match'for x in rows)else'UNKNOWN'
def observe(goals,views,ts,ds,reg,req,p,limit):
 p.mkdir(); owner=reg['live'][req['node_id']]['definition_id']; loci={f:old.locator(ds,reg,req,t['ir'])for f,t in ts.items()if owner in {x['id']for x in t['ir']['functions']}}
 rows={f:[]for f in ts};anchors=[]
 for g in goals:
  gid=g['id'];v=views[gid]['object'];f=v['root_def_id'];d=p/gid
  row,_=flow.actual(ts[f],d,g['args'],v,limit)
  count=None
  if row.get('status') in ('conflict','observed_match') and (d/'source-journal.json').is_file():
   j=read(d/'source-journal.json');events=j['actual']['trace']['events'];loc=loci.get(f)
   count=sum(z.get('kind')=='typed_flow_instruction'and z.get('definition')==loc['owner']and z.get('pc')==loc['load_pc']and z.get('path')==loc['source_path']for z in events)if loc else 0
  rows[f].append({'goal_id':gid,'actual_exact_consumer_load_count':count,**row})
  if f in loci:
   anchors.extend({'root':f,'goal_id':gid,**a}for a in old.actual_anchor(ts[f],d,row,loci[f]))
 # Rank actual witnessed contradictions by distinct approved input cases
 # then relation counts; no unseen root is given a pass or predicted failure.
 roots=[{'root':f,'status':status(rs),'cases':rs,'consumer_linked_in_ir':f in loci,
          'exact_conflicting_anchors':sum(x['root']==f and x['relation']['status']=='conflict'for x in anchors),
          'conflicting_goal_cases':sum(x['status']=='conflict'for x in rs)}for f,rs in rows.items()]
 roots.sort(key=lambda x:(-x['conflicting_goal_cases'],-x['exact_conflicting_anchors'],x['root']))
 return roots,anchors,loci
def invoke(a,Workspace,exact_config,read_json,cli):
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')=='standard-0.1-workbench-direct-multi-entry-edit','E_SCOPE','exact ordinary multi-entry editor only')
 need(1<=a.trace_limit<=16384,'E_RESOURCE','bounded actual trace')
 req=read_json(a.request);rh=raw(a.request);old.exact(req,('schema','node_id','old_node_sha','allowed_binding_node_ids','allowed_input_port_ids','goals'))
 need(rh==a.request_sha256 and req['schema']==SCHEMA and type(req['goals'])is list and 1<=len(req['goals'])<=12,'E_INPUT','exact bounded explicit request')
 need(not a.output.exists(),'E_OUTPUT','new evidence directory');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  import standard_direct_large as direct
  pin=read_json(a.pin);snap=ws.read(pin);sc=scope(ws,snap);comp=prior.components();src=snap['source'];reg=snap['relation_report']['identity_registry'];pr=direct.wire_from_direct(src)[1];ds=direct.canonical_defs(snap);policy=sc['policy_sha256']
  trace=Path(cli).resolve().parents[1]/'bind-v60-variant-observer/bind-core-typed-match-flow';need(raw(trace)==ev.CORE_VARIANT,'E_ENGINE','exact typed observer')
  views,gpins=prior.goal_views(cli,req['goals'],out)
  tt=transports(ws,src,pin['revision'],snap['gate'],out/'accepted',trace)
  approved={(c['entry'],sha(c['args']))for c in ws.impl.policy.doc['cases']}
  need(all((views[g['id']]['object']['root_def_id'],sha(g['args']))in approved for g in req['goals']),'E_SCOPE','approved concrete inputs must be in original all-root independent Gate')
  need(req['node_id']in reg['live'],'E_STALE','exact stable consumer')
  owner=reg['live'][req['node_id']]['definition_id'];locs=[old.locator(ds,reg,req,t['ir'])for t in tt.values()if owner in {f['id']for f in t['ir']['functions']}];need(locs,'E_SCOPE','actual consumer must link')
  choices=old.family(ds,reg,req,locs[0]);need((len(choices)+1)*len(req['goals'])<=64,'E_RESOURCE','bounded complete explicit cases')
  baseline,anchors,loci=observe(req['goals'],views,tt,ds,reg,req,out/'baseline',a.trace_limit)
  conflicts=[x for x in anchors if x['relation']['status']=='conflict'];rows=[]
  for k,ch in enumerate(choices):
   p=out/f'candidate-{k}';p.mkdir();ed={'op':'standard_replace_leaf_v1','node_id':req['node_id'],'old_node_sha':req['old_node_sha'],'value':ch['value']};row={'choice':ch,'edit':ed,'status':'unknown','roots':[],'anchors':[]}
   try:
    b,prep,report=ws.impl.profile.plan(snap,ed);ws.impl.profile.require_ready(report,report['preview_token'])
    need(sha(report['identity_registry'])==sha(reg)and sha(direct.wire_from_direct(b)[1])==sha(pr),'E_GATE','stable original identity or ports changed')
    save(p/'preview.json',report);gt,_=ws.impl.profile.validate(snap,b,prep,report);save(p/'actual-gate.json',gt)
    need(gt['status']=='tested'and gt['spec_sha']==policy and gt['program_sha']==sha(b)and set(gt['multi_entry']['entries'])==set(tt)and len(gt['cases'])==len(snap['gate']['cases']),'E_GATE','original entire multi-root Gate differs')
    ts=transports(ws,b,pin['revision']+1,gt,p/'transport',trace);rr={**req,'old_node_sha':sha(ch['value'])}
    rs,aa,ll=observe(req['goals'],views,ts,direct.defs_raw(b),reg,rr,p/'actual',a.trace_limit)
    need(set(loci)==set(ll)and all(all(ll[f][key]==loci[f][key]for key in ('owner','path','target','port_id','abi_name'))for f in loci),'E_DIFF','candidate changed linked consumer identity')
    row.update(roots=rs,anchors=[x for x in aa if x['relation']['status']=='observed_match'],status='conflict'if any(x['status']=='CONFLICT'for x in rs)else'all_match'if all(x['status']=='MATCH'for x in rs)else'unknown',candidate_source_sha256=sha(b),actual_gate=gt,preview=report)
   except Exception as e:
    if not hasattr(e,'code'):raise
    row.update(status='refused'if e.code in ('E_TYPE','E_REF','E_MATCH','E_VALIDATOR')else'unknown',error_code=e.code,reason=str(e))
   rows.append(row)
  wins=[x for x in rows if x['status']=='all_match'];missing=[x['root']for x in baseline if not x['cases']]
  def key(a):r=a['relation'];return a['root'],a['goal_id'],r['from'],r['to'],r['kind']
  all_conflicting={(r['root'],x['goal_id'])for r in baseline for x in r['cases']if x['status']=='conflict'}
  result={'ok':True,'schema':'bind.standard-multi-connection-goal-repair-report-v1','program':pin,'approved_goal_pins':gpins,'approved_policy_sha256':policy,'accepted_transports':{f:t['receipt']for f,t in tt.items()},'identity_registry_sha256':sha(reg),'port_registry_sha256':sha(pr),'authority':sc,'components':comp,'ranked_roots':baseline,'baseline_exact_consumer_conflicts':conflicts,'missing_independent_goal_roots':missing,'candidates':rows,'proposal':None,'status':'UNKNOWN','publication':'NOT_PUBLISHED','approval_granted':False,'scope':'exact finite explicit consumer candidates; ranking actual witnessed contradiction counts only; independent goals for every original approved root required for unique proposal'}
  if conflicts and not missing and all(r['status']in ('MATCH','CONFLICT')for r in baseline)and all_conflicting<={(x['root'],x['goal_id'])for x in conflicts}and len(wins)==1 and all(x['status']in ('conflict','all_match','refused')for x in rows)and {key(x)for x in conflicts}<={key(x)for x in wins[0]['anchors']}:
   result.update(status='VERIFIED_STANDARD_MULTI_ROOT_UNIQUE_CONNECTION_REPAIR_DRAFT',proposal=wins[0])
  need(ws.read(pin)==snap and scope(ws,snap)==sc and prior.components()==comp and raw(a.request)==rh and prior.goal_views(cli,req['goals'])[1]==gpins,'E_STALE','original accepted project/independent GoalStore changed')
  save(out/'standard-multi-connection-goal-repair.json',result);return result,0
 finally:ws.close()
