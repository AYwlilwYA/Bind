"""Cold text drafting into one ordinary canonical Bind project.
AST reader only, no evaluation; actual original checker, library formation and Gate.
"""
from pathlib import Path
import ast,copy,hashlib,json,keyword,os,re,shlex,stat,sys,tempfile
import text_projection as text
SCHEMA='bind-cold-text-project-review-v1'
LIMIT=1024*1024
def need(b,c,m):text.need(b,c,m)
def raw(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def capture(path):
 p=Path(path).absolute();need(p.resolve()==p,'E_INPUT','exact local regular file; no symlink')
 fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK|os.O_NOFOLLOW)
 with os.fdopen(fd,'rb')as f:
  a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and 0<a.st_size<=LIMIT,'E_INPUT','bounded nonempty local draft file')
  b=f.read(LIMIT+1);z=os.fstat(f.fileno())
 ident=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
 need(len(b)==a.st_size and ident(a)==ident(z)==ident(p.lstat()),'E_STALE','draft changed during input capture')
 return p,b
def capture_ident(path):
 p,b=capture(path);z=p.lstat()
 # Bind the read to the same immutable raw file identity, not only its content.
 q,c=capture(p);w=q.lstat();need(b==c and (z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)==(w.st_dev,w.st_ino,w.st_size,w.st_mtime_ns,w.st_ctime_ns),'E_STALE','draft identity changed')
 return p,b,[z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns]
def parse(raw_text):
 try:t=ast.parse(raw_text.decode('utf-8'))
 except (SyntaxError,UnicodeError,ValueError,RecursionError)as e:raise text.TextRefusal('E_TEXT','invalid Bind draft syntax: '+str(e))from e
 need(sum(1 for _ in ast.walk(t))<=20000,'E_RESOURCE','draft AST bound');return t
def word(n):
 need(type(n)is str and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,63}',n)and not n.startswith('__')and n not in text.RESERVED and not keyword.iskeyword(n),'E_TEXT','fresh unambiguous identifier required: '+str(n));return n
def concrete_signature_type(t,depth=0):
 # Only exact recursively closed types used by original ordinary checker.
 # The shorthand never guesses, erases or broadens a declared foreign type.
 need(depth<=32,'E_RESOURCE','locked signature type nesting bound')
 if type(t)is str:
  need(t in ('i64','bool','text','unit'),'E_SCOPE','locked type shorthand requires concrete ordinary scalar, not Any or symbolic type')
  return t
 need(type(t)is dict and len(t)==1,'E_SCOPE','locked type shorthand requires a closed ordinary descriptor')
 k,v=next(iter(t.items()))
 if k in ('list','map'):return {k:concrete_signature_type(v,depth+1)}
 if k in ('record','sum'):
  need(type(v)is dict and 0<len(v)<=128 and all(type(n)is str and 0<len(n)<=128 for n in v),'E_SCOPE','bounded closed record/sum type descriptor')
  return {k:{n:concrete_signature_type(x,depth+1)for n,x in v.items()}}
 raise text.TextRefusal('E_SCOPE','locked type shorthand excludes unknown, fixed-int, role, callable or open descriptors; use existing explicit Type where supported')
def typ(n,depth=0,locked_signatures=None):
 need(depth<=16,'E_RESOURCE','type nesting bound')
 if isinstance(n,ast.Name)and n.id in ('i64','bool','text','unit','any'):return n.id
 if isinstance(n,ast.Subscript)and isinstance(n.value,ast.Name)and n.value.id in ('list','map'):return {n.value.id:typ(n.slice,depth+1,locked_signatures)}
 if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='Type'and len(n.args)==1 and not n.keywords:return text.literal(n.args[0])
 # Text convenience only: resolve an already declared exact locked export.
 # Nothing symbolic or inferred survives into the canonical source.
 if isinstance(n,ast.Call)and isinstance(n.func,ast.Name):
  name=n.func.id
  if name in ('Param','Returns'):
   need(len(n.args)==(2 if name=='Param'else 1)and not n.keywords,'E_TEXT','Param(alias,port) or Returns(alias)')
   a=text.literal(n.args[0]);need(type(a)is str and locked_signatures is not None and a in locked_signatures,'E_LIBRARY_LOCK','type reference requires explicit existing locked concrete export or verified local generic adapter alias')
   d=locked_signatures[a]
   if name=='Param':
    k=text.literal(n.args[1]);need(type(k)is str and k in d['params'],'E_PORT','type reference requires exact locked parameter name');return concrete_signature_type(d['params'][k])
   return concrete_signature_type(d['returns'])
  if name=='Record':
   need(not n.args and 0<len(n.keywords)<=128,'E_TEXT','Record(field=type, ...) requires named fields')
   fields={}
   for k in n.keywords:
    need(k.arg is not None and k.arg not in fields,'E_TEXT','unique explicit named record fields');word(k.arg);fields[k.arg]=typ(k.value,depth+1,locked_signatures)
   return {'record':fields}
 raise text.TextRefusal('E_TEXT','explicit type required: i64, bool, text, unit, list[T], map[T], existing Type(descriptor), exact locked Param/Returns, or Record(field=type)')
def signature(n,locked_signatures=None):
 a=n.args;need(not n.decorator_list and n.type_comment is None and not getattr(n,'type_params',[]) and not a.posonlyargs and not a.kwonlyargs and not a.vararg and not a.kwarg and not a.defaults and not a.kw_defaults and n.returns is not None,'E_TEXT','ordinary typed function only; no decorators/defaults/variadics')
 params={}
 for p in a.args:
  k=word(p.arg);need(k not in params and p.annotation is not None and p.type_comment is None,'E_TEXT','unique explicitly typed parameter');params[k]=typ(p.annotation,locked_signatures=locked_signatures)
 return params,typ(n.returns,locked_signatures=locked_signatures)
# Fresh draft syntax additions: ordinary graph definitions, never native opcodes.
# Deterministic private-to-app helper DefIDs. A colliding authored name is an
# explicit refusal, not a hidden rename. No helper is created if unused.
SUGAR_HELPER_NAMES={
 'floor_div':'BindSugarFloorDivI64','floor_mod':'BindSugarFloorModI64',
 'min':'BindSugarMinI64','max':'BindSugarMaxI64',
 'i64':'BindSugarIdentityI64','bool':'BindSugarIdentityBool',
 'text':'BindSugarIdentityText','unit':'BindSugarIdentityUnit'}
def sugar_helpers(keys):
 def ref(k):return {'op':'ref','id':k}
 def num(v):return {'op':'const','value':v}
 def prim(n,*a):return {'op':'prim','name':n,'args':list(a)}
 def end(v):return {'op':'end','value':v}
 def bind(k,v):return {'op':'bind','target':k,'value':v}
 def branch(c,*b):return {'op':'activate','mode':'once','cond':c,'body':list(b)}
 a,b=ref('a'),ref('b');r,q=ref('r'),ref('q')
 # Existing div/mod truncate toward zero. Adjust only when a nonzero
 # remainder and opposing signs require floor, avoiding duplicate evaluation.
 diff=prim('and',prim('ne',r,num(0)),prim('ne',prim('lt',a,num(0)),prim('lt',b,num(0))))
 bodies={
  'floor_div':[bind('q',prim('div',a,b)),bind('r',prim('mod',a,b)),
               branch(diff,end(prim('sub',q,num(1)))),end(q)],
  'floor_mod':[bind('r',prim('mod',a,b)),branch(diff,end(prim('add',r,b))),end(r)],
  'min':[branch(prim('lt',a,b),end(a)),end(b)],
  'max':[branch(prim('gt',a,b),end(a)),end(b)]}
 out={}
 for key in sorted(keys):
  if key in bodies:params={'a':'i64','b':'i64'};returns='i64';body=bodies[key]
  else:params={'value':key};returns=key;body=[end(ref('value'))]
  out[SUGAR_HELPER_NAMES[key]]={'params':params,'returns':returns,'body':body}
 return out

def explicit_closed_signature(d,binding):
 need(type(binding)is dict and type(d.get('type_params'))is list and len(d['type_params'])>0 and len(d['type_params'])<=16 and all(type(t)is str and 0<len(t)<=128 for t in d['type_params']) and len(d['type_params'])==len(set(d['type_params'])) and set(binding)==set(d['type_params']),'E_TYPE','explicit type arguments must name every exact locked generic parameter')
 need(type(d.get('params'))is dict and 'returns'in d and len(d['params'])<=128,'E_SCOPE','bounded exact generic signature')
 need(len(canon(binding))<=65536 and len(canon({'params':d['params'],'returns':d['returns']}))<=65536,'E_RESOURCE','bounded generic input and signature before expansion')
 values={k:concrete_signature_type(v)for k,v in binding.items()}
 cost={k:len(canon(v))for k,v in values.items()};remaining=65536;seen_input=set()
 def charge(n):
  nonlocal remaining
  need(type(n)is int and 0<=n<=remaining,'E_RESOURCE','explicit generic signature expansion bound')
  remaining-=n
 def subst(t,depth=0):
  need(depth<=32,'E_RESOURCE','bounded generic signature substitution')
  if type(t)is str:
   if t in values:seen_input.add(t);charge(cost[t]);return copy.deepcopy(values[t])
   charge(len(canon(t)));return concrete_signature_type(t)
  need(type(t)is dict and len(t)==1,'E_SCOPE','closed generic signature subset')
  k,v=next(iter(t.items()));charge(len(canon(k))+8)
  if k in ('list','map'):return {k:subst(v,depth+1)}
  if k in ('record','sum'):
   need(type(v)is dict and 0<len(v)<=128 and all(type(name)is str and 0<len(name)<=128 for name in v),'E_SCOPE','bounded closed generic record/sum subset')
   charge(sum(len(canon(name))+4 for name in v))
   return {k:{name:subst(t,depth+1)for name,t in v.items()}}
  raise text.TextRefusal('E_SCOPE','unsupported explicit generic signature constructor')
 closed_params={k:concrete_signature_type(subst(v))for k,v in d['params'].items()}
 need(seen_input==set(values),'E_SCOPE','explicit generic use requires all declared type parameters in inputs; return-only type inference is unsupported')
 sig={'params':closed_params,'returns':concrete_signature_type(subst(d['returns']))}
 need(len(canon(sig))<=65536,'E_RESOURCE','bounded explicit concrete generic signature')
 return sig

def source_draft(content,package,version,entry,library_lock=None,library_dir=None,*,access_sugar=False,allow_operator_helpers=True):
 import library_lock as lib
 lib.coord(package,version);word(entry);tree=parse(content);local={};uses={};typed_uses={};generic_wrappers={}
 for n in tree.body:
  if isinstance(n,ast.FunctionDef):
   k=word(n.name);need(k not in local and k not in uses,'E_TEXT','duplicate draft definition');local[k]=n
  elif isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Name)and n.value.func.id=='use':
   x=n.value;need(len(x.args)in (2,3)and not x.keywords,'E_TEXT','use("Package@Version::function", "local_alias", optional_explicit_type_arguments)')
   target,alias=map(text.literal,x.args[:2]);word(alias);need(type(target)is str and target.count('::')==1 and target.split('::')[0].count('@')==1,'E_TEXT','exact locked exported definition coordinate');need(alias not in local and alias not in uses,'E_TEXT','duplicate local alias');uses[alias]=target
   if len(x.args)==3:
    need(allow_operator_helpers,'E_SCOPE','explicit generic uses add local helper definition; single-file draft only')
    typed_uses[alias]=text.literal(x.args[2])
  else:raise text.TextRefusal('E_TEXT','only ordinary def and explicit use declarations; no imports or executable top-level code')
 need(0<len(local)<=128 and entry in local and not set(local)&set(uses),'E_SCOPE','bounded ordinary functions and explicit defined root')
 ext={};locked={}
 if library_lock is not None:
  need(library_dir is not None,'E_LIBRARY_LOCK','explicit local locked library directory')
  # Existing exact resolver, no package provided paths/grants or unpinned bytes.
  bundle,_=lib.assemble({'id':package,'version':version,'exports':[],'defs':{}},entry,library_lock,library_dir)
  for q in bundle['packages'][1:]:
   prefix=q['id']+'@'+q['version']+'::';defs={}
   for owner in [q,*q.get('modules',{}).values()]:
    for name,d in owner.get('defs',{}).items():
     need(name not in defs,'E_LIBRARY_LOCK','ambiguous exact exported definition');defs[name]=d
   for n in q.get('exports',[]):
    if n in defs:locked[prefix+n]=defs[n]
 for alias,t in uses.items():
  need(t in locked,'E_LIBRARY_LOCK','use requires already exact locked exported function: '+t);d=locked[t]
  need(type(d.get('params'))is dict and 'returns'in d and 'exits'not in d,'E_SCOPE','ordinary single-return library call')
  for k in d['params']:word(k)
  if d.get('type_params'):
   need(alias in typed_uses,'E_SCOPE','generic library use requires explicit closed type arguments')
   sig=explicit_closed_signature(d,typed_uses[alias])
   coord,member=t.split('::',1);p,v=coord.split('@')
   generic_wrappers[alias]={**sig,'body':[{'op':'end','value':{'op':'call','target':{'package':p,'version':v,'def':member},'args':[{'port':k,'value':{'op':'ref','id':k}}for k in sig['params']]}}]}
   ext[alias]={**sig,'body':[]}
  else:
   need(alias not in typed_uses,'E_TYPE','explicit type arguments require a generic export')
   ext[alias]={'params':d['params'],'returns':d['returns'],'body':[]}
 # Fresh match syntax reuses the existing structural Exit(tag, binder) spelling.
 # Only its closed two-position pattern is admitted; the original checker
 # owns subject typing, exhaustive case coverage, and lexical payload scope.
 draft_lines=re.split(rb'\r\n|\r|\n',content)
 def spelling(node,expected):
  return node.lineno==node.end_lineno and draft_lines[node.lineno-1][node.col_offset:node.end_col_offset]==expected.encode('ascii')
 def match_arm(arm):
  pat=arm.pattern
  need(arm.guard is None and isinstance(pat,ast.MatchClass) and isinstance(pat.cls,ast.Name) and pat.cls.id=='Exit' and spelling(pat.cls,'Exit') and len(pat.patterns)==2 and not pat.kwd_attrs and not pat.kwd_patterns,'E_TEXT','match requires case Exit("Tag", fresh_name_or_underscore) without guard')
  tag,binder=pat.patterns
  need(isinstance(tag,ast.MatchValue) and isinstance(tag.value,ast.Constant) and type(tag.value.value)is str and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,63}',tag.value.value),'E_TEXT','explicit bounded ASCII match tag')
  need(isinstance(binder,ast.MatchAs) and binder.pattern is None,'E_TEXT','match payload must be fresh name or underscore')
  if binder.name is None:
   need(spelling(binder,'_'),'E_TEXT','explicit ignored payload')
  else:
   word(binder.name);need(spelling(binder,binder.name),'E_TEXT','match binder must use exact ASCII spelling')
  return tag.value.value,binder.name
 def match_arms(n):
  need(1<=len(n.cases)<=128,'E_RESOURCE','bounded explicit match cases')
  arms=[match_arm(a) for a in n.cases];need(len({tag for tag,_ in arms})==len(arms),'E_TEXT','duplicate explicit match tag')
  return arms
 params={};rets={};symbols={};annotations={};sugar_keys=set()
 for k,n in local.items():
  params[k],rets[k]=signature(n,ext);bindings=set();payloads=set();decl={}
  def target(x):
   if isinstance(x,ast.Assign):
    need(len(x.targets)==1 and isinstance(x.targets[0],ast.Name),'E_TEXT','single named local assignment only');return x.targets[0]
   if isinstance(x,(ast.AnnAssign,ast.AugAssign)):
    need(isinstance(x.target,ast.Name),'E_TEXT','single named local assignment only');return x.target
   return None
  # Declared scalar types are not erased: every write is checked through an
  # ordinary typed identity call. Restrict declarations to first,
  # top-level initialized local assignments; nested declarations are refused.
  earlier=set()
  for st in n.body:
   if isinstance(st,ast.AnnAssign):
    t=target(st);v=word(t.id)
    need(st.simple==1 and st.value is not None and v not in earlier and v not in decl and v not in params[k],'E_TEXT','typed declaration must be first initialized top-level local binding')
    need(isinstance(st.annotation,ast.Name) and st.annotation.id in ('i64','bool','text','unit') and spelling(st.annotation,st.annotation.id),'E_SCOPE','typed local declaration currently admits explicit i64, bool, text or unit')
    decl[v]=st.annotation.id;sugar_keys.add(st.annotation.id)
   for x in ast.walk(st):
    t=target(x)
    if t is not None:earlier.add(t.id)
  for x in ast.walk(n):
   t=target(x)
   if t is not None:
    v=word(t.id);need(v not in params[k],'E_SCOPE','fresh draft formal reassignment is not in ordinary graph authoring scope');bindings.add(v)
    if isinstance(x,ast.AnnAssign):need(any(x is st for st in n.body) and v in decl,'E_SCOPE','nested or uninitialized typed declaration not admitted')
    if isinstance(x,ast.AugAssign):
     need(type(x.op) in (ast.Add,ast.Sub,ast.Mult,ast.Div,ast.FloorDiv,ast.Mod),'E_TEXT','supported local augmented assignment: += -= *= /= //= %=')
   elif isinstance(x,ast.Match):
    for _,binder in match_arms(x):
     if binder is not None:
      need(binder not in payloads and binder not in params[k] and binder not in local and binder not in ext,'E_TEXT','fresh distinct match payload name within this definition');payloads.add(binder)
  need(not bindings&payloads,'E_TEXT','match payload name cannot also be an authored assignment target')
  symbols[k]=bindings|payloads;annotations[k]=decl
  for x in ast.walk(n):
   if isinstance(x,(ast.BinOp,ast.AugAssign)):
    if isinstance(x.op,ast.FloorDiv):sugar_keys.add('floor_div')
    if isinstance(x.op,ast.Mod):sugar_keys.add('floor_mod')
   if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id in ('min','max') and x.func.id not in local and x.func.id not in ext:
    need(x.func.id not in symbols[k] and x.func.id not in params[k],'E_TEXT','ambiguous min/max target; explicit function or unshadowed two-argument i64 helper required')
    sugar_keys.add(x.func.id)
 need(allow_operator_helpers or not sugar_keys,'E_SCOPE','multi-file fresh draft does not yet have generated helper module ownership; use single-file fresh draft or explicit ordinary graph functions')
 helpers=sugar_helpers(sugar_keys);occupied=set(local)|set(ext)|set().union(*[set(params[k])|symbols[k] for k in local])
 need(not set(helpers)&occupied and not any(isinstance(x,ast.Name) and x.id in helpers for x in ast.walk(tree)),'E_TEXT','authored name collides with deterministic fresh syntax helper DefID')
 need(len(local)+len(helpers)+len(generic_wrappers)<=128,'E_RESOURCE','bounded ordinary definitions including syntax helper graphs')
 # Existing actual expression syntax reader receives fresh declared symbols.
 # It is never asked to decode an existing body that does not exist yet.
 seeds={k:{'params':params[k],'returns':rets[k],'body':[{'op':'bind','target':n,'value':{'op':'const','value':0}}for n in sorted(symbols[k])]} for k in local};seeds.update(ext);seeds.update(helpers)
 reader=text.Projection({'schema':1,'entry':entry,'defs':seeds})
 need(all(reader.fa[k]==k for k in seeds)and all(alias==n for k in (*local,*ext) for n,alias in reader.locals[k].items()),'E_TEXT','name collides with a primitive, function or other local; choose distinct explicit identifiers')
 # Only the ordinary fresh authoring path opts in. Existing source-local
 # and old direct helper callers keep their original reader by default.
 # Attribute spellings must come from an exact ASCII NAME token, not the
 # Python AST's NFKC-normalized .attr string. Tokenize lazily: no-sugar input
 # retains the original parsing path. Offsets are AST UTF8 byte columns.
 attribute_names=None
 def authored_attribute(n):
  nonlocal attribute_names
  if attribute_names is None:
   import io,tokenize
   original=content.decode('utf-8').replace('\r\n','\n').replace('\r','\n')
   lines=original.split('\n');attribute_names={}
   try:
    for t in tokenize.generate_tokens(io.StringIO(original).readline):
     if t.type==tokenize.NAME:
      r,c=t.end
      attribute_names[(r,len(lines[r-1][:c].encode('utf-8')))]=t.string
   except (tokenize.TokenError,IndentationError,UnicodeError,IndexError)as e:raise text.TextRefusal('E_TEXT','cannot identify exact authored attribute token')from e
  name=attribute_names.get((n.end_lineno,n.end_col_offset))
  need(type(name)is str and name==n.attr and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,127}',name)is not None,'E_TEXT','literal field access requires an exact ASCII authored identifier')
  return name
 class Positional(ast.NodeTransformer):
  def helper_call(self,n,key,args):
   name=SUGAR_HELPER_NAMES[key]
   need(name in helpers and len(args)==2 and not any(isinstance(x,ast.Starred)for x in args),'E_TEXT','exact two positional i64 helper operands required')
   return ast.copy_location(ast.Call(func=ast.Name(id=name,ctx=ast.Load()),args=[],keywords=[ast.keyword(arg=reader.locals[name][k],value=x)for k,x in zip(('a','b'),args)]),n)
  def visit_BinOp(self,n):
   n=self.generic_visit(n)
   if isinstance(n.op,ast.Div):
    return ast.copy_location(ast.Call(func=ast.Name(id='div',ctx=ast.Load()),args=[n.left,n.right],keywords=[]),n)
   if isinstance(n.op,ast.FloorDiv):return self.helper_call(n,'floor_div',[n.left,n.right])
   if isinstance(n.op,ast.Mod):return self.helper_call(n,'floor_mod',[n.left,n.right])
   return n
  def visit_Attribute(self,n):
   if not access_sugar:return self.generic_visit(n)
   need(isinstance(n.ctx,ast.Load),'E_TEXT','only fresh value field access; assignment/deletion not admitted')
   key=authored_attribute(n)
   value=self.visit(n.value)
   return ast.copy_location(ast.Call(func=ast.Name(id='get',ctx=ast.Load()),args=[value,ast.Constant(value=key)],keywords=[]),n)
  def visit_Subscript(self,n):
   if not access_sugar:return self.generic_visit(n)
   need(isinstance(n.ctx,ast.Load)and not isinstance(n.slice,(ast.Slice,ast.Tuple,ast.Starred)),'E_TEXT','only one explicit fresh value index; slices, multidimensional indexing and assignment not admitted')
   value=self.visit(n.value);index=self.visit(n.slice)
   return ast.copy_location(ast.Call(func=ast.Name(id='get',ctx=ast.Load()),args=[value,index],keywords=[]),n)

  def visit_Call(self,n):
   n=self.generic_visit(n)
   if isinstance(n.func,ast.Name)and n.func.id in ('min','max') and n.func.id not in local and n.func.id not in ext:
    need(not n.keywords,'E_TEXT','min/max require exactly two positional i64 operands')
    return self.helper_call(n,n.func.id,n.args)
   if isinstance(n.func,ast.Name)and n.func.id in local and n.args:
    keys=list(params[n.func.id]);need(not n.keywords and len(n.args)==len(keys) and not any(isinstance(x,ast.Starred)for x in n.args),'E_PORT','fresh positional local call must match exact declaration arity; use named arguments otherwise')
    n.keywords=[ast.keyword(arg=k,value=v)for k,v in zip(keys,n.args)];n.args=[]
   return n
 def expr(k,n):
  need(not any(isinstance(x,ast.IfExp)for x in ast.walk(n)),'E_SCOPE','conditional expression must be the whole return or local assignment value; use explicit if/else for nested expression')
  z=reader.expression(k,Positional().visit(copy.deepcopy(n)))
  def qualify(x):
   if isinstance(x,list):return [qualify(q)for q in x]
   if not isinstance(x,dict) or x.get('op')in ('const','const_int'):return x
   r={a:qualify(v)for a,v in x.items()}
   if x.get('op')=='call'and x['target']in uses and x['target']not in generic_wrappers:
    coord,member=uses[x['target']].split('::',1);p,v=coord.split('@');r['target']={'package':p,'version':v,'def':member}
   return r
  return qualify(z)
 def value_statement(k,n,target=None,depth=0):
  need(depth<=48,'E_RESOURCE','conditional expression branch depth')
  # Statement-level conditional expressions remain lazy: evaluate only the
  # chosen branch under an ordinary activate once. Never use eager select.
  # Nested ternary inside arithmetic/call/condition remains unsupported.
  if isinstance(n,ast.IfExp):
   return {'op':'activate','mode':'once','cond':expr(k,n.test),'body':[value_statement(k,n.body,target,depth+1)],'else':[value_statement(k,n.orelse,target,depth+1)]}
  v=expr(k,n)
  if target is None:return {'op':'end','value':v}
  if target in annotations[k]:
   v={'op':'call','target':SUGAR_HELPER_NAMES[annotations[k][target]],'args':[{'port':'value','value':v}]}
  return {'op':'bind','target':target,'value':v}
 def block(k,items,depth=0,inloop=False):
  need(depth<=48,'E_RESOURCE','block depth');out=[]
  for n in items:
   if isinstance(n,(ast.Assign,ast.AnnAssign)):out.append(value_statement(k,n.value,n.targets[0].id if isinstance(n,ast.Assign)else n.target.id,depth))
   elif isinstance(n,ast.AugAssign):
    v=ast.copy_location(ast.BinOp(left=ast.Name(id=n.target.id,ctx=ast.Load()),op=n.op,right=n.value),n)
    out.append(value_statement(k,v,n.target.id,depth))
   elif isinstance(n,ast.Return):need(n.value is not None,'E_TEXT','explicit returned value; use None for unit');out.append(value_statement(k,n.value,depth=depth))
   elif isinstance(n,(ast.If,ast.While)):
    mode='once'if isinstance(n,ast.If)else'keep';need(mode=='once'or not n.orelse,'E_SCOPE','while-else not in initial authoring subset')
    s={'op':'activate','mode':mode,'cond':expr(k,n.test),'body':block(k,n.body,depth+1,inloop or mode=='keep')}
    if n.orelse:s['else']=block(k,n.orelse,depth+1,inloop)
    out.append(s)
   elif isinstance(n,ast.Match):
    cases={}
    for (tag,binder),arm in zip(match_arms(n),n.cases):
     row={'body':block(k,arm.body,depth+1,inloop)}
     if binder is not None:row['bind']=binder
     cases[tag]=row
    out.append({'op':'match','value':expr(k,n.subject),'cases':cases})
   elif isinstance(n,(ast.Break,ast.Continue)):
    need(inloop,'E_SCOPE','loop transfer requires an actual enclosing loop');out.append({'op':'break'if isinstance(n,ast.Break)else'continue'})
   elif isinstance(n,ast.Pass):need(len(items)==1,'E_TEXT','pass denotes empty block only')
   else:raise text.TextRefusal('E_TEXT','unsupported fresh statement '+type(n).__name__+'; graph or existing conversion route for advanced constructs')
  return out
 defs={k:{'params':params[k],'returns':rets[k],'body':block(k,n.body)}for k,n in local.items()};defs.update(helpers);defs.update(generic_wrappers)
 app={'id':package,'version':version,'exports':[entry],'modules':{'main':{'defs':defs}}}
 return app,params[entry],{k:list(v['params'])for k,v in defs.items()}
def rules_draft(content,root,params):
 t=parse(content);cases=[];seen=set()
 for n in t.body:
  need(isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Name)and n.value.func.id=='case','E_POLICY','independent rules file only case("name", expected=..., argument=...)')
  x=n.value;need(len(x.args)==1,'E_POLICY','case name positional only');i=text.literal(x.args[0]);need(type(i)is str and re.fullmatch('[A-Za-z0-9_.-]{1,64}',i)and i not in seen,'E_POLICY','unique stable case name');seen.add(i);kw={}
  for q in x.keywords:
   need(q.arg is not None and q.arg not in kw,'E_POLICY','unique explicit independent case fields');kw[q.arg]=text.literal(q.value)
  need('expected'in kw and 'expected'not in params,'E_POLICY','explicit independently authored expected literal; root parameter cannot use reserved expected')
  e=kw.pop('expected');need(set(kw)==set(params),'E_POLICY','case input must name each exact root parameter')
  cases.append({'id':i,'entry':root,'args':kw,'expected':e})
 need(1<=len(cases)<=512,'E_POLICY','nonempty bounded independent cases')
 return {'schema':'bind-approved-flat-workspace-v1','revision':1,'ordinary_rule_pins':None,'provenance':'Independently authored local text rules; explicit separate acceptance required','cases':cases}
def derive(paths,options,*,access_sugar=False):
 import library_lock as lib
 import standard_direct_large as d
 import standard_locked_import as locked
 sp,sraw,si=capture_ident(paths['source_text']);rp,rraw,ri=capture_ident(paths['rules_text']);inputs={'source_text':str(sp),'source_text_raw_sha256':raw(sraw),'source_text_identity':si,'rules_text':str(rp),'rules_text_raw_sha256':raw(rraw),'rules_text_identity':ri}
 lock=None;ld=None;library_bytes={}
 if 'library_lock'in paths:
  lp,lraw,li=capture_ident(paths['library_lock']);ld=Path(paths['library_dir']).absolute();need(ld.is_dir()and ld.resolve()==ld,'E_LIBRARY_LOCK','explicit exact local library directory');lock=lib.parse(lraw);lib.validate_lock(lock);inputs.update(library_lock=str(lp),library_lock_raw_sha256=raw(lraw),library_lock_identity=li,library_dir=str(ld))
  packages=[]
  for row in lock['packages']:
   name=row['id']+'@'+row['version']+'.json';_,b,ident=capture_ident(ld/name);need(lib.digest(lib.parse(b))==row['sha256'],'E_LIBRARY_LOCK','exact original locked package content differs');library_bytes[name]=b;packages.append({'file':name,'raw_sha256':raw(b),'identity':ident})
  need(sum(map(len,library_bytes.values()))<=8*LIMIT,'E_RESOURCE','cold locked draft package capture bound');inputs['library_raw_files']=packages
 app,params,orders=source_draft(sraw,options['package'],options['version'],options['entry'],lock,ld,access_sugar=access_sugar);root=options['package']+'@'+options['version']+'::'+options['entry'];rules=rules_draft(rraw,root,params)
 if lock is not None:
  src,proof=locked.formation(app,options['entry'],lock,ld,d)
 else:
  wire={'schema':d.SCHEMA,'entry':{'package':options['package'],'version':options['version'],'def':options['entry']},'packages':[app],'types':{},'role_scope':[]}
  _,ds=d.up.views(wire);pr=d.tp.initial(d.bn.port_view(ds))
  for name,order in orders.items():
   f=options['package']+'@'+options['version']+'::'+name;slots=d.slots(pr,f);pr['display'][f]=[slots[n]for n in order]
  d.tp.verify(d.bn.port_view(ds),pr);src=d.direct_from_wire(wire,pr);back,actual,_=d.wire_from_direct(src);need(canon(back)==canon(wire)and canon(actual)==canon(pr),'E_DIFF','original canonical allocator/inverse differs');proof=None
 return {'inputs':inputs,'options':options,'source':src,'app':app,'lock':lock,'library_dir':ld,'library_bytes':library_bytes,'proof':proof,'rules':rules,'entry':root,'source_sha256':raw(canon(src)),'policy_sha256':raw(canon(rules))}
def preview(d,q,entry,path):
 src=path/'source.json';src.write_bytes(canon(d['source']))
 if d['lock']is None:
  plan,rc=q.plan_pure_source(entry,src,d['source'],canon(d['source']),d['rules'],d['policy_sha256'])
  need(rc==0 and plan.get('ok')and plan.get('selection')=='ordinary','E_ADMISSION','original pure plan refused: '+str(plan.get('error','not admitted')))
  return {'checked_ir_sha256':plan['checked_ir_sha256'],'mode':'ordinary_graph_move_editor','original_plan_receipt':plan}
 ap=path/'package.json';lp=path/'lock.json';ap.write_bytes(canon(d['app']));lp.write_bytes(canon(d['lock']));libdir=path/'libraries';libdir.mkdir()
 for name,b in d['library_bytes'].items():(libdir/name).write_bytes(b)
 # Existing check accepts a canonical source draft, not --package.
 # The canonical source has already been derived by the original exact lock
 # formation. It is not an authority; init still uses --package+lock, not source.
 plan,rc=q.plan_pure_source(entry,src,d['source'],canon(d['source']),d['rules'],d['policy_sha256'])
 need(rc==0 and plan.get('ok') and plan.get('selection')=='ordinary','E_ADMISSION','original exact locked canonical source preflight refused: '+str(plan.get('error','not admitted')))
 return {'checked_ir_sha256':plan['checked_ir_sha256'],'mode':'ordinary_locked_editor','locked_provenance':d['proof'],'original_plan_receipt':plan}

def summary(d,entry,checked):
 review_text='\n'.join(c['id']+': '+', '.join(k+'='+repr(v)for k,v in sorted(c['args'].items()))+' → '+repr(c['expected'])for c in d['rules']['cases'])
 return {'schema':SCHEMA,'independent_rules_readable':review_text,'inputs':d['inputs'],'options':d['options'],'entry':d['entry'],'source_sha256':d['source_sha256'],'policy_sha256':d['policy_sha256'],'policy':d['rules'],'checked':checked,'cli_sha256':raw(Path(entry).read_bytes()),'approval_granted':False,'business_accepted':False,'workspace_created':False,'scope':'cold text draft review only; program still unaccepted; explicitly start reviewed exact independent rules'}
def review_paths(r):
 d=r['inputs'];return {k:Path(d[k])for k in ('source_text','rules_text','library_lock','library_dir')if k in d}
def recover(q,Workspace,exact_config,workspace,db,d,checked):
 if Workspace is None or exact_config is None:return None
 w=None
 try:
  c=exact_config(workspace);need(c.get('kind')=='flat' and Path(c['database']).resolve()==db.resolve(),'E_STORE','exact original workspace database')
  w=Workspace(c,write=False);p=w.head_pin();s=w.read(p);g=s['gate'];need(p['revision']==1 and p['source_sha256']==d['source_sha256'] and s['approved_spec_sha']==d['policy_sha256'] and g['spec_sha']==d['policy_sha256'] and g['status']=='tested' and g['checked']['checked_ir_sha256']==checked['checked_ir_sha256'],'E_PIN','exact accepted head and original tested independent policy required')
  return p
 except Exception:return None
 finally:
  if w is not None:w.close()
def run(a,result,q,Workspace=None,exact_config=None):
 entry=result['current_cli'];cwd=Path.cwd();root=Path(result['root']);need(raw(Path(entry).read_bytes())==result['entry_sha256'],'E_PIN','actual selected CLI changed after admission');flat=q.verified_pack_file(root,entry,'bind-flat-authority-next/src/flat_profile.py');sys.path.insert(0,str(flat.parent));need(not cwd.is_relative_to(Path(result['root'])),'E_SCOPE','project directory outside installed kit')
 if a.project_action=='plan':
  need(a.text_source is not None and a.rules_text is not None and a.review is not None,'E_INPUT','text-source, rules-text and new review output required')
  need(a.source is None and a.policy is None,'E_INPUT','do not mix existing JSON authoring flags with text draft')
  need((a.library_lock is None)==(a.library_dir is None),'E_INPUT','explicit paired local library lock and directory')
  dest=a.review.absolute()
  need(not dest.resolve().is_relative_to(root),'E_OUTPUT','review output is inside installation; choose path outside: '+str(dest))
  need(dest.parent.is_dir()and dest.parent.resolve()==dest.parent,'E_OUTPUT','review output parent missing or not exact ordinary directory: '+str(dest.parent))
  need(not os.path.lexists(dest),'E_OUTPUT','review output already exists; no overwrite: '+str(dest))
  paths={'source_text':a.text_source,'rules_text':a.rules_text}
  if a.library_lock is not None:paths.update(library_lock=a.library_lock,library_dir=a.library_dir)
  options={'package':a.text_package or 'App.Local','version':a.text_version or '1','entry':a.text_entry or 'main'}
  d=derive(paths,options,access_sugar=True)
  with tempfile.TemporaryDirectory(prefix='bind-cold-text-check-')as td:checked=preview(d,q,entry,Path(td))
  need(raw(Path(entry).read_bytes())==result['entry_sha256'],'E_STALE','selected CLI changed during plan')
  r=summary(d,entry,checked);q.save_new_json(dest,r);token=raw(capture(dest)[1]);command=' '.join(shlex.quote(x) for x in [str(entry),'project','start','--review',str(dest),'--accept-reviewed-rules','--review-sha256',token])
  return {**r,'ok':True,'review_file':str(dest),'review_sha256':token,'start_command':command,'next':'Read the COMPLETE independent policy above, then intentionally run start_command with the exact returned review token. No authority created.'},0
 need(a.review is not None and a.accept_reviewed_rules and type(a.review_sha256)is str and re.fullmatch('[0-9a-f]{64}',a.review_sha256) and a.approved_spec_sha256 is None and not a.edit_graph and not a.edit_multi_entry and a.source is None and a.policy is None,'E_INPUT','explicit reviewed-rule acceptance; no mixed flags or scope override')
 rp,rr=capture(a.review);need(raw(rr)==a.review_sha256,'E_PIN','review receipt does not match explicitly supplied token; read a new plan');r=__import__('library_lock').parse(rr)
 need(type(r)is dict and r.get('schema')==SCHEMA and r.get('approval_granted')is False and r.get('business_accepted')is False and r.get('workspace_created')is False and r.get('cli_sha256')==raw(Path(entry).read_bytes()),'E_PIN','exact reviewed draft or installed CLI changed; run plan again')
 paths=review_paths(r);d=derive(paths,r['options'],access_sugar=True)
 workspace=cwd/'workspace.json';db=cwd/'program.sqlite';pin=cwd/'pin.json';policy=cwd/'policy.json'
 for p in (workspace,db,Path(str(db)+'-wal'),Path(str(db)+'-shm'),Path(str(db)+'-journal'),pin,policy):
  need(not os.path.lexists(p),'E_OUTPUT','project output already exists; no overwrite: '+str(p))
 stage_path=Path(entry).parent/'ordinary_initial_stage.py'
 need(stage_path.is_file()and stage_path.resolve()==stage_path and raw(stage_path.read_bytes())=='29dd32575aeec559c081836cea4589bb912c0852b60b40571aeaf1e800191079','E_ENGINE','exact ordinary initial stage adapter')
 import ordinary_initial_stage as initial_stage
 need(Path(initial_stage.__file__).resolve()==stage_path,'E_ENGINE','exact dispatched ordinary stage adapter')
 with tempfile.TemporaryDirectory(prefix='bind-cold-text-start-')as td:
  path=Path(td);checked=preview(d,q,entry,path);need(canon(summary(d,entry,checked))==canon(r)and capture(rp)[1]==rr,'E_STALE','source, independent rules, exact library or review changed; plan again')
  fresh=derive(paths,r['options'],access_sugar=True);need(raw(Path(entry).read_bytes())==result['entry_sha256'],'E_STALE','selected CLI changed before init');need(fresh['inputs']==d['inputs'] and fresh['source_sha256']==d['source_sha256'] and fresh['policy_sha256']==d['policy_sha256'] and capture(rp)[1]==rr,'E_STALE','draft or exact library identity changed before original init');owned_policy=initial_stage.save_owned_policy(policy,d['rules'],canon);need(q.policy_read(policy)[1]==d['policy_sha256'],'E_PIN','exact generated canonical policy')
  args=['init','--standard','bind-0.1','--workspace',workspace,'--database',db,'--policy',policy,'--approved-spec-sha256',d['policy_sha256']]
  if d['lock']is None:args+=['--graph-move-editor','--source',path/'source.json']
  else:args+=['--package',path/'package.json','--package-entry',d['options']['entry'],'--library-lock',path/'lock.json','--library-dir',path/'libraries']
  x,rc=q.delegation(entry,*args)
 if raw(Path(entry).read_bytes())!=result['entry_sha256']:x,rc=q.fail('E_STALE','selected CLI changed during init; inspect actual head')
 if rc or not x.get('ok'):
  if initial_stage.is_rejected_clean(x):
   removed=initial_stage.remove_owned_policy(policy,owned_policy,workspace,db,pin)
   return {**x,'generated_policy_file':None if removed else str(policy),'generated_policy_removed':removed,'pin_file_written':False,'note':'Original Gate rejected before publishing a database; exact owned policy removed only if safe. Fix draft/rules, review again, then retry the same empty output.' if removed else 'Original Gate rejected; generated policy retained because exact ownership or absence of authority could not be reconfirmed. Inspect; never overwrite.'},rc or 1
  p=recover(q,Workspace,exact_config,workspace,db,d,checked)
  return {**x,'generated_policy_file':str(policy),'acceptance_state':'confirmed_accepted' if p else x.get('acceptance_state','unconfirmed'),'accepted_program':p,'pin_file_written':False,'note':'Original init failed or returned no completed result. Never retry or overwrite. If accepted, recover with project current-pin --output NEW where a verified locator exists; otherwise inspect retained original artifacts.'},rc or 1
 try:
  need(x['program']['source_sha256']==d['source_sha256']and x['gate']['spec_sha']==d['policy_sha256']and x['gate']['status']=='tested'and x['gate']['checked']['checked_ir_sha256']==checked['checked_ir_sha256'],'E_ENGINE','original init receipt differs')
  need(d['lock'] is None or canon(x.get('library_lock_provenance'))==canon(d['proof']),'E_ENGINE','original locked formation receipt differs')
  q.save_exact_pin(pin,x['program'])
 except (text.TextRefusal,OSError,ValueError,KeyError,TypeError)as e:
  p=recover(q,Workspace,exact_config,workspace,db,d,checked)
  return q.fail('E_OUTPUT','Original init may have accepted; inspect or recover exact current Pin to a NEW file, never retry/overwrite: '+str(e),acceptance_state='confirmed_accepted' if p else 'unconfirmed',accepted_program=p,accepted_workspace=str(workspace),generated_policy_file=str(policy))
 return {**x,'local_pin_file':str(pin),'local_workspace':str(workspace),'generated_policy_file':str(policy),'review_file':str(rp),'editor_scope':checked['mode'],'text_is_historical_draft':True,'note':'Original independent Gate accepted one canonical authority; use actual graph/text views for further edits, not the initial draft.'},0
