"""Bounded explicit C++20 source set, official libclang semantic cursors.
No syntax parser, foreign action, raw address ABI, macros or external headers.
"""
from pod_bridge import *
from contextlib import ExitStack
from tempfile import TemporaryDirectory
SCHEMA='bind-cpp-role-template-project-v1'
ORIGIN='bind-cpp-role-template-project-origin-v1'
LINKAGE=fn('clang_getCursorLinkage',U,Cursor)
SPECIAL=fn('clang_getSpecializedCursorTemplate',Cursor,Cursor)
NT=fn('clang_Cursor_getNumTemplateArguments',I,Cursor)
TA=fn('clang_Cursor_getTemplateArgumentType',Type,Cursor,U)
# Official Clang token API only for rejecting non-modeled declaration
# qualifiers (not for parsing type, invocation or expression syntax).
class Range(C.Structure):_fields_=[('ptr_data',C.c_void_p*2),('begin_int_data',U),('end_int_data',U)]
class Token(C.Structure):_fields_=[('int_data',U*4),('ptr_data',P)]
CURTU=fn('clang_Cursor_getTranslationUnit',P,Cursor)
EXTENT=fn('clang_getCursorExtent',Range,Cursor)
TOKENIZE=fn('clang_tokenize',None,P,Range,C.POINTER(C.POINTER(Token)),C.POINTER(U))
TOKEN_TEXT=fn('clang_getTokenSpelling',CXString,P,Token)
DISPOSE_TOKENS=fn('clang_disposeTokens',None,P,C.POINTER(Token),U)
def template_tokens(c):
 tu=CURTU(c);tokens=C.POINTER(Token)();n=U()
 TOKENIZE(tu,EXTENT(c),C.byref(tokens),C.byref(n))
 try:return [text(TOKEN_TEXT(tu,tokens[i]))for i in range(n.value)]
 finally:DISPOSE_TOKENS(tu,tokens,n)

def read_set(p):
 p=Path(p);need(p.is_file()and not p.is_symlink(),'E_PIN','regular exact source-set manifest');raw=p.read_bytes();need(len(raw)<=65536,'E_RESOURCE','bounded manifest')
 def pairs(xs):
  d={}
  for n,v in xs:need(n not in d,'E_INPUT','duplicate manifest member');d[n]=v
  return d
 try:m=json.loads(raw,object_pairs_hook=pairs)
 except (ValueError,UnicodeError)as e:raise Refusal('E_INPUT','exact source-set manifest: '+str(e))from e
 need(isinstance(m,dict)and set(m)=={'schema','header','files'}and m['schema']==SCHEMA and isinstance(m['header'],str)and re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,47}\.hpp',m['header'])and isinstance(m['files'],dict),'E_INPUT','exact source-set declaration')
 header=m['header'];need(header in m['files'] and 3<=len(m['files'])<=12,'E_RESOURCE','one common header and 2..11 TUs')
 files={}
 for n,s in sorted(m['files'].items()):
  need((n==header or re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,47}\.cpp',n))and isinstance(s,str)and re.fullmatch('[0-9a-f]{64}',s),'E_INPUT','exact safe member name/hash')
  f=p.parent/n;need(f.is_file()and not f.is_symlink()and f.resolve().parent==p.parent.resolve(),'E_PIN','regular contained source member');b=f.read_bytes();need(len(b)<=131072 and hashlib.sha256(b).hexdigest()==s,'E_PIN','exact source-set member hash')
  try:b.decode('utf8')
  except UnicodeError as e:raise Refusal('E_INPUT','UTF-8 source required')from e
  # This is a perimeter allowlist, not a grammar: one exact leading include,
  # no other preprocessing directive or escaped/spliced directive spelling.
  if n!=header:
   directive=('#include "'+header+'"\n').encode();need(b.startswith(directive),'E_CPP_SCOPE','each TU explicitly starts with same reviewed header');tail=b[len(directive):]
  else:tail=b
  need(not any(v in tail for v in (b'#',b'\\',b'%:',b'\x00',b'\r',b'??/')),'E_CPP_SCOPE','outside closed literal local include/preprocessor subset')
  files[n]=b
 need(sum(map(len,files.values()))<=524288,'E_RESOURCE','bounded entire source set')
 return m,raw,files
class ProjectImport(Import):
 def __init__(self,source,ns,package,version,entry):
  self.source=Path(source);self.m,self.raw,self.files=read_set(self.source)
  self.ns=ns;self.pkg=package;self.version=version;self.entrysym=entry
  need(re.fullmatch('[A-Za-z0-9_.-]{1,128}',ns)and re.fullmatch('[A-Za-z][A-Za-z0-9_.-]{0,127}',package)and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,63}',version)and version.lower()not in ('latest','head','stable'),'E_CPP_SCOPE','explicit immutable namespace/package/version')
  self.roles={};self.fields={};self.funcs={};self.calls=[];self.uses=[];self.locals={};self.Q=package+'@'+version+'::';self.template_calls=[]
 def describe_template(self,c):
  need(LINKAGE(c)==4,'E_CPP_SCOPE','external header template function')
  need(not set(template_tokens(c))&{'constexpr','consteval','requires','...','noexcept','decltype','concept','static','volatile','const','auto'},'E_CPP_TEMPLATE','compile-time/constraint/pack/qualified semantics outside admitted by-value runtime template')
  ch=kids(c);tp=[x for x in ch if k(x)=='TemplateTypeParameter'];pa=[x for x in ch if k(x)=='ParmDecl'];rs=[x for x in ch if k(x)=='TypeRef']
  need(len(tp)==1 and not kids(tp[0])and len(pa)>=1 and len(pa)<=8 and len(rs)==1 and identity(ref(rs[0]))==identity(tp[0])and exact(result(c))==exact(ctype(tp[0])),'E_CPP_TEMPLATE','one explicit unconstrained by-value template parameter, no packs/defaults')
  tv=ident(name(tp[0]));need(tv not in ('i64','bool','text','unit','any'),'E_CPP_TEMPLATE','exact unreserved type parameter')
  ps=[]
  for i,p in enumerate(pa):
   a=kids(p);t=exact(ctype(p))
   if t==exact(ctype(tp[0])):
    need(len(a)==1 and k(a[0])=='TypeRef'and identity(ref(a[0]))==identity(tp[0]),'E_CPP_TEMPLATE','actual exact type parameter reference, no default');ty=tv
   else:
    need(not a and t=='bool','E_CPP_TEMPLATE','only bool control or direct type parameter value');ty='bool'
   ps.append({'abi_name':'p'+str(i),'name':ident(name(p)),'position':i,'usr':identity(p),'type':ty})
  need(any(p['type']==tv for p in ps)and len({p['name']for p in ps})==len(ps)and len({p['usr']for p in ps})==len(ps),'E_CPP_TEMPLATE','actual generic argument witnesses and distinct parameter identities')
  u=identity(c);need(u and u not in self.funcs,'E_CPP_ID','unique compiler template declaration identity')
  sig={'params':[p['type']for p in ps],'returns':tv,'type_params':[tv]}
  did='cpp_template_'+dig({'namespace':self.ns,'usr':u,'signature':sig})
  self.funcs[u]={'DefID':did,'usr':u,'mangled':None,'qualified_name':qname(c),'ports':ps,'returns':tv,'type_params':[tv]}
 def template_body(self,c):
  f=self.funcs[identity(c)];ch=kids(c);blocks=[x for x in ch if k(x)=='CompoundStmt']
  need(len(blocks)==1 and all(k(x)in ('TemplateTypeParameter','TypeRef','ParmDecl','CompoundStmt')for x in ch),'E_CPP_TEMPLATE','exact unconstrained function template body')
  ps={p['usr']:p for p in f['ports']};tv=f['returns']
  def val(x,wanted):
   while k(x)in ('UnexposedExpr','ParenExpr'):
    a=kids(x);need(len(a)==1 and exact(ctype(x))==exact(ctype(a[0])),'E_CPP_TEMPLATE','exact transparent value wrapper');x=a[0]
   p=ps.get(identity(ref(x)));need(k(x)=='DeclRefExpr'and p and p['type']==wanted,'E_CPP_TEMPLATE','only exact admitted by-value parameter selection');return {'op':'ref','id':p['abi_name']}
  def ret(x):
   a=kids(x);need(k(x)=='ReturnStmt'and len(a)==1,'E_CPP_TEMPLATE','direct return of selected parameter');return {'op':'end','value':val(a[0],tv)}
  st=kids(blocks[0]);need(len(st)in (1,2),'E_CPP_TEMPLATE','direct value or bool-selected parameter only')
  if len(st)==1:body=[ret(st[0])]
  else:
   a=kids(st[0]);need(k(st[0])=='IfStmt'and len(a)==2,'E_CPP_TEMPLATE','one explicit if with early return');body=[{'op':'activate','mode':'once','cond':val(a[0],'bool'),'body':[ret(a[1])],'else':[]},ret(st[1])]
  return {'params':{p['abi_name']:p['type']for p in f['ports']},'returns':tv,'type_params':f['type_params'],'body':body}
 def expression(self,c,owner,depth=0):
  if k(c)=='CallExpr':
   q=ref(c);template=SPECIAL(q)if not null(q)else q
   if not null(template):
    u=identity(template);d=self.funcs.get(u);need(d and d.get('type_params')and k(template)=='FunctionTemplate'and k(q)=='FunctionDecl'and NT(q)==1,'E_CPP_TEMPLATE','actual explicitly admitted generic declaration/instantiation')
    actual=self.typename(TA(q,0));need(actual in ('i64','bool') or isinstance(actual,dict)and set(actual)=={'role'},'E_CPP_TEMPLATE','only reviewed trivial by-value scalar/POD instantiation currently admitted')
    tv=d['type_params'][0];n=nargs(c);need(n==len(d['ports'])==nargs(q),'E_CPP_TYPE','exact compiler generic arity')
    want=[actual if p['type']==tv else p['type']for p in d['ports']]
    vals=[self.expression(arg(c,i),owner,depth+1)for i in range(n)]
    need([x[1]for x in vals]==want and [self.typename(ctype(arg(q,i)))for i in range(n)]==want and self.typename(result(q))==self.typename(ctype(c))==actual,'E_CPP_TEMPLATE','exact official concrete type witness')
    need(sum(x[2]for x in vals)<=1,'E_CPP_ORDER','unspecified generic argument order for competing traps')
    row={'caller_DefID':owner['DefID'],'callee_DefID':d['DefID'],'actual_callee_usr':u,'actual_callee_mangled':text(mangle(q)),'ordered_abi_names':[p['abi_name']for p in d['ports']]}
    self.calls.append(row);self.template_calls.append({**row,'actual_specialization_usr':identity(q),'actual_type_arguments':[actual],'actual_instantiated_parameters':want,'actual_instantiated_result':actual})
    return {'op':'call','target':d['DefID'],'args':[{'port':p['abi_name'],'value':v[0]}for p,v in zip(d['ports'],vals)]},actual,True
  return super().expression(c,owner,depth)
 def run(self):
  header=self.m['header'];units=sorted(n for n in self.files if n!=header)
  decls=None;templates=None;header_meta=None;funcs={};owners={};tu_evidence={}
  def function_sig(c):
   need(LINKAGE(c)==4,'E_CPP_SCOPE','only external compiler-linked function')
   return (identity(c),text(mangle(c)),qname(c),exact(ctype(c)),tuple((name(arg(c,i)),exact(ctype(arg(c,i))))for i in range(nargs(c))))
  def struct_sig(c):
   return (identity(c),qname(c),exact(ctype(c)),tuple((identity(f),name(f),exact(ctype(f)))for f in kids(c)))
  with ExitStack()as stack:
   # Parse a contained private snapshot of already-checked bytes, never a
   # changing foreign include tree or arbitrary external include.
   base=Path(stack.enter_context(TemporaryDirectory(prefix='bind-cpp-source-set-'))).resolve()
   for n,b in self.files.items():(base/n).write_bytes(b)
   header_path=str(base/header)
   for unit in units:
    t=stack.enter_context(Translation(base/unit))
    lock=t.include_lock([base/header]);need(set(lock)=={header_path}and lock[header_path]['sha256']==self.m['files'][header],'E_PIN','exact single locked header observed by compiler')
    hs=[];ps=[];fs=[];ts=[]
    def walk(c):
     for ch in kids(c):
      path=location(ch)['path'];need(path in (header_path,str(base/unit)),'E_CPP_SCOPE','exact source-set declaration ownership');kind=k(ch)
      if kind=='Namespace':ident(name(ch));walk(ch);continue
      if path==header_path:
       if kind=='StructDecl'and DEF(ch):hs.append(ch)
       elif kind=='FunctionDecl'and not DEF(ch):ps.append(ch)
       elif kind=='FunctionTemplate'and DEF(ch):ts.append(ch)
       else:raise Refusal('E_CPP_SCOPE','shared header only complete POD types and prototypes')
      else:
       need(kind=='FunctionDecl'and DEF(ch),'E_CPP_SCOPE','TU only complete external free-function definitions');fs.append(ch)
    walk(root(t.tu))
    sig=(tuple(struct_sig(c)for c in hs),tuple(function_sig(c)for c in ps),tuple((identity(c),qname(c),exact(ctype(c)))for c in ts))
    if header_meta is None:header_meta=sig;decls=hs;templates=ts
    need(sig==header_meta and ts and ps and fs,'E_CPP_SCOPE','same exact compiler declarations from shared header and nonempty TU')
    for c in fs:
     f=function_sig(c);u=f[0];need(u not in funcs and f in sig[1],'E_CPP_ID','one exact external definition matching actual header prototype');funcs[u]=c;owners[u]=unit
    tu_evidence[unit]={'actual_header_sha256':lock[header_path]['sha256'],'actual_definition_usrs':[identity(c)for c in fs],'actual_prototype_usrs':[identity(c)for c in ps],'actual_template_usrs':[identity(c)for c in ts]}
   need(len(funcs)==len(header_meta[1]) and set(funcs)=={x[0]for x in header_meta[1]},'E_CPP_ID','every exact prototype has one source-set definition')
   self.decls=decls+list(funcs.values());need(len(self.decls)+len(templates)<=256,'E_RESOURCE','bounded source-set declarations');self.describe()
   for c in templates:self.describe_template(c)
   ds={self.funcs[identity(c)]['DefID']:self.template_body(c)for c in templates}
   ds.update({self.funcs[u]['DefID']:self.body(c)for u,c in funcs.items()})
  need(read_set(self.source)==(self.m,self.raw,self.files),'E_PIN','exact foreign source set changed')
  ee=[v for v in self.funcs.values()if v['mangled']==self.entrysym];need(len(ee)==1,'E_CPP_ID','exact compiler-selected entry symbol required');e=ee[0]
  need(e['returns']in ('i64','bool')and all(p['type']in ('i64','bool')for p in e['ports']),'E_CPP_ABI','public scalar root only; no aggregate machine ABI')
  adj={f:set()for f in ds}
  for q in self.calls:adj[q['caller_DefID']].add(q['callee_DefID'])
  seen=set();active=set()
  def dfs(f):
   need(f not in active,'E_CPP_SCOPE','recursive source-set graph not supported')
   if f in seen:return
   active.add(f)
   for g in adj[f]:dfs(g)
   active.remove(f);seen.add(f)
  for f in ds:dfs(f)
  types={r['role_id']:{'name':r['display_name'],'fields':{x['field_id']:{'name':x['name'],'type':x['type']}for x in r['fields']}}for r in self.roles.values()}
  wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':self.pkg,'version':self.version,'def':e['DefID']},'packages':[{'id':self.pkg,'version':self.version,'exports':sorted(ds),'defs':ds}],'types':types,'role_scope':sorted(self.Q+f for f in ds)}
  definition_files={self.funcs[u]['DefID']:n for u,n in owners.items()}
  definition_files.update({f['DefID']:header for f in self.funcs.values()if f.get('type_params')})
  o={'schema':ORIGIN,'actual_libclang_sha256':LIB_SHA,'actual_libclang_version':text(version()),'source_raw_sha256':hashlib.sha256(self.raw).hexdigest(),'source_files_sha256':self.m['files'],'header':header,'translation_units':units,'definition_files':definition_files,'actual_tu_evidence':tu_evidence,'foreign_namespace':self.ns,'source_dialect':'c++20','source_abi':'lp64-value-only','entry_symbol':self.entrysym,'roles':list(self.roles.values()),'functions':list(self.funcs.values()),'calls':self.calls,'actual_template_calls':self.template_calls,'field_references':self.uses,'ordinary_compatibility_source_sha256':dig(wire),'scope':'separate actual translation units with exactly one shared locked header, immutable value POD; no macros, addresses or host ABI'}
  return wire,o
def project_identity(o):
 return {**identity_contract(o),'header':o['header'],'translation_units':o['translation_units'],'definition_files':o['definition_files'],'actual_template_calls':o['actual_template_calls'],'actual_tu_evidence':{n:{k:v for k,v in x.items()if k!='actual_header_sha256'}for n,x in o['actual_tu_evidence'].items()}}
