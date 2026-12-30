"""Common actual occurrence evidence: no inferred cross-stream order."""
from collections import defaultdict,deque
import hashlib,json
MAX=16000
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
class Graph:
 def __init__(self,profile,run,program,checked):
  self.profile=profile;self.run=run;self.program=program;self.checked=checked;self.nodes={};self.edges={};self.relations={};self.unknown=[]
 def add(self,stream,identity,kind,label,**evidence):
  key='obs:'+self.run+':'+sha([stream,identity])
  n={'id':key,'stream':stream,'identity':identity,'kind':kind,'label':label,**evidence}
  if key in self.nodes:need(self.nodes[key]==n,'ambiguous occurrence')
  else:need(len(self.nodes)<MAX,'occurrence bound');self.nodes[key]=n
  return key
 def imported(self,n):
  key=n['id'];need(key not in self.nodes and len(self.nodes)<MAX,'duplicate/oversized imported occurrence');self.nodes[key]=n;return key
 def link(self,a,b,kind,*,association=False,**w):
  need(a in self.nodes and b in self.nodes and a!=b,'invalid occurrence linkage')
  key=(a,b,kind);e={'from':a,'to':b,'kind':kind,'evidence':w}
  dst=self.relations if association else self.edges
  need(len(dst)<MAX*8 or key in dst,'edge bound')
  if key in dst:need(dst[key]==e,'ambiguous duplicate edge')
  else:dst[key]=e
 def note(self,key,reason,**w):
  if len(self.unknown)<MAX:self.unknown.append({'occurrence':key,'reason':reason,**w})
 def report(self,**meta):
  g={'schema':'bind.observed-flow-evidence-v1','profile':self.profile,'run_id':self.run,'program':self.program,'checked_ir_sha256':self.checked,
     'occurrences':list(self.nodes.values()),'causal_edges':list(self.edges.values()),'relations_not_strict_causality':list(self.relations.values()),'unknown_links':self.unknown,
     'scope':'actual retained occurrence identities only; no cross-stream timestamp order, reachability absence is unknown',**meta}
  validate(g);return g
def validate(g):
 need(g['schema']=='bind.observed-flow-evidence-v1','wrong observed graph schema')
 ids={n['id'] for n in g['occurrences']};need(len(ids)==len(g['occurrences'])<=MAX,'duplicate occurrence')
 indeg={i:0 for i in ids};adj=defaultdict(list);seen=set()
 for e in g['causal_edges']:
  a,b=e['from'],e['to'];k=(a,b,e['kind']);need(a in ids and b in ids and a!=b and k not in seen,'invalid DAG edge');seen.add(k);indeg[b]+=1;adj[a].append(e)
 for e in g['relations_not_strict_causality']:need(e['from']in ids and e['to']in ids and e['from']!=e['to'],'invalid relation edge')
 q=deque(i for i,d in indeg.items()if d==0);count=0
 while q:
  i=q.popleft();count+=1
  for e in adj[i]:
   j=e['to'];indeg[j]-=1
   if indeg[j]==0:q.append(j)
 need(count==len(ids),'evidence causal cycle; fail closed')
 return ids,adj
def reach_ids(g,a,b):
 # Same observed-path logic as existing causal reach, with true occurrence
 # identity rather than a fabricated global seq across independent streams.
 ids,adj=validate(g)
 if a not in ids or b not in ids:return {'status':'unknown','from':a,'to':b,'reason':'one or both exact occurrences not retained'}
 if a==b:return {'status':'same_occurrence','from':a,'to':b}
 def path(x,y):
  todo=deque([x]);prev={x:None}
  while todo:
   n=todo.popleft()
   if n==y:
    out=[]
    while prev[n] is not None:e=prev[n];out.append(e);n=e['from']
    return out[::-1]
   for e in adj[n]:
    if e['to']not in prev:prev[e['to']]=e;todo.append(e['to'])
  return None
 p=path(a,b)
 if p is not None:return {'status':'observed_happens_before','from':a,'to':b,'witness':p}
 p=path(b,a)
 if p is not None:return {'status':'observed_reverse','from':a,'to':b,'witness':p}
 return {'status':'unknown','from':a,'to':b,'reason':'no justified path; not proof of independence or impossibility'}
