"""CPython3.12 official ast/compile/symtable, closed explicit typed value subset.
No execution of foreign source during import and no new Bind language op.
"""
from __future__ import annotations
import ast,hashlib,json,re,pathlib,symtable,sys,keyword
SDK_SHA='474758e2ca7b8927ae4b80857da00a4b860ee5e64949a99f946f7007e49c1d2b'
SDK={'i64','bind_signature','bind_add','bind_sub','bind_mul','bind_div','bind_mod','bind_get'}
SCALARS={'bool':'bool','str':'text'}
SCHEMA='bind-python-closed-result-project-v1'
ORIGIN='bind-python-keyword-result-project-origin-v1'
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def h(b):return hashlib.sha256(b).hexdigest()
class Refusal(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(ok,msg,node=None,code='E_AST_UNSUPPORTED'):
 if not ok:raise Refusal(code,msg+(' @'+str(getattr(node,'lineno','?'))+':'+str(getattr(node,'col_offset','?')) if node else ''))
def ident(n):return isinstance(n,str)and re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,47}',n)and not n.startswith('__')and not keyword.iskeyword(n)
def ident0(n):need(ident(n),'bounded Python identifier');return n
def ordered_arguments(call, formal):
 # CPython non-star call evaluation: positional values first, then keyword
 # values in AST order. Resolve names to exact declared ports independently.
 names=[p['name'] for p in formal]
 positional=[p['name'] for p in formal if not p.get('keyword_only')]
 need(len(call.args)<=len(positional) and not any(isinstance(a,ast.Starred)for a in call.args),'no expanded/extra positional arguments',call)
 out=list(zip(positional,call.args));seen={k for k,_ in out}
 for kw in call.keywords:
  need(kw.arg is not None and kw.arg in names and kw.arg not in seen,'unknown, duplicate or expanded keyword argument',kw)
  seen.add(kw.arg);out.append((kw.arg,kw.value))
 # Defaults are already evaluated immutable checked scalar constants at
 # definition time. Materialize omitted values only after explicit source
 # expressions, so no error/observable evaluation is moved.
 for p in formal:
  if p['name'] in seen:continue
  need('default'in p,'required declared argument missing: '+p['name'],call)
  out.append((p['name'],ast.Constant(value=p['default'])))
 return out
def scalar_default(n,t):
 # CPython evaluates defaults while defining the function/class. Only
 # literal, bounded immutable values with exact scalar type are admitted;
 # no lookup, call, collection/identity, implicit conversion or runtime work.
 if isinstance(n,ast.Constant) and type(n.value) in (int,bool,str):
  v=n.value
 elif isinstance(n,ast.UnaryOp)and isinstance(n.op,ast.USub)and isinstance(n.operand,ast.Constant)and type(n.operand.value)is int:
  v=-n.operand.value
 else:raise Refusal('E_AST_UNSUPPORTED','only immutable checked scalar literal defaults')
 need((t=='bool' and type(v)is bool)or(t=='i64'and type(v)is int and -(1<<63)<=v<(1<<63))or(t=='text'and type(v)is str and not any(0xD800<=ord(c)<=0xDFFF for c in v)),'exact checked scalar default type/range',n)
 return v
def ref(n):return {'op':'ref','id':n}
def const(v):return {'op':'const','value':v}
def prim(n,*a):return {'op':'prim','name':n,'args':list(a)}
def rec(fs):return {'op':'record','fields':fs}
def bind(k,v):return {'op':'bind','target':k,'value':v}
def raw_list_get(xs,i):
 # Python negative index normalization. select's candidate values are
 # nontrapping len(xs) and 0, even if evaluated eagerly. Adding len only
 # when i<0 cannot overflow checked i64. Inputs must be inert values.
 return prim('get',xs,prim('add',i,prim('select',prim('lt',i,const(0)),prim('len',xs),const(0))))
def raw_list_index(x):
 # Detect the exact normalization, not arbitrary inferred index mechanics.
 if x.get('op')!='prim' or x.get('name')!='get' or len(x.get('args',[]))!=2:return None
 xs,a=x['args']
 if a.get('op')!='prim' or a.get('name')!='add' or len(a.get('args',[]))!=2:return None
 i=a['args'][0]
 return (xs,i) if x==raw_list_get(xs,i) else None
def dict_type(t):return {'record':{'data':{'map':t},'order':{'list':'text'}}}
def dict_item(t):
 # This composite is the exact ordered-dictionary value representation,
 # not a new primitive or a replacement for the native unordered Map.
 if isinstance(t,dict)and set(t)=={'record'}:
  r=t['record'];v=r.get('data')
  if isinstance(v,dict)and set(v)=={'map'}and v['map'] in ('i64','bool')and r==dict_type(v['map'])['record']:return v['map']
 return None
def dict_empty(t):return {'op':'record','type':{'map':t},'fields':{}}
def dict_order(v):return prim('get',v,const('order'))
def dict_data(v):return prim('get',v,const('data'))
def dict_put(m,l,k,v):
 return [{'op':'activate','mode':'once','cond':prim('not',prim('has',ref(m),ref(k))),'body':[bind(l,prim('append',ref(l),ref(k)))],'else':[]},bind(m,prim('put',ref(m),ref(k),ref(v)))]
def dict_value(m,l):return rec({'data':ref(m),'order':ref(l)})
def read_set(p):
 p=pathlib.Path(p);need(p.is_file()and not p.is_symlink(),'regular source-set file',code='E_PIN');raw=p.read_bytes();need(len(raw)<=65536,'bounded manifest',code='E_RESOURCE')
 def pairs(xs):
  d={}
  for k,v in xs:
   need(k not in d,'duplicate manifest key',code='E_INPUT');d[k]=v
  return d
 try:m=json.loads(raw,object_pairs_hook=pairs)
 except Exception as e:raise Refusal('E_INPUT','exact source-set manifest JSON')from e
 need(isinstance(m,dict)and set(m)=={'schema','files','entry'}and m['schema']==SCHEMA and isinstance(m['files'],dict)and isinstance(m['entry'],str)and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*',m['entry']),'exact closed Python source-set declaration',code='E_INPUT')
 need(3<=len(m['files'])<=32 and m['files'].get('bind_checked_py.py')==SDK_SHA,'exact bundled checked Python scalar SDK',code='E_PIN')
 files={}
 for n,s in m['files'].items():
  need(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,47}\.py',n)and isinstance(s,str)and re.fullmatch('[0-9a-f]{64}',s),'exact module filename/hash',code='E_INPUT')
  f=p.parent/n;need(f.is_file()and not f.is_symlink()and f.resolve().parent==p.parent.resolve(),'exact local source-set file',code='E_PIN');b=f.read_bytes();need(len(b)<=131072 and h(b)==s,'exact source-set member hash/size',code='E_PIN');files[n]=b
 need(sum(map(len,files.values()))<=524288,'bounded source set',code='E_RESOURCE')
 return m,raw,files
class Import:
 def __init__(self,p,prefix,version):
  need(sys.version_info[:2]==(3,12),'exact CPython 3.12 AST/compile tool',code='E_ENGINE')
  self.p=pathlib.Path(p);self.m,self.raw,self.files=read_set(p);self.prefix=prefix;self.version=version
  need(re.fullmatch('[A-Za-z][A-Za-z0-9_.-]{0,79}',prefix)and re.fullmatch('[A-Za-z0-9_.-]{1,24}',version),'explicit immutable package coordinates',code='E_INPUT')
  self.asts={};self.tables={};self.modules={};self.positions={};self.classes={};self.sums={};self.fns={};self.calls=[];self.patterns=[];self.ast_evidence={}
  for n,b in self.files.items():
   if n=='bind_checked_py.py':continue
   mod=n[:-3];need(mod not in sys.stdlib_module_names and mod!='bind_checked_py'and ident(mod),'no local SDK/stdlib shadow module')
   try:
    text=b.decode('utf8');t=ast.parse(text,filename=n,mode='exec',type_comments=True,feature_version=(3,12));compile(t,n,'exec',dont_inherit=True);st=symtable.symtable(text,n,'exec')
   except (SyntaxError,UnicodeError,ValueError)as e:raise Refusal('E_AST_PARSE','CPython actual parse/compile/symtable refused: '+str(e))from e
   need(not t.type_ignores,'no type ignore directives');self.asts[mod]=t;self.tables[mod]=st;self.modules[mod]={};self.ast_evidence[mod]={'ast_sha256':h(ast.dump(t,include_attributes=False).encode()),'symbols':sorted(st.get_identifiers()),'functions':sorted(x.get_name()for x in st.get_children()if x.get_type()=='function')}
  # Register all exact module-bound symbols before resolving closed imports.
  for mod,t in self.asts.items():
   names=self.modules[mod];positions=self.positions[mod]={}
   def add(n,z,node):
    need(ident(n)and n not in names and n not in SCALARS,'unique explicit nonshadowing top-level name',node);names[n]=z;positions[n]=node.lineno
   declarations=[]
   seen_decl=False
   for n in t.body:
    if isinstance(n,ast.ImportFrom):
     need(not seen_decl and n.level==0 and n.module in ({'dataclasses','bind_checked_py'}|set(self.asts))and n.names,'only explicit leading local/known SDK imports',n)
     need(n.module!=mod,'no self import',n)
     for a in n.names:
      need(ident(a.name),'no star imports',n);add(a.asname or a.name,('import',n.module,a.name),n)
    elif isinstance(n,ast.ClassDef):seen_decl=True;add(n.name,('class',mod,n.name),n);self.classes[(mod,n.name)]={'node':n,'module':mod,'name':n.name};declarations.append(n.name)
    elif isinstance(n,ast.Assign):
     seen_decl=True;need(len(n.targets)==1 and isinstance(n.targets[0],ast.Name),'explicit named finite union alias only',n);nm=n.targets[0].id;add(nm,('sum',mod,nm),n);self.sums[(mod,nm)]={'node':n,'module':mod,'name':nm};declarations.append(nm)
    elif isinstance(n,ast.FunctionDef):
     seen_decl=True;add(n.name,('function',mod,n.name),n);self.fns[(mod,n.name)]={'node':n,'module':mod,'name':n.name};declarations.append(n.name)
    else:raise Refusal('E_AST_UNSUPPORTED','unsupported module statement '+type(n).__name__)
  for mod,names in self.modules.items():
   for k,z in list(names.items()):
    need(k in self.tables[mod].get_identifiers(),'actual CPython module symbol present')
    if z[0]!='import':continue
    _,m,n=z
    if m=='dataclasses':need(n=='dataclass','only exact dataclasses.dataclass import');target=('stdlib',m,n)
    elif m=='bind_checked_py':need(n in SDK,'only exact checked scalar SDK import');target=('sdk',m,n)
    else:target=self.modules[m].get(n);need(target and target[0]in ('class','sum','function')and not n.startswith('_'),'explicit actual exported local declaration only')
    names[k]=target
  # Cross-module import dependency must be acyclic. Local type and callable
  # visibility is later checked by original declaration order/CPython.
  edges={m:{x.module for x in t.body if isinstance(x,ast.ImportFrom)and x.module in self.asts}for m,t in self.asts.items()}
  def cycle(m,s):
   need(m not in s,'cyclic module imports refused')
   for n in edges[m]:cycle(n,s|{m})
  for m in edges:cycle(m,set())
  for key,c in self.classes.items():
   n=c['node'];need(not n.bases and not n.keywords and not n.type_params and len(n.decorator_list)==1,'exact final-style readonly dataclass without inheritance',n);d=n.decorator_list[0]
   need(isinstance(d,ast.Call)and self.resolve(c['module'],d.func)==('stdlib','dataclasses','dataclass')and not d.args and len(d.keywords)==2 and {x.arg for x in d.keywords}=={'frozen','slots'}and all(isinstance(x.value,ast.Constant)and x.value.value is True for x in d.keywords),'exact @dataclass(frozen=True, slots=True)',d)
   fs=[];need(1<=len(n.body)<=16,'bounded nonempty immutable dataclass payload',n)
   for x in n.body:
    need(isinstance(x,ast.AnnAssign)and x.simple==1 and isinstance(x.target,ast.Name)and ident(x.target.id)and x.target.id not in {p['name']for p in fs},'plain annotated dataclass field',x)
    ty=self.type(c['module'],x.annotation,False);field={'name':x.target.id,'type':ty}
    if x.value is not None:field['default']=scalar_default(x.value,ty)
    else:need(not any('default'in f for f in fs),'nondefault field after a default not valid dataclass constructor',x)
    fs.append(field)
   c['fields']=fs
  for key,s in self.sums.items():
   def flatten(x):
    if isinstance(x,ast.BinOp)and isinstance(x.op,ast.BitOr):return flatten(x.left)+flatten(x.right)
    r=self.resolve(s['module'],x);need(r and r[0]=='class','finite explicit readonly class union',x);need(r[1]!=s['module']or self.positions[s['module']][r[2]]<s['node'].lineno,'actual Python class declared before union alias',x);return [r[1:]]
   cs=flatten(s['node'].value);need(2<=len(cs)<=16 and len(set(cs))==len(cs),'bounded unique class union',s['node'])
   vs=[]
   for ckey in cs:
    c=self.classes[ckey];need('union'not in c,'each class owned by one finite declared union');c['union']=key
    tag='V'+h(can({'package':self.pkg(s['module']),'version':version,'union':s['name'],'class_module':c['module'],'class':c['name']}))[:32]+'_'+c['name'][:20]
    c['tag']=tag;c['payload']={'record':{f['name']:f['type']for f in c['fields']}};vs.append({'module':c['module'],'name':c['name'],'tag':tag,'fields':c['fields'],'payload':c['payload']})
   s['variants']=vs;s['type']={'sum':{v['tag']:v['payload']for v in vs}}
  need(all('union'in c for c in self.classes.values()),'all frozen classes participate in exact finite unions')
  for key,f in self.fns.items():
   n=f['node'];a=n.args;need(not n.type_params and not a.posonlyargs and not a.vararg and not a.kwarg and len(a.args)+len(a.kwonlyargs)<=8 and n.returns and n.type_comment is None,'explicit ordinary named function signature only',n)
   p=[];defaults=dict(zip([x.arg for x in a.args[len(a.args)-len(a.defaults):]],a.defaults))
   defaults.update((x.arg,d)for x,d in zip(a.kwonlyargs,a.kw_defaults)if d is not None);kwonly={x.arg for x in a.kwonlyargs}
   for x in a.args+a.kwonlyargs:
    need(ident(x.arg)and x.annotation and x.arg not in self.modules[f['module']]and x.arg not in SCALARS and x.arg not in {p0['name']for p0 in p},'explicit unshadowed typed parameter',x);param={'name':x.arg,'type':self.type(f['module'],x.annotation)}
    if x.arg in kwonly:param['keyword_only']=True
    if x.arg in defaults:param['default']=scalar_default(defaults[x.arg],param['type'])
    p.append(param)
   f['params']=p;f['returns']=self.type(f['module'],n.returns);f['decorated']=bool(n.decorator_list)
   if f['decorated']:need(len(n.decorator_list)==1 and self.resolve(f['module'],n.decorator_list[0])==('sdk','bind_checked_py','bind_signature')and all(x['type']in ('i64','bool')for x in p)and f['returns']in ('i64','bool'),'checked scalar boundary decorator only',n)
  e=tuple(self.m['entry'].split('.'));need(e in self.fns and self.fns[e]['decorated'] and not e[1].startswith('_'),'explicit checked scalar public entry required',code='E_SCOPE');self.entry=e
  self.edges={k:set()for k in self.fns}
 def pkg(self,m):return self.prefix+'.'+m
 def qual(self,m,n):return self.pkg(m)+'@'+self.version+'::'+n
 def resolve(self,m,n):
  if isinstance(n,ast.Name):return self.modules[m].get(n.id)
  return None
 def type(self,m,n,allow_sum=True):
  if isinstance(n,ast.Subscript)and isinstance(n.value,ast.Name)and n.value.id=='dict':
   need(allow_sum and 'dict'not in self.modules[m] and isinstance(n.slice,ast.Tuple)and len(n.slice.elts)==2,'exact builtin dict[str, scalar] annotation outside dataclass payload',n)
   k,v=n.slice.elts;need(isinstance(k,ast.Name)and k.id=='str','exact string dictionary keys; Bind Map is text-keyed',k)
   t=self.type(m,v,False);need(t in ('i64','bool'),'closed dictionary scalar value type',v);return dict_type(t)
  if isinstance(n,ast.Subscript) and isinstance(n.value,ast.Name) and n.value.id=='list':
   need('list' not in self.modules[m],'actual builtin list annotation not shadowed',n)
   t=self.type(m,n.slice,False);need(t in ('i64','bool'),'closed value list scalar element type',n);return {'list':t}
  need(isinstance(n,ast.Name),'explicit supported value type annotation',n)
  if n.id in SCALARS:return SCALARS[n.id]
  r=self.resolve(m,n)
  if r==('sdk','bind_checked_py','i64'):return 'i64'
  if allow_sum and r and r[0]=='sum':
   s=self.sums[r[1:]];need('type'in s and (r[1]!=m or self.positions[m][r[2]]<n.lineno),'nonrecursive exact declared union available before annotation',n);return s['type']
  raise Refusal('E_AST_UNSUPPORTED','unsupported declared type '+n.id)
 def lower(self):
  packs={};records=[]
  for key,f in self.fns.items():
   mod,nm=key;n=f['node'];env={p['name']:{'id':p['name'],'type':p['type'],'mutable':False}for p in f['params']};local={};used=set(env);seq=0;forseq=0;dictseq=0;indexseq=0;compseq=0;patrows=[];loops=[];range_loops=[];while_loops=[];parallel_assignments=[];parallel_seq=0;conditional_returns=[];conditional_assignments=[];dicts=[];indexes=[];comps=[]
   st=next((x for x in self.tables[mod].get_children()if x.get_type()=='function'and x.get_name()==nm),None);need(st is not None,'actual CPython lexical symbol table',n)
   def newlocal(nm,t,synth=False):
    need(ident(nm)and nm not in used and nm not in self.modules[mod]and nm not in SCALARS,'unique unshadowed local');used.add(nm);local[nm]=t
    if not synth:need(st.lookup(nm).is_local(),'actual CPython local binding')
    env[nm]={'id':nm,'type':t,'mutable':True};return nm
   def tmp(t):
    nonlocal seq
    while True:
     seq+=1;k='_bindField'+str(seq)
     if k not in used and k not in self.modules[mod]:return newlocal(k,t,True)
   def for_tmp(t):
    nonlocal forseq
    # No source-visible symbol may acquire an invented binding, including
    # global/free names, even if the source never assigns it.
    while True:
     forseq+=1;k='_bindFor'+str(forseq)
     if k not in used and k not in self.modules[mod] and k not in st.get_identifiers():return newlocal(k,t,True)
   def dict_tmp(t):
    nonlocal dictseq
    while True:
     dictseq+=1;k='_bindDict'+str(dictseq)
     if k not in used and k not in self.modules[mod] and k not in st.get_identifiers():return newlocal(k,t,True)
   def index_tmp(t):
    nonlocal indexseq
    while True:
     indexseq+=1;k='_bindIndex'+str(indexseq)
     if k not in used and k not in self.modules[mod] and k not in st.get_identifiers():return newlocal(k,t,True)
   def comp_tmp(t):
    nonlocal compseq
    while True:
     compseq+=1;k='_bindComp'+str(compseq)
     if k not in used and k not in self.modules[mod] and k not in st.get_identifiers():return newlocal(k,t,True)
   def parallel_tmp(t):
    nonlocal parallel_seq
    while True:
     parallel_seq+=1;k='_bindParallel'+str(parallel_seq)
     if k not in used and k not in self.modules[mod] and k not in st.get_identifiers():return newlocal(k,t,True)
   def expr(x,expected=None,pre=None,construct=False):
    if pre is None:pre=[]
    if isinstance(x,ast.Constant)and type(x.value) in (int,bool,str):
     v=x.value;t='bool'if type(v)is bool else 'i64'if type(v)is int else 'text'
     if t=='i64':need(-(1<<63)<=v<(1<<63),'checked i64 literal range',x)
     if t=='text':need(not any(0xD800<=ord(c)<=0xDFFF for c in v),'no isolated surrogate',x)
     r=const(v)
    elif isinstance(x,ast.UnaryOp)and isinstance(x.op,ast.USub)and isinstance(x.operand,ast.Constant)and type(x.operand.value)is int:
     v=-x.operand.value;need(-(1<<63)<=v<(1<<63),'checked i64 literal range',x);t='i64';r=const(v)
    elif isinstance(x,ast.Name):
     z=env.get(x.id);need(z is not None,'actual lexical local value only',x);t=z['type'];r=z.get('expr',ref(z['id']))
    elif isinstance(x,ast.UnaryOp)and isinstance(x.op,ast.Not):
     a,_=expr(x.operand,'bool',pre);r,t=prim('not',a),'bool'
    elif isinstance(x,ast.BoolOp):
     need(2<=len(x.values)<=8 and isinstance(x.op,(ast.And,ast.Or)),'explicit bounded short-circuit Bool only',x)
     op='and'if isinstance(x.op,ast.And)else 'or';values=[]
     for v in x.values:
      pp=[];a,_=expr(v,'bool',pp);need(not pp,'short-circuit operand must remain inside its own lazy evaluation',v);values.append(a)
     r=values[0]
     for a in values[1:]:r=prim(op,r,a)
     t='bool'
    elif isinstance(x,ast.Compare)and len(x.ops)==len(x.comparators)==1 and isinstance(x.ops[0],(ast.In,ast.NotIn)):
     # Python evaluates the key before the dictionary. Bind has(map,key)
     # evaluates map before key; only inert references/const keys can swap.
     need(isinstance(x.left,(ast.Name,ast.Constant))and isinstance(x.comparators[0],ast.Name),'dictionary membership requires inert local reference/literal key and local dictionary; no reordered calls',x)
     k,_=expr(x.left,'text',pre);v,vt=expr(x.comparators[0],None,pre);need(dict_item(vt)is not None,'membership on exact ordered dictionary',x)
     r,t=prim('has',dict_data(v),k),'bool'
     if isinstance(x.ops[0],ast.NotIn):r=prim('not',r)
    elif isinstance(x,ast.Compare):
     ops={ast.Eq:'eq',ast.NotEq:'ne',ast.Lt:'lt',ast.LtE:'le',ast.Gt:'gt',ast.GtE:'ge'};need(len(x.ops)==len(x.comparators)==1 and type(x.ops[0])in ops,'ordinary scalar comparison only',x);a,at=expr(x.left,None,pre);b,bt=expr(x.comparators[0],at,pre);op=ops[type(x.ops[0])];need(at in ('i64','bool','text')and (op in ('eq','ne')or at=='i64'),'no object identity or mixed Python comparison',x);r,t=prim(op,a,b),'bool'
    elif isinstance(x,ast.Dict):
     vt=dict_item(expected);need(construct and vt is not None and len(x.keys)<=64 and all(k is not None for k in x.keys),'explicit bounded typed dictionary literal; no unpacking or hidden evaluation',x)
     # CPython evaluates literal key/value expressions left-to-right. First
     # evaluate all pairs once, then populate Map and insertion-order list.
     pairs=[]
     for k,v in zip(x.keys,x.values):
      ke,_=expr(k,'text',pre);ki=dict_tmp('text');pre.append(bind(ki,ke))
      ve,_=expr(v,vt,pre);vi=dict_tmp(vt);pre.append(bind(vi,ve));pairs.append([ki,vi])
     mi=dict_tmp({'map':vt});li=dict_tmp({'list':'text'})
     pre.extend([bind(mi,dict_empty(vt)),bind(li,{'op':'list','items':[]})])
     for ki,vi in pairs:pre.extend(dict_put(mi,li,ki,vi))
     dicts.append({'map':mi,'order':li,'pairs':pairs,'type':expected});r,t=dict_value(mi,li),expected
    elif isinstance(x,ast.Subscript):
     # No slices/tuple indices, mutation or bool-as-int index coercion.
     v,vt=expr(x.value,None,pre)
     if dict_item(vt)is not None:
      k,_=expr(x.slice,'text',pre);r,t=prim('get',dict_data(v),k),dict_item(vt)
     else:
      need(isinstance(vt,dict)and set(vt)=={'list'} and vt['list']in ('i64','bool'),'ordinary subscript on exact typed list or ordered dictionary',x)
      k,_=expr(x.slice,'i64',pre);t=vt['list']
      if construct:
       # Complete typed assignment/return: stage the source values exactly
       # once in Python evaluation order. A source literal remains one
       # stable editable fact, never copied into two graph expressions.
       a=index_tmp(vt);b=index_tmp('i64');pre.extend([bind(a,v),bind(b,k)]);indexes.append({'list':a,'index':b,'type':vt});r=raw_list_get(ref(a),ref(b))
      else:
       # A nested expression may only duplicate references to the same
       # already-bound immutable values; moving an operation/literal into
       # a preceding statement could reorder a sibling's trap or make two
       # independent editable literal copies. Explicit typed local first.
       need(v.get('op')=='ref' and k.get('op')=='ref','nested raw list indexing requires existing typed list and index references; stage complex operand/literal in explicit typed local',x)
       r=raw_list_get(v,k)
    elif isinstance(x,ast.ListComp):
     need(construct and isinstance(expected,dict) and set(expected)=={'list'} and expected['list'] in ('i64','bool') and len(x.generators)==1,'explicit typed complete list comprehension with one generator only',x)
     g=x.generators[0];need(not g.is_async and isinstance(g.target,ast.Name) and isinstance(g.target.ctx,ast.Store) and ident(g.target.id) and len(g.ifs)<=8,'one synchronous ordinary name generator and bounded filters',x)
     # Python evaluates the iterable in the surrounding scope, even when
     # the iteration variable shadows an existing local or parameter.
     pv=[];v,vt=expr(g.iter,None,pv);need(not pv and not pre and isinstance(vt,dict) and set(vt)=={'list'} and vt['list'] in ('i64','bool'),'exact immutable typed list iterable evaluated once in outer scope',x)
     snap=comp_tmp(vt);idx=comp_tmp('i64');result=comp_tmp(expected);item=comp_tmp(vt['list'])
     name=g.target.id;prior=env.get(name);env[name]={'id':item,'type':vt['list'],'mutable':False}
     try:
      pp=[];filters=[expr(z,'bool',pp)[0] for z in g.ifs];e,_=expr(x.elt,expected['list'],pp)
      need(not pp,'filter and element evaluation stays within each iteration, no staged side effects',x)
     finally:
      if prior is None:env.pop(name,None)
      else:env[name]=prior
     body=[bind(result,prim('append',ref(result),e))]
     for c in reversed(filters):body=[{'op':'activate','mode':'once','cond':c,'body':body,'else':[]}]
     pre.extend([bind(snap,v),bind(idx,const(0)),bind(result,{'op':'list','items':[]}),{'op':'activate','mode':'keep','cond':prim('lt',ref(idx),prim('len',ref(snap))),'body':[bind(item,prim('get',ref(snap),ref(idx))),*body,bind(idx,prim('add',ref(idx),const(1)))],'else':[]}])
     comps.append({'snapshot':snap,'index':idx,'result':result,'item':item,'item_name':name,'input_type':vt,'result_type':expected,'filters':len(filters)})
     r,t=ref(result),expected
    elif isinstance(x,ast.List):
     need(construct and isinstance(expected,dict) and set(expected)=={'list'},'explicit list value in typed constructor position',x)
     t=expected;r={'op':'list','items':[expr(a,t['list'],pre)[0]for a in x.elts]}
    elif isinstance(x,ast.Call)and isinstance(x.func,ast.Name)and x.func.id=='len'and 'len'not in env and 'len'not in self.modules[mod]:
     need(not st.lookup('len').is_local() and len(x.args)==1 and not x.keywords,'exact actual builtin len',x);v,vt=expr(x.args[0],None,pre)
     if dict_item(vt)is not None:v=dict_data(v)
     else:need(isinstance(vt,dict)and set(vt)=={'list'},'len on exact value list or dictionary',x)
     r,t=prim('len',v),'i64'
    elif isinstance(x,ast.Call):
     need(isinstance(x.func,ast.Name)and x.func.id not in env and not any(isinstance(z,ast.Starred)for z in x.args),'exact ordered direct call only',x);z=self.resolve(mod,x.func);need(z is not None,'exact resolved module declaration',x)
     if z==('sdk','bind_checked_py','bind_get'):
      need(len(x.args)==2 and not x.keywords,'exact checked list lookup',x);v,vt=expr(x.args[0],None,pre);i,_=expr(x.args[1],'i64',pre);need(isinstance(vt,dict)and set(vt)=={'list'},'checked get on exact list',x);r,t=prim('get',v,i),vt['list']
     elif z[0]=='sdk':
      need(z[2] in SDK-{'i64','bind_signature'}and len(x.args)==2 and not x.keywords,'exact checked i64 SDK helper positional operands',x);args=[expr(a,'i64',pre)[0]for a in x.args];r,t=prim(z[2][5:],*args),'i64'
     elif z[0]=='class':
      c=self.classes[z[1:]];s=self.sums[c['union']];t=s['type'];need(construct and expected==t  ,'explicit union constructor in typed return/local only',x)
      ordered=ordered_arguments(x,c['fields']);fields={q['name']:q for q in c['fields']};complex=any(not isinstance(a,(ast.Name,ast.Constant))for _,a in ordered);fs={}
      for name,a in ordered:
       q=fields[name];e,_=expr(a,q['type'],pre)
       if complex:k=tmp(q['type']);pre.append(bind(k,e));e=ref(k)
       fs[q['name']]=e
      r={'op':'variant','type':t,'case':c['tag'],'value':rec(fs)}
     elif z[0]=='function':
      g=self.fns[z[1:]];ordered=ordered_arguments(x,g['params']);pt={p['name']:p['type'] for p in g['params']};t=g['returns'];args=[{'port':name,'value':expr(a,pt[name],pre)[0]}for name,a in ordered];gkey=z[1:];self.edges[key].add(gkey);self.calls.append({'owner':self.qual(*key),'target':self.qual(*gkey),'ordered_ports':[p['port']for p in args]});r={'op':'call','target':g['name']if g['module']==mod else {'package':self.pkg(g['module']),'version':self.version,'def':g['name']},'args':args}
     else:raise Refusal('E_AST_UNSUPPORTED','call is not an admitted function or constructor')
    else:raise Refusal('E_AST_UNSUPPORTED','unsupported Python value expression '+type(x).__name__)
    need(expected is None or expected==t,'exact declared expression type mismatch',x);return r,t
   loop_context=[]
   def own_loop_exits(xs):
    # Only the current loop's ordinary nested condition arms belong to it.
    # Nested For bodies are assigned their own context; no arbitrary AST scan.
    found=set()
    for z in xs:
     if isinstance(z,(ast.Break,ast.Continue)):found.add(type(z).__name__)
     elif isinstance(z,ast.If):found.update(own_loop_exits(z.body));found.update(own_loop_exits(z.orelse))
    return found
   def lower_loop(x,in_case,before,meta,initial,capture,cond,step,allow):
    own=own_loop_exits(x.body)
    need(allow or (not own and not x.orelse),'only range and immutable list loop exits/else in this compatibility scope',x)
    need(not x.orelse or not any(isinstance(v,(ast.Break,ast.Continue))for z in x.orelse for v in ast.walk(z)),
         'no loop exits inside a loop else in this compatibility scope',x)
    flag=for_tmp('bool') if x.orelse else None
    context={'allowed':allow,'flag':flag}
    loop_context.append(context)
    try:body=stmts(x.body,in_case)
    finally:loop_context.pop()
    need(body,'nonempty loop body',x)
    env.clear();env.update(before)
    advance=bool(own)
    if advance or flag is not None:meta['exit_control']={'advance_before_body':advance,'normal_flag':flag}
    result=[*initial]
    if flag is not None:result.append(bind(flag,const(True)))
    result.append({'op':'activate','mode':'keep','cond':cond,
                   'body':[*capture,step,*body] if advance else [*capture,*body,step],'else':[]})
    if flag is not None:
     otherwise=stmts(x.orelse,in_case);need(otherwise,'nonempty ordinary loop else',x)
     env.clear();env.update(before)
     result.append({'op':'activate','mode':'once','cond':ref(flag),'body':otherwise,'else':[]})
    return result
   def stmts(xs,in_case=False):
    out=[]
    for x in xs:
     if isinstance(x,(ast.Break,ast.Continue)):
      need(not in_case and loop_context and loop_context[-1]['allowed'],'nearest admitted ordinary loop exit only',x)
      if isinstance(x,ast.Break):
       flag=loop_context[-1]['flag']
       if flag is not None:out.append(bind(flag,const(False)))
       out.append({'op':'break'})
      else:out.append({'op':'continue'})
      continue
     if isinstance(x,ast.Return) and isinstance(x.value,ast.IfExp):
      need(not in_case and f['returns']in ('i64','bool'),'terminal conditional return with explicit scalar result only',x)
      z=x.value;pp=[];c,_=expr(z.test,'bool',pp);need(not pp,'conditional test stays in exact evaluation position',z.test)
      arms=[]
      for v in (z.body,z.orelse):
       pp=[];a,_=expr(v,f['returns'],pp);need(not pp,'selected conditional arm stays lazy',v);arms.append([{'op':'end','value':a}])
      q={'op':'activate','mode':'once','cond':c,'body':arms[0],'else':arms[1]}
      conditional_returns.append(q);out.append(q);continue
     if isinstance(x,ast.Return):
      need(x.value is not None,'explicit typed return',x);pre=[];r,_=expr(x.value,f['returns'],pre,True);out.extend(pre+[{'op':'end','value':r}]);continue
     if isinstance(x,(ast.AnnAssign,ast.Assign)) and isinstance(x.value,ast.IfExp):
      initial=isinstance(x,ast.AnnAssign)
      if initial:
       need(not in_case and x.simple==1 and isinstance(x.target,ast.Name),'conditional typed local initializer only',x)
       t=self.type(mod,x.annotation);name=x.target.id
      else:
       need(not in_case and len(x.targets)==1 and isinstance(x.targets[0],ast.Name)and x.type_comment is None,'conditional exact local rebinding only',x)
       name=x.targets[0].id;old=env.get(name)
       need(old and old['mutable']and 'expr'not in old,'conditional exact mutable local binding',x);t=old['type']
      need(t in ('i64','bool'),'conditional assignment requires explicit scalar i64/Bool',x)
      z=x.value;pp=[];c,_=expr(z.test,'bool',pp);need(not pp,'conditional assignment test retains its own evaluation position',z.test)
      values=[]
      # Evaluate AST shape in the old lexical environment on both arms;
      # only after successful lowering is a new local introduced.
      for v in (z.body,z.orelse):
       pp=[];a,_=expr(v,t,pp);need(not pp,'conditional assignment selected arm must remain lazy',v);values.append(a)
      k=newlocal(name,t)if initial else old['id']
      q={'op':'activate','mode':'once','cond':c,'body':[bind(k,values[0])],'else':[bind(k,values[1])]}
      conditional_assignments.append((q,k,initial));out.append(q);continue
     if isinstance(x,ast.AnnAssign):
      need(x.simple==1 and isinstance(x.target,ast.Name)and x.value is not None,'explicit typed local initializer',x);t=self.type(mod,x.annotation);pre=[];r,_=expr(x.value,t,pre,True);k=newlocal(x.target.id,t);out.extend(pre+[bind(k,r)]);continue
     if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Tuple):
      t=x.targets[0];v=x.value
      need(not in_case and x.type_comment is None and isinstance(t.ctx,ast.Store) and isinstance(v,ast.Tuple) and isinstance(v.ctx,ast.Load) and 2<=len(t.elts)<=4 and len(t.elts)==len(v.elts) and all(isinstance(a,ast.Name) and isinstance(a.ctx,ast.Store) for a in t.elts),'exact fixed 2-4 local tuple targets and RHS expressions',x)
      names=[a.id for a in t.elts];need(len(names)==len(set(names)),'distinct tuple target names',x)
      zs=[env.get(k) for k in names];need(all(z and z['mutable'] and 'expr'not in z and z['type']in ('i64','bool') for z in zs),'existing mutable scalar local targets only',x)
      snapshots=[]
      for a,z in zip(v.elts,zs):
       pre=[];r,_=expr(a,z['type'],pre,True);need(not pre,'parallel RHS expression must retain its own exact evaluation; no hoisted synthetic expressions',a)
       tmpid=parallel_tmp(z['type']);snapshots.append(tmpid);out.append(bind(tmpid,r))
      targets=[z['id']for z in zs];out.extend(bind(k,ref(t))for k,t in zip(targets,snapshots))
      parallel_assignments.append({'targets':targets,'snapshots':snapshots})
      continue
     if isinstance(x,ast.Assign):
      need(len(x.targets)==1 and isinstance(x.targets[0],ast.Name)and x.type_comment is None,'scalar/local rebinding only; no mutation',x);z=env.get(x.targets[0].id);need(z and z['mutable']and 'expr'not in z,'exact mutable local binding',x);pre=[];r,_=expr(x.value,z['type'],pre,True);out.extend(pre+[bind(z['id'],r)]);continue
     if isinstance(x,ast.If):
      pre=[];c,_=expr(x.test,'bool',pre);need(not pre,'conditional evaluation not moved',x);before=dict(env)
      yes=stmts(x.body,in_case);env.clear();env.update(before);no=stmts(x.orelse,in_case);env.clear();env.update(before)
      out.append({'op':'activate','mode':'once','cond':c,'body':yes,'else':no});continue
     if isinstance(x,ast.While):
      need(not in_case and x.body,'ordinary nonempty checked while loop',x)
      # The condition is re-evaluated by keep on every attempted iteration.
      # Reject expressions that would require hoisted synthetic evaluation,
      # implicit Python truthiness or arbitrary effectful iterator state.
      pre=[];cond,_=expr(x.test,'bool',pre);need(not pre,'while condition must remain its own ordered expression',x)
      need(not x.orelse or not any(isinstance(v,(ast.Break,ast.Continue))for z in x.orelse for v in ast.walk(z)),
           'no loop exits inside a loop else in this compatibility scope',x)
      before=dict(env);flag=for_tmp('bool')if x.orelse else None
      while_loops.append({'normal_flag':flag})
      loop_context.append({'allowed':True,'flag':flag})
      try:body=stmts(x.body,in_case)
      finally:loop_context.pop()
      need(body,'nonempty ordinary while body',x);env.clear();env.update(before)
      if flag is not None:out.append(bind(flag,const(True)))
      out.append({'op':'activate','mode':'keep','cond':cond,'body':body,'else':[]})
      if flag is not None:
       otherwise=stmts(x.orelse,in_case);need(otherwise,'nonempty ordinary while else',x)
       env.clear();env.update(before)
       out.append({'op':'activate','mode':'once','cond':ref(flag),'body':otherwise,'else':[]})
      continue
     if isinstance(x,ast.For) and isinstance(x.iter,ast.Call) and isinstance(x.iter.func,ast.Name) and x.iter.func.id=='range':
      # Official CPython lexical resolution: only the actual unshadowed
      # builtin, not an explicit local/global import or rebound callable.
      z=st.lookup('range');need('range' not in env and 'range' not in self.modules[mod] and z.is_global() and not z.is_local() and not z.is_free() and not z.is_imported() and not z.is_assigned(),'exact actual unshadowed builtin range',x)
      args=x.iter.args;arity=len(args)
      need(not in_case and x.type_comment is None and isinstance(x.target,ast.Name) and isinstance(x.target.ctx,ast.Store) and arity in (1,2,3) and not x.iter.keywords and not any(isinstance(v,ast.Starred)for v in args),'plain builtin range loop over fresh name, one to three positional arguments, no expansion',x)
      step=1
      if arity==3:
       k=args[2]
       if isinstance(k,ast.Constant) and type(k.value)is int and k.value==1:pass
       elif isinstance(k,ast.UnaryOp)and isinstance(k.op,(ast.UAdd,ast.USub))and isinstance(k.operand,ast.Constant)and type(k.operand.value)is int and k.operand.value==1:step=-1 if isinstance(k.op,ast.USub) else 1
       else:raise Refusal('E_AST_UNSUPPORTED','range step must be the exact nonzero unit literal +1 or -1')
      # Python evaluates explicit start then stop once even for an empty
      # iterator. A one-argument range has inert zero default; step literal
      # cannot trap. Do not compute length (it may exceed signed i64).
      pre=[];start=const(0) if arity==1 else expr(args[0],'i64',pre)[0]
      need(not pre,'range start must evaluate within its own ordered expression',x)
      pre=[];stop=expr(args[0]if arity==1 else args[1],'i64',pre)[0]
      need(not pre,'range stop must evaluate within its own ordered expression',x)
      before=dict(env);cursor=for_tmp('i64');limit=for_tmp('i64');item=newlocal(x.target.id,'i64')
      meta={'cursor':cursor,'limit':limit,'item':item,'arity':arity,'step':step}
      cond=prim('lt'if step==1 else'gt',ref(cursor),ref(limit))
      out.extend(lower_loop(x,in_case,before,meta,[bind(cursor,start),bind(limit,stop)],[bind(item,ref(cursor))],
                            cond,bind(cursor,prim('add',ref(cursor),const(step))),True))
      range_loops.append(meta);continue
     if isinstance(x,ast.For) and isinstance(x.iter,ast.Call) and isinstance(x.iter.func,ast.Name) and x.iter.func.id=='zip':
      # The official CPython function symbol table proves this is the
      # unshadowed global builtin, not a source local/import/callback.
      z=st.lookup('zip');need('zip' not in env and 'zip' not in self.modules[mod] and z.is_global() and not z.is_local() and not z.is_free() and not z.is_imported() and not z.is_assigned(),'exact actual unshadowed builtin zip',x)
      t=x.target;need(not in_case and x.type_comment is None and not x.orelse and len(x.iter.args)==2 and not x.iter.keywords and not any(isinstance(v,ast.Starred) for v in x.iter.args)and isinstance(t,ast.Tuple)and isinstance(t.ctx,ast.Store)and len(t.elts)==2 and all(isinstance(v,ast.Name)and isinstance(v.ctx,ast.Store)for v in t.elts)and t.elts[0].id!=t.elts[1].id,'exact two-list builtin zip with fresh distinct name targets; no strict/else/star/iterator escape',x)
      pre=[];v,vt=expr(x.iter.args[0],None,pre);need(not pre and isinstance(vt,dict)and set(vt)=={'list'}and vt['list'] in ('i64','bool'),'exact first typed immutable list receiver',x)
      pre=[];w,wt=expr(x.iter.args[1],None,pre);need(not pre and isinstance(wt,dict)and set(wt)=={'list'}and wt['list'] in ('i64','bool'),'exact second typed immutable list receiver',x)
      before=dict(env);snap=for_tmp(vt);other=for_tmp(wt);idx=for_tmp('i64');item=newlocal(t.elts[0].id,vt['list']);paired=newlocal(t.elts[1].id,wt['list'])
      loop_context.append({'allowed':False,'flag':None})
      try:body=stmts(x.body,in_case)
      finally:loop_context.pop()
      need(body,'nonempty zip body',x)
      loops.append({'snapshot':snap,'index':idx,'item':item,'type':vt,'zip_snapshot':other,'zip_item':paired,'zip_type':wt})
      env.clear();env.update(before)
      # Python evaluates both arguments, left to right, before iteration
      # (even if the first list is empty). Default zip stops at shortest.
      # Existing immutable values cannot observe an extra next() on left
      # or mutation/iterator state; all arbitrary iterables are refused.
      cond=prim('and',prim('lt',ref(idx),prim('len',ref(snap))),prim('lt',ref(idx),prim('len',ref(other))))
      out.extend([bind(snap,v),bind(other,w),bind(idx,const(0)),{'op':'activate','mode':'keep','cond':cond,'body':[bind(item,prim('get',ref(snap),ref(idx))),bind(paired,prim('get',ref(other),ref(idx))),*body,bind(idx,prim('add',ref(idx),const(1)))],'else':[]}]);continue
     if isinstance(x,ast.For) and isinstance(x.iter,ast.Call) and isinstance(x.iter.func,ast.Attribute) and x.iter.func.attr in ('items','values'):
      # Exact dictionary receiver defined by the actual typed closed source;
      # no dynamic method dispatch, subclass, mutation or arbitrary tuple.
      view=x.iter.func.attr
      need(not in_case and x.type_comment is None and not x.orelse and not x.iter.args and not x.iter.keywords,'plain builtin dictionary view loop, no arguments/else/type comment',x)
      if view=='items':
       t=x.target;need(isinstance(t,ast.Tuple) and isinstance(t.ctx,ast.Store) and len(t.elts)==2 and all(isinstance(v,ast.Name)and isinstance(v.ctx,ast.Store)for v in t.elts) and t.elts[0].id!=t.elts[1].id,'exact two distinct name targets for dictionary items',x)
      else:need(isinstance(x.target,ast.Name) and isinstance(x.target.ctx,ast.Store),'exact single value target',x)
      pre=[];v,vt=expr(x.iter.func.value,None,pre);item_t=dict_item(vt);need(not pre and item_t in ('i64','bool'),'exact closed dictionary[str,i64/bool] receiver evaluated once',x)
      before=dict(env);snap=for_tmp(vt);idx=for_tmp('i64')
      key=newlocal(x.target.elts[0].id,'text') if view=='items' else for_tmp('text')
      item=newlocal(x.target.elts[1].id if view=='items' else x.target.id,item_t)
      loop_context.append({'allowed':False,'flag':None})
      try:body=stmts(x.body,in_case)
      finally:loop_context.pop()
      need(body,'nonempty dictionary view body',x)
      loops.append({'snapshot':snap,'index':idx,'key':key,'item':item,'type':vt,'dictionary_view':view})
      env.clear();env.update(before)
      # Keep the original dictionary, not the current variable or sorted
      # Map keys. Rebinding the source name does not change the view object.
      # Every key is fetched from its captured insertion-order list and
      # its value from the corresponding captured map before user body.
      order=dict_order(ref(snap));data=dict_data(ref(snap))
      out.extend([bind(snap,v),bind(idx,const(0)),{'op':'activate','mode':'keep','cond':prim('lt',ref(idx),prim('len',order)),'body':[bind(key,prim('get',order,ref(idx))),bind(item,prim('get',data,ref(key))),*body,bind(idx,prim('add',ref(idx),const(1)))],'else':[]}]);continue
     if isinstance(x,ast.For):
      need(not in_case and x.type_comment is None and isinstance(x.target,ast.Name),'plain for over immutable observed list; no unpack or type comment',x)
      # Evaluate iterable exactly once. The Python subset never mutates it or
      # observes identity, so the Bind value snapshot has identical meaning.
      pre=[];v,vt=expr(x.iter,None,pre);foreign_dict=vt if dict_item(vt)is not None else None
      if foreign_dict is not None:v=dict_order(v);vt={'list':'text'}
      need(not pre and isinstance(vt,dict)and set(vt)=={'list'},'exact typed list or ordered dictionary iterable evaluated once',x)
      before=dict(env);snap=for_tmp(vt);idx=for_tmp('i64');item=newlocal(x.target.id,vt['list'])
      # Python loop variables can escape; reject any later read because the
      # item is intentionally scoped to this loop in the admitted subset.
      meta={'snapshot':snap,'index':idx,'item':item,'type':vt}
      if foreign_dict is not None:meta['dictionary_type']=foreign_dict
      out.extend(lower_loop(x,in_case,before,meta,[bind(snap,v),bind(idx,const(0))],
                            [bind(item,prim('get',ref(snap),ref(idx)))],prim('lt',ref(idx),prim('len',ref(snap))),
                            bind(idx,prim('add',ref(idx),const(1))),foreign_dict is None))
      loops.append(meta);continue
     if isinstance(x,ast.Match):
      need(not in_case and x is xs[-1]and isinstance(x.subject,ast.Name),'terminal exhaustive match on exact immutable union variable',x);z=env.get(x.subject.id);su=next((s for s in self.sums.values()if z and s['type']==z['type']),None);need(su,'exact declared union match subject',x)
      cases={};pat=[];before=dict(env)
      for c in x.cases:
       p=c.pattern;need(c.guard is None and isinstance(p,ast.MatchClass)and isinstance(p.cls,ast.Name)and not p.kwd_attrs and not p.kwd_patterns,'closed exact positional class pattern, no wildcard/guard',p);q=self.resolve(mod,p.cls);need(q and q[0]=='class','actual class pattern symbol',p);v=self.classes[q[1:]];need(v['union']==(su['module'],su['name'])and v['tag']not in cases and len(p.patterns)==len(v['fields']),'unique known exact variant pattern',p)
       captures=[];bid='_bindCase_'+v['tag'];need(bid not in used,'exact unique payload binder',p);used.add(bid)
       for a,field in zip(p.patterns,v['fields']):
        need(isinstance(a,ast.MatchAs)and a.pattern is None and a.name and ident(a.name)and a.name not in env and a.name not in self.modules[mod]and a.name not in SCALARS,'exact nonshadowing field capture',a);need(st.lookup(a.name).is_local(),'actual CPython pattern capture scope',a);captures.append(a.name);env[a.name]={'id':bid,'expr':prim('get',ref(bid),const(field['name'])),'type':field['type'],'mutable':False}
       need(c.body and isinstance(c.body[-1],ast.Return)and all(isinstance(q,ast.AnnAssign)for q in c.body[:-1]),'explicit ordered local initializers then return per case',p)
       cases[v['tag']]={'bind':bid,'body':stmts(c.body,True)};pat.append({'tag':v['tag'],'id':bid,'captures':captures,'class_module':v['module'],'class':v['name']});env.clear();env.update(before)
      need(len(cases)==len(su['variants']),'every declared variant must have explicit case',x);patrows.append({'selector':z['id'],'variants':sorted(pat,key=lambda v:v['tag'])});out.append({'op':'match','value':ref(z['id']),'cases':cases});continue
     raise Refusal('E_AST_UNSUPPORTED','unsupported Python statement '+type(x).__name__)
    return out
   body=stmts(n.body)
   def must_end(rows):
    for q in rows:
     if q['op']=='end':return True
     if q['op']=='activate'and must_end(q['body'])and must_end(q['else']):return True
     if q['op']=='match'and all(must_end(v['body'])for v in q['cases'].values()):return True
    return False
   need(must_end(body),'every reachable Python branch explicitly returns; no implicit None',n)
   p=packs.setdefault(self.pkg(mod),{'id':self.pkg(mod),'version':self.version,'defs':{},'exports':[]});p['defs'][nm]={'params':{p['name']:p['type']for p in f['params']},'returns':f['returns'],'body':body}
   if not nm.startswith('_'):p['exports'].append(nm)
   records.append({'definition_id':self.qual(mod,nm),'module':mod,'name':nm,'params':f['params'],'returns':f['returns'],'decorated':f['decorated'],'exported':not nm.startswith('_'),'local_types':local,'patterns':patrows})
   if loops:records[-1]['loops']=loops
   if range_loops:records[-1]['range_loops']=range_loops
   if while_loops:records[-1]['while_loops']=while_loops
   if parallel_assignments:records[-1]['parallel_assignments']=parallel_assignments
   if conditional_returns:
    ids={id(q)for q in conditional_returns};paths=[]
    def walk(q,path):
     if id(q)in ids:paths.append(path)
     if isinstance(q,dict):
      for k in sorted(q):walk(q[k],path+[k])
     elif isinstance(q,list):
      for i,z in enumerate(q):walk(z,path+[i])
    walk(body,[]);need(len(paths)==len(conditional_returns),'complete terminal conditional occurrences')
    records[-1]['conditional_return_paths']=paths
   if conditional_assignments:
    by={id(q):(k,initial)for q,k,initial in conditional_assignments};paths=[]
    def assignment_walk(q,path):
     if id(q)in by:
      target,initial=by[id(q)];paths.append({'path':path,'target':target,'initial':initial})
     if isinstance(q,dict):
      for k in sorted(q):assignment_walk(q[k],path+[k])
     elif isinstance(q,list):
      for i,z in enumerate(q):assignment_walk(z,path+[i])
    assignment_walk(body,[]);need(len(paths)==len(conditional_assignments),'complete conditional assignment occurrences')
    records[-1]['conditional_assignment_paths']=paths
   if dicts:records[-1]['dict_literals']=dicts
   if indexes:records[-1]['raw_list_indexes']=indexes
   if comps:records[-1]['list_comprehensions']=comps
  def visit(k,seen):
   need(k not in seen,'recursive Python call graph not admitted')
   for q in self.edges[k]:visit(q,seen|{k})
  for k in self.edges:visit(k,set())
  for p in packs.values():p['exports'].sort()
  wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':self.pkg(self.entry[0]),'version':self.version,'def':self.entry[1]},'packages':sorted(packs.values(),key=lambda p:p['id']),'types':{},'role_scope':[]}
  origin={'schema':ORIGIN,'python_version':sys.version,'manifest':self.m,'source_set_sha256':h(self.raw),'source_files_sha256':self.m['files'],'ast_evidence':self.ast_evidence,'prefix':self.prefix,'version':self.version,'entry':self.m['entry'],'definitions':records,'sums':[{k:v for k,v in s.items()if k!='node'}for s in self.sums.values()],'calls':self.calls,'wire_sha256':h(can(wire)),'scope':'closed explicit readonly dataclass union/class patterns; precise checked integer SDK; no general Python typing or reference identity'}
  if any('zip_snapshot'in q for f in records for q in f.get('loops',[])):origin['scope']='closed typed value lists and exact two-list unshadowed builtin zip loop, ordered captures and checked integer SDK; no arbitrary iterator or mutable alias'
  if any(f.get('range_loops')for f in records):origin['scope']='closed typed list/dictionary/readonly finite result project with exact builtin unit-step range, ordered one-time i64 bounds and early function exits; no arbitrary iterator, loop target escape or mutable alias'
  if any(f.get('while_loops')for f in records):origin['scope']+='; exact checked while condition re-evaluated every iteration, nearest break/continue and bounded normal-completion else'
  if any(f.get('parallel_assignments')for f in records):origin['scope']+='; fixed simultaneous distinct existing scalar-local assignment, ordered RHS snapshots then rebind'
  if any(f.get('conditional_return_paths')for f in records):origin['scope']+='; terminal checked scalar conditional return with explicit lazy Bool branches'
  if any(f.get('conditional_assignment_paths')for f in records):origin['scope']+='; checked scalar conditional initialization or rebinding with explicit lazy Bool branches and exact local identity'
  need(read_set(self.p)==(self.m,self.raw,self.files),'exact original source-set changed',code='E_PIN')
  return wire,origin
