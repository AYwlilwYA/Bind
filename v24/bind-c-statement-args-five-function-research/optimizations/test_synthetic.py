"""Own synthetic graph components only; no C, original graph, compiler dumps, model or Bind runtime."""
import sys
from pathlib import Path
# Isolated interpreter omits script directory. Only this own extracted pair.
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import forest, cfg_compact as compact
import json
assert Path(forest.__file__).absolute()==root/'forest.py' and Path(compact.__file__).absolute()==root/'cfg_compact.py'
def c(x):return {'op':'const','value':x}
def bind(n,x):return {'op':'bind','target':n,'value':x}
def go(a,b):return [bind('s_prev',c(a)),bind('s_pc',c(b))]
def trap():return bind('s_trap',{'op':'prim','name':'get','args':[]})
def end(x):return {'op':'end','value':c(x)}
def iff(a,b):return {'op':'activate','mode':'once','cond':c(True),'body':a,'else':b}
def mk():
 ne={1:{2,3},2:{4},3:{4},4:set()};np={1:set(),2:{1},3:{1},4:{2,3}}
 b={1:[iff(go(1,2),go(1,3))],2:[bind('test',c(2))]+go(2,4),3:[bind('test',c(3))]+go(3,4),4:[end(4)]}
 return ne,np,{},b
results={}
def done(n):results[n]={'passed':True}
def reject(n,fn):
 try:fn()
 except ValueError as e:results[n]={'passed':True,'refused':True,'reason':str(e)};return
 raise ValueError('should refuse '+n)
a,b,p,q=mk();r,proof=forest.emit(a,b,1,p,q,go,trap)
assert r[1][0]['body']==q[2] and r[1][0]['else']==q[3] and r[4]==q[4]
assert proof['roots']==[1,4] and proof['inside']==[(1,2),(1,3)] and proof['boundary']==[(2,4),(3,4)] and proof['one_block_each'] is True and proof['cross_root_go_unchanged'] is True
assert (r,proof)==forest.emit(a,b,1,p,q,go,trap);done('forest_diamond_order_edges_deterministic')
def neg(n,mut):
 a,b,p,q=mk();mut(a,b,p,q);reject(n,lambda:forest.emit(a,b,1,p,q,go,trap))
neg('forest_incorrect_predecessor',lambda a,b,p,q:b[2].add(3))
neg('forest_inline_memory_phi',lambda a,b,p,q:p.update({2:{'.MEM_1':{1:'.MEM_0'}}}))
neg('forest_wrong_cross_root_predecessor',lambda a,b,p,q:q[2].__setitem__(-2,bind('s_prev',c(1))))
neg('forest_duplicate_branch_target',lambda a,b,p,q:q[1][0].__setitem__('else',go(1,2)))
neg('forest_continuation_after_transfer',lambda a,b,p,q:q[2].append(bind('test',c(99))))
neg('forest_terminal_branch_missing_else',lambda a,b,p,q:q[1][0].pop('else'))
def cyc(a,b,p,q):
 a.update({5:{6},6:{5}});b.update({5:{6},6:{5}});q.update({5:go(5,6),6:go(6,5)})
neg('forest_single_parent_cycle',cyc)
# Separate own synthetic typed SSA diamond. No private expected outputs.
blocks=[1,2,3,4];edges={1:{2,3},2:{4},3:{4},4:set()};pred={1:set(),2:{1},3:{1},4:{2,3}}
types={n:(32,True) for n in ('a','b','c','d')};ops={1:[(set(),{'a'})],2:[({'a'},{'b'})],3:[({'a'},{'c'})],4:[({'d'},set())]};phi={1:{},2:{},3:{},4:{'d':{2:'b',3:'c'}}}
x=compact.allocation(blocks,edges,pred,1,types,ops,phi);assert x==compact.allocation(blocks,edges,pred,1,dict(reversed(list(types.items()))),ops,phi)
assert set(x['colors'])==set(types) and set(x['phi_scratch'])=={(4,'d')} and set(x['colors'].values()).isdisjoint(x['phi_scratch'].values()) and x['point_count']>0 and x['max_live']>=2
assert x['colors']['a']!=x['colors']['b'] and x['colors']['a']!=x['colors']['c'];done('typed_liveness_phi_storage_deterministic')
bad=dict(types);bad['b']=(8,False);reject('typed_phi_type_mismatch',lambda:compact.allocation(blocks,edges,pred,1,bad,ops,phi))
reject('typed_phi_missing_predecessor',lambda:compact.allocation(blocks,edges,pred,1,types,ops,{**phi,4:{'d':{2:'b'}}}))
reject('typed_unknown_instruction_reference',lambda:compact.allocation(blocks,edges,pred,1,types,{**ops,2:[({'missing'},{'b'})]},phi))
assert compact.chains([1,2,3],{1:{2},2:{3},3:set()},{1:set(),2:{1},3:{2}},1,{1:{},2:{},3:{}},{1:True,2:True,3:False})=={1:(1,2,3)};done('exact_linear_chain')
# Symbolic branch tree test: exact declared keys only, not arbitrary selector admission.
keys=[7,2,11,3,17];leaf=lambda k:('leaf',k);branch=lambda cond,a,b:('if',cond,a,b);lt=lambda a,b:('lt',a,b)
tree=compact.balanced(keys,leaf,branch,'selector',lambda x:x,lt)
assert tree==compact.balanced(list(reversed(keys)),leaf,branch,'selector',lambda x:x,lt)
def pick(t,k):
 if isinstance(t,list):
  assert len(t)==1;return pick(t[0],k)
 if t[0]=='leaf':return t[1]
 op,ref,b=t[1];assert op=='lt' and ref=='selector';return pick(t[2] if k<b else t[3],k)
assert [pick(tree,k)for k in keys]==keys;done('balanced_selector_declared_keys_deterministic')
reject('balanced_duplicate_key',lambda:compact.balanced([1,1],leaf,branch,'selector',lambda x:x,lt))
reject('balanced_empty_key',lambda:compact.balanced([],leaf,branch,'selector',lambda x:x,lt))
print(json.dumps({'scope':'only own synthetic offline generic components; not actual C or Bind runtime','controls':results,'passed':len(results)},sort_keys=True,separators=(',',':')))
