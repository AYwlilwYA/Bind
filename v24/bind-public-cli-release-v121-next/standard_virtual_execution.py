"""Existing Bind 0.1 virtual activation effects under explicit independent
host policy. No new language profile, operation, live grant, or store.
"""
from pathlib import Path
import copy,json,subprocess,tempfile,hashlib
from flat_profile import FlatPolicy,need,Error,sha,canon,file_sha
import flow_evidence,flow_view,flow_trace,goal_trace_alignment,goal_leaf_profile
SCOPE='bind-standard-virtual-activation-scope-v1'
EFFECTS=2|256  # exact existing EffectActivation / EffectContext only
FIXED='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
ROOT=Path(__file__).resolve().parent
AUTH='6943b05f986c6a3f3b9f197bdcf28c59889ef0a9dfc18b29fa6449a64e8cccbc'
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def exact(x,fields):
 need(type(x)is dict and set(x)==set(fields),'E_POLICY','exact explicit virtual execution policy fields')
def enabled(p):return getattr(p,'execution',None) is not None

def goal_view(ref):
 exact(ref,('store','store_sha256','approved_revision','approved_sha256'))
 p=Path(ref['store']);need(p.is_absolute()and p.is_file()and raw(p)==ref['store_sha256'],'E_POLICY','exact independent goal store changed')
 def call(args):
  q=subprocess.run([str(ROOT/'bind'),'goal','view','--store',str(p),*args],capture_output=True,timeout=30)
  need(len(q.stdout)<=8*1024*1024,'E_RESOURCE','goal view budget')
  x=json.loads(q.stdout);need(q.returncode==0 and x.get('ok')and x['component_sha256']==AUTH and x['goal_operation']=='view','E_POLICY','actual independent GoalStore view refused');return x['value']
 h=call(['--head']);v=call(['--approved','--revision',str(ref['approved_revision'])]);t=v['object']
 need(h==v['pin']and h['approved_revision']==ref['approved_revision']and h['approved_sha256']==ref['approved_sha256']==sha(t)and raw(p)==ref['store_sha256'],'E_POLICY','approved goal identity/current store bytes differ')
 need(t['schema']=='bind.approved-flow-v1'and t['authority']['kind']=='explicit local host approval'and sha(v['receipt'])==t['authority']['receipt_sha256'],'E_POLICY','exact independently approved runtime target required')
 goal_leaf_profile.validate_common(t);need(goal_leaf_profile.identity_profile(t),'E_POLICY','explicit identity goal profile required')
 return v
class Policy(FlatPolicy):
 """Same independently hashed Project policy; old unextended cases unchanged."""
 def __init__(self,doc,expected_sha):
  self.execution=None;self.goal_views={}
  if 'execution' not in doc:super().__init__(doc,expected_sha);return
  need(sha(doc)==expected_sha,'E_POLICY','explicit host selected policy SHA required')
  d=copy.deepcopy(doc);scope=d.pop('execution');super().__init__(d,sha(d))
  exact(scope,('schema','effect_ceiling','cases'))
  need(scope['schema']==SCOPE and type(scope['effect_ceiling'])is int and scope['effect_ceiling']>0 and not(scope['effect_ceiling']&~EFFECTS),'E_POLICY','only explicit virtual activation/context effect bound; no live grants')
  need(type(scope['cases'])is dict and set(scope['cases'])=={c['id']for c in d['cases']},'E_POLICY','every configured case must have independently selected virtual environment')
  sim=flow_evidence.components()[4]
  for c in d['cases']:
   row=scope['cases'][c['id']];exact(row,('environment','trace_limit','goal'))
   env=row['environment'];goal_leaf_profile.validate_environment(env)
   need(not env['cells']and not env['post']and not env['cancel'] and env['until'] is None,'E_POLICY','this initial message cut allows self emissions/waits only; no external input, cell or cancel grants')
   case=sim.checked_scenario({'args':c['args'],**env,'trace_limit':row['trace_limit']})
   need(case['budget']<=10000000 and case['max_turns']<=10000000,'E_RESOURCE','explicit bounded virtual dispatch/turn budget')
   v=goal_view(row['goal']);t=v['object'];matches=[x for x in t['cases']if x['input_sha256']==sha(c['args'])and x['virtual_environment']==env]
   need(len(matches)==1 and t['root_def_id']==c['entry'],'E_POLICY','exact independently approved case/environment/root required')
   self.goal_views[c['id']]=v
  self.doc=copy.deepcopy(doc);self.hash=expected_sha;self.execution=copy.deepcopy(scope);self.verify()
 def verify(self):
  super().verify()
  if enabled(self):
   need(self.execution==self.doc['execution'],'E_POLICY','virtual execution scope changed')
   for cid,v in self.goal_views.items():
    r=self.execution['cases'][cid]['goal'];need(raw(r['store'])==r['store_sha256']and sha(v['object'])==r['approved_sha256'],'E_POLICY','independent approval bytes changed')

def locations(defs,bn=None):
 """Use exact existing semantic walker. State syntax is inspectable but no
 evaluator permission is granted here. Only self emit/wait added to old subset.
 """
 if bn is None:import typed_bundle_node_profile as bn
 cap=getattr(bn,"NODE_LIMIT",bn.tn.LIMIT)
 # Preserve existing pure walker and capacity exactly. Only its specific
 # existing state syntax boundary can enter the checked virtual syntax path.
 try:return bn.locations(defs)
 except Error as e:
  if e.code!='E_SCOPE' or str(e)!='state/host/scheduler source is outside stable typed bundle profile':raise
 out={}
 for f,fn in defs.items():
  nodes=list(bn.walk(fn));state=[(p,x)for p,k,x in nodes if k=='stmt'and x['op']in ('spawn','emit','wait','join','atomic')]
  if not state:out.update(bn.locations({f:fn}));continue
  need(all(x['op']in ('emit','wait')for _,x in state),'E_SCOPE','spawn/join/atomic not admitted by this initial standard virtual activation support')
  # Same existing exact walker; register all logical operations/blocks.
  out[f,('body',)]='block'
  for p,k,x in nodes:
   if k=='expr':
    need(x['op']!='invoke','E_SCOPE','dynamic source remains outside virtual activation support')
    out[f,p]='expr'
    if x['op'] in ('call','closure'):
     ek='args'if x['op']=='call'else'captures'
     bn.exact(x,('op','target',ek));need(isinstance(x[ek],list)and all(type(e)is dict and set(e)=={'port','value'}and type(e['port'])is str for e in x[ek]),'E_SCOPE','exact ordered stable call edges required')
   elif k=='stmt':
    out[f,p]='stmt'
    if x['op']=='activate':
     for z in ('body','else'):
      if z in x:out[f,p+(z,)]='block'
   elif k=='match_arm':
    out[f,p]='case';out[f,p+('body',)]='block'
    if 'bind'in x:out[f,p+('bind',)]='binder'
  if isinstance(fn.get('exits'),dict):
   for tag in fn['exits']:out[f,('exits',tag)]='exit'
  need(len(out)<=cap,'E_RESOURCE','standard stable semantic registry budget')
 need(len(out)<=cap,'E_RESOURCE','standard stable semantic registry budget')
 return out

def actual_call(engine,source,rev,cmd,entry=None):
 engine.verify_pins();need(enabled(engine.policy)and engine.core_sha==FIXED==raw(engine.core),'E_ENGINE','explicit standard virtual execution and exact core required')
 with tempfile.TemporaryDirectory(prefix='standard-virtual-check-')as td:
  p=Path(td)/'source.json';p.write_bytes(canon(source));a=[str(engine.core),cmd,str(p),'--expect-source-sha',sha(source),'--revision',str(rev)]
  if entry:a+=['--entry',entry]
  q=subprocess.run(a,capture_output=True,timeout=45);need(len(q.stdout)<=64*1024*1024,'E_RESOURCE','actual core reply budget')
  x=json.loads(q.stdout)
 engine.verify_pins()
 if q.returncode or not x.get('ok'):raise Error(x.get('code','E_ENGINE'),x.get('message','actual checked virtual bundle refused'))
 need(x['source_sha256']==sha(source)and x['revision']==rev and x.get('independent_transport_verified')is True and x['source_kind']=='bundle_source','E_PIN','exact checked derived virtual transport identity')
 return x

def prepare(engine,source,rev):
 from typed_bundle_profile import eligibility
 root,orig=eligibility(source);ck=actual_call(engine,source,rev,'check');tr=actual_call(engine,source,rev,'translate');ir=tr['ir'];h=sha(ir);scope=engine.policy.execution
 need(ck['entry']==root and h==ck['checked_ir_sha256']==tr['checked_ir_sha256'] and ck['resolved_graph_sha256']==tr['resolved_graph_sha256'],'E_PIN','actual virtual checked wire differs')
 need(not(ir['imports']or ir['constraints']or ir['atomic_regions'])and all(f['id']in orig and not(f['effect_mask']&~scope['effect_ceiling'])and not f['requires_atomic']for f in ir['functions']),'E_SCOPE','actual checked effect bounds exceeded; no host/atomic/foreign/dynamic grant')
 need(all(c['entry']==root for c in engine.policy.doc['cases']),'E_POLICY','initial virtual case scope requires the exact linked root')
 proj={'source_sha256':sha(source),'engine_sha256':engine.core_sha,'rows':{},'resolved_graph_sha256':ck['resolved_graph_sha256'],'checked_ir_sha256':h,'actual_translate_receipt_sha256':sha(tr),'declared_definition_count':sum(v['section']=='defs'for v in orig.values()),'checked_function_count':len(ir['functions']),'virtual_execution_scope_sha256':sha(scope)}
 return {'check':ck,'projection':proj,'impact':engine.policy.impact(proj),'revision':rev,'source_sha256':sha(source),'ir':ir}
def result_semantics(r):
 obs,map_=r
 req=map_['causal']['required_relations']
 return {'status':obs['status'],'case_id':obs['case_id'],'items':[{k:x.get(k)for k in ('occurrence','channel','status','expected','actual')}for x in obs['items']],'relations':[{k:x.get(k)for k in ('kind','from','to','status','from_identity','to_identity')}for x in req]}
def observe(engine,source,p,case,require_match=True):
 policy=engine.policy;cid=case['id'];scope=policy.execution['cases'][cid];env=scope['environment'];caseinput={'args':case['args'],**env,'trace_limit':scope['trace_limit']};root=case['entry'];ir=p['ir'];h=sha(ir);s=sha(source);rev=p['revision']
 need(p['source_sha256']==s and h==p['projection']['checked_ir_sha256'],'E_PIN','exact virtual prepared source/IR')
 align,_,_,causal,sim,components=flow_evidence.components();sim.checked_scenario(caseinput);target=policy.goal_views[cid]['object']
 with tempfile.TemporaryDirectory(prefix='standard-virtual-observe-')as td:
  d=Path(td);sp=d/'source.json';ip=d/'ir.json';sp.write_bytes(canon(source));ip.write_bytes(canon(ir))
  # Independently admit exact checked IR on the same actual standard core.
  q=subprocess.run([str(engine.core),'check-ir',str(ip),'--expect-ir-sha',h,'--revision',str(rev)],capture_output=True,timeout=45);x=json.loads(q.stdout);need(q.returncode==0 and x.get('ok')and x['checked_ir_sha256']==x['checked_ir_raw_sha256']==h and x['revision']==rev,'E_PIN','independent checked IR differs')
  # Source-derived read-only flow view, NOT the accepted standard ProgramPin.
  transport={'store_id':None,'revision':'sha256:'+s,'snapshot_sha256':None,'source_sha256':s,'source_schema':'bind-bundle-v1'}
  checked={'program':transport,'checked_ir_sha256':h,'checked_ir_raw_sha256':h,'resolved_graph_sha256':p['check']['resolved_graph_sha256'],'scope_root_def_id':root,'compiler_sha256':engine.core_sha,'checker_sha256':engine.core_sha}
  graph=flow_view.derive(source,ir,transport,checked,None,'full');results=[];journals=[];mappings=[];graphs=[]
  for kind,f,k in [('source',sp,s),('checked-ir',ip,h)]:
   lock={'core_sha256':engine.core_sha,'raw_program_sha256':raw(f),'kind':kind,'expected_canonical_sha256':k,'revision':rev,'authority':None}
   r=sim.run_case(engine.core,f,lock,root,caseinput)
   need(r.get('trace_available') and r.get('status')=='actual_execution','E_PENDING','actual complete virtual trace required; unknown no publish')
   a=r['actual'];need(a.get('ok')and a.get('status')=='returned'and a['checked_ir_sha256']==h and a['entry']==root and a['revision']==rev and a['effect_mask']&~policy.execution['effect_ceiling']==0,'E_VALIDATOR','actual allowed virtual execution failed')
   j=sim.journal_for(lock,root,cid,caseinput,r);obj=causal.Evidence(j,sha(j),engine.core_sha);g=obj.report()
   obs,m=goal_trace_alignment.align_runtime_case(target,graph,j,obj,g,align,causal,checked_ir=ir)
   graphs.append(g);mappings.append((obs,m));journals.append(j);results.append(a)
   if kind=='source':flow_trace.overlay(graph,ir,j)
  a,b=results
  need(type(a.get('context'))is int and all(e.get('context')==e.get('target')==a['context'] for e in a['events']) and not a['late_events'],'E_VALIDATOR','actual message escaped exact self-activation scope')
  need(all(a.get(k)==b.get(k) for k in ('value','steps','cells','commits','events','late_events','status','effect_mask'))and a['trace']['events']==b['trace']['events'] and a['trace']['branches']==b['trace']['branches'],'E_EVIDENCE','actual source/IR virtual effects differ')
  obs_a,obs_b=map(result_semantics,mappings)
  need(obs_a==obs_b,'E_EVIDENCE','actual source/IR independently approved causal outcomes differ')
  status=obs_a['status']
  if require_match and (status!='observed_match'or canon(a['value'])!=canon(case['expected'])):
   e=Error('E_VALIDATOR'if status=='conflict'or canon(a['value'])!=canon(case['expected'])else'E_PENDING','independently approved virtual result/causal goal '+status+': '+cid);e.evidence={'case':cid,'expected':case['expected'],'actual':a['value'],'candidate_transport_sha256':s,'actual_goal':obs_a};raise e
  engine.verify_pins()
  return {'schema':'bind.standard-virtual-case-observation-v1','case':cid,'derived_transport_sha256':s,'actual_revision':rev,'checked_ir_sha256':h,'virtual_environment_sha256':sha(env),'approved_target_sha256':sha(target),'status':status,'source_ir_actual_agreement':True,'source':a,'ir':b,'source_journal':journals[0],'ir_journal':journals[1],'target_observation':obs_a,'source_alignment':{'observations':mappings[0][0],'runtime_leaf_alignment':mappings[0][1]},'ir_alignment':{'observations':mappings[1][0],'runtime_leaf_alignment':mappings[1][1]},'actual_causal_graphs':graphs,'scope':'fresh isolated virtual no-host executions; no live state publish'}
def verify(engine,source,p):
 from flat_profile import approval
 engine.verify_pins();approval.require_approved(p['impact']);cases=[]
 for c in engine.policy.doc['cases']:
  r=observe(engine,source,p,c);x=r['source'];cases.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(x['value']),'actual':x,'virtual_observation':r})
 return {'mode':'actual_standard_virtual_activation_vm','status':'tested','program_sha':sha(source),'spec_sha':engine.policy.hash,'pins':engine.pins,'checked':p['check'],'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':[],'not_all_inputs_proved':True,'virtual_execution_scope_sha256':sha(engine.policy.execution),'state_publish_scope':'source_revision_only; no live virtual state publication'}
def verify_stored(g,s,policy):
 need(g.get('virtual_execution_scope_sha256')==sha(policy.execution) and g.get('state_publish_scope')=='source_revision_only; no live virtual state publication','E_PIN','stored exact virtual scope missing')
 need([x['id']for x in g['cases']]==[c['id']for c in policy.doc['cases']],'E_PIN','stored virtual case coverage differs')
 for r,c in zip(g['cases'],policy.doc['cases']):
  v=r['virtual_observation'];a=v['source'];b=v['ir'];need(v['status']=='observed_match' and v['source_ir_actual_agreement'] and v['case']==c['id'] and v['actual_revision']==s['revision'] and v['checked_ir_sha256']==g['checked']['checked_ir_sha256'] and v['derived_transport_sha256']==g['transport_source_sha256'] and v['virtual_environment_sha256']==sha(policy.execution['cases'][c['id']]['environment']) and v['approved_target_sha256']==policy.execution['cases'][c['id']]['goal']['approved_sha256'] and a['value']==b['value']==c['expected'] and a['trace']['events']==b['trace']['events'] and r['actual']==a,'E_PIN','stored virtual case/source/IR/approval differs')
  u=v['source_alignment'];z=v['ir_alignment'];need(result_semantics((u['observations'],u['runtime_leaf_alignment']))==result_semantics((z['observations'],z['runtime_leaf_alignment']))==v['target_observation'],'E_PIN','stored independent source/IR observation does not match exact target proof')

def run_approved(engine,source,rev,args,entry,env,trace_limit):
 need(enabled(engine.policy),'E_SCOPE','no virtual authorization')
 rows=[c for c in engine.policy.doc['cases']if c['entry']==entry and c['args']==args and engine.policy.execution['cases'][c['id']]['environment']==env and engine.policy.execution['cases'][c['id']]['trace_limit']==trace_limit]
 need(len(rows)==1,'E_POLICY','virtual scenario is not the exact independently authorized case/environment')
 p=prepare(engine,source,rev);return observe(engine,source,p,rows[0])

def stable_anchors(snap,observation):
    """Current accepted source registry only; checked path is not a permanent ID."""
    registry=snap['relation_report']['identity_registry'];source=snap['source']
    if source.get('port_encoding')=='direct-static-v1':
        if snap["relation_report"]["editor_profile"]=="standard-0.1-workbench-direct-virtual":from standard_direct_virtual import defs_raw
        else:from direct_port_project import defs_raw
        defs=defs_raw(source)
    else:
        from unified_project_profile import views
        _,defs=views(source)
    table={}
    for i,row in registry['live'].items():
        if row['kind']!='stmt':continue
        f=row['definition_id'];path=row['path'];key='$/defs/'+f+'/'+('/'.join(str(x).replace('~','~0').replace('/','~1')for x in path))
        table[(f,key)]=(i,row)
    out=[]
    for x in observation['source_alignment']['runtime_leaf_alignment']['observed_value_witnesses']:
        a=x.get('checked_anchor',{});f=a.get('definition');p=a.get('path');entry=table.get((f,p));kind=x.get('actual_event_kind')
        if entry is None or kind not in ('event_emitted','event_resume_outcome'):continue
        i,row=entry;v=defs[f]
        for k in row['path']:v=v[k]
        need(v['op']==('emit'if kind=='event_emitted'else'wait'),'E_PIN','actual checked observer location differs from exact stable source node')
        out.append({'node_id':i,'definition_id':f,'node_sha':sha(v),'actual_pc':a['pc'],'actual_seq':x['seq'],'event_identity':x['event_id'],'target_occurrence':x['target_occurrence'],'status':x['value_status']})
    return out
