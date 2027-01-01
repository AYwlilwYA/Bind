"""Independent approved finite synchronous call order and scalar input goals
on exact locked standard workspace. No data-flow inference or publication."""
from pathlib import Path
from experiments.object_view import need,sha,canon
import standard_locked_typed_goal_review as locked
from standard_goal_workflow import raw,save,read,prior
from goal_leaf_profile import selector,validate_common
PROFILE=locked.PROFILE
SCHEMA='bind.standard-locked-workflow-goal-review-v1'
PIN='02fd15bcc091e115b2888bdc410bcffa4d2cbd1a515744998b25ef801fe03213'
SCALARS=locked.SCALARS

def register(subs):
 p=subs.add_parser('standard-locked-workflow-goal-review',help='independent finite synchronous direct-call input sequence/order goals on actual locked app; diagnoses explicit draft without publication')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=4000000)

def goal_views(cli,goals,out=None):
 views={};pins={};sets={}
 for g in goals:
  need(type(g)is dict and set(g)=={'id','store','revision','approved_sha256','args'}and prior.valid_id(g['id'])and g['id']not in views and type(g['revision'])is int and g['revision']>0 and type(g['args'])is dict,'E_INPUT','exact approved goal input')
  p=Path(g['store']);need(p.is_file()and p.stat().st_size<=64*1024*1024,'E_RESOURCE','bounded GoalStore');h=raw(p)
  a,rc=prior.command(out,'goal-head-'+g['id'],[cli,'goal','view','--store',p,'--head']);b,br=prior.command(out,'goal-approved-'+g['id'],[cli,'goal','view','--store',p,'--approved','--revision',g['revision']])
  need(rc==br==0 and a and b and a.get('ok')and b.get('ok'),'E_TARGET','independent GoalStore read failed')
  v=b['value'];d=v['object'];need(v['pin']==a['value']and v['pin']['approved_sha256']==g['approved_sha256']==sha(d)and raw(p)==h,'E_STALE','exact current approved goal changed')
  validate_common(d);need(not d['edges']and 1<=len(d['channels'])<=16 and all(all(e['kind']=='observed_order'for e in c['edges'])for c in d['cases']),'E_SCOPE','finite explicitly approved observed order only, no data dependence')
  for c in d['channels']:
   s=selector(c);need(s and s['schema']=='bind.runtime-leaf-selector-v1'and s['kind']=='activation_input'and not s['value_path']and s['def_id']!=d['root_def_id']and c['role_paths']==[],'E_SCOPE','exact direct callee scalar input only')
   need(all(all(type(q['value'])in SCALARS.values()for q in row['observations'][c['id']])for row in d['cases']),'E_SCOPE','scalar expected port values only')
  views[g['id']]=d;pins[g['id']]={'goal_pin':v['pin'],'raw_goal_store_sha256':h}
  k=(str(p.resolve()),g['revision'],g['approved_sha256']);z=sets.setdefault(k,{'want':[c['input_sha256']for c in d['cases']],'have':[]});z['have'].append(sha(g['args']))
 need(all(sorted(z['want'])==sorted(z['have'])and len(set(z['have']))==len(z['have'])for z in sets.values()),'E_SCOPE','all approved cases required')
 return views,pins

def transport(ws,src,rev,lock,p,reg):
 import standard_direct_large as direct
 t=locked.previous.transport(ws,src,rev,lock,p);ir=read(t['ip'])
 need(ir['schema']==5 and all(not f['type_params']for f in ir['functions']),'E_SCOPE','exact monomorphic synchronous checked schema5 only')
 t['ir']=ir;t['defs']=direct.defs_raw(src)
 rows=[((r['definition_id'],prior.path_text(r['definition_id'],r['path'])),i)for i,r in reg['live'].items()if r['kind']=='expr'];t['locs']=dict(rows);need(len(t['locs'])==len(rows),'E_EVIDENCE','ambiguous stable expression locator')
 return t

def lifecycle(t,a,lim):
 tr=a['trace'];ev=tr['events'];rev=t['rev'];ir=t['ir'];fns={f['id']:f for f in ir['functions']};stack=[];acts={};returns={}
 need(tr['schema']=='bind.actual-flow-trace-v1'and tr['scope']=='interpreted_actual_dispatch'and tr['typed_decision_profile']=='retained_match_attempt_events_v1'and a['mode']=='interpreted'and tr['program_revision']==rev and tr['program']['entry']==t['root']and tr['program']['checked_ir_sha256']==t['h'],'E_PIN','exact fixed synchronous runtime trace identity')
 need(len(ev)<=lim and tr['total_events']-len(ev)==tr['omitted_events'] and tr['event_stream_complete']==(tr['omitted_events']==0),'E_EVIDENCE','trace omission receipt inconsistent')
 if not tr['event_stream_complete']or tr['projection_failures']or tr['program_identity_mismatches']:return None
 need([e['seq']for e in ev]==list(range(1,len(ev)+1)),'E_EVIDENCE','noncontiguous complete trace')
 root=ev[0]['context'];step=-1
 for e in ev:
  f=fns.get(e['definition']);k=e['kind'];ctx=e['context'];need(f and e['root_context']==root and e['program_revision']==rev and step<=e['step']<=a['steps'],'E_EVIDENCE','actual trace identity and step order');step=e['step']
  if k=='activation':
   need(ctx not in acts and e['input_port_count']==len(f['ports'])and set(e['inputs'])<={p['id']for p in f['ports']},'E_EVIDENCE','activation identity and inputs')
   if not stack:need(e['seq']==1 and root==ctx and e['definition']==t['root']and e['origin']=='root'and e['parent_context']is None,'E_EVIDENCE','root activation')
   else:
    q=e['callsite'];pf=fns[stack[-1]['definition']];i=pf['code'][q['pc']]
    need(e['origin']=='call_or_invoke'and e['parent_context']==stack[-1]['context']and q['definition']==pf['id']and q['kind']==i['op']=='call'and q['path']==i['path']and i['a']==f['index'],'E_EVIDENCE','exact checked direct call activation')
   stack.append(e);acts[ctx]=e
  else:
   need(stack and stack[-1]['context']==ctx and stack[-1]['definition']==f['id'],'E_EVIDENCE','actual current activation')
   i=f['code'][e['pc']];need(i['pc']==e['pc']and i['path']==e['path'],'E_EVIDENCE','actual checked event source anchor')
   if k=='return':
    need(i['op']=='end'and e['exit']in f['exits']and e['parent_context']==stack[-1]['parent_context'],'E_EVIDENCE','actual normal return')
    returns[ctx]=e;stack.pop()
   elif k=='branch':need(i['op']=='jump_false'and type(e['condition'])is bool and e['successor_pc']==(i['pc']+1 if e['condition']else i['a']),'E_EVIDENCE','actual branch checked')
   elif k=='match':need(i['op']=='match'and any(q['case']==e['case']and q['target_pc']==e['successor_pc']for q in i['arms']),'E_EVIDENCE','actual match checked')
   else:need(False,'E_SCOPE','unknown event in exact synchronous trace')
 need(not stack and set(acts)==set(returns)and step==a['steps'],'E_EVIDENCE','incomplete activation lifecycle')
 return acts,returns

def at(x,p):
 for k in p:x=x[k]
 return x

def actual_port(t,e,port):
 f=e['definition'];cs=e['callsite'];owner=cs['definition'];pth=cs['path'];cid=t['locs'].get((owner,pth))
 ds=t['defs'];fn=ds[f];ids=[i for i,v in fn['ports'].items()if v['abi_name']==port]
 if len(ids)!=1 or not cid:return None
 pid=ids[0];prefix='$/defs/'+owner+'/';need(pth.startswith(prefix),'E_EVIDENCE','exact call source path')
 # Recover path via exact registry identity; never parse display position.
 need(t['locs'].get((owner,pth))==cid,'E_EVIDENCE','exact stable call identity')
 regrow=t['reg']['live'][cid];call=at(ds[owner],regrow['path'])
 need(call['op']=='call'and call['target']==f,'E_EVIDENCE','canonical call differs')
 j=[k for k,v in enumerate(call['args'])if v['port_id']==pid];need(len(j)==1,'E_EVIDENCE','canonical exact input edge')
 p=regrow['path']+['args',j[0],'value'];nid=t['locs'].get((owner,prior.path_text(owner,p)))
 if nid is None:return None
 caller=next(x for x in t['ir']['functions']if x['id']==owner);target=next(x for x in t['ir']['functions']if x['id']==f);ins=caller['code'][cs['pc']]
 need(target['ports'][ins['edges'][j[0]]]['id']==port,'E_EVIDENCE','checked ordered edge differs')
 return {'call_node_id':cid,'argument_node_id':nid,'argument_node_sha256':sha(call['args'][j[0]]['value']),'consumer_port_id':pid,'consumer_definition':f,'caller_definition':owner,'checked_call_pc':cs['pc'],'checked_call_path':pth}

def observe(t,g,doc,p,a):
 p.mkdir();args=save(p/'args.json',g['args']);need(doc['root_def_id']==t['root']and doc['interface'] is None,'E_SCOPE','exact approved root without unsupported interface')
 cs=[c for c in doc['cases']if c['input_sha256']==sha(g['args'])];need(len(cs)==1,'E_PIN','exact approved input');case=cs[0];xs=[]
 for name,file,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  v,rc=prior.command(None,name,[t['core'],'run'if name=='source'else'run-ir',file,key,d,'--args-file',args,'--revision',t['rev'],'--budget',a.budget,'--trace-limit',a.trace_limit])
  if rc or not v or not v.get('ok')or v.get('status')!='returned':return {'goal_id':g['id'],'status':'UNKNOWN','reason':'actual normal return absent','component':name,'code':v.get('code')if v else None}
  need(v['entry']==t['root']and v['revision']==t['rev']and v['checked_ir_sha256']==t['h']and v['input_raw_sha256']==raw(file)and (v['source_sha256']==t['s']if name=='source'else v['checked_ir_raw_sha256']==t['h']),'E_PIN','actual current transport differs')
  need(v['trace']['program'].get('source_sha256'if name=='source'else'checked_ir_sha256')==d,'E_PIN','actual trace transport differs');xs.append(v)
 x,y=xs;need(prior.outcome(x)==prior.outcome(y)and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual source/IR outcomes or complete event stream differ')
 lifecycle_pair=[lifecycle(t,v,a.trace_limit)for v in xs]
 if None in lifecycle_pair:return {'goal_id':g['id'],'status':'UNKNOWN','reason':'actual complete synchronous trace absent','total_events':x['trace']['total_events'],'retained_events':len(x['trace']['events'])}
 acts,returns=lifecycle_pair[0];rows=[];mapped={}
 for ch in doc['channels']:
  s=selector(ch);f=next((f for f in t['ir']['functions']if f['id']==s['def_id']),None);ports=[q for q in f['ports']if q['id']==s['port_id']]if f else []
  want=case['observations'][ch['id']];got=[];unknown=not(len(ports)==1 and type(ports[0]['type'])is str and ports[0]['type']in SCALARS)
  if not unknown:
   ty=ports[0]['type']
   for e in acts.values():
    if e['definition']!=s['def_id']:continue
    v=e['inputs'].get(s['port_id']);loc=actual_port(t,e,s['port_id'])
    if not loc or not v or set(v)!={'kind','value'}or v['kind']!=ty or type(v['value'])is not SCALARS[ty]:unknown=True;break
    got.append({'value':v['value'],'seq':e['seq'],'context':e['context'],'parent_context':e['parent_context'],'return_seq':returns[e['context']]['seq'],**loc})
  equal=not unknown and len(want)==len(got)and all(type(w['value'])is type(z['value'])and canon(w['value'])==canon(z['value'])for w,z in zip(want,got))
  status='UNKNOWN'if unknown else'MATCH'if equal else'CONFLICT'
  if not unknown and len(want)==len(got):
   for w,z in zip(want,got):mapped[w['id']]=z
  rows.append({'channel':ch['id'],'selector':s,'expected':[w['value']for w in want],'actual':got,'status':status})
 rel=[]
 for e in case['edges']:
  u,v=mapped.get(e['from']),mapped.get(e['to'])
  if not u or not v:r={'status':'UNKNOWN','reason':'exact occurrence absent/ambiguous'}
  else:r={'status':'MATCH'if u['seq']<v['seq']else'CONFLICT','from_seq':u['seq'],'to_seq':v['seq'],'same_direct_caller_return_before_next':u['parent_context']==v['parent_context']and u['return_seq']<v['seq']}
  rel.append({**e,**r})
 statuses=[r['status']for r in rows+rel];status='UNKNOWN'if 'UNKNOWN'in statuses else'CONFLICT'if 'CONFLICT'in statuses else'MATCH'
 z={'goal_id':g['id'],'status':status,'observations':rows,'relations':rel,'actual_source_ir_agreement':True,'complete_event_stream':True,'total_events':len(x['trace']['events']),'actual_source_trace_sha256':sha(x['trace']),'actual_ir_trace_sha256':sha(y['trace']),'actual_final_result_sha256':sha(x['value']),'actual_checked_ir_sha256':t['h'],'actual_revision':t['rev'],'scope':'observed synchronous invocation order and checked scalar input only, not data causality'}
 save(p/'workflow-goal-observations.json',z);return z

def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(locked.__file__)==PIN,'E_ENGINE','exact original locked review module');cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==PROFILE,'E_SCOPE','exact locked ordinary project only')
 need(1<=a.budget<=5000000 and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded actual result/trace budget')
 req=read_json(a.request);rh=raw(a.request)
 if type(req)is dict and req.get('schema')=='bind.standard-locked-call-flow-reference-v1':
  h=Path(__file__).resolve().with_name('standard_locked_call_flow_reference.py');need(h.resolve()==h and raw(h)=='f9216cd1ccc44b9fd8e28267b1d0908585a0266fb0215e23a4f3c75afa8204aa','E_ENGINE','exact locked call flow reference component')
  import standard_locked_call_flow_reference as ref
  need(Path(ref.__file__).resolve()==h and raw(h)=='f9216cd1ccc44b9fd8e28267b1d0908585a0266fb0215e23a4f3c75afa8204aa','E_ENGINE','exact imported locked call flow reference')
  return ref.invoke(a,Workspace,exact_config,read_json,cli,locked,lifecycle)
 need(type(req)is dict and set(req)=={'schema','goals','draft'}and req['schema']==SCHEMA and rh==a.request_sha256 and type(req['goals'])is list and 1<=len(req['goals'])<=8,'E_INPUT','exact independently approved current goal review request')
 edit=req['draft'];need(edit is None or type(edit)is dict and set(edit)=={'op','node_id','old_node_sha','value'}and edit['op']=='standard_replace_leaf_v1','E_SCOPE','one existing exact explicit leaf draft or none')
 need(not a.output.exists(),'E_OUTPUT','new private evidence directory');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  import standard_direct_large as direct,standard_locked_import as locks
  pin=read_json(a.pin);snap=ws.read(pin);sc=locked.scope(ws,snap);src=snap['source'];reg=snap['relation_report']['identity_registry'];pr=direct.wire_from_direct(src)[1];g=snap['gate'];proof=snap['relation_report']['library_lock_provenance']
  if edit is not None:
   loc=reg['live'].get(edit['node_id']);need(loc and loc['kind']=='expr','E_STALE','exact live app leaf required')
   wire,_,_=direct.wire_from_direct(src);orig,_=direct.up.views(wire);o=orig[loc['definition_id']]
   need((o['package'],o['version'])==(proof['app']['id'],proof['app']['version']),'E_SCOPE','explicit draft may only edit the actual application, never locked dependency')
  views,gpins=goal_views(cli,req['goals'],out);t=transport(ws,src,pin['revision'],{'standard_source_sha256':sha(src),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']},out/'accepted',reg);t['reg']=reg
  approved={(x['entry'],sha(x['args']))for x in ws.impl.policy.doc['cases']};need(all((views[x['id']]['root_def_id'],sha(x['args']))in approved for x in req['goals']),'E_SCOPE','explicit independent inputs must be actual original Gate cases')
  pp=save(out/'explicit-goal-and-draft-before-observation.json',{'program':pin,'request_sha256':rh,'approved_goal_pins':gpins,'original_lock_sha256':sc['original_lock_provenance_sha256'],'draft':edit});ph=raw(pp)
  bdir=out/'baseline';bdir.mkdir();baseline=[]
  for q in req['goals']:
   need(raw(pp)==ph,'E_PIN','explicit independent goal/draft changed');baseline.append(observe(t,q,views[q['id']],bdir/q['id'],a))
  def status(rows):return 'UNKNOWN'if any(x['status']=='UNKNOWN'for x in rows)or not rows else'CONFLICT'if any(x['status']=='CONFLICT'for x in rows)else'MATCH'
  result={'ok':True,'schema':'bind.standard-locked-workflow-goal-review-report-v1','program':pin,'authority':sc,'approved_goal_pins':gpins,'original_transport':t['receipt'],'baseline':baseline,'baseline_status':status(baseline),'draft':None,'status':'VERIFIED_WORKFLOW_GOAL_MATCH'if status(baseline)=='MATCH'else'VERIFIED_WORKFLOW_GOAL_CONFLICT'if status(baseline)=='CONFLICT'else'UNKNOWN','publication':'NOT_PUBLISHED','approval_granted':False,'scope':'complete actual direct call order and selected scalar input sequence only; not data-dependence proof'}
  if edit is not None:
   p=out/'draft';p.mkdir();z={'edit':edit,'status':'UNKNOWN','original_gate':{'status':'NOT_RUN'},'observations':[]}
   try:
    # Exact stable leaf of app, not library. Existing lock validates all six
    # immutable dependency hashes and unchanged root at prepare/validate.
    b,prep,pv=ws.impl.profile.plan(snap,edit);ws.impl.profile.require_ready(pv,pv['preview_token'])
    need(pv['library_lock_provenance']==proof and sha(pv['identity_registry'])==sha(reg)and sha(direct.wire_from_direct(b)[1])==sha(pr),'E_PIN','exact stable identities and original library lock preserved')
    locks.validate(b,proof,direct);save(p/'preview-receipt.json',{'preview_sha256':sha(pv),'source_sha256':sha(b)})
    tr=transport(ws,b,pin['revision']+1,{'standard_source_sha256':sha(b),'transport_source_sha256':prep['transport_source_sha256'],'checked_ir_sha256':prep['check']['checked_ir_sha256']},p/'prepared',reg);tr['reg']=reg
    need(tr['root']==t['root'],'E_SCOPE','draft changed approved root return type')
    ad=p/'actual';ad.mkdir()
    # Actual isolated complete result observations may diagnose a draft
    # regardless of whether original Gate subsequently accepts or rejects.
    # This is read-only and cannot authorize a rejected draft.
    for q in req['goals']:
     need(raw(pp)==ph,'E_PIN','original explicit draft changed')
     z['observations'].append(observe(tr,q,views[q['id']],ad/q['id'],a))
    anchors=[]
    for before,after in zip(baseline,z['observations']):
     for br,ar in zip(before.get('observations',[]),after.get('observations',[])):
      if br['channel']!=ar['channel']or len(br['actual'])!=len(ar['actual']):continue
      for expected,x,y in zip(br['expected'],br['actual'],ar['actual']):
       if x['value']==expected and y['value']!=expected and x['argument_node_id']==y['argument_node_id']==edit['node_id'] and x['consumer_port_id']==y['consumer_port_id'] and x['call_node_id']==y['call_node_id']:
        anchors.append({'goal_id':before['goal_id'],'channel':br['channel'],'expected':expected,'before':x,'after':y})
    z.update(exact_draft_conflict_anchors=anchors,status=status(z['observations']),candidate_source_sha256=sha(b),candidate_transport=tr['receipt'],stable_registry_preserved=True,locked_dependencies_preserved=True)
    try:
     gt,_=ws.impl.profile.validate(snap,b,prep,pv);save(p/'actual-gate.json',gt)
     need(gt['status']=='tested'and gt['spec_sha']==sc['approved_policy_sha256']and gt['program_sha']==sha(b)and gt['checked']['checked_ir_sha256']==tr['h']and len(gt['cases'])==len(g['cases']),'E_GATE','original complete Gate differs')
     z['original_gate']={'status':'TESTED','cases':len(gt['cases'])}
    except Exception as e:
     if not hasattr(e,'code'):raise
     if e.code=='E_VALIDATOR':
      z['original_gate']={'status':'REJECTED','code':e.code,'reason':str(e)}
      ev=getattr(e,'evidence',None)
      if ev is not None:save(p/'original-gate-rejection-evidence.json',ev);z['original_gate']['actual_rejection_evidence_sha256']=sha(ev)
     else:z['original_gate']={'status':'UNKNOWN','code':e.code,'reason':str(e)}
   except Exception as e:
    if not hasattr(e,'code'):raise
    z.update(code=e.code,reason=str(e))
   result['draft']=z
   result['status']='VERIFIED_WORKFLOW_DRAFT_CONFLICT_GATE_REJECTED'if result['baseline_status']=='MATCH'and z['status']=='CONFLICT'and z['original_gate']['status']=='REJECTED'else'VERIFIED_WORKFLOW_DRAFT_REVIEW'if z['status']in ('MATCH','CONFLICT')and z['original_gate']['status']in ('TESTED','REJECTED')else'UNKNOWN'
  need(ws.read(pin)==snap and locked.scope(ws,snap)==sc and goal_views(cli,req['goals'])[1]==gpins and raw(a.request)==rh and raw(pp)==ph,'E_STALE','original accepted authority/lock/independent approval changed')
  save(out/'standard-locked-workflow-goal-review.json',result);return result,0
 finally:ws.close()
