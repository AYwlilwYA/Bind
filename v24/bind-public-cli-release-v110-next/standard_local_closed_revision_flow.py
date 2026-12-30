"""Exact same-Store current/historical local closed editor flow comparison.
Selected original approved cases; narrow new-node structural execution witness
only for complete observed straight-line normal activation/checked PC steps.
No mutation, independent approval, native, or guessed runtime captures.
"""
from pathlib import Path
import copy,tempfile,shutil,textwrap,json
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw,save,prior
import standard_local_closed_observed_flow as old
import standard_locked_dual_guard_alignment as render
import flow_diagram as graph
SCHEMA='bind.standard-local-closed-revision-flow-v1'
EDITOR='538dce828506d65d040d5f5f193f4150d91f30556da888f76ef441d00ded8aa1'
OBSERVER='5a32a6adb8a234e262bd898be5766e84a3b25955bc7ffdf76fa5cf066289e010'
SIGNATURE_EDITOR='346292b3d90a10238ea70562dcdaad0eab908eaa05101269034d349147f07b94'
SIGNATURE_COMPONENTS={'closed_capture_signature_editor':SIGNATURE_EDITOR,'closed_capture_signature_planner':'cbd3e7d9ecf2499f73cd48405e3a9e29cffe758af98fcc95ca95e3704dea891d','closed_capture_signature_native_adapter':'55d5f3cf50831ddc2befcb0a902d834f7b23dff292e2273b68c57ce83ed502ff'}
RETIREMENT_EDITOR='08425122e9b92a3846c59129105647089ed5943ca4a0000e068526a275023505'
RETIREMENT_COMPONENTS={'closed_capture_retirement_editor':RETIREMENT_EDITOR,'closed_capture_retirement_planner':'11255316079629c04571c5f8d849cd1814301c600cab4bf6d50784ac24c2d63a','closed_capture_retirement_native_adapter':'3c29a2a8a574002e7071863093e45e8f93c0ff1775d8773e466fa3d38a6de737'}
PROFILE='standard-0.1-workbench-direct-large-locked'
LINEAR={'load','const','prim','record','list','bind','unbind','pop','dup','end'}
def register(subs):
 p=subs.add_parser('standard-local-closed-revision-flow',help='read-only same-Store already-accepted local closed revision comparison; bounded new scalar-node actual structural witness')
 for k in ('workspace','pin','before-pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384)
def disk_guard(out):need(shutil.disk_usage(out).free>=85*1024*1024,'E_RESOURCE','85MiB diagnostic evidence floor')
def resolve_editor(cfg,editor):
 scope=editor;h=cfg['local_closed_data_engine_sha256']
 if h==SIGNATURE_EDITOR:
  import standard_closed_capture_signature_project as scope
  need(raw(scope.__file__)==SIGNATURE_EDITOR and scope.editor is editor and raw(scope.plan.__file__)==SIGNATURE_COMPONENTS['closed_capture_signature_planner'],'E_ENGINE','exact explicit signature editor and planner')
 elif h==RETIREMENT_EDITOR:
  import standard_closed_capture_retirement_project as scope
  sig=scope.previous;need(raw(scope.__file__)==RETIREMENT_EDITOR and raw(scope.retirement.__file__)==RETIREMENT_COMPONENTS['closed_capture_retirement_planner']and raw(sig.__file__)==SIGNATURE_EDITOR and sig.editor is editor and raw(sig.plan.__file__)==SIGNATURE_COMPONENTS['closed_capture_signature_planner'],'E_ENGINE','exact explicit retirement editor and inherited signature planner')
 else:need(h==EDITOR,'E_SCOPE','exact existing scalar editor')
 return scope
def actual_prepare(ws,snap,editor,scope):
 g=snap['gate'];eng=ws.impl.engine;local=editor.original
 eng.verify_pins()
 if scope is not editor:need(all(eng.pins.get(k)==h and raw(eng.components[k])==h for k,h in SIGNATURE_COMPONENTS.items()),'E_ENGINE','exact admitted signature editor components; leaf comparison only')
 if raw(scope.__file__)==RETIREMENT_EDITOR:
  need(all(eng.pins.get(k)==h and raw(eng.components[k])==h for k,h in RETIREMENT_COMPONENTS.items()),'E_ENGINE','exact admitted retirement-capable editor components; leaf comparison only')
  need(scope.history(snap)['items']=={},'E_SCOPE','only original leaf shape before any capture retirement history')
 need(type(ws.impl.profile)is scope.Profile and type(eng)is scope.Engine and raw(eng.core)==eng.core_sha==prior.FIXED and eng.pins['local_closed_data_editor']==EDITOR and eng.pins['local_closed_data_engine']==old.PINS['local'] and g['pins']==eng.pins and snap['engine_pins']==eng.pins and g['program_sha']==sha(snap['source'])and g['spec_sha']==snap['approved_spec_sha']==ws.impl.policy.hash,'E_PIN','exact same accepted closed editor authority and policy')
 p=eng.prepare(snap['source'],snap['revision'])
 need(p['proof']==g['local_closed_data_proof']and p['check']==g['checked']and p['independent']==g['independent_check']and p['projection']==g['projection'],'E_PIN','actual exact current/historical checked proof differs from accepted receipt')
 t=old.model(snap,p,local);t['core']=eng.core
 return p,t
def derive_change(before,after,p0,p1,editor):
 d=editor.direct; r0=before['relation_report']['identity_registry'];r1=after['relation_report']['identity_registry'];l0=r0['live'];l1=r1['live']
 need(set(l0)<=set(l1)and all(l0[n]==l1[n]for n in l0)and r0['retired']==r1['retired'],'E_SCOPE','single stable leaf replacement without retired or relocated existing nodes only')
 added=set(l1)-set(l0);need(len(added)==2,'E_SCOPE','exact two newly allocated expression child nodes')
 locs=[(n,l1[n])for n in sorted(added)];a,b=[v for _,v in locs]
 need(a['kind']==b['kind']=='expr'and a['definition_id']==b['definition_id']and a['path'][:-2]==b['path'][:-2]and {tuple(a['path'][-2:]),tuple(b['path'][-2:])}=={('args',0),('args',1)},'E_SCOPE','exact args/0 args/1 new children of one preserved expression')
 f=a['definition_id'];path=a['path'][:-2];parent=[n for n,z in l0.items()if z=={'definition_id':f,'kind':'expr','path':path}]
 need(len(parent)==1,'E_SCOPE','one exact stable changed parent')
 node=parent[0];v0=d.canon_node(before,node);v1=d.canon_node(after,node);fn=d.defs_raw(before['source'])[f]
 need(type(v0)is dict and set(v0)=={'op','id'}and v0['op']=='ref'and v0['id']in fn['ports']and fn['ports'][v0['id']]['type']=='i64'and type(v1)is dict and set(v1)=={'op','name','args'}and v1['op']=='prim'and v1['name']in ('add','sub')and type(v1['args'])is list and len(v1['args'])==2 and v1['args'][0]==v0 and type(v1['args'][1])is dict and set(v1['args'][1])=={'op','value'}and v1['args'][1]['op']=='const'and type(v1['args'][1]['value'])is int and -2**63<=v1['args'][1]['value']<2**63,'E_SCOPE','exact narrow scalar ref plus/minus literal expression only')
 candidate=copy.deepcopy(before['source']);q=d.defs_raw(candidate)[f]
 for k in path[:-1]:q=q[k]
 q[path[-1]]=copy.deepcopy(v1)
 need(canon(candidate)==canon(after['source']),'E_SCOPE','whole authoritative source differs outside exact preserved expression replacement')
 proof0=p0['proof'];proof1=p1['proof'];need(all(proof0[k]==proof1[k]for k in editor.WITNESSES),'E_SCOPE','unchanged original checked callable capture, root, type and effect witnesses required')
 by0={x['id']:x for x in p0['ir']['functions']};by1={x['id']:x for x in p1['ir']['functions']};need(set(by0)==set(by1)and all(by0[k]==by1[k]for k in by0 if k!=f),'E_SCOPE','exact unchanged other checked functions')
 i0=by0[f];i1=by1[f];c0=i0['code'];c1=i1['code']
 need({k:v for k,v in i0.items()if k!='code'}=={k:v for k,v in i1.items()if k!='code'},'E_SCOPE','exact unchanged owner checked function interface/locals/effect')
 for c in (c0,c1):
  need(c and [z['pc']for z in c]==list(range(len(c)))and all(z['op']in LINEAR for z in c)and [z['pc']for z in c if z['op']=='end']==[len(c)-1],'E_SCOPE','strict straight-line owner checked code with one final normal end, no control transfer/call')
 need(i0['exits']==i1['exits']==['value']and not i0['type_params'],'E_SCOPE','exact monomorphic owner normal value exit')
 pth=prior.path_text(f,path);oldins=[z for z in c0 if z['path']==pth];need(len(oldins)==1 and oldins[0]['op']=='load','E_SCOPE','exact former ref checked load')
 pc=oldins[0]['pc'];need(pc+2<len(c1),'E_SCOPE','new checked scalar sequence missing');ins=c1[pc:pc+3];ref,const,add=ins
 expected_paths=[prior.path_text(f,path+['args',0]),prior.path_text(f,path+['args',1]),pth]
 need([z['path']for z in ins]==expected_paths and [z['op']for z in ins]==['load','const','prim'] and add['primitive']==v1['name']and add['b']==2 and const['literal']==v1['args'][1]['value'] and ref['a']==oldins[0]['a'],'E_SCOPE','exact contiguous new ref/literal/operator checked sequence')
 abi=fn['ports'][v0['id']]['abi_name'];need(0<=ref['a']<len(i0['locals'])and i0['locals'][ref['a']]==abi and any(z['id']==abi and z['type']=='i64'for z in i0['ports']),'E_SCOPE','exact original scalar input slot')
 def nopc(c):return [{k:v for k,v in z.items()if k!='pc'}for z in c]
 need(nopc(c0[:pc])==nopc(c1[:pc])and nopc(c0[pc+1:])==nopc(c1[pc+3:])and len(c1)-len(c0)==2,'E_SCOPE','only checked instruction change is replacing ref by three exact instructions')
 child={tuple(z['path'][-2:]):n for n,z in locs}
 return {'owner':f,'preserved_parent_node_id':node,'old_value':v0,'new_value':v1,'new_nodes':[{'node_id':child[('args',0)],'checked_pc':ref['pc'],'checked_op':ref['op'],'path':ref['path']},{'node_id':child[('args',1)],'checked_pc':const['pc'],'checked_op':const['op'],'path':const['path']}],'old_parent_pc':pc,'new_parent_pc':add['pc'],'old_instruction_count':len(c0),'new_instruction_count':len(c1),'old_stable_nodes':len(l0),'retained_old_nodes':len(l0),'new_stable_nodes':len(added),'original_callable_witnesses_unchanged':True,'whole_source_only_exact_replacement':True,'old_code_sha256':sha(c0),'new_code_sha256':sha(c1),'conditional_step_delta_per_actual_unchanged_normal_owner_activation':2,'scope':'checked straight-line local scalar edit; no whole-program equivalence, alias capture runtime value or independent desired control path assumed'}
def normal_owner_witness(t,x,l,change,before):
 acts,rets=l;owner=change['owner'];f=t['fns'][owner];n=len(f['code']);es=x['trace']['events'];out=[]
 for ca,e in acts.items():
  if e['definition']!=owner:continue
  r=rets[ca];inner=[z for z in es if e['seq']<z['seq']<r['seq']]
  # No inner visible event or nested call: checked straight-line instructions;
  # actual normal end PC/step count corroborate each instruction's reach.
  if inner or r['pc']!=n-1 or r['step']-e['step']!=n or r['exit']!='value':
   return {'status':'UNKNOWN','reason':'actual normal activation step/PC or no-inner-event witness absent','activations':[]}
  out.append({'context':ca,'activation_seq':e['seq'],'return_seq':r['seq'],'activation_step':e['step'],'return_step':r['step'],'checked_final_pc':r['pc'],'actual_step_delta':r['step']-e['step'],'checked_code_length':n,'proved_nodes':[{'node_id':change['preserved_parent_node_id'],'pc':change['old_parent_pc']if before else change['new_parent_pc']}]+([]if before else change['new_nodes']),'scope':'derived checked straight-line normal execution, not raw per-instruction trace; capture alias runtime value unknown'})
 return {'status':'DERIVED_EXECUTED_ON_NORMAL_ACTIVATION'if out else'NOT_OBSERVED_NO_OWNER_ACTIVATION','activations':out}
def observe(p,t,c,out,a,change,before,local):
 out.mkdir();rev=p['revision'];h=p['proof']['checked_ir_sha256'];root=p['proof']['root'];local.check_input(c['args'],p);need(local.proof.data_value(c['expected'],p['proof']['root_return']),'E_SCOPE','original independent approved bounded closed output')
 ap=save(out/'args.json',c['args']);xs=[]
 with tempfile.TemporaryDirectory(dir=out,prefix='exact-closed-transport-')as td:
  for n,doc,typ in [('source',p['transport'],'source'),('ir',p['ir'],'ir')]:
   fp=save(Path(td)/(n+'.json'),doc);d=sha(doc);v,rc=prior.command(None,n,[t['core'],'run'if n=='source'else'run-ir',fp,'--expect-'+typ+'-sha',d,'--revision',rev,'--args-file',ap,'--mode','interpreted','--budget',local.BUDGET,'--heap-objects',65536,'--trace-limit',a.trace_limit])
   if rc or not v or not v.get('ok'):return {'status':'UNKNOWN','final_status':'UNKNOWN','reason':'actual bounded normal return unavailable'}
   local.result_match(v,p,running=True);need(v['input_raw_sha256']==d and v['trace']['program'].get('source_sha256'if n=='source'else'checked_ir_sha256')==d and v['returns']==p['proof']['root_return']and v['type_params']==[]and v['exits']==['value']and (v['source_sha256']==d and v['resolved_graph_sha256']==p['check']['resolved_graph_sha256']if n=='source'else v['checked_ir_raw_sha256']==d),'E_PIN','actual source/checked IR exact transport')
   xs.append(v)
 x,y=xs;need(prior.outcome(x)==prior.outcome(y)and x['managed_gc']==y['managed_gc']and canon(x['value'])==canon(y['value'])and local.proof.data_value(x['value'],p['proof']['root_return'])and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual source/independent IR typed result or trace differs')
 z={'status':'UNKNOWN','final_status':'MATCH'if canon(x['value'])==canon(c['expected'])else'CONFLICT','actual_complete_typed_result':x['value'],'actual_steps':x['steps'],'actual_source_ir_agreement':True,'actual_revision':rev,'checked_ir_sha256':h,'trace_total_events':x['trace']['total_events'],'trace_retained_events':len(x['trace']['events']),'actual_source_trace_sha256':sha(x['trace']),'actual_ir_trace_sha256':sha(y['trace']),'actual_flow':None,'owner_node_execution_witness':{'status':'UNKNOWN','activations':[]}}
 try:
  l=old.lifecycle(t,x,a.trace_limit,rev,h,root);l2=old.lifecycle(t,y,a.trace_limit,rev,h,root)
  if l is None or l2 is None:z['reason']='retained actual lifecycle incomplete'
  else:
   q=old.flow_projection(t,x,l);w=normal_owner_witness(t,x,l,change,before);need(w==normal_owner_witness(t,y,l2,change,before),'E_EVIDENCE','actual source/IR derived node execution witness differs')
   z.update(status='OBSERVED_COMPLETE',actual_flow=q,owner_node_execution_witness=w)
 except Error as e:
  if e.code!='E_SCOPE':raise
  z['reason']=str(e)
 save(out/'actual.json',z);return z
def route(q):
 # Canonical within-run activation numbering and executed order, not raw
 # identities or clocks shared across runs. Preserve stable actual call,
 # chosen target, ordered argument/port and actual branch outcome/context.
 ev=q['actual_lifecycle_events'];calls=q['actual_calls_in_observed_order'];ord={};rows=[]
 for e in ev:
  k=e['kind'];ctx=e['context']
  if k=='activation':
   ord[ctx]=len(ord);c=calls[e['call_index']]if 'call_index'in e else None;r={'kind':k,'context':ord[ctx],'definition':e['definition'],'parent':ord[e['parent_context']]if e['parent_context']is not None else None}
   if c:r['call']={'kind':c['call_kind'],'node_id':c['node_id'],'actual_callee':c['actual_callee'],'ordered_ports':[{k:v for k,v in p.items()if k!='activation_input'}for p in c['ordered_supplied_edges']]}
   rows.append(r)
  elif k=='return':rows.append({'kind':k,'context':ord[ctx],'definition':e['definition'],'exit':e['exit']})
  elif k=='branch':rows.append({'kind':k,'context':ord[ctx],'definition':e['definition'],'node_id':e['node_id'],'condition':e['actual_condition']})
  else:need(False,'E_SCOPE','unsupported normalized observed route')
 return rows
def diagram(c,change):
 lines=['digraph rev {','graph [rankdir=TB, bgcolor="white", pad=.18,nodesep=.25,ranksep=.35];','node [fontname="Noto Sans CJK SC",shape=box,style="rounded,filled",fontsize=11,color="#64748b"];','edge [fontname="Noto Sans CJK SC",fontsize=9];']
 def n(k,l,col='#f8fafc'):lines.append(k+graph.attr(label=l,fillcolor=col)+';')
 def e(u,v,l='',style='dotted'):lines.append(u+' -> '+v+graph.attr(label=l,style=style,color='#64748b')+';')
 def brief(v):z=json.dumps(v,ensure_ascii=False,sort_keys=True);return '\n'.join(textwrap.wrap(z[:220]+('…（完整见 JSON）'if len(z)>220 else''),width=50,break_long_words=False,break_on_hyphens=False))
 def label(st):return {'DERIVED_EXECUTED_ON_NORMAL_ACTIVATION':'已证实直线执行','NOT_OBSERVED_NO_OWNER_ACTIVATION':'未发生该函数激活','UNKNOWN':'未知'}.get(st,'未知')
 n('case','原独立批准 '+c['case_id']+'\n'+brief(c['independent_expected']),'#dbeafe')
 n('change','同一稳定节点 '+change['preserved_parent_node_id']+'\n'+brief(change['old_value'])+' → '+brief(change['new_value'])+'\n新子节点 '+', '.join(z['node_id']for z in change['new_nodes']),'#fef3c7')
 for name,k in [('before','旧版'),('after','当前版')]:
  r=c[name];w=r.get('owner_node_execution_witness',{});col='#dcfce7'if r['final_status']=='MATCH'else'#e5e7eb'
  n(name,k+' 独立完整结果 '+r['final_status']+'\n'+brief(r.get('actual_complete_typed_result'))+'\n实际步数 '+str(r.get('actual_steps','UNKNOWN'))+'\n'+label(w.get('status','UNKNOWN'))+' '+str(len(w.get('activations',[])))+' 次',col);e('case',name,'完整结果比较，非控制边');e('change',name,'checked 局部结构核对，非因果')
 n('same','实际路径稳定身份对照 '+c['actual_route_status']+'\n条件预测总步数差 '+str(c['conditional_prediction'].get('expected_total_step_delta','UNKNOWN'))+'；实际 '+str(c.get('actual_step_delta','UNKNOWN'))+'\n新增节点结构执行证明 '+label(c['new_node_execution_status']),'#dcfce7'if c['actual_route_status']=='MATCH'else'#e5e7eb');e('before','same');e('after','same')
  # Only display sequence observed in actual verified traces. A matched
 # normalized route allows a shared view; no route identity inferred.
 def observed_invokes(x):
  f=x.get('actual_flow')
  if not f:return ['UNKNOWN']
  vs=[z for z in f['actual_calls_in_observed_order']if z['call_kind']=='invoke']
  return ['无实际动态调用']if not vs else [z['node_id']+' → '+z['actual_callee'].split('::')[-1]for z in vs[:12]]+(['另 '+str(len(vs)-12)+' 次见 JSON']if len(vs)>12 else[])
 if c['actual_route_status']=='MATCH':
  n('observed','两版稳定路径相同：实际动态调用顺序\n'+'\n'.join(observed_invokes(c['after'])),'#dcfce7');e('same','observed','真实调用摘要，非因果')
 else:
  n('observed','旧：实际动态调用\n'+'\n'.join(observed_invokes(c['before']))+'\n当前：实际动态调用\n'+'\n'.join(observed_invokes(c['after'])),'#e5e7eb');e('same','observed','实际已保留或未知')
 n('limit','未批准的目标控制路径 UNKNOWN\n闭包对象→invoke 与未读 alias 捕获实际值 UNKNOWN\n实际结构执行证明非原始指令事件，非完整程序等价。','#e5e7eb');e('observed','limit')
 lines.append('}');return ('\n'.join(lines)+'\n').encode()
def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(old.__file__)==OBSERVER and raw(render.__file__)==old.PINS['render']and raw(graph.__file__)==old.PINS['graph'],'E_ENGINE','exact previous observer and renderer')
 cfg=exact_config(a.workspace);need(cfg.get('edit_profile')==PROFILE and cfg.get('local_closed_data_engine_sha256')in (EDITOR,SIGNATURE_EDITOR,RETIREMENT_EDITOR),'E_SCOPE','exact scalar or signature-capable editor, leaf comparison only')
 need(1<=a.trace_limit<=16384,'E_RESOURCE','bounded original observer trace limit')
 r=read_json(a.request);rh=raw(a.request);need(rh==a.request_sha256 and type(r)is dict and set(r)=={'schema','original_policy_sha256','entry','case_ids'}and r['schema']==SCHEMA and type(r['case_ids'])is list and 1<=len(r['case_ids'])<=3 and len(set(r['case_ids']))==len(r['case_ids']),'E_INPUT','exact existing approved selected cases only')
 out=a.output;need(not out.exists(),'E_OUTPUT','new private evidence directory');out.mkdir();disk_guard(out);pin=read_json(a.pin);bp=read_json(a.before_pin)
 need(type(bp)is dict and type(pin)is dict and bp.get('store_id')==pin.get('store_id')==cfg['store_id']and type(bp.get('revision'))is int and type(pin.get('revision'))is int and bp['revision']+1==pin['revision'],'E_PIN','explicit same Store consecutive historical and current pin only')
 ws=Workspace(cfg,write=False)
 try:
  import standard_local_closed_editor as editor
  need(raw(editor.__file__)==EDITOR and raw(editor.original.__file__)==old.PINS['local'] and raw(editor.original.proof.__file__)==old.PINS['proof']and raw(editor.original.ci.__file__)==old.PINS['ci'],'E_ENGINE','exact existing closed editor/prior proof components')
  scope=resolve_editor(cfg,editor)
  before=ws.read(bp,historical=True);after=ws.read(pin);g0=before['gate'];g1=after['gate'];need(g0['spec_sha']==g1['spec_sha']==r['original_policy_sha256']==ws.impl.policy.hash and before['relation_report']['library_lock_provenance']==after['relation_report']['library_lock_provenance'],'E_PIN','exact unchanged original independent policy/lock')
  p0,t0=actual_prepare(ws,before,editor,scope);p1,t1=actual_prepare(ws,after,editor,scope);change=derive_change(before,after,p0,p1,editor);need(p0['proof']['root']==r['entry']==p1['proof']['root'],'E_SCOPE','exact original accepted root')
  pcs={c['id']:c for c in ws.impl.policy.doc['cases']};need(len(pcs)==len(g0['cases'])==len(g1['cases'])and all(i in pcs and pcs[i]['entry']==r['entry']for i in r['case_ids']),'E_SCOPE','original approved cases only')
  frozen={'historical_program':bp,'current_program':pin,'request_sha256':rh,'original_policy_sha256':g0['spec_sha'],'selected':[{'case_id':i,'input_sha256':sha(pcs[i]['args']),'expected_result_sha256':sha(pcs[i]['expected'])}for i in r['case_ids']],'checked_structural_change':change,'prediction':'if route unchanged, add two checked instructions per actual normal owner activation; historical actual counts will condition prospective current prediction, no claim full input equivalence'}
  pp=save(out/'independent_expectations_and_conditional_prediction_before_execution.json',frozen);ph=raw(pp);results=[]
  for j,i in enumerate(r['case_ids']):
   disk_guard(out);need(raw(pp)==ph,'E_PIN','frozen original expectation or prediction changed');d=out/f'case-{j}';d.mkdir();c=pcs[i]
   a0=observe(p0,t0,c,d/'before',a,change,True,editor.original);w0=a0.get('owner_node_execution_witness',{});prediction={'status':'UNKNOWN','scope':'conditional current prediction from exact checked local replacement and independently observed historical normal owner activations; same semantic actual route must be independently verified'}
   if a0.get('status')=='OBSERVED_COMPLETE'and w0['status'] in ('DERIVED_EXECUTED_ON_NORMAL_ACTIVATION','NOT_OBSERVED_NO_OWNER_ACTIVATION'):
    prediction.update(status='PREDICTED_IF_ROUTE_UNCHANGED',historical_route_sha256=sha(route(a0['actual_flow'])),historical_normal_owner_activations=len(w0['activations']),expected_total_step_delta=2*len(w0['activations']))
   fp=save(d/'conditional_prediction_before_current_execution.json',prediction);fh=raw(fp)
   a1=observe(p1,t1,c,d/'after',a,change,False,editor.original);need(raw(fp)==fh,'E_PIN','conditional prediction changed before current actual');w1=a1.get('owner_node_execution_witness',{});rt='UNKNOWN'
   if a0.get('status')==a1.get('status')=='OBSERVED_COMPLETE':rt='MATCH'if route(a0['actual_flow'])==route(a1['actual_flow'])else'CONFLICT'
   delta=a1.get('actual_steps',0)-a0.get('actual_steps',0)if 'actual_steps'in a0 and 'actual_steps'in a1 else None
   verified=rt=='MATCH'and prediction['status']=='PREDICTED_IF_ROUTE_UNCHANGED'and delta==prediction['expected_total_step_delta']and w0.get('status')==w1.get('status')and len(w0.get('activations',[]))==len(w1.get('activations',[]))
   z={'case_id':i,'input_sha256':sha(c['args']),'independent_expected':c['expected'],'before':a0,'after':a1,'actual_route_status':rt,'conditional_prediction':prediction,'actual_step_delta':delta,'conditional_step_prediction_status':'MATCH'if verified else'UNKNOWN','new_node_execution_status':w1.get('status','UNKNOWN')if verified else'UNKNOWN','expected_control_path':'UNKNOWN_NOT_INDEPENDENTLY_APPROVED'}
   dot=diagram(z,change);svg=render.safe_svg(dot);(d/'comparison.dot').write_bytes(dot);(d/'comparison.svg').write_bytes(svg);z['diagram']={'dot_sha256':raw(d/'comparison.dot'),'svg_sha256':raw(d/'comparison.svg')};save(d/'comparison.json',z);results.append(z)
  need(ws.read(pin)==after and ws.read(bp,historical=True)==before and raw(pp)==ph and raw(a.request)==rh,'E_STALE','original current/historical authority, approved request or prediction changed')
  result={'ok':True,'schema':'bind.standard-local-closed-revision-flow-report-v1','historical_program':bp,'current_program':pin,'original_policy_sha256':g0['spec_sha'],'original_gate_receipt_cases_each':len(g0['cases']),'whole_gates_reexecuted':False,'checked_structural_change':change,'cases':results,'unselected_not_revalidated':[i for i in pcs if i not in r['case_ids']],'status':'VERIFIED_SELECTED_ACTUAL_REVISION_FLOW'if all(z['before']['final_status']==z['after']['final_status']=='MATCH'and z['conditional_step_prediction_status']=='MATCH'for z in results)else'UNKNOWN_OR_CONFLICT','approval_granted':False,'publication':'NOT_PUBLISHED','scope':'selected already accepted original independent full results and actual stable observed flow only; narrow structural new-node normal activation proof, no raw per-instruction trace, unknown capture alias/object or desired path, no global equivalence'}
  save(out/'standard-local-closed-revision-flow.json',result);return result,0
 finally:ws.close()
