"""Existing guarded state runtime, exact direct standard authority.
No live state capability or new opcode, explicit separate approval only.
"""
import copy,json,subprocess,tempfile,hashlib,importlib.util
from collections import Counter
from pathlib import Path
from flat_profile import FlatPolicy,FlatEngine,FlatProfile,pin,need,Error,sha,canon,file_sha,at
import standard_atomic_direct as direct
import standard_virtual_execution as old
import flow_evidence,flow_view,flow_trace,goal_trace_alignment,goal_leaf_profile
ROOT=Path(__file__).resolve().parent.parent
FIXED='61fcc6e43a2f897f531426ffac90e32e2f9356c8a7a2c0cbf01969512dcda824'
CORE=ROOT/'bind-v64-atomic-core/bind-core-guarded-bundle'
SCOPE='bind-standard-virtual-atomic-scope-v1'
PROFILE='standard-0.1-workbench-direct-atomic'
EFFECTS=2|8|16|32|256
ATOMIC_PROJECTION=ROOT/'bind-native-v19-gc-resource-next/constraint_view_v5_atomic.py'
PROJ_SHA='6411bc6b7a6d7fd4ceb1d53c1fb62bafcb308b1b1a3c191007e7ea9d2e07471d'
raw=old.raw
def exact(x,fields):old.exact(x,fields)
def result_value(value,path):
 try:return at(value,path)
 except (IndexError,KeyError,TypeError):raise Error('E_VALIDATOR','actual root lacks independent expected result path')
class Policy(FlatPolicy):
 def __init__(self,doc,expected_sha):
  need(sha(doc)==expected_sha and 'execution'in doc,'E_POLICY','explicit independently selected atomic policy required')
  d=copy.deepcopy(doc);x=d.pop('execution');super().__init__(d,sha(d))
  need(d['ordinary_rule_pins']is None,'E_SCOPE','legacy ordinary constraint manifest cannot authorize guarded state')
  exact(x,('schema','effect_ceiling','rule_pins','cases'))
  need(x['schema']==SCOPE and type(x['effect_ceiling'])is int and 0<x['effect_ceiling']<=EFFECTS and not(x['effect_ceiling']&~EFFECTS),'E_POLICY','explicit existing atomic/scheduler effect ceiling only')
  need(type(x['rule_pins'])is dict and 0<len(x['rule_pins'])<=32,'E_POLICY','independent exact commit rules required')
  digest=lambda h:type(h)is str and len(h)==64 and all(c in '0123456789abcdef'for c in h)
  for rid,r in x['rule_pins'].items():
   exact(r,('binding_sha256','predicate_definitions','target','atomic','reads','writes'))
   need(type(rid)is str and rid and digest(r['binding_sha256'])and type(r['predicate_definitions'])is dict and bool(r['predicate_definitions'])and all(type(f)is str and f and digest(h)for f,h in r['predicate_definitions'].items())and type(r['target'])is str and type(r['atomic'])is str and r['atomic'],'E_POLICY','independent exact rule and predicate closure')
   for k in ('reads','writes'):
    v=r[k];need(type(v)is list and all(type(n)is str and n for n in v)and v==sorted(set(v)),'E_POLICY','exact allowed cell footprint')
   need(set(r['writes'])<=set(r['reads']),'E_POLICY','write scope must be observed')
  need(type(x['cases'])is dict and set(x['cases'])=={c['id']for c in d['cases']},'E_POLICY','all approved execution cases require exact environment and target')
  self.goal_views={};sim=flow_evidence.components()[4]
  cells={z for r in x['rule_pins'].values()for z in r['reads']}
  for c in d['cases']:
   q=x['cases'][c['id']];exact(q,('environment','trace_limit','goal','result_path','self_events','late_events'));env=q['environment'];goal_leaf_profile.validate_environment(env)
   need(set(env['cells'])==cells and all(type(v)is int for v in env['cells'].values()) and not env['post']and not env['cancel']and env['until']is None,'E_POLICY','exact isolated integer CellID snapshot, no external inputs or grants')
   need(type(q['result_path'])is list and len(q['result_path'])<=8 and all(type(k)is str and k or type(k)is int and k>=0 for k in q['result_path']),'E_POLICY','explicit independent result selection')
   for k in ('self_events','late_events'):
    need(type(q[k])is dict and len(q[k])<=32 and all(type(n)is str and n and type(v)is int and 0<v<=1024 for n,v in q[k].items()),'E_POLICY','exact finite approved virtual self event counts')
   need(all(n in q['self_events'] and v<=q['self_events'][n] for n,v in q['late_events'].items()),'E_POLICY','late virtual events must be in approved self event set')
   sc=sim.checked_scenario({'args':c['args'],**env,'trace_limit':q['trace_limit']});need(sc['budget']<=10000000 and sc['max_turns']<=10000000,'E_RESOURCE','bounded exact virtual execution')
   v=old.goal_view(q['goal']);t=v['object'];matches=[z for z in t['cases']if z['input_sha256']==sha(c['args'])and z['virtual_environment']==env]
   need(len(matches)==1 and t['root_def_id']==c['entry'],'E_POLICY','exact independent root/input/environment')
   ch=[z for z in t['channels']if z['path']==['result',*q['result_path']]and z['cardinality']=='one']
   need(len(ch)==1 and len(matches[0]['observations'][ch[0]['id']])==1 and canon(matches[0]['observations'][ch[0]['id']][0]['value'])==canon(c['expected']),'E_POLICY','result expectation exact independent goal projection required')
   self.goal_views[c['id']]=v
  self.doc=copy.deepcopy(doc);self.hash=expected_sha;self.execution=x;self.verify()
 def verify(self):
  super().verify();need(self.doc['execution']==self.execution,'E_POLICY','approved scope changed')
  for cid,v in self.goal_views.items():
   g=self.execution['cases'][cid]['goal'];need(raw(g['store'])==g['store_sha256']and sha(v['object'])==g['approved_sha256'],'E_POLICY','independent goal changed')
def project_atomic(flat,check,trans,core_sha):
 need(raw(ATOMIC_PROJECTION)==PROJ_SHA,'E_ENGINE','exact prior independently checked atomic projection')
 spec=importlib.util.spec_from_file_location('_bind_standard_atomic_projection',ATOMIC_PROJECTION);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 return m.project_file(flat,check,trans,sha(flat),core_sha)
def actual_call(engine,s,rev,cmd,entry=None):
 engine.verify_pins();need(cmd in ('check','translate'),'E_SCOPE','actual explicit scheduler cases only; no implicit execution')
 with tempfile.TemporaryDirectory(prefix='standard-atomic-check-')as td:
  p=Path(td)/'source.json';p.write_bytes(canon(s));args=[str(engine.core),cmd,str(p),'--expect-source-sha',sha(s),'--revision',str(rev)]
  if entry:args+=['--entry',entry]
  q=subprocess.run(args,capture_output=True,timeout=45);need(len(q.stdout)<=64*1024*1024,'E_RESOURCE','actual reply limit');x=json.loads(q.stdout)
 engine.verify_pins()
 if q.returncode or not x.get('ok'):raise Error(x.get('code','E_ENGINE'),x.get('message','actual atomic check refused'))
 need(x['source_sha256']==sha(s)and x['revision']==rev and x.get('independent_transport_verified')is True,'E_PIN','exact actual independently checked source and revision')
 return x
class Engine(FlatEngine):
 def __init__(self,policy,core=CORE,core_sha=FIXED):
  need(type(policy)is Policy and core_sha==FIXED,'E_ENGINE','explicit approved atomic scope and exact newly linked core required')
  super().__init__(policy,core,core_sha)
  import standard_direct_virtual,standard_virtual_project
  deps={'existing_direct_helpers':Path(standard_direct_virtual.__file__),'existing_project_helpers':Path(standard_virtual_project.__file__),'actual_flow_evidence':Path(flow_evidence.__file__),'actual_flow_view':Path(flow_view.__file__),'actual_goal_alignment':Path(goal_trace_alignment.__file__),'actual_goal_leaf_profile':Path(goal_leaf_profile.__file__),'atomic_direct':Path(direct.__file__),'atomic_execution':Path(__file__),'atomic_projection':ATOMIC_PROJECTION,'virtual_goal_pin_reader':Path(old.__file__),'stable_node_walker':Path(direct.bn.__file__),'stable_port_allocator':Path(direct.tp.__file__),'strict_semantic_walker':Path(direct.bn.semantic_nodes.__code__.co_filename)}
  self.components.update(deps);self.pins.update({k:file_sha(v)for k,v in deps.items()});self.verify_pins()
 def lower(self,s):return direct.lower(direct.wire_from_direct(s)[0])
 def call(self,source,revision,command,*,entry=None,args=None,require_ok=True):
  # Existing workspace check path passes admitted derived transport.
  if source.get('schema')=='bind-standard-bundle-v0.1':source=self.lower(source)
  return actual_call(self,source,revision,command,entry)
 def prepare(self,s,rev):
  w,pr,labels=direct.wire_from_direct(s);b=direct.lower(w);c=actual_call(self,b,rev,'check');t=actual_call(self,b,rev,'translate');ir=t['ir'];h=sha(ir);flat=t['resolved_constraint_graph'];fh=sha(flat)
  need(c['source_kind']==t['source_kind']=='bundle_source'and c['resolved_graph_sha256']==t['resolved_graph_sha256']==fh and h==c['checked_ir_sha256']==t['checked_ir_sha256'],'E_PIN','actual bundle->resolved graph/IR mismatch')
  fc=actual_call(self,flat,rev,'check');ft=actual_call(self,flat,rev,'translate');need(ft['ir']==ir and fc['checked_ir_sha256']==ft['checked_ir_sha256']==h,'E_PIN','actual separately checked derived flat graph differs')
  rows,proof=project_atomic(flat,fc,ft,self.core_sha);defs=direct.defs_raw(s);scope=self.policy.execution;rules=scope['rule_pins']
  need(set(defs)=={f['id']for f in ir['functions']} and ir['imports']==[]and ir['schema']==5 and all(not(f['effect_mask']&~scope['effect_ceiling'])for f in ir['functions']),'E_SCOPE','all exact existing linked definitions and approved effect scope')
  root=next(f for f in ir['functions']if f['index']==ir['entry']);need(not root['requires_atomic']and all(q['entry']==root['id']for q in self.policy.doc['cases']),'E_SCOPE','exact approved root external boundary')
  need({r['id']for r in rows}==set(rules)==set(s['constraints']),'E_RECONFIRM','independent required commit constraint set differs')
  for r in rows:
   q=rules[r['id']];region=r['atomic_region'];decl=s['constraints'][r['id']]
   need(q['binding_sha256']==sha(decl)and q['target']==r['target']and q['atomic']==r['atomic']and q['reads']==region['reads']and q['writes']==region['writes']and q['predicate_definitions']=={f:sha(defs[f])for f in r['predicate_dependencies']},'E_RECONFIRM','independently approved guard/region/footprint/predicate closure differs')
  allowed_reads={z for r in rules.values()for z in r['reads']};allowed_writes={z for r in rules.values()for z in r['writes']}
  _,nd=direct.views(w)
  for f,fn in nd.items():
   for path,kind,x in direct.bn.walk(fn):
    if kind=='expr'and x['op']=='prim'and x['name']in ('cell_read','cell_write'):
     z=x['args'][0];need(z.get('op')=='const'and type(z.get('value'))is str and z['value']in (allowed_reads if x['name']=='cell_read'else allowed_writes),'E_SCOPE','every state access must use an explicitly approved literal CellID')
  projection={'source_sha256':sha(s),'transport_source_sha256':sha(b),'resolved_graph_sha256':fh,'checked_ir_sha256':h,'rows':rows,'actual_flat_check_sha256':sha(fc),'actual_flat_translate_sha256':sha(ft),'atomic_projection_proof':proof,'virtual_execution_scope_sha256':sha(scope)}
  impact={'schema':'bind-constraint-approval-impact-v1','candidate_source_sha256':sha(s),'pending_approval':False,'rows':[{'constraint_id':k,'status':'exact_independent_atomic_rule_retest','approved_rule_sha256':sha(v)}for k,v in sorted(rules.items())],'admission':'exact independently approved rule+footprint+predicate closure; actual VM validation still required'}
  return {'check':c,'projection':projection,'impact':impact,'revision':rev,'source_sha256':sha(s),'transport_source_sha256':sha(b),'transport':b,'ir':ir}
 def verify(self,s,p):
  need(p['source_sha256']==sha(s) and p['transport']==self.lower(s),'E_PIN','actual candidate source/transport changed')
  cases=[]
  for c in self.policy.doc['cases']:
   r=observe(self,p,c);v=r['actual_result'];cases.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(v),'actual':r['source'],'virtual_observation':r})
  need(bool(cases),'E_PENDING','independently approved finite actual cases required')
  return {'mode':'actual_standard_guarded_atomic_vm','status':'tested','program_sha':sha(s),'transport_source_sha256':p['transport_source_sha256'],'spec_sha':self.policy.hash,'pins':self.pins,'checked':p['check'],'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':sorted(self.policy.execution['rule_pins']),'not_all_inputs_proved':True,'virtual_execution_scope_sha256':sha(self.policy.execution),'state_publish_scope':'source_revision_only; no live virtual state publication'}
def observe(engine,p,c,require_match=True):
 source=p['transport'];ir=p['ir'];h=sha(ir);s=sha(source);rev=p['revision'];policy=engine.policy;cid=c['id'];scope=policy.execution['cases'][cid];env=scope['environment'];root=c['entry'];inp={'args':c['args'],**env,'trace_limit':scope['trace_limit']};target=policy.goal_views[cid]['object']
 align,_,_,causal,sim,components=flow_evidence.components();res=[];journals=[];maps=[];graphs=[]
 with tempfile.TemporaryDirectory(prefix='standard-atomic-observe-')as td:
  d=Path(td);sp=d/'source.json';ip=d/'ir.json';sp.write_bytes(canon(source));ip.write_bytes(canon(ir))
  q=subprocess.run([str(engine.core),'check-ir',str(ip),'--expect-ir-sha',h,'--revision',str(rev)],capture_output=True,timeout=45);x=json.loads(q.stdout);need(q.returncode==0 and x['ok'] and x['checked_ir_raw_sha256']==x['checked_ir_sha256']==h and x['revision']==rev,'E_PIN','independent actual checked IR')
  tp={'store_id':None,'revision':'sha256:'+s,'snapshot_sha256':None,'source_sha256':s,'source_schema':'bind-bundle-v1'}
  checked={'program':tp,'checked_ir_sha256':h,'checked_ir_raw_sha256':h,'resolved_graph_sha256':p['check']['resolved_graph_sha256'],'scope_root_def_id':root,'compiler_sha256':engine.core_sha,'checker_sha256':engine.core_sha}
  graph=flow_view.derive(source,ir,tp,checked,None,'full')
  for kind,f,k in [('source',sp,s),('checked-ir',ip,h)]:
   lock={'core_sha256':engine.core_sha,'raw_program_sha256':raw(f),'kind':kind,'expected_canonical_sha256':k,'revision':rev,'authority':None}
   r=sim.run_case(engine.core,f,lock,root,inp);need(r.get('trace_available')and r.get('status')=='actual_execution','E_PENDING','complete actual trace required')
   a=r['actual'];need(a.get('ok')and a.get('status')=='returned'and a['checked_ir_sha256']==h and a['entry']==root and a['revision']==rev and not(a['effect_mask']&~policy.execution['effect_ceiling']),'E_VALIDATOR','actual approved guarded execution failed')
   need(a['trace'].get('event_stream_complete')is True and not a['trace'].get('projection_failures',0) and not a['trace'].get('omitted_events',0),'E_PENDING','truncated/unknown atomic trace cannot authorize source publication')
   j=sim.journal_for(lock,root,cid,inp,r);obj=causal.Evidence(j,sha(j),engine.core_sha);g=obj.report();obs,m=goal_trace_alignment.align_runtime_case(target,graph,j,obj,g,align,causal,checked_ir=ir)
   res.append(a);journals.append(j);maps.append((obs,m));graphs.append(g)
  a,b=res
  need(all(a.get(k)==b.get(k)for k in ('value','steps','cells','commits','events','late_events','status','effect_mask'))and a['trace']['events']==b['trace']['events']and a['trace']['branches']==b['trace']['branches'],'E_EVIDENCE','actual bundle source and independently checked IR disagree')
  need(set(a['cells'])==set(env['cells']),'E_VALIDATOR','virtual state escaped independently approved cell scope')
  emitted=[x for x in a['trace']['events']if x['kind']=='event_emitted']
  need(all(x.get('context')==x.get('target_context')and x.get('tree_context')==a['context']for x in emitted)and all(x.get('context')==x.get('target')for x in a['events'])and Counter((x['context'],x['event'])for x in emitted)==Counter((x['context'],x['event'])for x in a['events']),'E_VALIDATOR','only actual same-tree self events within isolated virtual scope')
  need(set((x['context'],x['event'])for x in a['late_events'])<=set((x['context'],x['event'])for x in emitted),'E_VALIDATOR','late event provenance outside actual self emissions')
  event_match=dict(Counter(x['event']for x in emitted))==scope['self_events'] and dict(Counter(x['event']for x in a['late_events']))==scope['late_events']
  av,bv=map(old.result_semantics,maps);need(av==bv,'E_EVIDENCE','actual source/IR independent goals differ')
  actual=result_value(a['value'],scope['result_path']);status=av['status']
  if require_match and (status!='observed_match'or canon(actual)!=canon(c['expected'])or not event_match):
   e=Error('E_VALIDATOR'if status=='conflict'or canon(actual)!=canon(c['expected'])or not event_match else'E_PENDING','independent actual atomic target/result/event scope '+status)
   e.evidence={'candidate_transport_sha256':s,'checked_ir_sha256':h,'actual':actual,'expected':c['expected'],'actual_goal':av,'source_ir_actual_agreement':True,'actual_commits':a['commits'],'actual_event_counts':dict(Counter(x['event']for x in emitted)),'actual_late_event_counts':dict(Counter(x['event']for x in a['late_events']))}
   raise e
  # Source/IR actual commit receipts, not inferred final value alone.
  guards=policy.execution['rule_pins'];seen=set()
  for commit in a['commits']:
   pub=commit.get('constraint_publication');need(commit['committed']is True and pub and pub['program_revision']==rev,'E_VALIDATOR','actual guarded commit receipt missing')
   for pred in pub['predicates']:
    g=guards.get(pred['id']);need(g is not None and pub['target']==g['target'] and pub['atomic']==g['atomic']and pred['status']=='passed' and {x['cell']for x in pub['observations']}<=set(g['reads']) and set(commit['writes'])<=set(g['writes']),'E_VALIDATOR','actual publication escapes approved guard or footprint');seen.add(pred['id'])
  if require_match:need(seen==set(guards),'E_PENDING','every independently approved guard requires actual publication observation')
  engine.verify_pins()
  return {'schema':'bind.standard-virtual-atomic-observation-v1','case':cid,'actual_revision':rev,'derived_transport_sha256':s,'checked_ir_sha256':h,'virtual_environment_sha256':sha(env),'approved_target_sha256':sha(target),'source_ir_actual_agreement':True,'status':status,'actual_result':actual,'source':a,'ir':b,'source_journal':journals[0],'ir_journal':journals[1],'target_observation':av,'source_alignment':{'observations':maps[0][0],'runtime_leaf_alignment':maps[0][1]},'ir_alignment':{'observations':maps[1][0],'runtime_leaf_alignment':maps[1][1]},'actual_causal_graphs':graphs,'scope':'fresh isolated virtual state and original approved target only; no live state publish'}
def run_approved(engine,s,rev,args,entry,env,trace_limit):
 p=engine.prepare(s,rev);rows=[c for c in engine.policy.doc['cases']if c['entry']==entry and c['args']==args and engine.policy.execution['cases'][c['id']]['environment']==env and engine.policy.execution['cases'][c['id']]['trace_limit']==trace_limit]
 need(len(rows)==1,'E_POLICY','exact independently approved virtual case/environment only')
 return observe(engine,p,rows[0])
class Profile(FlatProfile):
 def __init__(self,policy,core=CORE,core_sha=FIXED):self.policy=policy;self.engine=Engine(policy,core,core_sha)
 def initialize(self,s):
  g,rep=super().initialize(s);w,_,_=direct.wire_from_direct(s);return g,{**rep,'editor_profile':PROFILE,'identity_registry':direct.initial(w)}
 def verify_snapshot(self,s):
  need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'}and s['schema']=='bind-workspace-flat-revision-v1'and s['status']=='unpublished_workspace'and s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact accepted atomic authority')
  src=s['source'];w,_,_=direct.wire_from_direct(src);direct.verify_registry(w,s['relation_report']['identity_registry']);g=s['gate'];p=g['projection'];need(g['status']=='tested'and g['program_sha']==sha(src)==p['source_sha256']and g['transport_source_sha256']==sha(direct.lower(w))==g['checked']['source_sha256']and g['checked']['revision']==s['revision']and g['spec_sha']==self.policy.hash==s['approved_spec_sha'] and g['pins']==self.engine.pins==s['engine_pins']and g['virtual_execution_scope_sha256']==sha(self.policy.execution)and g['observed_guards']==sorted(self.policy.execution['rule_pins']),'E_PIN','stored atomic authority, approval and actual transport differ')
  ds=direct.defs_raw(src);rules=self.policy.execution['rule_pins'];need(p['checked_ir_sha256']==g['checked']['checked_ir_sha256'] and p['transport_source_sha256']==g['transport_source_sha256'] and p['virtual_execution_scope_sha256']==g['virtual_execution_scope_sha256']and {r['id']for r in p['rows']}==set(rules)==set(src['constraints']),'E_PIN','stored exact atomic proof scope')
  for r in p['rows']:
   q=rules[r['id']];region=r['atomic_region'];need(q['binding_sha256']==sha(src['constraints'][r['id']])and q['target']==r['target']and q['atomic']==r['atomic']and q['reads']==region['reads']and q['writes']==region['writes']and q['predicate_definitions']=={f:sha(ds[f])for f in r['predicate_dependencies']},'E_PIN','stored actual atomic binding/predicate/footprint pin differs')
  need([v['id']for v in g['cases']]==[c['id']for c in self.policy.doc['cases']],'E_PIN','all approved cases required')
  for v,c in zip(g['cases'],self.policy.doc['cases']):
   x=v['virtual_observation'];a=x['source'];b=x['ir'];z=self.policy.execution['cases'][c['id']]
   need(x['actual_revision']==s['revision']and x['checked_ir_sha256']==g['checked']['checked_ir_sha256']and x['derived_transport_sha256']==g['transport_source_sha256']and x['virtual_environment_sha256']==sha(z['environment'])and x['approved_target_sha256']==z['goal']['approved_sha256']and x['status']=='observed_match'and x['source_ir_actual_agreement'] and canon(x['actual_result'])==canon(result_value(a['value'],z['result_path']))==canon(result_value(b['value'],z['result_path']))==canon(c['expected'])and v['actual']==a and a['trace']['events']==b['trace']['events']and a['commits']==b['commits']and a['cells']==b['cells'],'E_PIN','stored actual scoped execution differs')
   u=x['source_alignment'];vv=x['ir_alignment'];need(old.result_semantics((u['observations'],u['runtime_leaf_alignment']))==old.result_semantics((vv['observations'],vv['runtime_leaf_alignment']))==x['target_observation'],'E_PIN','stored actual Goal target witness differs')
   need(dict(Counter(e['event']for e in a['events']))==z['self_events'] and dict(Counter(e['event']for e in a['late_events']))==z['late_events'] and all(e['context']==e['target']for e in a['events'])and set(a['cells'])==set(z['environment']['cells']),'E_PIN','stored exact allowed self events and cells differ')
 def plan(self,s,req):
  direct.bn.exact(req,('op','node_id','old_node_sha','value'));need(req['op']=='standard_replace_leaf_v1','E_EDIT','explicit stable expression leaf edit only in initial atomic scope')
  row=direct.query(s,{'relation':'node','node_id':req['node_id']})['node'];need(row['kind']=='expr'and row['node_sha']==req['old_node_sha']and direct.leaf(row['value'])and direct.leaf(req['value']),'E_STALE','exact stable old leaf and same-shape replacement')
  b=copy.deepcopy(s['source']);x=direct.defs_raw(b)[row['definition_id']];at(x,row['path'][:-1])[row['path'][-1]]=copy.deepcopy(req['value']);w,_,_=direct.wire_from_direct(b);r=direct.verify_registry(w,s['relation_report']['identity_registry']);p=self.engine.prepare(b,s['revision']+1)
  report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':{'operation':'replace_existing_leaf','node_id':req['node_id'],'preserved_node_identity':True},'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':sorted(self.policy.execution['rule_pins']),'runtime_cases':'not_run_in_preview','identity_registry':r}
  report['preview_token']=sha(report);return b,p,report
 def validate(self,old_snap,b,p,report):
  # Actual versioned commit-constraint prepublication equivalent; the
  # historical ordinary hook explicitly cannot admit this source edition.
  need(report['program']==pin(old_snap)and report['candidate_source_sha256']==sha(b) and report['approved_spec_sha256']==self.policy.hash and report['checked_receipt_sha256']==sha(p['check']),'E_PIN','exact atomic candidate prepublication identity')
  g=self.engine.verify(b,p)
  need(g['status']=='tested'and g['program_sha']==sha(b)and g['spec_sha']==self.policy.hash and g['observed_guards']==sorted(self.policy.execution['rule_pins']),'E_PIN','actual required guard publication and original scope')
  seal={'schema':'bind-constraint-prepublication-atomic-v1','base_program':pin(old_snap),'candidate_source_sha256':sha(b),'independent_approved_document_sha256':self.policy.hash,'virtual_execution_scope_sha256':sha(self.policy.execution),'atomic_projection_sha256':sha(p['projection']),'actual_gate_sha256':sha(g),'impact':p['impact'],'scope':'actual independently approved guard/footprint and VM evidence; source revision CAS only'}
  return g,{**report,'state':'all_configured_gates_tested','prepublication':seal}
