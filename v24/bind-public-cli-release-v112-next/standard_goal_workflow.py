"""Independent goal coverage/repair over one accepted Bind 0.1 authority.

No new language operation or profile. The only executable projection comes
from its own exact engine.lower; every proposed edit uses original Project.
"""
from pathlib import Path
import copy
from experiments.object_view import need,sha,canon,Error
import typed_node_goal_repair as prior
import approved_symbolic_coverage as coverage
import typed_match_evidence as ev
import typed_goal_alignment as align
import typed_goal_diagram as diagram
import typed_symbolic_witness as sw
import typed_control_witness as cw
raw,save,read,command=prior.raw,prior.save,prior.read,prior.command
FIXED=prior.FIXED
STANDARD_ADAPTER='50b42e14bc609a314920a8effcfd173597c756b0fb74e0310ef183ea59189b6c'
DIRECT_ADAPTER='2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08'
DIRECT_BASE_ADAPTER='8313dd3fe0b03535e23ed60cfecf8d9e7e023bb624f6d8be8a1fe4fd667644ae'
STANDARD_SPEC='a89f4c878f649afe7d8a2b0b69dcefcc20fb57cb742d03e8f2c5e71884244bd3'

def register(subs):
 p=subs.add_parser('standard-goal-workflow',help='independent goal coverage or finite verified repair on actual current Bind 0.1 project; no publication')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=4096)
 p.add_argument('--max-static-states',type=int,default=30000);p.add_argument('--max-solver-queries',type=int,default=16);p.add_argument('--solver-ms',type=int,default=500);p.add_argument('--max-actual-inputs',type=int,default=8);p.add_argument('--loop-backedges',type=int,default=8)

def transport(ws,src,rev,gate_or_prepared,p,trace):
 p.mkdir()
 engine=ws.impl.engine;core=engine.core;need(raw(core)==FIXED==engine.core_sha,'E_ENGINE','exact standard authority core required')
 b=engine.lower(src);s=sha(src);bs=sha(b)
 need(gate_or_prepared['source_sha256']==s and gate_or_prepared['transport_source_sha256']==bs,'E_PIN','accepted/candidate standard transport lock differs')
 st,sp,ip,h=prior.admit(p,b,core,trace)
 if st!='checked':return None
 ir=read(ip);need(h==gate_or_prepared['checked_ir_sha256'],'E_PIN','actual trace wire differs from actual standard Gate')
 for label,co in [('fixed',core),('trace',trace)]:
  x,rc=command(p,label+'-actual-revision-check-ir',[co,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev])
  need(rc==0 and x and x.get('ok')and x['checked_ir_sha256']==x['checked_ir_raw_sha256']==h and x['revision']==rev,'E_PIN','actual authority revision independent checked IR identity differs')
 receipt={'standard_source_sha256':s,'derived_transport_sha256':bs,'actual_checked_ir_sha256':h,'actual_program_revision':rev,'observer_core_sha256':raw(trace),'scope':'derived nonauthoritative executable projection from one accepted/candidate standard source'}
 save(p/'standard-transport-lock.json',receipt)
 return {'sp':sp,'ip':ip,'ir':ir,'h':h,'doc':b,'core':core,'trace':trace,'rev':rev,'receipt':receipt}

def actual(t,path,args,target,limit):
 path.mkdir();sp,ip,ir,h,core,trace,rev=(t[k]for k in ('sp','ip','ir','h','core','trace','rev'))
 entry=next(f['id']for f in ir['functions']if f['index']==ir['entry']);s=sha(t['doc']);base=['--args',canon(args).decode(),'--revision',rev,'--budget',1000000]
 results=[]
 for tag,co,flag in [('fixed',core,[]),('trace',trace,['--typed-match-flow-trace','--trace-limit',limit])]:
  for kind,f,key,d in [('source',sp,'--expect-source-sha',s),('ir',ip,'--expect-ir-sha',h)]:
   a,rc=command(path,tag+'-actual-'+kind,[co,'run'if kind=='source'else'run-ir',f,key,d,*base,*flag])
   if rc or not a or not a.get('ok'):return {'status':'unknown','reason':'actual core/source/IR outcome not admitted','component':tag+'-'+kind,'error_code':a.get('code')if a else None,'actual_diagnostic':a.get('message')if a else None},None
   need(a['checked_ir_sha256']==h and a['entry']==entry and a['revision']==rev,'E_PIN','actual execution differs from standard revision/wire/root');results.append(a)
 need(all(prior.outcome(a)==prior.outcome(results[0])for a in results)and results[2]['trace']['events']==results[3]['trace']['events'],'E_EVIDENCE','four actual executions differ')
 aa=[];paths=[]
 for k,f,d,a in [('source',sp,s,results[2]),('checked-ir',ip,h,results[3])]:
  j=ev.jmake({'core_sha256':raw(trace),'kind':k,'canonical_sha256':d,'raw_sha256':raw(f),'revision':rev},entry,args,a,limit)
  g=ev.Evidence(j,ir).report();al=align.align(target,j,ir)
  save(path/(k+'-journal.json'),j);save(path/(k+'-causal.json'),g);save(path/(k+'-alignment.json'),al)
  if k=='source':save(path/'comparison-cards.json',diagram.cards(target,j,al,g))
  aa.append(al)
  try:paths.append(sw.model.actual_path(j,ir))
  except (ValueError,KeyError,TypeError,sw.model.Unknown):paths.append(None)
 need({k:v for k,v in aa[0].items()if k!='journal_sha256'}=={k:v for k,v in aa[1].items()if k!='journal_sha256'} and paths[0]==paths[1],'E_EVIDENCE','actual source/IR goal or path differs')
 a=aa[0];row={'status':a['status'],'goal_case_id':a.get('case_id'),'actual_value':results[0]['value'],'actual_steps':results[0]['steps'],'actual_core_wire_agreement':True,'actual_revision':rev,'alignment':a}
 save(path/'actual-verification.json',row);return row,paths[0]

def expected_wire(s):
 g=s['gate'];return {'source_sha256':g['program_sha'],'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']}
def candidate_wire(p):return {'source_sha256':p['source_sha256'],'transport_source_sha256':p['transport_source_sha256'],'checked_ir_sha256':p['check']['checked_ir_sha256']}
def known_goals(cli,req,out):
 gs=req['goals'];need(type(gs)is list and 1<=len(gs)<=8,'E_RESOURCE','bounded complete independent input cases required')
 v,p=prior.goal_views(cli,gs,out);return v,p
def scope_anchor(t,src,reg,row,base,goalpath,defs):
 # Anchors only directly observed get-field relation at exact standard
 # source node, never a guessed producer or derived helper.
 f,p=tuple((row['definition_id'],tuple(row['path'])))
 if f in src['role_scope'] or p[-2:]!=('args',1):return []
 x=defs[f]
 for k in p[:-2]:x=x[k]
 if x.get('op')!='prim'or x.get('name')!='get':return []
 want=prior.path_text(f,p[:-2]);ff=next(z for z in t['ir']['functions']if z['id']==f);j=read(goalpath/'source-journal.json');events={z['seq']:z for z in j['actual']['trace']['events']};out=[]
 for rel in base.get('alignment',{}).get('relations',[]):
  if rel['status']!='conflict'or'expected_field' not in rel or 'actual_port_evidence' not in rel:continue
  pe=rel['actual_port_evidence'];z=events.get(pe['from'])
  if not z or z.get('kind')!='typed_flow_instruction'or z['definition']!=f or z['path']!=want:continue
  i=ff['code'][z['pc']]
  if i.get('op')=='prim'and i.get('primitive')=='get'and i['path']==want:
   out.append({'node_id':row['node_id'],'actual_pc':z['pc'],'actual_seq':z['seq'],'actual_get_path':want,'actual_field':pe['evidence']['field_path'],'approved_field':rel['expected_field'],'relation':rel})
 return out

def invoke(a,Workspace,exact_config,read_json,cli):
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')in ('standard-0.1-workbench','standard-0.1-workbench-direct-large'),'E_SCOPE','one exact accepted Bind 0.1 standard workspace only')
 need(1<=a.trace_limit<=16384,'E_RESOURCE','bounded actual trace')
 req=read_json(a.request);rh=raw(a.request);need(rh==a.request_sha256 and req.get('schema')=='bind.standard-goal-workflow-v1'and req.get('action')in ('coverage','repair'),'E_INPUT','exact standard workflow request')
 need(not a.output.exists(),'E_OUTPUT','new evidence directory');out=a.output;out.mkdir()
 ws=Workspace(cfg,write=False)
 try:
  direct=cfg.get('edit_profile')=='standard-0.1-workbench-direct-large'
  need(getattr(ws.impl.policy,'execution',None)is None,'E_SCOPE','pure typed goal observer cannot substitute for explicit virtual scheduler evidence')
  comp=prior.components()
  pin=read_json(a.pin);snap=ws.read(pin)
  if direct:
   import standard_direct_large as standard
   import standard_large_project as base_adapter
   need(raw(standard.__file__)==DIRECT_ADAPTER and raw(base_adapter.__file__)==DIRECT_BASE_ADAPTER and type(ws.impl.profile)is standard.DirectProfile,'E_ENGINE','exact canonical direct standard adapter required')
   v,labels=standard.compat(snap);_,orig,defs,reg,pr=base_adapter.state(v);src=snap['source'];query=standard.query
   pins=((standard.__file__,DIRECT_ADAPTER),(base_adapter.__file__,DIRECT_BASE_ADAPTER))
  else:
   import unified_project_profile as standard
   need(raw(standard.__file__)==STANDARD_ADAPTER and type(ws.impl.profile)is standard.StandardProfile,'E_ENGINE','exact frozen standard adapter required')
   src,orig,defs,reg,pr=standard.state(snap);query=standard.query;pins=((standard.__file__,STANDARD_ADAPTER),)
  trace=Path(cli).resolve().parents[1]/'bind-v60-variant-observer/bind-core-typed-match-flow'
  need(raw(trace)==ev.CORE_VARIANT and raw(ws.impl.engine.core)==FIXED,'E_ENGINE','exact actual and trace core only')
  views,gpins=known_goals(cli,req,out)
  policy=ws.impl.policy.hash;need(policy==snap['approved_spec_sha'],'E_PIN','original independent Policy differs')
  t=transport(ws,src,pin['revision'],expected_wire(snap),out/'accepted',trace)
  need(t is not None,'E_TARGET_UNSUPPORTED','actual exact standard source/IR not supported by typed observer')
  root=next(f['id']for f in t['ir']['functions']if f['index']==t['ir']['entry'])
  need(all(v['object']['root_def_id']==root for v in views.values()),'E_SCOPE','exact requested goal root is not standard project linked root')
  result={'ok':True,'schema':'bind.standard-goal-workflow-v1','action':req['action'],'program':pin,'accepted_transport':t['receipt'],'identity_registry_sha256':sha(reg),'port_registry_sha256':sha(pr),'approved_policy_sha256':policy,'approved_goal_pins':gpins,'publication':'NOT_PUBLISHED','status':'UNKNOWN','standard_spec_sha256':STANDARD_SPEC,'standard_adapter_sha256':pins[0][1],'standard_adapter_dependencies':[v for _,v in pins],'evidence_components':comp}
  if req['action']=='coverage':
   need(set(req)=={'schema','action','goals','coverage_request'},'E_INPUT','coverage request shape')
   gs=req['goals'];g=gs[0];need(all((x['store'],x['revision'],x['approved_sha256'])==(g['store'],g['revision'],g['approved_sha256'])for x in gs),'E_SCOPE','coverage exact one approved catalog')
   q=req['coverage_request'];need({sha(x['args'])for x in q['approved_inputs']}=={sha(x['args'])for x in gs},'E_SCOPE','known approved coverage input set differs')
   qp=save(out/'coverage-request.json',q)
   r=coverage.run(cli,t['sp'],qp,Path(g['store']),g['revision'],g['approved_sha256'],out/'coverage',a.max_static_states,a.max_solver_queries,a.solver_ms,a.max_actual_inputs,a.loop_backedges,a.trace_limit,trace_core=trace)
   plan=read(out/'coverage/prediction.json');need(plan['checked_ir_sha256']==t['h'],'E_PIN','predicted wire differs from accepted standard')
   actuals=[]
   for row in r['actual_cases']:
    c=next(x for x in plan['rows']if x['case_id']==row['case_id'])
    check,path=actual(t,out/('standard-'+row['case_id']),c['args'],views[g['id']]['object'],a.trace_limit)
    good=path is not None and sw.model.verify_prediction(c['prediction'],path)
    actuals.append({'case_id':row['case_id'],'actual':check,'accepted_revision_path_verified':good,'predicted_covers':c['predicted_covers']})
   result.update(coverage=r,accepted_revision_actuals=actuals)
   if r['status']=='VERIFIED_APPROVED_CATALOG_COVERAGE' and len(actuals)==r['actual_observation_pair_attempts'] and all(x['actual']['status']=='observed_match'and x['accepted_revision_path_verified']for x in actuals):result['status']='VERIFIED_STANDARD_APPROVED_COVERAGE'
  else:
   need(set(req)=={'schema','action','goals','node_id','old_node_sha','allowed_values'}and type(req['allowed_values'])is list and 1<=len(req['allowed_values'])<=6 and all(type(v)is str for v in req['allowed_values'])and len(set(req['allowed_values']))==len(req['allowed_values']),'E_INPUT','explicit finite literal field candidates only')
   row=query(snap,{'relation':'node','node_id':req['node_id'],'max_bytes':8192})['node']
   need(row['kind']=='expr'and row['node_sha']==req['old_node_sha']and row['value'].get('op')=='const'and type(row['value']['value'])is str,'E_STALE','exact stable field key differs')
   gs=req['goals'];need((len(req['allowed_values'])+1)*len(gs)<=28,'E_RESOURCE','actual candidate evaluation bound')
   base=[];anchors=[];p=out/'baseline';p.mkdir()
   for g in gs:
    x,_=actual(t,p/g['id'],g['args'],views[g['id']]['object'],a.trace_limit);base.append({'goal_id':g['id'],**x})
    if x['status']=='conflict':anchors.extend({'goal_id':g['id'],**z}for z in scope_anchor(t,src,reg,row,x,p/g['id'],defs))
   rows=[]
   for j,value in enumerate(req['allowed_values']):
    edit={'op':'standard_replace_leaf_v1','node_id':row['node_id'],'old_node_sha':row['node_sha'],'value':{'op':'const','value':value}};p=out/('candidate-'+str(j));p.mkdir()
    x={'value':value,'status':'unknown','edit':edit,'actual_cases':[]}
    try:
     b,prep,report=ws.impl.profile.plan(snap,edit);ws.impl.profile.require_ready(report,report['preview_token'])
     need(sha(report['identity_registry'])==sha(reg)and sha(standard.wire_from_direct(b)[1] if direct else report['port_registry'])==sha(pr),'E_GATE','candidate stable registry changed')
     save(p/'preview.json',report)
     gt,_=ws.impl.profile.validate(snap,b,prep,report);save(p/'actual-gate.json',gt)
     need(gt['status']=='tested'and gt['spec_sha']==policy and gt['program_sha']==sha(b),'E_GATE','actual independent standard candidate gate differs')
     tr=transport(ws,b,pin['revision']+1,candidate_wire(prep),p/'transport',trace)
     if tr:
      x.update(actual_gate=gt,candidate_source_sha256=sha(b),candidate_transport=tr['receipt'],preview=report)
      for g in gs:
       arow,_=actual(tr,p/g['id'],g['args'],views[g['id']]['object'],a.trace_limit);x['actual_cases'].append({'goal_id':g['id'],**arow})
      sts=[v['status']for v in x['actual_cases']];x['status']='conflict'if'conflict'in sts else'all_match'if all(v=='observed_match'for v in sts)else'unknown'
    except Exception as e:
     if not hasattr(e,'code'):raise
     if e.code in ('E_TYPE','E_REF','E_MATCH','E_VALIDATOR'):x.update(status='refused',error_code=e.code,reason=str(e))
     else:x.update(status='unknown',error_code=e.code,reason=str(e))
    rows.append(x)
   result.update(baseline=base,actual_conflict_anchors=anchors,candidates=rows,proposal=None)
   wins=[x for x in rows if x['status']=='all_match']
   if anchors and len(wins)==1 and all(x['status']in ('conflict','refused','all_match')for x in rows):
    w=wins[0]
    # Every actual wrong-field baseline relation must become matched under
    # same independent target, not just return the expected integer.
    if all(any(a['goal_id']==z['goal_id']and any((r['from'],r['to'],r['kind'],r['status'])==(z['relation']['from'],z['relation']['to'],z['relation']['kind'],'observed_match')for r in a['alignment']['relations'])for a in w['actual_cases'])for z in anchors):
     result.update(status='VERIFIED_STANDARD_UNIQUE_REPAIR_DRAFT',proposal=w)
  need(all(raw(p)==h for p,h in pins) and prior.components()==comp and ws.read(pin)==snap and raw(a.request)==rh and prior.goal_views(cli,req['goals'])[1]==gpins,'E_STALE','accepted authority or independent approval changed')
  save(out/'standard-goal-workflow.json',result);return result,0
 finally:ws.close()
