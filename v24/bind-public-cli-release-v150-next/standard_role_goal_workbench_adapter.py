"""Read-only archive viewer for the existing role retained-decision workflow.
Revalidates exact already executed receipts; no rerun, goal mutation, repair
authority, source reconstruction or full-dispatch/producer provenance claim.
"""
import json,hashlib,zipfile,collections
from pathlib import Path
from experiments.object_view import need,sha,canon,Error
import standard_role_goal_workflow as role
import flow_view,flow_trace,typed_match_evidence as ev
from standard_goal_workflow import raw,read
SHA='b2a177db8685de64ba4e50f4c4018bfc3c5f2f381ae247a8c50b16d81b09001b'
def require_scope(ws,snap,cli):
 need(raw(role.__file__)==SHA,'E_ENGINE','exact existing role observation workflow required');return role.scope(ws,snap,cli)
class Archive:
 def __init__(self,archive,expected,snap,pin,policy,request,approved):
  self.path=Path(archive);self.expected=expected
  need(self.path.is_file()and self.path.stat().st_size<=128*1024*1024 and raw(self.path)==expected,'E_PIN','explicit exact role actual archive hash')
  self.snap=snap;self.pin=pin;self.policy=policy;self.req=request;self.ap=approved;self.roots={};self.rows={};self.summaries={};self.result=None
 def item(self,z,name,cap=8*1024*1024):
  try:m=z.getinfo('analysis-first/'+name)
  except KeyError:raise Error('E_PIN','required actual archive member missing')
  need(m.file_size<=cap,'E_RESOURCE','bounded actual archive member');return z.read(m)
 def obj(self,z,name,cap=8*1024*1024):return json.loads(self.item(z,name,cap))
 def transport(self,z,j,gate):
  p=f'accepted/root-{j}';receipt=self.obj(z,p+'/receipt.json');f=receipt['root'];need(f in gate['entries']and f not in self.roots,'E_PIN','unique archived actual root receipt')
  info=gate['entries'][f];sb=self.item(z,p+'/source.json');ib=self.item(z,p+'/checked-ir.json');doc=json.loads(sb);ir=json.loads(ib);s=sha(doc);h=sha(ir)
  need(receipt['source_sha256']==self.pin['source_sha256']and receipt['actual_revision']==self.pin['revision']and receipt['entry_graph_sha256']==gate['entry_graph_sha256']and receipt['derived_source_sha256']==s==info['transport_source_sha256']and receipt['checked_ir_sha256']==h==info['checked_ir_sha256']and ir['schema']==5,'E_PIN','archived role transport differs from current accepted root Gate')
  need(not ir['imports']and not ir.get('constraints')and not ir.get('atomic_regions')and all(not fn['effect_mask']and not fn['type_params']and not fn['may_pause']and not fn['requires_atomic']for fn in ir['functions']),'E_SCOPE','exact existing pure concrete role transport')
  fp={'store_id':None,'revision':'sha256:'+s,'snapshot_sha256':None,'source_sha256':s,'source_schema':doc['schema']};ck={'program':fp,'checked_ir_sha256':h,'checked_ir_raw_sha256':h,'source_sha256':s}
  g=flow_view.derive(doc,ir,fp,ck,detail='overview');t={'root':f,'ir':ir,'doc':doc,'h':h,'rev':self.pin['revision'],'derived_pin':fp,'graph':g,'raw_source':hashlib.sha256(sb).hexdigest(),'raw_ir':hashlib.sha256(ib).hexdigest()}
  self.roots[f]=t;self.rows[f]=[];return t
 def verify_case(self,z,p,t,args):
  res=[];root=t['root'];h=t['h'];s=t['derived_pin']['source_sha256'];rev=t['rev']
  for tag in ('fixed','observer'):
   for kind in ('source','ir'):
    r=self.obj(z,p+'/'+tag+'-'+kind+'.stdout')
    need(r.get('ok')and r['entry']==root and r['revision']==rev and r['checked_ir_sha256']==h and r['input_raw_sha256']==t['raw_source'if kind=='source'else'raw_ir'],'E_PIN','archived actual root source/IR/revision differs')
    need((kind=='source'and r['source_sha256']==s)or(kind=='ir'and r['checked_ir_raw_sha256']==h),'E_PIN','archived actual transport identity differs');res.append(r)
  from standard_goal_workflow import prior
  need(all(prior.outcome(x)==prior.outcome(res[0])for x in res),'E_EVIDENCE','archived actual four outcomes diverge')
  def projection(r):return {k:v for k,v in r['trace'].items()if k!='program'}
  need(all(projection(r)==projection(res[0])for r in res),'E_EVIDENCE','archived actual four retained streams differ')
  r=res[0];ov=flow_trace.overlay(t['graph'],t['ir'],{'program_pin':t['derived_pin'],'actual':r,'args_sha256':sha(args)})
  keep={k:v for k,v in ov.items()if k!='edge_annotations'};need(keep==self.obj(z,p+'/retained-verification.json'),'E_EVIDENCE','archived original retained verifier receipt differs')
  if not (ov['coverage_complete']and ov['event_stream_complete']and ov['typed_decision_coverage_complete']and not ov['projection_failures']):return {'status':'UNKNOWN','reason':'archived retained decision evidence incomplete','actual_value':r['value']}
  f=t['ir']['functions'][t['ir']['entry']];events=r['trace']['events'];rets=[e for e in events if e['kind']=='return'and e['definition']==root and e['context']==e['root_context']];need(len(rets)==1,'E_EVIDENCE','archived scalar root return differs')
  x=rets[0];i=f['code'][x['pc']];need(i['op']=='end'and i['path']==x['path']and x['exit']=='value'and ev.value(x['value'],f['returns'])==r['value'],'E_EVIDENCE','archived scalar root return differs')
  return {'status':'VERIFIED_RETAINED_DECISIONS','actual_value':r['value'],'steps':r['steps'],'events':events,'proof_scope':'retained branch/case decisions; no full instruction or producer identity proof'}
 def load(self):
  gate=self.snap['gate']['multi_entry'];cases=self.policy.doc['cases'];req=self.req;ap=self.ap
  with zipfile.ZipFile(self.path)as z:
   need(raw(self.path)==self.expected,'E_PIN','archive bytes changed')
   # The report is supporting archived observation, not a new approval.
   r=self.obj(z,'role-goal-workflow.json');f=r['selected_independent_goal_root'];need(r['program']==self.pin and r['publication']=='NOT_PUBLISHED'and f==ap['payload']['root_def_id']and r['original_gate_root_count']==len(gate['entries'])and r['original_gate_case_count']==len(cases),'E_PIN','archived original report does not bind current project/root/policy')
   view=self.obj(z,'goal-view.stdout')['value'];need(view['pin']==ap['pin']and view['object']==ap['object']and view['payload']==ap['payload']and req['approved_sha256']==ap['pin']['approved_sha256']and req['revision']==ap['pin']['approved_revision'],'E_PIN','archive independently approved target differs from current target')
   baseline=self.obj(z,'baseline/all-root-retained.json');need(len(baseline['cases'])==len(cases)and set(baseline['roots'])==set(gate['entries']),'E_PIN','archived root case catalog differs')
   for j in range(len(gate['entries'])):self.transport(z,j,gate)
   need(set(self.roots)==set(gate['entries']),'E_PIN','all original roots exact archive required')
   catalogs={f:role.catalog(self.snap,self.pin,t)for f,t in self.roots.items()}
   origin=read(Path(req['origin_preview']));need(raw(req['origin_preview'])==req['origin_preview_sha256']and origin['program']==self.pin and origin['document']==ap['payload']and origin['document_sha256']==sha(ap['payload'])and origin['preview_sha256']==sha({k:v for k,v in origin.items()if k!='preview_sha256'})and origin['approval_granted'] is False,'E_PIN','explicit exact original graph goal preview receipt')
   for ch in ap['payload']['channels']:need(len([q for q in catalogs[f]['choices']if q['selector']==ch['runtime_leaf']])==1,'E_STALE','archived approved selected stable branch unavailable')
   counters={r:collections.Counter()for r in self.roots}
   for j,c in enumerate(cases):
    f0=c['entry'];old=baseline['cases'][j];need(old['id']==c['id']and old['entry']==f0 and old['expected']==c['expected'],'E_PIN','archived original case identity differs')
    a=self.verify_case(z,f'baseline/gate-{j}',self.roots[f0],c['args']);need(a['status']==old['status']and a.get('actual_value')==old['actual_value'],'E_EVIDENCE','original archived retained result differs')
    if a['status']=='VERIFIED_RETAINED_DECISIONS':
     need(a['actual_value']==c['expected'],'E_EVIDENCE','archived original approved numeric result differs')
     counters[f0].update((q['definition'],q['pc'],q['path'],q['kind'],q['case']if q['kind']=='match'else q['condition'])for q in a['events']if q['kind']in ('branch','match'))
    self.rows[f0].append({'gate_case':c['id'],'goal_case':None,'args':c['args'],'actual':a,'goal':{'status':'unknown','reason':'original Gate observation is not an independently approved target flow'}})
   # Actual independent target observations are only for the selected root.
   selected=r['selected_independent_goal_root'];expected=self.obj(z,'baseline/independent-goals/goal-alignment.json');inp=req['inputs'];need(len(expected)==len(inp)==len(ap['payload']['cases']),'E_PIN','complete explicit selected goal inputs required')
   cases_byhash={q['input_sha256']:q['id']for q in ap['payload']['cases']}
   need(len(cases_byhash)==len(inp)and all(cases_byhash.get(sha(c['args']))==c['case_id']for c in inp)and len({sha(c['args'])for c in inp})==len(inp),'E_PIN','selected input approval hash differs')
   statuses=[]
   for i,c in enumerate(inp):
    a=self.verify_case(z,f'baseline/independent-goals/goal-{i}',self.roots[selected],c['args']);g=role.align(self.roots[selected],a,c['args'],ap['object'])
    need(expected[i]['id']==c['case_id']and expected[i]['args']==c['args']and expected[i]['actual']==a and expected[i]['alignment']==g,'E_EVIDENCE','archived selected goal actual alignment differs')
    statuses.append(g['status']);self.rows[selected].append({'gate_case':None,'goal_case':c['case_id'],'args':c['args'],'actual':a,'goal':g})
   need(statuses==r['selected_goal_statuses'],'E_EVIDENCE','archived selected actual goal statuses differ')
   # Revalidate the archived explicitly unapproved SMT witness, if present.
   if r['symbolic_witness'] and r['symbolic_witness']['status']=='VERIFIED_RETAINED_WITNESS':
    wp=self.obj(z,'symbolic/prediction.json');wr=self.obj(z,'symbolic/witness.json');candidate=wp['candidate'];a=self.verify_case(z,'symbolic/actual',self.roots[selected],candidate)
    # Bind the archived witness to the explicit original requested search
    # domain/projection/result, not to a later unrelated host search request.
    wreq=req['witness'];need(wreq is not None,'E_PIN','archive witness has no exact original search scope')
    try:
     _,names,_,_,card=role.sw.domain(wreq);bindings={k:role.sw.field(candidate,n['path'])for k,n in names.items()}
     need(role.sw.concrete_args(wreq['baseline'],names,bindings)==candidate and str(card)==wp['domain_cardinality_decimal']and wp['search']['candidate']==bindings,'E_PIN','archived witness domain/model differs')
     selected_sites=role.cw.validate_target(wreq['target'],role.cw.table(self.roots[selected]['ir']))
     need([v for v in role.actual_projection(a)if role.cw.key(v)in selected_sites]==wreq['target'],'E_PIN','archive witness requested exact projection differs')
     for q in wreq['result_constraints']:
      v=a['actual_value'];b=q['value'];need(q['path']==[]and type(v)is int and {'eq':v==b,'le':v<=b,'ge':v>=b,'lt':v<b,'gt':v>b}[q['op']],'E_PIN','archived witness requested result condition differs')
    except (role.sw.model.Unknown,KeyError,TypeError,ValueError)as e:raise Error('E_PIN','archived witness request verification refused: '+str(e))
    need(hashlib.sha256(self.item(z,'symbolic/prediction.json')).hexdigest()==wr['prediction_sha256']==r['symbolic_witness']['prediction_sha256']and a==wr['actual']and role.actual_projection(a)==role.decision_projection(wp['prediction'],role.cw.table(self.roots[selected]['ir']))and a['actual_value']==wp['prediction']['value']and wr['regression_suggestion']['expected'] is None,'E_EVIDENCE','archived actual SMT witness differs')
    self.rows[selected].append({'gate_case':None,'goal_case':None,'witness':True,'args':candidate,'actual':a,'goal':{'status':'unknown','reason':'new observed input; independent expectation not approved'}})
   for name,zr in baseline['roots'].items():
    old=zr['coverage'];actual=[]
    for q in catalogs[name]['retained_sites']:
     outcomes=[]
     for v in q['cases']:
      n=counters[name][(q['definition'],q['pc'],q['source_path'],'branch'if q['kind']=='jump_false'else'match',v)];outcomes.append({'value':v,'count':n,'status':'OBSERVED'if n else'UNKNOWN'})
     actual.append({**q,'outcomes':outcomes})
    gate_rows=[x for x in self.rows[name]if x['gate_case'] is not None]
    count=sum(x['actual']['status']=='VERIFIED_RETAINED_DECISIONS'for x in gate_rows)
    need(actual==old and zr['case_count']==len(gate_rows)and zr['verified']==count,'E_EVIDENCE','archived retained branch/match coverage differs')
    coverage=[{'definition':q['definition'],'pc':q['pc'],'source_path':q['source_path'],'node_id':q['node_id'],'kind':q['kind'],'visits':[o['value']],'status':o['status'],'count':o['count'],'source_identity_scope':q['scope']}for q in actual for o in q['outcomes']]
    self.summaries[name]={'gate_cases':len(gate_rows),'gate_verified':count,'goal_cases':len(inp)if name==selected else 0,'goal_statuses':statuses if name==selected else [],'coverage':coverage}
   need(sum(a['gate_verified']for a in self.summaries.values())==r['actual_retained_verified'],'E_EVIDENCE','archived total actual retained differs')
   self.result={'selected_independent_goal_root':selected,'original_gate_case_count':len(cases),'actual_retained_verified':r['actual_retained_verified'],'archive_sha256':self.expected,'scope':'archived exact actual evidence revalidated; program was not rerun; no producer or full-dispatch proof'}
  need(raw(self.path)==self.expected,'E_PIN','archive bytes changed during validation');return self.result
