"""Finite diagnosis of two same-consumer record-field connections.
Independent workflow and final goals; no new language operation, profile,
preview token, accepted intermediate revision, publication or approval.
"""
from pathlib import Path
import copy,itertools,tempfile
from experiments.object_view import need,sha,canon
import standard_locked_workflow_goal_review as flow
import standard_locked_typed_goal_review as typed
from standard_goal_workflow import raw,save,prior
from goal_leaf_profile import selector
SCHEMA='bind.standard-locked-paired-connection-diagnosis-v1'
PINS={'flow':'d61571201e69639e8d5f16d1fd0c35f1e6063f6fabd2b0793a777b48c6b5d3cf','typed':'02fd15bcc091e115b2888bdc410bcffa4d2cbd1a515744998b25ef801fe03213'}

def register(subs):
 p=subs.add_parser('standard-locked-paired-connection-diagnosis',help='explicit finite two-record connection diagnosis against independent synchronous workflow/final goals and original Gate; no publishable edit')
 for name in ('workspace','pin','request','output'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=4000000)

def ref(x):return type(x)is dict and set(x)=={'op','id'}and x['op']=='ref'and type(x['id'])is str and 1<=len(x['id'])<=128
def state(rows):return 'UNKNOWN'if not rows or any(r['status']=='UNKNOWN'for r in rows)else'CONFLICT'if any(r['status']=='CONFLICT'for r in rows)else'MATCH'

def inspect_sites(snap,sites,proof):
 import standard_direct_large as direct
 reg=snap['relation_report']['identity_registry'];ds=direct.defs_raw(snap['source']);locs={(r['definition_id'],tuple(r['path'])):i for i,r in reg['live'].items()if r['kind']=='expr'};out=[]
 need(type(sites)is list and len(sites)==2 and all(type(x)is dict and set(x)=={'node_id','old_node_sha','allowed_refs','rejected_ref'}for x in sites)and sites[0]['node_id']!=sites[1]['node_id'],'E_INPUT','two distinct explicitly anchored leaf choices required')
 for x in sites:
  n=x['node_id'];r=reg['live'].get(n);need(r and r['kind']=='expr','E_STALE','exact live selected expression')
  owner=r['definition_id'];p=r['path'];need(owner.split('::')[0]==proof['app']['id']+'@'+proof['app']['version'],'E_SCOPE','only owned application')
  old=direct.canon_node(snap,n);need(sha(old)==x['old_node_sha'],'E_STALE','selected stable leaf fingerprint')
  need(ref(old) and type(x['allowed_refs'])is list and len(x['allowed_refs'])==2 and all(ref(z)for z in x['allowed_refs'])and len({sha(z)for z in x['allowed_refs']})==2 and old in x['allowed_refs']and ref(x['rejected_ref'])and x['rejected_ref']in x['allowed_refs']and x['rejected_ref']!=old,'E_SCOPE','two explicit distinct ordinary ref choices including original and rejected; no guessed binding')
  need(len(p)>=5 and p[-5]=='args'and type(p[-4])is int and p[-3:]==['value','args',0],'E_SCOPE','exact direct call argument record-get receiver leaf required')
  ap=p[:-2];cp=p[:-5];arg=flow.at(ds[owner],ap);call=flow.at(ds[owner],cp);j=p[-4]
  need(arg.get('op')=='prim'and arg.get('name')=='get'and len(arg.get('args',[]))==2 and arg['args'][0]==old and type(arg['args'][1])is dict and arg['args'][1].get('op')=='const'and type(arg['args'][1].get('value'))is str and call.get('op')=='call'and type(call.get('target'))is str and j<len(call['args']) and call['args'][j]['value']==arg,'E_SCOPE','exact same field and stable direct call shape required')
  target=call['target'];pid=call['args'][j]['port_id'];port=ds.get(target,{}).get('ports',{}).get(pid);aid=locs.get((owner,tuple(ap)));cid=locs.get((owner,tuple(cp)))
  need(aid and cid and port and port['type']=='i64','E_SCOPE','exact selected i64 consumer port, stable argument/call')
  out.append({'node_id':n,'old_node_sha':x['old_node_sha'],'old_ref':old,'allowed_refs':x['allowed_refs'],'rejected_ref':x['rejected_ref'],'owner_definition':owner,'leaf_path':p,'argument_node_id':aid,'call_node_id':cid,'callee_definition':target,'consumer_port_id':pid,'consumer_abi_port':port['abi_name'],'field':arg['args'][1]['value']})
 a,b=out
 need(a['call_node_id']!=b['call_node_id'] and all(a[k]==b[k]for k in ('owner_definition','callee_definition','consumer_port_id','consumer_abi_port','field')),'E_SCOPE','exact two distinct call sites to same i64 consumer field')
 need({sha(x)for x in a['allowed_refs']}=={sha(x)for x in b['allowed_refs']}and a['old_ref']!=b['old_ref'],'E_SCOPE','explicit common two-source choices, distinct original connections')
 return out

def exact_leaf_transform(snap,site,v):
 import standard_direct_large as direct
 src=snap['source'];reg=snap['relation_report']['identity_registry'];pr=direct.wire_from_direct(src)[1]
 ed={'op':'standard_replace_leaf_v1','node_id':site['node_id'],'old_node_sha':site['old_node_sha'],'value':v}
 one,nr,change=direct.replace(snap,ed)
 expected=copy.deepcopy(src);f=site['owner_definition'];p=site['leaf_path']
 flow.at(direct.defs_raw(expected)[f],p[:-1])[p[-1]]=copy.deepcopy(v)
 need(canon(one)==canon(expected)and nr==reg and direct.wire_from_direct(one)[1]==pr,'E_DIFF','original leaf transform independent source/registry/ports exact')
 return {'edit':ed,'individual_source_sha256':sha(one),'change':change}

def compound(snap,sites,values,proof,cache):
 # Each pure existing leaf transform is checked independently on the same
 # accepted authority. No intermediate source is dressed as an accepted pin.
 # Compose ONLY disjoint byte-exact leaf diffs; validate resulting lock and
 # full checked scope before actual execution. No public preview token.
 import standard_direct_large as direct,standard_locked_import as locks
 src=snap['source'];reg=snap['relation_report']['identity_registry'];pr=direct.wire_from_direct(src)[1];b=copy.deepcopy(src);changes=[]
 for site,v in zip(sites,values):
  key=(site['node_id'],sha(v))
  if key not in cache:cache[key]=exact_leaf_transform(snap,site,v)
  f=site['owner_definition'];p=site['leaf_path']
  flow.at(direct.defs_raw(b)[f],p[:-1])[p[-1]]=copy.deepcopy(v)
  changes.append(cache[key])
 locks.validate(b,proof,direct);need(direct.wire_from_direct(b)[1]==pr,'E_PIN','original lock and all stable ports preserved')
 return b,changes

def observations(ws,src,reg,rev,transport_lock,goals,views,final_goals,final_views,p,a):
 p.mkdir()
 with tempfile.TemporaryDirectory(prefix='paired-read-only-',dir=p)as td:
  t=flow.transport(ws,src,rev,transport_lock,Path(td)/'transport',reg);t['reg']=reg
  f=t['ir']['functions'][t['ir']['entry']]
  need(t['ir']['schema']==5 and not f['type_params']and f['exits']==['value']and typed.check_type(f['returns'])and type(f['returns'])is dict and 'sum'in f['returns'],'E_SCOPE','exact closed checked typed root result required')
  t['type']=f['returns'];t['type_sha256']=sha(t['type'])
  rows=[flow.observe(t,g,views[g['id']],p/('workflow-'+g['id']),a)for g in goals]
  # Typed final goals use original typed witness implementation. Retain its
  # complete result digest, type proof, observable values, and trace bounds.
  final=[]
  for g in final_goals:
   # The final outcome does not need a full internal trace: avoid writing
   # megabytes of irrelevant execution events. Workflow separately needs full.
   opt=copy.copy(a);opt.trace_limit=min(a.trace_limit,64)
   with tempfile.TemporaryDirectory(prefix='typed-result-',dir=p)as dd:
    z=typed.observe(t,g,final_views[g['id']],Path(dd)/'observation',opt)
   save(p/('typed-'+g['id']+'.json'),z);final.append(z)
  save(p/'transport-receipt.json',t['receipt'])
  return rows,final,t['receipt']

def candidates(ws,snap,scope,sites,values,proof,goals,views,final_goals,final_views,p,a,cache):
 import flat_profile
 p.mkdir();z={'values':values,'status':'UNKNOWN','original_gate':{'status':'NOT_RUN'},'workflow':[],'final':[]}
 try:
  b,changes=compound(snap,sites,values,proof,cache);prep=ws.impl.engine.prepare(b,snap['revision']+1)
  flat_profile.approval.require_approved(prep['impact']);reg=snap['relation_report']['identity_registry']
  rr,ff,tx=observations(ws,b,reg,snap['revision']+1,{'standard_source_sha256':sha(b),'transport_source_sha256':prep['transport_source_sha256'],'checked_ir_sha256':prep['check']['checked_ir_sha256']},goals,views,final_goals,final_views,p/'actual',a)
  z.update(candidate_source_sha256=sha(b),individual_exact_transforms=changes,identity_registry_preserved=True,lock_and_ports_preserved=True,workflow=rr,final=ff,workflow_status=state(rr),final_status=state(ff),transport=tx)
  # Original exact Gate and prepublication constraints hook; no official
  # Project preview/token is available for compound locked operations.
  # A private diagnostic receipt must not be passed to commit.
  report={'schema':'bind.private-paired-read-only-diagnostic-v1','candidate_source_sha256':sha(b),'program':flat_profile.pin(snap),'approval_impact':prep['impact'],'publication':'NOT_PUBLISHED'}
  try:
   g,_=ws.impl.profile.validate(snap,b,prep,report)
   need(g['status']=='tested'and g['spec_sha']==scope['approved_policy_sha256']and g['program_sha']==sha(b)and g['checked']['checked_ir_sha256']==tx['checked_ir_sha256']and len(g['cases'])==len(snap['gate']['cases']),'E_GATE','original complete Gate differs')
   z['original_gate']={'status':'TESTED','cases':len(g['cases']),'gate_sha256':sha(g)};save(p/'actual-gate.json',g)
  except Exception as e:
   if not hasattr(e,'code'):raise
   z['original_gate']={'status':'REJECTED'if e.code=='E_VALIDATOR'else'UNKNOWN','code':e.code,'reason':str(e)}
   ev=getattr(e,'evidence',None)
   if ev is not None:save(p/'actual-gate-rejection.json',ev);z['original_gate']['evidence_sha256']=sha(ev)
  z['status']='UNKNOWN'if 'UNKNOWN'in (z['workflow_status'],z['final_status'],z['original_gate']['status'])else'ALL_MATCH'if z['workflow_status']==z['final_status']=='MATCH'and z['original_gate']['status']=='TESTED'else'REFUSED'
 except Exception as e:
  if not hasattr(e,'code'):raise
  z.update(code=e.code,reason=str(e))
  if e.code in ('E_TYPE','E_MATCH','E_REF'):z['status']='REFUSED'
 save(p/'candidate-review.json',z);return z

def anchors(base,bad,sites):
 """Both sites must have a separate actual conflicting observation.
 No dataflow inference from scalar equality; exact stable get argument and
 checked call/port identity is necessary, and the receiver is just the
 explicitly proposed subexpression, not inferred causation.
 """
 out=[];lookup={s['argument_node_id']:s for s in sites}
 for b,a in zip(base,bad):
  if b.get('status')!='MATCH' or a.get('status')=='UNKNOWN' or b['goal_id']!=a['goal_id']:continue
  for x,y in zip(b.get('observations',[]),a.get('observations',[])):
   if x['channel']!=y['channel']or x['expected']!=y['expected']or len(x['actual'])!=len(y['actual'])or len(x['actual'])!=len(x['expected']):continue
   for i,(expected,u,v)in enumerate(zip(x['expected'],x['actual'],y['actual'])):
    q=lookup.get(u['argument_node_id'])
    if q and all(u[k]==v[k]for k in ('argument_node_id','call_node_id','consumer_port_id','consumer_definition','caller_definition'))and u['call_node_id']==q['call_node_id']and u['consumer_port_id']==q['consumer_port_id']and u['consumer_definition']==q['callee_definition']and type(expected)is int and u['value']==expected and v['value']!=expected:
     out.append({'goal_id':b['goal_id'],'channel':x['channel'],'occurrence':i,'explicit_receiver_node_id':q['node_id'],'expected':expected,'accepted_actual':u,'rejected_actual':v})
 return out

def restored(rows,issues):
 ix={(r['goal_id'],c['channel'],i):o for r in rows for c in r.get('observations',[])for i,o in enumerate(c['actual'])}
 for v in issues:
  x=ix.get((v['goal_id'],v['channel'],v['occurrence']))
  if not x or type(x['value'])is not type(v['expected'])or x['value']!=v['expected']or any(x[k]!=v['accepted_actual'][k]for k in ('argument_node_id','call_node_id','consumer_port_id','caller_definition','consumer_definition')):return False
 return True

def invoke(a,Workspace,exact_config,read_json,cli):
 need(raw(flow.__file__)==PINS['flow']and raw(typed.__file__)==PINS['typed'],'E_ENGINE','exact prior workflow and typed review')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==typed.PROFILE,'E_SCOPE','exact ordinary locked authority only')
 need(1<=a.trace_limit<=16384 and 1<=a.budget<=5000000,'E_RESOURCE','bounded synchronous execution')
 req=read_json(a.request);rh=raw(a.request)
 need(type(req)is dict and set(req)=={'schema','sites','workflow_goals','final_goals'}and req['schema']==SCHEMA and rh==a.request_sha256,'E_INPUT','exact independently approved explicit finite pair request')
 gs,fs=req['workflow_goals'],req['final_goals'];need(type(gs)is list and 1<=len(gs)<=3 and type(fs)is list and 1<=len(fs)<=3 and len(gs)+len(fs)<=4,'E_RESOURCE','bounded complete independent input catalogs')
 need(not a.output.exists(),'E_OUTPUT','new private evidence directory');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  pin=read_json(a.pin);snap=ws.read(pin);sc=typed.scope(ws,snap);src=snap['source'];reg=snap['relation_report']['identity_registry'];g=snap['gate'];proof=snap['relation_report']['library_lock_provenance'];sites=inspect_sites(snap,req['sites'],proof)
  views,gpins=flow.goal_views(cli,gs,out);fv,fpins=typed.previous.goal_views(cli,fs,out)
  approved={(c['entry'],sha(c['args']))for c in ws.impl.policy.doc['cases']}
  need(all((vv[x['id']]['root_def_id'],sha(x['args']))in approved for seq,vv in ((gs,views),(fs,fv))for x in seq),'E_SCOPE','actual original Gate cases only')
  sel=sites[0]
  need(all(any(selector(c)['def_id']==sel['callee_definition']and selector(c)['port_id']==sel['consumer_abi_port']for c in d['channels'])for d in views.values()),'E_SCOPE','explicit approved exact scalar consumer channel required')
  family=[list(x)for x in itertools.product(*(s['allowed_refs']for s in sites))];bad=[s['rejected_ref']for s in sites]
  pre=save(out/'independent-finite-family-before-actual.json',{'program':pin,'request_sha256':rh,'workflow_goal_pins':gpins,'final_goal_pins':fpins,'sites':sites,'explicit_four_pairs':family,'rejected_pair':bad});ph=raw(pre)
  bb,bt,tx=observations(ws,src,reg,pin['revision'],{'standard_source_sha256':sha(src),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']},gs,views,fs,fv,out/'accepted',a)
  cache={};z=candidates(ws,snap,sc,sites,bad,proof,gs,views,fs,fv,out/'rejected',a,cache);issues=anchors(bb,z['workflow'],sites)
  both={v['explicit_receiver_node_id']for v in issues}=={v['node_id']for v in sites}
  rows=[z];proposal=None;why='independently approved observations do not establish conflicts at both stable selected call arguments'
  if both and state(bb)==state(bt)=='MATCH'and z.get('workflow_status')=='CONFLICT'and z.get('final_status')=='CONFLICT'and z['original_gate']['status']=='REJECTED':
   for i,values in enumerate(family):
    if values==bad:continue
    need(raw(pre)==ph,'E_PIN','frozen independent candidate family changed')
    rows.append(candidates(ws,snap,sc,sites,values,proof,gs,views,fs,fv,out/('candidate-'+str(i)),a,cache))
   wins=[r for r in rows if r['status']=='ALL_MATCH'and restored(r['workflow'],issues)]
   if len(wins)==1 and all(r['status']in ('ALL_MATCH','REFUSED')for r in rows) and sum(r['status']=='ALL_MATCH'for r in rows)==1:
    w=wins[0];proposal={'action':'DISCARD_BAD_DRAFT_RESTORE_ACCEPTED'if w['candidate_source_sha256']==sha(src)else'REVIEW_ISOLATED_PAIRED_DIAGNOSTIC','values':w['values'],'candidate_source_sha256':w['candidate_source_sha256'],'original_gate':w['original_gate'],'exact_anchors_restored':True,'publishable_preview_token':None,'publication':'NOT_PUBLISHED'};why='one exact pair within explicit four choices matches independent workflow/final and complete original Gate'
   else:why='finite pair family has ambiguous or incomplete verified evidence'
  need(ws.read(pin)==snap and typed.scope(ws,snap)==sc and flow.goal_views(cli,gs)[1]==gpins and typed.previous.goal_views(cli,fs)[1]==fpins and raw(a.request)==rh and raw(pre)==ph,'E_STALE','original source/authority/goal changed during review')
  rep={'ok':True,'schema':'bind.standard-locked-paired-connection-diagnosis-report-v1','program':pin,'status':'VERIFIED_UNIQUE_PAIRED_ISOLATED_DIAGNOSIS'if proposal else'UNKNOWN','reason':why,'sites':sites,'original_policy_sha256':sc['approved_policy_sha256'],'workflow_goal_pins':gpins,'final_goal_pins':fpins,'original_transport':tx,'accepted_workflow':bb,'accepted_final':bt,'exact_conflict_anchors':issues,'candidates':rows,'proposal':proposal,'publication':'NOT_PUBLISHED','approval_granted':False,'scope':'finite explicit two local record receiver leaves at same direct i64 consumer; isolated compound diagnostic, not a commit token, not arbitrary data causation or global uniqueness'}
  save(out/'standard-locked-paired-connection-diagnosis.json',rep);return rep,0
 finally:ws.close()
