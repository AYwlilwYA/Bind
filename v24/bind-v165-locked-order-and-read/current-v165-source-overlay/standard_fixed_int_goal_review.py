"""Exact ordinary current GraphMove + existing approved GoalStore, fresh fixed-integer actual observation.
No arbitrary trace importer, new approval, source mutation, or general Any claim.
"""
from pathlib import Path
import tempfile,copy
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw,save,prior
import standard_ordinary_goal_scope as scope
import standard_multi_data_workflow_goal_alignment as goal
import fixed_int_trace_witness as fixed
SCHEMA='bind.standard-fixed-int-goal-review-v1'
PINS={'scope':'7bd3fd6a95f71eeef5f737cf5a98b46693ccbe29b32962a9e2d245c07f2bac97','goal':'95055d2143919bd7486995755975e849ff50bba42b8f137e45edb0ede37d8a21','fixed':'803c4ff6b069bce3cafafea65d1d50f8d65b46dc669f0c8ffbff9de3f62ab44c'}
def register(subs):
 p=subs.add_parser('standard-fixed-int-goal-review',help='exact ordinary current independently approved fixed integer activation/return/order review; no commit')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384)
def prepare(ws,src,rev,expected,path):
 path.mkdir();eng=ws.impl.engine;b=eng.lower(src);tr=eng.call(b,rev,'translate');ir=tr['ir'];ih=sha(ir)
 need(ih==tr['checked_ir_sha256']==expected and not ir['imports']and not ir.get('constraints')and not ir.get('atomic_regions')and all(not f['effect_mask']and not f['may_pause']and not f['requires_atomic']and not f['type_params'] for f in ir['functions']),'E_SCOPE','monomorphic ordinary pure actual checked graph')
 need(all(i['op']not in ('invoke','spawn','emit','wait','join','foreign_call')for f in ir['functions']for i in f['code']),'E_SCOPE','no unsupported dynamic/effectful invocation')
 sp=save(path/'source.json',b);ip=save(path/'checked-ir.json',ir);f=ir['functions'][ir['entry']];root=f['id'];need(fixed.signed_width(f['returns']) is not None and f['exits']==['value'],'E_SCOPE','closed signed32/64 original root only')
 ck,rc=prior.command(None,'check-ir',[eng.core,'check-ir',ip,'--expect-ir-sha',ih,'--revision',rev]);need(rc==0 and ck and ck.get('ok')and ck['entry']==root and ck['revision']==rev and ck['checked_ir_sha256']==ck['checked_ir_raw_sha256']==ih,'E_PIN','actual exact independent checked IR')
 return {'core':eng.core,'root':root,'rev':rev,'h':ih,'s':sha(b),'sp':sp,'ip':ip,'ir':ir,'type':f['returns'],'independent_check_sha256':sha(ck)}
def observe(t,snap,c,doc,gcase,out,limit):
 from standard_direct_large import defs_raw
 out.mkdir();args=save(out/'args.json',c['args']);xs=[]
 for n,p,k,h in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  x,rc=prior.command(None,n,[t['core'],'run'if n=='source'else'run-ir',p,k,h,'--args-file',args,'--revision',t['rev'],'--budget',1000000,'--trace-limit',limit])
  if rc or not x or not x.get('ok')or x.get('status')!='returned':return {'case_id':c['id'],'status':'UNKNOWN','reason':'actual source/IR normal return unavailable'}
  need(x['entry']==t['root']and x['revision']==t['rev']and x['checked_ir_sha256']==t['h']and x['input_raw_sha256']==raw(p)and x['trace']['program'].get('source_sha256'if n=='source'else'checked_ir_sha256')==h and x['returns']==t['type']and x['exits']==['value'],'E_PIN','fresh independent actual root/source/IR')
  xs.append(x)
 x,y=xs;need(prior.outcome(x)==prior.outcome(y)and canon(x['value'])==canon(y['value'])and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual paired execution differs')
 r={'case_id':c['id'],'status':'UNKNOWN','full_independent_result':'MATCH'if canon(c['expected'])==canon(x['value'])else'CONFLICT','actual_result':x['value'],'actual_source_ir_agreement':True,'source_trace_sha256':sha(x['trace']),'ir_trace_sha256':sha(y['trace']),'trace_total':x['trace']['total_events'],'trace_retained':len(x['trace']['events']),'checked_ir_sha256':t['h'],'goal_sha256':sha(doc),'actual_type_scope':'signed32/64 exact retained projections'}
 fns={f['id']:f for f in t['ir']['functions']};lc=fixed.lifecycle.lifecycle({'fns':fns},y,limit,t['rev'],t['h'],t['root'])
 if lc is None:r['reason']='incomplete actual lifecycle';save(out/'review.json',r);return r
 acts,rets=lc;defs=defs_raw(snap['source']);reg=snap['relation_report']['identity_registry']['live'];ix={(q['definition_id'],prior.path_text(q['definition_id'],q['path']),q['kind']):n for n,q in reg.items()};need(len(ix)==len(reg),'E_EVIDENCE','unique stable source path registry')
 def anchor(e):
  cs=e.get('callsite')
  if cs is None:need(e['definition']==t['root']and e['parent_context']is None,'E_EVIDENCE','exact root activation');return {}
  cid=ix.get((cs['definition'],cs['path'],'expr'));need(cid is not None,'E_EVIDENCE','exact actual stable call')
  src=fixed.at(defs[cs['definition']],reg[cid]['path']);ins=fns[cs['definition']]['code'][cs['pc']];d=e['definition'];need(src['op']=='call'and src['target']==d and ins['op']=='call' and len(src['args'])==len(ins['edges']),'E_EVIDENCE','exact canonical/checked actual callee')
  edges=[]
  for j,(ar,edge)in enumerate(zip(src['args'],ins['edges'])):
   port=defs[d]['ports'][ar['port_id']];need(fns[d]['ports'][edge]['id']==port['abi_name'],'E_EVIDENCE','exact ordered stable PortID')
   aid=ix.get((cs['definition'],prior.path_text(cs['definition'],reg[cid]['path']+['args',j,'value']),'expr'));need(aid is not None,'E_EVIDENCE','exact stable argument node')
   edges.append({'port_id':ar['port_id'],'argument_node_id':aid,'evaluation_index':j})
  return {'caller':cs['definition'],'call_node_id':cid,'checked_pc':cs['pc'],'ordered_port_edges':edges}
 channels=[];mapping={}
 for ch in doc['channels']:
  want=gcase['observations'][ch['id']];sel=goal.goal.selector(ch);actual=[];unknown=False
  if sel is None:
   if ch['path']!=['result']or ch['cardinality']!='one':channels.append({'channel':ch['id'],'status':'UNKNOWN','reason':'unsupported independent result selector'});continue
   # The closed root result is already an exact normal returned value.
   actual=[{'seq':rets[x['trace']['events'][0]['context']]['seq'],'value':x['value'],'kind':'root_result','definition':t['root']}]
  else:
   d=sel['def_id'];f=fns.get(d);fn=defs.get(d)
   if not f or not fn or sel['value_path']!=[]or ch['cardinality']!='sequence' or sel['kind']not in ('activation_input','return_value'):channels.append({'channel':ch['id'],'status':'UNKNOWN','reason':'unsupported exact fixed runtime selector'});continue
   typ=None
   if sel['kind']=='activation_input':
    port=fn['ports'].get(sel['port_id']);ps=[p for p in f['ports']if port and p['id']==port['abi_name']]
    if len(ps)==1 and fixed.signed_width(ps[0]['type']) is not None and fixed.signed_width(ps[0]['type'])==fixed.signed_width(port['type']):typ=ps[0]['type']
   elif f['exits']==['value'] and sel['exit']=='value' and fixed.signed_width(fn['returns'])==fixed.signed_width(f['returns']):typ=f['returns']
   if fixed.signed_width(typ) is None:channels.append({'channel':ch['id'],'status':'UNKNOWN','reason':'no exact declared/checked signed width'});continue
   w=fixed.signed_width(typ);need(all(type(q['value'])is int and -(1<<(w-1))<=q['value']<(1<<(w-1))for q in want),'E_SCOPE','independent expected scalar outside checked signed type')
   for e in sorted((e for e in acts.values()if e['definition']==d),key=lambda e:e['seq']if sel['kind']=='activation_input'else rets[e['context']]['seq']):
    q={'definition':d,'context':e['context'],'parent_context':e['parent_context'],**anchor(e)}
    if sel['kind']=='activation_input':
     z=fixed.decode(e['inputs'].get(port['abi_name']),typ);q.update(seq=e['seq'],kind='activation_input',stable_port_id=sel['port_id'])
    else:
     z0=rets[e['context']];z=fixed.decode(z0.get('value'),typ);rid=ix.get((d,z0['path'],'stmt'));need(rid is not None,'E_EVIDENCE','exact actual checked return NodeID');q.update(seq=z0['seq'],kind='return_value',return_node_id=rid,return_pc=z0['pc'])
    if z is None:q['value_status']='UNKNOWN';unknown=True
    else:q['value']=z
    actual.append(q)
  vals=[q['value']for q in want];have=[q.get('value')for q in actual]
  status='CONFLICT'if len(vals)!=len(have)else'UNKNOWN'if unknown else'MATCH'if all(canon(a)==canon(b)for a,b in zip(vals,have))else'CONFLICT'
  if status=='MATCH':
   for q,v in zip(want,actual):mapping[q['id']]=v
  channels.append({'channel':ch['id'],'status':status,'expected':vals,'actual':actual,'closed_sequence_complete':True,'duplicate_expected_values':len({sha(q)for q in vals})!=len(vals),'independent_stable_role_identity':'UNKNOWN_EQUAL_VALUES'if len({sha(q)for q in vals})!=len(vals)else'NOT_INDEPENDENTLY_APPROVED'})
 relations=[]
 for e in gcase['edges']:
  u,v=mapping.get(e['from']),mapping.get(e['to']);relations.append({**e,'status':'UNKNOWN'if u is None or v is None else'MATCH'if u['seq']<v['seq']else'CONFLICT','actual_from_seq':u['seq']if u else None,'actual_to_seq':v['seq']if v else None,'scope':'actual observation order only, no data causation or equal-value role identity inferred'})
 statuses=[q['status']for q in channels+relations]+[r['full_independent_result']];r.update(status='CONFLICT'if 'CONFLICT'in statuses else'UNKNOWN'if 'UNKNOWN'in statuses else'MATCH',channels=channels,relations=relations,scope='closed specified callee occurrence count/value/order only; [] does not prohibit all other direct calls or primitive arithmetic; no arbitrary opcode target')
 save(out/'review.json',r);return r
def invoke(a,Workspace,exact_config,read_json,cli):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('scope',scope),('goal',goal),('fixed',fixed)])and raw(fixed.lifecycle.__file__)==fixed.LIFECYCLE,'E_ENGINE','exact existing GoalStore, actual scope, fixed projection and lifecycle')
 req=read_json(a.request);rh=raw(a.request);need(rh==a.request_sha256 and type(req)is dict and set(req)=={'schema','original_policy_sha256','goal_refs','case_ids','draft','draft_case_ids'}and req['schema']==SCHEMA,'E_INPUT','exact independent review request')
 ids=req['case_ids'];dids=req['draft_case_ids'];need(type(ids)is list and 1<=len(ids)<=8 and all(prior.valid_id(i) for i in ids)and len(set(ids))==len(ids)and type(dids)is list and all(prior.valid_id(i) for i in dids)and len(set(dids))==len(dids)and set(dids)<=set(ids)and len(ids)+len(dids)<=12 and type(req['goal_refs'])is list and len(req['goal_refs'])<=3 and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded approved cases, optional detached cases and traces')
 cfg=exact_config(a.workspace);pin=read_json(a.pin);ws=Workspace(cfg,write=False)
 try:
  from flat_profile import approval
  s=ws.read(pin);scope.verify(ws,s);g=s['gate'];need(cfg.get('edit_profile')==scope.GRAPH and g['spec_sha']==req['original_policy_sha256'],'E_SCOPE','exact current GraphMove and independent policy')
  pcs={x['id']:x for x in ws.impl.policy.doc['cases']};need(len(pcs)==len(g['cases'])and all(i in pcs for i in ids),'E_SCOPE','actual original approved case IDs only')
  views=goal.goal_views(req['goal_refs'],cli);m={}
  for i in ids:
   z=pcs[i];w=[(v,c)for v in views if v['doc']['root_def_id']==z['entry']for c in v['doc']['cases']if c['input_sha256']==sha(z['args'])]
   if len(w)==1:m[i]=w[0]
  edit=req['draft'];need((edit is None)==(not dids),'E_INPUT','explicit optional detached move and selected cases together')
  if edit is not None:
   need(type(edit)is dict and edit.get('op')=='standard_statement_move_v1' and all(i in m for i in dids),'E_SCOPE','actual original graph move only with exact independent selected target')
  need(not a.output.exists(),'E_OUTPUT','new private evidence');a.output.mkdir();goal.pref.disk(a.output)
  plan={'program':pin,'original_policy_sha256':g['spec_sha'],'request_sha256':rh,'approved_goal_pins':[v['goal_pin']for v in views],'matched':{i:sha(v['doc'])for i,(v,c)in m.items()},'selected':ids,'explicit_detached_move':edit,'scope':'existing independently approved fixed integer observations only'}
  rows=[];draft=[]
  if edit is not None:
   b,p,report=ws.impl.profile.plan(s,edit);approval.require_approved(p['impact']);owner=report['change']['definition_id'];reg=s['relation_report']['identity_registry'];nr=report['identity_registry']
   need(report['status']=='checked_candidate_execution_pending'and report['candidate_source_sha256']==sha(b)and report['approved_spec_sha256']==g['spec_sha']and set(reg['live'])==set(nr['live'])and reg['retired']==nr['retired']and all(any((goal.goal.selector(ch)or{}).get('def_id')==owner for ch in m[i][0]['doc']['channels'])for i in dids),'E_SCOPE','original stable move within explicitly observed owned definition')
   plan.update(original_preview_sha256=sha(report),candidate_source_sha256=sha(b),candidate_checked_ir_sha256=p['check']['checked_ir_sha256'])
  ph=raw(save(a.output/'frozen-before-observation.json',plan))
  for kind,src,ctx,rev,ih,selected in [('accepted',s['source'],s,s['revision'],g['checked']['checked_ir_sha256'],ids)]+([('draft',b,{'source':b,'relation_report':{'identity_registry':nr}},p['revision'],p['check']['checked_ir_sha256'],dids)]if edit is not None else []):
   if not any(i in m for i in selected):
    rows.extend({'case_id':i,'status':'UNKNOWN','actual_executed':False,'reason':'missing or ambiguous independently approved exact input goal'}for i in selected);continue
   with tempfile.TemporaryDirectory(dir=a.output)as td:
    t=prepare(ws,src,rev,ih,Path(td)/'checked');need(all(pcs[i]['entry']==t['root']for i in selected),'E_SCOPE','exact selected single root')
    for i in selected:
     goal.pref.disk(a.output);need(raw(a.output/'frozen-before-observation.json')==ph,'E_PIN','frozen target changed')
     if i not in m:r={'case_id':i,'status':'UNKNOWN','actual_executed':False,'reason':'missing or ambiguous independently approved exact input goal'}
     else:
      v,c=m[i];r=observe(t,ctx,pcs[i],v['doc'],c,a.output/(kind+'-'+i),a.trace_limit)
     (rows if kind=='accepted'else draft).append(r)
  need(ws.read(pin)==s and raw(a.request)==rh and raw(a.output/'frozen-before-observation.json')==ph and goal.goal_views(req['goal_refs'],cli)==views,'E_STALE','original authority or independent goal changed')
  out={'ok':True,'schema':SCHEMA,'program':pin,'original_policy_sha256':g['spec_sha'],'original_policy_cases':len(pcs),'whole_original_gate_reexecuted':False,'frozen_plan_sha256':ph,'accepted':rows,'detached':draft,'publication':'NOT_PUBLISHED','approval_granted':False,'scope':'actual complete fixed integer/runtime occurrence and strict observed order on selected independently approved cases, not arbitrary payload causality'}
  save(a.output/'review.json',out);return out,0
 finally:ws.close()
