"""Automatically derive bounded branch/match coverage objectives from accepted checked IR.

Uses the original symbolic executor (exact projected visits) and independent actual
fixed/observer source and IR. Unverified path patterns are UNKNOWN, not unreachable.
The approved Gate catalog is business evidence; new witnesses are observed only.
"""
import itertools
from pathlib import Path
from experiments.object_view import need,sha,canon,Error
import standard_goal_workflow as flow
import standard_ordinary_goal_scope as ordinary
import typed_symbolic_witness as sw
import typed_control_witness as cw
import typed_match_evidence as ev
import typed_node_goal_repair as prior
raw,save,read,command=flow.raw,flow.save,flow.read,flow.command

def register(subs):
 p=subs.add_parser('standard-branch-coverage',help='derive actual branch/match coverage and bounded new input witnesses; no new approval')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--goal-store',type=Path);p.add_argument('--goal-revision',type=int);p.add_argument('--goal-sha256');p.add_argument('--origin-preview',type=Path);p.add_argument('--origin-preview-sha256');p.add_argument('--repair-request',type=Path);p.add_argument('--repair-request-sha256');p.add_argument('--request-sha256',required=True);p.add_argument('--max-searches',type=int,default=8)
 p.add_argument('--max-states',type=int,default=30000);p.add_argument('--max-queries',type=int,default=64)
 p.add_argument('--solver-ms',type=int,default=250);p.add_argument('--loop-backedges',type=int,default=8);p.add_argument('--trace-limit',type=int,default=16384)

def pathrows(p,sites):
 return cw.ordered(p,sites)

def exact_actual(t,p,args,pred,limit):
 p.mkdir();sp,ip,ir,h,core,trace,rev=(t[k]for k in ('sp','ip','ir','h','core','trace','rev'))
 entry=next(f['id']for f in ir['functions']if f['index']==ir['entry']);s=sha(t['doc']);base=['--args',canon(args).decode(),'--revision',rev,'--budget',1000000]
 results=[]
 for tag,co,flag in [('fixed',core,[]),('trace',trace,['--typed-match-flow-trace','--trace-limit',limit])]:
  for kind,f,key,d in [('source',sp,'--expect-source-sha',s),('ir',ip,'--expect-ir-sha',h)]:
   x,rc=command(p,tag+'-actual-'+kind,[co,'run'if kind=='source'else'run-ir',f,key,d,*base,*flag])
   if rc or not x or not x.get('ok'):return {'status':'UNKNOWN','reason':'actual execution failed','component':tag+'-'+kind,'code':x.get('code')if x else None}
   need(x['revision']==rev and x['checked_ir_sha256']==h and x['entry']==entry,'E_PIN','actual wire/entry/revision differs');results.append(x)
 need(all(prior.outcome(x)==prior.outcome(results[0])for x in results)and results[2]['trace']['events']==results[3]['trace']['events'],'E_EVIDENCE','four actual executions diverge')
 aa=[]
 for kind,f,d,x in [('source',sp,s,results[2]),('checked-ir',ip,h,results[3])]:
  j=ev.jmake({'core_sha256':raw(trace),'kind':kind,'canonical_sha256':d,'raw_sha256':raw(f),'revision':rev},entry,args,x,limit);save(p/(kind+'-journal.json'),j)
  try:aa.append(sw.model.actual_path(j,ir))
  except (ValueError,KeyError,TypeError,sw.model.Unknown)as e:return {'status':'UNKNOWN','reason':str(e)}
 need(aa[0]==aa[1],'E_EVIDENCE','source/IR trace differs')
 if not sw.model.verify_prediction(pred,aa[0]):return {'status':'UNKNOWN','reason':'incomplete or differs from frozen static prediction'}
 return {'status':'VERIFIED_COMPLETE','actual_value':results[0]['value'],'actual_steps':results[0]['steps'],'control':pathrows(aa[0],cw.table(ir)),'actual_path':aa[0]}

def objective(k,i,values):
 return {'id':sha([list(k),values]),'kind':'branch'if i['op']=='jump_false'else'match','definition':k[0],'pc':k[1],'source_path':k[2],'visits':list(values)}
def occurrences(rows,q):
 vals=[r['value']for r in rows if (r['def_id'],r['pc'],r['source_path'])==(q['definition'],q['pc'],q['source_path'])]
 n=len(q['visits']);return any(vals[i:i+n]==q['visits']for i in range(len(vals)-n+1))
def targets(q):
 return [{'def_id':q['definition'],'pc':q['pc'],'source_path':q['source_path'],'kind':q['kind'],'value':v}for v in q['visits']]

def predict(ir,args,sites,states,backs):
 try:return sw.search(ir,args,[],None,{'target':[],'result_constraints':[]},sites,states,1,backs)
 except (sw.model.Unknown,KeyError,TypeError,ValueError)as e:return {'prediction':None,'unknown':[str(e)]}

def invoke(a,Workspace,exact_config,read_json,cli):
 cfg=exact_config(a.workspace)
 scope=ordinary.allowed(cfg);need(scope==ordinary.CONTROL or a.repair_request is None,'E_SCOPE','graph move goal observation does not grant old control-only repair authority')
 need(0<=a.max_searches<=16 and 1<=a.max_states<=50000 and 1<=a.max_queries<=128 and 1<=a.solver_ms<=1000 and 0<=a.loop_backedges<=16 and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded search resources')
 need(not a.output.exists(),'E_OUTPUT','new evidence directory required');rh=raw(a.request);req=read_json(a.request)
 need(rh==a.request_sha256 and set(req)=={'schema','baseline','axes','visit_window'}and req['schema']=='bind.standard-branch-coverage-v1'and type(req['visit_window'])is int and 1<=req['visit_window']<=3,'E_INPUT','explicit bounded domain and 1..3 visit window')
 try:args,names,decl,guards,card=sw.domain(req)
 except sw.model.Unknown as e:raise Error('E_INPUT',str(e))
 pin=read_json(a.pin);policy=Path(cfg['policy']);ph=raw(policy);pol=read(policy)
 need(ph==cfg['approved_spec_sha256'],'E_PIN','independent business policy differs')
 need(type(pol.get('cases'))is list and 1<=len(pol['cases'])<=32,'E_SCOPE','explicit bounded independent Gate case catalog')
 out=a.output;out.mkdir()
 goal=None;graw=None;gcase={};repair=None;repair_store_pins={}
 need((a.goal_store is None)==(a.goal_revision is None)==(a.goal_sha256 is None),'E_INPUT','complete explicit independent GoalStore revision/hash required')
 need((a.origin_preview is None)==(a.origin_preview_sha256 is None)and (a.origin_preview is None or a.goal_store is not None),'E_INPUT','paired explicit authoring receipt with independent goal only')
 if scope==ordinary.GRAPH and a.goal_store is not None:need(a.origin_preview is not None,'E_PIN','graph goal observation requires explicit original authoring preview receipt')
 need((a.repair_request is None)==(a.repair_request_sha256 is None)and (a.repair_request is None or a.goal_store is not None),'E_INPUT','complete explicit repair request and goal pin required')
 if a.goal_store:
  graw=raw(a.goal_store);v,rc=command(out,'approved-goal-view',[cli,'goal','view','--store',a.goal_store,'--approved','--revision',a.goal_revision])
  need(rc==0 and v and v.get('ok')and v['value']['pin']['approved_sha256']==a.goal_sha256==sha(v['value']['object']),'E_PIN','exact approved goal pin differs')
  approved_view=v['value'];goal=approved_view['object'];from typed_goal_profile import validate_common
  validate_common(goal)
  for c in goal['cases']:gcase.setdefault(c['input_sha256'],[]).append(c['id'])
 if a.repair_request:
  need(raw(a.repair_request)==a.repair_request_sha256,'E_PIN','explicit repair request hash differs')
  repair=read(a.repair_request);need(any(str(Path(g['store']).resolve())==str(a.goal_store.resolve())and g['revision']==a.goal_revision and g['approved_sha256']==a.goal_sha256 for g in repair['goals']),'E_PIN','repair request must include same approved goal');repair_store_pins={g['store']:raw(g['store'])for g in repair['goals']}
 ws=Workspace(cfg,write=False)
 try:
  import standard_control_clipboard_project as control
  import standard_direct_large as direct
  prior.components()
  need(raw(flow.__file__)=='07c365c179799afc969834e2c8f370245214ba9f5afd5cbd7f4cb8fd95cfb087'and raw(sw.__file__)=='cbd8504484c86051b20a6540a0172f66377fc75591ae3f307d8a6d6e524915f3'and raw(cw.__file__)==sw.CW and raw(sw.smt.__file__)==sw.SMT,'E_ENGINE','exact existing analysis components')
  snap=ws.read(pin);authority=ordinary.verify(ws,snap);save(out/'ordinary-goal-authority.json',authority)
  trace=Path(cli).resolve().parents[1]/'bind-v60-variant-observer/bind-core-typed-match-flow';need(raw(trace)==ev.CORE_VARIANT,'E_ENGINE','exact checked observer')
  t=flow.transport(ws,snap['source'],pin['revision'],flow.expected_wire(snap),out/'checked',trace);need(t is not None,'E_SCOPE','exact accepted checked typed IR unavailable')
  ir=t['ir'];sites=cw.table(ir);need(0<len(sites)<=128,'E_SCOPE','bounded linked control site inventory')
  entry=next(f['id']for f in ir['functions']if f['index']==ir['entry'])
  need(goal is None or goal['root_def_id']==entry,'E_SCOPE','independent goal root differs')
  if scope==ordinary.GRAPH and goal is not None:
   import standard_goal_wizard as wizard
   go=out/'goal-current-catalog';go.mkdir();gc,_=wizard.catalog(ws,pin,snap,'typed-match',go,cli);save(go/'catalog.json',gc)
   wizard.same_profile('typed-match',approved_view['payload']);wizard.verify_origin(ws,gc,approved_view,a.origin_preview,a.origin_preview_sha256,cli,out)
  need(all(set(c)>= {'entry','id','args','expected'}and c['entry']==entry for c in pol['cases']),'E_SCOPE','single root independently approved cases only')
  reg=snap['relation_report']['identity_registry']['live'];node={(z['definition_id'],prior.path_text(z['definition_id'],z['path'])):n for n,z in reg.items()}
  obs=[]
  for k,i in sites.items():
   vals=[False,True]if i['op']=='jump_false'else [c['case']for c in i['arms']]
   for n in range(1,req['visit_window']+1):
    need(len(vals)**n<=128,'E_RESOURCE','bounded case pattern alphabet')
    for v in itertools.product(vals,repeat=n):obs.append({**objective(k,i,v),'node_id':node.get((k[0],k[2]))})
  need(len(obs)<=2048,'E_RESOURCE','bounded derived objectives')
  cat=[]
  for c in pol['cases']:
   r=predict(ir,c['args'],sites,a.max_states,a.loop_backedges);cat.append({'id':c['id'],'args':c['args'],'expected':c['expected'],'prediction':r.get('prediction'),'unknown':r.get('unknown',[])})
  pp=out/'catalog-prediction.json';save(pp,{'program':pin,'checked_ir_sha256':t['h'],'approved_policy_sha256':ph,'independent_goal_sha256':a.goal_sha256,'independent_goal_store_raw_sha256':graw,'rows':cat,'derived_objectives':obs});pph=raw(pp)
  actual=[];covered=set()
  def goal_actual(rr,args,path):
   if goal is None:return None
   ids=gcase.get(sha(args),[])
   if len(ids)!=1:return {'status':'unknown','reason':'no unique independently approved input hash'}
   if rr['status']!='VERIFIED_COMPLETE':return {'status':'unknown','reason':'actual evidence incomplete'}
   aa=[flow.align.align(goal,read(path/(k+'-journal.json')),ir)for k in ('source','checked-ir')]
   need({k:v for k,v in aa[0].items()if k!='journal_sha256'}=={k:v for k,v in aa[1].items()if k!='journal_sha256'},'E_EVIDENCE','independent goal source/IR alignment differs')
   need(aa[0]['target_sha256']==a.goal_sha256 and aa[0]['checked_ir_sha256']==t['h']and aa[0].get('case_id')in (ids[0],None),'E_PIN','independent goal evidence differs')
   save(path/'independent-goal-alignment.json',aa[0]);return aa[0]
  for n,c in enumerate(cat):
   need(raw(pp)==pph and raw(policy)==ph and (goal is None or raw(a.goal_store)==graw),'E_PIN','catalog plan/approval changed')
   rr=exact_actual(t,out/f'approved-{n}',c['args'],c['prediction'],a.trace_limit)if c['prediction']else {'status':'UNKNOWN','reason':'static unsupported'}
   if rr['status']=='VERIFIED_COMPLETE':
    need(rr['actual_value']==c['expected'],'E_EVIDENCE','accepted approved case actual result differs')
    covered.update(q['id']for q in obs if occurrences(rr['control'],q))
   actual.append({'id':c['id'],**rr,'independent_goal':goal_actual(rr,c['args'],out/f'approved-{n}')})
  save(out/'approved-actual.json',actual)
  gaps=[q for q in obs if q['id']not in covered]
  # Prefer an uncovered single outcome, then repeated typed match visits; all gaps remain visible.
  order=sorted(gaps,key=lambda q:(len(q['visits']),q['kind']!='match',q['definition'],q['pc'],str(q['visits'])))
  search=[];selected=[];solver=None;solver_unknown=None
  if a.max_searches and gaps:
   try:solver=sw.smt.Solver(decl,a.solver_ms)
   except (OSError,ValueError)as e:solver_unknown=str(e)
  for q in order[:a.max_searches] if solver else []:
   r=None;p=None;selected_args=None
   try:
    r=sw.search(ir,args,guards,solver,{'target':targets(q),'result_constraints':[]},sites,a.max_states,a.max_queries,a.loop_backedges)
    if r['candidate'] is not None:
     selected_args=sw.concrete_args(req['baseline'],names,r['candidate']);p=predict(ir,selected_args,sites,a.max_states,a.loop_backedges)['prediction']
     if not p or r['symbolic_dispatch_path']!=p['dispatch_path']or r['symbolic_branches']!=p['branches']or r['symbolic_match_labels']!=[{k:m[k]for k in ('definition','pc','path','case','bind_slot','successor_pc')}for m in p['matches']]or not occurrences(pathrows(p,sites),q):p=None
   except (sw.model.Unknown,ValueError,KeyError,TypeError)as e:r={'unknown':[str(e)]}
   search.append({'objective':q,'search':r,'args':selected_args,'prediction':p})
   if p and not any(x['args']==selected_args for x in selected):selected.append(search[-1])
  plan=out/'gap-prediction.json';save(plan,{'program':pin,'catalog_prediction_sha256':pph,'request_sha256':rh,'approved_policy_sha256':ph,'domain_cardinality_decimal':str(card),'searches':search,'solver_unavailable':solver_unknown,'independent_goal_sha256':a.goal_sha256,'independent_goal_store_raw_sha256':graw,'scope':'exact selected-site full visits; absence of witness is UNKNOWN; not whole domain proof'});plh=raw(plan)
  new=[];newcover=set()
  for n,c in enumerate(selected):
   need(raw(plan)==plh and raw(policy)==ph and (goal is None or raw(a.goal_store)==graw),'E_PIN','frozen gap plan/approval changed')
   rr=exact_actual(t,out/f'witness-{n}',c['args'],c['prediction'],a.trace_limit)
   if rr['status']=='VERIFIED_COMPLETE':
    gained={q['id']for q in gaps if occurrences(rr['control'],q)};need(c['objective']['id']in gained,'E_EVIDENCE','witness did not cover target');newcover.update(gained)
    rr['new_objectives']=sorted(gained);rr['suggested_regression']={'args':c['args'],'expected':None,'observed_value':rr['actual_value'],'approval':'REQUIRED; observed is not desired'}
   new.append({'input':c['args'],'target':c['objective'],'actual':rr,'independent_goal':goal_actual(rr,c['args'],out/f'witness-{n}')})
  need(raw(plan)==plh and raw(pp)==pph and raw(policy)==ph and (goal is None or raw(a.goal_store)==graw) and raw(a.request)==rh and ws.read(pin)['source']==snap['source'],'E_PIN','original accepted snapshot or evidence changed')
  goal_statuses=[x['independent_goal']['status'] for x in [*actual,*new] if x.get('independent_goal')is not None]
  repair_summary=None
  if repair is not None:
   need(raw(a.repair_request)==a.repair_request_sha256 and raw(a.goal_store)==graw,'E_PIN','independent repair request or goal changed')
   if 'conflict'in goal_statuses:
    x,rc=command(out,'explicit-repair',[cli,'standard-connection-goal-repair','--workspace',a.workspace,'--pin',a.pin,'--request',a.repair_request,'--request-sha256',a.repair_request_sha256,'--output',out/'repair-evidence','--trace-limit',a.trace_limit])
    if rc==0 and x and x.get('ok'):
     repair_summary={'status':x['status'],'publication':x['publication'],'proposal_choice':(x.get('proposal')or{}).get('choice'),'candidate_statuses':[{k:r[k]for k in ('choice','status')}for r in x['candidates']],'conflict_anchors':len(x['baseline_exact_consumer_conflicts']),'evidence':str(out/'repair-evidence'/'standard-connection-goal-repair.json')}
    else:repair_summary={'status':'UNKNOWN','result':x}
   else:repair_summary={'status':'UNKNOWN','reason':'no complete observed independent goal conflict; no repair attempted'}
  need((goal is None or raw(a.goal_store)==graw)and all(raw(p)==h for p,h in repair_store_pins.items()),'E_PIN','independent approved GoalStore changed')
  need(ws.read(pin)==snap,'E_STALE','accepted exact source/snapshot changed')
  report={'ok':True,'status':'VERIFIED_ANALYSIS'if any(x['status']=='VERIFIED_COMPLETE'for x in actual)else 'UNKNOWN','independent_goal_status_counts':{k:goal_statuses.count(k)for k in sorted(set(goal_statuses))},'explicit_repair':repair_summary,'program':pin,'checked_ir_sha256':t['h'],'approved_policy_sha256':ph,'approved_cases_count':len(cat),'approved_actual_verified':sum(x['status']=='VERIFIED_COMPLETE'for x in actual),'domain_cardinality_decimal':str(card),'sites':len(sites),'coverage':[dict(q,status='APPROVED_CATALOG_OBSERVED' if q['id']in covered else 'NEW_INPUT_VERIFIED_UNAPPROVED'if q['id']in newcover else 'UNKNOWN')for q in obs],'catalog_covered':len(covered),'newly_observed':len(newcover),'unknown':len(obs)-len(covered|newcover),'searches':len(search),'witnesses':new,'scope':'finite exact catalog + bounded SMT; no global unreachable claim; no proposed expected output approved'}
  save(out/'coverage.json',report)
  return {k:v for k,v in report.items()if k not in ('coverage','witnesses')},0
 finally:ws.close()
