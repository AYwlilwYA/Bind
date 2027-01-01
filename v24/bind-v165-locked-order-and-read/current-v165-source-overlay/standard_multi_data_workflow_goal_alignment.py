"""Existing independent GoalStore leaf targets on exact concrete multi-root traces.
Observed return-before-activation, not payload causality or new approval.
"""
import copy,tempfile
from pathlib import Path
from types import SimpleNamespace
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw,save,prior
import standard_multi_data_root_flow as md
import standard_multi_data_prefix_coverage as pref
import goal_leaf_profile as goal
import observed_alignment as alignment
SCHEMA='bind.standard-multi-data-workflow-goal-alignment-v1'
PINS={'md':'cf15a654fe029ec342b4e89787e327fa9c09fab01d763589a1808068e6ee717d','pref':'b3dc882c042ac92938dfab8907ee7aee2838fedbca6dbf667ec128cce139461d','detached':'c1ec946c66863dc7db086a9fce669e1580272dd5c18721759f4ad722527f0b49','goal':'54cdc51fe7298b7c6d03a4934b6d892e2535e802809c74271839cb6184ae6e08','alignment':'2281e48a98bb41386515ca44c2decb76f11946c89b603242f33a7d08b8969661'}
def register(subs):
 p=subs.add_parser('standard-multi-data-workflow-goal-alignment',help='actual independent approved finite return/activation order and closed typed input observations for concrete multi roots; no commit')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384)
def goal_views(refs,cli):
 out=[];seen=set()
 for z in refs:
  need(type(z)is dict and set(z)=={'store','revision','approved_sha256'}and type(z['revision'])is int and z['revision']>0 and type(z['store'])is str,'E_INPUT','exact independent approved GoalStore reference')
  p=Path(z['store']);need(p.is_file()and p.stat().st_size<=64*1024*1024 and str(p.resolve())not in seen,'E_SCOPE','unique bounded original independent GoalStore');seen.add(str(p.resolve()));before=raw(p)
  a,ar=prior.command(None,'goal-head',[cli,'goal','view','--store',p,'--head']);b,br=prior.command(None,'goal-approved',[cli,'goal','view','--store',p,'--approved','--revision',z['revision']])
  need(ar==br==0 and a and b and a.get('ok')and b.get('ok'),'E_TARGET','actual independent approved target unavailable')
  v=b['value'];doc=v['object'];need(v['pin']==a['value']and v['pin']['approved_sha256']==z['approved_sha256']==sha(doc)and raw(p)==before,'E_PIN','exact current approved target differs')
  goal.validate_common(doc);need(doc['interface']is None and not doc['edges']and 1<=len(doc['channels'])<=8 and all(all(e['kind']=='observed_order'for e in c['edges'])for c in doc['cases']),'E_SCOPE','closed finite observed-order target only')
  out.append({'reference':z,'raw_goal_store_sha256':before,'goal_pin':v['pin'],'doc':doc})
 return out
def channel_binding(ch,ir,ds):
 sel=goal.selector(ch)
 if sel is None:
  if ch['path']==['result']and ch['cardinality']=='one':return {'kind':'result'}
  return None
 f=next((f for f in ir['functions']if f['id']==sel['def_id']),None)
 if not f or f['type_params']or sel['schema']!=goal.PROFILE or ch['cardinality']!='sequence':return None
 if sel['kind']=='activation_input'and sel['value_path']==[]:
  d=ds.get(f['id'],{}).get('ports',{}).get(sel['port_id']);ps=[p for p in f['ports']if d and p['id']==d['abi_name'] and p['type']==d['type']]
  if len(ps)!=1 or not md.typed.check_type(ps[0]['type']):return None
  return {'kind':'activation_input','definition':f['id'],'stable_port_id':sel['port_id'],'abi_name':ps[0]['id'],'declared_type':ps[0]['type']}
 if sel['kind']=='return_value' and sel['exit']=='value'and sel['value_path']==['case']and f['exits']==['value']and type(f['returns'])is dict and set(f['returns'])=={'sum'}:
  return {'kind':'return_sum_tag','definition':f['id'],'exit':'value','declared_cases':sorted(f['returns']['sum'])}
 return None
def compare(doc,case,x,flow,ir,ctx):
 ds=md.data.base.defs_raw(ctx['source']);ix=pref.anchors(ctx);fs={f['id']:f for f in ir['functions']};ev=x['trace']['events'];projected={e['seq']:e for e in flow['actual_lifecycle_events']};rows=[];mapping={}
 for ch in doc['channels']:
  cid=ch['id'];binding=channel_binding(ch,ir,ds);expected=case['observations'][cid];actual=[];lost=False
  if binding is None:rows.append({'channel':cid,'status':'UNKNOWN','reason':'unsupported or ambiguous checked selector'});continue
  if binding['kind']=='result':actual=[{'value':x['value'],'seq':ev[-1]['seq'],'context':ev[-1]['context'],'kind':'return_root','definition':doc['root_def_id']}]
  else:
   for e in ev:
    if e['definition']!=binding['definition']:continue
    if binding['kind']=='activation_input'and e['kind']=='activation':
     v=alignment.decoded_outline(e.get('inputs',{}).get(binding['abi_name']));r=projected[e['seq']]
     if v is alignment.MISSING or not md.typed.validate_value(binding['declared_type'],v):lost=True;actual.append({'seq':e['seq'],'context':e['context'],'kind':'activation','definition':e['definition'],'value_status':'UNKNOWN'});continue
     row={'value':v,'seq':e['seq'],'context':e['context'],'parent_context':e['parent_context'],'kind':'activation','definition':e['definition'],'stable_port_id':binding['stable_port_id']}
     if e.get('callsite'):row.update(call_node_id=r['call_node_id'],caller=r['caller'],checked_call_pc=r['checked_call_pc'],caller_path=e['callsite']['path'])
     actual.append(row)
    elif binding['kind']=='return_sum_tag'and e['kind']=='return'and e['exit']==binding['exit']:
     v=e.get('value',{});f=fs[e['definition']];ins=f['code'][e['pc']];node=ix.get((f['id'],ins['path'],'stmt'));tag=v.get('case')if type(v)is dict and v.get('kind')=='sum'and not v.get('omitted')and type(v.get('case'))is str else None
     row={'seq':e['seq'],'context':e['context'],'parent_context':e['parent_context'],'kind':'return','definition':e['definition'],'pc':e['pc'],'node_id':node,'runtime_sum_witness':'UNKNOWN_NOT_OBSERVED'}
     if tag not in binding['declared_cases']or ins['op']!='end'or node is None:lost=True;row['value_status']='UNKNOWN'
     else:row['value']=tag # actual tag only; never decode omitted typed payload/witness
     actual.append(row)
  want=[e['value']for e in expected];have=[x.get('value')for x in actual]
  if len(want)!=len(have):status='CONFLICT' # complete event stream proves occurrence count even if value projection incomplete
  elif lost:status='UNKNOWN'
  elif all(canon(a)==canon(b)for a,b in zip(want,have)):
   status='MATCH'
   for o,e in zip(expected,actual):mapping[o['id']]=e
  else:status='CONFLICT'
  rows.append({'channel':cid,'binding':binding,'status':status,'expected':want,'expected_occurrences':expected,'actual_occurrences':actual,'complete_event_stream':True,'value_projection_complete':not lost})
 relations=[]
 for e in case['edges']:
  a,b=mapping.get(e['from']),mapping.get(e['to'])
  if a is None or b is None:r={'status':'UNKNOWN','reason':'one or both exact occurrence values/identity missing or ambiguous'}
  else:r={'status':'MATCH'if a['seq']<b['seq']else'CONFLICT','from_actual':a,'to_actual':b,'same_direct_parent_context':a.get('parent_context')==b.get('parent_context')and a.get('parent_context') is not None,'scope':'observed actual strict event order, not payload causality'}
  relations.append({**e,**r})
 # If every expected occurrence of a closed channel must follow one
 # uniquely matched predecessor, an actual earlier occurrence cannot be
 # any permitted target occurrence. Do not guess one-to-one value identity.
 violations=[]
 for row in rows:
  expected=row.get('expected_occurrences',[]);ids={e['id']for e in expected}
  if not ids or not row.get('complete_event_stream'):continue
  predecessors={e['from']for e in case['edges']if e['to']in ids and e['kind']=='observed_order'}
  for k in predecessors:
   a=mapping.get(k)
   if a is None or {e['to']for e in case['edges']if e['from']==k and e['kind']=='observed_order'} & ids != ids:continue
   for actual in row['actual_occurrences']:
    if actual['seq']<=a['seq']:violations.append({'channel':row['channel'],'expected_predecessor_occurrence':k,'actual_predecessor_seq':a['seq'],'unexpected_early_actual':actual,'status':'CONFLICT','scope':'closed channel requires every permitted occurrence strictly after predecessor; exact early event is not an approved occurrence'})
 statuses=[r['status']for r in rows+relations+violations];return {'status':'CONFLICT'if 'CONFLICT'in statuses else'UNKNOWN'if 'UNKNOWN'in statuses else'MATCH','channels':rows,'relations':relations,'closed_sequence_order_violations':violations}
def observe(t,ctx,c,doc,gcase,out,trace_limit):
 out.mkdir();args=save(out/'args.json',c['args']);xs=[]
 for name,file,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  v,rc=prior.command(None,name,[t['core'],'run'if name=='source'else'run-ir',file,key,d,'--args-file',args,'--revision',t['rev'],'--budget',1000000,'--trace-limit',trace_limit])
  if rc or not v or not v.get('ok')or v.get('status')!='returned':return {'case_id':c['id'],'status':'UNKNOWN','reason':'actual source/IR normal return unavailable','component':name}
  need(v['entry']==t['root']and v['revision']==t['rev']and v['checked_ir_sha256']==t['h']and v['input_raw_sha256']==raw(file)and v['trace']['program'].get('source_sha256'if name=='source'else'checked_ir_sha256')==d and v['returns']==t['type']and v['type_params']==[]and v['exits']==['value']and v['value_encoding']==md.typed.VALUE_ENCODING,'E_PIN','exact original/detached source/IR root and checked scope');xs.append(v)
 x,y=xs;need(prior.outcome(x)==prior.outcome(y)and canon(x['value'])==canon(y['value'])and md.typed.validate_value(t['type'],x['value'])and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual source/IR typed result and trace differ')
 result={'case_id':c['id'],'root':t['root'],'status':'UNKNOWN','independent_goal_sha256':sha(doc),'independent_goal_case_id':gcase['id'],'actual_source_ir_agreement':True,'actual_full_independent_result':'MATCH'if canon(x['value'])==canon(c['expected'])else'CONFLICT','actual_result_sha256':sha(x['value']),'actual_complete_typed_result':x['value'],'actual_steps':x['steps'],'actual_source_trace_sha256':sha(x['trace']),'actual_ir_trace_sha256':sha(y['trace']),'checked_ir_sha256':t['h'],'trace_total_events':x['trace']['total_events'],'trace_retained_events':len(x['trace']['events'])}
 if md.life.lifecycle(t,y,trace_limit)is None:result['reason']='incomplete actual event stream'
 else:
  flow,why=md.project_flow(t,x,ctx,SimpleNamespace(trace_limit=trace_limit))
  if flow is None:result['reason']=why
  else:result.update(compare(doc,gcase,x,flow,t['ir'],ctx));result['actual_flow_sha256']=raw(save(out/'actual-flow.json',flow))
 save(out/'goal-alignment.json',result);return result
def diagram(result):
 g=md.graph;lines=['digraph Goal {','rankdir=LR;','node [shape=box,style="rounded,filled",fontname="Noto Sans CJK SC"];','label='+g.q('独立目标与实际事件 · '+result['case_id']+' · '+result['status'])+';'];by={};timeline=[];early={x['unexpected_early_actual']['seq']for x in result.get('closed_sequence_order_violations',[])}
 for j,ch in enumerate(result.get('channels',[])):
  color={'MATCH':'#dcfce7','CONFLICT':'#fecaca','UNKNOWN':'#e5e7eb'}[ch['status']]
  lines.append(f't{j} '+g.attr(label='独立目标 '+ch['channel']+' / '+str(len(ch.get('expected_occurrences',[]))),fillcolor='#dbeafe')+';');lines.append(f'a{j} '+g.attr(label='实际 '+ch['status']+' / '+str(len(ch.get('actual_occurrences',[]))),fillcolor=color)+';');lines.append(f't{j} -> a{j} '+g.attr(label='数量/完整值比较（非控制边）',style='dotted')+';')
  for n,e in enumerate(ch.get('expected_occurrences',[])):
   name=f't{j}_{n}';by[e['id']]=name;lines.append(name+' '+g.attr(label=e['id']+'\n'+str(e['value'])[:130],fillcolor='#dbeafe')+';');lines.append(f't{j} -> {name} '+g.attr(style='dotted',label='独立期望')+';')
  for n,e in enumerate(ch.get('actual_occurrences',[])):
   name=f'a{j}_{n}';timeline.append((e['seq'],name));anchor=e.get('call_node_id',e.get('node_id',''));red=e['seq']in early;lines.append(name+' '+g.attr(label='实际序号 '+str(e['seq'])+' '+str(anchor or '')+'\n'+str(e.get('value','UNKNOWN'))[:130]+('\n额外早于必需前序'if red else ''),fillcolor='#fecaca'if red else'#f1f5f9')+';');lines.append(f'a{j} -> {name} '+g.attr(style='dotted',label='实际观察')+';')
 for r in result.get('relations',[]):
  if r['from']in by and r['to']in by:lines.append(by[r['from']]+' -> '+by[r['to']]+' '+g.attr(label='独立要求先于 '+r['status'],color='#15803d'if r['status']=='MATCH'else'#64748b')+';')
 ordered=sorted(timeline)
 for (_,a),(_,b)in zip(ordered,ordered[1:]):lines.append(a+' -> '+b+' '+g.attr(style='dashed',color='#64748b',label='实际观察先后（非数据因果）')+';')
 lines.append('}');return ('\n'.join(lines)+'\n').encode()
def invoke(a,Workspace,exact_config,read_json,cli):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('md',md),('pref',pref),('goal',goal),('alignment',alignment)])and all(raw(m.__file__)==md.PINS[k]for k,m in [('typed',md.typed),('life',md.life),('render',md.render),('graph',md.graph)]),'E_ENGINE','exact independent goal/actual observer/decoder/renderer components')
 need(1<=a.trace_limit<=16384,'E_RESOURCE','bounded event trace');req=read_json(a.request);rh=raw(a.request);need(rh==a.request_sha256 and type(req)is dict and set(req)=={'schema','original_policy_sha256','goal_refs','case_ids','draft','draft_case_id'}and req['schema']==SCHEMA,'E_INPUT','exact independently specified workflow request')
 need(type(req['goal_refs'])is list and len(req['goal_refs'])<=3 and type(req['case_ids'])is list and 1<=len(req['case_ids'])<=9 and all(type(i)is str for i in req['case_ids'])and len(set(req['case_ids']))==len(req['case_ids']),'E_RESOURCE','bounded goal references and selected original cases')
 cfg=exact_config(a.workspace);pin=read_json(a.pin);ws=Workspace(cfg,write=False)
 try:
  import standard_multi_data_project as data
  import standard_multi_data_leaf_repair as detached
  need(raw(detached.__file__)==PINS['detached'],'E_ENGINE','exact original detached observer preparation')
  need(raw(data.__file__)==md.PINS['data'],'E_ENGINE','exact concrete project authority');md.data=data;s=ws.read(pin);tt=md.scope(ws,s);g=s['gate'];need(req['original_policy_sha256']==g['spec_sha'],'E_PIN','exact original independent policy');pcs={c['id']:c for c in ws.impl.policy.doc['cases']};need(len(pcs)==len(g['cases']) and all(i in pcs and pcs[i]['entry']in tt for i in req['case_ids']),'E_SCOPE','only actual original approved case IDs')
  views=goal_views(req['goal_refs'],cli);resolutions={}
  for i in req['case_ids']:
   c=pcs[i];wanted=[(v,x)for v in views if v['doc']['root_def_id']==c['entry']for x in v['doc']['cases']if x['input_sha256']==sha(c['args'])]
   if len(wanted)==1:resolutions[i]=wanted[0]
  edit=req['draft'];did=req['draft_case_id'];need((edit is None)==(did is None),'E_INPUT','explicit optional detached draft and case together')
  if edit is not None:
   need(type(edit)is dict and set(edit)=={'op','node_id','old_node_sha','value'}and edit['op']in ('standard_replace_node_v1','standard_replace_leaf_v1')and did in req['case_ids']and did in resolutions,'E_SCOPE','one explicit owned application safe leaf draft in selected independently approved case')
   loc=s['relation_report']['identity_registry']['live'].get(edit['node_id']);need(loc and loc['kind']=='expr'and loc['definition_id']==pcs[did]['entry'],'E_SCOPE','only actual selected root own leaf, never dependency')
  need(not a.output.exists(),'E_OUTPUT','new private evidence');a.output.mkdir();pref.disk(a.output)
  frozen={'program':pin,'original_policy_sha256':g['spec_sha'],'request_sha256':rh,'approved_goal_pins':[{'reference':v['reference'],'goal_pin':v['goal_pin'],'raw_goal_store_sha256':v['raw_goal_store_sha256']}for v in views],'case_ids':req['case_ids'],'matched_goal_cases':{i:{'goal_sha256':sha(v['doc']),'goal_case_id':c['id'],'input_sha256':c['input_sha256']}for i,(v,c)in resolutions.items()},'explicit_detached_draft':edit,'scope':'independent GoalStore original approved finite observations and observed_order; actual execution not yet performed'}
  ph=raw(save(a.output/'approved-targets-before-observation.json',frozen));results=[]
  for n,(root,b)in enumerate(tt.items()):
   selected=[i for i in req['case_ids']if pcs[i]['entry']==root and i in resolutions]
   if not selected:continue
   pref.disk(a.output)
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    t=md.transport(ws,s,b,root,Path(td)/'checked')
    for j,i in enumerate(selected):
     need(raw(a.output/'approved-targets-before-observation.json')==ph,'E_PIN','independent target plan changed');v,c=resolutions[i];dest=a.output/f'root-{n}-case-{j}';r=observe(t,s,pcs[i],v['doc'],c,dest,a.trace_limit);dot=diagram(r);(dest/'alignment.dot').write_bytes(dot);(dest/'alignment.svg').write_bytes(md.render.safe_svg(dot));r['diagram']=str((dest/'alignment.svg').relative_to(a.output));results.append(r)
  for i in req['case_ids']:
   if i not in resolutions:results.append({'case_id':i,'root':pcs[i]['entry'],'status':'UNKNOWN','reason':'missing or ambiguous independently approved exact root/input target','actual_executed':False})
  draft=None
  if edit is not None:
   pref.disk(a.output);need(raw(a.output/'approved-targets-before-observation.json')==ph and ws.read(pin)==s,'E_STALE','accepted target or program changed');b,p,report=ws.impl.profile.plan(s,edit);data.approval.require_approved(p['impact']);need(report['status']=='checked_candidate_execution_pending'and report['approved_spec_sha256']==g['spec_sha']and report['candidate_source_sha256']==sha(b)and report['change']['preserved_node_identity'],'E_SCOPE','original detached scope and stable original leaf preview');preview=raw(save(a.output/'draft-original-preview.json',report))
   expected=copy.deepcopy(s['source']);d=data.base.defs_raw(expected)[loc['definition_id']]
   for k in loc['path'][:-1]:d=d[k]
   d[loc['path'][-1]]=edit['value'];need(b==expected,'E_DIFF','detached candidate only replaces explicit owned root leaf');ctx={'source':b,'relation_report':{'identity_registry':report['identity_registry']}};root=pcs[did]['entry'];v,c=resolutions[did]
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    t=detached.prepare(root,p['entries'][root],ws.impl.engine,p['revision'],Path(td)/'checked');dest=a.output/'draft-observation';draft=observe(t,ctx,pcs[did],v['doc'],c,dest,a.trace_limit);dot=diagram(draft);(dest/'alignment.dot').write_bytes(dot);(dest/'alignment.svg').write_bytes(md.render.safe_svg(dot));base=next(r for r in results if r['case_id']==did);draft.update(diagram=str((dest/'alignment.svg').relative_to(a.output)),same_complete_root_result_as_baseline=base.get('actual_result_sha256') is not None and base.get('actual_result_sha256')==draft.get('actual_result_sha256'),original_read_only_preview_sha256=preview,whole_original_gate_reexecuted=False,scope='detached own application draft only, not accepted project source')
  need(ws.read(pin)==s and raw(a.request)==rh and raw(a.output/'approved-targets-before-observation.json')==ph and goal_views(req['goal_refs'],cli)==views,'E_STALE','current accepted program or independent approval changed')
  result={'ok':True,'schema':SCHEMA,'program':pin,'original_policy_sha256':g['spec_sha'],'original_gate_receipt_case_count':len(pcs),'whole_original_gate_reexecuted':False,'matched_independent_goal_cases':len(resolutions),'actual_baseline_case_count':sum('actual_source_ir_agreement'in x for x in results),'baseline':results,'draft':draft,'frozen_approved_target_plan_sha256':ph,'unselected_original_cases':[i for i in pcs if i not in req['case_ids']],'publication':'NOT_PUBLISHED','approval_granted':False,'scope':'existing independently approved observation sequences and strict actual event order only; runtime typed witness or payload causality not inferred'};save(a.output/'standard-multi-data-workflow-goal-alignment.json',result);return result,0
 finally:ws.close()
