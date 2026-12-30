"""Closed callable input/result origin proof, exact already approved V57 policy.
No effect change or additional permissions. Reuse the existing dual VM Gate.
"""
import tempfile
from pathlib import Path
from flat_profile import need,Error,sha,canon
import standard_direct_lifecycle_wire as base
from closed_callable_execution import Policy,core_command,verify,verify_stored,observe,scalar_value,is_scalar_type,EFFECTS,PRIMS as V57_PRIMS,OPS,FIXED
# Existing pure scalar select admitted only with actual checked source/IR effect bound.
PRIMS=V57_PRIMS|{'select'}
from typed_bundle_profile import eligibility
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
  fn=ds[f];vs=set(fn.get('type_params',[]));need('returns'in fn and (is_scalar_type(fn['returns'],vs) or base.ci.result_owner(f) in interfaces) and 'exits'not in fn,'E_SCOPE','concrete/generic scalar or declared callable result only')
  result=base.ci.result_owner(f)
  if result in interfaces:
   z=interfaces[result][1];need(all(is_scalar_type(q['type'],vs)for q in z['ports'].values())and is_scalar_type(z['returns'],vs),'E_SCOPE','no nested callable result')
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
  elif value.get('op')=='call':
   i=base.ci.result_owner(value['target']);need(i in interfaces,'E_DYNAMIC','exact checked callable result origin required');arcs.add((i,dst))
  else:raise Error('E_DYNAMIC','callable input/result requires explicit known closure construction, proven forwarding or declared checked result')
 for f in sorted(reachable):
  for p,k,x in base.bn.walk(wd[f]):
   if k not in ('expr','stmt'):continue
   n=base.at(ds[f],p);op=n['op']
   if k=='stmt':
    need(op in ('bind','end','activate'),'E_SCOPE','closed local callable scope has only local scalar binding/control/return')
    if op=='bind':need(n['value']is not None,'E_SCOPE','unbind not admitted in closed callable scope')
    if op=='end' and base.ci.result_owner(f) in interfaces:feed(f,p+('value',),n['value'],base.ci.result_owner(f))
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
    val=n['value'];i=base.ci.interface_of(val,f,interfaces);need(i in interfaces,'E_DYNAMIC','exact declared checked invocation interface')
    allowed.add((f,p+('value',)));invokes[(f,p)]=i
 # All typed callable values must enter/leave only the proved edge sites.
 for f in sorted(reachable):
  for p,k,x in base.bn.walk(wd[f]):
   if k!='expr':continue
   n=base.at(ds[f],p)
   if n['op']=='closure'or(n['op']=='ref'and n.get('id')in interfaces)or(n['op']=='call'and base.ci.result_owner(n['target'])in interfaces):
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
 return {'schema':'bind.closed-callable-target-proof-v1','root':scope['entry'],'root_scalar_abi':roots,'reachable_definitions':sorted(reachable),'interface_targets':actual,'forwarding_edges':[list(x)for x in sorted(arcs)],'closure_constructions':constructs,'invocations':[{'owner':f,'path':list(p),'interface_id':interfaces[i][1]['interface_id'],'targets':sorted(shifts[i])}for (f,p),i in sorted(invokes.items())],'actual_effect_ceiling':EFFECTS,'actual_checked_instruction_count':sum(len(f['code'])for f in funcs),'scope':'closed callable input and result forwarding only; no host, state, scheduler, arbitrary local or data escape; no all-input behavior claim'}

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

