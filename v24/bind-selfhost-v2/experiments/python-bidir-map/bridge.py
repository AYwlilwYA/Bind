"""Explicit bounded native Python int / uniquely owned list builder projection.
Actual Python AST, actual executable Python; no arbitrary source execution in
parser. Exact evaluation-order and stable keyword destination preservation.
New program source is checked using the existing Bind checker before commit.
"""
from __future__ import annotations
import ast,copy,hashlib,io,json,keyword,pathlib,re,subprocess,tempfile,tokenize
H=pathlib.Path(__file__).resolve().parent;ROOT=H.parents[1];BIN=ROOT.parent/'bind-unified-simulation-next/build-runtime/bind-core'
I64_MIN=-(1<<63);I64_MAX=(1<<63)-1
TYPES={'i64','bool','text'};ARITH={'add','sub','mul','div','mod'};CMP={'eq':'==','ne':'!=','lt':'<','le':'<=','gt':'>','ge':'>='};LOGIC={'and','or'}
OPS={ast.Add:'add',ast.Sub:'sub',ast.Mult:'mul',ast.Eq:'eq',ast.NotEq:'ne',ast.Lt:'lt',ast.LtE:'le',ast.Gt:'gt',ast.GtE:'ge'}
HELPERS={'bind_'+k:k for k in ARITH}|{'bind_get':'get','bind_map_get':'get','bind_map_has':'has'};IMPORTS=set(HELPERS)|{'i64','bind_signature'};RESERVED=IMPORTS|{'int','bool','str','dict','text','list','len','enumerate','range','True','False','None','__name__','__builtins__'}
class BridgeError(Exception):
 def __init__(self,code,msg,path='$'):super().__init__(msg);self.code=code;self.path=path
 def data(self):return {'ok':False,'code':self.code,'path':self.path,'error':str(self)}
def req(test,code,msg,path='$'):
 if not test:raise BridgeError(code,msg,path)
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def pairs(xs):
 d={}
 for k,v in xs:req(k not in d,'E_SCHEMA','duplicate JSON key '+k);d[k]=v
 return d
def load(p):return json.loads(pathlib.Path(p).read_text(),object_pairs_hook=pairs)
def write(p,v):pathlib.Path(p).write_bytes(canon(v)+b'\n');return pathlib.Path(p)
def exact(x,required,optional=()):return isinstance(x,dict) and set(required)<=set(x)<=set(required)|set(optional)
def const(value):return {'op':'const','value':value}
def ref(id):return {'op':'ref','id':id}
def prim(name,args):return {'op':'prim','name':name,'args':args}
def call(target,edges):return {'op':'call','target':target,'args':[{'port':k,'value':v} for k,v in edges]}
def loc(node):return '$py/'+str(getattr(node,'lineno',0))+':'+str(getattr(node,'col_offset',0))
def validate_graph(g):
 with tempfile.TemporaryDirectory(dir=H,prefix='check-') as d:
  p=pathlib.Path(d)/'graph.json';write(p,g);r=subprocess.run([str(BIN),'check',str(p)],capture_output=True,text=True,timeout=45);o=json.loads(r.stdout)
  if not o.get('ok'):raise BridgeError(o.get('code','E_CHECK'),o.get('message',o.get('error','Bind checker rejected')),o.get('path','$'))
 return o

def names(ids,prefix,reserved=()):
 used=set(reserved)|RESERVED;out={}
 for stable in sorted(ids):
  req(isinstance(stable,str) and stable,'E_REF','empty stable ID');nice=re.sub(r'[^A-Za-z0-9_]','_',stable)
  if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',nice) or keyword.iskeyword(nice) or nice.startswith('__'):nice=prefix+'_'+nice.lstrip('_')
  if nice in used:nice=prefix+'_'+nice+'_h'+hashlib.sha256(stable.encode()).hexdigest()[:12]
  req(nice.isidentifier() and not keyword.iskeyword(nice) and nice not in used,'E_REF','projection identifier collision');used.add(nice);out[stable]=nice
 return out

# Projection-only type selection for this admitted language subset.
# Empty list has an uninstantiated element type (None), not source Any
# authorization. A concrete declared/append element may refine it.
def list_type(t):return {'list':t}
def is_list(t):return isinstance(t,dict)and set(t)=={'list'}
def map_type(t):return {'map':t}
def is_map(t):return isinstance(t,dict) and set(t)=={'map'}
def valid_projection_type(t):
 return (isinstance(t,str)and t in TYPES) or (is_list(t) and isinstance(t['list'],str) and t['list'] in TYPES) or (is_map(t) and (is_map(t['map']) or isinstance(t['map'],str)) and valid_projection_type(t['map']))
def text_literal(s,p):
 try:n=len(s.encode('utf-8'))
 except UnicodeError:raise BridgeError('E_TYPE','invalid Unicode scalar text',p)
 req(n<=4096,'E_RESOURCE','text literal/key exceeds 4096 UTF-8 bytes',p)
 return const(s)
def merge_type(a,b,p):
 if a==b:return a
 if is_list(a) and is_list(b):
  if a['list'] is None:return b
  if b['list'] is None:return a
 raise BridgeError('E_TYPE','projection type mismatch: '+str(a)+' versus '+str(b),p)
def accepts(actual,formal,p):return merge_type(actual,formal,p)
def annotate_type(t):
 if is_map(t):return 'dict[str, '+annotate_type(t['map'])+']'
 if is_list(t):req(t['list'] in TYPES,'E_UNSUPPORTED','unresolved list element annotation');return 'list['+annotate_type(t['list'])+']'
 return 'str' if t=='text' else t

def type_expr(x,env,sigs,p='$'):
 req(isinstance(x,dict),'E_UNSUPPORTED','non-expression',p);op=x.get('op')
 if op=='const' and exact(x,['op','value']):
  v=x['value'];req(type(v) in (int,bool,str),'E_UNSUPPORTED','only bool/i64/text constants',p)
  if type(v)==str:text_literal(v,p);return 'text'
  if type(v)==bool:return 'bool'
  req(I64_MIN<=v<=I64_MAX,'E_TYPE','literal outside i64',p);return 'i64'
 if op=='list' and exact(x,['op','items']):
  req(isinstance(x['items'],list),'E_SCHEMA','list items required',p);elem=None
  for i,v in enumerate(x['items']):
   t=type_expr(v,env,sigs,p+'/items/'+str(i));req(isinstance(t,str)and t in TYPES,'E_UNSUPPORTED','first list profile stores i64/Bool values',p)
   elem=t if elem is None else merge_type(elem,t,p)
  return list_type(elem)
 if op=='record' and exact(x,['op','fields','type']):
  t=x['type'];req(is_map(t) and valid_projection_type(t) and isinstance(x['fields'],dict),'E_TYPE','closed typed dict literal required',p)
  for k,v in x['fields'].items():
   text_literal(k,p)
   req(v.get('op') in ('const','record'),'E_UNSUPPORTED','dict literals require constant scalar/nested dict values (ordered expressions not admitted)',p)
   req(type_expr(v,env,sigs,p)==t['map'],'E_TYPE','heterogeneous dict literal',p)
  return t
 if op=='ref' and exact(x,['op','id']):req(x['id'] in env,'E_REF','unknown local '+str(x['id']),p);return env[x['id']]
 if op=='prim' and exact(x,['op','name','args']):
  n=x['name'];args=x['args'];req(n in ARITH or n in CMP or n in LOGIC or n in ('not','len','get','append','has'),'E_UNSUPPORTED','unmapped projection intrinsic '+str(n),p)
  req(isinstance(args,list) and len(args)==(1 if n in ('not','len') else 2),'E_PORT','primitive arity',p);ts=[type_expr(v,env,sigs,p+'/args/'+str(i)) for i,v in enumerate(args)]
  if n=='len':req(is_list(ts[0]) or is_map(ts[0]) or ts[0]=='text','E_TYPE','len requires list/dict/text',p);return 'i64'
  if n=='get':
   if is_map(ts[0]):req(ts[1]=='text','E_TYPE','dict key must be str',p);return ts[0]['map']
   req(is_list(ts[0]) and ts[0]['list'] in TYPES and ts[1]=='i64','E_TYPE','get requires typed list and i64 index',p);return ts[0]['list']
  if n=='has':req(is_map(ts[0]) and ts[1]=='text','E_TYPE','membership requires typed dict and str key',p);return 'bool'
  if n=='append':
   req(is_list(ts[0]) and isinstance(ts[1],str) and ts[1] in TYPES,'E_TYPE','append requires typed homogeneous list',p)
   return list_type(merge_type(ts[0]['list'],ts[1],p) if ts[0]['list'] is not None else ts[1])
  if n in ARITH or n in ('lt','le','gt','ge'):req(all(t=='i64' for t in ts),'E_TYPE','i64 operands required',p)
  elif n in LOGIC or n=='not':req(all(t=='bool' for t in ts),'E_TYPE','boolean operands required',p)
  else:req(ts[0]==ts[1],'E_TYPE','cannot compare distinct scalar types',p)
  return 'i64' if n in ARITH else 'bool'
 if op=='call' and exact(x,['op','target','args']):
  k=x['target'];req(k in sigs,'E_REF','unknown/ungranted target '+str(k),p);ps,ret=sigs[k];edges=x['args'];req(isinstance(edges,list),'E_PORT','ordered stable edges required',p);seen=set()
  for i,e in enumerate(edges):
   req(exact(e,['port','value']),'E_PORT','bad edge',p);k=e['port'];req(k in ps and k not in seen,'E_PORT','unknown or duplicate port '+str(k),p);seen.add(k);accepts(type_expr(e['value'],env,sigs,p+'/args/'+str(i)+'/value'),ps[k],p)
  req(seen==set(ps),'E_PORT','missing required port',p);return ret
 raise BridgeError('E_UNSUPPORTED','unsupported Python scalar projection operation '+str(op),p)

def signatures(g):
 req(exact(g,['schema','entry','defs']) and type(g['schema'])==int and g['schema']==1,'E_UNSUPPORTED','only closed local schema1; imports/new descriptors unsupported');req(isinstance(g['defs'],dict) and g['entry'] in g['defs'],'E_REF','invalid graph entry')
 result={}
 for id,d in g['defs'].items():
  p='$/defs/'+id;req(exact(d,['params','returns','body'],['type_params','exits']),'E_UNSUPPORTED','unsupported definition metadata',p)
  req(d.get('type_params',[])==[] and d.get('exits',['value'])==['value'],'E_UNSUPPORTED','generics/multi-exit not in scalar adapter',p)
  req(isinstance(d['params'],dict) and all(valid_projection_type(t) for t in d['params'].values()) and valid_projection_type(d['returns']) and not is_map(d['returns']),'E_UNSUPPORTED','requires explicit i64/bool or homogeneous list signature, not dynamic any or other container',p);result[id]=(d['params'],d['returns'])
 return result

def call_targets(x):
 if isinstance(x,list):
  for v in x:yield from call_targets(v)
 elif isinstance(x,dict):
  if x.get('op')=='call':yield x['target']
  # Const payload is data, never an executed call/edge.
  if x.get('op')=='const':return
  for v in x.values():yield from call_targets(v)

def collect(g):
 sig=signatures(g);envs={};edges={id:set(call_targets(d['body'])) for id,d in g['defs'].items()}
 # Python host recursion would impose a different observable depth budget; first
 # bridge conservatively rejects recursion cycles rather than guessing.
 # Explicit worklist and longest-path bound avoid Python's own parser/visitor
 # stack becoming the first guard. Standard Python adapter adds call wrappers,
 # so only finite acyclic call graphs with at most128 nested Bind frames are
 # admitted; deeper graphs require the future common depth/resource adapter.
 incoming={k:set() for k in edges};remaining={k:len(v) for k,v in edges.items()};depth={k:1 for k in edges}
 for caller,callees in edges.items():
  for target in callees:
   req(target in edges,'E_REF','unknown call target '+str(target));incoming[target].add(caller)
 queue=[k for k,n in remaining.items() if n==0];done=0
 while queue:
  k=queue.pop();done+=1
  req(depth[k]<=128,'E_RESOURCE','Python scalar call chain exceeds128 frames','$/defs/'+k)
  for caller in incoming[k]:
   depth[caller]=max(depth[caller],depth[k]+1);remaining[caller]-=1
   if remaining[caller]==0:queue.append(caller)
 req(done==len(edges),'E_UNSUPPORTED','recursive call cycle requires shared depth adapter')
 for id,d in g['defs'].items():
  env=dict(d['params']);p='$/defs/'+id+'/body'
  def block(xs,p):
   req(isinstance(xs,list),'E_SCHEMA','body must be list',p)
   for i,s in enumerate(xs):
    q=p+'/'+str(i);op=s.get('op') if isinstance(s,dict) else None
    if op=='bind' and exact(s,['op','target','value']) and s['value'] is not None:
     t=type_expr(s['value'],env,sig,q+'/value');k=s['target'];env[k]=t if k not in env else merge_type(env[k],t,q)
    elif op=='end' and exact(s,['op','value'],['reason','target']):req(s.get('reason','value')=='value' and s.get('target','current')=='current','E_UNSUPPORTED','non-current exit',q);accepts(type_expr(s['value'],env,sig,q+'/value'),d['returns'],q)
    elif op=='activate' and exact(s,['op','mode','cond','body'],['else']):req(s['mode'] in ('once','keep'),'E_UNSUPPORTED','unknown activation',q);req(type_expr(s['cond'],env,sig,q+'/cond')=='bool','E_TYPE','condition must be bool',q);block(s['body'],q+'/body');block(s.get('else',[]),q+'/else')
    else:raise BridgeError('E_UNSUPPORTED','statement outside Python scalar subset '+str(op),q)
  block(d['body'],p);envs[id]=env
 return sig,envs

def export_py(g,notes=None):
 validate_graph(g);sigs,envs=collect(g);fn_names=names(sigs,'bind_fn');m={'schema':'bind-python-map-projection-v5','source_sha256':digest(g),'entry':g['entry'],'functions':{},'annotations':[],'notes':notes or []}
 order=(notes or {}).get('parameter_order',{}) if isinstance(notes,dict)else {}
 req(isinstance(order,dict),'E_MAP','projection parameter order must be a map')
 for id,d in g['defs'].items():
  ns=names(envs[id],'bind_local',fn_names.values())
  # Imported positional signature order is view/ABI metadata, not a source
  # binding rule. Require an exact permutation; names still derive from
  # stable IDs. Existing calls always render keyword edges in evaluation order.
  port_order=order.get(id,sorted(d['params']))
  req(isinstance(port_order,list)and len(port_order)==len(d['params'])and set(port_order)==set(d['params']),'E_MAP','invalid projection parameter order: '+id)
  m['functions'][fn_names[id]]={'id':id,'ports':[{'id':k,'name':ns[k],'type':d['params'][k]} for k in port_order],'locals':{v:{'id':k,'type':envs[id][k]} for k,v in ns.items()},'returns':d['returns'],'optional':{k:d[k] for k in ('type_params','exits') if k in d}}
 # Python keywords in source order preserve Bind argument order directly. Only
 # optional explicit default exit fields are retained in independent map.
 def annotate(x,p):
  if isinstance(x,list):
   for i,y in enumerate(x):annotate(y,p+[i])
  elif isinstance(x,dict):
   if x.get('op')=='const':return
   if x.get('op')=='end':
    fields={k:x[k] for k in ('reason','target') if k in x}
    if fields:m['annotations'].append({'path':p,'op':'end',**fields})
   for k,v in x.items():annotate(v,p+[k])
 for id,d in g['defs'].items():annotate(d['body'],['defs',id,'body'])
 def expr(x,id):
  locs={v['id']:k for k,v in m['functions'][fn_names[id]]['locals'].items()};op=x['op']
  if op=='const':return repr(x['value'])
  if op=='ref':return locs[x['id']]
  if op=='record':return '{'+', '.join(repr(k)+': '+expr(v,id) for k,v in sorted(x['fields'].items()))+'}'
  if op=='list':return '['+', '.join(expr(y,id) for y in x['items'])+']'
  if op=='prim':
   n=x['name'];a=[expr(v,id) for v in x['args']]
   if n in ARITH:return 'bind_'+n+'('+', '.join(a)+')'
   if n=='len':return 'len('+a[0]+')'
   if n=='get':return 'bind_get('+', '.join(a)+')'
   if n=='has':return 'bind_map_has('+', '.join(a)+')'
   if n=='append':return '('+a[0]+' + ['+a[1]+'])'
   if n=='not':return '(not '+a[0]+')'
   return '('+a[0]+' '+(CMP.get(n,n))+' '+a[1]+')'
  if op=='call':
   k=x['target'];mp={x['id']:x['name'] for x in m['functions'][fn_names[k]]['ports']}
   return fn_names[k]+'('+', '.join(mp[e['port']]+'='+expr(e['value'],id) for e in x['args'])+')'
  raise AssertionError(op)
 def block(xs,id,depth):
  p='    '*depth;out=[];locs={v['id']:k for k,v in m['functions'][fn_names[id]]['locals'].items()}
  if not xs:return [p+'pass']
  for s in xs:
   op=s['op']
   if op=='bind':out.append(p+locs[s['target']]+' = '+expr(s['value'],id))
   elif op=='end':out.append(p+'return '+expr(s['value'],id))
   else:
    out.append(p+('if' if s['mode']=='once' else 'while')+' '+expr(s['cond'],id)+':');out+=block(s['body'],id,depth+1)
    if 'else'in s:out.append(p+'else:');out+=block(s['else'],id,depth+1)
  return out
 lines=['from bind_checked_map_py import i64, bind_signature, bind_add, bind_sub, bind_mul, bind_div, bind_mod, bind_get, bind_map_has','','# Python checked value view: stable IDs in projection map; ordinary immutable value operations.','']
 for id in sorted(sigs):
  f=m['functions'][fn_names[id]];lines+=['@bind_signature','def '+fn_names[id]+'('+', '.join(p['name']+': '+annotate_type(p['type']) for p in f['ports'])+') -> '+annotate_type(f['returns'])+':'];lines+=block(g['defs'][id]['body'],id,1)+['']
 text='\n'.join(lines)+'\n'
 # A current graph is the only source; an exact full reimport must match
 # before the public wrapper can publish any text or map.
 again,_=import_py(text,m)
 req(canon(again)==canon(g),'E_MAP','generated Python failed exact current graph reimport')
 return text,m

def annotation(n,imports):
 if isinstance(n,ast.Subscript) and isinstance(n.value,ast.Name) and n.value.id=='dict':
  req(isinstance(n.slice,ast.Tuple) and len(n.slice.elts)==2 and isinstance(n.slice.elts[0],ast.Name) and n.slice.elts[0].id=='str','E_TYPE','dict requires str key type',loc(n))
  t=map_type(annotation(n.slice.elts[1],imports));req(valid_projection_type(t),'E_TYPE','dict values must be scalar or nested dict',loc(n));return t
 if isinstance(n,ast.Subscript) and isinstance(n.value,ast.Name)and n.value.id=='list':
  req(isinstance(n.slice,ast.Name)and n.slice.id in {'i64','bool','int','str'},'E_UNSUPPORTED','bounded list[int]/list[i64]/list[bool] only',loc(n))
  return list_type(annotation(n.slice,imports))
 req(isinstance(n,ast.Name) and n.id in {'i64','bool','int','str'},'E_TYPE','explicit bounded int/i64/bool or homogeneous typed list required',loc(n))
 if n.id=='i64':req('i64'in imports,'E_REF','import i64 from bind_checked_map_py',loc(n))
 # The selected profile is an explicit i64-value projection, not a claim
 # that native Python int has a fixed width or all native inputs agree.
 return 'i64' if n.id=='int' else 'text' if n.id=='str' else n.id

def owned_list_builders(fn,parameter_names):
 # Closed lexical proof, not an inference from naming conventions or an
 # assumed CPython alias identity. Accept one fresh top-level list literal
 # and exactly one syntactic store of the name. Every use of that owner is
 # classified; unknown/escaping aliases and anything else reject. No
 # mutation of input, aliases, dynamic call or captured object is admitted.
 nodes=list(ast.walk(fn));parent={id(v):n for n in nodes for v in ast.iter_child_nodes(n)}
 append={}
 for n in nodes:
  if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='append':
   req(isinstance(n.func.value,ast.Name),'E_EFFECT','append receiver must be a uniquely owned local list builder',loc(n))
   name=n.func.value.id
   req(isinstance(parent.get(id(n)),ast.Expr)and len(n.args)==1 and not n.keywords and not isinstance(n.args[0],ast.Starred),'E_EFFECT','append only as an ordinary statement with one value',loc(n))
   append.setdefault(name,[]).append(n)
 proof={}
 for name,calls in append.items():
  p=loc(calls[0]);req(name not in parameter_names,'E_EFFECT','cannot mutate a borrowed input list',p)
  inits=[]
  for s in fn.body:
   if isinstance(s,ast.Assign)and len(s.targets)==1 and isinstance(s.targets[0],ast.Name)and s.targets[0].id==name and isinstance(s.value,ast.List):
    inits.append((s,s.targets[0]))
   elif isinstance(s,ast.AnnAssign)and isinstance(s.target,ast.Name)and s.target.id==name and isinstance(s.value,ast.List):
    inits.append((s,s.target))
  req(len(inits)==1,'E_EFFECT','append owner needs one top-level fresh list literal initializer',p);init,target=inits[0]
  stores=[n for n in nodes if isinstance(n,ast.Name)and n.id==name and isinstance(n.ctx,(ast.Store,ast.Del))]
  req(stores==[target],'E_EFFECT','list builder cannot be rebound/deleted or shadowed',p)
  for n in nodes:
   if not isinstance(n,ast.Name)or n.id!=name or not isinstance(n.ctx,ast.Load):continue
   use=parent.get(id(n));require=False
   if isinstance(use,ast.Attribute)and use.value is n and use.attr=='append':require=parent.get(id(use)) in calls
   elif isinstance(use,ast.Return)and use.value is n:require=True
   elif isinstance(use,ast.Call)and isinstance(use.func,ast.Name)and use.func.id=='len'and use.args==[n]and not use.keywords:require=True
   elif isinstance(use,ast.Subscript)and use.value is n and isinstance(use.ctx,ast.Load):require=True
   req(require and n.lineno>init.lineno,'E_EFFECT','local list builder escapes, aliases or has competing access',loc(n))
  proof[name]={'initializer':loc(init),'append_sites':[loc(z)for z in calls],'ownership':'single fresh lexical list owner; no alias/escape before direct value return'}
 return proof

def import_py(text,mapping=None,entry=None):
 req(len(text.encode())<=5*1024*1024,'E_RESOURCE','Python source exceeds projection 5MiB')
 try:tree=ast.parse(text);tokens=list(tokenize.generate_tokens(io.StringIO(text).readline))
 except (SyntaxError,tokenize.TokenError,IndentationError) as e:raise BridgeError('E_SYNTAX',str(e)) from e
 req(sum(1 for _ in ast.walk(tree))<=200000,'E_RESOURCE','Python AST outside node limit')
 imports=set();defs={};protos={};notes=[]
 for t in tokens:
  if t.type==tokenize.COMMENT:notes.append({'kind':'comment','line':t.start[0],'column':t.start[1],'text':t.string})
 for i,n in enumerate(tree.body):
  if isinstance(n,ast.ImportFrom):
   req(not defs and n.module=='bind_checked_map_py' and n.level==0,'E_UNSUPPORTED','only declared checked adapter import before functions',loc(n));req(all(x.asname is None and x.name in IMPORTS for x in n.names),'E_UNSUPPORTED','unknown adapter import',loc(n));imports.update(x.name for x in n.names);continue
  if i==0 and isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant) and isinstance(n.value.value,str):notes.append({'kind':'module_docstring','text':n.value.value});continue
  req(isinstance(n,ast.FunctionDef) and not getattr(n,'type_params',[]),'E_UNSUPPORTED','only synchronous named scalar functions',loc(n));k=n.name
  req(k not in defs and k not in RESERVED and not k.startswith('__'),'E_REF','duplicate/reserved function ID',loc(n));a=n.args
  req(not a.posonlyargs and not a.kwonlyargs and not a.defaults and not a.kw_defaults and a.vararg is None and a.kwarg is None,'E_UNSUPPORTED','no defaults, variadic, positional-only or keyword-only parameter grammar yet',loc(n))
  req(not n.decorator_list or len(n.decorator_list)==1 and isinstance(n.decorator_list[0],ast.Name) and n.decorator_list[0].id=='bind_signature' and 'bind_signature' in imports,'E_UNSUPPORTED','only trusted bind_signature decorator',loc(n));req(n.type_comment is None,'E_UNSUPPORTED','use explicit typed signature annotations',loc(n));ps=[(v.arg,annotation(v.annotation,imports)) for v in a.args];req(len({k for k,_ in ps})==len(ps) and all(k not in RESERVED for k,_ in ps),'E_PORT','duplicate/reserved parameter',loc(n));rt=annotation(n.returns,imports);defs[k]=n;protos[k]=(ps,rt)
 req(defs,'E_REF','no functions in module')
 if mapping:
  req(exact(mapping,['schema','source_sha256','entry','functions','annotations','notes']) and mapping.get('schema')=='bind-python-map-projection-v5' and isinstance(mapping['functions'],dict)and set(mapping['functions'])==set(defs),'E_MAP','changed function set requires explicit stable identity map');fm=copy.deepcopy(mapping['functions'])
  for k,f in fm.items():
   req(exact(f,['id','ports','locals','returns','optional'])and isinstance(f['locals'],dict)and isinstance(f['ports'],list),'E_MAP','exact function/local/port identity map',k)
   req(all(exact(z,['id','type'])and isinstance(z['id'],str)and z['id']and valid_projection_type(z['type'])for z in f['locals'].values())and len({z['id']for z in f['locals'].values()})==len(f['locals']),'E_MAP','exact unique stable local identities',k)
 else:fm={k:{'id':k,'ports':[{'id':p,'name':p,'type':t} for p,t in ps],'locals':{p:{'id':p,'type':t} for p,t in ps},'returns':rt,'optional':{}} for k,(ps,rt) in protos.items()}
 req(len(set(x['id'] for x in fm.values()))==len(fm),'E_MAP','duplicate stable DefID');sigs={}
 for k,(ps,rt) in protos.items():
  f=fm[k];req(f['returns']==rt and [(x['name'],x['type']) for x in f['ports']]==ps,'E_MAP','signature changed: explicitly update stable port map',loc(defs[k]));req(len({x['id'] for x in f['ports']})==len(ps),'E_MAP','duplicate stable PortID');req(all(f['locals'].get(x['name'])=={'id':x['id'],'type':x['type']} for x in f['ports']),'E_MAP','port/local ID map mismatch');sigs[f['id']]=({x['id']:x['type'] for x in f['ports']},rt)
 g={'schema':1,'entry':entry or (mapping and mapping['entry']) or (next(iter(sigs)) if len(sigs)==1 else None),'defs':{}};req(g['entry'] in sigs,'E_REF','specify valid stable entry')
 for k,fn in defs.items():
  f=fm[k];locmap=f['locals'];declared={x['name']:x['type'] for x in f['ports']};env={x['id']:x['type'] for x in f['ports']}
  # Python function-wide locals: assignment anywhere shadows global name. This
  # prototype rejects direct/indirect shadowed calls rather than treating the
  # matching identifier as the old global definition.
  locals_in_ast={n.id for n in ast.walk(fn) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store)}|set(declared)
  builders=owned_list_builders(fn,set(declared))
  for note in notes:
   if 'line'in note and fn.lineno<=note['line']<=fn.end_lineno:note['anchor']={'kind':'definition','def_id':f['id']}
  def expr(n):
   p=loc(n)
   if isinstance(n,ast.Constant):
    v=n.value;req(type(v) in (int,bool,str),'E_UNSUPPORTED','only bool/i64/text literal',p)
    if type(v)==str:return text_literal(v,p)
    req(type(v)==bool or I64_MIN<=v<=I64_MAX,'E_TYPE','i64 literal out of range',p);return const(v)
   if isinstance(n,ast.List):
    req(not any(isinstance(v,ast.Starred)for v in n.elts),'E_UNSUPPORTED','no list unpacking',p);return {'op':'list','items':[expr(v)for v in n.elts]}
   if isinstance(n,ast.Dict):
    req(n.keys and all(isinstance(k,ast.Constant) and type(k.value)==str for k in n.keys),'E_UNSUPPORTED','nonempty literal dict and explicit str keys required',p)
    fields={};elem=None
    for k,v in zip(n.keys,n.values):
     text_literal(k.value,p);req(k.value not in fields,'E_UNSUPPORTED','duplicate literal dict key',p)
     val=expr(v);req(val['op'] in ('const','record'),'E_UNSUPPORTED','dict literal values must be scalar constants or nested dict literals',p)
     t=type_expr(val,env,sigs,p);req(isinstance(t,str) and t in TYPES or is_map(t),'E_TYPE','dict value type unsupported',p)
     elem=t if elem is None else merge_type(elem,t,p);fields[k.value]=val
    return {'op':'record','type':map_type(elem),'fields':fields}
   if isinstance(n,ast.Subscript):
    base=expr(n.value)
    if is_map(type_expr(base,env,sigs,p)):return prim('get',[base,expr(n.slice)])
    req(isinstance(n.slice,ast.Constant)and type(n.slice.value)is int and n.slice.value>=0,'E_UNSUPPORTED','Python negative/dynamic indexing differs; use explicit checked bind_get or for item in typed_list',p)
    return prim('get',[base,expr(n.slice)])
   if isinstance(n,ast.Name):req(n.id in declared,'E_REF','unknown or unbound local '+n.id,p);return ref(locmap[n.id]['id'])
   if isinstance(n,ast.UnaryOp):
    if isinstance(n.op,ast.Not):return prim('not',[expr(n.operand)])
    if isinstance(n.op,ast.USub):
     if isinstance(n.operand,ast.Constant) and type(n.operand.value)==int:
      v=-n.operand.value;req(I64_MIN<=v<=I64_MAX,'E_TYPE','i64 literal out of range',p);return const(v)
     return prim('sub',[const(0),expr(n.operand)])
    raise BridgeError('E_UNSUPPORTED','unsupported unary operation',p)
   if isinstance(n,ast.BinOp):
    if isinstance(n.op,(ast.Div,ast.FloorDiv,ast.Mod)):raise BridgeError('E_UNSUPPORTED','Python /, // and % have float/floor/remainder semantics; use explicit bind_div/bind_mod adapter',p)
    req(type(n.op) in OPS,'E_UNSUPPORTED','unsupported binary operator',p)
    left=expr(n.left);lt=type_expr(left,env,sigs,p)
    if isinstance(n.op,ast.Add)and is_list(lt):
     req(isinstance(n.right,ast.List)and len(n.right.elts)==1 and not isinstance(n.right.elts[0],ast.Starred),'E_UNSUPPORTED','list functional update supports xs + [item]; general concat/mutation not implemented',p)
     return prim('append',[left,expr(n.right.elts[0])])
    return prim(OPS[type(n.op)],[left,expr(n.right)])
   if isinstance(n,ast.Compare):
    if len(n.ops)==1 and isinstance(n.ops[0],(ast.In,ast.NotIn)):
     target=n.comparators[0]
     req(isinstance(target,ast.Name) and target.id in declared and is_map(declared[target.id]),'E_UNSUPPORTED','membership only on a typed local dict (no reordered effectful RHS)',p)
     h=prim('has',[expr(target),expr(n.left)])
     return prim('not',[h]) if isinstance(n.ops[0],ast.NotIn) else h
    req(len(n.ops)==1 and type(n.ops[0]) in OPS,'E_UNSUPPORTED','comparison chain/identity/membership not mapped',p);return prim(OPS[type(n.ops[0])],[expr(n.left),expr(n.comparators[0])])
   if isinstance(n,ast.BoolOp):
    req(isinstance(n.op,(ast.And,ast.Or)),'E_UNSUPPORTED','boolean op',p);op='and' if isinstance(n.op,ast.And) else 'or';a=expr(n.values[0])
    for v in n.values[1:]:a=prim(op,[a,expr(v)])
    return a
   if isinstance(n,ast.Call):
    req(isinstance(n.func,ast.Name),'E_UNSUPPORTED','no attribute/dynamic calls',p);target=n.func.id;req(target not in locals_in_ast,'E_UNSUPPORTED','local shadowed/indirect call',p)
    req(not any(isinstance(v,ast.Starred) for v in n.args) and all(x.arg is not None for x in n.keywords),'E_UNSUPPORTED','no dynamic argument unpacking',p)
    a=[expr(v) for v in n.args]
    if target=='len':req(len(a)==1 and not n.keywords,'E_PORT','len expects one typed list',p);return prim('len',a)
    if target in HELPERS:
     req(target in imports and not n.keywords,'E_UNSUPPORTED','checked helper requires exact imported positional form',p);return prim(HELPERS[target],a)
    req(target in fm,'E_REF','unknown/ungranted function '+target,p);ps=fm[target]['ports'];by_name={x['name']:x['id'] for x in ps};req(len(a)<=len(ps),'E_PORT','too many arguments',p);edges=[(x['id'],v) for x,v in zip(ps,a)]
    seen={k for k,_ in edges}
    for x in n.keywords:
     req(x.arg in by_name and by_name[x.arg] not in seen,'E_PORT','unknown or duplicate keyword port '+x.arg,p);port=by_name[x.arg];edges.append((port,expr(x.value)));seen.add(port)
    req(len(seen)==len(ps),'E_PORT','missing required port',p);return call(fm[target]['id'],edges)
   raise BridgeError('E_UNSUPPORTED','unsupported Python expression '+type(n).__name__,p)
  def infer(v,n):return type_expr(v,env,sigs,loc(n))
  def local(name,t,p):
   req(name not in RESERVED,'E_REF','reserved local',p)
   if name in declared:t=merge_type(declared[name],t,p)
   l=locmap.get(name,{'id':name,'type':t})
   t=merge_type(l['type'],t,p)
   req(name in declared or l['id'] not in env,'E_MAP','local stable identity collision',p)
   l={'id':l['id'],'type':t};locmap[name]=l;declared[name]=t;env[l['id']]=t
   return l['id']
  for_seq=0
  def new_temp(part,t,p):
   nonlocal for_seq
   while True:
    name='_bind_for_'+part+'_'+str(for_seq);for_seq+=1
    if name not in locals_in_ast and name not in fm and name not in RESERVED:break
   return local(name,t,p)
  def block(xs,top=False):
   out=[]
   for j,s in enumerate(xs):
    p=loc(s)
    if isinstance(s,ast.Pass):continue
    if top and j==0 and isinstance(s,ast.Expr) and isinstance(s.value,ast.Constant) and isinstance(s.value.value,str):notes.append({'kind':'definition_docstring','anchor':{'kind':'definition','def_id':f['id']},'line':s.lineno,'text':s.value.value});continue
    if isinstance(s,(ast.Assign,ast.AnnAssign)):
     if isinstance(s,ast.Assign):req(len(s.targets)==1 and isinstance(s.targets[0],ast.Name) and s.type_comment is None,'E_UNSUPPORTED','simple name assignment only',p);name=s.targets[0].id;ann=None;value=s.value
     else:req(isinstance(s.target,ast.Name) and s.simple and s.value is not None,'E_UNSUPPORTED','annotated scalar initializer required',p);name=s.target.id;ann=annotation(s.annotation,imports);value=s.value
     v=expr(value);t=infer(v,s);t=t if ann is None else merge_type(t,ann,p)
     out.append({'op':'bind','target':local(name,t,p),'value':v})
    elif isinstance(s,ast.AugAssign):
     req(isinstance(s.target,ast.Name)and s.target.id in declared and declared[s.target.id]=='i64'and type(s.op) in (ast.Add,ast.Sub,ast.Mult),'E_UNSUPPORTED','only already-bound scalar i64 +=, -=, *=; no in-place list/attribute/index mutation',p)
     name=s.target.id;v=prim(OPS[type(s.op)],[ref(locmap[name]['id']),expr(s.value)]);t=infer(v,s);out.append({'op':'bind','target':local(name,t,p),'value':v})
    elif isinstance(s,ast.Expr)and isinstance(s.value,ast.Call)and isinstance(s.value.func,ast.Attribute)and s.value.func.attr=='append':
     fncall=s.value;req(isinstance(fncall.func.value,ast.Name)and fncall.func.value.id in builders,'E_EFFECT','append needs verified unique local list owner',p)
     name=fncall.func.value.id;req(name in declared,'E_REF','builder initializer has not executed',p)
     v=prim('append',[ref(locmap[name]['id']),expr(fncall.args[0])]);t=infer(v,s);out.append({'op':'bind','target':local(name,t,p),'value':v})
    elif isinstance(s,ast.Return):req(s.value is not None,'E_TYPE','scalar return required',p);v=expr(s.value);accepts(infer(v,s),f['returns'],p);out.append({'op':'end','value':v})
    elif isinstance(s,ast.For):
     enumerated=isinstance(s.iter,ast.Call)and isinstance(s.iter.func,ast.Name)and s.iter.func.id=='enumerate'
     req(s.type_comment is None,'E_UNSUPPORTED','explicit typed iteration only',p)
     if isinstance(s.iter,ast.Call) and isinstance(s.iter.func,ast.Name) and s.iter.func.id=='range':
      # Range argument expressions evaluate exactly once in source order.
      # Hidden cursor is independent of rebinding the visible loop variable.
      a=s.iter.args
      req('range' not in locals_in_ast and not s.iter.keywords and len(a) in (1,2,3) and not any(isinstance(x,ast.Starred) for x in a),'E_UNSUPPORTED','range requires unshadowed 1-3 positional arguments',p)
      req(isinstance(s.target,ast.Name),'E_UNSUPPORTED','range requires a plain named target',p)
      step=1
      if len(a)==3:
       k=a[2]
       if isinstance(k,ast.UnaryOp) and isinstance(k.op,ast.USub) and isinstance(k.operand,ast.Constant) and type(k.operand.value)==int:step=-k.operand.value
       elif isinstance(k,ast.Constant) and type(k.value)==int:step=k.value
       else:raise BridgeError('E_UNSUPPORTED','range step must be literal +1 or -1',p)
       req(step in (1,-1),'E_UNSUPPORTED','range step must be literal +1 or -1',p)
      start=expr(a[0]) if len(a)>1 else const(0)
      stop=expr(a[1]) if len(a)>1 else expr(a[0])
      req(infer(start,s)=='i64' and infer(stop,s)=='i64','E_TYPE','range bounds must be i64',p)
      cursor=new_temp('range_cursor','i64',p);limit=new_temp('range_limit','i64',p);visible=local(s.target.id,'i64',p)
      out.extend([{'op':'bind','target':cursor,'value':start},{'op':'bind','target':limit,'value':stop}])
      # Strict comparison ensures cursor +/- 1 cannot overflow within i64.
      # Break/continue remain rejected, so Python for-else matches keep-else.
      body=[{'op':'bind','target':visible,'value':ref(cursor)},*block(s.body),{'op':'bind','target':cursor,'value':prim('add',[ref(cursor),const(step)])}]
      loop={'op':'activate','mode':'keep','cond':prim('lt' if step==1 else 'gt',[ref(cursor),ref(limit)]),'body':body}
      if s.orelse:loop['else']=block(s.orelse)
      out.append(loop);continue
     if enumerated:
      req('enumerate'not in locals_in_ast and len(s.iter.args)==1 and not s.iter.keywords and not isinstance(s.iter.args[0],ast.Starred),'E_UNSUPPORTED','only unshadowed enumerate(typed_list) with default zero start',p)
      req(isinstance(s.target,ast.Tuple)and len(s.target.elts)==2 and all(isinstance(x,ast.Name)for x in s.target.elts)and s.target.elts[0].id!=s.target.elts[1].id,'E_UNSUPPORTED','enumerate needs two distinct ordinary target names',p)
      iterable=s.iter.args[0];item_name=s.target.elts[1].id
     else:
      req(isinstance(s.target,ast.Name),'E_UNSUPPORTED','only named list iteration or explicit enumerate pair',p);iterable=s.iter;item_name=s.target.id
     value=expr(iterable);t=infer(value,s);req(is_list(t)and t['list'] in TYPES,'E_TYPE','for-each requires typed immutable list',p)
     # Evaluate iterable once before rebinding the loop target. Neither this
     # projection nor user subset permits mutation of the captured collection.
     seq=new_temp('seq',t,p);index=new_temp('index','i64',p);item=local(item_name,t['list'],p)
     out.extend([{'op':'bind','target':seq,'value':value},{'op':'bind','target':index,'value':const(0)}])
     prefix=[]
     if enumerated:
      # Python may rebind the visible index within the loop. It is distinct
      # from the hidden traversal counter and reset before each iteration.
      visible=local(s.target.elts[0].id,'i64',p);prefix=[{'op':'bind','target':visible,'value':ref(index)}]
     body=[*prefix,{'op':'bind','target':item,'value':prim('get',[ref(seq),ref(index)])},*block(s.body),
           {'op':'bind','target':index,'value':prim('add',[ref(index),const(1)])}]
     loop={'op':'activate','mode':'keep','cond':prim('lt',[ref(index),prim('len',[ref(seq)])]),'body':body}
     if s.orelse:loop['else']=block(s.orelse)
     out.append(loop)
    elif isinstance(s,(ast.If,ast.While)):
     v=expr(s.test);req(infer(v,s)=='bool','E_TYPE','condition must be explicit bool',p);q={'op':'activate','mode':'once' if isinstance(s,ast.If) else 'keep','cond':v,'body':block(s.body)}
     if s.orelse:q['else']=block(s.orelse)
     out.append(q)
    else:raise BridgeError('E_UNSUPPORTED','unsupported Python statement '+type(s).__name__,p)
   return out
  g['defs'][f['id']]={'params':sigs[f['id']][0],'returns':f['returns'],'body':block(fn.body,True),**f.get('optional',{})}
  for name,e in builders.items():
   notes.append({'kind':'derived_local_list_builder','anchor':{'kind':'definition','def_id':f['id']},'local_name':name,'local_id':locmap[name]['id'],**e})
 if mapping:
  for a in mapping.get('annotations',[]):
   try:
    v=g
    for q in a['path']:v=v[q]
   except (KeyError,IndexError,TypeError):continue
   if isinstance(v,dict) and v.get('op')=='end' and a.get('op')=='end':v.update({k:a[k] for k in ('reason','target') if k in a})
 collect(g);validate_graph(g)
 return g,{'schema':'bind-python-map-notes-v5','notes':notes,'stable_notes':(mapping or {}).get('notes',[]),
           'parameter_order':{f['id']:[x['id']for x in f['ports']]for f in fm.values()}}

