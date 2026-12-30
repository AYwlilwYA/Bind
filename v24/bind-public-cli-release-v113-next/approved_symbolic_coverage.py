"""Minimum coverage of explicit path objectives within a known approved catalog.

An approved input hash is not a symbolic predicate or recoverable input.
Require exact independently supplied case bytes, verify their approval hash
and finite-domain membership, then use exact checked static predictions and
SMT set cover. Optimum is scoped ONLY to this complete known catalog.
Every selected candidate executes actual bundle and independent IR and
independently aligns against the unchanged approved GoalStore.
"""
from pathlib import Path
from experiments.object_view import Error,need,sha,canon
import typed_symbolic_witness as sw
import typed_control_witness as cw
import typed_case_witness as model
import typed_match_evidence as ev
import typed_goal_alignment as ga
import branch_witness as smt
SW='cbd8504484c86051b20a6540a0172f66377fc75591ae3f307d8a6d6e524915f3'
GA='1c39da80d18a2b97ac2d8f2a697e740cc45ad3cfd69d43045dc030874434ae50'
raw=sw.raw;read=sw.read;save=sw.save;command=sw.command
def register(subs):
 p=subs.add_parser('approved-symbolic-coverage',help='bounded minimum actual witnesses for explicit objectives in independently approved concrete input catalog')
 for k in ('source','request','store','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--revision',type=int,required=True);p.add_argument('--approved-target-sha256',required=True)
 p.add_argument('--max-static-states',type=int,default=30000);p.add_argument('--max-solver-queries',type=int,default=16);p.add_argument('--solver-ms',type=int,default=500);p.add_argument('--max-actual-inputs',type=int,default=8);p.add_argument('--loop-backedges',type=int,default=8);p.add_argument('--trace-limit',type=int,default=4096)
def result_leaf(v,t,path):
 for k in path:
  if isinstance(t,dict)and 'record'in t and type(k)is str and k in t['record']:v=v[k];t=t['record'][k]
  elif isinstance(t,dict)and 'list'in t and type(k)is int and 0<=k<len(v):v=v[k];t=t['list']
  elif isinstance(t,dict)and 'map'in t and type(k)is str and type(v)is dict and v.get('type')==t and k in v['entries']:v=v['entries'][k];t=t['map']
  else:raise ValueError('explicit objective return path not retained')
 need(t=='i64'and type(v)is int,'E_TYPE','objective output condition requires i64 leaf');return v
def covers(p,o,sites,ret):
 if cw.project(cw.ordered(p,sites),{cw.key(t)for t in o['target']})!=o['target']:return False
 for q in o['result_constraints']:
  try:a=result_leaf(p['value'],ret,q['path'])
  except (ValueError,KeyError,TypeError):return False
  b=q['value']
  if not {'eq':a==b,'le':a<=b,'ge':a>=b,'lt':a<b,'gt':a>b}[q['op']]:return False
 return True
def solve_cover(rows,objectives,maxq,ms,maxactual,complete):
 """Exact cardinality search, but only over the complete supplied catalog."""
 eligible=[r for r in rows if r['prediction']is not None];names=[('p'+str(i),'Bool')for i in range(len(eligible))]
 uncovered=[o['id']for o in objectives if not any(o['id']in r['predicted_covers']for r in eligible)]
 out={'solver_queries':[],'selected_case_ids':[],'alternative_predicted_case_ids':None,'minimum_cardinality_in_complete_catalog':None,'minimum_scope':'only predicted objective coverage over independently supplied, in-domain, statically supported catalog; not full range','optimality':'UNKNOWN','optimal_set_multiplicity':'UNKNOWN','uncovered_objectives':uncovered,'reason':None}
 if uncovered:out['reason']='no complete predicted catalog coverage';return out
 def op(n,x):return x[0]if len(x)==1 else smt.expr(n,*x)
 guards=[op('or',[k for (k,_),r in zip(names,eligible)if o['id']in r['predicted_covers']])for o in objectives]
 count=op('+',[smt.expr('ite',k,'1','0')for k,_ in names])
 try:solver=smt.Solver(names,ms)
 except OSError as e:out['reason']=str(e);return out
 all_smaller_unsat=True
 def query(g):
  if len(out['solver_queries'])>=maxq:return {'status':'unknown','reason':'solver query budget'}
  x=solver.run(g,True);out['solver_queries'].append(x);return x
 for k in range(1,min(len(eligible),maxactual)+1):
  g=guards+[smt.expr('<=',count,str(k))];r=query(g)
  if r['status']=='unsat':continue
  if r['status']!='sat':all_smaller_unsat=False;continue
  m=r['model'];need(set(m)=={n for n,_ in names}and all(type(v)is bool for v in m.values()),'E_EVIDENCE','SMT cover model differs')
  selected=[q['case_id']for (n,_),q in zip(names,eligible)if m[n]]
  need(0<len(selected)<=k and all(any(o['id']in q['predicted_covers']for q in eligible if q['case_id']in selected)for o in objectives),'E_EVIDENCE','SMT selected set does not cover')
  out['selected_case_ids']=selected
  if all_smaller_unsat and complete:
   out['minimum_cardinality_in_complete_catalog']=len(selected);out['optimality']='MINIMUM_WITHIN_COMPLETE_KNOWN_CATALOG'
   # Another set of the same cardinality. Exclude exact assignment; not a
   # claim about other unprovided inputs in the symbolic domain.
   block=smt.expr('not',op('and',[n if m[n]else smt.expr('not',n)for n,_ in names]))
   extra=query(guards+[smt.expr('<=',count,str(len(selected))),block])
   if extra['status']=='sat':
    z=extra['model'];need(set(z)==set(m)and all(type(v)is bool for v in z.values()),'E_EVIDENCE','alternative set model differs')
    alt=[q['case_id']for (n,_),q in zip(names,eligible)if z[n]]
    need(len(alt)==len(selected)and set(alt)!=set(selected)and all(any(o['id']in q['predicted_covers']for q in eligible if q['case_id']in alt)for o in objectives),'E_EVIDENCE','alternative set not equivalent coverage')
    out['optimal_set_multiplicity']='MULTIPLE_PREDICTED_OPTIMAL_SETS';out['alternative_predicted_case_ids']=alt
   elif extra['status']=='unsat':out['optimal_set_multiplicity']='UNIQUE_PREDICTED_OPTIMAL_SET_WITHIN_CATALOG'
  else:out['reason']='partial static catalog or undecided smaller cardinality; no minimum claim'
  return out
 out['reason']='no complete catalog cover within execution/solver budget; unknown';return out
def run(cli,source,request,store,revision,approval,out,states=30000,maxq=16,ms=500,maxactual=8,backs=8,trace=4096,*,trace_core=None):
 root=Path(cli).resolve().parents[1];core=root/'bind-v39-typed-match-flow/bind-core-typed-match-flow' if trace_core is None else Path(trace_core);core_sha=raw(core)
 need(core_sha==ev.CORE if trace_core is None else core_sha==ev.CORE_VARIANT,'E_ENGINE','exact explicitly selected observer core required')
 need(raw(sw.__file__)==SW and raw(cw.__file__)==sw.CW and raw(ga.__file__)==GA and raw(smt.__file__)==sw.SMT and raw(model.__file__)==sw.tw.MODEL and raw(ev.__file__)==sw.tw.EVIDENCE,'E_ENGINE','exact frozen symbolic/typed goal/solver required')
 need(1<=states<=50000 and 1<=maxq<=32 and 1<=ms<=1000 and 1<=maxactual<=8 and 0<=backs<=16 and 1<=trace<=16384,'E_RESOURCE','bounded catalog/solver/actual budgets')
 need(type(revision)is int and revision>0 and type(approval)is str and len(approval)==64,'E_INPUT','explicit independent approved target pin required')
 need(not out.exists(),'E_INPUT','new evidence directory required');doc=read(source);req=read(request);sr,rr,gr=raw(source),raw(request),raw(store)
 need(doc.get('schema')=='bind-bundle-v1','E_SCOPE','explicit actual bundle source required')
 need(type(req)is dict and set(req)=={'schema','baseline','axes','approved_inputs','objectives'}and req['schema']=='bind.approved-symbolic-coverage-v1','E_INPUT','explicit finite domain, supplied approved inputs and path objectives required')
 need(type(req['approved_inputs'])is list and 1<=len(req['approved_inputs'])<=16 and type(req['objectives'])is list and 1<=len(req['objectives'])<=16,'E_RESOURCE','bounded known catalog and objectives')
 for a in req['approved_inputs']:need(type(a)is dict and set(a)=={'case_id','args'}and type(a['case_id'])is str and type(a['args'])is dict,'E_INPUT','exact supplied approved case input required')
 need(len({a['case_id']for a in req['approved_inputs']})==len(req['approved_inputs']),'E_INPUT','duplicate supplied approved case')
 for o in req['objectives']:
  need(type(o)is dict and set(o)=={'id','target','result_constraints'}and type(o['id'])is str and bool(o['id'])and type(o['result_constraints'])is list and len(o['result_constraints'])<=16 and all(type(q)is dict and set(q)=={'path','op','value'}and type(q['path'])is list and q['op']in ('eq','le','ge','lt','gt')and type(q['value'])is int and sw.LO<=q['value']<=sw.HI for q in o['result_constraints']),'E_INPUT','explicit objective id and i64 search constraints')
 need(len({o['id']for o in req['objectives']})==len(req['objectives']),'E_INPUT','duplicate objective ids')
 try:_,names,_,_,card=sw.domain(req)
 except model.Unknown as e:raise Error('E_INPUT',str(e))
 out.mkdir(parents=True);x,rc=command(out,'approved-view',[cli,'goal','view','--store',store,'--approved','--revision',revision]);need(rc==0 and x and x.get('ok')and x['value']['pin']['approved_sha256']==approval==sha(x['value']['object']),'E_PIN','exact independently approved target differs');view=x['value'];target=view['object']
 from typed_goal_profile import validate_common
 validate_common(target);catalog=[];byhash={}
 for c in target['cases']:byhash.setdefault(c['input_sha256'],[]).append(c['id'])
 for a in req['approved_inputs']:
  h=sha(a['args']);need(byhash.get(h)==[a['case_id']],'E_APPROVAL','exact supplied input hash does not uniquely match independently approved case')
  try:binding={k:sw.field(a['args'],v['path'])for k,v in names.items()};match=sw.concrete_args(req['baseline'],names,binding)
  except model.Unknown as e:raise Error('E_SCOPE',str(e))
  need(sha(match)==h,'E_SCOPE','approved concrete input differs from fixed domain shape/values');catalog.append({**a,'input_sha256':h})
 t,rc=command(out,'translate',[core,'translate',source,'--expect-source-sha',sha(doc)]);need(rc==0 and t and t.get('ok')and t['independent_transport_verified']and t['source_kind']=='bundle_source','E_TARGET_UNSUPPORTED','actual checked bundle admission failed')
 ir=t['ir'];ih=sha(ir);need(t['checked_ir_sha256']==ih,'E_PIN','checked IR differs');ip=out/'checked-ir.json';save(ip,ir);c,rc=command(out,'check-ir',[core,'check-ir',ip,'--expect-ir-sha',ih,'--revision',1]);need(rc==0 and c and c['checked_ir_sha256']==c['checked_ir_raw_sha256']==ih,'E_PIN','independent checked IR differs')
 entry=next(f for f in ir['functions']if f['index']==ir['entry']);need(entry['id']==target['root_def_id'],'E_SCOPE','bundle linked root differs from independently approved root')
 sites=cw.table(ir)
 for o in req['objectives']:cw.validate_target(o['target'],sites)
 rows=[];left=states
 for a in catalog:
  pred=None;why=[]
  if left<=0:why=['aggregate static catalog budget exhausted']
  else:
   try:
    r=sw.search(ir,a['args'],[],None,{'target':[],'result_constraints':[]},sites,left,1,backs);left-=r['work'];pred=r['prediction'];why=r['unknown']
   except model.Unknown as e:why=[str(e)]
  rows.append({**a,'prediction':pred,'predicted_covers':[o['id']for o in req['objectives']if pred and covers(pred,o,sites,entry['returns'])],'unknown_reasons':why})
 complete=all(r['prediction']is not None for r in rows);selection=solve_cover(rows,req['objectives'],maxq,ms,maxactual,complete)
 plan={'schema':'bind.approved-catalog-coverage-plan-v1','source_raw_sha256':sr,'request_raw_sha256':rr,'goal_store_raw_sha256':gr,'approved_target_sha256':approval,'approved_revision':revision,'checked_ir_sha256':ih,'symbolic_domain_cardinality_decimal':str(card),'explicit_objectives':req['objectives'],'rows':rows,'static_catalog_complete':complete,'static_dispatch_states':states-left,'selection':selection,'scope':'only explicitly supplied known input hashes, not inference or preimage search; path objectives are search conditions, not new approvals'}
 pp=out/'prediction.json';save(pp,plan);ph=raw(pp)
 result={'ok':True,'schema':'bind.approved-symbolic-coverage-v1','status':'UNKNOWN','business_approval':'exact independent concrete case only','approved_target_sha256':approval,'approved_revision':revision,'symbolic_domain_cardinality_decimal':str(card),'known_approved_catalog_count':len(catalog),'approved_goal_case_count':len(target['cases']),'static_dispatch_states':states-left,'static_catalog_complete':complete,'prediction_raw_sha256':ph,'coverage_matrix':[{k:r[k]for k in ('case_id','input_sha256','predicted_covers','unknown_reasons')}for r in rows],'selection':{k:v for k,v in selection.items()if k!='solver_queries'},'solver_query_count':len(selection['solver_queries']),'actual_observation_pair_attempts':0,'actual_cases':[],'verified_covered_objectives':[]}
 covered=set()
 for cid in selection['selected_case_ids']:
  r=next(r for r in rows if r['case_id']==cid);p=out/('actual-case-'+str(len(result['actual_cases'])));p.mkdir();need(raw(pp)==ph and raw(source)==sr and raw(store)==gr,'E_PIN','frozen prediction/source/approval changed before actual')
  result['actual_observation_pair_attempts']+=1;opts=['--args',canon(r['args']).decode(),'--trace-limit',trace,'--revision','1','--typed-match-flow-trace']
  a,ar=command(p,'actual-source',[core,'run',source,'--expect-source-sha',sha(doc),*opts]);b,br=command(p,'actual-ir',[core,'run-ir',ip,'--expect-ir-sha',ih,*opts])
  case={'case_id':cid,'input_sha256':r['input_sha256'],'actual_path_status':'UNKNOWN','approved_goal_status':'unknown','actual_covers':[]}
  if ar==br==0 and a and b and a.get('ok')and b.get('ok'):
   need(a['value']==b['value']and a['steps']==b['steps']and a['trace']['events']==b['trace']['events'],'E_EVIDENCE','actual bundle source/IR event divergence')
   obs=[];als=[]
   for k,f,d,x in [('source',source,sha(doc),a),('checked-ir',ip,ih,b)]:
    j=ev.jmake({'core_sha256':core_sha,'kind':k,'canonical_sha256':d,'raw_sha256':raw(f),'revision':1},entry['id'],r['args'],x,trace);save(p/(k+'-journal.json'),j);obs.append(model.actual_path(j,ir));al=ga.align(target,j,ir);save(p/(k+'-alignment.json'),al);als.append(al)
   need(obs[0]==obs[1]and {k:v for k,v in als[0].items()if k!='journal_sha256'}=={k:v for k,v in als[1].items()if k!='journal_sha256'},'E_EVIDENCE','independent actual journal/goal alignment diverges')
   al=als[0];need(al['target_sha256']==approval and al['checked_ir_sha256']==ih and (al.get('case_id')==cid or al['status']=='unknown'and al.get('case_id') is None),'E_PIN','actual independent approved case differs')
   case['approved_goal_status']=al['status'];case['actual_observation_count']=len(al['observations']);case['actual_relation_count']=len(al['relations'])
   if model.verify_prediction(r['prediction'],obs[0]):
    case['actual_path_status']='VERIFIED_COMPLETE';case['actual_covers']=[o['id']for o in req['objectives']if covers(obs[0],o,sites,entry['returns'])];need(case['actual_covers']==r['predicted_covers'],'E_EVIDENCE','actual objective coverage differed from pre-frozen prediction')
    case['actual_steps']=obs[0]['steps'];case['actual_visited_definitions']=len({d[0]for d in obs[0]['dispatch_path']})
    if al['status']=='observed_match':covered.update(case['actual_covers'])
  result['actual_cases'].append(case)
 result['verified_covered_objectives']=[o['id']for o in req['objectives']if o['id']in covered]
 if len(covered)==len(req['objectives']):result['status']='VERIFIED_APPROVED_CATALOG_COVERAGE'
 result['verified_selected_cover_size_at_predicted_minimum']=selection['minimum_cardinality_in_complete_catalog'] if result['status']=='VERIFIED_APPROVED_CATALOG_COVERAGE'else None
 need(raw(pp)==ph and raw(source)==sr and raw(request)==rr and raw(store)==gr and raw(core)==core_sha,'E_PIN','frozen source/goal/request/plan changed')
 save(out/'coverage.json',result);return result
def invoke(cli,a):
 v=run(cli,a.source,a.request,a.store,a.revision,a.approved_target_sha256,a.output,a.max_static_states,a.max_solver_queries,a.solver_ms,a.max_actual_inputs,a.loop_backedges,a.trace_limit)
 return {**v,'evidence':str(a.output/'coverage.json')},0
