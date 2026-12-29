"""Explicit optional host execution scope for the existing composed Project.

Candidate gates use fresh sandboxed-in-language interpreted processes,
ordinary typed managed cells only. Nothing publishes heap values or claims
external/transaction rollback. Old pure profile files and policy format stay
unchanged. This is an independent next-profile adapter, not a new authority.
"""
from __future__ import annotations
import copy,json,sys,tempfile,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parent
sys.path.insert(0,str(ROOT/'bind-composed-authority-next'))
import source_profile as base
from source_profile import ComposedPolicy,ComposedEngine,ComposedProfile,Project,pin,project,approval,Error,need,canon,sha,file_sha,new_project,semantic_nodes
from flat_profile import FlatEngine,source_profile as flat_source
CORE=ROOT/'bind-jvm-header-next/build/bind-core'
CORE_SHA='d565a851c6301da8029ae8a7e736be09be6256addc73ee28b92d53e43a15d3b9'
SCHEMA='bind-isolated-local-heap-v1'
EFFECT_HEAP=1
def closed(t,*,cell=False,depth=0):
 if depth>48:return False
 if isinstance(t,str):return t in ('i64','bool','text','unit')
 if not isinstance(t,dict):return False
 if set(t)=={'kind','bits','signed'}:return t['kind']=='int'and type(t['bits'])is int and t['bits']in (8,16,32,64)and type(t['signed'])is bool
 if set(t)=={'cell'}:return cell and closed(t['cell'],depth=depth+1)
 if set(t)=={'list'}:return closed(t['list'],depth=depth+1)
 if set(t)=={'record'}or set(t)=={'sum'}:
  xs=next(iter(t.values()));return isinstance(xs,dict)and all(closed(v,depth=depth+1)for v in xs.values())
 return False
def transport_interface(f):
 return all(closed(v)for v in f['params'].values())and closed(f['returns'])
class Policy(ComposedPolicy):
 def __init__(self,doc,expected_sha):
  need(isinstance(doc,dict)and 'execution'in doc and sha(doc)==expected_sha,'E_POLICY','explicit trusted local-state execution policy digest required')
  scope=copy.deepcopy(doc['execution']);ordinary=copy.deepcopy(doc);del ordinary['execution']
  super().__init__(ordinary,sha(ordinary))
  need(isinstance(scope,dict)and set(scope)=={'schema','effect_ceiling','replay_runs','trace_limit','roots'}and scope['schema']==SCHEMA and type(scope['effect_ceiling'])is int and scope['effect_ceiling']==EFFECT_HEAP and type(scope['replay_runs'])is int and scope['replay_runs']==2 and type(scope['trace_limit'])is int and 16<=scope['trace_limit']<=1024,'E_POLICY','exact isolated heap execution scope required')
  roots=scope['roots'];need(isinstance(roots,dict)and set(roots)=={c['entry']for c in self.ordinary.doc['cases']},'E_POLICY','each independently selected case root needs exact approved initializer scope')
  for root, row in roots.items():
   need(isinstance(row,dict)and set(row)=={'initializers'}and isinstance(row['initializers'],dict)and bool(row['initializers'])and len(row['initializers'])<=16 and all(isinstance(k,str)and k and type(n)is int and 1<=n<=16 for k,n in row['initializers'].items()),'E_POLICY','bounded explicit constructor cardinality required')
  self.doc=copy.deepcopy(doc);self.hash=expected_sha;self.execution=scope
  self.verify()
 def verify(self):
  super().verify()
  need(self.execution==self.doc['execution'],'E_POLICY','isolated execution scope changed')
def scope_source(source,execution):
 flat_source(source)
 defs=source['defs'];need(0<len(defs)<=64,'E_RESOURCE','bounded whole checked definition set for isolated state admission')
 init={k for r in execution['roots'].values()for k in r['initializers']}
 need(init<=set(defs) and set(execution['roots'])<=set(defs) and source['entry']in execution['roots'],'E_RECONFIRM','approved instance constructor/root missing')
 for id,f in defs.items():
  need(not f.get('type_params')and all(closed(t,cell=True)for t in f['params'].values())and closed(f['returns'],cell=True),'E_PENDING','closed typed value/cell functions only for local-state execution: '+id)
  if id in execution['roots']:need(transport_interface(f),'E_PENDING','no cell/ref/opaque/Any through approved external root: '+id)
  if isinstance(f['returns'],dict)and set(f['returns'])=={'cell'}:
   need(id in init,'E_PENDING','only explicitly approved constructor can return an instance capability: '+id)
  # Constructor is a regular ordinary Def with exact direct alloc of a
  # transport value. For this first test gate it cannot recursively allocate,
  # accept incoming refs, or hide another constructor inside arbitrary code.
  if id in init:
   need(isinstance(f['returns'],dict)and set(f['returns'])=={'cell'}and all(closed(v)for v in f['params'].values()),'E_RECONFIRM','constructor interface not a fresh closed typed heap value: '+id)
   body=f['body'];needle=body[0].get('value')if isinstance(body,list)and len(body)==1 and body[0].get('op')=='end'else None
   need(isinstance(needle,dict)and needle.get('op')=='prim'and needle.get('name')=='alloc'and len(needle.get('args',[]))==1,'E_PENDING','constructor must directly return one ordinary alloc of explicit value: '+id)
   for _,kind,n in semantic_nodes(needle['args'][0],kind='expr'):
    if kind=='expr':need(n['op'] in ('const','const_int','ref','list','record'),'E_PENDING','constructor initializer closed value only: '+id)
  for _,kind,n in semantic_nodes(f):
   if kind in ('stmt','expr'):
    op=n['op']
    need(op not in ('closure','invoke','atomic','spawn','join','emit','wait','match','variant'),'E_PENDING','local-state trace cut excludes dynamic, pausing, transactional and sum operations: '+id)
    if op=='prim':
     name=n['name'];need(name not in ('cell_read','cell_write','now','context_id','group_new','group_close','group_cancel'),'E_PENDING','not local heap state: '+name)
     if name=='alloc':need(id in init,'E_PENDING','heap allocation outside approved ordinary constructor: '+id)
 return init
class IsolatedHeapEngine(FlatEngine):
 def __init__(self,policy,execution,core,core_sha):
  self.execution=copy.deepcopy(execution);super().__init__(policy,core,core_sha)
  self.components['isolated_heap_adapter']=Path(__file__).resolve()
  self.pins['isolated_heap_adapter']=file_sha(self.components['isolated_heap_adapter'])
  self.pins['approved_execution_scope']=sha(self.execution)
  self.verify_pins()
 def verify_pins(self):
  super().verify_pins()
  if 'approved_execution_scope'in self.pins:need(self.pins['approved_execution_scope']==sha(self.execution),'E_POLICY','local-state execution scope altered')
 def _actual(self,source,revision,command,entry,args,require_ok,trace=False):
  self.verify_pins();scope_source(source,self.execution)
  with tempfile.TemporaryDirectory(prefix='isolated-heap-admission-',dir=H)as work:
   d=Path(work);f=d/'source.json';f.write_bytes(canon(source));source_sha=sha(source)
   cmd=[str(self.core),command,str(f),'--expect-source-sha',source_sha,'--revision',str(revision),'--entry',entry]
   if command=='run':
    a=d/'args.json';a.write_bytes(canon(args));cmd+=['--args-file',str(a),'--mode','interpreted','--budget','15000000']
    if trace:cmd+=['--trace-limit',str(self.execution['trace_limit'])]
   try:r=subprocess.run(cmd,capture_output=True,timeout=30)
   except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual fresh isolated run deadline; no publish')from e
  self.verify_pins()
  need(len(r.stdout)<=64*1024**2,'E_RESOURCE','actual core response too large')
  x=json.loads(r.stdout);need(isinstance(x,dict)and type(x.get('ok'))is bool and (r.returncode==0)==x['ok'],'E_ENGINE','actual core response invalid')
  need(x.get('source_sha256')==source_sha and x.get('revision')==revision,'E_PIN','actual execution source/revision mismatch')
  if require_ok and not x['ok']:
   e=Error(x.get('code','E_ADMISSION'),x.get('message','actual core rejected candidate'));e.evidence={'candidate_source_sha256':source_sha,'actual_core':x};raise e
  if x['ok']:
   need(x.get('entry')==entry and type(x.get('effect_mask'))is int and x['effect_mask'] in (0,EFFECT_HEAP)and x.get('requires_atomic') is False and x.get('may_pause') is False,'E_PENDING','actual checked definition exceeds isolated heap/synchronous effect ceiling: '+entry)
   need(x.get('mode')=='interpreted','E_PENDING','no alternate runtime admission')
   need(x.get('admission_profile')!='checked_sum_in_memory','E_PENDING','sum plus required complete local-instance trace not admitted')
  return x
 def lifecycle(self,x,source,entry):
  tr=x.get('trace')
  need(isinstance(tr,dict)and tr.get('event_stream_complete')is True and tr.get('omitted_events',0)==0,'E_PENDING','actual complete per-instance observation required')
  approved=self.execution['roots'][entry]['initializers'];all_init=scope_source(source,self.execution)
  events=tr.get('events',[]);counts={k:0 for k in all_init};refs=[]
  for e in events:
   k=e.get('definition')
   if k in all_init and e.get('kind')=='return':
    v=e.get('value',{});need(v.get('kind')=='ref'and v.get('inspection_only')is True and isinstance(v.get('value'),dict),'E_PIN','constructor did not return actual inspection reference')
    counts[k]+=1;refs.append(v['value'])
  need({k:n for k,n in counts.items()if n}==approved and len({canon(v)for v in refs})==len(refs),'E_VALIDATOR','actual fresh constructor count or distinct instances differ from independently approved scope')
  return {'constructor_counts':{k:n for k,n in sorted(counts.items())if n},'distinct_returned_inspection_refs':len(refs),'event_stream_complete':True,'trace_sha256':sha(tr),'scope':'same fresh run only; references are inspection labels, not serialized state/capability'}
 def call(self,source,revision,command,*,entry=None,args=None,require_ok=True):
  ent=entry or source['entry'];need(ent in source['defs'],'E_REF','unknown source entry')
  if command=='check':return self._actual(source,revision,'check',ent,None,require_ok)
  need(command=='run'and ent in self.execution['roots'] and transport_interface(source['defs'][ent]),'E_PENDING','run only explicit approved instance root with transport-safe inputs/results')
  # Check the actual selected entry BEFORE running. Do not use a runtime
  # effect receipt after possible unauthorized activity to grant permission.
  self._actual(source,revision,'check',ent,None,True)
  first=self._actual(source,revision,'run',ent,args,require_ok,True)
  if not first['ok']:return first
  a=self.lifecycle(first,source,ent)
  second=self._actual(source,revision,'run',ent,args,True,True);b=self.lifecycle(second,source,ent)
  keys=('value','steps','peak_frames','status','effect_mask','constraint_receipts','checked_ir_sha256')
  av={k:first.get(k)for k in keys};bv={k:second.get(k)for k in keys}
  need(canon(av)==canon(bv)and a['constructor_counts']==b['constructor_counts']and a['distinct_returned_inspection_refs']==b['distinct_returned_inspection_refs'],'E_VALIDATOR','fresh isolated replay observations differ')
  return {**first,'isolated_replay':{'schema':'bind-isolated-local-heap-replay-v1','source_sha256':sha(source),'program_revision':revision,'entry':ent,'args_sha256':sha(args),'observations_sha256':sha(av),'fresh_processes':2,'same_actual_observations':True,'first':a,'second':b,'scope':'ephemeral heap only; no live-state publish, no cross-run reference identity'}}
 def prepare(self,source,revision):
  # Normal independent approval projection/preparation plus whole-source
  # actual definition effect checks, including otherwise unselected helpers.
  prepared=super().prepare(source,revision);whole={}
  for id in sorted(source['defs']):
   x=prepared['check']if id==source['entry']else self.call(source,revision,'check',entry=id)
   whole[id]={'actual_effect_mask':x['effect_mask'],'check_receipt_sha256':sha(x),'may_pause':x['may_pause'],'requires_atomic':x['requires_atomic']}
  return {**prepared,'whole_definition_effects':whole}
 def verify(self,source,prepared):
  need(set(prepared['whole_definition_effects'])==set(source['defs'])and all(r['actual_effect_mask']in (0,1)and r['may_pause']is False and r['requires_atomic']is False for r in prepared['whole_definition_effects'].values()),'E_PIN','all actual definition effects required')
  g=super().verify(source,prepared)
  need(all(c['actual']['isolated_replay']['same_actual_observations']for c in g['cases']),'E_PIN','actual fresh replay evidence required')
  return {**g,'isolated_execution_scope':copy.deepcopy(self.execution),'whole_definition_effects':prepared['whole_definition_effects'],'state_publish_scope':'source_revision_only; ephemeral runtime instances never published'}
class Engine(ComposedEngine):
 def __init__(self,policy,core=CORE,core_sha=CORE_SHA):
  # The same old composition interface, with an explicit execution policy
  # instead of changing pure FlatEngine or old composed profile bytes.
  need(core_sha==CORE_SHA,'E_ENGINE','isolated local-heap execution scope is tested with this exact supported core; explicit new-profile admission needed for another core')
  self.policy=policy;self.inner=IsolatedHeapEngine(policy.ordinary,policy.execution,core,core_sha)
  self.core=self.inner.core;self.core_sha=self.inner.core_sha
  self.components={'composed_profile_adapter':Path(base.__file__).resolve(),'source_projection':Path(base.roles.__file__).resolve(),'semantic_edit_planner':Path(base.semantic_edit.__file__).resolve(),'object_view_projection':ROOT/'bind-object-model-unify/experiments/object_view.py','isolated_state_composition':Path(__file__).resolve()}
  self.pins={**self.inner.pins,**{k:file_sha(v)for k,v in self.components.items()}};self.verify_pins()
class Profile(ComposedProfile):
 def __init__(self,policy,core=CORE,core_sha=CORE_SHA):
  self.policy=policy;self.engine=Engine(policy,core,core_sha)
 def verify_snapshot(self,s):
  super().verify_snapshot(s);g=s['gate']['actual_derived_gate']
  need(g.get('isolated_execution_scope')==self.policy.execution and g.get('state_publish_scope')=='source_revision_only; ephemeral runtime instances never published' and set(g['whole_definition_effects'])==set(s['source']['defs']),'E_PIN','isolated state evidence missing')
  derived,_,_=project(s['source']);effects=g['whole_definition_effects']
  need(all(set(v)=={'actual_effect_mask','check_receipt_sha256','may_pause','requires_atomic'} and type(v['actual_effect_mask'])is int and v['actual_effect_mask']in (0,1) and v['may_pause']is False and v['requires_atomic']is False and isinstance(v['check_receipt_sha256'],str)and len(v['check_receipt_sha256'])==64 for v in effects.values()),'E_PIN','stored whole definition effect proof differs')
  cases=self.policy.ordinary.doc['cases']
  need(isinstance(g['cases'],list)and [x['id']for x in g['cases']]==[x['id']for x in cases],'E_PIN','approved case evidence missing or reordered')
  for row,c in zip(g['cases'],cases):
   x=row['actual'];r=x.get('isolated_replay',{});ent=c['entry']
   need(row['entry']==ent and row['args_sha256']==sha(c['args'])and row['expected_sha256']==sha(c['expected'])==row['actual_sha256']==sha(x['value'])and canon(x['value'])==canon(c['expected']),'E_PIN','stored actual case differs from independent expectation')
   keys=('value','steps','peak_frames','status','effect_mask','constraint_receipts','checked_ir_sha256')
   need(r.get('source_sha256')==g['program_sha']==x['source_sha256'] and r.get('program_revision')==s['revision']==x['revision']and r.get('entry')==ent==x['entry']and r.get('args_sha256')==sha(c['args'])and r.get('same_actual_observations') is True and r.get('fresh_processes')==2 and r.get('observations_sha256')==sha({k:x.get(k)for k in keys}),'E_PIN','fresh replay proof mismatch')
   a=self.engine.inner.lifecycle(x,derived,ent)
   need(r.get('first')==a and r.get('second',{}).get('constructor_counts')==a['constructor_counts']and r.get('second',{}).get('distinct_returned_inspection_refs')==a['distinct_returned_inspection_refs']and r.get('second',{}).get('event_stream_complete') is True,'E_PIN','stored constructor/replay scope differs')
