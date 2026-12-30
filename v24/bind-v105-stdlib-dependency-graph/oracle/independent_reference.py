"""Independent Python graphlib/set reference, only explicit graph data; no build execution."""
import graphlib
def ok(v):return {'case':'Ok','value':v}
def err(k,i,a,b,blocked=None):return {'case':'Error','value':{'kind':k,'index':i,'value':a,'other':b,'blocked':[] if blocked is None else blocked}}
def validate(nodes,edges):
 if len(nodes)>64:return err('node_limit',0,len(nodes),64)
 if len(edges)>256:return err('edge_limit',0,len(edges),256)
 seen=set()
 for i,n in enumerate(nodes):
  if n in seen:return err('duplicate_node',i,n,0)
  seen.add(n)
 arcs=set()
 for i,e in enumerate(edges):
  a,b=e['before'],e['after']
  if a not in seen:return err('unknown_before',i,a,b)
  if b not in seen:return err('unknown_after',i,b,a)
  if (a,b)in arcs:return err('duplicate_edge',i,a,b)
  arcs.add((a,b))
 return ok(None)
def plan(nodes,edges):
 r=validate(nodes,edges)
 if r['case']=='Error':return r
 t=graphlib.TopologicalSorter()
 for n in nodes:t.add(n)
 for e in edges:t.add(e['after'],e['before'])
 try:t.prepare()
 except graphlib.CycleError:pass
 order=[];layers=[];rank={n:i for i,n in enumerate(nodes)}
 while t.is_active():
  layer=sorted(t.get_ready(),key=rank.__getitem__)
  if not layer:break
  layers.append(layer);order.extend(layer);t.done(*layer)
 blocked=[n for n in nodes if n not in set(order)]
 if blocked:return err('cycle',0,len(blocked),0,blocked)
 return ok({'order':order,'layers':layers})
def affected(nodes,edges,changed):
 r=validate(nodes,edges)
 if r['case']=='Error':return r
 if len(changed)>64:return err('changed_limit',0,len(changed),64)
 good=set(nodes);seen=set()
 for i,n in enumerate(changed):
  if n not in good:return err('changed_unknown',i,n,0)
  if n in seen:return err('changed_duplicate',i,n,0)
  seen.add(n)
 # Different algorithm from Bind queue: monotonic fixed point set union.
 while True:
  nxt=seen|{e['after']for e in edges if e['before']in seen}
  if nxt==seen:break
  seen=nxt
 return ok([n for n in nodes if n in seen])
def verify_order(nodes,edges,order):
 r=validate(nodes,edges)
 if r['case']=='Error':return r
 if len(order)!=len(nodes):return err('order_length',0,len(order),len(nodes))
 good=set(nodes);positions={}
 for i,n in enumerate(order):
  if n not in good:return err('order_unknown',i,n,0)
  if n in positions:return err('order_duplicate',i,n,0)
  positions[n]=i
 for i,e in enumerate(edges):
  a,b=e['before'],e['after']
  if positions[a]>=positions[b]:return err('order_violation',i,a,b)
 return ok(None)
def rebuild_plan(nodes,edges,changed):
 p=plan(nodes,edges)
 if p['case']=='Error':return p
 a=affected(nodes,edges,changed)
 if a['case']=='Error':return a
 v=p['value'];assert verify_order(nodes,edges,v['order'])==ok(None)
 rebuild=[n for n in v['order']if n in set(a['value'])]
 return ok({**v,'rebuild':rebuild,'unaffected_count':len(nodes)-len(rebuild)})
