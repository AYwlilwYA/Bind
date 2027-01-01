"""Finite same-block two-call order correction from an independently approved process goal."""
import copy,tempfile
from pathlib import Path
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw,save,prior
import standard_multi_data_workflow_goal_alignment as align
import standard_ordinary_goal_scope as scope
SCHEMA='bind.standard-graph-order-goal-repair-v1'
ALIGN='bb3b496403cfb8e4228607bf1b88306046b251a1a4eb149429ffbff10e6b4732'
def register(subs):
 p=subs.add_parser('standard-graph-order-goal-repair',help='bounded independently approved adjacent mandatory direct call order repair; no commit')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--max-candidates',type=int,default=2)
def transport(eng,src,root,rev,expected,path):
 path.mkdir();b=eng.lower(src);tr=eng.call(b,rev,'translate');ir=tr['ir'];h=sha(ir);need(h==tr['checked_ir_sha256']==expected and not ir['imports']and not ir.get('atomic_regions')and not ir.get('constraints')and all(not f['effect_mask']and not f['may_pause']and not f['requires_atomic']for f in ir['functions']),'E_SCOPE','exact checked synchronous pure graph')
 sp=save(path/'source.json',b);ip=save(path/'checked-ir.json',ir);ck,rc=prior.command(None,'check-ir',[eng.core,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev]);need(rc==0 and ck.get('ok')and ck['entry']==root and ck['revision']==rev and ck['checked_ir_sha256']==ck['checked_ir_raw_sha256']==h,'E_PIN','actual independent checked current/candidate')
 f=ir['functions'][ir['entry']];need(f['id']==root and f['exits']==['value']and not f['type_params']and align.md.typed.check_type(f['returns']),'E_SCOPE','closed actual result')
 return {'core':eng.core,'root':root,'rev':rev,'h':h,'s':sha(b),'sp':sp,'ip':ip,'ir':ir,'type':f['returns']}
def observe_scalar(t,ctx,c,doc,gcase,out,trace_limit):
 # Schema1 emits a different exact encoding string than schema5. Do not
 # relax the inherited typed observer's pins. Only scalar schema1 here.
 need(t['ir']['schema']==1 and t['type']=='i64'and all(not f['type_params'] for f in t['ir']['functions']),'E_SCOPE','exact monomorphic scalar schema1 observation')
 out.mkdir();args=save(out/'args.json',c['args']);xs=[]
 for name,file,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  v,rc=prior.command(None,name,[t['core'],'run'if name=='source'else'run-ir',file,key,d,'--args-file',args,'--revision',t['rev'],'--budget',1000000,'--trace-limit',trace_limit])
  if rc or not v or not v.get('ok')or v.get('status')!='returned':return {'case_id':c['id'],'status':'UNKNOWN','reason':'actual source/IR normal return unavailable'}
  need(v['entry']==t['root']and v['revision']==t['rev']and v['checked_ir_sha256']==t['h']and v['input_raw_sha256']==raw(file)and v['trace']['program'].get('source_sha256'if name=='source'else'checked_ir_sha256')==d and v['returns']=='i64'and v['type_params']==[]and v['exits']==['value']and v['value_encoding']=='typed_inspection_v1 (fixed integer explicit bits; heap refs are inspection only)','E_PIN','exact scalar schema1 actual checked outcome')
  xs.append(v)
 x,y=xs;need(prior.outcome(x)==prior.outcome(y)and type(x['value'])is int and x['value']==y['value']and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual source/IR scalar and trace differ')
 r={'case_id':c['id'],'status':'UNKNOWN','actual_source_ir_agreement':True,'actual_full_independent_result':'MATCH'if canon(x['value'])==canon(c['expected'])else'CONFLICT','actual_result_sha256':sha(x['value']),'actual_complete_typed_result':x['value'],'actual_source_trace_sha256':sha(x['trace']),'actual_ir_trace_sha256':sha(y['trace']),'checked_ir_sha256':t['h'],'trace_total_events':x['trace']['total_events'],'trace_retained_events':len(x['trace']['events'])}
 import standard_local_closed_observed_flow as life1
 from standard_direct_large import defs_raw
 # Reuse exact historical schema1 complete lifecycle checker; dynamic call
 # is not admitted by this ordinary adapter.
 need(raw(life1.__file__)=='3c21055120f8749bf2bade4b6f7c0e44fdaaa31c617b2c4c304451486b86d0d1','E_ENGINE','exact independent schema1 lifecycle')
 fns={f['id']:f for f in t['ir']['functions']};need(all(ins['op']!='invoke' for f in fns.values()for ins in f['code']),'E_SCOPE','ordinary direct calls only')
 lc=life1.lifecycle({'fns':fns},y,trace_limit,t['rev'],t['h'],t['root'])
 if lc is None:r['reason']='incomplete actual event stream'
 else:
  acts,rets=lc;reg=ctx['relation_report']['identity_registry'];defs=defs_raw(ctx['source']);ix=align.pref.anchors(ctx);events=[]
  for e in acts.values():
   if e['parent_context'] is None:continue
   cs=e['callsite'];node=ix.get((cs['definition'],cs['path'],'expr'));need(node is not None,'E_EVIDENCE','exact stable call site')
   decl=life1.at(defs[cs['definition']],reg['live'][node]['path']);ins=fns[cs['definition']]['code'][cs['pc']];callee=e['definition']
   need(decl['op']=='call'and decl['target']==callee and len(decl['args'])==len(ins['edges']) and all(defs[callee]['ports'][v['port_id']]['abi_name']==fns[callee]['ports'][ins['edges'][j]]['id']for j,v in enumerate(decl['args'])),'E_EVIDENCE','exact checked ordered stable call/PortID')
   events.append({'seq':e['seq'],'call_node_id':node,'caller':cs['definition'],'checked_call_pc':cs['pc'],'return_seq':rets[e['context']]['seq']})
  flow={'actual_lifecycle_events':events,'complete_actual_lifecycle_verified':True,'scope':'selected direct calls, all original schema1 lifecycle events independently validated; not data causality'}
  r.update(align.compare(doc,gcase,x,flow,t['ir'],ctx));r['actual_flow_sha256']=raw(save(out/'actual-flow.json',flow))
 save(out/'goal-alignment.json',r);return r
def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(align.__file__)==ALIGN and raw(scope.__file__)=='7bd3fd6a95f71eeef5f737cf5a98b46693ccbe29b32962a9e2d245c07f2bac97' and all(raw(m.__file__)==align.PINS[k]for k,m in [('md',align.md),('pref',align.pref),('goal',align.goal),('alignment',align.alignment)]),'E_ENGINE','exact existing process observer and authority scope')
 req=read_json(a.request);rh=raw(a.request);need(rh==a.request_sha256 and type(req)is dict and set(req)=={'schema','original_policy_sha256','goal_refs','case_ids','candidate_family'}and req['schema']==SCHEMA and req['candidate_family']=='retain-or-swap-unique-adjacent-required-bind-calls-v1','E_INPUT','explicit finite family')
 need(type(req['goal_refs'])is list and len(req['goal_refs'])<=3 and type(req['case_ids'])is list and all(type(i)is str for i in req['case_ids'])and 1<=len(req['case_ids'])<=4 and len(set(req['case_ids']))==len(req['case_ids'])and 1<=a.trace_limit<=16384 and 0<=a.max_candidates<=2,'E_RESOURCE','bounded cases/candidates/trace')
 need(not a.output.exists(),'E_OUTPUT','new private evidence');a.output.mkdir()
 result={'ok':True,'schema':SCHEMA,'status':'UNKNOWN','reason':None,'proposal':None,'approval_granted':False,'publication':'NOT_PUBLISHED','whole_original_gate_reexecuted':False,'candidates':[]}
 def stop(r):
  result['reason']=r;save(a.output/'repair.json',result);return result,0
 if a.max_candidates<2:return stop('incomplete finite family budget')
 cfg=exact_config(a.workspace);pin=read_json(a.pin);ws=Workspace(cfg,write=False)
 try:
  import standard_graph_move as move,standard_statement_project as statement,standard_direct_large as data
  from flat_profile import approval,Error as FlatError
  import standard_multi_data_project as mddata
  align.md.data=mddata
  s=ws.read(pin);scope.verify(ws,s);need(cfg.get('edit_profile')==scope.GRAPH,'E_SCOPE','exact graph move authority only')
  g=s['gate'];eng=ws.impl.engine;need(g['spec_sha']==req['original_policy_sha256'],'E_PIN','original policy exact')
  pcs={x['id']:x for x in ws.impl.policy.doc['cases']};ids=req['case_ids'];need(all(i in pcs for i in ids),'E_SCOPE','original approved case only');root=pcs[ids[0]]['entry'];need(all(pcs[i]['entry']==root for i in ids),'E_SCOPE','one approved root')
  gv=align.goal_views(req['goal_refs'],cli);matched={}
  for i in ids:
   m=[(v,x)for v in gv if v['doc']['root_def_id']==root for x in v['doc']['cases']if x['input_sha256']==sha(pcs[i]['args'])]
   if len(m)!=1:return stop('missing or ambiguous independent exact goal')
   matched[i]=m[0]
  docs=[v['doc']for v,c in matched.values()];need(all(d==docs[0]for d in docs),'E_SCOPE','same exact independent goal object')
  selectors=[align.goal.selector(ch)for ch in docs[0]['channels']];selectors=[x for x in selectors if x and x['kind']=='activation_input'and x['value_path']==[]]
  if len(selectors)!=1:return stop('requires unique full observed callee input channel')
  sel=selectors[0];src=s['source'];reg=s['relation_report']['identity_registry'];defs=data.defs_raw(src);fn=defs[root];eligible=[]
  for bid,loc in reg['live'].items():
   if loc['definition_id']!=root or loc['kind']!='block':continue
   _,_,body,rows=statement.block(s,bid)
   for j,(x,y)in enumerate(zip(body,body[1:])):
    if not all(z.get('op')=='bind'and z.get('value',{}).get('op')=='call'and z['value'].get('target')==sel['def_id'] and len(z['value']['args'])==1 and z['value']['args'][0]['port_id']==sel['port_id'] and z['value']['args'][0]['value'].get('op')=='ref' and z['value']['args'][0]['value'].get('id') in fn['ports']for z in (x,y)):continue
    if x['target']==y['target']or x['value']['args'][0]['value']==y['value']['args'][0]['value']:continue
    # Require actual further references to both results. Lexical planner independently checks the exact use/def mapping after relocation.
    def refs(v):
     if type(v)is dict:
      if v.get('op')=='ref':yield v['id']
      for z in v.values():yield from refs(z)
     if type(v)is list:
      for z in v:yield from refs(z)
    if {x['target'],y['target']}<=set(refs(body[j+2:])):eligible.append((bid,loc,body,rows,j))
  if len(eligible)!=1:return stop('no uniquely eligible mandatory adjacent direct call pair')
  bid,loc,body,rows,j=eligible[0];r1,r2=rows[j]['statement_id'],rows[j+1]['statement_id'];ids_call=[]
  for k in (j,j+1):
   m=[n for n,p in reg['live'].items()if p['definition_id']==root and p['kind']=='expr'and p['path']==loc['path']+[k,'value']]
   need(len(m)==1,'E_SCOPE','exact distinct stable call identities');ids_call+=m
  rq={'op':'standard_statement_move_v1','source_block_id':bid,'source_block_sha':sha(body),'first_statement_id':r2,'last_statement_id':r2,'destination_block_id':bid,'destination_block_sha':sha(body),'previous_statement_id':rows[j-1]['statement_id']if j else None,'next_statement_id':r1}
  b,p,pv=ws.impl.profile.plan(s,rq);approval.require_approved(p['impact']);nr=pv['identity_registry'];ctx={'source':b,'relation_report':{'identity_registry':nr}}
  need(set(reg['live'])==set(nr['live']) and reg['retired']==nr['retired'] and pv['status']=='checked_candidate_execution_pending'and pv['candidate_source_sha256']==sha(b),'E_SCOPE','original planner preserved all stable identities and checked candidate')
  exp=copy.deepcopy(src);q=align.md.life.at(data.defs_raw(exp)[root],loc['path']);q[j],q[j+1]=q[j+1],q[j];need(b==exp,'E_DIFF','only original two whole statements swapped')
  for z in ids_call:
   a0=align.md.life.at(defs[root],reg['live'][z]['path']);a1=align.md.life.at(data.defs_raw(b)[root],nr['live'][z]['path']);need(a0==a1,'E_DIFF','exact stable call and ordered PortID edges preserved')
  plan={'program':pin,'request_sha256':rh,'original_policy_sha256':g['spec_sha'],'goal_sha256':sha(docs[0]),'goal_pins':[v['goal_pin']for v in gv],'candidate_family':req['candidate_family'],'calls':ids_call,'statements':[r1,r2],'swap_request':rq,'prepared_candidate_source_sha256':sha(b),'original_preview_sha256':sha(pv),'checked_ir':[g['checked']['checked_ir_sha256'],p['check']['checked_ir_sha256']]}
  ph=raw(save(a.output/'frozen-before-runtime.json',plan));result['frozen_plan_sha256']=ph
  for n,(source,context,rev,ih)in enumerate([(src,s,s['revision'],plan['checked_ir'][0]),(b,ctx,p['revision'],plan['checked_ir'][1])]):
   arr=[]
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    t=transport(eng,source,root,rev,ih,Path(td)/'checked')
    for i in ids:
     need(raw(a.output/'frozen-before-runtime.json')==ph,'E_PIN','frozen candidates changed');v,c=matched[i];rr=observe_scalar(t,context,pcs[i],v['doc'],c,a.output/f'candidate-{n}-{i}',a.trace_limit)
     if rr.get('actual_source_ir_agreement')and rr.get('channels'):
      rows2=[x for x in rr['channels']if x.get('binding',{}).get('kind')=='activation_input'];need(len(rows2)==1,'E_EVIDENCE','one actual bound callee channel');acts=rows2[0]['actual_occurrences']
      if len(acts)!=2 or [x.get('call_node_id')for x in acts]!=(ids_call if n==0 else ids_call[::-1]) or any(x.get('caller')!=root for x in acts):rr['status']='UNKNOWN'
      rr['exact_call_sequence']=[x.get('call_node_id')for x in acts];rr['observed_bound_inputs']=[x.get('value')for x in acts];rr['value_order_discriminating']=len(acts)==2 and canon(acts[0].get('value'))!=canon(acts[1].get('value'))
     arr.append(rr)
   result['candidates'].append({'candidate':n,'cases':arr})
  x,y=[z['cases']for z in result['candidates']]
  complete=all(z.get('actual_source_ir_agreement')and z.get('actual_full_independent_result')=='MATCH'and z['status']in ('MATCH','CONFLICT')for z in x+y)
  if complete and any(z['status']=='CONFLICT'for z in x)and all(z['status']=='MATCH'for z in y)and all(z['actual_result_sha256']==w['actual_result_sha256']for z,w in zip(x,y)):
   need(ws.read(pin)==s and align.goal_views(req['goal_refs'],cli)==gv and raw(a.request)==rh and raw(a.output/'frozen-before-runtime.json')==ph,'E_STALE','original authority or independent goal changed before Gate')
   try:
    gt=eng.verify(b,p);need(gt['status']=='tested'and gt['program_sha']==sha(b)and gt['spec_sha']==g['spec_sha']and gt['pins']==eng.pins and [z['id']for z in gt['cases']]==list(pcs)and all(z['actual_sha256']==z['expected_sha256']==sha(pcs[z['id']]['expected'])for z in gt['cases']),'E_EVIDENCE','actual entire original Gate')
    result.update(status='UNIQUE_VERIFIED_FINITE_ORDER_CORRECTION',whole_original_gate_reexecuted=True,gate={'case_count':len(gt['cases']),'sha256':raw(save(a.output/'full-original-gate.json',gt))},proposal={'base_program':pin,'request':rq,'candidate_source_sha256':sha(b),'scope':'normal fresh preview, approval/Gate/CAS required; no automatic commit'})
   except FlatError as ex:
    if ex.code!='E_VALIDATOR':raise
    result['reason']='original Gate refused candidate'
  else:result['reason']='selected independent target cannot distinguish unique order, or trace/proof incomplete'
  need(ws.read(pin)==s and align.goal_views(req['goal_refs'],cli)==gv and raw(a.request)==rh,'E_STALE','original program or approved process goal changed')
  save(a.output/'repair.json',result);return result,0
 finally:ws.close()
