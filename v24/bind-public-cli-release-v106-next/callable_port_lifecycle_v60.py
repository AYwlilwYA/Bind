"""One exact callable-signature addition transaction on existing V58 closed authority.
Everything derives from current stable canonical source and accepted finite target proof.
No separate interface registry, no guessed runtime target or missing argument.
"""
from __future__ import annotations
import copy
import standard_direct_lifecycle_wire as base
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

def affected_scope(s,selected):
 ds=base.canonical_defs(s);interfaces=owner_map(s);need(selected in interfaces,'E_REFERENCE','exact declared callable result owner')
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
 return ds,interfaces,affected,targets,closure_targets,reg,paths,invokes,calls,constructs

def draft(s,d):
 exact(d,('result_definition_id','expected_definition_sha','new_port','type','display_index','body_leaves'))
 ds=base.canonical_defs(s);f=d['result_definition_id'];need(f in ds and sha(ds[f])==d['expected_definition_sha'],'E_STALE','exact callable result definition fingerprint')
 name=d['new_port'];need(base.cr.label(name)and d['type']=='i64'and type(d['display_index'])is int and isinstance(d['body_leaves'],list),'E_EDIT','explicit new scalar i64 callable port and placement')
 interfaces=owner_map(s);selected=base.ci.result_owner(f);need(selected in interfaces,'E_REFERENCE','exact declared callable result owner')
 ds,interfaces,affected,targets,closure_targets,reg,paths,invokes,calls,constructs=affected_scope(s,selected)
 interface_rows=[]
 for i in sorted(affected):
  owner,z=interfaces[i];need(0<=d['display_index']<=len(z['ports']) and all(p['name']!=name and p['abi_name']!=name for p in z['ports'].values()),'E_EDIT','new callable parameter placement/name conflicts')
  need(len(z['ports'])<256 and base.ci.next_serial(z)<=base.ci.MAX_INTERFACE_SERIAL,'E_RESOURCE','bounded callable ports')
  need(all(v['name']!=name and v['abi_name']!=name for v in base.ci.retired(z).values()),'E_ID_RETIRED','retired callable parameter name cannot be reused')
  interface_rows.append({'owner':i,'definition_id':owner,'interface_id':z['interface_id'],'old_interface_sha':sha(z),'new_port_id':base.ci.cpid(i,base.ci.next_serial(z)),'old_display_order':list(z['port_display_order']),'new_display_index':d['display_index'],'approved_targets':sorted(targets[i])})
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
  fn=ds[target];need(not any(z['definition_id']==target and z['name']==name for z in s['source']['retired_ports'].values()),'E_ID_RETIRED','retired static parameter name cannot be reused');need(all(p['name']!=name and p['abi_name']!=name for p in fn['ports'].values())and all(i not in interfaces for i in fn['ports'])and base.ci.result_owner(target)not in interfaces,'E_EDIT','concrete target must have unique new scalar port and ordinary scalar/generic result')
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
  z=_closure_node(ds[a['definition_id']],i);pid=a['new_port_id'];next_id=base.ci.next_serial(z);z['ports'][pid]={'name':name,'abi_name':name,'type':t};z['port_display_order'].insert(a['new_display_index'],pid)
  if 'next_port_serial'in z:z['next_port_serial']=next_id+1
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

def change_draft(s,d):
 exact(d,('operation','result_definition_id','expected_definition_sha','result_port_id','interface_ports','target_ports','new_type'))
 op=d['operation'];need(op in ('retype','delete')and(d['new_type']=='bool' if op=='retype'else d['new_type'] is None),'E_EDIT','explicit i64-to-bool adjustment or neutral scalar deletion')
 f=d['result_definition_id'];selected=base.ci.result_owner(f)
 ds,interfaces,affected,targets,closure_targets,reg,paths,invokes,calls,constructs=affected_scope(s,selected)
 need(sha(ds[f])==d['expected_definition_sha'],'E_STALE','exact result definition fingerprint')
 need(isinstance(d['interface_ports'],list)and isinstance(d['target_ports'],list)and len(d['interface_ports'])<=MAX_SITES and len(d['target_ports'])<=MAX_SITES,'E_EDIT','explicit bounded interface/target mappings required')
 im={};tm={}
 for a in d['interface_ports']:
  exact(a,('owner','port_id'));o=a['owner'];i=a['port_id'];need(isinstance(o,str)and isinstance(i,str)and o in affected and o not in im and i in interfaces[o][1]['ports'],'E_REFERENCE','explicit unique affected interface PortID mapping required');im[o]=i
 for a in d['target_ports']:
  exact(a,('definition_id','port_id'));o=a['definition_id'];i=a['port_id'];need(isinstance(o,str)and isinstance(i,str)and o in closure_targets and o not in tm and i in ds[o]['ports'],'E_REFERENCE','explicit unique concrete target PortID mapping required');tm[o]=i
 need(set(im)==affected and set(tm)==closure_targets and im[selected]==d['result_port_id'],'E_PENDING','every affected interface and concrete target requires explicit port mapping')
 z=interfaces[selected][1]['ports'][im[selected]];abi=z['abi_name'];typ=z['type']
 need(typ=='i64'if op=='retype'else typ in ('i64','bool'),'E_SCOPE','exact supported old scalar parameter type')
 rows=[];concrete=[]
 for i in sorted(im):
  owner,v=interfaces[i];p=v['ports'][im[i]]
  need(p['abi_name']==abi and p['type']==typ,'E_TYPE','explicit interface mapping differs from exact old ABI scalar')
  rows.append({'owner':i,'definition_id':owner,'interface_id':v['interface_id'],'port_id':im[i],'old_port':copy.deepcopy(p),'old_interface_sha':sha(v),'display_order':list(v['port_display_order'])})
 for f in sorted(tm):
  p=ds[f]['ports'][tm[f]];need(p['abi_name']==abi and p['type']==typ,'E_TYPE','explicit concrete target mapping differs from exact old ABI scalar')
  need(all(tm[f]not in a['captured_ports']for a in constructs if a['target']==f),'E_DYNAMIC','captured parameter requires separate explicit capture lifecycle')
  concrete.append({'definition_id':f,'port_id':tm[f],'old_port':copy.deepcopy(p),'old_definition_sha':sha(ds[f]),'display_order':list(ds[f]['port_display_order'])})
 sites=[]
 for a in invokes+calls:
  i=im[a['interface_owner']]if 'interface_owner'in a else tm[a['target']];order=a['old_evaluation_ports'];need(order.count(i)==1,'E_BIND','exact mapped ordered argument absent or duplicate')
  j=order.index(i);path=tuple(a['path'])+('args',j,'value');v=at(ds[a['definition_id']],path)
  # Deleting an unknown expression can erase effects or a checked trap. This
  # initial case admits only exact neutral scalar values, not even generic refs.
  if op=='delete':need(v=={'op':'const','value':0}and type(v['value'])is int if typ=='i64' else v=={'op':'const','value':False}and type(v['value'])is bool,'E_SCOPE','deletion requires exact neutral literal at every removed actual argument')
  else:need(leaf(v)and (v['op']=='const'or v.get('id')in ds[a['definition_id']]['ports']),'E_SCOPE','retype requires explicit replacement of total scalar literal/declared parameter read')
  sites.append({**a,'port_id':i,'edge_index':j,'argument_node_id':paths[a['definition_id'],path],'old_argument_sha':sha(v),'old_value':v})
 refs=[];wrappers={}
 for f,i in tm.items():
  for nid,loc in reg['live'].items():
   if loc['definition_id']!=f:continue
   path=tuple(loc['path']);v=at(ds[f],path)
   if loc['kind']=='stmt' and v.get('op')=='bind':need(v.get('target')!=i,'E_PENDING','explicit scalar parameter reassignment lifecycle required')
   if loc['kind']!='expr' or v!={'op':'ref','id':i}:continue
   refs.append({'definition_id':f,'node_id':nid,'path':list(path),'old_node_sha':sha(v),'port_id':i})
   if op=='delete':
    if typ=='i64':
     need(path[-2:]==('args',1),'E_PENDING','explicit known neutral add wrapper required');wp=path[:-2]
    else:
     need(path[-4:]==('args',1,'args',0),'E_PENDING','explicit known bool-select neutral add wrapper required');wp=path[:-4]
    wrap=at(ds[f],wp);need(isinstance(wrap,dict)and wrap.get('op')=='prim'and wrap.get('name')=='add'and isinstance(wrap.get('args'),list)and len(wrap['args'])==2 and leaf(wrap['args'][0])and wrap['args'][0]!=v,'E_PENDING','explicit known removable neutral add wrapper only')
    if typ=='bool':
     sel=wrap['args'][1];need(sel.get('op')=='prim'and sel.get('name')=='select'and isinstance(sel.get('args'),list)and len(sel['args'])==3 and sel['args'][0]==v and sel['args'][1].get('op')=='const'and type(sel['args'][1].get('value'))is int and sel['args'][2]=={'op':'const','value':0}and type(sel['args'][2]['value'])is int,'E_PENDING','explicit false->zero scalar adaptation required')
    else:need(wrap['args'][1]==v,'E_PENDING','exact deleted parameter wrapper')
    wi=paths[f,wp];need(wi not in wrappers,'E_EDIT','ambiguous parameter wrapper references')
    wrappers[wi]={'definition_id':f,'node_id':wi,'path':list(wp),'old_node_sha':sha(wrap),'restored_leaf':copy.deepcopy(wrap['args'][0])}
 return {'schema':'bind.callable-port-change-draft-v1','program':pin(s),'design':copy.deepcopy(d),'operation':op,'old_type':typ,'interfaces':rows,'concrete_targets':concrete,'sites':sorted(sites,key=lambda z:base.tn.serial(z['node_id'])),'body_refs':refs,'removable_wrappers':list(wrappers.values()),'scope':'explicit mappings over exact accepted target proof and whole declared source; no unknown removed computation'}

def _lookup(items,key):return {a[key]:a for a in items}
def change_apply(s,req):
 exact(req,('op','design','draft_sha256','bindings','body_rewrites'))
 need(isinstance(req['bindings'],list)and isinstance(req['body_rewrites'],list)and len(req['bindings'])<=MAX_SITES and len(req['body_rewrites'])<=MAX_SITES,'E_EDIT','explicit bounded changes required')
 d=change_draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact callable port change draft')
 op=d['operation'];b=copy.deepcopy(s['source']);ds=base.defs_raw(b);r=copy.deepcopy(s['relation_report']['identity_registry']);rev=s['revision']+1;sites=_lookup(d['sites'],'node_id');got={}
 for a in req['bindings']:
  exact(a,('node_id','old_node_sha','value'));i=a['node_id'];need(i in sites and i not in got and a['old_node_sha']==sites[i]['old_node_sha'],'E_STALE','exact unique retyped argument site')
  need(op=='retype'and leaf(a['value']),'E_EDIT','explicit scalar replacement value for each retyped edge');got[i]=copy.deepcopy(a['value'])
 need(set(got)==(set(sites)if op=='retype'else set()),'E_PENDING','explicit new values at every retyped edge; no values for deleted edge')
 rewrites=_lookup(d['body_refs']if op=='retype'else d['removable_wrappers'],'node_id');done={}
 for a in req['body_rewrites']:
  exact(a,('node_id','old_node_sha','true_value','false_value')if op=='retype'else('node_id','old_node_sha'));i=a['node_id'];need(i in rewrites and i not in done and a['old_node_sha']==rewrites[i]['old_node_sha'],'E_STALE','explicit exact body adaptation/removal target')
  if op=='retype':need(all(type(a[k])is int and -(1<<63)<=a[k]<(1<<63)for k in ('true_value','false_value')),'E_TYPE','explicit scalar conversion constants')
  done[i]=a
 need(set(done)==set(rewrites),'E_PENDING','every changed body reference/wrapper needs explicit adaptation')
 # Update declaration facts exactly once. No secondary signature table.
 for a in d['interfaces']:
  z=_closure_node(ds[a['definition_id']],a['owner']);i=a['port_id']
  if op=='retype':z['ports'][i]['type']=d['design']['new_type']
  else:
   n=base.ci.next_serial(z);old=z['ports'].pop(i);z['port_display_order'].remove(i);z.setdefault('retired_ports',{})[i]={**old,'retired_revision':rev};z['next_port_serial']=n
 for a in d['concrete_targets']:
  f=a['definition_id'];i=a['port_id'];fn=ds[f]
  if op=='retype':fn['ports'][i]['type']=d['design']['new_type']
  else:
   old=fn['ports'].pop(i);fn['port_display_order'].remove(i);b['retired_ports'][i]={'definition_id':f,'name':old['abi_name'],'type':old['type'],'retired_revision':rev}
 # Body refs and nested calls are edited deepest-first using original source
 # paths. Removing an edge must never redirect surviving stable node paths.
 operations=[]
 for i,a in sites.items():operations.append((a['definition_id'],tuple(a['path']), 'site',i))
 for i,a in rewrites.items():operations.append((a['definition_id'],tuple(a['path']),'body',i))
 for f,path,kind,i in sorted(operations,key=lambda x:len(x[1]),reverse=True):
  n=at(ds[f],path)
  if kind=='site':
   a=sites[i];j=a['edge_index'];need(n['args'][j]['port_id']==a['port_id'],'E_DIFF','old exact argument identity changed')
   if op=='retype':n['args'][j]['value']=got[i]
   else:del n['args'][j]
  else:
   a=rewrites[i]
   if op=='retype':
    v=done[i];new={'op':'prim','name':'select','args':[n,{'op':'const','value':v['true_value']},{'op':'const','value':v['false_value']}]}
   else:new=copy.deepcopy(a['restored_leaf'])
   at(ds[f],path[:-1])[path[-1]]=new
 retired_nodes=[];remapped=[]
 if op=='delete':
  deletions=[(a['definition_id'],tuple(a['path']),a['edge_index'])for a in sites.values()]
  wrappers=[(a['definition_id'],tuple(a['path']))for a in rewrites.values()]
  for nid,v in list(r['live'].items()):
   f=v['definition_id'];path=tuple(v['path']);q=list(path);drop=False
   for owner,wpath in wrappers:
    if owner==f and len(path)>len(wpath)and path[:len(wpath)]==wpath:drop=True
   for owner,site,j in deletions:
    if owner!=f:continue
    prefix=site+('args',);n=len(prefix)
    if len(path)>n and path[:n]==prefix and type(path[n])is int:
     if path[n]==j:drop=True
     elif path[n]>j:q[n]-=1
   if drop:del r['live'][nid];retired_nodes.append(nid)
   elif q!=list(path):v['path']=q;remapped.append({'node_id':nid,'old_path':list(path),'new_path':q})
  retired_nodes.sort(key=base.tn.serial);r['retired'].extend(retired_nodes)
 wire,_,_=base.wire_from_direct(b);added=base.up.reindex(wire,r)
 if op=='delete':need(not added,'E_DIFF','neutral deletion must not invent new semantic nodes')
 for a in d['sites']:
  nid=a['node_id'];loc=base.tn.resolve(r,nid);n=at(ds[loc['definition_id']],loc['path']);expected=a['old_evaluation_ports'] if op=='retype'else [i for i in a['old_evaluation_ports']if i!=a['port_id']]
  need([v['port_id']for v in n['args']]==expected,'E_DIFF','surviving ordered argument identities differ')
  if op=='retype':need(base.tn.resolve(r,a['argument_node_id'])['definition_id']==a['definition_id'],'E_DIFF','retyped argument identity differs')
 change={'operation':'callable_port_'+op,'interfaces':d['interfaces'],'concrete_targets':d['concrete_targets'],'sites':d['sites'],'allocated_node_ids':added,'retired_node_ids':retired_nodes,'remapped_surviving_nodes':remapped,'old_edge_order_preserved':True,'explicit_body_rewrite_count':len(done)}
 return b,r,change
