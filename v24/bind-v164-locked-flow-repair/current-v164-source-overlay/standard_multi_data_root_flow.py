"""Read-only selected accepted concrete-data roots: original independently
approved full results aligned with actual checked source/IR lifecycle.
Observed call/decision flow is not an independently approved path or causality.
"""
from pathlib import Path
from collections import Counter
import tempfile,shutil
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw,save,prior
import standard_locked_typed_goal_review as typed
import standard_locked_workflow_goal_review as life
import standard_locked_dual_guard_alignment as render
import flow_diagram as graph
SCHEMA='bind.standard-multi-data-root-flow-v1'
PROFILE='standard-0.1-workbench-direct-multi-entry-exported'
PINS={'data':'a2d4fcb8298351304d8ca9f6b4e02fdf9fba285368551c8c3b3f30163709a995','typed':'02fd15bcc091e115b2888bdc410bcffa4d2cbd1a515744998b25ef801fe03213','life':'b72729adbdb41021d22f3859da55abb8679a29a813fcee19f2ac921e361e6dd4','render':'2db19e29c3fc083ac453fafcb82af68d8165018bda3e3b359590dc6f8cf252bd','graph':'4b36382cbb34f2b1baf659732d54c4e24b1ffad4f19c0483295ef3aba5651fa5'}
def register(subs):
 p=subs.add_parser('standard-multi-data-root-flow',help='read-only selected concrete data root original approved case/result and actual checked flow view')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=1000000)
def disk_guard(out):need(shutil.disk_usage(out).free>=85*1024*1024,'E_RESOURCE','85MiB temporary evidence floor')
def scope(ws,snap):
 need(ws.c['kind']=='flat' and ws.c.get('edit_profile')==data.PROFILE and type(ws.impl.profile)is data.Profile and type(ws.impl.engine)is data.Engine,'E_SCOPE','exact current ordinary concrete multi-data authority')
 eng=ws.impl.engine;g=snap['gate'];src=snap['source'];eng.verify_pins();ws.impl.profile.verify_snapshot(snap)
 need(eng.pins.get('multi_data_root_editor')==PINS['data']==ws.c.get('multi_data_root_sha256') and raw(eng.core)==eng.core_sha==prior.FIXED and g['pins']==eng.pins and g['spec_sha']==snap['approved_spec_sha']==ws.impl.policy.hash and g['program_sha']==sha(src) and not src['types']and not src['role_scope']and getattr(ws.impl.policy,'execution',None)is None,'E_SCOPE','exact original pure concrete data Gate/approval/core only')
 _,primary,common,tt=data.transports(src,ws.impl.policy);m=g['multi_entry']
 need(m['primary']==primary and m['entry_graph_sha256']==common and set(tt)==set(m['entries']),'E_PIN','exact original multi-root receipts')
 return tt
def transport(ws,snap,b,root,p):
 p.mkdir();core=ws.impl.engine.core;rev=snap['revision'];s=sha(b);receipt=snap['gate']['multi_entry']['entries'][root];h=receipt['checked_ir_sha256'];need(s==receipt['transport_source_sha256'],'E_PIN','exact root transport receipt')
 sp=save(p/'source.json',b);x,rc=prior.command(None,'translate',[core,'translate',sp,'--expect-source-sha',s,'--revision',rev])
 need(rc==0 and x and x.get('ok')and x['entry']==root and x['revision']==rev and x['independent_transport_verified']and x['checked_ir_sha256']==h==sha(x['ir']),'E_PIN','exact actual root independently checked transport')
 ir=x['ir'];f=ir['functions'][ir['entry']]
 need(ir['schema']==5 and not ir['imports']and not ir.get('atomic_regions')and not ir.get('constraints')and all(not fn['effect_mask']and not fn['may_pause']and not fn['requires_atomic']for fn in ir['functions'])and f['id']==root and f['exits']==['value']and not f['type_params']and typed.check_type(f['returns']),'E_SCOPE','pure synchronous checked schema5 and supported closed scalar/list/record/sum result only')
 ip=save(p/'checked-ir.json',ir);y,yr=prior.command(None,'check-ir',[core,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev])
 need(yr==0 and y and y.get('ok')and y['checked_ir_sha256']==y['checked_ir_raw_sha256']==h and y['entry']==root and y['revision']==rev,'E_PIN','actual independent checked root IR')
 return {'sp':sp,'ip':ip,'core':core,'root':root,'rev':rev,'h':h,'s':s,'ir':ir,'type':f['returns'],'receipt':{'entry':root,'revision':rev,'standard_source_sha256':sha(snap['source']),'transport_source_sha256':s,'checked_ir_sha256':h,'core_sha256':raw(core),'return_type':f['returns'],'checked_linked_definitions':len(ir['functions']),'checked_instructions':sum(len(z['code'])for z in ir['functions'])}}
def project_flow(t,x,snap,a):
 l=life.lifecycle(t,x,a.trace_limit)
 if l is None:return None,'incomplete retained lifecycle'
 acts,ret=l;ir=t['ir'];reg=snap['relation_report']['identity_registry'];ds=data.base.defs_raw(snap['source']);lookup={}
 for n,r in reg['live'].items():
  q=(r['definition_id'],prior.path_text(r['definition_id'],r['path']),r['kind'])
  need(q not in lookup,'E_EVIDENCE','ambiguous stable registry');lookup[q]=n
 def locate(f,pa,k):
  n=lookup.get((f,pa,k));need(n is not None,'E_SCOPE','actual checked source anchor has no exact stable node: '+str((f,pa,k)));return n
 fns={f['id']:f for f in ir['functions']};counts=Counter(z['definition']for z in acts.values());calls={};decisions={};events=[]
 for e in x['trace']['events']:
  d=e['definition'];ctx=e['context'];k=e['kind'];seq=e['seq']
  if k=='activation':
   q=e['callsite']if e['parent_context']is not None else None
   row={'kind':k,'seq':seq,'context':ctx,'definition':d,'parent_context':e['parent_context'],'return_seq':ret[ctx]['seq'],'inputs_projection_complete':e.get('inputs_complete',False)}
   if q:
    node=locate(q['definition'],q['path'],'expr');loc=reg['live'][node];call=life.at(ds[q['definition']],loc['path']);need(call['op']=='call'and call['target']==d,'E_EVIDENCE','exact stable direct call')
    ins=fns[q['definition']]['code'][q['pc']];ports=[]
    need(len(ins['edges'])==len(call['args']),'E_EVIDENCE','checked ordered argument edges')
    for j,w in enumerate(call['args']):
     pid=w['port_id'];formal=ds[d]['ports'][pid];need(formal['abi_name']==fns[d]['ports'][ins['edges'][j]]['id'],'E_EVIDENCE','checked port identity differs')
     arg=locate(q['definition'],prior.path_text(q['definition'],loc['path']+['args',j,'value']),'expr');ports.append({'port_id':pid,'argument_node_id':arg,'evaluation_index':j})
    z=calls.setdefault((q['definition'],node,d),{'caller':q['definition'],'call_node_id':node,'callee':d,'checked_call_pc':q['pc'],'ordered_port_edges':ports,'occurrences':0})
    need(z['ordered_port_edges']==ports and z['checked_call_pc']==q['pc'],'E_EVIDENCE','inconsistent actual call projection');z['occurrences']+=1;row.update(caller=q['definition'],call_node_id=node,checked_call_pc=q['pc'])
   events.append(row)
  elif k in ('branch','match'):
   # Checked short-circuit boolean/select control can anchor to an
   # expression, not an activate statement. Prove the actual canonical
   # source operator at the exact registry identity; never guess by path.
   candidates=[]
   for kind in ('stmt','expr'):
    n0=lookup.get((d,e['path'],kind))
    if n0 is None:continue
    node=life.at(ds[d],reg['live'][n0]['path']);op=node.get('op')
    if k=='branch' and ((kind=='stmt'and op=='activate')or(kind=='expr'and op=='prim'and node.get('name')in ('and','or','select'))):candidates.append((n0,kind,node.get('name',op)))
    elif k=='match'and kind=='stmt'and op=='match':candidates.append((n0,kind,op))
   need(len(candidates)==1,'E_SCOPE','actual decision has no unique supported canonical anchor: '+str((d,e['path'],k)))
   n,nkind,nop=candidates[0];v=e['condition']if k=='branch'else e['case'];key=(d,n,k,e['pc'])
   z=decisions.setdefault(key,{'definition':d,'node_id':n,'node_kind':nkind,'source_operator':nop,'kind':k,'pc':e['pc'],'outcomes':{}})
   label=('true'if v else'false')if k=='branch'else v
   z['outcomes'][label]=z['outcomes'].get(label,0)+1;events.append({'kind':k,'seq':seq,'context':ctx,'definition':d,'node_id':n,'pc':e['pc'],'actual':v,'successor_pc':e['successor_pc']})
  elif k=='return':
   events.append({'kind':k,'seq':seq,'context':ctx,'definition':d,'parent_context':e['parent_context'],'exit':e['exit'],'pc':e['pc']})
  else:need(False,'E_SCOPE','unsupported trace event')
 need(len(events)==len(x['trace']['events']),'E_EVIDENCE','complete projected actual lifecycle')
 return {'actual_activations':[{'definition':d,'count':n}for d,n in sorted(counts.items())],'actual_direct_calls':[v for _,v in sorted(calls.items())],'actual_decisions':[v for _,v in sorted(decisions.items())],'actual_lifecycle_events':events,'scope':'observed complete synchronous invocation/branch/match sequence and checked static ordered port edges; not field data causality, not desired path'},None
def actual(t,snap,c,p,a):
 p.mkdir();args=save(p/'args.json',c['args']);need(typed.validate_value(t['type'],c['expected']),'E_SCOPE','original independent expected result outside supported closed type');xs=[]
 for n,f,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  v,rc=prior.command(None,n,[t['core'],'run'if n=='source'else'run-ir',f,key,d,'--args-file',args,'--revision',t['rev'],'--budget',a.budget,'--trace-limit',a.trace_limit])
  if rc or not v or not v.get('ok')or v.get('status')!='returned':return {'case_id':c['id'],'input_sha256':sha(c['args']),'final_status':'UNKNOWN','flow_status':'UNKNOWN','reason':'actual normal return unavailable','component':n,'code':v.get('code')if v else None}
  need(v['entry']==t['root']and v['revision']==t['rev']and v['checked_ir_sha256']==t['h']and v['input_raw_sha256']==raw(f)and v['trace']['program'].get('source_sha256'if n=='source'else'checked_ir_sha256')==d and v['returns']==t['type']and v['type_params']==[]and v['exits']==['value']and v['value_encoding']==typed.VALUE_ENCODING,'E_PIN','actual root/revision/checked typed transport differs')
  xs.append(v)
 x,y=xs;need(prior.outcome(x)==prior.outcome(y)and canon(x['value'])==canon(y['value'])and typed.validate_value(t['type'],x['value'])and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual source/IR typed return or trace differs')
 z={'case_id':c['id'],'root':t['root'],'input_sha256':sha(c['args']),'final_status':'MATCH'if canon(c['expected'])==canon(x['value'])else'CONFLICT','independent_approved_full_result':c['expected'],'actual_complete_typed_result':x['value'],'actual_source_ir_agreement':True,'actual_steps':x['steps'],'trace_total_events':x['trace']['total_events'],'trace_retained_events':len(x['trace']['events']),'actual_source_trace_sha256':sha(x['trace']),'actual_ir_trace_sha256':sha(y['trace']),'checked_ir_sha256':t['h'],'flow_status':'UNKNOWN','flow':None,'flow_reason':None,'expected_control_path':'UNKNOWN_NOT_INDEPENDENTLY_APPROVED'}
 try:
  # Independent checked loader trace has exact equivalent events; validate both identities.
  if life.lifecycle(t,y,a.trace_limit) is None:q,why=None,'incomplete retained lifecycle'
  else:q,why=project_flow(t,x,snap,a)
  z.update(flow_status='OBSERVED_COMPLETE'if q is not None else'UNKNOWN',flow=q,flow_reason=why)
 except Error as e:
  if e.code!='E_SCOPE':raise
  z['flow_reason']=str(e)
 return z
def diagram(case):
 # Compact overview from verified event aggregates only; exact sequence is in
 # the JSON report. No cross-case or independent expectation control edges.
 lines=['digraph root {','graph [rankdir=TB, bgcolor="white", pad=.18, nodesep=.24, ranksep=.35];','node [fontname="Noto Sans CJK SC", shape=box, style="rounded,filled", fontsize=11, color="#64748b", fillcolor="#f8fafc"];','edge [fontname="Noto Sans CJK SC", fontsize=9, color="#64748b"];']
 def node(n,label,color='#f8fafc',shape='box'):lines.append(n+graph.attr(label=label,fillcolor=color,shape=shape)+';')
 def edge(u,v,label='',style='solid',color='#64748b'):lines.append(u+' -> '+v+graph.attr(label=label,style=style,color=color)+';')
 def brief(v):
  s=canon(v).decode();return s if len(s)<=240 else s[:240]+'…（完整见 JSON）'
 node('case','独立批准案例 '+case['case_id']+'\n入口 '+case.get('root','')+'\n输入 '+case['input_sha256'][:12],'#dbeafe')
 node('expected','原独立完整期望\n'+brief(case.get('independent_approved_full_result')),'#dbeafe')
 status=case['final_status'];node('actual','实际完整结果 '+status+'\n'+brief(case.get('actual_complete_typed_result')),'#dcfce7'if status=='MATCH'else'#fecaca'if status=='CONFLICT'else'#e5e7eb')
 edge('case','expected','独立原批准','dotted');edge('expected','actual','比较，非控制边','dotted')
 if case['flow_status']=='OBSERVED_COMPLETE':
  q=case['flow'];nodes={r['definition']:'f'+str(i)for i,r in enumerate(q['actual_activations'])}
  for r in q['actual_activations']:
   d=r['definition'];short=d.split('::')[-1];node(nodes[d],short+'\n'+d.split('::')[0]+'\n实际激活 '+str(r['count'])+' 次','#dcfce7')
  for r in q['actual_direct_calls']:
   edge(nodes[r['caller']],nodes[r['callee']],r['call_node_id']+' ×'+str(r['occurrences']),'solid','#16a34a')
  edge('case',nodes[case['root']],'实际执行','dotted')
  # Restrict diagram by number of labels rather than hiding unsupported
  # observations; full exact sequence remains in machine-readable view.
  rows=q['actual_decisions'];label='实际分支/匹配（聚合）\n'+'\n'.join(r['node_id']+' '+r['kind']+' '+', '.join(k+':'+str(v)for k,v in sorted(r['outcomes'].items()))for r in rows[:24])
  if len(rows)>24:label+='\n另 '+str(len(rows)-24)+' 处见完整 JSON'
  node('decisions',label,'#dcfce7','note');edge(nodes[case['root']],'decisions','实际观察摘要，非控制边','dotted')
 else:node('unknown','流程 UNKNOWN\n'+str(case.get('flow_reason')or case.get('reason')),'#e5e7eb');edge('case','unknown','未知','dotted')
 node('legend','绿实线：真实已观察调用次数（非逐事件顺序）\n原独立批准只有完整期望结果；目标控制路径 UNKNOWN。\n未执行案例/入口未知；不声明全33门禁重跑。','#f8fafc','note');edge('actual','legend','','dotted')
 lines.append('}');return ('\n'.join(lines)+'\n').encode()
def invoke(a,Workspace,exact_config,read_json,cli):
 global data
 need(all(raw(m.__file__)==PINS[k]for k,m in [('typed',typed),('life',life),('render',render),('graph',graph)]),'E_ENGINE','exact existing typing, lifecycle and renderer components')
 cfg=exact_config(a.workspace);need(cfg.get('edit_profile')==PROFILE and cfg.get('multi_data_root_sha256')==PINS['data'],'E_SCOPE','exact explicit concrete multi-data root only')
 need(1<=a.trace_limit<=16384 and 1<=a.budget<=1000000,'E_RESOURCE','bounded pure actual observation')
 rh=raw(a.request);req=read_json(a.request);need(rh==a.request_sha256 and type(req)is dict and set(req)=={'schema','original_policy_sha256','selection'}and req['schema']==SCHEMA and type(req['selection'])is list and 1<=len(req['selection'])<=3,'E_INPUT','explicit exact existing approved root-case selection')
 need(not a.output.exists(),'E_OUTPUT','new private evidence directory');out=a.output;out.mkdir();disk_guard(out)
 pin=read_json(a.pin);ws=Workspace(cfg,write=False)
 try:
  import standard_multi_data_project as data
  need(raw(data.__file__)==PINS['data'],'E_ENGINE','exact existing concrete data root component')
  snap=ws.read(pin);tt=scope(ws,snap);g=snap['gate'];need(req['original_policy_sha256']==g['spec_sha'],'E_PIN','exact original independent policy approval')
  pcs={c['id']:c for c in ws.impl.policy.doc['cases']};need(len(pcs)==len(g['cases']),'E_SCOPE','unique original policy cases')
  chosen={}
  for row in req['selection']:
   need(type(row)is dict and set(row)=={'entry','case_ids'}and row['entry']in tt and row['entry']not in chosen and type(row['case_ids'])is list and 1<=len(row['case_ids'])<=4 and len(set(row['case_ids']))==len(row['case_ids']),'E_SCOPE','explicit unique approved root and finite cases')
   need(all(i in pcs and pcs[i]['entry']==row['entry']for i in row['case_ids']),'E_SCOPE','case belongs to selected root and original policy only');chosen[row['entry']]=[pcs[i]for i in row['case_ids']]
  need(sum(map(len,chosen.values()))<=6,'E_RESOURCE','bounded selected actual cases')
  frozen={'program':pin,'original_policy_sha256':g['spec_sha'],'request_sha256':rh,'selected':[{'entry':f,'case_id':c['id'],'input_sha256':sha(c['args']),'expected_full_result_sha256':sha(c['expected'])}for f,cs in chosen.items()for c in cs],'expected_control_path':'UNKNOWN_NOT_INDEPENDENTLY_APPROVED'}
  pp=save(out/'independent-expectations-before-actual.json',frozen);ph=raw(pp);res=[];receipts=[]
  for j,(f,cs) in enumerate(chosen.items()):
   disk_guard(out)
   with tempfile.TemporaryDirectory(prefix='root-transport-',dir=out)as td:
    t=transport(ws,snap,tt[f],f,Path(td)/'checked');receipts.append(t['receipt'])
    for i,c in enumerate(cs):
     disk_guard(out);need(raw(pp)==ph,'E_PIN','frozen original independent expectation changed')
     p=out/f'root-{j}-case-{i}';r=actual(t,snap,c,p,a);r.setdefault('root',f)
     dot=diagram(r);svg=render.safe_svg(dot);(p/'flow.dot').write_bytes(dot);(p/'flow.svg').write_bytes(svg)
     r['diagram']={'dot_sha256':raw(p/'flow.dot'),'svg_sha256':raw(p/'flow.svg')};save(p/'actual-flow.json',r);res.append(r)
  need(ws.read(pin)==snap and raw(pp)==ph and raw(a.request)==rh,'E_STALE','accepted authority or independent approved selection changed')
  unselected=[{'entry':c['entry'],'case_id':c['id'],'status':'NOT_REVALIDATED'}for c in pcs.values()if c['id']not in {r['case_id']for r in res}]
  report={'ok':True,'schema':'bind.standard-multi-data-root-flow-report-v1','program':pin,'original_policy_sha256':g['spec_sha'],'original_gate_receipt_case_count':len(g['cases']),'original_gate_reexecuted':False,'selected_roots':list(chosen),'transport_receipts':receipts,'cases':res,'unselected_original_cases':unselected,'independent_expectations_sha256':ph,'status':'UNKNOWN'if any(r['final_status']=='UNKNOWN'or r['flow_status']=='UNKNOWN'for r in res)else'VERIFIED_SELECTED_RESULT_CONFLICT'if any(r['final_status']=='CONFLICT'for r in res)else'VERIFIED_SELECTED_ACTUAL_FLOW_AND_RESULT','approval_granted':False,'publication':'NOT_PUBLISHED','scope':'selected original independently approved concrete inputs/full results only, observed actual flow not independently approved expected path; unselected cases not revalidated'}
  save(out/'standard-multi-data-root-flow.json',report);return report,0
 finally:ws.close()
