"""Exact locked ordinary closed typed Result final-goal review. Original
Project planner/Gate and actual fixed source/checked IR, no publication.
Every sum payload traversal needs its independently approved exact case tag."""
from pathlib import Path
from experiments.object_view import need,sha,canon
import standard_structured_root_goal_repair as previous
from standard_goal_workflow import raw,save,read,prior
from goal_leaf_profile import selector
PROFILE='standard-0.1-workbench-direct-large-locked'
SCHEMA='bind.standard-locked-typed-goal-review-v1'
PINS={'standard_locked_project':'bfb2f9a0907f3fa77e043e1e068c33dfefd40c3952e6e456a039df54d394c14d','standard_locked_import':'c19bc2ba0e3bb6c943b57aece4a1692dc287c3545c491e390d4c88f6453cb213','library_lock':'79dcd6a149814b855eb46c9e5e814bd1f61d165296469449f70014a28274459b','standard_direct_large':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08','standard_structured_root_goal_repair':'5a6adc4d821e2b0dea56c053801288ce782dd5abf05eab1facd6c4268af3fd45','goal_leaf_profile':'54cdc51fe7298b7c6d03a4934b6d892e2535e802809c74271839cb6184ae6e08'}
VALUE_ENCODING='typed_inspection_v1 (Map explicit type/entries; fixed integer explicit bits; heap refs are inspection only)'
SCALARS={'bool':bool,'i64':int,'text':str,'unit':type(None)}
def register(subs):
 p=subs.add_parser('standard-locked-typed-goal-review',help='independent closed typed Sum/Record/List final goal alignment, diagnose explicit isolated locked app draft even when original Gate rejects')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=64);p.add_argument('--budget',type=int,default=4000000)
def scope(ws,snap):
 import importlib,standard_locked_project as locked,standard_locked_import as locks,standard_direct_large as direct
 need(ws.c['kind']=='flat'and ws.c.get('edit_profile')==PROFILE and type(ws.impl.profile)is locked.LockedDirectProfile and type(ws.impl.engine)is locked.Engine,'E_SCOPE','exact current locked ordinary authority only')
 need(all(raw(importlib.import_module(k).__file__)==h for k,h in PINS.items()),'E_ENGINE','exact original lock/goal/project components')
 src=snap['source'];g=snap['gate'];e=ws.impl.engine;e.verify_pins();ws.impl.profile.verify_snapshot(snap)
 proof=snap['relation_report']['library_lock_provenance'];locks.validate(src,proof,direct,initial=snap['revision']==1)
 need(not src['types']and not src['role_scope']and getattr(ws.impl.policy,'execution',None)is None and raw(e.core)==e.core_sha==prior.FIXED and g['pins']==e.pins and g['spec_sha']==snap['approved_spec_sha']==ws.impl.policy.hash and g['program_sha']==sha(src),'E_SCOPE','pure ordinary original lock/Gate/core only')
 return {'profile':PROFILE,'original_lock_provenance_sha256':sha(proof),'locked_dependencies':proof['locked_dependencies'],'app':proof['app'],'approved_policy_sha256':g['spec_sha'],'engine_pins':e.pins}

def check_type(t,depth=0,meter=None):
 if meter is None:meter=[0]
 meter[0]+=1
 if depth>32 or meter[0]>8192:return False
 if type(t)is str:return t in SCALARS
 if type(t)is not dict or len(t)!=1:return False
 k,v=next(iter(t.items()))
 if k=='list':return check_type(v,depth+1,meter)
 return k in ('record','sum')and type(v)is dict and (k=='record' or bool(v)) and all(type(n)is str and check_type(x,depth+1,meter)for n,x in v.items())

def validate_value(t,v,depth=0,meter=None):
 if meter is None:meter=[0]
 meter[0]+=1
 if depth>32 or meter[0]>262144:return False
 if type(t)is str:
  return type(v)is SCALARS[t]and (t!='i64'or -2**63<=v<=2**63-1)
 k,x=next(iter(t.items()))
 if k=='record':return type(v)is dict and set(v)==set(x)and all(validate_value(x[n],v[n],depth+1,meter)for n in x)
 if k=='list':return type(v)is list and all(validate_value(x,i,depth+1,meter)for i in v)
 return k=='sum'and type(v)is dict and set(v)=={'case','value'}and type(v['case'])is str and v['case']in x and validate_value(x[v['case']],v['value'],depth+1,meter)

def resolve_path(typ,v,path,tags):
 # A path follows the checked type, never the wrapper's JSON field spelling
 # alone. Each crossed sum payload requires an independent same-case
 # approved tag observation at the exact preceding prefix.
 prefix=[];witness=[]
 for i,k in enumerate(path):
  if type(typ)is str:return 'UNKNOWN',None,witness,'path proceeds past declared scalar'
  tag,t=next(iter(typ.items()))
  if tag=='sum':
   if k=='case':
    if i!=len(path)-1:return 'UNKNOWN',None,witness,'sum case is scalar tag'
    want=tags.get(tuple(prefix+['case']))
    if type(want)is not str or want not in t:return 'UNKNOWN',None,witness,'exact approved tag absent/ambiguous or not a declared case'
    witness.append({'prefix':prefix[:],'type':'sum_case','declared_cases':sorted(t),'expected_case':want,'actual_case':v['case']});return 'VALUE',v['case'],witness,None
   if k!='value':return 'UNKNOWN',None,witness,'unsupported typed sum path'
   want=tags.get(tuple(prefix+['case']))
   if type(want)is not str or want not in t:return 'UNKNOWN',None,witness,'payload requires explicit independently approved case tag at exact prefix'
   witness.append({'prefix':prefix[:],'type':'sum_payload','expected_case':want,'actual_case':v['case'],'case_payload_type_sha256':sha(t[want])})
   if v['case']!=want:return 'BLOCKED_BY_CASE_CONFLICT',None,witness,'actual variant differs; other payload not read'
   typ=t[want];v=v['value']
  elif tag=='record':
   if type(k)is not str or k not in t:return 'UNKNOWN',None,witness,'field not in exact declared record'
   typ=t[k];v=v[k];witness.append({'prefix':prefix[:],'type':'record_field','field':k,'declared_type_sha256':sha(typ)})
  elif tag=='list':
   if type(k)is not int or k<0:return 'UNKNOWN',None,witness,'explicit list index required'
   witness.append({'prefix':prefix[:],'type':'list_item','index':k,'actual_length':len(v),'declared_type_sha256':sha(t)})
   if k>=len(v):return 'ABSENT',None,witness,'approved index absent from complete typed list'
   v=v[k];typ=t
  else:return 'UNKNOWN',None,witness,'unsupported type carrier'
  prefix.append(k)
 if type(typ)is not str or typ not in SCALARS:return 'UNKNOWN',None,witness,'selected leaf not an explicit closed scalar'
 return 'VALUE',v,witness,None

def transport(ws,src,rev,lock,p):
 t=previous.transport(ws,src,rev,lock,p);ir=read(t['ip']);f=ir['functions'][ir['entry']]
 need(ir['schema']==5 and not f['type_params'] and f['exits']==['value']and check_type(f['returns'])and type(f['returns'])is dict and 'sum'in f['returns'],'E_SCOPE','exact closed checked root Sum of ordinary products/lists/scalars only')
 t['type']=f['returns'];t['type_sha256']=sha(t['type']);save(p/'closed-root-type-witness.json',{'checked_ir_sha256':t['h'],'root':t['root'],'declared_return':t['type'],'declared_return_sha256':t['type_sha256'],'scope':'checked monomorphic closed root result, normal value exit'})
 return t

def observe(t,g,doc,p,a):
 p.mkdir();ap=save(p/'args.json',g['args']);need(doc['root_def_id']==t['root'],'E_SCOPE','exact independent target root')
 cs=[c for c in doc['cases']if c['input_sha256']==sha(g['args'])];need(len(cs)==1,'E_PIN','exact approved input')
 case=cs[0];out=[]
 for name,file,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  v,rc=prior.command(p,name,[t['core'],'run'if name=='source'else'run-ir',file,key,d,'--args-file',ap,'--revision',t['rev'],'--budget',a.budget,'--trace-limit',a.trace_limit])
  if rc or not v or not v.get('ok')or v.get('status')!='returned':return {'goal_id':g['id'],'status':'UNKNOWN','reason':'actual complete typed return absent/refused','component':name,'code':v.get('code')if v else None}
  need(v['entry']==t['root']and v['revision']==t['rev']and v['checked_ir_sha256']==t['h']and v['input_raw_sha256']==raw(file)and (v['source_sha256']==t['s']if name=='source'else v['checked_ir_raw_sha256']==t['h'])and v['returns']==t['type']and v['exits']==['value']and v['type_params']==[]and v['value_encoding']==VALUE_ENCODING,'E_PIN','actual fixed result/checked root type/transport identity differs')
  out.append(v)
 need(prior.outcome(out[0])==prior.outcome(out[1])and canon(out[0]['value'])==canon(out[1]['value']),'E_EVIDENCE','actual complete source/IR typed results disagree')
 v=out[0]['value'];meter=[0];valid=validate_value(t['type'],v,meter=meter)
 if meter[0]>262144:return {'goal_id':g['id'],'status':'UNKNOWN','reason':'complete typed result validation budget exceeded; no path inferred'}
 need(valid,'E_EVIDENCE','actual complete result does not exactly satisfy checked closed type')
 # Every case-tag channel is explicit in the approved document; duplicate
 # selectors are not resolved by order or guessed identity.
 tags={};fields={}
 for ch in doc['channels']:
  path=selector(ch)['value_path'];q=tuple(path);expect=case['observations'][ch['id']][0]['value']
  need(q not in fields,'E_SCOPE','independent duplicate path selector ambiguous');fields[q]=ch['id']
  if path[-1]=='case':tags[q]=expect
 rows=[]
 for ch in doc['channels']:
  path=selector(ch)['value_path'];expect=case['observations'][ch['id']][0]['value'];kind,actual,w,why=resolve_path(t['type'],v,path,tags)
  status='UNKNOWN'if kind=='UNKNOWN'else'MATCH'if kind=='VALUE'and type(actual)is type(expect)and canon(actual)==canon(expect)else'CONFLICT'
  rows.append({'channel':ch['id'],'value_path':path,'expected':expect,'actual':actual,'typed_observation':kind,'status':status,'type_and_case_witness':w,'reason':why})
 status='UNKNOWN'if any(z['status']=='UNKNOWN'for z in rows)else'CONFLICT'if any(z['status']=='CONFLICT'for z in rows)else'MATCH'
 tr=[{'event_stream_complete':x['trace']['event_stream_complete'],'retained_events':len(x['trace']['events']),'total_events':x['trace']['total_events']}for x in out]
 r={'goal_id':g['id'],'status':status,'input_sha256':sha(g['args']),'root':t['root'],'actual_revision':t['rev'],'actual_steps':out[0]['steps'],'checked_ir_sha256':t['h'],'checked_root_return_type_sha256':t['type_sha256'],'actual_final_result_sha256':sha(v),'actual_source_ir_complete_typed_result_equal':True,'actual_result_satisfies_exact_closed_type':True,'internal_trace':tr,'scope':'complete final checked typed result only; no internal branch or causal proof','observations':rows};save(p/'typed-goal-observations.json',r);return r

def invoke(a,Workspace,exact_config,read_json,cli):
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==PROFILE,'E_SCOPE','exact locked ordinary project only')
 need(1<=a.budget<=5000000 and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded actual result/trace budget')
 req=read_json(a.request);rh=raw(a.request);need(type(req)is dict and set(req)=={'schema','goals','draft'}and req['schema']==SCHEMA and rh==a.request_sha256 and type(req['goals'])is list and 1<=len(req['goals'])<=8,'E_INPUT','exact independently approved current goal review request')
 edit=req['draft'];need(edit is None or type(edit)is dict and set(edit)=={'op','node_id','old_node_sha','value'}and edit['op']=='standard_replace_leaf_v1','E_SCOPE','one existing exact explicit leaf draft or none')
 need(not a.output.exists(),'E_OUTPUT','new private evidence directory');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  import standard_direct_large as direct,standard_locked_import as locks
  pin=read_json(a.pin);snap=ws.read(pin);sc=scope(ws,snap);src=snap['source'];reg=snap['relation_report']['identity_registry'];pr=direct.wire_from_direct(src)[1];g=snap['gate'];proof=snap['relation_report']['library_lock_provenance']
  if edit is not None:
   loc=reg['live'].get(edit['node_id']);need(loc and loc['kind']=='expr','E_STALE','exact live app leaf required')
   wire,_,_=direct.wire_from_direct(src);orig,_=direct.up.views(wire);o=orig[loc['definition_id']]
   need((o['package'],o['version'])==(proof['app']['id'],proof['app']['version']),'E_SCOPE','explicit draft may only edit the actual application, never locked dependency')
  views,gpins=previous.goal_views(cli,req['goals'],out);t=transport(ws,src,pin['revision'],{'standard_source_sha256':sha(src),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']},out/'accepted')
  approved={(x['entry'],sha(x['args']))for x in ws.impl.policy.doc['cases']};need(all((views[x['id']]['root_def_id'],sha(x['args']))in approved for x in req['goals']),'E_SCOPE','explicit independent inputs must be actual original Gate cases')
  pp=save(out/'explicit-goal-and-draft-before-observation.json',{'program':pin,'request_sha256':rh,'approved_goal_pins':gpins,'original_lock_sha256':sc['original_lock_provenance_sha256'],'draft':edit});ph=raw(pp)
  bdir=out/'baseline';bdir.mkdir();baseline=[]
  for q in req['goals']:
   need(raw(pp)==ph,'E_PIN','explicit independent goal/draft changed');baseline.append(observe(t,q,views[q['id']],bdir/q['id'],a))
  def status(rows):return 'UNKNOWN'if any(x['status']=='UNKNOWN'for x in rows)or not rows else'CONFLICT'if any(x['status']=='CONFLICT'for x in rows)else'MATCH'
  result={'ok':True,'schema':'bind.standard-locked-typed-goal-review-report-v1','program':pin,'authority':sc,'approved_goal_pins':gpins,'original_transport':t['receipt'],'checked_root_return_type_sha256':t['type_sha256'],'baseline':baseline,'baseline_status':status(baseline),'draft':None,'status':'VERIFIED_TYPED_GOAL_MATCH'if status(baseline)=='MATCH'else'VERIFIED_TYPED_GOAL_CONFLICT'if status(baseline)=='CONFLICT'else'UNKNOWN','publication':'NOT_PUBLISHED','approval_granted':False,'scope':'typed final Result paths only; independently approved case tags gate payload projection; no internal trace completeness or causal claim'}
  if edit is not None:
   p=out/'draft';p.mkdir();z={'edit':edit,'status':'UNKNOWN','original_gate':{'status':'NOT_RUN'},'observations':[]}
   try:
    # Exact stable leaf of app, not library. Existing lock validates all six
    # immutable dependency hashes and unchanged root at prepare/validate.
    b,prep,pv=ws.impl.profile.plan(snap,edit);ws.impl.profile.require_ready(pv,pv['preview_token'])
    need(pv['library_lock_provenance']==proof and sha(pv['identity_registry'])==sha(reg)and sha(direct.wire_from_direct(b)[1])==sha(pr),'E_PIN','exact stable identities and original library lock preserved')
    locks.validate(b,proof,direct);save(p/'preview.json',pv)
    tr=transport(ws,b,pin['revision']+1,{'standard_source_sha256':sha(b),'transport_source_sha256':prep['transport_source_sha256'],'checked_ir_sha256':prep['check']['checked_ir_sha256']},p/'prepared')
    need(tr['root']==t['root']and tr['type']==t['type'],'E_SCOPE','draft changed approved root return type')
    ad=p/'actual';ad.mkdir()
    # Actual isolated complete result observations may diagnose a draft
    # regardless of whether original Gate subsequently accepts or rejects.
    # This is read-only and cannot authorize a rejected draft.
    for q in req['goals']:
     need(raw(pp)==ph,'E_PIN','original explicit draft changed')
     z['observations'].append(observe(tr,q,views[q['id']],ad/q['id'],a))
    z.update(status=status(z['observations']),candidate_source_sha256=sha(b),candidate_transport=tr['receipt'],stable_registry_preserved=True,locked_dependencies_preserved=True)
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
   result['status']='VERIFIED_TYPED_DRAFT_CONFLICT_GATE_REJECTED'if result['baseline_status']=='MATCH'and z['status']=='CONFLICT'and z['original_gate']['status']=='REJECTED'else'VERIFIED_TYPED_DRAFT_REVIEW'if z['status']in ('MATCH','CONFLICT')and z['original_gate']['status']in ('TESTED','REJECTED')else'UNKNOWN'
  need(ws.read(pin)==snap and scope(ws,snap)==sc and previous.goal_views(cli,req['goals'])[1]==gpins and raw(a.request)==rh and raw(pp)==ph,'E_STALE','original accepted authority/lock/independent approval changed')
  save(out/'standard-locked-typed-goal-review.json',result);return result,0
 finally:ws.close()
