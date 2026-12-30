"""Read-only finite diagnostic family over exact approved virtual authority.
No new language semantics, scheduler/policy changes, or mutation of a store.
"""
from pathlib import Path
import copy,hashlib,json
from experiments.object_view import need,sha,canon,Error
ADAPTER='3977e571c46dfa1fa01a68c4cfb5cfce58e3d72de131f8254e640b8d930cd8a9'
EXECUTION='7b82d0240ce2dd20dd874d50f0e5506474aa24f94e2aee9022954bbf72802aed'
BASE='db8a8550fe4cb7be1665c5a6585eb539e336445bc2c81680002fb05aea1b9bb6'
def register(subs):
 p=subs.add_parser('standard-virtual-counterexamples',help='read-only finite exact approved virtual case counterexample analysis; no publication')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True)
def store(p,x):p.write_bytes(canon(x));return p
def shape(x,keys):need(type(x)is dict and set(x)==set(keys),'E_INPUT','exact diagnostic request fields')
def flow_cards(row):
 nodes=row['observed_nodes'];by={}
 for n in nodes:by.setdefault(n['target_occurrence'],[]).append(n)
 def one(k):return by[k][0]if len(by.get(k,[]))==1 else None
 expected=[];actual=[];seen=set()
 for rel in row['goal_relations']:
  if rel['kind']!='same_event':continue
  a,b=one(rel['from']),one(rel['to'])
  expected.append({'from':rel['from'],'to':rel['to'],'from_node':a['node_id']if a else None,'to_node':b['node_id']if b else None,'status':rel['status']})
  # Only actual verified event identities can connect observed occurrences;
  # no inference from text, values or temporal adjacency.
  if b is None or b['event_identity'] is None:continue
  sendkeys={r['from']for r in row['goal_relations']if r['kind']=='same_event'}
  sources=[one(k)for k in sendkeys];matches=[x for x in sources if x is not None and x['event_identity']==b['event_identity']]
  if len(matches)!=1:continue
  x=matches[0];k=(x['target_occurrence'],b['target_occurrence'])
  if k not in seen:
   seen.add(k);actual.append({'from':k[0],'to':k[1],'event_identity':b['event_identity'],'from_node':x['node_id'],'to_node':b['node_id'],'status':'observed'if k[0]==rel['from'] else'wrong_producer'})
 return {'nodes':nodes,'independent_expected_edges':expected,'observed_actual_identity_edges':actual,'unobserved_or_ambiguous_edges_not_drawn':len(actual)<len(expected),'actual_status':row['actual_status']}
def dot_cards(c):
 quote=lambda x:json.dumps(str(x),ensure_ascii=False)
 lines=['digraph VirtualGoal {','rankdir=LR;','label="Independent goal (dashed) vs actual identity (solid)";','node [shape=box];']
 for n in c['nodes']:lines.append(quote(n['target_occurrence'])+' [label='+quote(n['target_occurrence']+'\n'+n['node_id']+' event='+str(n['event_identity']))+'];')
 for e in c['independent_expected_edges']:lines.append(quote(e['from'])+' -> '+quote(e['to'])+' [style=dashed,color="'+('red'if e['status']=='conflict'else'gray')+'",label="approved '+e['status']+'"];')
 for e in c['observed_actual_identity_edges']:lines.append(quote(e['from'])+' -> '+quote(e['to'])+' [color="'+('red'if e['status']=='wrong_producer'else'green')+'",label='+quote('actual event '+str(e['event_identity']))+'];')
 return '\n'.join(lines+['}'])+'\n'
def invocation(a,Workspace,exact_config,read_json):
 raw=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')=='standard-0.1-workbench-direct-virtual','E_SCOPE','exact approved virtual standard authority only')
 req=read_json(a.request);rh=raw(a.request);shape(req,('schema','candidates'))
 need(rh==a.request_sha256 and req['schema']=='bind.standard-virtual-counterexamples-v1'and type(req['candidates'])is list and 1<=len(req['candidates'])<=8,'E_INPUT','bounded explicit candidate list')
 need(not a.output.exists(),'E_OUTPUT','new bounded evidence directory required');a.output.mkdir()
 ws=Workspace(cfg,write=False)
 try:
  import standard_direct_virtual as direct,standard_virtual_project as base,standard_virtual_execution as virtual
  pins=((direct.__file__,ADAPTER),(base.__file__,BASE),(virtual.__file__,EXECUTION));need(all(raw(p)==h for p,h in pins),'E_ENGINE','exact virtual authority implementation required')
  profile=ws.impl.profile;engine=ws.impl.engine;policy=ws.impl.policy
  need(type(profile)is direct.DirectProfile and virtual.enabled(policy),'E_SCOPE','independently approved virtual scope required')
  pin=read_json(a.pin);snap=ws.read(pin);src=snap['source'];reg=snap['relation_report']['identity_registry'];v,_=direct.compat(snap);_,_,defs,r,ports=base.state(v)
  need(r==reg and len(req['candidates'])*len(policy.doc['cases'])<=16,'E_RESOURCE','explicit finite candidate by approved case bound')
  scope=sha(policy.execution);policy.verify()
  def anchors(obs,b):
   # Reuse established mapping through exact preserved registry. Never infer
   # stable IDs for added/rearranged nodes or new scopes.
   return virtual.stable_anchors({**snap,'source':b},obs)
  def proof(b,rev,where):
   wire=engine.lower(b);prep=virtual.prepare(engine,wire,rev);rows=[]
   where.mkdir()
   for ci,case in enumerate(policy.doc['cases']):
    obs=virtual.observe(engine,wire,prep,case,require_match=False)
    actual=obs['source']['value'];matched=canon(actual)==canon(case['expected'])
    row={'id':case['id'],'actual_revision':rev,'checked_ir_sha256':obs['checked_ir_sha256'],'source_ir_actual_agreement':obs['source_ir_actual_agreement'],'approved_target_sha256':obs['approved_target_sha256'],'expected_value_agrees':matched,'actual_status':obs['status'],'actual_value':actual,'actual_steps':obs['source']['steps'],'observed_nodes':anchors(obs,b),'goal_relations':obs['target_observation']['relations']}
    row['flow_comparison']=flow_cards(row);store(where/('case-'+str(ci)+'.json'),obs);store(where/('flow-'+str(ci)+'.json'),row['flow_comparison']);(where/('flow-'+str(ci)+'.dot')).write_text(dot_cards(row['flow_comparison']));rows.append(row)
   return rows
  baseline=proof(src,pin['revision'],a.output/'accepted')
  need(all(x['actual_status']=='observed_match'and x['expected_value_agrees']for x in baseline),'E_PIN','accepted approved observations diverged')
  out=[];seen=set()
  for i,c in enumerate(req['candidates']):
   shape(c,('id','edits'));need(type(c['id'])is str and c['id'] and len(c['id'])<=64 and c['id']not in seen and type(c['edits'])is list and 1<=len(c['edits'])<=12,'E_INPUT','bounded unique candidate and edits');seen.add(c['id'])
   b=copy.deepcopy(src);ds=direct.defs_raw(b);edits=[];ids=set();row={'id':c['id'],'status':'UNKNOWN','publication':'NOT_PUBLISHED','gate':'NOT_COMMITTABLE_DIAGNOSTIC','edits':[]}
   where=a.output/('candidate-'+str(i));where.mkdir()
   try:
    for q in c['edits']:
     shape(q,('node_id','old_node_sha','value'));nid=q['node_id'];need(nid not in ids,'E_EDIT','duplicate stable edit');ids.add(nid)
     old=direct.query(snap,{'relation':'node','node_id':nid,'max_bytes':8192})['node'];need(old['node_sha']==q['old_node_sha'],'E_STALE','exact accepted stable node hash differs')
     val=q['value'];orig=old['value'];need(type(val)is dict and len(canon(val))<=8192,'E_INPUT','bounded explicit node replacement')
     # Diagnostic family admits only same-shape wait binder substitution or
     # leaf-to-leaf expression changes. No changes in scope, execution grant,
     # control structure, resource, target channel, or underlying operations.
     if old['kind']=='stmt':
      need(orig.get('op')=='wait'and val.get('op')=='wait'and set(orig)==set(val)and {k:v for k,v in orig.items()if k!='target'}=={k:v for k,v in val.items()if k!='target'}and type(val['target'])is str and bool(val['target']),'E_EDIT','only explicit wait target binding diagnostic substitution')
     else:
      need(old['kind']=='expr'and base.leaf(orig)and base.leaf(val),'E_EDIT','only exact existing expression leaf')
     p=old['path'];x=ds[old['definition_id']]
     for k in p[:-1]:x=x[k]
     x[p[-1]]=copy.deepcopy(val);edits.append({**q,'kind':old['kind'],'definition_id':old['definition_id'],'path':p,'original':orig})
    # Explicit complete same-shape mapping, not position as permanent ID:
    # old registry checked over newly derived wire; no retired/new node IDs.
    cv={**snap,'source':b};w,_=direct.compat(cv);_,_,_,rr,pp=base.state(w);need(rr==reg and pp==ports,'E_EDIT','diagnostic cannot change stable identity or port set')
    row['edits']=edits;row['candidate_source_sha256']=sha(b)
    obs=proof(b,pin['revision']+1,where/'actual');row['actual_cases']=obs
    row['status']='CONFLICT' if any(x['actual_status']=='conflict'or not x['expected_value_agrees']for x in obs) else 'MATCH' if all(x['actual_status']=='observed_match'and x['expected_value_agrees']for x in obs) else 'UNKNOWN'
    # Only an existing genuine Project plan/validate can yield ready preview.
    # Multi-edit diagnostic has no such standard transaction at this version.
    if len(edits)==1 and edits[0]['kind']=='expr':
     e=edits[0];edit={'op':'standard_replace_leaf_v1',**{k:e[k]for k in ('node_id','old_node_sha','value')}}
     prospective,prep,report=profile.plan(snap,edit);profile.require_ready(report,report['preview_token']);need(sha(prospective)==sha(b),'E_DIFF','actual Project plan differs from diagnostic candidate')
     store(where/'actual-preview.json',report);row['preview']=report
     try:
      gt,_=profile.validate(snap,prospective,prep,report)
      need(gt['status']=='tested'and gt['program_sha']==sha(b)and gt['spec_sha']==policy.hash and row['status']=='MATCH','E_GATE','actual approved gate differs from diagnostics')
      row.update(gate='ACTUAL_GATE_PASSED',edit=edit);store(where/'actual-gate.json',gt)
     except Exception as ex:
      if not hasattr(ex,'code'):raise
      row.update(gate='ACTUAL_GATE_REFUSED',gate_code=ex.code)
   except Exception as ex:
    if not hasattr(ex,'code'):raise
    if ex.code=='E_STALE':raise
    row.update(status='UNKNOWN',code=ex.code,reason=str(ex))
   out.append(row);store(where/'summary.json',row)
  policy.verify();need(ws.read(pin)==snap and raw(a.request)==rh and sha(policy.execution)==scope and all(raw(p)==h for p,h in pins),'E_STALE','accepted source, approval, or implementation changed')
  # At most one real gate-passing explicit alternative in a complete set
  # containing a real counterexample. A matching noncommittable diagnostic
  # or any unknown prevents claiming uniqueness.
  wins=[x for x in out if x['status']=='MATCH'and x['gate']=='ACTUAL_GATE_PASSED']
  resolved=len(wins)==1 and all(x['status']=='CONFLICT'or x is wins[0]for x in out)and any(x['status']=='CONFLICT'for x in out)
  result={'ok':True,'schema':req['schema'],'program':pin,'approved_policy_sha256':policy.hash,'approved_virtual_execution_scope_sha256':scope,'identity_registry_sha256':sha(reg),'baseline':baseline,'candidates':out,'status':'UNIQUE_EXPLICIT_GATE_PASSING_ALTERNATIVE'if resolved else'UNKNOWN','proposal':wins[0]if resolved else None,'publication':'NOT_PUBLISHED','scope':'finite explicitly supplied candidate family only; exact approved environment; no mutation or generalized repair claim'}
  store(a.output/'counterexamples.json',result);return result,0
 finally:ws.close()
