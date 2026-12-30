"""Independent Python reference for synthetic modular text review; never executes or approves a build."""
import graphlib
def v(case,value):return {'case':case,'value':value}
def ok(x):return v('Ok',x)
def error(kind,value):return v('Error',v(kind,value))
def ie(kind,index,module):return error('Input',{'kind':kind,'index':index,'module':module})
def ge(kind,index,value,other,blocked=None):return error('Graph',{'kind':kind,'index':index,'value':value,'other':other,'blocked':[]if blocked is None else blocked})
def de(kind,index,actual,limit):return error('Diff',{'kind':kind,'index':index,'actual':actual,'limit':limit})
def graph(nodes,edges):
 if len(nodes)>64:return ge('node_limit',0,len(nodes),64)
 if len(edges)>256:return ge('edge_limit',0,len(edges),256)
 seen=set()
 for i,n in enumerate(nodes):
  if n in seen:return ge('duplicate_node',i,n,0)
  seen.add(n)
 arcs=set();t=graphlib.TopologicalSorter()
 for n in nodes:t.add(n)
 for i,e in enumerate(edges):
  a,b=e['before'],e['after']
  if a not in seen:return ge('unknown_before',i,a,b)
  if b not in seen:return ge('unknown_after',i,b,a)
  if (a,b)in arcs:return ge('duplicate_edge',i,a,b)
  arcs.add((a,b));t.add(b,a)
 try:t.prepare()
 except graphlib.CycleError:pass
 order=[];layers=[];rank={n:i for i,n in enumerate(nodes)}
 while t.is_active():
  layer=sorted(t.get_ready(),key=rank.__getitem__)
  if not layer:break
  layers.append(layer);order.extend(layer);t.done(*layer)
 blocked=[n for n in nodes if n not in set(order)]
 if blocked:return ge('cycle',0,len(blocked),0,blocked)
 return ok({'order':order,'layers':layers})
def line_bounds(lines):
 if len(lines)>128:return de('line_count',0,len(lines),128)
 n=0
 for i,x in enumerate(lines):
  q=len(x.encode())
  if q>512:return de('line_bytes',i,q,512)
  n+=q
  if n>16384:return de('total_bytes',i,n,16384)
def diff(old,new):
 for xs in (old,new):
  e=line_bounds(xs)
  if e:return e
 m,n=len(old),len(new);cost=[[i+j for j in range(n+1)]for i in range(m+1)]
 for i in range(1,m+1):
  for j in range(1,n+1):
   cost[i][j]=cost[i-1][j-1]if old[i-1]==new[j-1]else 1+min(cost[i-1][j],cost[i][j-1])
 i,j=m,n;back=[]
 while i or j:
  if i and j and old[i-1]==new[j-1]:back.append(v('Keep',old[i-1]));i-=1;j-=1
  elif i and(not j or cost[i-1][j]<=cost[i][j-1]):back.append(v('Delete',old[i-1]));i-=1
  else:back.append(v('Insert',new[j-1]));j-=1
 edits=back[::-1];assert sum(e['case']!='Keep'for e in edits)==cost[m][n]
 out=[];i=0
 for e in edits:
  if e['case']in ('Keep','Delete'):assert old[i]==e['value'];i+=1
  if e['case']in ('Keep','Insert'):out.append(e['value'])
 assert i==len(old)and out==new
 return ok(edits)
def review(modules,edges,candidates,required_lines,max_changed):
 for k,x,m in [('module_limit',modules,32),('candidate_limit',candidates,16),('rule_limit',required_lines,32)]:
  if len(x)>m:return ie(k,len(x),0)
 if not 0<=max_changed<=16:return ie('max_changed_limit',max_changed,0)
 nodes=[]
 for i,m in enumerate(modules):
  n=m['id'];nodes.append(n)
  if not 1<=len(m['label'].encode())<=128:return ie('label_limit',i,n)
  if len(m['base'].encode())>16384:return ie('base_text_limit',i,n)
 p=graph(nodes,edges)
 if p['case']=='Error':return p
 plan=p['value'];order=plan['order'];pos={n:i for i,n in enumerate(order)};assert len(pos)==len(nodes)and all(pos[e['before']]<pos[e['after']]for e in edges)
 byid={m['id']:m for m in modules};seen=set();patches=[];changed=[];future={m['id']:m['base']for m in modules}
 for i,c in enumerate(candidates):
  n=c['id']
  if n not in byid:return ie('candidate_unknown',i,n)
  if n in seen:return ie('candidate_duplicate',i,n)
  seen.add(n);old=byid[n]['base'];new=c['replacement']
  if old!=c['expected_old']:return ie('stale_base',i,n)
  if len(new.encode())>16384:return ie('replacement_limit',i,n)
  if old!=new:
   if len(changed)>=max_changed:return ie('max_changed',i,n)
   q=diff(old.split('\n'),new.split('\n'))
   if q['case']=='Error':return q
   changed.append(n);patches.append({'id':n,'label':byid[n]['label'],'edits':q['value']})
  future[n]=new
 seen=set()
 for i,r in enumerate(required_lines):
  n,line=r['id'],r['line']
  if n not in byid:return ie('rule_unknown',i,n)
  if len(line.encode())>512:return ie('rule_line_limit',i,n)
  if (n,line)in seen:return ie('rule_duplicate',i,n)
  seen.add((n,line))
  if line not in future[n].split('\n'):return error('Rule',{'id':n,'line':line})
 affected=set(changed)
 while True:
  nxt=affected|{e['after']for e in edges if e['before']in affected}
  if nxt==affected:break
  affected=nxt
 return ok({**plan,'changed':changed,'affected':[n for n in nodes if n in affected],'rebuild':[n for n in order if n in affected],'patches':patches,'required_line_count':len(required_lines)})
