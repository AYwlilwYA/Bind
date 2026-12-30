"""Independent *prototype* proof for local closed higher-order ordinary data.
No Store admission, target dispatch, code emission or existing policy changes.
The canonical direct source is never replaced. Existing callable-interface
lifting is an exact reversible analysis view only. Current core checked IR
identity is required; original effect mask is retained.
"""
import hashlib,json
from flat_profile import need,sha,canon,Error
import standard_direct_large as old
import standard_direct_callable as base
import callable_interface_source as ci
SCALARS={'i64','bool','text','unit'}
PRIMS={'add','sub','mul','div','mod','eq','ne','lt','le','gt','ge','and','or','not','get','len','append','slice'}
OPS={'load','bind','unbind','pop','dup','const','prim','call','closure','invoke','end','jump','jump_false','list','record'}
EFFECTS=1|128
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'

def data_type(t,vs=(),depth=0):
 if depth>32:return False
 if type(t)is str:return t in SCALARS or t in vs
 if type(t)is not dict or len(t)!=1:return False
 k,v=next(iter(t.items()))
 if k=='list':return data_type(v,vs,depth+1)
 if k=='record':return type(v)is dict and len(v)<=256 and all(type(n)is str and 0<len(n.encode())<=4096 and data_type(x,vs,depth+1)for n,x in v.items())
 return False

def data_value(x,t,depth=0):
 if depth>32:return False
 if t=='i64':return type(x)is int and -(1<<63)<=x<(1<<63)
 if t=='bool':return type(x)is bool
 if t=='unit':return x is None
 if t=='text':return type(x)is str and len(x.encode('utf8'))<=65536
 if type(t)is not dict or len(t)!=1:return False
 k,v=next(iter(t.items()))
 if k=='list':return type(x)is list and len(x)<=16384 and all(data_value(i,v,depth+1)for i in x)
 if k=='record':return type(x)is dict and set(x)==set(v)and all(data_value(x[n],z,depth+1)for n,z in v.items())
 return False

def literal(x,depth=0):
 if depth>32:return False
 if x is None or type(x)is bool:return True
 if type(x)is int:return -(1<<63)<=x<(1<<63)
 if type(x)is str:return len(x.encode('utf8'))<=65536
 if type(x)is list:return len(x)<=16384 and all(literal(v,depth+1)for v in x)
 if type(x)is dict:return len(x)<=256 and all(type(k)is str and len(k.encode())<=4096 and literal(v,depth+1)for k,v in x.items())
 return False

def source_path(fid,p):return '$/defs/'+fid+'/'+'/'.join(map(str,p))

def prove(source,transport,ir,translated,independent,*,core_sha,cases=None,expected_targets=None):
 need(core_sha==CORE,'E_ENGINE','same exact current checked core')
 need(source.get('port_encoding')==old.ENC and source.get('invoke_encoding')==old.INV and source.get('role_scope')==[] and source.get('types')=={} and not source.get('constraints'),'E_SCOPE','ordinary direct static local data only')
 actual_wire,_,_=old.wire_from_direct(source)
 checked_source=old.up.lower(actual_wire)
 need(canon(checked_source)==canon(transport),'E_PIN','exact original ordinary lowered transport differs')
 ih=sha(ir);th=sha(transport)
 need(translated.get('ok')and translated.get('source_sha256')==th and translated.get('checked_ir_sha256')==ih and canon(translated['ir'])==canon(ir)and translated.get('independent_transport_verified')is True and independent.get('ok')and independent.get('checked_ir_sha256')==independent.get('checked_ir_raw_sha256')==ih and independent.get('independent_transport_verified')is True,'E_PIN','actual current original source/IR independent receipts differ')
 need(type(ir) is dict and set(ir)=={'schema','entry','functions','imports'}and type(ir['schema'])is int and ir['schema']==1 and ir['imports']==[],'E_SCOPE','closed ordinary schema1 transport without foreign imports required')
 lifted=ci.lift(source);back,wire,pr,labels=ci.decode(lifted)
 need(canon(back)==canon(source)and canon(wire)==canon(actual_wire),'E_PIN','exact callable analysis view inverse')
 ds=base.canonical_defs({'source':lifted});_,wd=base.up.views(wire)
 fs=ir['functions'];reach={f['id']for f in fs};by_idx={f['index']:f['id']for f in fs};ir_by_id={f['id']:f for f in fs}
 root=source['entry']['package']+'@'+source['entry']['version']+'::'+source['entry']['def']
 need(len(reach)==len(fs)==len(by_idx) and 0<len(reach)<=64 and reach<=set(ds)and root in reach and by_idx.get(ir['entry'])==root==translated['entry']==independent['entry'] and sum(len(f['code'])for f in fs)<=4096,'E_SCOPE','bounded exact current checked function set/root')
 interfaces={i:(f,z)for i,(f,z)in ci.declared(lifted,encoded=True).items()if f in reach}
 need(independent.get('effect_mask')==ir_by_id[root]['effect_mask']==EFFECTS and independent.get('may_pause') is True and ir_by_id[root]['may_pause'] is True,'E_SCOPE','exact existing closed local Heap|Dynamic root effect and conservative pause witness required')
 rootfn=ds[root];need(not rootfn.get('type_params')and data_type(rootfn['returns'])and 'exits'not in rootfn,'E_SCOPE','concrete ordinary data root return')
 need(all(data_type(p['type'])for p in rootfn['ports'].values()),'E_SCOPE','closed local data inputs only; no caller callable/opaque/generic root')
 root_types={p['abi_name']:p['type']for p in rootfn['ports'].values()}
 # Signature proof: a rank-1 generic may describe data, never an explicit
 # callable carrier unless its existing declared callable input is separate.
 for f in sorted(reach):
  fn=ds[f];vs=fn.get('type_params',[]);need(type(vs)is list and len(set(vs))==len(vs) and all(type(x)is str and x not in SCALARS for x in vs),'E_SCOPE','exact rank-1 generic parameter declarations')
  need(data_type(fn['returns'],vs)and 'exits'not in fn,'E_SCOPE','data/generic value return only')
  for i,p in fn['ports'].items():
   if i in interfaces:
    z=interfaces[i][1];need(all(data_type(q['type'],vs)for q in z['ports'].values())and data_type(z['returns'],vs),'E_SCOPE','no nested callable signature or opaque data')
   else:need(data_type(p['type'],vs),'E_SCOPE','no Any, resource, state or hidden callable signature')
  typed=ir_by_id[f];need(typed['type_params']==vs and typed['exits']==['value']and typed['requires_atomic']is False and type(typed['effect_mask'])is int and not typed['effect_mask']&~EFFECTS,'E_SCOPE','exact original effects not outside local Heap/Dynamic')
 targets={i:set()for i in interfaces};arcs=set();allowed=set();invokes={};constructs={};calls={};immutable=set();stmts=[]
 def feed(owner,path,value,dst):
  need(dst in interfaces,'E_REFERENCE','declared callable destination required')
  allowed.add((owner,path))
  if value.get('op')=='closure':
   t=value['target'];need(t in reach,'E_REFERENCE','closure target not checked');targets[dst].add(t)
  elif value.get('op')=='ref':
   i=value['id'];need(i in interfaces and interfaces[i][0]==owner,'E_DYNAMIC','unproved callable forwarding origin');arcs.add((i,dst))
  else:raise Error('E_DYNAMIC','callable input must be explicit known closure or declared forwarding')
 def slot(fid,pid):
  z=ds[fid]['ports'];need(pid in z,'E_REFERENCE','actual declared source port')
  names=[p['id']for p in ir_by_id[fid]['ports']];need(z[pid]['abi_name']in names,'E_PIN','source port not in checked IR')
  return names.index(z[pid]['abi_name'])
 for f in sorted(reach):
  for p,k,_ in base.bn.walk(wd[f]):
   if k not in ('expr','stmt'):continue
   n=base.at(ds[f],p);op=n['op'];p=tuple(p)
   if k=='stmt':
    need(op in ('bind','end','activate'),'E_SCOPE','ordinary local data control only')
    if op=='bind':
     need(n['value']is not None,'E_SCOPE','unbound local not part of first proof');stmts.append((f,n['target']))
    continue
   need(op in ('const','ref','prim','call','closure','invoke','list','record'),'E_SCOPE','expression outside closed data proof')
   if op=='const':need(literal(n['value']),'E_SCOPE','bounded explicit JSON data literal only')
   elif op=='prim':need(n['name']in PRIMS,'E_SCOPE','primitive outside local data proof: '+n['name'])
   elif op in ('call','closure'):
    t=n['target'];need(t in reach,'E_REFERENCE','actual checked static target required')
    key='args'if op=='call'else'captures';edges=n[key];used={a['port_id']for a in edges}
    need(len(used)==len(edges)and used<=set(ds[t]['ports']),'E_PIN','exact unique source target PortID edges')
    ix=[slot(t,a['port_id'])for a in edges]
    row={'owner':f,'path':list(p),'target':t,'edges':ix,'captured_ports':sorted(used)if op=='closure'else[]}
    if op=='closure':
     need(not(set(ds[t]['ports'])-used)&set(interfaces),'E_DYNAMIC','nested uncaptured callable target outside proof')
     refs=[]
     for a in edges:
      dst=a['port_id'];v=a['value'];immutable.add((t,dst))
      if v.get('op')=='ref':
       # Existing lexical syntax creates aliased binding, not by-value.
       # Only original input ports with no mutation at either end are admitted.
       origin=v['id'];need(origin in ds[f]['ports'],'E_DYNAMIC','local aliased capture requires additional lifetime proof')
       immutable.add((f,origin));refs.append(slot(f,origin))
      else:refs.append(-1)
     row['refs']=refs;constructs[f,p]=row
    else:
     need(used==set(ds[t]['ports']),'E_PIN','exact all static call ports')
     calls[f,p]=row
    for j,a in enumerate(edges):
     if a['port_id']in interfaces:feed(f,p+(key,j,'value'),a['value'],a['port_id'])
   elif op=='invoke':
    value=n['value'];i=value['id'];need(i in interfaces and interfaces[i][0]==f,'E_DYNAMIC','exact owned callable interface')
    allowed.add((f,p+('value',)));invokes[f,p]=i
 # A generic data value may not hide a callable. Every source closure
 # construction and every reference to a callable input must be one of the
 # checked explicit typed interface edges or invocation sites.
 for f in sorted(reach):
  for p,k,_ in base.bn.walk(wd[f]):
   if k!='expr':continue
   n=base.at(ds[f],p)
   if n['op']=='closure'or(n['op']=='ref'and n.get('id')in interfaces):
    need((f,tuple(p))in allowed,'E_DYNAMIC','closure/forwarded callable escapes into data/local/global value')
 need(all((f,n)not in immutable for f,n in stmts),'E_DYNAMIC','mutated captured input or capture target port refused')
 changed=True
 while changed:
  changed=False
  for a,b in arcs:
   old_n=len(targets[b]);targets[b]|=targets[a];changed|=len(targets[b])!=old_n
 need(bool(invokes)and all(targets[i]for i in interfaces),'E_DYNAMIC','all reachable declared callable inputs must have known finite source origins')
 actual={interfaces[i][1]['interface_id']:sorted(ts)for i,ts in targets.items()}
 if expected_targets is not None:need(actual==expected_targets,'E_DYNAMIC','actual finite set differs from independent expected target witness')
 # Join exact source edges to independently checked serialized instruction sites.
 source_calls={source_path(f,p):z for (f,p),z in calls.items()};source_closures={source_path(f,p):z for (f,p),z in constructs.items()}
 source_invokes={source_path(f,p):(f,p,i)for (f,p),i in invokes.items()}
 seen_c=set();seen_k=set();seen_i=set();immutable_slots={(f,slot(f,p))for f,p in immutable}
 for g in fs:
  f=g['id']
  for ins in g['code']:
   op=ins['op'];path=ins['path'];need(op in OPS,'E_SCOPE','checked IR operation outside closed local proof: '+op)
   if op=='prim':need(ins.get('primitive')in PRIMS,'E_SCOPE','checked IR primitive outside closed local proof')
   if op=='const':need(literal(ins['literal']),'E_SCOPE','checked IR constant outside bounded data literal')
   if op in ('bind','unbind'):need((f,ins['a'])not in immutable_slots,'E_DYNAMIC','checked IR mutates a captured parameter')
   if op in ('call','closure'):
    table=source_calls if op=='call'else source_closures;seen=seen_c if op=='call'else seen_k
    row=table.get(path);need(row is not None and row['owner']==f and path not in seen and by_idx.get(ins['a'])==row['target']and ins['edges']==row['edges']and ins['b']==len(row['edges']),'E_PIN','actual checked static target/ordered edge differs from source proof')
    if op=='closure':need(ins.get('refs',[])==row['refs'],'E_PIN','actual capture alias/by-value metadata differs from source proof: '+path+' actual='+str(ins.get('refs'))+' proof='+str(row['refs']))
    seen.add(path)
   if op=='invoke':
    row=source_invokes.get(path);need(row is not None and row[0]==f and path not in seen_i,'E_PIN','actual checked invoke path differs')
    owner,p,i=row;iface=interfaces[i][1];expected=[iface['ports'][a['port_id']]['abi_name']for a in base.at(ds[owner],p)['args']]
    need(ins['literal']==expected and ins['a']==len(expected),'E_PIN','actual checked invoke evaluation port order differs');seen_i.add(path)
 need(seen_c==set(source_calls)and seen_k==set(source_closures)and seen_i==set(source_invokes),'E_PIN','exact current source/serialized call/closure/invoke coverage differs')
 # Acyclic first implementation incl dynamic edges. No invocation can escape
 # into host, scheduler, arbitrary resource or unproved recursive call graph.
 edges={f:set()for f in reach}
 for z in calls.values():edges[z['owner']].add(z['target'])
 for (f,p),i in invokes.items():edges[f]|=targets[i]
 active=set();done=set()
 def visit(f):
  need(f not in active,'E_SCOPE','recursive local callable graph not in first proof')
  if f in done:return
  active.add(f)
  for t in sorted(edges[f]):visit(t)
  active.remove(f);done.add(f)
 for f in sorted(reach):visit(f)
 if cases is not None:
  need(type(cases)is list and 0<len(cases)<=256,'E_POLICY','actual ordinary independent bounded cases')
  for c in cases:
   need(c['entry']==root and set(c['args'])==set(root_types) and all(data_value(c['args'][k],t)for k,t in root_types.items())and data_value(c['expected'],rootfn['returns']),'E_POLICY','concrete exact external data case only')
 return {'schema':'bind-ordinary-closed-local-data-proof-study-v1','source_sha256':sha(source),'transport_source_sha256':th,'checked_ir_sha256':ih,'core_sha256':CORE,'analysis_view_sha256':sha(lifted),'root':root,'root_data_types':root_types,'root_return':rootfn['returns'],'reachable_defs':sorted(reach),'interface_targets':actual,'forwarding_edges':[list(x)for x in sorted(arcs)],'closure_constructions':list(constructs.values()),'immutable_captured_ports':[list(x)for x in sorted(immutable)],'actual_instructions':sum(len(x['code'])for x in fs),'actual_effects':{f['id']:f['effect_mask']for f in fs},'root_effect_ceiling':independent['effect_mask'],'root_may_pause_conservative':independent['may_pause'],'static_dynamic_edges':{f:sorted(ts)for f,ts in sorted(edges.items())},'scope':'proof prototype only; no Store/native admission; local data and read-only captured aliases or value captures, no external effects or callable escape; actual VM/GC/fuel unchanged'}
