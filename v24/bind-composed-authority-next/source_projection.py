"""Bounded deterministic source elaboration; no evaluation, typing inference or business logic.
A role declaration becomes one ordinary finite-sum witness. The authority is
the input graph with stable type_defs; output is a derived executable graph.
This prototype is not the current public core's native source admission.
"""
import argparse,hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'bind-object-model-unify'))
from experiments.object_view import EXPR,STMT,RULES,locate,canon,sha
PREFIX='@role/'
MAX_BYTES=2*1024*1024;MAX_NODES=100_000;MAX_DEPTH=96
class Error(Exception):
 def __init__(self,code,msg,path='$'):self.code,self.path=code,path;super().__init__(msg)
def req(ok,code,msg,path='$'):
 if not ok:raise Error(code,msg,path)
def pair_unique(xs):
 d={}
 for k,v in xs:
  req(k not in d,'E_SCHEMA','duplicate JSON key');d[k]=v
 return d
def read(p):
 b=Path(p).read_bytes();req(len(b)<=MAX_BYTES,'E_RESOURCE','source byte budget')
 def reject(_):raise Error('E_SCHEMA','exact integers only')
 try:return json.loads(b,object_pairs_hook=pair_unique,parse_float=reject,parse_constant=reject)
 except (ValueError,UnicodeError,RecursionError) as e:raise Error('E_SCHEMA','invalid or deeply nested JSON') from e
def pos(p,k):return p+'/'+str(k).replace('~','~0').replace('/','~1')
def case_id(type_id):return PREFIX+type_id
# Explicit traversal of only *semantic type positions*, reusing existing object
# walker tables. Add just already-implemented finite Sum operations. Const
# payloads/type-shaped field values are never interpreted as type nodes.
EX={**EXPR,'variant':{'type':'type','value':'expr'}}
ST={**STMT,'match':{'value':'expr','cases':'case_map'}}
RU={**RULES,'case':{'body':'block'}}
class Projection:
 def __init__(self,source):
  self.source=source;self.nodes=0;self.bytes=0;self.table=source.get('type_defs',{})
  req(type(self.table)is dict and len(self.table)<=4096,'E_TYPE_ALIAS','type_defs, when present, must be bounded stable ID map')
  self.roles={k for k,v in self.table.items() if type(v)is dict and set(v)=={'role'}}
  for k in self.table:req(isinstance(k,str)and bool(re.fullmatch(r'[A-Za-z0-9_.:@-]{1,192}',k)),'E_TYPE_ALIAS','invalid stable type ID')
  self.role_cases={case_id(k) for k in self.roles}
 def charge(self,x,p,d):
  req(d<=MAX_DEPTH,'E_RESOURCE','projection depth budget',p)
  self.nodes+=1;self.bytes+=8
  if type(x)is str:
   try:self.bytes+=len(x.encode('utf-8'))
   except UnicodeError as e:raise Error('E_SCHEMA','invalid Unicode scalar',p) from e
  elif type(x)is int:req(-(1<<63)<=x<(1<<63),'E_SCHEMA','integer outside i64',p)
  req(self.nodes<=MAX_NODES and self.bytes<=MAX_BYTES,'E_RESOURCE','projection work budget',p)
 def plain(self,x,p,d):
  self.charge(x,p,d)
  if type(x)is dict:
   for k,v in x.items():self.charge(k,p,d+1);self.plain(v,pos(p,k),d+1)
  elif type(x)is list:
   for i,v in enumerate(x):self.plain(v,pos(p,i),d+1)
  else:req(type(x) in (str,int,bool,type(None)),'E_SCHEMA','invalid JSON value',p)
  return x
 def typ(self,x,p,d=0,seen=(),closed=False):
  self.charge(x,p,d)
  if type(x)is str:
   req(not closed or x in ('i64','bool','text','unit'),'E_TYPE_ALIAS','closed immutable alias required (no Any/free variables/authority)',p)
   return x
  req(type(x)is dict,'E_TYPE_ALIAS','invalid type descriptor',p)
  if set(x)=={'alias'}:
   k=x['alias'];req(type(k)is str and k in self.table,'E_TYPE_ALIAS','unknown stable type alias',p)
   req(k not in seen,'E_TYPE_ALIAS_CYCLE','cyclic role/alias declaration',p)
   t=self.table[k];q=pos('$/type_defs',k)
   if k in self.roles:
    # Only declarations can originate the reserved discriminator. Identity
    # is explicit and not inferred from representation or display spelling.
    self.charge(case_id(k),q,d+1)
    return {'sum':{case_id(k):self.typ(t['role'],q+'/role',d+1,seen+(k,),True)}}
   return self.typ(t,q,d+1,seen+(k,),True)
  if set(x)=={'kind','bits','signed'}:
   req(x['kind']=='int' and type(x['bits'])is int and type(x['signed'])is bool,'E_TYPE_ALIAS','invalid fixed integer type',p)
   return self.plain(x,p,d)
  req(len(x)==1,'E_TYPE_ALIAS','unknown type constructor for role projection',p)
  k,v=next(iter(x.items()));q=pos(p,k)
  if k in ('list','cell'):
   req(k!='cell' or not closed,'E_TYPE_ALIAS','closed role representation cannot contain live cell',p)
   return {k:self.typ(v,q,d+1,seen,closed)}
  if k in ('record','sum'):
   req(type(v)is dict and (k!='sum' or bool(v)),'E_TYPE_ALIAS','type fields/cases must be map',q)
   out={}
   for a,b in v.items():
    self.charge(a,q,d+1)
    req(k!='sum' or not a.startswith(PREFIX),'E_ROLE_DECL','reserved role case ID must originate in role declaration',pos(q,a))
    out[a]=self.typ(b,pos(q,a),d+1,seen,closed)
   return {k:out}
  if k=='closure':
   req(not closed and type(v)is dict,'E_TYPE_ALIAS','closed role representation cannot contain closure authority',p)
   out={}
   for a,b in v.items():
    if a=='returns':out[a]=self.typ(b,pos(q,a),d+1,seen)
    elif a=='params':out[a]=self.typemap(b,pos(q,a),d+1)
    else:out[a]=self.plain(b,pos(q,a),d+1)
   return {k:out}
  if k=='resource':
   req(not closed,'E_TYPE_ALIAS','closed role representation cannot contain resource',p)
   return self.plain(x,p,d)
  raise Error('E_TYPE_ALIAS','unsupported type constructor in projection: '+k,p)
 def typemap(self,x,p,d):
  req(type(x)is dict,'E_SCHEMA','type map required',p);self.charge(x,p,d)
  out={}
  for k,v in x.items():self.charge(k,p,d+1);out[k]=self.typ(v,pos(p,k),d+1)
  return out
 def walk(self,x,k,p,d):
  if k=='type':return self.typ(x,p,d)
  if k=='type_map':return self.typemap(x,p,d)
  self.charge(x,p,d)
  if k in ('block','expr_list','edges'):
   req(type(x)is list,'E_SCHEMA','ordered semantic array required',p)
   t={'block':'stmt','expr_list':'expr','edges':'edge'}[k]
   return [self.walk(v,t,pos(p,i),d+1) for i,v in enumerate(x)]
  req(type(x)is dict,'E_SCHEMA','semantic object required',p)
  if k in ('expr_map','case_map'):
   out={};t='expr' if k=='expr_map' else 'case'
   for a,v in x.items():
    self.charge(a,p,d+1)
    if k=='case_map' and a.startswith(PREFIX):req(a in self.role_cases,'E_ROLE_DECL','unknown declared role case',pos(p,a))
    out[a]=self.walk(v,t,pos(p,a),d+1)
   return out
  if k in ('stmt','expr'):
   table=ST if k=='stmt' else EX;op=x.get('op')
   req(op in table,'E_SCOPE','unsupported exact source operation '+str(op),p);rule=table[op]
   if op=='variant' and isinstance(x.get('case'),str) and x['case'].startswith(PREFIX):
    req(x['case'] in self.role_cases,'E_ROLE_DECL','unknown declared role case',p)
  else:rule=RU[k]
  # No extra type/semantic validation invented here: the actual lower/check
  # gate still checks all fields, effect, scopes, signatures, variants/matches.
  out={}
  for a,v in x.items():
   self.charge(a,p,d+1);q=pos(p,a)
   if a in rule and not (k=='stmt' and x.get('op')=='bind' and a=='value' and v is None):
    out[a]=self.walk(v,rule[a],q,d+1)
   else:out[a]=self.plain(v,q,d+1)
  return out
 def run(self):
  self.plain(self.source,'$',0)
  # Work meter includes all declaration checks + all actual expansion
  # occurrences. Cycles/oversize stop before construction of the next node.
  decls={k:self.typ({'alias':k},pos('$/type_defs',k)) for k in sorted(self.table)}
  # Separate top-level role registry retained in authority, not passed to
  # legacy native schema. No destructive edit / re-hash of input source.
  import copy
  authority=self.source
  projected=copy.deepcopy({k:v for k,v in authority.items() if k!='type_defs'})
  routes=locate(projected)
  for oid,row in routes.items():
   path=row['path'];parent=projected
   for a in path[:-1]:parent=parent[a]
   parent[path[-1]]=self.walk(parent[path[-1]],'definition','$/'+ '/'.join(map(str,path)),0)
  req(len(canon(projected))<=MAX_BYTES,'E_RESOURCE','materialized projection byte budget')
  receipt={'schema':'bind.source-projection-v1','source_sha256':sha(authority),'projected_source_sha256':sha(projected),
    'projection_rule_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'projection_dependency_sha256':{'object_view.py':hashlib.sha256((ROOT/'bind-object-model-unify/experiments/object_view.py').read_bytes()).hexdigest()},
    'role_witnesses':{k:decls[k] for k in sorted(self.roles)},'authority':'derived_projection_not_approval',
    'work':{'nodes':self.nodes,'bytes':self.bytes}}
  return projected,receipt
def project(source):
 req(type(source)is dict,'E_SCHEMA','source graph required')
 return Projection(source).run()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('-o','--output',required=True);p.add_argument('--receipt',required=True);a=p.parse_args()
 try:
  x,r=project(read(a.source));Path(a.output).write_bytes(canon(x));Path(a.receipt).write_bytes(canon(r));print(json.dumps({'ok':True,**r}))
 except Error as e:print(json.dumps({'ok':False,'code':e.code,'error':str(e),'path':e.path}));return 1
 return 0
if __name__=='__main__':raise SystemExit(main())
