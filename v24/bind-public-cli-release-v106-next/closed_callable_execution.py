"""Explicit bounded local callable VM case policy. No effect reclassification.
All runtime closure origins must be proven on existing stable source edges,
not by matching names/shapes; actual V37 check/IR + VM execution remain mandatory.
"""
from __future__ import annotations
import copy,json,subprocess,tempfile
from pathlib import Path
from flat_profile import FlatPolicy,need,Error,sha,canon,file_sha
import standard_direct_callable as base
from typed_bundle_profile import eligibility
SCOPE='bind-standard-closed-callable-vm-scope-v1'
EFFECTS=1|128
MAX_STEPS=10000000
FIXED='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
PURE_SCALARS={'i64','bool'}
PRIMS={'add','sub','mul','div','mod','eq','ne','lt','le','gt','ge','and','or','not'}
OPS={'load','store','const','prim','call','closure','invoke','end','jump','jump_false'}

def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'E_POLICY','exact explicit closed callable scope fields')
class Policy(FlatPolicy):
 def __init__(self,doc,expected_sha):
  need(sha(doc)==expected_sha and 'execution'in doc,'E_POLICY','explicit independently selected closed callable policy digest required')
  d=copy.deepcopy(doc);scope=d.pop('execution');super().__init__(d,sha(d))
  exact(scope,('schema','entry','effect_ceiling','max_steps','max_frames','max_heap_objects','interface_targets'))
  need(scope['schema']==SCOPE and isinstance(scope['entry'],str)and scope['entry']and type(scope['effect_ceiling'])is int and scope['effect_ceiling']==EFFECTS and type(scope['max_steps'])is int and 0<scope['max_steps']<=MAX_STEPS and type(scope['max_frames'])is int and 1<=scope['max_frames']<=1024 and type(scope['max_heap_objects'])is int and 1<=scope['max_heap_objects']<=65536,'E_POLICY','exact bounded Heap|Dynamic interpreted execution only')
  targets=scope['interface_targets'];need(isinstance(targets,dict)and 0<len(targets)<=256,'E_POLICY','explicit finite interface target authority required')
  for i,ts in targets.items():
   need(isinstance(i,str)and i.startswith('callable:')and isinstance(ts,list)and 0<len(ts)<=256 and all(isinstance(t,str)and '::'in t for t in ts)and ts==sorted(set(ts)),'E_POLICY','exact sorted independent finite interface target ids')
  need(d['ordinary_rule_pins'] is None and all(c['entry']==scope['entry']for c in d['cases']),'E_POLICY','closed callable root-only original cases; no declared guard authority')
  self.doc=copy.deepcopy(doc);self.hash=expected_sha;self.execution=copy.deepcopy(scope);self.verify()
 def verify(self):
  super().verify();need(self.execution==self.doc['execution'],'E_POLICY','closed callable policy scope changed')

def is_scalar_type(t,vars):return isinstance(t,str)and t in PURE_SCALARS|vars
def scalar_value(x,t=None):
 return (type(x)is int and -(1<<63)<=x<(1<<63)and t in (None,'i64'))or(type(x)is bool and t in(None,'bool'))

def proof(s,wire,ir,scope):
 """Closed finite target dataflow over actual canonical source coordinates.
 Initial scope allows callable parameters, closure construction/capture, direct
 forwarding and invocation, but no generic hiding of a closure or local alias."""
 need(not s['role_scope']and not s['types'],'E_SCOPE','closed callable initial execution scope excludes role bridge and other authority adapters')
 ds=base.canonical_defs({'source':s});orig,wd=base.up.views(wire)
 funcs=ir['functions'];reachable={f['id'] for f in funcs};by_idx={f['index']:f['id'] for f in funcs}
 need(len(reachable)==len(funcs)==len(by_idx) and reachable<=set(ds)and scope['entry']in reachable,'E_PIN','exact actual checked source function set')
 need(len(reachable)<=512,'E_RESOURCE','bounded closed callable scope function limit')
 interfaces={i:(f,z)for i,(f,z)in base.ci.declared(s,encoded=True).items()if f in reachable}
 root=ds[scope['entry']];need(not root.get('type_params')and is_scalar_type(root.get('returns'),set()),'E_SCOPE','closed callable entry concrete scalar ABI only')
 need(all(is_scalar_type(p['type'],set())for p in root['ports'].values()),'E_SCOPE','no external callable, Any, resource, state or unconstrained root argument')
 roots={p['abi_name']:p['type'] for p in root['ports'].values()}
 shifts={i:set()for i in interfaces};arcs=set();allowed=set();invokes={};constructs=[];seen_calls=[]
 # Every callable type is declared inline; ordinary scalar/generic values
 # cannot carry callable references under this limited source discipline.
 for f in sorted(reachable):
  fn=ds[f];vs=set(fn.get('type_params',[]));need('returns'in fn and is_scalar_type(fn['returns'],vs) and 'exits'not in fn,'E_SCOPE','concrete/generic scalar returns only in closed callable scope')
  for i,p in fn['ports'].items():
   if i in interfaces:
    z=interfaces[i][1];need(all(is_scalar_type(q['type'],vs)for q in z['ports'].values())and is_scalar_type(z['returns'],vs),'E_SCOPE','no nested callable interface parameter/return')
   else:need(is_scalar_type(p['type'],vs),'E_SCOPE','no Any, heap data resource or unsupported scalar in closed scope')
 def feed(owner,path,value,dst):
  need(dst in interfaces,'E_REFERENCE','exact callable destination declaration')
  allowed.add((owner,path))
  if value.get('op')=='closure':
   target=value['target'];need(target in reachable,'E_REFERENCE','actual closure target outside checked scope')
   shifts[dst].add(target)
  elif value.get('op')=='ref':
   i=value['id'];need(i in interfaces and interfaces[i][0]==owner,'E_DYNAMIC','unproved callable forwarding origin');arcs.add((i,dst))
  else:raise Error('E_DYNAMIC','callable input requires explicit known closure construction or proven forwarding')
 for f in sorted(reachable):
  for p,k,x in base.bn.walk(wd[f]):
   if k not in ('expr','stmt'):continue
   n=base.at(ds[f],p);op=n['op']
   if k=='stmt':
    need(op in ('bind','end','activate'),'E_SCOPE','closed local callable scope has only local scalar binding/control/return')
    if op=='bind':need(n['value']is not None,'E_SCOPE','unbind not admitted in closed callable scope')
    continue
   need(op in ('const','ref','prim','call','closure','invoke'),'E_SCOPE','closed callable expression outside known subset')
   if op=='const':need(scalar_value(n['value']),'E_SCOPE','only exact scalar values; no embedded closures')
   elif op=='prim':need(n['name']in PRIMS,'E_SCOPE','non-whitelisted primitive: '+n['name'])
   elif op in ('call','closure'):
    target=n['target'];need(target in reachable,'E_REFERENCE','actual source static target outside checked graph')
    edgekey='args'if op=='call'else'captures'
    edges=n[edgekey];occupied={a['port_id']for a in edges}
    if op=='closure':
     constructs.append({'owner':f,'path':list(p),'target':target,'captured_ports':sorted(occupied)})
     need(not(set(ds[target]['ports'])-occupied)&set(interfaces),'E_DYNAMIC','uncaptured callable input of dynamic target requires nested interface proof')
    else:seen_calls.append({'owner':f,'path':list(p),'target':target})
    for j,a in enumerate(edges):
     if a['port_id']in interfaces:feed(f,p+(edgekey,j,'value'),a['value'],a['port_id'])
   elif op=='invoke':
    val=n['value'];i=val['id'];need(i in interfaces and interfaces[i][0]==f,'E_DYNAMIC','exact declared owned invocation interface')
    allowed.add((f,p+('value',)));invokes[(f,p)]=i
 # All typed callable values must enter/leave only the proved edge sites.
 for f in sorted(reachable):
  for p,k,x in base.bn.walk(wd[f]):
   if k!='expr':continue
   n=base.at(ds[f],p)
   if n['op']=='closure'or(n['op']=='ref'and n.get('id')in interfaces):
    need((f,p)in allowed,'E_DYNAMIC','closure escapes proven callable edge into unknown dataflow')
 # Monotone target-set propagation; no invented target based on shape.
 changed=True
 while changed:
  changed=False
  for a,b in arcs:
   prev=len(shifts[b]);shifts[b]|=shifts[a];changed|=len(shifts[b])!=prev
 need(all(shifts[i]for i in shifts),'E_DYNAMIC','unresolved callable input origin in checked scope')
 actual={interfaces[i][1]['interface_id']:sorted(ts)for i,ts in shifts.items()}
 need(actual==scope['interface_targets'],'E_POLICY','actual finite closure target set differs from independent approval')
 need(bool(invokes),'E_SCOPE','explicit closure execution policy requires actual checked invocation source')
 # Independent actual wire is checked by core; additionally restrict every
 # serialized instruction, not merely the reported effect summary.
 for g in funcs:
  need(type(g['effect_mask'])is int and not(g['effect_mask']&~EFFECTS)and g['requires_atomic'] is False,'E_SCOPE','actual checked effects outside closed Heap/Dynamic scope')
  for ins in g['code']:
   op=ins['op'];need(op in OPS,'E_SCOPE','actual IR opcode outside closed callable scope: '+op)
   if op=='prim':need(ins.get('primitive')in PRIMS,'E_SCOPE','actual IR primitive outside local scalar subset')
   if op in ('call','closure'):
    need(type(ins['a'])is int and ins['a']in by_idx,'E_PIN','actual checked static target index')
    found=by_idx[ins['a']]
    candidates=constructs if op=='closure'else seen_calls
    need(any(x['owner']==g['id']and x['target']==found and ins['path']=='$/defs/'+g['id']+'/'+'/'.join(map(str,x['path'])) for x in candidates),'E_PIN','actual checked static target not in source proof')
   if op=='invoke':
    need(any(f==g['id'] and ins['path']=='$/defs/'+f+'/'+'/'.join(map(str,p)) and [interfaces[i][1]['ports'][a['port_id']]['abi_name']for a in base.at(ds[f],p)['args']]==ins['literal']for (f,p),i in invokes.items()),'E_PIN','actual checked ordered invocation not in explicit interface source')
 return {'schema':'bind.closed-callable-target-proof-v1','root':scope['entry'],'root_scalar_abi':roots,'reachable_definitions':sorted(reachable),'interface_targets':actual,'forwarding_edges':[list(x)for x in sorted(arcs)],'closure_constructions':constructs,'invocations':[{'owner':f,'path':list(p),'interface_id':interfaces[i][1]['interface_id'],'targets':sorted(shifts[i])}for (f,p),i in sorted(invokes.items())],'actual_effect_ceiling':EFFECTS,'actual_checked_instruction_count':sum(len(f['code'])for f in funcs),'scope':'closed callable input forwarding only; no host, state, scheduler, arbitrary local or data escape; no all-input behavior claim'}

def core_command(engine,cmd,path,expected,rev,case=None,args_path=None):
 engine.verify_pins();engine.policy.verify();need(engine.core_sha==FIXED==file_sha(engine.core),'E_ENGINE','exact V37 closed callable core')
 need(file_sha(path)==expected,'E_PIN','exact raw source/IR transport bytes before actual core')
 ir=cmd in ('check-ir','run-ir');a=[str(engine.core),cmd,str(path),'--expect-ir-sha'if ir else'--expect-source-sha',expected,'--revision',str(rev)]
 if case is not None:a+=['--entry',case['entry'],'--args-file',str(args_path),'--mode','interpreted','--budget',str(engine.policy.execution['max_steps']),'--max-frames',str(engine.policy.execution['max_frames']),'--heap-objects',str(engine.policy.execution['max_heap_objects'])]
 try:r=subprocess.run(a,capture_output=True,timeout=60)
 except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual closed callable VM bounded timeout')from e
 need(len(r.stdout)<=64*1024*1024,'E_RESOURCE','actual core receipt bound')
 x=json.loads(r.stdout);need(type(x.get('ok'))is bool and (r.returncode==0)==x['ok'],'E_ENGINE','actual closed callable core status')
 if not x['ok']:
  e=Error(x.get('code','E_ENGINE'),x.get('message','actual closed callable core refused'));e.evidence=x;raise e
 engine.verify_pins();need(file_sha(path)==expected==x['input_raw_sha256'] and x['revision']==rev and x['independent_transport_verified'] is True and (x['checked_ir_sha256']==x['checked_ir_raw_sha256']==expected if ir else x['source_sha256']==expected and x['source_kind']=='bundle_source'),'E_PIN','actual core source/IR identity differs')
 return x

def prepare(engine,s,rev):
 engine.policy.verify();wire,_,_=base.wire_from_direct(s);source=base.up.lower(wire);root,orig=eligibility(source);h=sha(source)
 with tempfile.TemporaryDirectory(prefix='bind-closed-check-')as td:
  p=Path(td)/'source.json';p.write_bytes(canon(source));ck=core_command(engine,'check',p,h,rev);tr=core_command(engine,'translate',p,h,rev)
  ir=tr['ir'];ih=sha(ir);need(type(ir.get('schema'))is int and ir['schema']==1 and set(ir)=={'schema','entry','functions','imports'}and ir['imports']==[],'E_SCOPE','exact independently verified ordinary schema1 closure transport only')
  need(ck['entry']==root==engine.policy.execution['entry'] and ih==ck['checked_ir_sha256']==tr['checked_ir_sha256']and ck['resolved_graph_sha256']==tr['resolved_graph_sha256'],'E_PIN','actual closed callable transport/root differs')
  need(type(ck['effect_mask'])is int and ck['effect_mask']==EFFECTS and ck['requires_atomic']is False and ck['may_pause']is True,'E_SCOPE','actual checked effects exceed or differ from approved closed Heap/Dynamic scope')
  target=proof(s,wire,ir,engine.policy.execution)
  for c in engine.policy.doc['cases']:
   abi=target['root_scalar_abi'];need(set(c['args'])==set(abi) and all(scalar_value(c['args'][k],t)for k,t in abi.items()) and scalar_value(c['expected']),'E_POLICY','exact approved external scalar input/value only')
  ip=Path(td)/'ir.json';ip.write_bytes(canon(ir));ic=core_command(engine,'check-ir',ip,ih,rev)
  need(ic['entry']==root and ic['effect_mask']==ck['effect_mask']and ic['may_pause']==ck['may_pause']and ic['requires_atomic']is False,'E_PIN','actual independent checked IR effect metadata differs')
 proj={'source_sha256':sha(s),'transport_source_sha256':h,'engine_sha256':engine.core_sha,'rows':{},'resolved_graph_sha256':ck['resolved_graph_sha256'],'checked_ir_sha256':ih,'actual_translate_receipt_sha256':sha(tr),'independent_ir_check_sha256':sha(ic),'declared_definition_count':sum(v['section']=='defs'for v in orig.values()),'checked_function_count':len(ir['functions']),'closed_callable_scope_sha256':sha(engine.policy.execution),'closed_callable_proof_sha256':sha(target)}
 return {'check':ck,'projection':proj,'impact':engine.policy.impact(proj),'revision':rev,'source_sha256':sha(s),'transport_source_sha256':h,'compat_source_sha256':sha(wire),'ir':ir,'proof':target}

def observe(engine,s,p,c,require_expected=True):
 source=engine.lower(s);h=sha(source);ir=p['ir'];ih=sha(ir);rev=p['revision']
 need(p['source_sha256']==sha(s)and p['transport_source_sha256']==h and p['projection']['checked_ir_sha256']==ih and p['projection']['closed_callable_proof_sha256']==sha(p['proof']) and c in engine.policy.doc['cases'],'E_PIN','actual exact prepared closed callable case')
 with tempfile.TemporaryDirectory(prefix='bind-closed-run-')as td:
  d=Path(td);sp=d/'source.json';ip=d/'ir.json';ap=d/'args.json'
  sp.write_bytes(canon(source));ip.write_bytes(canon(ir));ap.write_bytes(canon(c['args']))
  a=core_command(engine,'run',sp,h,rev,c,ap);need(file_sha(ap)==sha(c['args']),'E_PIN','actual source argument file changed');b=core_command(engine,'run-ir',ip,ih,rev,c,ap);need(file_sha(ap)==sha(c['args']),'E_PIN','actual IR argument file changed')
 for x in (a,b):
  need(x['checked_ir_sha256']==ih and x['entry']==c['entry']and x['mode']=='interpreted' and x['requested_mode']=='interpreted'and x['status']=='returned'and x['effect_mask']==EFFECTS and x['requires_atomic']is False and x['may_pause']is True and x['host_admission']['profiles']==[]and not x['host_admission']['input_endpoint_configured']and not x['host_admission']['output_endpoint_configured']and 0<x['steps']<=engine.policy.execution['max_steps'] and 0<x['peak_frames']<=engine.policy.execution['max_frames'] and x['managed_gc']['limit']==engine.policy.execution['max_heap_objects'] and x['managed_gc']['peak_live_observed']<=engine.policy.execution['max_heap_objects'] and x['managed_gc']['external_heap_exposure_disables_auto']is False,'E_VALIDATOR','actual closed callable VM execution or scope differs')
 need(a['resolved_graph_sha256']==p['check']['resolved_graph_sha256'] and canon(a['value'])==canon(b['value']) and a['steps']==b['steps'] and a['managed_gc']==b['managed_gc'],'E_EVIDENCE','actual source and independently loaded IR results differ')
 if require_expected and canon(a['value'])!=canon(c['expected']):
  e=Error('E_VALIDATOR','actual independent closed callable case differs: '+c['id']);e.evidence={'case':c['id'],'expected':c['expected'],'actual':a['value'],'actual_core':a};raise e
 return {'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(a['value']),'actual':a,'independent_ir_actual':b,'source_ir_actual_agreement':True}

def verify(engine,s,p):
 from flat_profile import approval
 engine.policy.verify();approval.require_approved(p['impact'])
 cases=[observe(engine,s,p,c)for c in engine.policy.doc['cases']]
 return {'mode':'actual_standard_closed_callable_vm','status':'tested','program_sha':sha(s),'spec_sha':engine.policy.hash,'pins':engine.pins,'checked':p['check'],'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':[],'not_all_inputs_proved':True,'transport_source_sha256':p['transport_source_sha256'],'compat_source_sha256':p['compat_source_sha256'],'closed_callable_scope_sha256':sha(engine.policy.execution),'closed_callable_proof':p['proof'],'state_publish_scope':'source_revision_only; no live state or native publication'}

def verify_stored(engine,s):
 g=s['gate'];policy=engine.policy;policy.verify();need(g['mode']=='actual_standard_closed_callable_vm'and g['closed_callable_scope_sha256']==sha(policy.execution) and g['projection']['closed_callable_proof_sha256']==sha(g['closed_callable_proof'])and g['closed_callable_proof']['interface_targets']==policy.execution['interface_targets']and g['state_publish_scope']=='source_revision_only; no live state or native publication','E_PIN','stored closed callable authority scope/proof differs')
 need(len(g['cases'])==len(policy.doc['cases']),'E_PIN','stored original closed callable case count')
 for r,c in zip(g['cases'],policy.doc['cases']):
  a=r['actual'];b=r['independent_ir_actual'];need(r['id']==c['id']and r['entry']==c['entry'] and r['args_sha256']==sha(c['args'])and r['expected_sha256']==sha(c['expected'])==r['actual_sha256']==sha(a['value'])==sha(b['value'])and a['steps']==b['steps']and r['source_ir_actual_agreement']is True and a['checked_ir_sha256']==b['checked_ir_sha256']==g['checked']['checked_ir_sha256']and a['revision']==b['revision']==s['revision']and a['source_sha256']==g['transport_source_sha256'] and b['checked_ir_raw_sha256']==g['checked']['checked_ir_sha256']and a['effect_mask']==b['effect_mask']==EFFECTS and a['host_admission']['profiles']==b['host_admission']['profiles']==[] and a['managed_gc']==b['managed_gc'] and a['managed_gc']['limit']==policy.execution['max_heap_objects'] and a['peak_frames']<=policy.execution['max_frames'] and b['peak_frames']<=policy.execution['max_frames'],'E_PIN','stored source/IR exact original case coverage differs')
