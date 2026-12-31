"""Source-only primary forest renderer; no old graph/model or runtime.
Only removes synthetic go pairs at actual single-parent edges. All phi
storage and both dispatcher control locals preserved elsewhere."""
import collections,copy
def need(q,msg):
 if not q:raise ValueError(msg)
def plan(ne,np,entry,phi):
 need(set(ne)==set(np) and entry in ne,'complete graph inventory')
 for k in ne:
  need(ne[k]<=set(ne) and np[k]=={a for a in ne if k in ne[a]},'reciprocal edge truth inventory')
 inline={k:next(iter(v))for k,v in np.items()if len(v)==1 and k!=entry}
 roots=set(ne)-set(inline);owner={}
 for k in ne:
  a=k;seen=set()
  while a in inline:
   need(a not in seen,'single-parent recursion cycle');seen.add(a);a=inline[a]
  need(a in roots,'actual root partition');owner[k]=a
 # The exact actual compiler shape has no scalar or virtual-memory phi at
 # any inline target. Refuse if a future shape differs: do not drop its phi.
 need(all(not phi.get(k,{})for k in inline),'inline target has actual phi; preserve dispatcher')
 inside={(a,k)for k,a in inline.items()}
 boundary={(a,b)for a in ne for b in ne[a]}-inside
 need(all(b in roots for a,b in boundary),'non-inline transfer must target root')
 return inline,roots,owner,inside,boundary
def emit(ne,np,entry,phi,branch,go,trap):
 inline,roots,owner,inside,boundary=plan(ne,np,entry,phi)
 need(set(branch)==set(ne),'one parsed source block per CFG node')
 def getgo(k,ss,i):
  a=ss[i]
  if a.get('op')=='bind' and a.get('target')=='s_prev':
   need(i+1<len(ss),'partial synthetic transfer')
   b=ss[i+1];need(b.get('op')=='bind' and b.get('target')=='s_pc','synthetic transfer pair')
   v=b.get('value',{});need(v.get('op')=='const'and type(v.get('value'))==int,'exact target literal')
   z=v['value'];need(z in ne[k] and [a,b]==go(k,z),'exact actual successor and predecessor')
   return z
  need(not(a.get('op')=='bind'and a.get('target')=='s_pc'),'unpaired program counter')
 def inspect(k,ss):
  """Return terminal flag and ordered semantic edge occurrences. Earlier
  nonterminal phi selection branches stay byte-identical; any terminal
  branch must be complete and final so no continuation after transfer."""
  edges=[];i=0;term=False
  while i<len(ss):
   s=ss[i];z=getgo(k,ss,i)
   if z is not None:
    need(i+2==len(ss),'synthetic transfer followed by continuation')
    edges.append(z);term=True;i+=2;continue
   if s==trap() or s.get('op')=='end':
    need(i+1==len(ss),'actual terminal followed by continuation');term=True
   elif s.get('op')=='activate':
    need(s.get('mode')=='once','unexpected control inside original block')
    t,yes=inspect(k,s['body']);f,no=inspect(k,s.get('else',[]))
    if t or f:
     need(t and f and i+1==len(ss),'terminal choice is not complete final branch')
     term=True
    edges+=yes+no
   i+=1
  return term,edges
 original_order={}
 for k,ss in branch.items():
  term,e=inspect(k,ss);need(term,'original emitted CFG block not terminal')
  need(len(e)==len(set(e))and set(e)==ne[k],'original branch edge occurrence mismatch')
  original_order[k]=e
 seen=collections.Counter();emitted_inside=[];emitted_boundary=[]
 def one(k):
  seen[k]+=1;need(seen[k]==1,'original CFG block duplicate')
  return rewrite(k,branch[k])
 def rewrite(k,ss):
  out=[];i=0
  while i<len(ss):
   s=ss[i];z=getgo(k,ss,i)
   if z is not None:
    if (k,z)in inside:
     emitted_inside.append((k,z));out.extend(one(z))
    else:
     need((k,z)in boundary,'unknown cross-root transfer')
     emitted_boundary.append((k,z));out.extend(copy.deepcopy(ss[i:i+2]))
    i+=2;continue
   # Preserve original condition, polarity and all noncontrol statements.
   if s.get('op')=='activate':
    t=copy.deepcopy(s);t['body']=rewrite(k,s['body'])
    if 'else'in s:t['else']=rewrite(k,s['else'])
    out.append(t)
   else:out.append(copy.deepcopy(s))
   i+=1
  return out
 rendered={k:one(k)for k in sorted(roots)}
 need(set(seen)==set(ne)and all(v==1 for v in seen.values()),'every original block retained exactly once')
 need(len(emitted_inside)==len(inside)and set(emitted_inside)==inside,'exact inline edges')
 need(len(emitted_boundary)==len(boundary)and set(emitted_boundary)==boundary,'exact cross-root edges')
 return rendered,{'roots':sorted(roots),'inline_parent':inline,'owner':owner,'inside':sorted(inside),'boundary':sorted(boundary),'original_branch_edge_order':original_order,'one_block_each':True,'complete_terminal_paths':True,'no_inline_phi':True,'cross_root_go_unchanged':True}
