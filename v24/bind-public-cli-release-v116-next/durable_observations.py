"""Adapter of the verified local-synthetic durable journal protocols.
No actual payment/provider execution, no business graph names in selectors."""
from pathlib import Path
from occurrence_graph import Graph,need,sha,canon,reach_ids
from observation_io import get,ref,jfile,ro,rows,one,parse,rawsha,file
WORKER_PROFILES={'1d196d84b2d0782e7fabf9b1eb95c0107480e7016d73691ce5c976b4b22657a6':'bind.durable.checked-v1','ffd61069b902adb87f66d0e5a2cddf1a5e739478ca79931470da7ee5cc7e0e3e':'bind.durable.checked-v2'}
def decode(x):return parse(x)
def bind_identity(x):return (x['root'],x['op_key'])
def load(request,alignment):
 mpath,msha=ref(request['manifest']);m=jfile(mpath,msha);d=mpath.parent
 need(m.get('schema')in ('bind.durable.checked-v2-observation-v1','bind.durable.checked-multi-observation-v1'),'unsupported durable observation')
 worker=m['worker_sha256'];profile=WORKER_PROFILES.get(worker);need(profile is not None,'unverified worker profile')
 cat=get(request['catalog']);need(request['catalog']['sha256']==m['catalog_sha256'],'catalog authority mismatch')
 ident=m.get('program_version',m.get('version'));v=one([x['version']for x in cat['versions']if x['id']==ident],'exact checked version absent')
 need(sha(v)==ident and v['checked_ir_sha256']==m['checked_ir_sha256']and v['goal_pin']==m['runtime_goal_pin'],'pinned source/IR/GoalPin mismatch')
 import hashlib
 need(hashlib.sha256(v['source_json'].encode()).hexdigest()==v['source_raw_sha256'] and sha(parse(v['source_json']))==v['source_sha256'] and
      hashlib.sha256(v['checked_ir_json'].encode()).hexdigest()==v['checked_ir_raw_sha256'] and sha(parse(v['checked_ir_json']))==v['checked_ir_sha256'],'catalog source/IR bytes differ')

 target_view=get(request['target']);target=target_view['object'];pin=target_view['pin'];need(pin==m['independent_goal_pin']and sha(target)==pin['approved_sha256']and sha(target_view['payload'])==target['authority']['policy_sha256'],'independent GoalPin mismatch')
 scenario=get(request['scenario']);case=one([x for x in target['cases']if x['id']==request['case_id']and x['input_sha256']==sha(scenario)],'actual scenario not independently specified')
 if 'scenario_sha256'in m:need(m['scenario_sha256']==sha(scenario),'scenario differs')
 init=get(request['initialize_execution']);run=get(request['run_execution'])
 # Caller-pinned exact actual execution command receipts, not rounded inputs.
 # Verify explicit same plan/start bindings supplied by scenario metadata.
 need(init.get('commands')==request['expected_initialize_commands'],'actual scenario initialization differs from host binding')
 # Legacy finite synthetic scenario schema is explicit, not a generic guess
 # about external roles. The exact case input is independently pinned. Check
 # its whole known host plan/start transport, not only the caller's labels.
 need(set(scenario)=={'schema','provider','opening','alpha_plan','beta_plan','beta_override','alpha_amount','beta_amount','alpha_start','beta_start','horizon','scope'} and scenario['schema']=='bind.synthetic-durable-scenario-v1'and scenario['provider']=='local-synthetic-charge-v1','unsupported durable scenario binding schema')
 def state(role,amount):return {'key':role,'params':{'amount':amount,'currency':'CNY'},'replaySafe':True,'timer_error':False}
 expected=[{'op':'plan','key':'alpha','entries':scenario['alpha_plan']},{'op':'plan','key':'beta','entries':scenario['beta_plan'],'override_receipt':scenario['beta_override']},
 {'op':'publish_checked','version':ident,'expected_head':None},{'op':'start','root':'alpha','state':state('alpha',scenario['alpha_amount'])},
 {'op':'run','until':scenario['beta_start']},{'op':'start','root':'beta','state':state('beta',scenario['beta_amount'])}]
 need(scenario['alpha_start']==0 and init.get('commands')==expected,'actual command inputs do not reconstruct the independent legacy synthetic case')

 need(init['argv'][0]==run['argv'][0] and '--catalog-sha256'in run['argv']and run['argv'][run['argv'].index('--catalog-sha256')+1]==m['catalog_sha256'],'actual execution binding mismatch')
 horizon=request['horizon'];need(horizon==scenario['horizon'] and type(horizon)is int and horizon>=0 and '--until'in run['argv']and run['argv'][run['argv'].index('--until')+1]==str(horizon),'actual requested horizon differs')
 rc=run.get('rc',run.get('returncode'));need(type(rc)is int,'missing actual execution result')
 report=jfile(d/'report.json',m['report_sha256'])
 jpath,pPath=d/'journal.sqlite',d/'provider.sqlite'
 j,p=ro(jpath,m['journal_sha256']),ro(pPath,m['provider_sha256'])
 program={'authority_scope':'immutable_checked_durable_version','version_id':ident,'revision':v['revision'],'source_sha256':v['source_sha256'],'source_raw_sha256':v['source_raw_sha256'],'runtime_goal_pin':v['goal_pin'],'catalog_sha256':m['catalog_sha256']}
 graph=Graph(profile,msha,program,v['checked_ir_sha256'])
 try:
  meta={x['k']:x['v']for x in rows(j,'select * from metadata')};settings={x['key']:x['value']for x in rows(p,'select * from settings')}
  need(meta['profile']==settings['durable_profile']==profile and meta['pair_id']==settings['pair_id']==cat['pair_id'] and meta['pair_instance']==settings['pair_instance'],'paired database identity differs')
  pub=one(rows(j,'select * from published_versions where id=?',(ident,)),'published version absent')
  need(pub['checked_ir_sha256']==v['checked_ir_sha256'] and decode(pub['goal_pin'])==v['goal_pin'] and pub['source_sha256']==v['source_sha256'],'published immutable authority differs')
  now=int(meta['now']);need(report['now']==now,'reported actual clock differs')
  complete=rc==0 and now==horizon
  operation_rows=rows(j,'select * from operations order by root,op_key');ops={bind_identity(x):x for x in operation_rows};need(len(ops)==len(operation_rows),'duplicate operation')
  roots={x['id']:x for x in rows(j,'select * from roots')}
  inbox={x['id']:x for x in rows(j,'select * from inbox order by seq')}
  acts=rows(j,'select rowid as activation_rowid,* from activation_receipts order by rowid')
  actnodes={};endnodes={};commands={};previous={}
  # Only actual event processing within same observed root. rowid here is
  # journal insertion order, not global semantics or direct state read-from.
  def committed(e):
   key=e['id'];n=graph.add('journal.inbox',key,'inbox_record',e['kind']+' | '+e['status'],root=e['root'],inbox_seq=e['seq'],due=e['due'],source=e['source'])
   end=None
   if e['status']!='pending':end=graph.add('journal.event_completion',key,'journal_event_completion','event '+e['status'],root=e['root'],actual_processed_at=e['processed_at'])
   return n,end
  inbox_nodes={k:committed(x)for k,x in inbox.items()}
  for a in acts:
   e=inbox[a['event_id']];need(e['root']==a['root']and e['status']=='consumed'and a['version']==ident and a['checked_ir_sha256']==v['checked_ir_sha256']and decode(a['goal_pin'])==v['goal_pin'],'activation not exact consumed pinned event')
   x=graph.add('journal.activation',a['event_id'],'actual_vm_decision','checked VM decision · '+str(a['steps'])+' dispatches',root=a['root'],version=ident,decision_sha256=a['decision_sha256'],activation_rowid=a['activation_rowid'])
   actnodes[a['event_id']]=x;en,end=inbox_nodes[a['event_id']];need(end is not None,'activation completion missing')
   graph.link(en,x,'event_consumed_by_activation',identity=a['event_id'])
   graph.link(x,end,'activation_commits_event',identity=a['event_id'],scope='one actual event transaction')
   if a['root']in previous:graph.link(previous[a['root']],x,'same_root_activation_order',root=a['root'],basis='observed committed same-root activation journal order, not direct state/value dependence')
   previous[a['root']]=end;endnodes[a['event_id']]=end
  def origin(kind,node,origin):
   e=origin['event_id'];ordinal=origin['command_ordinal'];need(e in actnodes and origin['root']==inbox[e]['root'] and type(ordinal)is int and ordinal>=0,'invalid exact event command origin')
   graph.link(actnodes[e],node,'actual_command_origin',event_id=e,command_ordinal=ordinal,command_kind=kind)
   graph.link(node,endnodes[e],'command_before_event_commit',event_id=e,scope='same actual local transaction')
   c=commands.setdefault(e,{})
   need(ordinal not in c,'duplicate command ordinal');c[ordinal]=node
  intents={x['id']:x for x in rows(j,'select * from intents')};inn={}
  iorig={x['intent']:x for x in rows(j,'select * from intent_origins')}if profile.endswith('v2')else {}
  for key,x in intents.items():
   need(bind_identity(x)in ops and ops[bind_identity(x)]['version']==ident,'intent operation identity mismatch')
   node=graph.add('journal.intent',key,'registered_intent','intent '+x['status'],root=x['root'],operation_key=x['op_key'],endpoint=x['endpoint'],payload_sha256=sha(decode(x['payload'])))
   inn[key]=node
   if key in iorig:
    o=iorig[key];need(o['root']==x['root']and o['version']==ident,'intent origin differs');origin('dispatch',node,o)
   else:graph.note(node,'intent origin event/ordinal absent in older evidence; no string-prefix guess')
  attempts=rows(j,'select * from dispatch_attempts order by seq')if profile.endswith('v2')else []
  starts={};finish={};by_intent={};attempt_by_seq={a['seq']:a for a in attempts}
  for a in attempts:
   key=a['intent'];need(key in inn,'attempt intent absent')
   status=a['status'];nodes=[]
   if status in ('start_recorded','interrupted_unacknowledged','submission_unknown','accepted_return'):
    sn=graph.add('journal.dispatch_start',a['seq'],'submission_start_marker','durable start marker (possible call)',root=intents[key]['root'],intent_id=key,attempt_seq=a['seq'])
    starts[a['seq']]=sn;by_intent.setdefault(key,[]).append(sn);graph.link(inn[key],sn,'intent_authorizes_attempt_marker',intent_id=key,attempt_seq=a['seq'])
   if a['finished']is not None:
    fn=graph.add('journal.dispatch_disposition',a['seq'],'submission_disposition',status,root=intents[key]['root'],intent_id=key,attempt_seq=a['seq'],code=a['code'])
    finish[a['seq']]=fn;graph.link(starts.get(a['seq'],inn[key]),fn,'actual_attempt_disposition',status=status,attempt_seq=a['seq'])
    if a['blocking_attempt']is not None:
     prior=attempt_by_seq[a['blocking_attempt']];need(bind_identity(intents[prior['intent']])==bind_identity(intents[key]),'blocked attempt belongs to another operation')
     pn=finish.get(prior['seq'],starts.get(prior['seq']));need(pn is not None,'blocking evidence missing')
     graph.link(pn,fn,'blocked_by_exact_prior_submission_evidence',blocking_attempt=prior['seq'],blocked_attempt=a['seq'],operation_key=intents[key]['op_key'])
  # Actual provider request and effect/delivery records; no artificial
  # order among rows in the same provider SQL publication.
  requests={x['id']:x for x in rows(p,'select * from requests')};rn={}
  for k,x in requests.items():
   i=intents[k];need(x['key']==i['op_key']and x['endpoint']==i['endpoint']and decode(x['payload'])==decode(i['payload']),'provider request binding differs')
   n=graph.add('provider.request',k,'actual_provider_request','provider request',root=i['root'],intent_id=k,operation_key=i['op_key']);rn[k]=n
   graph.link(inn[k],n,'exact_transport_identity',intent_id=k,key=i['op_key'])
   ss=by_intent.get(k,[])
   if len(ss)==1:graph.link(ss[0],n,'unique_recorded_marker_for_actual_request',intent_id=k)
   elif len(ss)!=1:graph.note(n,'specific generating start marker unknown (legacy or exact-ID replay)',candidate_markers=ss)
   for a in attempts:
    if a['intent']==k and a['status']=='accepted_return':graph.link(n,finish[a['seq']],'provider_record_precedes_accepted_return',intent_id=k)
  effectnodes=[];effects=rows(p,'select * from effects order by seq')
  for x in effects:
   rq=requests[x['request']];need(rq['key']==x['key']and decode(rq['payload'])==decode(x['payload']),'effect origin differs')
   n=graph.add('provider.effect',x['seq'],'committed_resource_effect','committed resource effect',root=intents[x['request']]['root'],effect_seq=x['seq'],amount=x['amount'],request_id=x['request'])
   effectnodes.append(n);graph.link(rn[x['request']],n,'same_provider_transaction_request_effect',association=True,request_id=x['request'])
  for x,y in zip(effectnodes,effectnodes[1:]):graph.link(x,y,'observed_resource_ledger_order',association=True,basis='same provider effect seq only; not cross-operation causal necessity')
  deliveries={x['id']:x for x in rows(p,'select * from deliveries')};delnodes={}
  for k,x in deliveries.items():
   e=decode(x['receipt']);need(e['delivery_id']==k and e['intent_id']in requests,'provider delivery origin missing')
   i=intents[e['intent_id']]
   n=graph.add('provider.delivery',k,'provider_receipt_record','provider receipt record',root=i['root'],delivery_id=k,intent_id=e['intent_id'],asserted_key=e['operation_key'],due=x['due'],acked=bool(x['acked']));delnodes[k]=n
   graph.link(rn[e['intent_id']],n,'provider_receipt_for_request',association=True,intent_id=e['intent_id'],basis='same provider transaction; recorded due is not arrival')
   graph.link(inn[e['intent_id']],n,'intent_before_related_provider_delivery',intent_id=e['intent_id'],basis='exact registered intent committed before external provider publication; no separate request/receipt transaction claim')
  rec=rows(j,'select * from receipts');receipts={r['id']:r for r in rec};recnodes={};authorization={}
  for r in rec:
   k=r['id'];need(k in delnodes and decode(r['envelope'])==decode(deliveries[k]['receipt']),'provider/local receipt bytes differ')
   raw=decode(r['envelope']);i=intents[raw['intent_id']];need(r['intent']==i['id']and r['root']==i['root'],'receipt intent/root mismatch')
   e=one([x for x in inbox.values()if x['source']=='receipt'and decode(x['payload']).get('delivery_id')==k],'receipt inbox identity ambiguous/missing')
   augmented=decode(e['payload'])
   auth=raw['endpoint']==i['endpoint']and raw['operation_key']==i['op_key']and decode(i['payload'])==raw['payload']
   need(augmented['authorized']==auth and augmented['intent_id']==i['id']and e['root']==i['root'],'receipt authorization evidence differs')
   n=graph.add('journal.receipt',k,'journal_receipt','authorized receipt'if auth else 'receipt authorization rejected',root=i['root'],delivery_id=k,authorized=auth,expected_key=i['op_key'],asserted_key=raw['operation_key'],status=r['status'])
   recnodes[k]=n;authorization[k]={'authorized':auth,'intent_id':i['id'],'expected_key':i['op_key'],'asserted_key':raw['operation_key'],'event_id':e['id']}
   graph.link(delnodes[k],n,'provider_delivery_durably_ingested',delivery_id=k)
   graph.link(delnodes[k],inbox_nodes[e['id']][0],'exact_delivery_to_inbox',delivery_id=k,event_id=e['id'])
   graph.link(n,inbox_nodes[e['id']][0],'receipt_and_inbox_same_local_commit',association=True,delivery_id=k)
  claimnodes={}
  for c in rows(j,'select * from terminal_claims'):
   k=c['delivery_id'];need(k in recnodes and authorization[k]['authorized']and ops[bind_identity(c)]['version']==ident,'claim identity differs')
   raw=decode(receipts[k]['envelope'])
   need(raw['terminal']is True and decode(c['assertion'])=={k:raw[k]for k in ('endpoint','operation_key','payload','receipt_id','terminal','success','outcome','result')},'claim assertion differs')
   n=graph.add('journal.terminal_claim',k,'authorized_terminal_assertion','terminal assertion (not yet business resolution)',root=c['root'],operation_key=c['op_key'],delivery_id=k,claim_identity=decode(c['identity']))
   claimnodes[k]=n;graph.link(delnodes[k],n,'provider_assertion_ingested',delivery_id=k)
   graph.link(recnodes[k],n,'receipt_claim_same_local_commit',association=True,delivery_id=k)
  resolutions=rows(j,'select * from operation_resolutions order by rowid')if profile.endswith('v2')else []
  resnodes={}
  for z in resolutions:
   k=z['delivery_id'];need(k in claimnodes and authorization[k]['event_id']==z['event_id'] and z['version']==ident and z['op_key']==authorization[k]['expected_key'],'resolution evidence identity differs')
   n=graph.add('journal.resolution',[z['event_id'],z['command_ordinal']],'actual_operation_resolution','operation '+z['applied_status'],root=z['root'],operation_key=z['op_key'],delivery_id=k,event_id=z['event_id'],command_ordinal=z['command_ordinal'],receipt_id=z['receipt_id'])
   origin('resolve',n,z);graph.link(claimnodes[k],n,'exact_authorized_claim_resolved',delivery_id=k,event_id=z['event_id'])
   resnodes.setdefault(bind_identity(z),[]).append(n)
  outputs=rows(j,'select * from outputs order by seq')
  oo={x['seq']:x for x in rows(j,'select * from output_origins')}if profile.endswith('v2')else {};on={}
  for x in outputs:
   z=oo.get(x['seq'])
   n=graph.add('journal.output',x['seq'],'business_output',x['name'],root=x['root'],output_seq=x['seq'],name=x['name'],value_sha256=sha(decode(x['value'])),actual_clock=x['time'])
   on[x['seq']]=n
   if z:
    need(z['root']==x['root'],'output origin root differs');origin('emit',n,z)
   else:graph.note(n,'actual output origin absent in older profile; no occurrence inferred from time or value')
  for e,x in commands.items():
   ids=sorted(x)
   for a,b in zip(ids,ids[1:]):graph.link(x[a],x[b],'actual_same_event_command_order',event_id=e,from_ordinal=a,to_ordinal=b,scope='ordered commands, shared durable event commit')
  # Current operation status is a snapshot fact, not automatically a terminal
  # occurrence. Unspecified future completion and missing origins stay unknown.
  for key,o in ops.items():
   if o['status']=='unknown':graph.note(None,'operation still unknown at this observation',root=key[0],operation_key=key[1])
   elif not resnodes.get(key):graph.note(None,'terminal status has no direct resolution-origin row in retained profile',root=key[0],operation_key=key[1])
  for k,n in delnodes.items():
   if k not in recnodes:graph.note(n,'provider receipt exists, not yet observed ingested in this journal snapshot')
  # Reuse ordinary checked Bind aggregate resource receipt (already executed
  # by the frozen actual verifier). Aggregate is not a made-up event.
  res=get(request['resource_receipt']);args=get(request['resource_args'])
  need(res['ok']and res['effect_mask']==0 and res['independent_transport_verified'] and res['source_sha256']==request['resource_source_sha256'],'invalid recorded pure relation')
  need(args['opening']==int(settings['opening'])and args['debits']==[x['amount']for x in effects]and args['reported_remaining']==report['results'][-1]['balance'],'resource predicate input differs from raw evidence')
  rvalue=res['value']
  # Independent check of this already-fixed plain resource relation over
  # observed provider ledger prefix; not running a second interpreter.
  remain=args['opening'];minimum=remain;valid=remain>=0
  for amt in args['debits']:valid=valid and amt>=0;remain-=amt;minimum=min(minimum,remain)
  expected_resource={'capacity':args['requested']>=0 and remain>=args['requested'],'conserved':valid and remain==args['reported_remaining'],'consumed':sum(args['debits']),'margin':remain-args['requested'],'minimum':minimum,'nonnegative':valid and minimum>=0,'remaining':remain}
  need(rvalue==expected_resource and args['opening']==scenario['opening']and args['requested']==scenario['beta_amount'],'recorded pure relation disagrees with independent observed ledger check')
  projection={'args':scenario};complete_channels=set();mapping={};order={};observed_facts={}
  def put(path,value):
   dst=projection
   for k in path[:-1]:need(type(k)is str,'unsupported observation path');dst=dst.setdefault(k,{})
   need(path and type(path[-1])is str,'unsupported observation path');dst[path[-1]]=value
  channels={x['id']:x for x in target['channels']}
  # Explicit stable selectors are view evidence bindings, never approval.
  need(set(request['bindings'])==set(channels),'exact all-channel selector map required')
  for k,b in request['bindings'].items():
   spec=channels[k];expected=case['observations'].get(k)
   if expected is None:continue
   kind=b['kind'];val=None;known=False;ids=[]
   if kind=='horizon_complete':val=complete;known=True;observed_facts[k]={'kind':'actual_run_result','rc':rc,'actual_now':now,'requested_horizon':horizon}
   elif kind=='resource_result':
    if b.get('requires_horizon',False)and not complete:continue
    val=rvalue[b['field']];known=True;ids=effectnodes;observed_facts[k]={'kind':'actual_pure_aggregate','receipt_sha256':request['resource_receipt']['sha256'],'args_sha256':request['resource_args']['sha256'],'field':b['field'],'effect_occurrences':ids}
   elif complete and kind=='operation_status':
    chosen=ops.get((b['root'],b['operation_key']))
    if chosen:val=chosen['status'];known=True;ids=resnodes.get((b['root'],b['operation_key']),[]);observed_facts[k]={'kind':'operation_snapshot','status':val,'root':b['root'],'key':b['operation_key']}
   elif complete and kind=='resolution_witness':
    chosen=ops.get((b['root'],b['operation_key']))
    if chosen and profile.endswith('v2'):ids=resnodes.get((b['root'],b['operation_key']),[]);val=bool(ids);known=True
    elif chosen and chosen['status']=='unknown':val=False;known=True
   elif complete and kind=='output_name':
    xs=[x for x in outputs if x['root']==b['root'] and (x['name']==b['name'] if 'name'in b else x['name'].startswith(b['prefix']))]
    if len(xs)==1:val=xs[0]['name'];known=True;ids=[on[xs[0]['seq']]];order[expected[0]['id']]={'stream':m['journal_sha256'],'seq':xs[0]['seq']}
    elif not xs:complete_channels.add(k)
   if known:
    put(spec['path'],val);complete_channels.add(k)
    if len(ids)==1 and kind!='resource_result':mapping[expected[0]['id']]=ids[0]
    elif ids:observed_facts.setdefault(k,{'kind':'multiple/aggregate actual supports','occurrences':ids})
  provenance={'manifest_sha256':msha,'program':program,'checked_ir_sha256':v['checked_ir_sha256'],'approved_goal_pin':pin}
  aligned=alignment.align_case(target,case['id'],projection,approved_target_sha256=pin['approved_sha256'],provenance=provenance,complete_channels=complete_channels,actual_order=order)
  g=graph.report(complete_observed_horizon=complete,actual_now=now,requested_horizon=horizon,worker_sha256=worker,observation_manifest_sha256=msha)
  evidence={'target':target,'goal_pin':pin,'case':case,'alignment':aligned,'mappings':mapping,'observed_facts':observed_facts,'addressable':{'intent':inn,'provider_request':rn,'delivery':delnodes,'receipt':recnodes,'resolution':resnodes and [{'root':a,'operation_key':b,'occurrences':v}for (a,b),v in resnodes.items()] or [],'outputs':{str(k):v for k,v in on.items()}},
   'actual_projection':projection,'actual_clock':now,'complete_horizon':complete,'authorization':authorization,'resource_rule':rvalue,'execution_rc':rc,'operation_snapshot':operation_rows}
  # Complete comparison from exact frozen previously validated alignment,
  # if provided; not a trust source replacing the raw evidence projection.
  prior=get(request['prior_alignment']);old=prior['alignment'];need(old['status']==aligned['status']and old['counts']==aligned['counts'],'read-only rederived target comparison differs')
  return g,evidence
 finally:
  j.close();p.close();need(rawsha(jpath)==m['journal_sha256']and rawsha(pPath)==m['provider_sha256'],'snapshot changed during observation')
