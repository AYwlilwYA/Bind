"""Bounded terminal serial-order prediction from actual checked atomic IR.
Not a scheduler, proof of all interleavings, or language evaluator replacement.
Unknown unsupported operations fail closed. No execution input or grant changed.
"""
from itertools import permutations
import math,copy
class Unknown(Exception):pass
def require(c,msg):
 if not c:raise Unknown(msg)
def i64(x):require(type(x)is int and -(1<<63)<=x<(1<<63),'exact bounded i64 required');return x
def pop(stack,n):
 require(type(n)is int and n>=0 and len(stack)>=n,'checked stack shape')
 if not n:return []
 a=stack[-n:];del stack[-n:];return a
def primitive(name,a,cells,reads,writes,mode):
 if name in ('add','sub','mul'):
  require(len(a)==2,'binary');x,y=map(i64,a);return i64(x+y if name=='add'else x-y if name=='sub'else x*y)
 if name in ('lt','le','gt','ge','eq','ne'):
  require(len(a)==2,'compare')
  x,y=a
  if name in ('eq','ne'):require(type(x)is type(y)and type(x)in (int,str,bool),'exact compare type');return (x==y) if name=='eq'else (x!=y)
  x,y=map(i64,a);return {'lt':x<y,'le':x<=y,'gt':x>y,'ge':x>=y}[name]
 if name=='select':
  require(len(a)==3 and type(a[0])is bool,'typed select');return a[1]if a[0]else a[2]
 if name=='not':require(len(a)==1 and type(a[0])is bool,'typed not');return not a[0]
 if name=='cell_read':
  require(mode in ('region','after_join')and len(a)==1 and type(a[0])is str and a[0]in reads and a[0]in cells,'explicit proved state read');return i64(cells[a[0]])
 if name=='cell_write':
  require(mode=='region'and len(a)==2 and type(a[0])is str and a[0]in writes and a[0]in cells,'explicit proved staged write');cells[a[0]]=i64(a[1]);return True
 raise Unknown('unsupported checked primitive '+name)
def ports(fn,args):
 ps=fn['ports'];require(set(args)=={p['id']for p in ps}and all(p['type']=='i64'for p in ps),'exact i64 port interface')
 return {p['slot']:i64(args[p['id']])for p in ps}
def argmap(fn,edges,values):
 ps=fn['ports'];require(type(edges)is list and len(edges)==len(values)==len(ps)and sorted(edges)==list(range(len(ps))),'all ordered checked ports')
 return {ps[i]['id']:i64(v)for i,v in zip(edges,values)}
class Model:
 def __init__(self,ir,max_ops=8192):
  self.ir=ir;self.fs={f['index']:f for f in ir['functions']};self.ops=0;self.cap=max_ops
  require(ir['schema']==5 and ir['imports']==[] and len(ir['constraints'])==len(ir['atomic_regions'])==1,'initial one actual guarded lexical region')
  self.rule=ir['constraints'][0];self.region=ir['atomic_regions'][0]
  require(self.rule['boundary']=='commit'and self.region['footprint_complete']is True and self.rule['target']==self.region['target'] and self.rule['atomic']==self.region['id'],'exact guard-region identity')
  self.by={f['id']:f for f in self.fs.values()}
  require(len(self.by)==len(self.fs),'actual unique checked DefID')
  self.reads=set(self.region['reads']);self.writes=set(self.region['writes'])
 def tick(self,i):
  self.ops+=1;require(self.ops<=self.cap,'static work budget')
 def statement(self,fn,i,stack,loc,cells,mode,chain):
  self.tick(i);op=i['op']
  if op=='const':
   v=i['literal'];require(type(v)in (int,bool,str)or v is None,'simple checked literal')
   if type(v)is int:i64(v)
   stack.append(v)
  elif op=='load':require(i['a']in loc,'bound checked local');stack.append(loc[i['a']])
  elif op=='bind':loc[i['a']]=pop(stack,1)[0]
  elif op=='prim':
   a=pop(stack,i['b']);stack.append(primitive(i['primitive'],a,cells,self.reads,self.writes,mode))
  elif op=='call':
   target=self.fs[i['a']];args=argmap(target,i['edges'],pop(stack,i['b']))
   stack.append(self.function(target,args,cells,mode,chain))
  elif op=='record':
   keys=i['literal'];require(type(keys)is list and len(keys)==i['a']and len(set(keys))==len(keys),'checked record field order');stack.append(dict(zip(keys,pop(stack,i['a']))))
  else:raise Unknown('unsupported checked ordinary instruction '+op)
 def function(self,fn,args,cells,mode,chain):
  require(fn['id']not in chain and len(chain)<8 and (not fn.get('requires_atomic')or mode=='region'),'bounded ordinary call')
  # In pure predicate the actual core checked effect mask must be zero; in
  # atomic region helper may only access the proved cells.
  require(not(fn['effect_mask']&~(24 if mode=='region'else 0)),'deterministic checked helper effects')
  loc=ports(fn,args);st=[];code=fn['code']
  require(len(code)<=512 and code and code[-1]['op']=='end' and all(i['pc']==j for j,i in enumerate(code)),'bounded straight-line checked function')
  for i in code[:-1]:self.statement(fn,i,st,loc,cells,mode,(*chain,fn['id']))
  self.tick(code[-1]);require(len(st)==1,'ordinary return stack');return st[0]
 def root(self,inputs):
  fn=self.fs[self.ir['entry']];loc=ports(fn,inputs);st=[];tasks=[];phase='start';group=None;capacity=None;after=None
  for i in fn['code']:
   op=i['op']
   if op=='prim'and i['primitive']=='group_new':
    self.tick(i);a=pop(st,i['b']);require(phase=='start'and len(a)==2,'one explicit group');limit,capacity=map(i64,a);require(limit>=1 and capacity>=0 and limit+capacity<=1024,'bounded group');group=('group',i['pc']);st.append(group);phase='spawning'
   elif op=='spawn':
    self.tick(i);require(phase=='spawning','spawn only before close/join');fn2=self.fs[i['a']];edges=i['edges'];args=argmap(fn2,edges,pop(st,len(edges)));require(pop(st,1)[0]==group and len(tasks)<5,'one bounded group only')
    require(fn2['id']==self.region['target'],'all tasks use single exact guarded region');tasks.append({'pc':i['pc'],'path':i['path'],'target':fn2['id'],'args':args,'port_order':[fn2['ports'][z]['id']for z in edges]});loc[i['b']]=('task',i['pc'])
   elif op=='prim'and i['primitive']=='group_close':
    self.tick(i);require(phase=='spawning'and pop(st,i['b'])==[group],'exact sealed group');phase='closed';st.append(True)
   elif op=='join':
    self.tick(i);require(phase=='closed'and pop(st,1)[0]==group and 1<=len(tasks)<=limit+capacity and not st,'exact join of all bounded tasks');loc[i['a']]=('unmodeled_join_rows',);after=i['pc']+1;break
   else:self.statement(fn,i,st,loc,{},'pure',())
  require(after is not None and fn['code'][-1]['op']=='end','joined ordinary deterministic result required')
  return fn,tasks,loc,after
 def transition(self,task,cells):
  fn=self.by[task['target']];region=self.region;a=region['begin_pc'];b=region['end_pc'];code=fn['code']
  require(a==0 and 0<a+1<b<len(code)and code[a]['op']=='atomic_begin'and code[b]['op']=='atomic_end'and code[a]['a']==b and code[b]['a']==a,'one exact contiguous checked atomic region')
  # No other state/scheduler operation outside the region, only ordinary
  # return and explicit self emission. The model does not predict emission
  # timing or retries, and actual runtime must verify them.
  require(code[-1]['op']=='end'and all(i['op']in ('load','const','bind','emit','end')and (i['op']!='emit'or i['a']==0) for i in code[b+1:]),'unsupported worker continuation')
  before=copy.deepcopy(cells);st=[];loc=ports(fn,task['args'])
  for i in code[a+1:b]:self.statement(fn,i,st,loc,cells,'region',(fn['id'],))
  require(not st,'region boundary stack must be empty')
  args={}
  for edge in self.rule['bindings']:
   ob=edge['observe'];require(ob['kind']in ('before','tentative')and ob['cell']in self.reads,'checked actual guard observation')
   args[edge['port']]=before[ob['cell']]if ob['kind']=='before'else cells[ob['cell']]
  ok=self.function(self.by[self.rule['predicate']],args,{},'pure',());require(type(ok)is bool,'actual checked predicate boolean')
  tentative=copy.deepcopy(cells)
  if not ok:cells.clear();cells.update(before)
  return {'spawn_pc':task['pc'],'status':'committed'if ok else'rejected','guard_inputs':args,'before':before,'tentative':tentative,'after':copy.deepcopy(cells)}
 def result(self,fn,loc,after,cells,path):
  st=[];loc=copy.deepcopy(loc)
  for i in fn['code'][after:-1]:
   # Only closed pure/result operations or proved read after join.
   self.statement(fn,i,st,loc,cells,'after_join',())
  require(len(st)==1,'exact root return projection')
  v=st[0]
  try:
   for k in path:v=v[k]
  except (IndexError,KeyError,TypeError):raise Unknown('unmodeled result path')
  require(type(v)in (int,bool,str) or v is None,'only exact scalar approved projection; joined diagnostics unknown')
  return v
 def predict(self,inputs,cells,path,expected,expected_publications,max_orders):
  require(all(type(k)is str and type(v)is int for k,v in cells.items())and set(cells)==self.reads,'exact approved cell snapshot')
  fn,tasks,loc,after=self.root(inputs);require(math.factorial(len(tasks))<=max_orders,'terminal order budget exceeded')
  result=[]
  for ts in permutations(tasks):
   current=copy.deepcopy(cells);steps=[]
   for task in ts:steps.append(self.transition(task,current))
   v=self.result(fn,loc,after,current,path);n=sum(x['status']=='committed'for x in steps)
   result.append({'order':[x['pc']for x in ts],'transitions':steps,'final_cells':current,'actual_result_projection_prediction':v,'publication_count_prediction':n,'matches_independent_subset':type(v)is type(expected)and v==expected and n==expected_publications})
  return {'status':'POSSIBLE'if any(x['matches_independent_subset']for x in result)else'NO_MATCH_IN_MODEL','scope':'bounded serial terminal transition overapproximation; no scheduler, retries, provisional guard order, universal safety or full target prediction','root':fn['id'],'tasks':tasks,'rule_id':self.rule['id'],'region_id':self.region['id'],'region_def_id':self.region['target'],'region_begin_pc':self.region['begin_pc'],'region_path':self.by[self.region['target']]['code'][self.region['begin_pc']]['path'],'orders':result,'work_instructions':self.ops,'expected_publication_count':expected_publications,'expected_result_projection':expected}
