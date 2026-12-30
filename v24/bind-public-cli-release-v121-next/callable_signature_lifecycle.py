"""One exact callable-signature addition transaction on existing V58 closed authority.
Everything derives from current stable canonical source and accepted finite target proof.
No separate interface registry, no guessed runtime target or missing argument.
"""
from __future__ import annotations
import copy
import standard_direct_result as base
from flat_profile import need,sha,canon,pin,at,Error
MAX_SITES=256

def exact(x,keys):base.bn.exact(x,keys)
def owner_map(s):return base.ci.declared(s['source'],encoded=True)
def _closure_node(x,i):
 if i.startswith('return:'):return x['returns']['closure']
 return x['ports'][i]['type']['closure']
def leaf(x):return base.up.leaf(x)
def _origin(n,owner,interfaces):
 """Return exact known callable-flow source (not by matching signatures)."""
 if n.get('op')=='closure':return ('target',n['target'])
 if n.get('op')=='ref' and n.get('id')in interfaces:return ('interface',n['id'])
 if n.get('op')=='call':
  i=base.ci.result_owner(n['target'])
  if i in interfaces:return ('interface',i)
 return None

def draft(s,d):
 exact(d,('result_definition_id','expected_definition_sha','new_port','type','display_index','body_leaves'))
 ds=base.canonical_defs(s);f=d['result_definition_id'];need(f in ds and sha(ds[f])==d['expected_definition_sha'],'E_STALE','exact callable result definition fingerprint')
 name=d['new_port'];need(base.cr.label(name)and d['type']=='i64'and type(d['display_index'])is int and isinstance(d['body_leaves'],list),'E_EDIT','explicit new scalar i64 callable port and placement')
 interfaces=owner_map(s);selected=base.ci.result_owner(f);need(selected in interfaces,'E_REFERENCE','exact declared callable result owner')
 proof=s['gate'].get('closed_callable_proof');need(isinstance(proof,dict),'E_PENDING','accepted independently approved finite callable target proof required')
 approved=proof['interface_targets'];by_i={z['interface_id']:i for i,(owner,z)in interfaces.items()}
 need(set(approved)<=set(by_i)and interfaces[selected][1]['interface_id']in approved,'E_PENDING','selected interface not in exact checked finite target proof')
 targets={by_i[i]:set(v)for i,v in approved.items()};affected={selected};closure_targets=set()
 # Include all proven interfaces sharing a concrete target or explicit forwarding edge.
 changed=True
 while changed:
  old=(len(affected),len(closure_targets))
  for i in affected:closure_targets|=targets[i]
  for i,t in targets.items():
   if t&closure_targets:affected.add(i)
  for a,b in proof['forwarding_edges']:
   need(a in targets and b in targets,'E_PIN','accepted callable forwarding edges differ')
   if a in affected or b in affected:affected|={a,b}
  changed=old!=(len(affected),len(closure_targets))
 need(closure_targets and closure_targets<=set(ds),'E_PENDING','actual concrete target set missing')
 reg=s['relation_report']['identity_registry'];paths={base.tn.loc(v):i for i,v in reg['live'].items()}
 def row(owner,p,i):return {'definition_id':owner,'path':list(p),'node_id':i,'old_node_sha':sha(at(ds[owner],p))}
 interface_rows=[]
 for i in sorted(affected):
  owner,z=interfaces[i];need(0<=d['display_index']<=len(z['ports']) and all(p['name']!=name and p['abi_name']!=name for p in z['ports'].values()),'E_EDIT','new callable parameter placement/name conflicts')
  need(len(z['ports'])<256,'E_RESOURCE','bounded callable ports')
  interface_rows.append({'owner':i,'definition_id':owner,'interface_id':z['interface_id'],'old_interface_sha':sha(z),'new_port_id':base.ci.cpid(i,len(z['ports'])+1),'old_display_order':list(z['port_display_order']),'new_display_index':d['display_index'],'approved_targets':sorted(targets[i])})
 # Every closure construct for changed concrete functions, including dead or
 # other package definitions, must be part of the actual accepted proof.
 known_constructs={(x['owner'],tuple(x['path']),x['target'])for x in proof['closure_constructions']}
 invokes=[];calls=[];constructs=[]
 # Use accepted stable semantic registry and exact walker, not heuristic JSON scans.
 wire,_,_=base.wire_from_direct(s['source']);orig,wd=base.up.views(wire)
 for owner,fn in ds.items():
  need(owner not in s['source']['role_scope'],'E_SCOPE','callable lifecycle only exact ordinary closed source')
  for p,k,old_node in base.bn.walk(wd[owner]):
   if k not in ('expr','stmt'):continue
   n=at(fn,p);op=n['op']
   if k=='expr'and op=='invoke':
    i=base.ci.interface_of(n['value'],owner,interfaces)
    if i in affected:
     nid=paths[owner,p];invokes.append({**row(owner,p,nid),'interface_owner':i,'interface_id':interfaces[i][1]['interface_id'],'old_evaluation_ports':[a['port_id']for a in n['args']]})
   if k=='expr'and op in ('call','closure'):
    target=n['target'];edges=n['args'if op=='call'else'captures']
    if target in closure_targets:
     if op=='closure':
      need((owner,p,target)in known_constructs,'E_DYNAMIC','unproved closure construction to affected concrete target: '+target)
      constructs.append({**row(owner,p,paths[owner,p]),'target':target,'captured_ports':[a['port_id']for a in edges]})
     else:calls.append({**row(owner,p,paths[owner,p]),'target':target,'old_evaluation_ports':[a['port_id']for a in edges]})
    for a in edges:
     src=_origin(a['value'],owner,interfaces)
     if src and ((src[0]=='interface'and src[1]in affected)or(src[0]=='target'and src[1]in closure_targets)):
      need(a['port_id']in affected,'E_DYNAMIC','unproved forwarding destination outside exact affected interfaces')
   if k=='stmt'and op=='end':
    src=_origin(n['value'],owner,interfaces)
    if src and ((src[0]=='interface'and src[1]in affected)or(src[0]=='target'and src[1]in closure_targets)):
     need(base.ci.result_owner(owner)in affected,'E_DYNAMIC','unproved callable result escape outside affected interfaces')
 need(invokes and len(invokes)+len(calls)<=MAX_SITES and len(constructs)<=MAX_SITES,'E_RESOURCE','bounded exact callable invocation/constructor sites')
 # Stable concrete target PortIDs allocated deterministically from the existing
 # single canonical static allocator, no new parameter registry.
 start=s['source']['next_port_serial'];need(start+len(closure_targets)-1<=base.tp.LIMIT,'E_RESOURCE','static PortID allocator exhausted')
 body={}
 for a in d['body_leaves']:
  exact(a,('definition_id','node_id','old_node_sha'))
  owner=a['definition_id'];need(owner in closure_targets and owner not in body,'E_EDIT','one explicit optional old leaf per concrete target')
  loc=base.tn.resolve(reg,a['node_id']);v=at(ds[owner],loc['path']);need(loc['definition_id']==owner and loc['kind']=='expr'and leaf(v)and sha(v)==a['old_node_sha'],'E_STALE','exact concrete target scalar leaf')
  need(not any(z['definition_id']==owner and base.tn.prefix(tuple(z['path']),tuple(loc['path']))for z in calls+constructs+invokes),'E_EDIT','explicit leaf cannot alter old edge expression')
  body[owner]={**a,'path':loc['path']}
 concrete=[]
 for j,target in enumerate(sorted(closure_targets)):
  fn=ds[target];need(all(p['name']!=name and p['abi_name']!=name for p in fn['ports'].values())and all(i not in interfaces for i in fn['ports'])and base.ci.result_owner(target)not in interfaces,'E_EDIT','concrete target must have unique new scalar port and ordinary scalar/generic result')
  concrete.append({'definition_id':target,'old_definition_sha':sha(fn),'new_port_id':'port:'+str(start+j),'old_display_order':list(fn['port_display_order']),'body_leaf':body.get(target)})
 return {'schema':'bind.callable-signature-add-draft-v1','program':pin(s),'design':copy.deepcopy(d),'interfaces':interface_rows,'concrete_targets':concrete,'invocations':sorted(invokes,key=lambda z:base.tn.serial(z['node_id'])),'static_calls':sorted(calls,key=lambda z:base.tn.serial(z['node_id'])),'closure_constructions':constructs,'scope':'exact accepted finite target proof + whole declared source precise invocation/call edges; no unknown constructors or forwarding'}

def apply(s,req):
 exact(req,('op','design','draft_sha256','bindings'))
 d=draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact callable signature migration draft')
 sites={v['node_id']:v for v in d['invocations']+d['static_calls']};got={}
 for a in req['bindings']:
  exact(a,('node_id','old_node_sha','value'));i=a['node_id'];need(i in sites and i not in got and sites[i]['old_node_sha']==a['old_node_sha'],'E_STALE','exact unique callable argument site')
  need(leaf(a['value']),'E_EDIT','explicit scalar literal or reference for new argument');got[i]=copy.deepcopy(a['value'])
 need(set(got)==set(sites),'E_PENDING','explicit new value required at every actual invocation/static call')
 b=copy.deepcopy(s['source']);ds=base.defs_raw(b);interfaces={x['owner']:x for x in d['interfaces']};concrete={x['definition_id']:x for x in d['concrete_targets']};name=d['design']['new_port'];t=d['design']['type']
 for i,a in interfaces.items():
  z=_closure_node(ds[a['definition_id']],i);pid=a['new_port_id'];z['ports'][pid]={'name':name,'abi_name':name,'type':t};z['port_display_order'].insert(a['new_display_index'],pid)
 for f,a in concrete.items():
  fn=ds[f];pid=a['new_port_id'];fn['ports'][pid]={'name':name,'abi_name':name,'type':t};fn['port_display_order'].append(pid)
  if a['body_leaf']:
   p=a['body_leaf']['path'];old=at(fn,p);at(fn,p[:-1])[p[-1]]={'op':'prim','name':'add','args':[old,{'op':'ref','id':pid}]}
 b['next_port_serial']+=len(concrete)
 for i,a in sites.items():
  n=at(ds[a['definition_id']],a['path']);pid=interfaces[a['interface_owner']]['new_port_id']if 'interface_owner'in a else concrete[a['target']]['new_port_id']
  need([e['port_id']for e in n['args']]==a['old_evaluation_ports'],'E_DIFF','old evaluation order changed')
  n['args'].append({'port_id':pid,'value':got[i]})
 r=copy.deepcopy(s['relation_report']['identity_registry']);wire,_,_=base.wire_from_direct(b);added=base.up.reindex(wire,r)
 for i,a in sites.items():
  loc=r['live'][i];need(loc['definition_id']==a['definition_id']and loc['path']==a['path'],'E_DIFF','old call/invoke stable NodeID moved')
  n=at(ds[a['definition_id']],a['path']);need([e['port_id']for e in n['args'][:-1]]==a['old_evaluation_ports'],'E_DIFF','old ordered call/invoke edges changed')
 change={'operation':'add_callable_result_signature_port','interfaces':d['interfaces'],'concrete_targets':d['concrete_targets'],'invocations':d['invocations'],'static_calls':d['static_calls'],'closure_constructions':d['closure_constructions'],'allocated_node_ids':added,'old_order_preserved':True,'explicit_binding_count':len(got)}
 return b,r,change
