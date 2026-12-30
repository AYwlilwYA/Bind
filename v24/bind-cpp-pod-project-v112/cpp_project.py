"""Bounded explicit C++20 source set, official libclang semantic cursors.
No syntax parser, foreign action, raw address ABI, macros or external headers.
"""
from pod_bridge import *
from scalar_control import lower_body
from contextlib import ExitStack
from tempfile import TemporaryDirectory
SCHEMA='bind-cpp-pod-project-v1'
ORIGIN='bind-cpp-pod-project-origin-v1'
LINKAGE=fn('clang_getCursorLinkage',U,Cursor)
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
  self.roles={};self.fields={};self.funcs={};self.calls=[];self.uses=[];self.locals={};self.Q=package+'@'+version+'::'
 def run(self):
  header=self.m['header'];units=sorted(n for n in self.files if n!=header)
  decls=None;header_meta=None;funcs={};owners={};tu_evidence={}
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
    hs=[];ps=[];fs=[]
    def walk(c):
     for ch in kids(c):
      path=location(ch)['path'];need(path in (header_path,str(base/unit)),'E_CPP_SCOPE','exact source-set declaration ownership');kind=k(ch)
      if kind=='Namespace':ident(name(ch));walk(ch);continue
      if path==header_path:
       if kind=='StructDecl'and DEF(ch):hs.append(ch)
       elif kind=='FunctionDecl'and not DEF(ch):ps.append(ch)
       else:raise Refusal('E_CPP_SCOPE','shared header only complete POD types and prototypes')
      else:
       need(kind=='FunctionDecl'and DEF(ch),'E_CPP_SCOPE','TU only complete external free-function definitions');fs.append(ch)
    walk(root(t.tu))
    sig=(tuple(struct_sig(c)for c in hs),tuple(function_sig(c)for c in ps))
    if header_meta is None:header_meta=sig;decls=hs
    need(sig==header_meta and ps and fs,'E_CPP_SCOPE','same exact compiler declarations from shared header and nonempty TU')
    if not hs:
     for c in ps+fs:
      need(all(all(k(x)in ('TypeRef','NamespaceRef')for x in kids(arg(c,i)))for i in range(nargs(c))),'E_CPP_SCOPE','ordinary scalar explicit parameters; no hidden defaults')
    for c in fs:
     f=function_sig(c);u=f[0];need(u not in funcs and f in sig[1],'E_CPP_ID','one exact external definition matching actual header prototype');funcs[u]=c;owners[u]=unit
    tu_evidence[unit]={'actual_header_sha256':lock[header_path]['sha256'],'actual_definition_usrs':[identity(c)for c in fs],'actual_prototype_usrs':[identity(c)for c in ps]}
   need(len(funcs)==len(header_meta[1]) and set(funcs)=={x[0]for x in header_meta[1]},'E_CPP_ID','every exact prototype has one source-set definition')
   self.ordinary_control=not decls
   if self.ordinary_control:
    for tu in funcs.values():
     need(all(all(k(x)in ('TypeRef','NamespaceRef')for x in kids(arg(tu,i)))for i in range(nargs(tu))),'E_CPP_SCOPE','ordinary scalar explicit parameters; no hidden defaults')
   def uses_member_range(c):
    todo=[c];count=0
    while todo:
     z=todo.pop();a=kids(z);count+=1
     need(count<=32768,'E_RESOURCE','bounded actual function AST discovery')
     if k(z)=='CXXForRangeStmt'and len(a)==3 and k(a[1])=='MemberRefExpr':return True
     if k(z)=='ForStmt':return True
     todo.extend(a)
    return False
   self.role_control=bool(decls)and any(uses_member_range(c)for c in funcs.values())
   if self.role_control:
    for c in (*funcs.values(),*ps):
     need(all(all(k(x)in ('TypeRef','NamespaceRef')for x in kids(arg(c,i)))for i in range(nargs(c))),'E_CPP_SCOPE','explicit by-value parameters; no hidden defaults')
   self.decls=decls+list(funcs.values());need(len(self.decls)<=256,'E_RESOURCE','bounded source-set declarations');self.describe()
   ds={self.funcs[u]['DefID']:(lower_body(self,c,self.role_control)if self.ordinary_control or self.role_control else self.body(c))for u,c in funcs.items()}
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
  wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':self.pkg,'version':self.version,'def':e['DefID']},'packages':[{'id':self.pkg,'version':self.version,'exports':sorted(ds),'defs':ds}],'types':types,'role_scope':[]if self.ordinary_control else sorted(self.Q+f for f in ds)}
  definition_files={self.funcs[u]['DefID']:n for u,n in owners.items()}
  o={'schema':ORIGIN,'actual_libclang_sha256':LIB_SHA,'actual_libclang_version':text(version()),'source_raw_sha256':hashlib.sha256(self.raw).hexdigest(),'source_files_sha256':self.m['files'],'header':header,'translation_units':units,'definition_files':definition_files,'actual_tu_evidence':tu_evidence,'foreign_namespace':self.ns,'source_dialect':'c++20','source_abi':'lp64-value-only','entry_symbol':self.entrysym,'roles':list(self.roles.values()),'functions':list(self.funcs.values()),'calls':self.calls,'field_references':self.uses,'ordinary_compatibility_source_sha256':dig(wire),'scope':('separate actual translation units with exactly one shared locked header, ordinary scalar locals and const fixed-array range traversal; no nominal-role loop, references, pointers, macros, addresses or host ABI' if self.ordinary_control else 'separate actual translation units with exactly one shared locked header, immutable value POD; no macros, addresses or host ABI')}
  if self.role_control:
   o['role_control_scope']='standard-0.1-workbench-direct-role-control'
   o['scope']='separate actual translation units with exactly one shared locked header, immutable nominal POD values and by-value fixed scalar-array member range traversal, scalar local control; no pointers, references, macros, addresses or host ABI'
  if any(f.get('indexed_ranges')for f in self.funcs.values()):o['scope']='separate actual translation units, exact immutable nominal POD or scalar values, bounded indexed for with proved fixed member array extents, existing scalar local control; no arbitrary pointer/alias or host ABI'
  return wire,o
def project_identity(o):
 return {**identity_contract(o),**({'role_control_scope':o['role_control_scope']}if 'role_control_scope'in o else {}),'header':o['header'],'translation_units':o['translation_units'],'definition_files':o['definition_files'],'actual_tu_evidence':{n:{k:v for k,v in x.items()if k!='actual_header_sha256'}for n,x in o['actual_tu_evidence'].items()}}
