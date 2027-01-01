"""Independent finite catalog witness selection for strictly recognized
ordinary local-closed map/fold/sum cardinality and closure-forwarding shape.
Predict first, then compare actual source/independent IR ordered events.
No globally unreachable claim, guessed capture value, approval or publication.
"""
from pathlib import Path
import itertools,shutil,json,textwrap
from experiments.object_view import need,sha,Error
from standard_goal_workflow import raw,save,prior
import standard_local_closed_observed_flow as observer
import standard_local_closed_revision_flow as rev
import standard_locked_dual_guard_alignment as render
import flow_diagram as graph
SCHEMA='bind.standard-local-closed-catalog-coverage-v1'
REVISION='79e1853955bb614c61809e9b35a8d141503e86a637ff256759969e45e3217244'
def register(subs):
 p=subs.add_parser('standard-local-closed-catalog-coverage',help='automatically choose minimum missing local higher-order branch/invoke witnesses from bounded original approved case catalogue')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--max-witnesses',type=int,default=2);p.add_argument('--max-rows',type=int,default=8)
def require(v,msg):need(v,'E_SCOPE','unsupported exact cardinality pattern: '+msg)
def disk_guard(out):need(shutil.disk_usage(out).free>=85*1024*1024,'E_RESOURCE','85MiB diagnostic evidence floor')
def seq(f,ops):
 c=f['code'];require([x['pc']for x in c]==list(range(len(c)))and [x['op']for x in c]==ops.split(),'complete checked operator sequence '+f['id']);return c
def op(c,i,name,n):require(c[i]['primitive']==name and c[i]['b']==n,'primitive/arity')
def literal(c,i,v):require(type(c[i]['literal'])is type(v)and c[i]['literal']==v,'exact literal')
def slots(f):
 ps={p['slot']:p for p in f['ports']};require(len(ps)==len(f['ports']),'unique formal slots');return ps
def formal(f,slot):
 p=slots(f).get(slot);require(p is not None,'exact formal load slot');return p
def load(c,i,slot):require(c[i]['a']==slot,'exact local/formal load slot')
def bind(c,i,slot):require(c[i]['a']==slot,'exact local store slot')
def ends(f,c):require(f['exits']==['value']and c[-1]['op']=='end','normal value exit')
def call_target(c,i,byidx):
 f=byidx.get(c[i]['a']);require(f is not None,'exact checked static target');return f
def edge_slots(c,i,f,ss):
 require(len(c[i]['edges'])==c[i]['b']==len(ss)and [f['ports'][j]['slot']for j in c[i]['edges']]==ss,'checked evaluation edge destination slot order')
def closure_proof(t,f,i,target):
 path=i['path'];n=t['locator'](f['id'],path,'expr');rows=[q for q in t['proof']['closure_constructions']if q['owner']==f['id']and prior.path_text(q['owner'],q['path'])==path]
 require(len(rows)==1 and rows[0]['target']==target['id']and rows[0]['edges']==i['edges']and rows[0]['refs']==i.get('refs',[]),'exact independently checked closure construction/capture')
 q=rows[0];return {'node_id':n,'owner':f['id'],'target':target['id'],'checked_pc':i['pc'],'captured_ports':q['captured_ports'],'capture_refs':q['refs'],'capture_edges':q['edges'],'scope':'static checked construction/alias proof; actual object linkage not traced'}
def site(t,f,i,k):
 n=t['locator'](f['id'],i['path'],'stmt'if k=='branch'else'expr');q=t['srcnode'](f['id'],i['path'],'stmt'if k=='branch'else'expr')
 require((k=='branch'and q['op']=='activate')or(k in ('call','invoke')and q['op']==k),'exact stable source operation anchor')
 return {'definition':f['id'],'node_id':n,'pc':i['pc'],'path':i['path'],'kind':k}
def interface(t,f,i,expected_targets):
 s=site(t,f,i,'invoke');v=t['srcnode'](f['id'],i['path'],'expr');require(v.get('value',{}).get('op')=='ref','exact owned callable ref')
 pid=v['value']['id'];z=t['interfaces'].get(pid);require(z and z[0]==f['id'],'exact owned callable declaration')
 q=z[1];require(i['literal']==[q['ports'][x['port_id']]['abi_name']for x in v['args']] and i['a']==len(v['args']),'exact checked interface ordered ABI argument names')
 allowed=t['proof']['interface_targets'].get(q['interface_id']);require(allowed is not None and set(allowed)==set(expected_targets),'explicit closure construction/forwarding exactly bounds target set')
 s.update(owner_callable_port_id=pid,derived_interface_id=q['interface_id'],ordered_interface_abi=list(i['literal']),static_allowed_targets=list(allowed));return s
def app_shape(t):
 ir=t['ir'];pr=t['proof'];fs=t['fns'];ix={x['index']:x for x in ir['functions']};root=fs[pr['root']]
 require(ir['schema']==1 and not ir['imports']and set(fs)==set(pr['reachable_defs']),'exact closed checked schema1 graph')
 # Whole root shape: two map applications with distinct constructed
 # callbacks, data flow through declared bindings, then total reduction.
 r=seq(root,'load closure load call bind closure load call bind load load call record end');ends(root,r)
 ra,rb=call_target(r,1,ix),call_target(r,5,ix);mf=call_target(r,3,ix);require(call_target(r,7,ix)==mf and ra!=rb,'two distinct exact constructed callbacks, shared map target')
 sf=call_target(r,11,ix);row_slot=r[2]['a'];rp=formal(root,row_slot);require(isinstance(rp['type'],dict)and set(rp['type'])=={'list'},'root list input formal')
 first=r[4]['a'];second=r[8]['a'];require(len({row_slot,first,second})==3 and first not in slots(root) and second not in slots(root),'no overwrite original input, distinct map result slots')
 load(r,6,first);load(r,9,first);load(r,10,second)
 require(r[12]['a']==2 and type(r[12]['literal'])is list and len(r[12]['literal'])==2 and len(set(r[12]['literal']))==2,'root record exposes first mapped list and sum')
 output_field=r[12]['literal'][0];rt=root['returns'];require(type(rt)is dict and set(rt)=={'record'}and set(rt['record'])==set(r[12]['literal'])and type(rt['record'][output_field])is dict and set(rt['record'][output_field])=={'list'},'root typed output list exact field')
 ca=closure_proof(t,root,r[1],ra);cb=closure_proof(t,root,r[5],rb)
 require(r[1]['b']==1 and r[1].get('refs',[])==[r[0]['a']] and r[0]['a'] in slots(root)and r[5]['b']==0 and not r[5].get('refs',[]),'exact first immutable formal alias construction and second zero-capture construction')
 # Existing proof has exact immutable alias capture/control scope. Restrict
 # each callback to normal linear pure local data instructions; no hidden
 # control/invoke or cardinality-dependent dispatch of its own.
 for f in (ra,rb):
  code=f['code'];ends(f,code);require([z['pc']for z in code]==list(range(len(code)))and [z['pc']for z in code if z['op']=='end']==[len(code)-1] and all(z['op']in ('load','const','prim','record','list','bind','unbind','pop','dup','end')for z in code),'linear selected mapper body without hidden control/effects')
 # Whole map: len==0 early normal return; first invoke and one-element
 # list; a fresh closed step capturing the same immutable mapper; slice
 # exactly from 1 to len and call fold with initial one-element list.
 m=seq(mf,'load prim const prim jump_false const end jump load load const prim invoke list bind load closure load const load prim prim load call end');ends(mf,m)
 values=m[0]['a'];mapper=m[8]['a'];require(values!=mapper and set(slots(mf))=={values,mapper},'two exact map formal slots')
 require(type(formal(mf,values)['type'])is dict and set(formal(mf,values)['type'])=={'list'}and type(formal(mf,mapper)['type'])is dict and set(formal(mf,mapper)['type'])=={'closure'},'map list and callable formal types')
 op(m,1,'len',1);literal(m,2,0);op(m,3,'eq',2);require(m[4]['a']==8 and m[7]['a']==8,'map empty condition branch targets');literal(m,5,[])
 load(m,9,values);literal(m,10,0);op(m,11,'get',2);require(m[13]['a']==1,'exact singleton first mapped result');acc=m[14]['a'];require(acc not in slots(mf),'map local accumulator')
 load(m,15,mapper);load(m,17,values);literal(m,18,1);load(m,19,values);op(m,20,'len',1);op(m,21,'slice',3);load(m,22,acc)
 st=call_target(m,16,ix);ff=call_target(m,23,ix);mc=closure_proof(t,mf,m[16],st)
 require(m[16].get('refs',[])==[mapper]and len(mc['captured_ports'])==1,'map step capture aliases exact immutable current mapper formal')
 # Root map calls supply closure then rows/list exactly to inferred formals.
 edge_slots(r,3,mf,[mapper,values]);edge_slots(r,7,mf,[mapper,values])
 # Whole fold: bind initial/cursor, index<len(tail); one exact step
 # invoke, consume returned value, stop flag, else increment, normal end.
 f=seq(ff,'load bind const bind load load prim prim jump_false load load load load prim invoke bind load const prim bind load const prim jump_false load end jump load const prim bind jump load end');ends(ff,f)
 initial=f[0]['a'];state=f[1]['a'];cur=f[3]['a'];tail=f[5]['a'];step=f[9]['a'];res=f[15]['a'];require(set(slots(ff))=={initial,tail,step}and len({initial,tail,step,state,cur,res})==6,'exact distinct fold formals and locals')
 edge_slots(m,23,ff,[step,tail,initial]);literal(f,2,0);load(f,4,cur);op(f,6,'len',1);op(f,7,'lt',2);require(f[8]['a']==32,'fold guard exit')
 load(f,10,state);load(f,11,tail);load(f,12,cur);op(f,13,'get',2);load(f,16,res);op(f,18,'get',2);bind(f,19,state);load(f,20,res);op(f,22,'get',2);require(f[23]['a']==27 and f[26]['a']==27,'fold stop branch and post-arm targets')
 load(f,24,state);load(f,27,cur);literal(f,28,1);op(f,29,'add',2);bind(f,30,cur);require(f[31]['a']==4,'fold only increment backedge');load(f,32,state)
 # Whole step: literal stop false + one append of one actual mapper
 # invocation to accumulator, precise record fields.
 s=seq(st,'const load load load invoke prim record end');ends(st,s);literal(s,0,False);op(s,5,'append',2)
 sacc=s[1]['a'];smapper=s[2]['a'];sitem=s[3]['a'];require(set(slots(st))=={sacc,smapper,sitem}and len({sacc,smapper,sitem})==3,'exact step formal slots')
 require(s[6]['a']==2 and type(s[6]['literal'])is list and len(s[6]['literal'])==2 and len(set(s[6]['literal']))==2,'step exact returned stop/value record')
 stop,value=s[6]['literal'];literal(f,17,value);literal(f,21,stop)
 require(m[16]['edges']==[next(j for j,z in enumerate(st['ports'])if z['slot']==smapper)],'capture exact forwarded step mapper port')
 # Actual checked callback choices are predicted from exact concrete root
 # construction and the map-step alias chain, not allowed set alone.
 mapinv=interface(t,mf,m[12],[ra['id'],rb['id']]);foldinv=interface(t,ff,f[14],[st['id']]);stepinv=interface(t,st,s[4],[ra['id'],rb['id']])
 require(stepinv['owner_callable_port_id']==mc['captured_ports'][0] and [mapinv['owner_callable_port_id'],stepinv['owner_callable_port_id']]in pr['forwarding_edges'],'exact checked mapper forwarding alias proof')
 # Verify invocation ordered ABI names against actual target formal names;
 # original callable proof bounds captures, no guess at target arguments.
 require(foldinv['ordered_interface_abi']==[formal(st,sacc)['id'],formal(st,sitem)['id']],'fold exact step accumulator/item ABI')
 for target,construction in [(ra,ca),(rb,cb)]:
  p=t['ds'][target['id']]['ports'];captured=set(construction['captured_ports']);un=[v['abi_name']for pid,v in p.items()if pid not in captured]
  require(len(un)==1 and mapinv['ordered_interface_abi']==stepinv['ordered_interface_abi']==un,'exact same mapper provided item ABI')
 # Sum body only index<len input, get item, add, increment and normal end.
 z=seq(sf,'const bind const bind load load prim prim jump_false load load load prim prim bind load const prim bind jump load end');ends(sf,z)
 total=z[1]['a'];j=z[3]['a'];sv=z[5]['a'];require(set(slots(sf))=={sv}and len({total,j,sv})==3,'sum distinct formal and locals')
 literal(z,0,0);literal(z,2,0);load(z,4,j);op(z,6,'len',1);op(z,7,'lt',2);require(z[8]['a']==20,'sum loop exit');load(z,9,total);load(z,10,sv);load(z,11,j);op(z,12,'get',2);op(z,13,'add',2);bind(z,14,total);load(z,15,j);literal(z,16,1);op(z,17,'add',2);bind(z,18,j);require(z[19]['a']==4,'sum only increment backedge');load(z,20,total);edge_slots(r,11,sf,[sv])
 require(len({root['id'],mf['id'],ff['id'],st['id'],sf['id'],ra['id'],rb['id']})==7 and set(fs)=={root['id'],mf['id'],ff['id'],st['id'],sf['id'],ra['id'],rb['id']},'exact whole reachable cardinality-composed graph; no additional hidden sites')
 return {'root':root['id'],'root_list_abi':rp['id'],'root_output_list_field':output_field,'root_map_stages':[{'call':site(t,root,r[3],'call'),'static_closure':ca},{'call':site(t,root,r[7],'call'),'static_closure':cb}],'root_sum_stage':site(t,root,r[11],'call'),'map_branch':site(t,mf,m[4],'branch'),'map_invoke':mapinv,'map_fold_call':site(t,mf,m[23],'call'),'step_closure':mc,'fold_guard':site(t,ff,f[8],'branch'),'fold_stop':site(t,ff,f[23],'branch'),'fold_invoke':foldinv,'step_invoke':stepinv,'sum_guard':site(t,sf,z[8],'branch'),'checked_code_sha256_by_def':{f['id']:sha(f['code'])for f in fs.values()},'scope':'whole exact checked map/fold/step/sum cardinality pattern and static constructors/immutable forwarding; predicts normal selected case branch/target sequence, not runtime capture object or value'}
def forecast(c,sh,maxrows):
 args=c['args'];xs=args.get(sh['root_list_abi']);require(type(xs)is list and len(xs)<=maxrows,'selected bounded explicit original root list input')
 n=len(xs);expected=c['expected'];require(type(expected)is dict and type(expected.get(sh['root_output_list_field']))is list and len(expected[sh['root_output_list_field']])==n,'original independently approved output list cardinality crosscheck')
 events=[]
 def br(stage,s,v):events.append({'stage_call_node_id':stage,'kind':'branch','node_id':s['node_id'],'condition':v})
 def iv(stage,s,t):events.append({'stage_call_node_id':stage,'kind':'invoke','node_id':s['node_id'],'target':t})
 for st in sh['root_map_stages']:
  stage=st['call']['node_id'];target=st['static_closure']['target'];br(stage,sh['map_branch'],n==0)
  if n:
   iv(stage,sh['map_invoke'],target)
   for _ in range(n-1):
    br(stage,sh['fold_guard'],True);iv(stage,sh['fold_invoke'],sh['step_closure']['target']);iv(stage,sh['step_invoke'],target);br(stage,sh['fold_stop'],False)
   br(stage,sh['fold_guard'],False)
 stage=sh['root_sum_stage']['node_id']
 for _ in range(n):br(stage,sh['sum_guard'],True)
 br(stage,sh['sum_guard'],False)
 def key(e):return [e['stage_call_node_id'],e['kind'],e['node_id'],str(e['condition']).lower()if e['kind']=='branch'else e['target']]
 cov=sorted({tuple(key(e))for e in events})
 return {'case_id':c['id'],'input_sha256':sha(args),'independently_approved_full_result_sha256':sha(expected),'root_input_count':n,'predicted_events':events,'predicted_features':[list(z)for z in cov],'independent_output_cardinality':'MATCH','scope':'conditional normal-return exact finite cardinality route prediction; no independently approved control path'}
def choose(rows,seed,maxw):
 def fs(r):return {tuple(e)for e in r['predicted_features']}
 allf=set().union(*(fs(r)for r in rows));missing=allf-fs(seed);others=[r for r in rows if r['case_id']!=seed['case_id']]
 z={'missing_after_predicted_seed':[list(q)for q in sorted(missing)],'scope':'minimum only within explicitly enumerated bounded approved predicted catalogue'}
 if not missing:return {**z,'status':'NO_PREDICTED_GAPS','selected_case_ids':[],'minimum_case_count':0,'minimum_count_alternatives':1}
 for n in range(1,min(maxw,len(others))+1):
  sets=[q for q in itertools.combinations(others,n)if missing<=set().union(*(fs(r)for r in q))]
  if sets:
   best=min(sets,key=lambda q:(sum(r['root_input_count']for r in q),tuple(sorted(r['case_id']for r in q))))
   return {**z,'status':'MINIMUM_IN_EXPLICIT_FINITE_CATALOG','selected_case_ids':[r['case_id']for r in best],'minimum_case_count':n,'minimum_count_alternatives':len(sets),'tie_break':'minimum total input list items then case IDs'}
 return {**z,'status':'UNKNOWN','selected_case_ids':[],'reason':'no complete selected witness set inside case/budget; not global infeasibility'}
def actual_projection(q,shape):
 events=q['actual_lifecycle_events'];calls=q['actual_calls_in_observed_order'];ctx={};out=[]
 for e in events:
  k=e['kind'];a=e['context']
  if k=='activation':
   if e['parent_context'] is None:ctx[a]=None
   else:
    call=calls[e['call_index']];stage=ctx[e['parent_context']]
    if e['parent_context'] in ctx and stage is None:
     require(call['caller']==shape['root'],'exact actual root stage call owner');stage=call['node_id']
    ctx[a]=stage
    if call['call_kind']=='invoke':out.append({'stage_call_node_id':stage,'kind':'invoke','node_id':call['node_id'],'target':call['actual_callee']})
  elif k=='branch':out.append({'stage_call_node_id':ctx[a],'kind':'branch','node_id':e['node_id'],'condition':e['actual_condition']})
 return out
def compare(pred,obs,shape):
 r={'case_id':pred['case_id'],'actual':obs,'status':'UNKNOWN','actual_features':[],'first_divergence':None}
 if obs['flow_status']!='OBSERVED_COMPLETE':return r
 try:q=actual_projection(obs['flow'],shape)
 except Error as e:
  if e.code!='E_SCOPE':raise
  r['reason']=str(e);return r
 p=pred['predicted_events'];r['actual_selected_events']=q
 if p!=q:
  i=next(i for i in range(max(len(p),len(q)))if (p[i]if i<len(p)else None)!=(q[i]if i<len(q)else None))
  r.update(status='CONFLICT_OBSERVED_ROUTE',first_divergence={'index':i,'predicted':p[i]if i<len(p)else None,'actual':q[i]if i<len(q)else None,'scope':'first differing stable branch/invoke in exact projected sequence, not proof of business defect or permitted fix'});return r
 r.update(status='VERIFIED_ROUTE'if obs['final_status']=='MATCH'else'CONFLICT_INDEPENDENT_FULL_RESULT',actual_features=pred['predicted_features']);return r
def branch_outcome_view(rep):
 # Include both boolean outcomes of every exact structural branch in the
 # recognized stage, not just the union of convenient predicted witnesses.
 # Reachability is positive concrete actual evidence only, no global UNSAT.
 sh=rep.get('checked_shape')
 if not sh:return {'status':'UNKNOWN_UNSUPPORTED_SHAPE','outcomes':[]}
 pred={tuple(e)for z in rep.get('predictions',[])for e in z['predicted_features']};seen={tuple(e)for z in rep.get('actuals',[])if z['status']=='VERIFIED_ROUTE'for e in z['actual_features']}
 roles=[]
 for st in sh['root_map_stages']:
  stage=st['call']['node_id']
  for name in ('map_branch','fold_guard','fold_stop'):roles.append((stage,name,sh[name]['node_id']))
 roles.append((sh['root_sum_stage']['node_id'],'sum_guard',sh['sum_guard']['node_id']))
 rows=[]
 for stage,role,node in roles:
  for v in ('false','true'):
   q=(stage,'branch',node,v);rows.append({'stage_call_node_id':stage,'branch_role':role,'node_id':node,'outcome':v=='true','predicted_in_declared_catalog':q in pred,'observed_on_selected_verified_input':q in seen,'status':'OBSERVED_REACHABLE_ON_SELECTED_INPUT'if q in seen else'UNKNOWN_NOT_OBSERVED'})
 return {'status':'LOCAL_STRUCTURAL_BRANCH_OUTCOMES_ONLY','outcomes':rows,'scope':'positive actual reachable witness only; unknown not observed, no global unreachability or independent desired path'}
def diagram(rep):
 lines=['digraph coverage {','graph [rankdir=TB,bgcolor="white",pad=.18,nodesep=.24,ranksep=.33];','node [fontname="Noto Sans CJK SC",shape=box,style="rounded,filled",fontsize=11,color="#64748b"];','edge [fontname="Noto Sans CJK SC",fontsize=9];']
 def n(k,l,c='#f8fafc'):lines.append(k+graph.attr(label=l,fillcolor=c)+';')
 def e(u,v,l=''):lines.append(u+' -> '+v+graph.attr(label=l,style='dotted',color='#64748b')+';')
 plan=rep['plan'];n('scope','明确原独立案例目录\n'+', '.join(z['case_id']+' ('+str(z['root_input_count'])+'项)'for z in rep.get('predictions',[])),'#dbeafe')
 n('plan','静态条件预测：最少补 '+str(plan.get('minimum_case_count','UNKNOWN'))+'例\n'+', '.join(plan.get('selected_case_ids',[]))+'；同数量方案 '+str(plan.get('minimum_count_alternatives','UNKNOWN'))+'\n仅限本次明确目录；非全域唯一'+('\n'+str(plan['reason'])if plan.get('reason')else''),'#fef3c7');e('scope','plan','先冻结预测')
 prev='plan'
 for i,row in enumerate(rep.get('actuals',[])):
  o=row['actual'];k='a'+str(i);p=next(x for x in rep['predictions']if x['case_id']==row['case_id']);n(k,row['case_id']+'：预测 '+str(len(p['predicted_events']))+' 观察事件\n实际 '+str(len(row.get('actual_selected_events',[])))+'，'+row['status']+'\n独立完整结果 '+o['final_status'],'#dcfce7'if row['status']=='VERIFIED_ROUTE'else'#e5e7eb');e(prev,k,'实际另行验证，不是程序控制边');prev=k
 features=rep.get('actual_new_features',[]);n('got','实际新覆盖 '+str(len(features))+' 个带上下文的分支/调用条件\n'+'\n'.join(q[0]+' / '+q[2]+' '+q[3].split('::')[-1]for q in features[:12])+('\n更多见 JSON'if len(features)>12 else'')+'\n未执行：'+', '.join(rep.get('not_revalidated_case_ids',[])), '#dcfce7'if rep.get('status')=='VERIFIED_NEW_LOCAL_CATALOG_COVERAGE'else'#e5e7eb');e(prev,'got')
 if rep.get('actual_first_divergence'):n('diff','首偏离（实际 vs 预测）\n'+'\n'.join(textwrap.wrap(json.dumps(rep['actual_first_divergence'],ensure_ascii=False),width=60)),'#fecaca');e('got','diff')
 bv=rep['branch_outcome_view'];unknown=[z for z in bv['outcomes']if z['status']=='UNKNOWN_NOT_OBSERVED'];n('unobserved','未观察的结构分支：UNKNOWN '+str(len(unknown))+' 项'+'\n'+'\n'.join(z['stage_call_node_id']+' / '+z['node_id']+' '+str(z['outcome']).lower()+'；预测目录 '+('有'if z['predicted_in_declared_catalog']else'无')for z in unknown[:6])+('\n更多见 JSON'if len(unknown)>6 else'') if bv['outcomes'] else '结构分支未知：不支持当前 checked 形状','#e5e7eb');e('got','unobserved');n('limit','原独立完整结果与条件预测分开；未批准目标控制路径 UNKNOWN。\n闭包 runtime 对象关系和未读 alias 仍 UNKNOWN；不声明通用 fold stop=true 不可达。\n未重跑全原 Gate；不自动编辑、批准或发布。','#e5e7eb');e('unobserved','limit');lines.append('}');return ('\n'.join(lines)+'\n').encode()
def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(rev.__file__)==REVISION and raw(observer.__file__)==rev.OBSERVER and raw(render.__file__)==observer.PINS['render']and raw(graph.__file__)==observer.PINS['graph'],'E_ENGINE','exact existing revision/observer/render components')
 cfg=exact_config(a.workspace);need(cfg.get('edit_profile')==rev.PROFILE and cfg.get('local_closed_data_engine_sha256')in (rev.EDITOR,rev.SIGNATURE_EDITOR,rev.RETIREMENT_EDITOR),'E_SCOPE','exact accepted current local closed editor only')
 need(1<=a.trace_limit<=16384 and 0<=a.max_witnesses<=4 and 1<=a.max_rows<=32,'E_RESOURCE','bounded declared catalog witness/trace/rows')
 r=read_json(a.request);rh=raw(a.request);need(rh==a.request_sha256 and type(r)is dict and set(r)=={'schema','original_policy_sha256','entry','seed_case_id','catalog_case_ids'}and r['schema']==SCHEMA and type(r['catalog_case_ids'])is list and 1<=len(r['catalog_case_ids'])<=8 and len(set(r['catalog_case_ids']))==len(r['catalog_case_ids']) and r['seed_case_id']in r['catalog_case_ids'],'E_INPUT','explicit original approved finite catalog and seed only')
 out=a.output;need(not out.exists(),'E_OUTPUT','new private evidence dir');out.mkdir();disk_guard(out);pin=read_json(a.pin);ws=Workspace(cfg,write=False)
 try:
  import standard_local_closed_editor as editor
  need(raw(editor.__file__)==rev.EDITOR and raw(editor.original.__file__)==observer.PINS['local']and raw(editor.original.proof.__file__)==observer.PINS['proof']and raw(editor.original.ci.__file__)==observer.PINS['ci'],'E_ENGINE','exact existing editor/local proof')
  scope=rev.resolve_editor(cfg,editor)
  snap=ws.read(pin);g=snap['gate'];need(g['spec_sha']==r['original_policy_sha256']==ws.impl.policy.hash,'E_PIN','exact original approved policy')
  p,t=rev.actual_prepare(ws,snap,editor,scope);need(p['proof']['root']==r['entry'],'E_SCOPE','exact original checked root')
  pcs={c['id']:c for c in ws.impl.policy.doc['cases']};need(len(pcs)==len(g['cases'])and all(i in pcs and pcs[i]['entry']==r['entry']for i in r['catalog_case_ids']),'E_SCOPE','only original approved selected case IDs')
  rep={'ok':True,'schema':'bind.standard-local-closed-catalog-coverage-report-v1','program':pin,'original_policy_sha256':g['spec_sha'],'original_gate_receipt_case_count':len(g['cases']),'whole_gate_reexecuted':False,'status':'UNKNOWN','checked_shape':None,'predictions':[],'plan':{'status':'UNKNOWN'},'actuals':[],'actual_new_features':[],'actual_first_divergence':None,'expected_control_path':'UNKNOWN_NOT_INDEPENDENTLY_APPROVED','approval_granted':False,'publication':'NOT_PUBLISHED'}
  try:
   shape=app_shape(t);rep['checked_shape']=shape;rows=[forecast(pcs[i],shape,a.max_rows)for i in r['catalog_case_ids']];seed=next(q for q in rows if q['case_id']==r['seed_case_id']);plan=choose(rows,seed,a.max_witnesses);rep.update(predictions=rows,plan=plan)
  except Error as e:
   if e.code!='E_SCOPE':raise
   rep['plan']={'status':'UNKNOWN','reason':str(e)}
  pp=save(out/'frozen-conditional-catalog-predictions-before-actual.json',{'program':pin,'request_sha256':rh,'original_policy_sha256':g['spec_sha'],'shape':rep['checked_shape'],'predictions':rep['predictions'],'plan':rep['plan']});ph=raw(pp)
  if rep['predictions']:
   selected=[r['seed_case_id']]+rep['plan']['selected_case_ids'];by={q['case_id']:q for q in rep['predictions']}
   for j,i in enumerate(selected):
    disk_guard(out);need(raw(pp)==ph,'E_PIN','frozen conditional predictions changed');obs=observer.observe(p,snap,pcs[i],out/f'case-{j}',a,t,editor.original);z=compare(by[i],obs,rep['checked_shape']);rep['actuals'].append(z)
    if z.get('first_divergence') and rep['actual_first_divergence'] is None:rep['actual_first_divergence']=z['first_divergence']
    # Do not run additional predicted candidates if seed/current evidence
    # invalidates model or is incomplete.
    if z['status']!='VERIFIED_ROUTE':break
   if len(rep['actuals'])==len(selected)and all(q['status']=='VERIFIED_ROUTE'for q in rep['actuals']):
    base={tuple(e)for e in rep['actuals'][0]['actual_features']};seen=set().union(*(set(map(tuple,q['actual_features']))for q in rep['actuals']));rep['actual_new_features']=[list(q)for q in sorted(seen-base)]
    if rep['plan']['status']=='MINIMUM_IN_EXPLICIT_FINITE_CATALOG'and {tuple(q)for q in rep['plan']['missing_after_predicted_seed']}<=seen-base:rep['status']='VERIFIED_NEW_LOCAL_CATALOG_COVERAGE'
    elif rep['plan']['status']=='NO_PREDICTED_GAPS':rep['status']='VERIFIED_NO_PREDICTED_CATALOG_GAPS'
  if any(z['status']=='CONFLICT_OBSERVED_ROUTE'for z in rep['actuals']):rep['status']='CONFLICT_OBSERVED_ROUTE'
  elif any(z['status']=='CONFLICT_INDEPENDENT_FULL_RESULT'for z in rep['actuals']):rep['status']='CONFLICT_INDEPENDENT_FULL_RESULT'
  rep['prediction_before_actual_raw_sha256']=ph;rep['not_revalidated_case_ids']=[i for i in pcs if i not in {q['case_id']for q in rep['actuals']}]
  need(ws.read(pin)==snap and raw(pp)==ph and raw(a.request)==rh,'E_STALE','accepted authority, independent request or frozen prediction changed')
  rep['branch_outcome_view']=branch_outcome_view(rep);dot=diagram(rep);svg=render.safe_svg(dot);(out/'coverage.dot').write_bytes(dot);(out/'coverage.svg').write_bytes(svg);rep['diagram']={'dot_sha256':raw(out/'coverage.dot'),'svg_sha256':raw(out/'coverage.svg')};save(out/'standard-local-closed-catalog-coverage.json',rep);return rep,0
 finally:ws.close()
