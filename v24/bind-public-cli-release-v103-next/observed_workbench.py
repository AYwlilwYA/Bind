"""Common public read-only workbench: actual graph, target, prediction and
verified-candidate layers. No execution, approval, source edits or provider."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,importlib.util
from occurrence_graph import canon,sha,need,reach_ids
from observation_io import get,ref,jfile,ro,rows,rawsha
import durable_observations,ordinary_observations
import flow_evidence,goal_alignment_view
HERE=Path(__file__).resolve().parent
OPTIONAL_SHA='2281e48a98bb41386515ca44c2decb76f11946c89b603242f33a7d08b8969661'
def load_optional():
 p=HERE/'observed_alignment.py'
 need(rawsha(p)==OPTIONAL_SHA,'optional independent alignment component changed')
 s=importlib.util.spec_from_file_location('_bind_observed_optional_alignment',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def prediction(r,e):
 if 'prediction'not in r:return None
 x=get(r['prediction']);pm_path,pm_sha=ref(r['prediction_pre_manifest']);m=jfile(pm_path,pm_sha)
 need(x['pre_observation_manifest_sha256']==pm_sha and x['scenario_sha256']==sha(e['actual_projection']['args']) and x['independent_goal_pin']==e['goal_pin'],'pre-run prediction scope differs')
 p=ro(pm_path.parent/'provider.sqlite',m['provider_sha256'])
 try:
  opening=int(p.execute("select value from settings where key='opening'").fetchone()[0]);amount=sum(z['amount']for z in rows(p,'select amount from effects order by seq'));avail=opening-amount
  need(x['actual_available_before_beta']==avail and x['capacity_margin']==avail-x['requested_beta']and x['beta_has_capacity']==(avail>=x['requested_beta']),'pre-run resource arithmetic differs')
  need(x['identity_matches']==(x['anticipated_provider_key']==x['required_provider_key']),'prior identity risk evidence differs')
  actual_delivery=[d for d in rows(p,'select id,due,acked from deliveries')if d['id']==x['actual_alpha_delivery_id']]
  need(len(actual_delivery)==1 and actual_delivery[0]['due']==x['actual_alpha_delivery_due'] and not actual_delivery[0]['acked'],'prior pending receipt witness differs')
 finally:p.close()
 return {'kind':'prior_frozen_conditional_prediction','prediction_sha256':r['prediction']['sha256'],'pre_manifest_sha256':pm_sha,
  'capacity_margin':x['capacity_margin'],'capacity':x['beta_has_capacity'],'identity_matches':x['identity_matches'],
  'source_scope':{'provider_source_sha256':x['provider_source_sha256'],'runtime_source_sha256':x['runtime_source_sha256']},
  'conditional_risk':x['conditional_prediction'],'scope':'checked against exact pre-execution committed provider snapshot; old worker scheduling risk applies only to old source; not an actual event or a new universal prediction'}
def analyze(r,components,recursive=False):
 alignment,_,_,causal,_,pins=components
 profile=r['profile']
 if profile=='durable-snapshot':g,e=durable_observations.load(r,load_optional())
 elif profile=='ordinary-trace':
  import role_refinement
  g,e=ordinary_observations.load(r,alignment,causal,role_refinement)
 else:raise ValueError('unsupported observation profile')
 expected={q['id']:(c,q)for c,rs in e['case']['observations'].items()for q in rs}
 items={x.get('occurrence'):x for x in e['alignment']['items']if x.get('occurrence')}
 roles={x['id']:x for x in e['target']['nodes']};leaves=[];relations=[]
 for ident,(c,q)in expected.items():
  x=items.get(ident,{});oid=e['mappings'].get(ident)
  leaves.append({'id':ident,'channel':c,'role_id':q['role_id'],'label':roles[q['role_id']]['role'],'status':x.get('status','unknown'),
    'expected':q['value'],'has_actual':'actual'in x,'actual':x.get('actual'),'actual_occurrence':oid,
    'observation_fact':e['observed_facts'].get(c),'reason':x.get('reason','actual occurrence or observation unavailable')})
 for edge in e['alignment']['edges']:
  a=e['mappings'].get(edge['from']);b=e['mappings'].get(edge['to'])
  path=reach_ids(g,a,b)if a and b else {'status':'unknown','reason':'one or both target leaves lack exact occurrence identity'}
  relations.append({**edge,'actual_causal_support':path,'scope':'existing independent relation and separately observed causal path; no relation promotion from value match'})
 pred=prediction(r,e)if profile=='durable-snapshot' else {'kind':'existing_static_actual_overlay','evidence':e['observed_facts'].get('static_actual_branch_overlay'),'scope':'old static/actual overlay retained; no new prediction from the observations'}
 diagnosis=[]
 if e['alignment']['status']=='conflict':
  for z in leaves:
   if z['status']in ('conflict','missing','extra'):diagnosis.append({'kind':'independent_observation_deviation','channel':z['channel'],'expected':z['expected'],'actual':z['actual'],'actual_occurrence':z['actual_occurrence'],'reason':z['reason'],'repair':'unknown until uniquely justified'})
 if profile=='durable-snapshot':
  for delivery,x in e['authorization'].items():
   if not x['authorized']:
    diagnosis.append({'kind':'actual_receipt_identity_conflict','delivery_id':delivery,'intent_id':x['intent_id'],'expected_key':x['expected_key'],'observed_key':x['asserted_key'],'actual_event_id':x['event_id'],
      'repair':'no source/target edit inferred; review trusted provider binding and actual envelope; do not confirm or resubmit an unverified operation'})
  if not e['complete_horizon']:diagnosis.append({'kind':'actual_run_progress_incomplete','returncode':e['execution_rc'],'actual_clock':e['actual_clock'],'scope':'later terminal/result unknown, not complete missing or external failure'})
  for z in g['unknown_links']:
   if 'operation still unknown' in z['reason']:diagnosis.append({'kind':'business_outcome_unknown','root':z['root'],'operation_key':z['operation_key'],'repair':'no terminal or new external dispatch inferred'})
 candidate=None
 if 'verified_candidate' in r:
  need(not recursive,'nested repair candidate reference forbidden')
  x=r['verified_candidate'];cr=get(x['request']);body=analyze(cr,components,True)
  a=body['view'];need(a['approved_goal_pin']==e['goal_pin'] and a['case_id']==e['case']['id'] and a['actual_input_sha256']==sha(e['actual_projection']['args']),'candidate scenario or target authority mismatch')
  need(a['graph']['checked_ir_sha256']==g['checked_ir_sha256']and a['graph']['program']==g['program'],'candidate changed checked business source/version')
  b=get(x['actual_build']);need(b['worker_sha256']==a['graph']['worker_sha256']and b['v20_worker_sha256']==g['worker_sha256']and b['actual_compiled']and len(b['objects_new'])==2,'candidate not exact built predecessor')
  lock=get(x['source_lock']);need(x['source_lock']['sha256']==b['source_lock_sha256'],'candidate build source lock differs')
  from observation_io import file
  p,h=ref(x['patch']);file(p,h);need(lock['files']['durability.cpp.diff']==h,'candidate patch differs from actually built source lock')
  for unit in ('durability','native_durability_worker'):
   need(b['actual_dependency_scan'][unit]['source_sha256']==lock['files']['src/'+unit+'.cpp'],'candidate actual object input source differs')
  need(e['alignment']['status']=='conflict'and a['overall_alignment_status']=='observed_match','no actual observed conflict→matched candidate')
  candidate={'status':'verified_existing_candidate_not_auto_generated_or_published','candidate_observation_sha256':x['request']['sha256'],'old_worker_sha256':g['worker_sha256'],'new_worker_sha256':a['graph']['worker_sha256'],
   'source_patch_sha256':h,'actual_build_sha256':x['actual_build']['sha256'],'same_checked_program_and_independent_goal':True,
   'before':e['alignment']['status'],'after':a['overall_alignment_status'],
   'recommendation':'review already validated isolated worker profile; initialize a separately authorized compatible pair, never implicitly migrate existing journal or change the approved target',
   'scope':'one externally supplied actual candidate, verified against same finite independent scenario; not proof of unique possible edit or general liveness'}
 if not candidate and e['alignment']['status']=='conflict':diagnosis.append({'kind':'no_uniquely_verified_repair','status':'unknown','reason':'no exact same-target/same-scenario actual candidate provided'})
 view={'schema':'bind.observed-flow-workbench-v1','graph':g,'approved_goal_pin':e['goal_pin'],'case_id':e['case']['id'],'actual_input_sha256':sha(e['actual_projection']['args']),
 'overall_alignment_status':e['alignment']['status'],'value_counts':e['alignment']['counts'],'target_occurrences':leaves,'target_relations':relations,'observed_facts':e['observed_facts'],
 'prediction':pred,'diagnosis':diagnosis,'verified_repair_candidate':candidate,'component_hashes':pins,
 'scope':'shared read-only workbench for retained actual execution evidence; observed graph, static/prior prediction, independent finite goal and candidate layers remain distinct'}
 return {'view':view,'alignment':e['alignment'],'observation':e}
def dot(view):
 # Reuse existing goal-alignment workbench palette/escaping/identity labels;
 # new actual streams have true locators rather than fabricated trace seq.
 q=goal_alignment_view.q;nid=goal_alignment_view.nid;colors=goal_alignment_view.colors;preview=goal_alignment_view.preview
 g=view['graph'];nodes={n['id']:n for n in g['occurrences']};limit=72
 selected=set()
 for x in view['target_occurrences']:
  if x['actual_occurrence']:selected.add(x['actual_occurrence'])
 for x in view['target_relations']:
  for y in x['actual_causal_support'].get('witness',[]):selected.update((y['from'],y['to']))
 # Focus on independent role anchors, actual witnessed paths, and precise
 # durable deviations. Retain full graph JSON; display omission explicit.
 if g['profile']!='ordinary-actual-vm-trace':
  risk={n['id']for n in g['occurrences']if n.get('authorized')is False or n.get('code') or n['kind'] in ('actual_operation_resolution','authorized_terminal_assertion')}
  selected.update(risk)
  # One layer of exact evidence relations explains the selected risks, not a
  # new causal closure asserted by the renderer.
  seed=set(selected)
  for e in g['causal_edges']+g['relations_not_strict_causality']:
   if len(selected)>=limit:break
   if e['from']in seed or e['to']in seed:selected.update((e['from'],e['to']))
 # If only a failed run and missing target leaves remain, still show its
 # finite actual records instead of an empty diagram. Full graph retained.
 if not selected:
  selected.update(n['id']for n in g['occurrences'][:limit])
 view['presentation']={'displayed_occurrences':len(selected),'omitted_occurrences':len(nodes)-len(selected),'scope':'focus projection only; complete observed graph JSON remains available'}
 lines=['digraph ObservedFlow {','graph [rankdir=TB,labelloc=t,bgcolor="white",label='+q('Independent goal / actual occurrence evidence | '+view['case_id']+' | '+view['overall_alignment_status'])+'];','node [shape=box,style="rounded,filled",fontname="Helvetica",fontsize=10];','edge [fontname="Helvetica",fontsize=8];','subgraph cluster_target {label="Independent expected roles (not execution)"; color="#a5b5c7";']
 for t in view['target_occurrences']:
  fill,border,st=colors(t['status']);val=preview(t['expected'],54);actual=preview(t['actual'],54)if t['has_actual']else 'unknown'
  lines.append(q(nid('T',t['id']))+' [label='+q(t['channel']+'\nexpected '+val+'\nobserved '+actual+'\n'+st)+',fillcolor='+q(fill)+',color='+q(border)+'];')
 for t in view['target_relations']:
  _,col,st=colors(t['status']);lines.append(q(nid('T',t['from']))+' -> '+q(nid('T',t['to']))+' [label='+q(t['kind']+' / '+st)+',color='+q(col)+',constraint=false];')
 # Invisible layout rails only for target cards, NOT actual occurrences.
 # This is requirement-card presentation order, not a causal assertion.
 target_layout=[q(nid('T',t['id']))for t in view['target_occurrences']]
 if len(target_layout)>1:lines.append(' -> '.join(target_layout)+' [style=invis,weight=5];')
 lines+=['}','subgraph cluster_actual {label='+q('Actual retained occurrences and exact identities; visual omission '+str(len(nodes)-len(selected)))+'; color="#8199b4";']
 for i,n in nodes.items():
  if i not in selected:continue
  label=n['label'];loc=n.get('identity')
  label+='\n'+n['stream']+' / '+preview(loc,46)
  if n.get('root') is not None:label+='\nroot '+str(n['root'])
  if n.get('code'):label+='\n'+n['code']
  status='conflict'if n.get('authorized') is False or n.get('code')=='E_PROVIDER' else 'observed_happens_before'
  fill,border,_=colors(status)
  lines.append(q(nid('A',i))+' [label='+q(label)+',tooltip='+q(preview(n,800))+',fillcolor='+q(fill)+',color='+q(border)+'];')
 for k in ('causal_edges','relations_not_strict_causality'):
  for x in g[k]:
   if x['from']not in selected or x['to']not in selected:continue
   relation=k!='causal_edges';lines.append(q(nid('A',x['from']))+' -> '+q(nid('A',x['to']))+' [label='+q(x['kind']+(' (association/order only)'if relation else ''))+',style='+q('dashed'if relation else 'solid')+',color='+q('#87929d'if relation else '#4e7795')+'];')
 lines+=['}','"UnknownEvidence" [label="Unmapped or aggregate evidence\nunknown is not absent",shape=note,fillcolor="#e9ecef"];']
 fact_layout=[]
 for t in view['target_occurrences']:
  oid=t['actual_occurrence'];_,col,_=colors(t['status'])
  if oid and oid in selected:lines.append(q(nid('T',t['id']))+' -> '+q(nid('A',oid))+' [style=dotted,constraint=false,color='+q(col)+',label="exact observed binding"];')
  elif t['observation_fact']:
   fid=nid('F',t['id']);fact_layout.append(q(fid));lines.append(q(fid)+' [label='+q('Observation fact, not event\n'+preview(t['observation_fact'],100))+',shape=note,fillcolor="#eff3f7"];')
   lines.append(q(nid('T',t['id']))+' -> '+q(fid)+' [style=dotted,constraint=false,color='+q(col)+'];')
  else:lines.append(q(nid('T',t['id']))+' -> "UnknownEvidence" [style=dashed,constraint=false,color="#76818b"];')
 if len(fact_layout)>1:lines.append(' -> '.join(fact_layout)+' [style=invis,weight=5];')
 lines.append('subgraph cluster_guidance {label="Separate prediction / deviation / candidate layer (not actual events)"; color="#c5aa7e";')
 note_layout=[]
 if view.get('prediction'):
  x=view['prediction'];label=('Prior conditional risk\nmargin '+str(x.get('capacity_margin'))+'\n'+preview(x.get('conditional_risk',x.get('evidence')),125))
  note_layout.append('"PredictionNote"');lines.append('"PredictionNote" [shape=note,fillcolor="#fff1d9",label='+q(label)+'];')
 for i,x in enumerate(view['diagnosis'][:8]):
  note_layout.append(q('Diagnosis'+str(i)));lines.append(q('Diagnosis'+str(i))+' [shape=note,fillcolor="#fff0e7",label='+q(x['kind']+'\n'+preview(x,100))+'];')
 if view.get('verified_repair_candidate'):
  x=view['verified_repair_candidate'];note_layout.append('"CandidateNote"');lines.append('"CandidateNote" [shape=note,fillcolor="#e5f3e7",label='+q('Existing verified candidate (not automatic edit)\n'+x['before']+' → '+x['after']+'\nSame independent goal; no migration')+'];')
 if len(note_layout)>1:lines.append(' -> '.join(note_layout)+' [style=invis,weight=5];')
 lines.extend(['}','}'])
 return ('\n'.join(lines)+'\n').encode()
def register(sub):
 p=sub.add_parser('evidence-flow',help='common read-only actual occurrence, independent goal and prediction/candidate workbench')
 p.add_argument('--request-file',type=Path,required=True);p.add_argument('--request-sha256',required=True);p.add_argument('--output-dir',type=Path,required=True)
 p.add_argument('--reach-from');p.add_argument('--reach-to')
def invoke(a):
 try:
  r=jfile(a.request_file,a.request_sha256);need(r['schema']=='bind.observed-workbench-request-v1','invalid workbench request')
  components=flow_evidence.components();x=analyze(r,components);v=x['view'];p=a.output_dir
  need(not p.exists(),'new output directory required')
  need(bool(a.reach_from)==bool(a.reach_to),'choose both exact occurrence IDs for reach query')
  if a.reach_from:v['reach_query']=reach_ids(v['graph'],a.reach_from,a.reach_to)
  rendered_dot=dot(v)
  files={'alignment-view.json':canon(v),'causal.json':canon(v['graph']),'target-actual-alignment.json':canon(x['alignment']),'alignment.dot':rendered_dot}
  graphviz=shutil.which('dot')
  if graphviz:
   q=subprocess.run([graphviz,'-Tsvg'],input=files['alignment.dot'],capture_output=True,timeout=30)
   if q.returncode==0:files['alignment.svg']=q.stdout
  p.mkdir(exist_ok=False,parents=False)
  for n,b in files.items():
   with (p/n).open('xb')as f:f.write(b)
  manifest={'schema':'bind.observed-workbench-collection-v1','request_sha256':a.request_sha256,'files':{n:hashlib.sha256(b).hexdigest()for n,b in files.items()},'scope':'read-only actual evidence workbench, no authority edits or execution'}
  (p/'manifest.json').write_bytes(canon(manifest))
  return {'ok':True,'value':{'alignment_status':v['overall_alignment_status'],'case_id':v['case_id'],'graph_occurrences':len(v['graph']['occurrences']),'causal_edges':len(v['graph']['causal_edges']),'noncausal_relations':len(v['graph']['relations_not_strict_causality']),
   'candidate':v['verified_repair_candidate'],'diagnosis':v['diagnosis'],'manifest_sha256':rawsha(p/'manifest.json'),'output_dir':str(p),'rendered_svg':'alignment.svg'in files,'reach_query':v.get('reach_query'),'presentation':v['presentation']}},0
 except (ValueError,KeyError,TypeError,OSError)as e:
  return {'ok':False,'code':'E_OBSERVED_EVIDENCE','error':str(e)},1
