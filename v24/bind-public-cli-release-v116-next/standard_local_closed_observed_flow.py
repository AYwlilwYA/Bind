"""Read-only exact selected local-closed approved data case actual flow.
Dynamic callee identity comes from matched actual source/IR activation, not
the finite set alone. Alias capture values/object provenance remain unknown.
"""
from pathlib import Path
from collections import Counter
import tempfile,shutil,textwrap
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw,save,prior
import standard_locked_dual_guard_alignment as render
import flow_diagram as graph
SCHEMA='bind.standard-local-closed-observed-flow-v1'
PROFILE='standard-0.1-workbench-direct-large-locked'
PINS={'local':'91cd230cd952ee3b99957985c90938ba1dad082a11ac872c744f077beabbe9f4','proof':'9b6b7c3769a276a87b68e757cd29bac2817a34d14bba07109839cc3321664a3c','ci':'74ef3504f58937c8c4f1cab62dacc69d196f37614da3c39be6a1a41d488b7021','render':'691e455ebaa863ac6002f0ebd6bfd937b372cec34b7f156b670aaf13b912ca8b','graph':'4b36382cbb34f2b1baf659732d54c4e24b1ffad4f19c0483295ef3aba5651fa5'}
def register(subs):
 p=subs.add_parser('standard-local-closed-observed-flow',help='selected original approved local closed data case actual dynamic target/port/flow observation, private read-only')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384)
def disk_guard(p):need(shutil.disk_usage(p).free>=85*1024*1024,'E_RESOURCE','85MiB diagnostic evidence floor')
def at(o,p):
 for k in p:o=o[k]
 return o
def model(snap,p,local):
 pr=p['proof'];src=snap['source'];lifted=local.ci.lift(src);back,wire,_,_=local.ci.decode(lifted)
 need(canon(back)==canon(src)and canon(wire)==canon(local.direct.wire_from_direct(src)[0])and canon(local.direct.up.lower(wire))==canon(p['transport'])and sha(lifted)==pr['analysis_view_sha256'],'E_PIN','exact reversible checked callable analysis')
 ds=local.callable_direct.canonical_defs({'source':lifted});interfaces=local.ci.declared(lifted,encoded=True);fns={f['id']:f for f in p['ir']['functions']};reg=snap['relation_report']['identity_registry'];lookup={}
 for n,r in reg['live'].items():
  key=(r['definition_id'],prior.path_text(r['definition_id'],r['path']),r['kind']);need(key not in lookup,'E_EVIDENCE','ambiguous stable path');lookup[key]=n
 def locator(d,path,kind):
  n=lookup.get((d,path,kind));need(n is not None,'E_SCOPE','exact stable source anchor absent');return n
 def srcnode(d,path,kind):return at(ds[d],reg['live'][locator(d,path,kind)]['path'])
 def argnode(d,n,edge,j):return locator(d,prior.path_text(d,reg['live'][n]['path']+[edge,j,'value']),'expr')
 captures=[]
 for row in pr['closure_constructions']:
  owner=row['owner'];target=row['target'];path=prior.path_text(owner,row['path']);node=locator(owner,path,'expr');decl=srcnode(owner,path,'expr')
  need(decl['op']=='closure'and decl['target']==target and sorted(z['port_id']for z in decl['captures'])==row['captured_ports'],'E_PIN','exact proof static captured edges')
  args=[]
  for j,z in enumerate(decl['captures']):
   pid=z['port_id'];formal=ds[target]['ports'][pid];ix=row['edges'][j];need(fns[target]['ports'][ix]['id']==formal['abi_name'],'E_PIN','static capture target slot')
   args.append({'captured_target_port_id':pid,'capture_argument_node_id':argnode(owner,node,'captures',j),'target_abi_name':formal['abi_name'],'source_ref_port_id':z['value']['id']if row['refs'][j]>=0 else None,'capture_mode':'ALIAS'if row['refs'][j]>=0 else'VALUE','scope':'static checked captured declaration, not observed capture value or runtime object identity'})
  captures.append({'owner':owner,'closure_node_id':node,'target':target,'captures':args,'scope':'static checked declaration, not proof that any particular runtime closure object was constructed or invoked'})
 return {'ds':ds,'fns':fns,'interfaces':interfaces,'lookup':lookup,'reg':reg,'locator':locator,'srcnode':srcnode,'argnode':argnode,'static_captures':captures,'proof':pr,'ir':p['ir']}
def lifecycle(t,x,limit,rev,h,root):
 tr=x['trace'];ev=tr['events'];fns=t['fns'];stack=[];acts={};ret={}
 need(tr['schema']=='bind.actual-flow-trace-v1'and tr['scope']=='interpreted_actual_dispatch'and x['mode']=='interpreted'and tr['program_revision']==rev and tr['program']['entry']==root and tr['program']['checked_ir_sha256']==h and tr['event_limit']==limit,'E_PIN','exact current actual closed lifecycle trace')
 need(len(ev)<=limit and tr['total_events']-len(ev)==tr['omitted_events'] and tr['event_stream_complete']==(tr['omitted_events']==0),'E_EVIDENCE','trace omission receipt inconsistent')
 if not tr['event_stream_complete']or tr['projection_failures']or tr['program_identity_mismatches']:return None
 need(ev and [e['seq']for e in ev]==list(range(1,len(ev)+1)),'E_EVIDENCE','noncontiguous complete trace')
 rc=ev[0]['context'];step=-1
 for e in ev:
  f=fns.get(e['definition']);ctx=e['context'];k=e['kind'];need(f and e['root_context']==rc and e['program_revision']==rev and step<=e['step']<=x['steps'],'E_EVIDENCE','actual source/IR event identity and step order');step=e['step']
  if k=='activation':
   need(ctx not in acts and e['input_port_count']==len(f['ports'])and set(e['inputs'])<={p['id']for p in f['ports']},'E_EVIDENCE','actual activation identity and projected input names')
   if not stack:need(e['seq']==1 and rc==ctx and e['definition']==root and e['origin']=='root'and e['parent_context'] is None,'E_EVIDENCE','actual unique root activation')
   else:
    q=e['callsite'];pf=fns[stack[-1]['definition']];i=pf['code'][q['pc']]
    need(e['origin']=='call_or_invoke'and e['parent_context']==stack[-1]['context']and q['definition']==pf['id']and q['path']==i['path']and i['pc']==q['pc']and q['kind']==i['op']in ('call','invoke'),'E_EVIDENCE','checked call/invoke activation anchor')
    if q['kind']=='call':need(i['a']==f['index'],'E_EVIDENCE','actual static target')
    else:
     n=t['srcnode'](pf['id'],q['path'],'expr');need(n['op']=='invoke'and n['value'].get('op')=='ref','E_SCOPE','exact proved owned callable interface')
     pid=n['value']['id'];iface=t['interfaces'].get(pid);need(iface and iface[0]==pf['id'] and f['id']in t['proof']['interface_targets'][iface[1]['interface_id']],'E_EVIDENCE','actual observed dynamic target outside exact static proved finite scope')
   acts[ctx]=e;stack.append(e)
  else:
   need(stack and stack[-1]['context']==ctx and stack[-1]['definition']==f['id'],'E_EVIDENCE','actual current activation')
   i=f['code'][e['pc']];need(i['pc']==e['pc']and i['path']==e['path'],'E_EVIDENCE','checked actual event source')
   if k=='return':
    need(i['op']=='end'and e['exit']in f['exits']and e['parent_context']==stack[-1]['parent_context'],'E_EVIDENCE','checked return context');ret[ctx]=e;stack.pop()
   elif k=='branch':need(i['op']=='jump_false'and type(e['condition'])is bool and e['successor_pc']==(i['pc']+1 if e['condition']else i['a']),'E_EVIDENCE','exact checked branch successor')
   else:need(False,'E_SCOPE','unrecognized local closed trace event')
 need(not stack and set(acts)==set(ret)and step==x['steps'],'E_EVIDENCE','actual complete activation/return lifecycle')
 return acts,ret
def flow_projection(t,x,l):
 acts,ret=l;ds=t['ds'];fns=t['fns'];loc=t['locator'];sn=t['srcnode'];an=t['argnode'];reg=t['reg'];rows=[];calls=[];decisions=[];counts=Counter(z['definition']for z in acts.values())
 def projection(v):
  if v is None:return {'status':'UNKNOWN_NOT_RETAINED'}
  if v=={'alias_not_read_for_trace':True}:return {'status':'UNKNOWN_ALIAS_NOT_READ_FOR_TRACE'}
  if v.get('inspection_only')or v.get('kind')=='ref':return {'status':'OPAQUE_RUNTIME_INSPECTION_ONLY','projection':v}
  return {'status':'RETAINED_VALUE_PROJECTION','projection':v}
 for e in x['trace']['events']:
  d=e['definition'];k=e['kind'];ctx=e['context'];seq=e['seq']
  if k=='activation':
   r={'kind':k,'seq':seq,'definition':d,'context':ctx,'parent_context':e['parent_context'],'return_seq':ret[ctx]['seq'],'input_projection_is_complete':e.get('inputs_complete',False)}
   if e['parent_context'] is not None:
    q=e['callsite'];owner=q['definition'];path=q['path'];op=q['kind'];node=loc(owner,path,'expr');decl=sn(owner,path,'expr');ins=fns[owner]['code'][q['pc']];target_ports={z['abi_name']:pid for pid,z in ds[d]['ports'].items()};need(len(target_ports)==len(ds[d]['ports']),'E_EVIDENCE','unique target ABI names')
    edges=[];given=set();iface_id=None;allowed=None
    if op=='call':
     need(decl['op']=='call'and decl['target']==d and len(decl['args'])==len(ins['edges']),'E_EVIDENCE','exact checked static edge declaration')
     for j,z in enumerate(decl['args']):
      pid=z['port_id'];abi=ds[d]['ports'][pid]['abi_name'];need(fns[d]['ports'][ins['edges'][j]]['id']==abi,'E_EVIDENCE','checked static target PortID/order');given.add(abi);edges.append({'evaluation_index':j,'argument_node_id':an(owner,node,'args',j),'target_port_id':pid,'target_abi_name':abi,'activation_input':projection(e['inputs'].get(abi))})
    else:
     pid=decl['value']['id'];iface=t['interfaces'][pid][1];iface_id=iface['interface_id'];allowed=t['proof']['interface_targets'][iface_id]
     need(len(decl['args'])==ins['a']==len(ins['literal']),'E_EVIDENCE','checked invoke arity/order')
     for j,z in enumerate(decl['args']):
      ip=z['port_id'];abi=iface['ports'][ip]['abi_name'];need(ins['literal'][j]==abi and abi in target_ports and abi not in given,'E_EVIDENCE','exact checked runtime selected target ABI argument');given.add(abi);edges.append({'evaluation_index':j,'argument_node_id':an(owner,node,'args',j),'derived_callable_interface_port_id':ip,'actual_target_port_id':target_ports[abi],'target_abi_name':abi,'activation_input':projection(e['inputs'].get(abi))})
    remaining=sorted(set(target_ports)-given)
    if op=='call':need(not remaining,'E_EVIDENCE','all direct call ports mapped')
    else:
     # These slots are not supplied by this actual invoke's named edges.
     # Existing finite static proof may describe possible capture ports; it
     # never supplies a runtime object ID or alias value.
     sets=[set(a['captured_target_port_id']for a in z['captures'])for z in t['static_captures']if z['target']==d]
     need(set(target_ports[z]for z in remaining)in sets,'E_EVIDENCE','observed callee nonargument slots outside exact admitted static closure declarations')
    row={'seq':seq,'context':ctx,'parent_context':e['parent_context'],'return_seq':ret[ctx]['seq'],'caller':owner,'actual_callee':d,'call_kind':op,'node_id':node,'checked_pc':q['pc'],'declared_interface_owner_port_id':decl['value']['id']if op=='invoke'else None,'derived_callable_interface_id':iface_id,'static_allowed_targets_not_actual_selection':allowed,'ordered_supplied_edges':edges,'actual_nonargument_target_slots':[{'target_port_id':target_ports[abi],'target_abi_name':abi,'activation_input':projection(e['inputs'].get(abi))}for abi in remaining],'closure_object_invocation_link':'UNKNOWN_NOT_RETAINED'if op=='invoke'else None}
    calls.append(row);r['call_index']=len(calls)-1
   rows.append(r)
  elif k=='return':rows.append({'kind':k,'seq':seq,'context':ctx,'definition':d,'parent_context':e['parent_context'],'exit':e['exit'],'pc':e['pc'],'value_projection':projection(e.get('value'))})
  elif k=='branch':
   candidates=[]
   for kind in ('stmt','expr'):
    n=t['lookup'].get((d,e['path'],kind))
    if n is None:continue
    z=at(ds[d],reg['live'][n]['path']);op=z['op'];name=z.get('name',op)
    if kind=='stmt'and op=='activate' or kind=='expr'and op=='prim'and name in ('and','or','select'):candidates.append((n,kind,name))
   need(len(candidates)==1,'E_SCOPE','missing exact supported stable branch anchor')
   n,nk,no=candidates[0];r={'kind':k,'seq':seq,'context':ctx,'definition':d,'node_id':n,'node_kind':nk,'source_operator':no,'pc':e['pc'],'actual_condition':e['condition'],'successor_pc':e['successor_pc']};rows.append(r);decisions.append(r)
  else:need(False,'E_SCOPE','unknown actual local closed event')
 need(len(rows)==len(x['trace']['events']),'E_EVIDENCE','projected complete event count')
 return {'actual_activations':[{'definition':d,'count':n}for d,n in sorted(counts.items())],'actual_calls_in_observed_order':calls,'actual_decisions':decisions,'actual_lifecycle_events':rows,'scope':'actual target identity/activation order and checked static argument ports; no arbitrary field dataflow, no runtime closure-object link or alias capture value inferred'}
def observe(p,snap,c,out,a,t,local):
 out.mkdir();rev=p['revision'];h=p['proof']['checked_ir_sha256'];root=p['proof']['root'];local.check_input(c['args'],p);need(local.proof.data_value(c['expected'],p['proof']['root_return']),'E_SCOPE','original independent result bounded closed data')
 ap=save(out/'args.json',c['args']);xs=[]
 with tempfile.TemporaryDirectory(dir=out,prefix='exact-closed-transport-')as td:
  for n,doc,typ in [('source',p['transport'],'source'),('ir',p['ir'],'ir')]:
   f=save(Path(td)/(n+'.json'),doc);d=sha(doc)
   core=Path(t['core']);v,rc=prior.command(None,n,[core,'run'if n=='source'else'run-ir',f,'--expect-'+typ+'-sha',d,'--revision',rev,'--args-file',ap,'--mode','interpreted','--budget',local.BUDGET,'--heap-objects',65536,'--trace-limit',a.trace_limit])
   if rc or not v or not v.get('ok'):return {'case_id':c['id'],'input_sha256':sha(c['args']),'final_status':'UNKNOWN','flow_status':'UNKNOWN','reason':'actual bounded normal result unavailable'}
   local.result_match(v,p,running=True);need(v['input_raw_sha256']==d and v['trace']['program'].get('source_sha256'if n=='source'else'checked_ir_sha256')==d and v['returns']==p['proof']['root_return'] and v['type_params']==[]and v['exits']==['value'] and (v['source_sha256']==d and v['resolved_graph_sha256']==p['check']['resolved_graph_sha256']if n=='source'else v['checked_ir_raw_sha256']==d),'E_PIN','actual current source/IR trace transport and root type');xs.append(v)
 x,y=xs;need(prior.outcome(x)==prior.outcome(y)and x['managed_gc']==y['managed_gc']and canon(x['value'])==canon(y['value'])and local.proof.data_value(x['value'],p['proof']['root_return'])and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual source/independent IR typed result or runtime trace differs')
 r={'case_id':c['id'],'root':root,'input_sha256':sha(c['args']),'independent_approved_full_result':c['expected'],'actual_complete_typed_result':x['value'],'final_status':'MATCH'if canon(c['expected'])==canon(x['value'])else'CONFLICT','actual_source_ir_agreement':True,'actual_steps':x['steps'],'trace_total_events':x['trace']['total_events'],'trace_retained_events':len(x['trace']['events']),'actual_source_trace_sha256':sha(x['trace']),'actual_ir_trace_sha256':sha(y['trace']),'expected_control_path':'UNKNOWN_NOT_INDEPENDENTLY_APPROVED','flow_status':'UNKNOWN','flow':None,'flow_reason':None}
 try:
  a1=lifecycle(t,x,a.trace_limit,rev,h,root);a2=lifecycle(t,y,a.trace_limit,rev,h,root)
  if a1 is None or a2 is None:r['flow_reason']='incomplete retained lifecycle'
  else:r.update(flow_status='OBSERVED_COMPLETE',flow=flow_projection(t,x,a1))
 except Error as e:
  if e.code!='E_SCOPE':raise
  r['flow_reason']=str(e)
 return r
def diagram(c,static):
 lines=['digraph closed {','graph [rankdir=TB, bgcolor="white", pad=.18, nodesep=.25, ranksep=.35];','node [fontname="Noto Sans CJK SC", shape=box, style="rounded,filled", fontsize=11, color="#64748b"];','edge [fontname="Noto Sans CJK SC", fontsize=9];']
 def n(i,label,color='#f8fafc'):lines.append(i+graph.attr(label=label,fillcolor=color)+';')
 def e(u,v,label='',style='solid',color='#64748b'):lines.append(u+' -> '+v+graph.attr(label=label,style=style,color=color)+';')
 def short(z):
  v=canon(z).decode();v=v if len(v)<=240 else v[:240]+'…（完整见 JSON）';return '\n'.join(textwrap.wrap(v,width=55,break_long_words=True,break_on_hyphens=False))
 n('case','原独立批准案例 '+c['case_id']+'\n输入 '+c['input_sha256'][:12],'#dbeafe');n('expected','原独立完整期望\n'+short(c.get('independent_approved_full_result')),'#dbeafe');n('result','实际完整结果 '+c['final_status']+'\n'+short(c.get('actual_complete_typed_result')),'#dcfce7'if c['final_status']=='MATCH'else'#fecaca'if c['final_status']=='CONFLICT'else'#e5e7eb');e('case','expected','原批准','dotted');e('expected','result','比较，非控制边','dotted')
 # Declarations are not runtime constructions. No arrows connect static
 # capture definitions to observed dynamic targets as if the object link were known.
 labels=['静态已检查的 closure 声明（非运行对象）']
 for s in static:labels.append(s['closure_node_id']+' → '+s['target'].split('::')[-1]+': '+(', '.join(z['target_abi_name']+' '+z['capture_mode']for z in s['captures'])or'无捕获'))
 n('static','\n'.join(labels),'#fef3c7')
 if c['flow_status']=='OBSERVED_COMPLETE':
  q=c['flow'];rows=[z for z in q['actual_calls_in_observed_order']if z['call_kind']=='invoke'];labels=['实际动态调用顺序（按真实 activation seq）']
  for z in rows[:24]:
   vals=', '.join(p['target_abi_name']+' '+p['target_port_id'] if p.get('target_port_id')else p['target_abi_name']+' '+p['actual_target_port_id']for p in z['ordered_supplied_edges'])
   alias=[p['target_abi_name']for p in z['actual_nonargument_target_slots']if p['activation_input']['status']=='UNKNOWN_ALIAS_NOT_READ_FOR_TRACE']
   labels.append('#'+str(z['seq'])+' '+z['node_id']+' → '+z['actual_callee'].split('::')[-1]+' ('+vals+')'+(' alias UNKNOWN: '+','.join(alias)if alias else''))
  if len(rows)>24:labels.append('另 '+str(len(rows)-24)+' 次见完整 JSON')
  n('invokes','\n'.join(labels),'#dcfce7');e('case','invokes','实际观察','dotted');n('counts','实际 activation 数与已观察 checked branch 数\n'+'\n'.join(textwrap.wrap(', '.join(z['definition'].split('::')[-1]+':'+str(z['count'])for z in q['actual_activations']),width=53,break_long_words=False))+'\nbranch events '+str(len(q['actual_decisions'])),'#dcfce7');e('invokes','counts','独立摘要，非控制边','dotted')
 else:n('unknown','流程 UNKNOWN\n'+str(c.get('flow_reason')or c.get('reason')),'#e5e7eb');e('case','unknown','未知','dotted')
 n('limit','运行 closure 对象→invoke 对应关系 UNKNOWN；alias 捕获值未读 UNKNOWN。\n原批准独立完整输出，不包含目标控制路径。未选 case 未重新验证。','#e5e7eb');e('result','limit','','dotted');e('static','limit','非运行证据','dotted');
 # Invisible layout constraints have no semantic edges.
 lines.append('result -> static [style=invis];');lines.append(('static -> invokes [style=invis];'if c['flow_status']=='OBSERVED_COMPLETE'else'static -> unknown [style=invis];'));
 if c['flow_status']=='OBSERVED_COMPLETE':lines.append('counts -> limit [style=invis];')
 else:lines.append('unknown -> limit [style=invis];')
 lines.append('}');return ('\n'.join(lines)+'\n').encode()
def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(render.__file__)==PINS['render']and raw(graph.__file__)==PINS['graph'],'E_ENGINE','exact prior render helpers')
 cfg=exact_config(a.workspace);need(cfg.get('edit_profile')==PROFILE and cfg.get('local_closed_data_engine_sha256')==PINS['local'],'E_SCOPE','exact local closed data accepted editor only')
 need(1<=a.trace_limit<=16384,'E_RESOURCE','bounded trace only; original execution budget/heap retained')
 r=read_json(a.request);rh=raw(a.request);need(rh==a.request_sha256 and type(r)is dict and set(r)=={'schema','original_policy_sha256','entry','case_ids'}and r['schema']==SCHEMA and type(r['case_ids'])is list and 1<=len(r['case_ids'])<=3 and len(set(r['case_ids']))==len(r['case_ids']),'E_INPUT','explicit existing approved root and bounded selected cases')
 out=a.output;need(not out.exists(),'E_OUTPUT','new private evidence directory');out.mkdir();disk_guard(out)
 pin=read_json(a.pin);ws=Workspace(cfg,write=False)
 try:
  import standard_local_closed_project as local
  need(raw(local.__file__)==PINS['local']and raw(local.proof.__file__)==PINS['proof']and raw(local.ci.__file__)==PINS['ci'] and type(ws.impl.profile)is local.Profile and type(ws.impl.engine)is local.Engine,'E_ENGINE','exact existing accepted local closed engine/proof/interface')
  snap=ws.read(pin);eng=ws.impl.engine;g=snap['gate'];need(raw(eng.core)==eng.core_sha==prior.FIXED and g['pins']==eng.pins and snap['revision']==1 and g['program_sha']==sha(snap['source'])and g['spec_sha']==snap['approved_spec_sha']==ws.impl.policy.hash==r['original_policy_sha256'],'E_PIN','exact original accepted closed project and independent policy')
  p=eng.prepare(snap['source'],snap['revision']);need(p['proof']==g['local_closed_data_proof']and p['check']==g['checked']and p['independent']==g['independent_check']and p['projection']==g['projection'],'E_PIN','actual current source/checked proof differs from original receipt')
  pr=p['proof'];need(r['entry']==pr['root'],'E_SCOPE','only exact original root')
  pcs={c['id']:c for c in ws.impl.policy.doc['cases']};need(len(pcs)==len(g['cases'])and all(i in pcs and pcs[i]['entry']==pr['root']for i in r['case_ids']),'E_SCOPE','selected actual inputs only original independently approved policy cases')
  tf=model(snap,p,local);tf['core']=eng.core
  pre=save(out/'independent-expectations-before-actual.json',{'program':pin,'request_sha256':rh,'original_policy_sha256':g['spec_sha'],'checked_ir_sha256':pr['checked_ir_sha256'],'selected':[{'case_id':i,'input_sha256':sha(pcs[i]['args']),'expected_result_sha256':sha(pcs[i]['expected'])}for i in r['case_ids']],'static_capture_declarations':tf['static_captures'],'expected_control_path':'UNKNOWN_NOT_INDEPENDENTLY_APPROVED'});ph=raw(pre);results=[]
  for j,i in enumerate(r['case_ids']):
   disk_guard(out);need(raw(pre)==ph,'E_PIN','original independent expectations changed');d=out/f'case-{j}';z=observe(p,snap,pcs[i],d,a,tf,local);dot=diagram(z,tf['static_captures']);svg=render.safe_svg(dot);(d/'flow.dot').write_bytes(dot);(d/'flow.svg').write_bytes(svg);z['diagram']={'dot_sha256':raw(d/'flow.dot'),'svg_sha256':raw(d/'flow.svg')};save(d/'observed-flow.json',z);results.append(z)
  need(ws.read(pin)==snap and raw(pre)==ph and raw(a.request)==rh,'E_STALE','original accepted authority or independent approved request changed')
  report={'ok':True,'schema':'bind.standard-local-closed-observed-flow-report-v1','program':pin,'original_policy_sha256':g['spec_sha'],'original_gate_receipt_case_count':len(g['cases']),'full_gate_reexecuted':False,'actual_checked_ir_sha256':pr['checked_ir_sha256'],'static_capture_declarations':tf['static_captures'],'static_allowed_targets':pr['interface_targets'],'cases':results,'unselected_case_ids_not_revalidated':[i for i in pcs if i not in r['case_ids']],'status':'UNKNOWN'if any(z['final_status']=='UNKNOWN'or z['flow_status']=='UNKNOWN'for z in results)else'VERIFIED_SELECTED_RESULT_CONFLICT'if any(z['final_status']=='CONFLICT'for z in results)else'VERIFIED_SELECTED_ACTUAL_DYNAMIC_FLOW_AND_RESULT','approval_granted':False,'publication':'NOT_PUBLISHED','scope':'actual local dynamic target/activation/port observations only; opaque ref identity not attached to invoke, unread alias value unknown; no independently approved desired path, exact selected original full output only'}
  save(out/'standard-local-closed-observed-flow.json',report);return report,0
 finally:ws.close()
