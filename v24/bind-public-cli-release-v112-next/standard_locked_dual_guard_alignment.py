"""Fresh actual locked dual-guard repair proof projected as local structured
alignment and static SVG. No caller-supplied report/trace or new source truth."""
from pathlib import Path
import json,re,shutil,subprocess,xml.etree.ElementTree as ET
from experiments.object_view import need,sha,canon
import standard_locked_dual_guard_repair as repair
import standard_locked_typed_goal_review as typed
import standard_locked_branch_goal_review as branch
import flow_diagram as graph
import typed_goal_diagram as colors
from standard_goal_workflow import raw,save,prior
from goal_leaf_profile import selector
PINS={'repair':'2187b38ed45be085066f4ce753fe1f356c9cf86d8a713094848004774f8cd52d','graph':'4b36382cbb34f2b1baf659732d54c4e24b1ffad4f19c0483295ef3aba5651fa5','colors':'4e97b524ba0d4dd0c95a980e83105bc1cab6ddd1a73537b50d70ec339388846b'}

def register(subs):
 p=subs.add_parser('standard-locked-dual-guard-alignment',help='fresh original dual repair proof and automatic local before/independent-target/candidate graph, JSON/DOT/SVG')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=4000000);p.add_argument('--solver-ms',type=int,default=250);p.add_argument('--max-queries',type=int,default=2)
 p.add_argument('--case-input-sha256');p.add_argument('--branch-node-id')

def identities(snap,loc):
 import standard_direct_large as direct
 reg=snap['relation_report']['identity_registry'];defs=direct.defs_raw(snap['source']);owner=loc['owner'];callee=loc['callee']
 def one(path,kind):
  z=[(n,r)for n,r in reg['live'].items()if r['definition_id']==owner and r['kind']==kind and prior.path_text(owner,r['path'])==path]
  need(len(z)==1,'E_STALE','exact stable local observation identity absent');return z[0]
 call_id,row=one(loc['call_path'],'expr');match_id,_=one(loc['match_path'],'stmt');branch_id,_=one(loc['branch_path'],'stmt');cond_id,_=one(loc['branch_path']+'/cond','expr')
 need(branch_id==loc['branch_node_id'],'E_PIN','fresh checked branch stable identity differs')
 call=direct.at(defs[owner],row['path']);need(call['op']=='call'and call['target']==callee,'E_PIN','actual checked call target differs')
 ports=defs[callee]['ports'];es=[]
 for j,x in enumerate(call['args']):
  aid,_=one(loc['call_path']+'/args/'+str(j)+'/value','expr');pid=x['port_id'];p=ports[pid]
  es.append({'evaluation_index':j,'stable_port_id':pid,'abi_port':p['abi_name'],'display_name':p['name'],'type':p['type'],'argument_node_id':aid})
 need(len({e['stable_port_id']for e in es})==len(es),'E_PIN','exact static call port identity')
 return {'owner_def_id':owner,'callee_def_id':callee,'branch_node_id':branch_id,'condition_node_id':cond_id,'threshold_leaf_node_id':loc['node_id'],'call_node_id':call_id,'match_node_id':match_id,'checked_call_pc':loc['call_pc'],'checked_match_pc':loc['match_pc'],'checked_branch_pc':loc['branch_pc'],'local_match_binder_slot':loc['slot'],'true_successor_pc':loc['true_successor_pc'],'false_successor_pc':loc['false_successor_pc'],'comparison':loc['comparison'],'before_literal':loc['literal'],'call_path':loc['call_path'],'match_path':loc['match_path'],'branch_path':loc['branch_path'],'ports':es}

def target_case(g,doc,h):
 x=[c for c in doc['cases']if c['input_sha256']==h];need(len(x)==1 and sha(g['args'])==h,'E_PIN','exact approved displayed input');return x[0]

def projected_stage(row,identity,expected,phase):
 if row is None:return {'phase':phase,'status':'UNKNOWN','reason':'no verified candidate execution','executed':False,'expected':expected,'actual':None,'occurrences':[]}
 zs=[x for x in row.get('branches',[])if x['branch_node_id']==identity['branch_node_id']]
 if len(zs)!=1:return {'phase':phase,'status':'UNKNOWN','reason':'complete selected actual branch evidence unavailable','executed':True,'expected':expected,'actual':None,'occurrences':[]}
 x=zs[0];need(x['expected']==expected,'E_PIN','actual proof independent expected differs')
 status=x['status'];actual=x['actual'];ps=x['operand_proofs'];need(len(actual)==len(ps),'E_EVIDENCE','operand/cardinality receipt differs')
 occurrences=[]
 for i,(v,p)in enumerate(zip(actual,ps)):
  if p is None:
   occurrences.append({'index':i,'status':'UNKNOWN','retained_condition':v,'reason':'exact actual scalar child payload proof absent','nodes':[],'flow_edges':[]});continue
  need(p['branch_node_id']==identity['branch_node_id']and p['node_id']==identity['threshold_leaf_node_id']and p['branch_pc']==identity['checked_branch_pc']and p['matched_slot']==identity['local_match_binder_slot']and p['callee']==identity['callee_def_id']and p['callsite']=={'definition':identity['owner_def_id'],'kind':'call','path':identity['call_path'],'pc':identity['checked_call_pc']}and p['actual_return_seq']+1==p['actual_match_seq']and p['actual_match_seq']+1==p['actual_branch_seq']and p['actual_condition']==v,'E_EVIDENCE','actual local witness differs from exact checked identities')
  values=p['actual_callee_input'];need(type(values)is dict and set(values)=={e['abi_port']for e in identity['ports']},'E_EVIDENCE','complete actual selected scalar producer inputs differ')
  want=expected[i]if i<len(expected)else None;st='MATCH'if i<len(expected)and v==want else'CONFLICT'
  succ=identity['true_successor_pc']if v else identity['false_successor_pc']
  nodes=[{'id':'call','kind':'actual_direct_child_call','def_id':identity['callee_def_id'],'caller_def_id':identity['owner_def_id'],'node_id':identity['call_node_id'],'pc':identity['checked_call_pc'],'context':p['callee_context'],'ports':[dict(e,actual_input=values[e['abi_port']])for e in identity['ports']]},
         {'id':'return','kind':'actual_complete_i64_sum_return','def_id':identity['callee_def_id'],'context':p['callee_context'],'seq':p['actual_return_seq'],'case':'Ok','value':p['actual_i64_operand']},
         {'id':'match','kind':'actual_checked_match_binder','def_id':identity['owner_def_id'],'node_id':identity['match_node_id'],'pc':identity['checked_match_pc'],'context':p['owner_context'],'seq':p['actual_match_seq'],'case':'Ok','slot':p['matched_slot']},
         {'id':'branch','kind':'actual_checked_branch','def_id':identity['owner_def_id'],'node_id':identity['branch_node_id'],'pc':identity['checked_branch_pc'],'context':p['owner_context'],'seq':p['actual_branch_seq'],'operand':p['actual_i64_operand'],'condition':v,'expected_condition':want,'status':st},
         {'id':'successor','kind':'actual_checked_control_successor','def_id':identity['owner_def_id'],'pc':succ,'condition':v,'status':st}]
  edges=[{'from':'call','to':'return','kind':'exact_observed_child_activation_return','status':'OBSERVED'},{'from':'return','to':'match','kind':'exact_checked_direct_return_and_immediate_ok_match','status':'OBSERVED'},{'from':'match','to':'branch','kind':'exact_checked_bound_slot_load_into_local_comparison','status':'OBSERVED'},{'from':'branch','to':'successor','kind':'actual_selected_control_edge','status':st}]
  occurrences.append({'index':i,'status':st,'expected_condition':want,'extra_actual_occurrence':i>=len(expected),'nodes':nodes,'flow_edges':edges})
 return {'phase':phase,'status':status,'executed':True,'expected':expected,'actual':actual,'verified_absent':status=='MATCH'and not expected and not actual,'missing_expected_occurrences':max(0,len(expected)-len(actual)),'occurrences':occurrences}

def make_view(snap,rep,req,tv,bv):
 locs=rep['repair_prediction']['checked_sites'];ids={x['branch_node_id']:identities(snap,x)for x in locs};tgm={sha(g['args']):g for g in req['typed_goals']};bgm={sha(g['args']):g for g in req['branch_goals']}
 a={x['input_sha256']:x for x in rep['accepted']};b={x['input_sha256']:x for x in rep['bad_draft']};c={x['input_sha256']:x for x in rep['repaired_candidate']['actual']}if rep['repaired_candidate'] else{};cases=[]
 need(set(tgm)==set(bgm)==set(a)==set(b),'E_PIN','complete fresh independent catalog observations')
 for h,g in tgm.items():
  bg=bgm[h];td=tv[g['id']];bd=bv[bg['id']];tc=target_case(g,td,h);bc=target_case(bg,bd,h);target=[{'selector':selector(ch),'expected':tc['observations'][ch['id']][0]['value']}for ch in td['channels']]
  expected={i:None for i in ids}
  for ch in bd['channels']:
   s=selector(ch);ls=[i for i,z in ids.items()if z['owner_def_id']==s['def_id']and z['branch_path']==s['source_path']];need(len(ls)==1,'E_PIN','independent exact target branch')
   expected[ls[0]]=[x['value']for x in bc['observations'][ch['id']]]
  need(all(v is not None for v in expected.values()),'E_PIN','missing independently approved target branch')
  vals={}
  for k,q in [('accepted_reference',a[h]),('before',b[h]),('repaired',c.get(h))]:
   vals[k]={'status':q.get('typed_status','UNKNOWN')if q else'UNKNOWN','executed':q is not None,'actual_complete_result':q.get('actual_complete_result')if q else None,'source_ir_exact':q.get('source_ir_exact',False)if q else False,'actual_trace_sha256':q.get('actual_trace_sha256')if q else None,'actual_ir_trace_sha256':q.get('actual_ir_trace_sha256')if q else None}
  sol=rep['repair_prediction']['solver'];constraints=[r for r in rep['repair_prediction']['independent_necessary_constraints']if r['input_sha256']==h]
  predictions={}
  for j,l in enumerate(locs):
   i=l['branch_node_id'];rs=[r for r in constraints if r['branch_node_id']==i]
   if sol['status']=='UNIQUE_LOCAL_THRESHOLD_PAIR':
    k=sol['values'][j];predictions[i]={'status':'LOCAL_ONLY_NOT_ROOT_REACHABILITY','predicted_literal':k,'observed_prior_operands':[r['actual_i64_operand']for r in rs],'predicted_conditions':[repair.predicate(l['comparison'],r['actual_i64_operand'],k)for r in rs],'reason':None if rs else'no approved actual local occurrence; root absence not predicted'}
   else:predictions[i]={'status':'UNKNOWN','reason':sol.get('reason','no unique local threshold pair')}
  cases.append({'input_sha256':h,'target_case_id':tc['id'],'independently_approved_typed_target_leaves':target,'independently_approved_branch_sequences':expected,'actual_final_results':vals,'branches':[{'identity':ids[i],'target':{'status':'INDEPENDENT_REQUIREMENT','expected_sequence':expected[i],'conditional_checked_successor_pcs':[ids[i]['true_successor_pc']if q else ids[i]['false_successor_pc']for q in expected[i]],'no_actual_flow_claim':True},'local_prediction':predictions[i],'accepted_reference':projected_stage(a[h],ids[i],expected[i],'accepted_reference'),'before':projected_stage(b[h],ids[i],expected[i],'before'),'repaired':projected_stage(c.get(h),ids[i],expected[i],'repaired')}for i in ids]})
 return {'schema':'bind.standard-locked-dual-guard-alignment-view-v1','program':rep['program'],'repair_proof_sha256':sha(rep),'status':rep['status'],'original_policy_sha256':rep['original_policy_sha256'],'typed_goal_pins':rep['typed_goal_pins'],'branch_goal_pins':rep['branch_goal_pins'],'actual_repair_gate':rep['repaired_candidate']['original_gate']if rep['repaired_candidate']else None,'solver':rep['repair_prediction']['solver'],'proposal':rep['proposal'],'fresh_actual_source_ir_review':True,'scope':'actual local child call/return/match/selected branch checked witness and independent per-site finite target only; comparison links not dataflow or cross-branch order approval; no publication','cases':cases}

def tint(s):
 if s=='MATCH' or s=='OBSERVED':return colors.STATUS['observed_match'][1:]
 if s=='CONFLICT':return colors.STATUS['conflict'][1:]
 if s=='INDEPENDENT_REQUIREMENT':return '#2F5EA8','#EFF6FF'
 return colors.STATUS['unknown'][1:]

def val(v):return '未观察'if v is None else str(v).lower()if type(v)is bool else str(v)
def seq(xs):return '未知'if xs is None else '[]（未进入）'if xs==[] else '['+', '.join(val(x)for x in xs)+']'
def result_label(q):
 if not q['executed'] or q.get('actual_complete_result')is None:return '未获得实际完整结果'
 v=q['actual_complete_result']
 if type(v)is dict and 'case'in v:
  if v['case']=='Error':return 'Error · '+', '.join(k+'='+val(x) for k,x in v['value'].items())
  return str(v['case'])+'（完整返回见 JSON）'
 return colors.short(v,120)

def dot_text(case,view):
 q,attr=graph.q,graph.attr
 lines=['digraph BindLocalRepair {','graph '+attr(rankdir='TB',bgcolor='white',fontname='Noto Sans CJK SC',labelloc='t',label='独立目标 / 局部真实修复对照\n'+case['target_case_id']+' · '+case['input_sha256'][:14]+' · '+view['status'],nodesep='0.25',ranksep='0.3')+';','node '+attr(shape='box',style='rounded,filled',fontname='Noto Sans CJK SC',fontsize=10,margin='0.1')+';','edge '+attr(fontname='Noto Sans CJK SC',fontsize=9,arrowsize='0.65')+';']
 def node(i,label,st='UNKNOWN',**kw):
  ink,fill=tint(st);lines.append(q(i)+' '+attr(label=label,color=ink,fillcolor=fill,**kw)+';')
 def edge(a,b,l,s='UNKNOWN',comparison=False):
  ink,_=tint(s);lines.append(q(a)+' -> '+q(b)+' '+attr(label=l,color=ink,style='dotted'if comparison else'dashed'if s=='UNKNOWN'else'solid',constraint='false'if comparison else'true')+';')
 def stack(a,b):lines.append(q(a)+' -> '+q(b)+' [style=invis,weight=40];')
 def branch_group(stage,z,prefix):
  ident=z['identity'];x=z[stage];bi=prefix+'h'
  pd=z['local_prediction'];extra='\n修前阈值 '+str(ident['before_literal']) if stage=='before'else '\n预测阈值 '+str(pd['predicted_literal'])+' · 局部条件 '+seq(pd['predicted_conditions']) if pd['status']=='LOCAL_ONLY_NOT_ROOT_REACHABILITY'and pd['predicted_conditions']else '\n预测根路径未知（未推断）'
  node(bi,ident['owner_def_id'].split('::')[-1]+' · '+ident['branch_node_id']+' PC '+str(ident['checked_branch_pc'])+'\n目标 '+seq(x['expected'])+' / 实际 '+seq(x['actual'])+extra,x['status'])
  last=bi
  for o in x['occurrences']:
   if not o['nodes']:
    node(prefix+'u','实际来源或完整载荷未知','UNKNOWN');stack(last,prefix+'u');last=prefix+'u';continue
   mapper={}
   for n in o['nodes']:
    name=prefix+str(o['index'])+n['id'];mapper[n['id']]=name;k=n['kind']
    if n['id']=='call':
     lab=n['def_id'].split('::')[-1]+' call '+n['node_id']+' PC '+str(n['pc'])+' ctx '+str(n['context'])+'\n'+ '\n'.join(e['stable_port_id']+' '+e['display_name']+'='+val(e['actual_input'].get('value'))for e in n['ports'])
    elif n['id']=='return':lab='返回 Ok('+val(n['value'])+') · seq '+str(n['seq'])
    elif n['id']=='match':lab='match '+n['node_id']+' Ok → slot '+str(n['slot'])+' · seq '+str(n['seq'])
    elif n['id']=='branch':lab='分支 '+n['node_id']+' · seq '+str(n['seq'])+'\n条件 '+val(n['condition'])+' / 目标 '+val(n['expected_condition'])
    else:lab='实际进入 PC '+str(n['pc'])
    node(name,lab,n.get('status','OBSERVED'))
   for e in o['flow_edges']:edge(mapper[e['from']],mapper[e['to']],{'exact_observed_child_activation_return':'实际调用返回','exact_checked_direct_return_and_immediate_ok_match':'真实匹配','exact_checked_bound_slot_load_into_local_comparison':'检查后的局部槽读取','actual_selected_control_edge':'实际控制边'}[e['kind']],e['status'])
   edge(bi,mapper['call'],'所选局部观察','UNKNOWN',True);stack(last,mapper['call']);last=mapper['successor']
  if x.get('verified_absent'):node(prefix+'abs','完整轨迹：未进入此分支','MATCH');edge(bi,prefix+'abs','观察为空','MATCH',True);stack(last,prefix+'abs');last=prefix+'abs'
  if not x['executed']:node(prefix+'unknown','无已核证修复候选；未执行','UNKNOWN');edge(bi,prefix+'unknown','未知','UNKNOWN',True);stack(last,prefix+'unknown');last=prefix+'unknown'
  return bi,last
 heads=[]
 for stage,title in [('before','修前错误草案（真实）'),('target','独立批准目标（要求）'),('repaired','修复候选（真实 / 未知）')]:
  lines.append('subgraph cluster_'+stage+' {');lines.append('label='+q(title)+';color="#CBD5E1";style=rounded;');hp=stage+'title';heads.append(hp);node(hp,title,'INDEPENDENT_REQUIREMENT'if stage=='target'else'UNKNOWN')
  last=hp
  for i,z in enumerate(case['branches']):
   pref=stage+str(i);ident=z['identity']
   if stage=='target':
    node(pref+'h',ident['owner_def_id'].split('::')[-1]+' · '+ident['branch_node_id']+'\n要求顺序 '+seq(z['target']['expected_sequence'])+'\n条件对应 checked PC '+str(z['target']['conditional_checked_successor_pcs'])+'（非执行）', 'INDEPENDENT_REQUIREMENT')
    edge(hp,pref+'h','独立要求（非实际边）','INDEPENDENT_REQUIREMENT',True);stack(last,pref+'h');last=pref+'h'
   else:
    h,end=branch_group(stage,z,pref);edge(hp,h,'所选观察','UNKNOWN',True);stack(last,h);last=end
  if stage=='target':
   lab='独立 typed 最终目标\n'+'\n'.join('/'.join(map(str,q_['selector']['value_path']))+' = '+val(q_['expected'])for q_ in case['independently_approved_typed_target_leaves']);node(stage+'result',lab,'INDEPENDENT_REQUIREMENT')
  else:
   rr=case['actual_final_results'][stage];node(stage+'result','实际最终返回（独立核对）\n'+result_label(rr),rr['status'])
  stack(last,stage+'result');lines.append('}')
 for i,_ in enumerate(case['branches']):
  edge('before'+str(i)+'h','target'+str(i)+'h','对齐比较',case['branches'][i]['before']['status'],True)
  edge('target'+str(i)+'h','repaired'+str(i)+'h','对齐比较',case['branches'][i]['repaired']['status'],True)
 edge('beforeresult','targetresult','最终结果比较',case['actual_final_results']['before']['status'],True)
 edge('targetresult','repairedresult','最终结果比较',case['actual_final_results']['repaired']['status'],True)
 lines.append('{rank=same;'+ ';'.join(q(h)for h in heads)+';}')
 # Use invisible edges only to layout columns; never encode a new flow.
 lines.append(q(heads[0])+' -> '+q(heads[1])+' -> '+q(heads[2])+' [style=invis,weight=100];')
 sol=view['solver'];solver_note='已证明局部唯一预测阈值：'+str(sol['values']) if sol['status']=='UNIQUE_LOCAL_THRESHOLD_PAIR'else '预测未知：'+str(sol.get('reason','无唯一解'))
 if sol.get('alternative',{}).get('status')=='sat':solver_note+='\n不同可行模型：'+str(sol['first']['model'])+' / '+str(sol['alternative']['model'])
 node('solver',solver_note,'INDEPENDENT_REQUIREMENT'if sol['status']=='UNIQUE_LOCAL_THRESHOLD_PAIR'else'UNKNOWN',shape='note')
 node('legend','绿色实线：已验证实际局部事件链\n红色实线：真实走错的控制边；点线是目标对齐比较（非控制/因果边）\n蓝色：独立要求；灰色：未知或未执行。\n原已接受结果参考：'+result_label(case['actual_final_results']['accepted_reference']),'UNKNOWN',shape='note')
 stack('targetresult','solver');stack('solver','legend');lines.append('}');return ('\n'.join(lines)+'\n').encode('utf8')

def safe_svg(dot):
 tool=shutil.which('dot');need(tool is not None,'E_RENDER','Graphviz unavailable')
 p=subprocess.run([tool,'-Tsvg'],input=dot,capture_output=True,timeout=20)
 need(p.returncode==0 and 0<len(p.stdout)<=512*1024,'E_RENDER','bounded actual graph SVG')
 # Static SVG, remove generated external DTD; reject executable/linked
 # objects rather than allowing caller strings to create active content.
 x=re.sub(br'<!DOCTYPE[^>]*>',b'',p.stdout,flags=re.S);root=ET.fromstring(x)
 need(root.tag.endswith('}svg'),'E_RENDER','SVG root')
 for e in root.iter():
  name=e.tag.rsplit('}',1)[-1].lower();need(name not in ('script','foreignobject','image','iframe','object','embed','use'),'E_RENDER','active or external SVG content forbidden')
  for k,v in e.attrib.items():
   n=k.rsplit('}',1)[-1].lower()
   need(not n.startswith('on')and (n!='href'or v.startswith('#')) and ('url(' not in v.lower()or 'url(#'in v.lower()),'E_RENDER','external or executable SVG attribute forbidden')
 return x

def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(repair.__file__)==PINS['repair']and raw(graph.__file__)==PINS['graph']and raw(colors.__file__)==PINS['colors'],'E_ENGINE','exact qualified repair and existing render helpers')
 req=read_json(a.request);rh=raw(a.request);need(rh==a.request_sha256,'E_STALE','exact original repair request')
 if a.case_input_sha256 is not None:need(a.case_input_sha256 in {sha(g['args'])for g in req['typed_goals']},'E_INPUT','exact selected independent input hash')
 # Call unchanged actual authority/solver/observer/Gate. No caller-provided
 # historical report can be made into freshly verified graphics.
 rep,rc=repair.invoke(a,Workspace,exact_config,read_json,cli);need(rc==0 and rep['ok'],'E_EVIDENCE','actual review unavailable')
 ws=Workspace(exact_config(a.workspace),write=False)
 try:
  pin=read_json(a.pin);snap=ws.read(pin);sc=typed.scope(ws,snap);need(rep['program']==pin and rep['original_policy_sha256']==sc['approved_policy_sha256']and raw(a.request)==rh,'E_STALE','repair actual source pin changed before diagram')
  tv,tp=typed.previous.goal_views(cli,req['typed_goals']);bv,bp=branch.goal_views(cli,req['branch_goals']);need(tp==rep['typed_goal_pins']and bp==rep['branch_goal_pins'],'E_STALE','independent approvals changed before projection')
  view=make_view(snap,rep,req,tv,bv)
  if a.case_input_sha256:view['cases']=[c for c in view['cases']if c['input_sha256']==a.case_input_sha256]
  if a.branch_node_id:
   for c in view['cases']:c['branches']=[b for b in c['branches']if b['identity']['branch_node_id']==a.branch_node_id]
   need(view['cases']and all(c['branches']for c in view['cases']),'E_INPUT','exact selected stable branch NodeID')
  need(ws.read(pin)==snap and typed.scope(ws,snap)==sc and typed.previous.goal_views(cli,req['typed_goals'])[1]==tp and branch.goal_views(cli,req['branch_goals'])[1]==bp and raw(a.request)==rh,'E_STALE','original authority/independent goals changed during projection')
 finally:ws.close()
 repair.disk_guard(a.output);p=a.output/'alignment-view';p.mkdir();f=save(p/'alignment-view.json',view);need(f.stat().st_size<=512*1024,'E_RESOURCE','bounded local AI view')
 files=[]
 for i,c in enumerate(view['cases']):
  dot=dot_text(c,view);need(len(dot)<=128*1024,'E_RESOURCE','bounded local graph')
  dp=p/('case-'+str(i)+'.dot');sp=p/('case-'+str(i)+'.svg');dp.write_bytes(dot);sp.write_bytes(safe_svg(dot));files.append({'input_sha256':c['input_sha256'],'dot_sha256':raw(dp),'svg_sha256':raw(sp),'dot_file':dp.name,'svg_file':sp.name})
 result={'ok':True,'schema':'bind.standard-locked-dual-guard-alignment-report-v1','status':view['status'],'fresh_actual_review':True,'repair_proof_sha256':view['repair_proof_sha256'],'view_sha256':raw(f),'view':view,'files':files,'approval_granted':False,'publication':'NOT_PUBLISHED'}
 save(p/'alignment-report.json',result);return result,0
