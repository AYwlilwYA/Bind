"""Finite original case catalogue: predict only the exact monomorphic first-call
subgraph of a checked concrete multi-data root, never its unsupported suffix.
No executable IR replacement, inferred desired path, approval or mutation.
"""
from pathlib import Path
import copy,itertools,tempfile,shutil
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw,save,prior
import standard_multi_data_root_flow as md
import typed_symbolic_witness as sw
import typed_control_witness as cw
SCHEMA='bind.standard-multi-data-prefix-coverage-v1'
PINS={'observer':'cf15a654fe029ec342b4e89787e327fa9c09fab01d763589a1808068e6ee717d','symbolic':'cbd8504484c86051b20a6540a0172f66377fc75591ae3f307d8a6d6e524915f3','control':'13ead50a33a2c0d8e170f4381e0491d3bc0f6d5ede613853efe13a3c3c2817f0'}
def register(subs):
 p=subs.add_parser('standard-multi-data-prefix-coverage',help='bounded original approved concrete case catalogue; predict verified monomorphic first-call prefix, actual root and selected branch witnesses')
 for k in ('workspace','pin','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--max-case-count',type=int,default=9);p.add_argument('--max-static-steps',type=int,default=12000);p.add_argument('--trace-limit',type=int,default=16384)
def exact(v,msg):need(v,'E_SCOPE',msg)
def disk(out):need(shutil.disk_usage(out).free>=85*1024*1024,'E_RESOURCE','85MiB diagnostic storage floor')
def pure(f):
 return not f['effect_mask'] and not f['may_pause'] and not f['requires_atomic'] and not f['type_params'] and sw.ev.type_ok(f['returns']) and all(sw.ev.type_ok(p['type'])for p in f['ports']) and (sw.ev.typed(f)or f['exits']==['value'])
def anchors(snap):
 x={}
 for n,r in snap['relation_report']['identity_registry']['live'].items():
  k=(r['definition_id'],prior.path_text(r['definition_id'],r['path']),r['kind']);exact(k not in x,'unique original stable registry');x[k]=n
 return x
def node(ix,f,ins,kind):
 keys=[(f,ins['path'],k)for k in (('stmt','expr')if kind in ('branch','match')else('expr',))]
 vals=[ix[k]for k in keys if k in ix];exact(len(vals)==1,'unique exact original stable instruction anchor');return vals[0]
def first_call(fs,f,args,ix):
 """The original first call must follow a straight-line checked pure
 expression prelude. Reuse existing concrete typed-value/primitive rules."""
 exact(pure(f) and set(args)=={p['id']for p in f['ports']},'exact pure monomorphic first-call prelude')
 loc={p['slot']:sw.model.typed_value(args[p['id']],p['type'],True)for p in f['ports']};st=[]
 def pop(n):exact(type(n)is int and 0<=n<=len(st),'bounded checked prelude stack');v=st[-n:]if n else [];del st[len(st)-n:] ;return v
 for pc,i in enumerate(f['code'][:64]):
  exact(i['pc']==pc,'exact original first-call instruction sequence');op=i['op']
  if op=='const':st.append(copy.deepcopy(i['literal']))
  elif op=='load':exact(i['a']in loc,'bound original formal slot');st.append(loc[i['a']])
  elif op=='list':st.append(pop(i['a']))
  elif op=='record':
   keys=i['literal'];exact(len(keys)==i['a']and len(set(keys))==len(keys),'exact checked record keys');st.append(dict(zip(keys,pop(i['a']))))
  elif op=='prim':
   exact('literal'not in i,'no attempt in pure prelude');st.append(sw.model.primitive(i['primitive'],pop(i['b'])))
  elif op=='call':
   q=fs[i['a']];exact(pure(q)and i['b']==len(q['ports'])and sorted(i['edges'])==list(range(len(q['ports']))),'complete exact ordered callee port mapping only')
   vals=pop(i['b']);exact(not st,'first call consumes original prelude stack')
   v={q['ports'][z]['id']:sw.model.typed_value(x,q['ports'][z]['type'],True)for z,x in zip(i['edges'],vals)}
   v={k:sw.model.inspect(x)for k,x in v.items()}
   return q,v,{'caller':f['id'],'callee':q['id'],'node_id':node(ix,f['id'],i,'call'),'pc':pc,'path':i['path'],'ordered_port_edges':[q['ports'][j]['id']for j in i['edges']],'derived_args_sha256':sha(v),'checked_prelude_sha256':sha(f['code'][:pc+1])}
  else:raise Error('E_SCOPE','first-call prelude has unsupported control or instruction '+op)
 raise Error('E_SCOPE','bounded first-call prelude unavailable')
def projected(fs,ir,f):
 reach=set()
 def walk(x):
  if x['index']in reach:return
  exact(pure(x),'generic/effectful function outside local prediction')
  reach.add(x['index'])
  for i in x['code']:
   if i['op']=='call':walk(fs[i['a']])
 walk(f)
 # Analysis only: original checked IR code/PC/types unchanged. No call
 # target or type is rewritten, no compiler/VM runs this projection.
 return {**ir,'entry':f['index'],'functions':[q for q in ir['functions']if q['index']in reach]}
def local_plan(t,case,ix,a):
 ir=t['ir'];fs={x['index']:x for x in ir['functions']};f=fs[ir['entry']];args=case['args'];chain=[]
 try:
  for _ in range(2):
   f,args,z=first_call(fs,f,args,ix);chain.append(z)
  sub=projected(fs,ir,f);sites=cw.table(sub);exact(0<len(sites)<=128,'bounded actual subgraph control sites')
  q=sw.search(sub,args,[],None,{'target':[],'result_constraints':[]},sites,a.max_static_steps,1,32);p=q['prediction']
  if p is None:return {'status':'UNKNOWN','reason':q['unknown'],'case_id':case['id'],'entry':case['entry']}
  b=iter(p['branches']);m=iter(p['matches']);events=[];calls=[];by={x['id']:x for x in sub['functions']}
  for name,pc,path,stack in p['dispatch_path']:
   ins=by[name]['code'][pc];exact(ins['path']==path,'original analyzed checked PC/path')
   if ins['op']=='call':
    calls.append({'caller':name,'callee':fs[ins['a']]['id'],'node_id':node(ix,name,ins,'call'),'pc':pc})
   if ins['op']=='jump_false':
    f0,pc0,pa,v,sp=next(b);exact((f0,pc0,pa)==(name,pc,path),'exact projected predicted branch order')
    events.append({'definition':name,'node_id':node(ix,name,ins,'branch'),'pc':pc,'kind':'branch','value':v,'successor_pc':sp})
   elif ins['op']=='match':
    z=next(m);exact((z['definition'],z['pc'],z['path'])==(name,pc,path),'exact projected predicted match order')
    events.append({'definition':name,'node_id':node(ix,name,ins,'match'),'pc':pc,'kind':'match','value':z['case'],'successor_pc':z['successor_pc']})
  exact(next(b,None)is None and next(m,None)is None,'no dropped predicted events')
  features=sorted({(v['definition'],v['node_id'],v['kind'],str(v['value']).lower()if v['kind']=='branch'else v['value'])for v in events})
  possible=[]
  for defn in sub['functions']:
   for ins in defn['code']:
    if ins['op']=='jump_false':possible.extend((defn['id'],node(ix,defn['id'],ins,'branch'),'branch',k)for k in ('false','true'))
    elif ins['op']=='match':possible.extend((defn['id'],node(ix,defn['id'],ins,'match'),'match',arm['case'])for arm in ins['arms'])
  return {'status':'PREDICTED_LOCAL_PREFIX','case_id':case['id'],'entry':case['entry'],'input_sha256':sha(case['args']),'independent_expected_root_result_sha256':sha(case['expected']),'independent_expected_result_tag':case['expected'].get('case')if type(case['expected'])is dict else None,'chain':chain,'local_entry':f['id'],'analysis_projection_sha256':sha(sub),'original_ir_sha256':t['h'],'local_checked_definitions':[x['id']for x in sub['functions']],'predicted_local_steps':p['steps'],'predicted_local_return_sha256':sha(p['value']),'predicted_calls':calls,'predicted_decisions':events,'features':[list(x)for x in features],'static_control_outcomes':[list(x)for x in sorted(set(possible))],'scope':'conditional bounded local prediction only; original generic/effect suffix and runtime payload provenance unknown'}
 except (Error,sw.model.Unknown,KeyError,TypeError,ValueError,StopIteration)as e:
  if isinstance(e,Error)and e.code!='E_SCOPE':raise
  return {'status':'UNKNOWN','reason':str(e),'case_id':case['id'],'entry':case['entry']}

def select(rows,cap):
 """Per-root first original baseline plus exact minimum supplementary
 input set within complete predicted subset. No claims for unknown rows."""
 def feats(z):
  return {tuple(x)for x in z['features']}|{('independently_expected_result_tag',z['independent_expected_result_tag'])}
 if not rows:return {'status':'UNKNOWN','selected':[]}
 base=rows[0];universe=set().union(*(feats(x)for x in rows));missing=universe-feats(base)
 for n in range(min(cap-1,len(rows)-1)+1):
  combos=[q for q in itertools.combinations(rows[1:],n)if missing<=set().union(*(feats(x)for x in q))]
  if combos:
   chosen=min(combos,key=lambda seq:tuple(x['case_id']for x in seq))
   return {'status':'MINIMUM_IN_EXPLICIT_PREDICTED_CATALOG','baseline':base['case_id'],'selected':[base['case_id']]+[x['case_id']for x in chosen],'minimum_supplement_count':n,'equal_cardinality_alternatives':len(combos),'predicted_missing_features_relative_baseline':[list(x)for x in sorted(missing)]}
 return {'status':'UNKNOWN_BUDGET','selected':[base['case_id']],'baseline':base['case_id']}

def verify_actual(pred,actual):
 if actual['flow_status']!='OBSERVED_COMPLETE':return {'status':'UNKNOWN','reason':'incomplete actual root flow'}
 fl=actual['flow']['actual_lifecycle_events'];act=[z for z in fl if z['kind']=='activation'];root=act[0];exact(root['definition']==pred['entry']and root['parent_context']is None,'actual original root activation')
 current=root
 for e in pred['chain']:
  descendants=[z for z in act if z['parent_context']==current['context']]
  if not descendants:return {'status':'UNKNOWN','reason':'actual first-call chain absent'}
  q=descendants[0]
  if not (q['definition']==e['callee']and q.get('caller')==e['caller']and q.get('call_node_id')==e['node_id']and q.get('checked_call_pc')==e['pc']):
   return {'status':'CONFLICT_OBSERVED_PREFIX','reason':'actual first-call chain differs'}
  current=q
 contexts={current['context']};calls=[];observed=[]
 for e in fl:
  if e['kind']=='activation' and e['parent_context']in contexts:
   contexts.add(e['context']);calls.append({'caller':e['caller'],'callee':e['definition'],'node_id':e['call_node_id'],'pc':e['checked_call_pc']})
  elif e['context']in contexts and e['kind']in ('branch','match'):
   observed.append({'definition':e['definition'],'node_id':e['node_id'],'pc':e['pc'],'kind':e['kind'],'value':e['actual'],'successor_pc':e['successor_pc']})
 if calls!=pred['predicted_calls']or observed!=pred['predicted_decisions']:
  return {'status':'CONFLICT_OBSERVED_PREFIX','actual_calls':calls,'actual_decisions':observed}
 return {'status':'VERIFIED_LOCAL_PREFIX'if actual['final_status']=='MATCH'else'CONFLICT_INDEPENDENT_ROOT_RESULT','actual_calls':calls,'actual_decisions':observed,'actual_local_context':current['context'],'scope':'exact actual selected callable/branch sequence only; local return payload not independently observed, whole-root future path UNKNOWN'}

def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(md.__file__)==PINS['observer']and raw(sw.__file__)==PINS['symbolic']and raw(cw.__file__)==PINS['control'],'E_ENGINE','exact existing checked observer and static model')
 need(3<=a.max_case_count<=9 and 1<=a.max_static_steps<=20000 and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded case/static/trace resources')
 cfg=exact_config(a.workspace);pin=read_json(a.pin);need(not a.output.exists(),'E_OUTPUT','new private output directory');a.output.mkdir();disk(a.output);ws=Workspace(cfg,write=False)
 try:
  import standard_multi_data_project as data
  need(raw(data.__file__)==md.PINS['data'],'E_ENGINE','exact existing multi-data component')
  md.data=data;s=ws.read(pin);tt=md.scope(ws,s);g=s['gate'];pcs=ws.impl.policy.doc['cases'];by={c['id']:c for c in pcs}
  exact(len(by)==len(pcs)==len(g['cases']) and len(pcs)<=48 and 1<=len(tt)<=3 and all(c['entry']in tt for c in pcs),'bounded original independently approved catalogue')
  ix=anchors(s);pred=[];plans={};receipts=[]
  for j,(f,b) in enumerate(tt.items()):
   disk(a.output)
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    t=md.transport(ws,s,b,f,Path(td)/'checked');receipts.append(t['receipt'])
    rows=[local_plan(t,c,ix,a)for c in pcs if c['entry']==f];pred.extend(rows);valid=[z for z in rows if z['status']=='PREDICTED_LOCAL_PREFIX'];plans[f]=select(valid,min(4,a.max_case_count))
  selected=[i for z in plans.values()for i in z['selected']];budget_reason=None
  if len(selected)>a.max_case_count:budget_reason='global selected witness cap insufficient for computed per-root plan';selected=[]
  plan=save(a.output/'frozen-prediction-before-runtime.json',{'program':pin,'original_policy_sha256':g['spec_sha'],'transport_receipts':receipts,'predictions':pred,'per_root_plans':plans,'selected':selected,'global_budget_reason':budget_reason,'scope':'explicit original approved catalogue only; conditional local prefix, not whole-root control prediction or an independent approved desired path'})
  ph=raw(plan);actuals=[];pm={x['case_id']:x for x in pred}
  for j,(f,b) in enumerate(tt.items()):
   if not selected:break
   disk(a.output)
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    t=md.transport(ws,s,b,f,Path(td)/'checked')
    need(t['receipt']==receipts[j]and raw(plan)==ph,'E_PIN','frozen prediction transport')
    for k,i in enumerate(plans[f]['selected']):
     disk(a.output);need(raw(plan)==ph,'E_PIN','frozen prediction changed')
     dest=a.output/f'root-{j}-case-{k}';x=md.actual(t,s,by[i],dest,SimpleNamespaceBudget(a));v=verify_actual(pm[i],x);rr=save(dest/'actual-flow.json',x);v.update(case_id=i,entry=f,actual_full_independent_result=x['final_status'],actual_source_ir_agreement=x.get('actual_source_ir_agreement',False),actual_root_flow_status=x['flow_status'],actual_flow_sha256=raw(rr));actuals.append(v)
  need(ws.read(pin)==s and raw(plan)==ph,'E_STALE','original accepted authority or prediction changed')
  coverage={}
  def observed_features(q):return {tuple((z['definition'],z['node_id'],z['kind'],str(z['value']).lower()if z['kind']=='branch'else z['value']))for z in q['actual_decisions']}
  for f in tt:
   pq=[z for z in pred if z['entry']==f and z['status']=='PREDICTED_LOCAL_PREFIX'];aq=[z for z in actuals if z['entry']==f];verified=[z for z in aq if z['status']=='VERIFIED_LOCAL_PREFIX'];possible=set().union(*(set(map(tuple,z['static_control_outcomes']))for z in pq));forecast=set().union(*(set(map(tuple,z['features']))for z in pq));seen=set().union(*(observed_features(z)for z in verified));base=observed_features(verified[0])if verified and verified[0]['case_id']==plans[f].get('baseline') else set()
   coverage[f]={'predicted_distinct_local_control_features':len(forecast),'actual_verified_local_control_features':len(seen),'actual_new_vs_verified_seed':[list(x)for x in sorted(seen-base)]if base else None,'predicted_features_not_actual_verified':[list(x)for x in sorted(forecast-seen)],'static_outcomes_not_predicted_in_declared_catalog':[list(x)for x in sorted(possible-forecast)],'scope':'all unverified outcomes UNKNOWN; not globally unreachable, independent expected tags separate'}
  ok=all(z['status']=='VERIFIED_LOCAL_PREFIX'for z in actuals)and len(actuals)==len(selected)>0 and all(z['status']=='MINIMUM_IN_EXPLICIT_PREDICTED_CATALOG'for z in plans.values())and len([z for z in pred if z['status']=='PREDICTED_LOCAL_PREFIX'])==len(pcs) and all(not z['predicted_features_not_actual_verified']for z in coverage.values())
  result={'ok':True,'schema':'bind.standard-multi-data-prefix-coverage-report-v1','program':pin,'status':'VERIFIED_SELECTED_LOCAL_PREFIX_CATALOG'if ok else'UNKNOWN','original_policy_sha256':g['spec_sha'],'original_gate_receipt_case_count':len(g['cases']),'whole_gate_reexecuted':False,'predicted_local_catalogue_count':sum(z['status']=='PREDICTED_LOCAL_PREFIX'for z in pred),'unknown_prediction_cases':[z['case_id']for z in pred if z['status']!='PREDICTED_LOCAL_PREFIX'],'selected_actual_cases':selected,'unselected_not_revalidated':[i for i in by if i not in selected],'actuals':actuals,'plans':plans,'local_control_coverage_by_root':coverage,'global_budget_reason':budget_reason,'frozen_prediction_sha256':ph,'expected_control_path':'UNKNOWN_NOT_INDEPENDENTLY_APPROVED','whole_root_branch_prediction':'UNKNOWN_UNSUPPORTED_SUFFIX','publication':'NOT_PUBLISHED','approval_granted':False,'scope':'finite explicitly approved original catalogue; local predicted decisions verified in actual root trace only; no whole-domain reachability or observed local return payload claim'}
  save(a.output/'standard-multi-data-prefix-coverage.json',result);return result,0
 finally:ws.close()
class SimpleNamespaceBudget:
 def __init__(self,a):self.trace_limit=a.trace_limit;self.budget=1000000
