#!/usr/bin/env python3
"""Independent finite typed relation interpreter. Does not run Bind or change Gate."""
import json,re
MIN,MAX=-(2**63),2**63-1
MAX_LIST=129;MAX_FIELDS=16;MAX_TYPE_DEPTH=8;MAX_TYPE_NODES=256;MAX_VALUE_NODES=4096;MAX_NODES=768;MAX_DEPTH=24;MAX_STEPS=200000;MAX_BYTES=16384
class Unknown(ValueError):pass
def need(x,m):
 if not x:raise Unknown(m)
def integer(x):return type(x)is int and MIN<=x<=MAX
def obj(x,keys):return type(x)is dict and set(x)==set(keys)
def name(x):return type(x)is str and bool(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,63}',x))
def load(raw):
 need(len(raw)<=MAX_BYTES,'resource: request bytes')
 def pairs(rows):
  d={}
  for k,v in rows:
   need(k not in d,'shape: duplicate JSON key');d[k]=v
  return d
 try:return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(Unknown('type: nonfinite JSON')))
 except (ValueError,RecursionError) as e:raise Unknown('invalid request: '+str(e)) from e
def schema(t,depth=0,meter=None):
 if meter is None:meter=[0]
 meter[0]+=1;need(depth<=MAX_TYPE_DEPTH and meter[0]<=MAX_TYPE_NODES,'resource: type depth/nodes')
 if t=='i64':return
 need(type(t)is dict and len(t)==1,'type: closed schema')
 k,v=next(iter(t.items()))
 if k=='list':schema(v,depth+1,meter)
 else:
  need(k in ('record','sum')and type(v)is dict and 1<=len(v)<=MAX_FIELDS and all(name(n)for n in v),'type: closed record/sum')
  for u in v.values():schema(u,depth+1,meter)
def validate(t,v,depth=0,meter=None):
 if meter is None:meter=[0]
 meter[0]+=1;need(depth<=MAX_TYPE_DEPTH and meter[0]<=MAX_VALUE_NODES,'resource: value depth/nodes')
 if t=='i64':need(integer(v),'type: i64 required');return
 k,u=next(iter(t.items()))
 if k=='list':
  need(type(v)is list,'type: list required');need(len(v)<=MAX_LIST,'resource: list length')
  for q in v:validate(u,q,depth+1,meter)
 elif k=='record':
  need(obj(v,u),'shape: exact record fields required')
  for n,q in u.items():validate(q,v[n],depth+1,meter)
 else:
  need(obj(v,('case','value'))and type(v['case'])is str and v['case'] in u,'shape: exact tagged variant required')
  validate(u[v['case']],v['value'],depth+1,meter)
def checked(x):
 need(integer(x),'arithmetic: i64 overflow');return x
def prepare(doc):
 need(obj(doc,('schema','reference','input_type','result_type','domain','rules'))and doc['schema']=='bind.independent-structured-observation-candidate-v1','schema: exact candidate')
 need(type(doc['reference'])is str and 1<=len(doc['reference'])<=512,'independent reference required')
 it,rt=doc['input_type'],doc['result_type'];schema(it);schema(rt)
 need(it=={'record':{'ids':{'list':'i64'}}},'scope: explicit single i64 list input')
 domain=doc['domain'];need(obj(domain,('min_items','max_items','coverage'))and type(domain['min_items'])is int and type(domain['max_items'])is int and 0<=domain['min_items']<=domain['max_items']<=MAX_LIST and domain['coverage']=='supplied_observations_only','scope: bounded observed domain')
 need(type(doc['rules'])is list and 1<=len(doc['rules'])<=16,'resource: rule count')
 used=0;result_refs=0
 def infer(x,env,depth=0):
  nonlocal used,result_refs
  used+=1;need(used<=MAX_NODES and depth<=MAX_DEPTH,'resource: AST bound')
  need(type(x)is list and len(x)>0 and type(x[0])is str,'shape: exact expression')
  op=x[0];a=x[1:]
  if op=='input':
   need(len(a)==1 and a[0]=='ids','type: explicit input port');return it['record']['ids']
  if op=='result':need(not a,'shape: result');result_refs+=1;return rt
  if op=='literal':
   need(len(a)==1 and (integer(a[0])or type(a[0])is bool),'type: scalar literal');return 'bool'if type(a[0])is bool else 'i64'
  if op=='var':
   need(len(a)==1 and name(a[0])and a[0]in env,'type: scoped index variable');return 'i64'
  if op in ('case','payload','field'):
   need(len(a)==2 and name(a[1]),'shape: projection and exact name')
   t=infer(a[0],env,depth+1);k='record'if op=='field'else'sum';need(type(t)is dict and k in t and a[1]in t[k],'type: exact closed projection')
   return 'bool'if op=='case'else t[k][a[1]]
  if op in ('len','sum'):
   need(len(a)==1,'shape: list operation');t=infer(a[0],env,depth+1);need(type(t)is dict and 'list'in t and (op=='len'or t['list']=='i64'),'type: list operation');return 'i64'
  if op=='index':
   need(len(a)==2,'shape: index');t=infer(a[0],env,depth+1);need(type(t)is dict and 'list'in t and infer(a[1],env,depth+1)=='i64','type: list integer index');return t['list']
  if op in ('all','count'):
   need(len(a)==3 and name(a[0])and a[0]not in env,'type: fresh bounded index binder');t=infer(a[1],env,depth+1);need(type(t)is dict and 'list'in t and infer(a[2],env|{a[0]},depth+1)=='bool','type: bounded predicate over list');return 'bool'if op=='all'else'i64'
  if op=='not':need(len(a)==1 and infer(a[0],env,depth+1)=='bool','type: not bool');return 'bool'
  need(op in ('add','sub','eq','ne','lt','le','gt','ge','and','or')and len(a)==2,'shape: whitelist operation')
  q=[infer(y,env,depth+1)for y in a];want='bool'if op in ('and','or')else'i64';need(q==[want,want],'type: exact operands')
  return 'i64'if op in ('add','sub')else'bool'
 ids=set()
 for q in doc['rules']:
  need(obj(q,('id','when','must'))and name(q['id'])and q['id']not in ids,'shape: stable unique rule name');ids.add(q['id']);need(infer(q['when'],set())=='bool','type: when bool');before=result_refs;need(infer(q['must'],set())=='bool'and result_refs>before,'type: must bool references actual result')
 return it,rt
def observe(doc,inputs,result):
 """One explicitly supplied observation, not an exhaustive proof or Gate."""
 try:
  it,rt=prepare(doc);validate(it,inputs);validate(rt,result);dom=doc['domain'];need(dom['min_items']<=len(inputs['ids'])<=dom['max_items'],'domain: outside declared observation length')
  steps=0
  def run(x,env):
   nonlocal steps
   steps+=1;need(steps<=MAX_STEPS,'resource: evaluation steps');op=x[0];a=x[1:]
   if op=='input':return inputs[a[0]]
   if op=='result':return result
   if op=='literal':return a[0]
   if op=='var':return env[a[0]]
   if op=='case':return run(a[0],env)['case']==a[1]
   if op=='payload':
    v=run(a[0],env);need(v['case']==a[1],'shape: variant case mismatch');return v['value']
   if op=='field':return run(a[0],env)[a[1]]
   if op=='len':return checked(len(run(a[0],env)))
   if op=='sum':
    n=0
    for x in run(a[0],env):n=checked(n+x)
    return n
   if op=='index':
    v=run(a[0],env);i=run(a[1],env);need(integer(i)and 0<=i<len(v),'bounds: index');return v[i]
   if op in ('all','count'):
    v=run(a[1],env);pred=(run(a[2],{**env,a[0]:i})for i in range(len(v)));return all(pred)if op=='all'else checked(sum(1 for yes in pred if yes))
   if op=='and':return run(a[0],env) and run(a[1],env)
   if op=='or':return run(a[0],env) or run(a[1],env)
   if op=='not':return not run(a[0],env)
   x,y=map(lambda v:run(v,env),a)
   if op=='add':return checked(x+y)
   if op=='sub':return checked(x-y)
   if op=='eq':return x==y
   if op=='ne':return x!=y
   if op=='lt':return x<y
   if op=='le':return x<=y
   if op=='gt':return x>y
   if op=='ge':return x>=y
   raise Unknown('unadmitted operation')
  rows=[]
  for q in doc['rules']:
   try:state='EXCLUDED'if not run(q['when'],{}) else 'MATCH'if run(q['must'],{}) else 'CONFLICT';rows.append({'id':q['id'],'status':state})
   except Unknown as e:rows.append({'id':q['id'],'status':'UNKNOWN','reason':str(e)})
  states={q['status']for q in rows};status='UNKNOWN'if 'UNKNOWN'in states or states=={'EXCLUDED'}else'CONFLICT'if 'CONFLICT'in states else'MATCH'
  return {'status':status,'rules':rows,'steps':steps,'approval_granted':False,'gate':False,'not_all_inputs_proved':True}
 except (Unknown,RecursionError,TypeError,KeyError) as e:return {'status':'UNKNOWN','reason':str(e),'approval_granted':False,'gate':False,'not_all_inputs_proved':True}
