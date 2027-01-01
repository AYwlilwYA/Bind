"""C11 exact external-definition source-set and finite typed callback values.
Official libclang C semantic cursors. No raw pointers, host, dynamic ABI grant.
One ordinary Bind sum+synthetic static match dispatcher for exact closed set.
"""
from clang_meta import *
from contextlib import ExitStack
from tempfile import TemporaryDirectory
import re,json,hashlib
ARGS[:]=['-x','c','-std=c11','-target','x86_64-linux-gnu','-nostdinc','-pedantic-errors']
SCHEMA='bind-c-closed-callback-project-v1';ORIGIN='bind-c-closed-callback-project-origin-v1'
DEF=fn('clang_isCursorDefinition',U,Cursor);LINK=fn('clang_getCursorLinkage',U,Cursor);STORAGE=fn('clang_Cursor_getStorageClass',U,Cursor);TLS=fn('clang_getCursorTLSKind',U,Cursor)
SIZE=fn('clang_Type_getSizeOf',C.c_longlong,Type);POINTER=fn('clang_getPointeeType',Type,Type);KIND=fn('clang_getTypeKindSpelling',CXString,U)
UNDER=fn('clang_getTypedefDeclUnderlyingType',Type,Cursor);DECL=fn('clang_getTypeDeclaration',Cursor,Type)
CONST=fn('clang_isConstQualifiedType',U,Type);VOL=fn('clang_isVolatileQualifiedType',U,Type);UNQUAL=fn('clang_getUnqualifiedType',Type,Type)
NARGS_T=fn('clang_getNumArgTypes',I,Type);ARG_T=fn('clang_getArgType',Type,Type,U);RET_T=fn('clang_getResultType',Type,Type);VAR=fn('clang_isFunctionTypeVariadic',U,Type);CONV=fn('clang_getFunctionTypeCallingConv',U,Type)
BIN=fn('clang_Cursor_getBinaryOpcode',U,Cursor);BINT=fn('clang_getBinaryOperatorKindSpelling',CXString,U);UN=fn('clang_getCursorUnaryOperatorKind',U,Cursor);UNT=fn('clang_getUnaryOperatorKindSpelling',CXString,U)
EVAL=fn('clang_Cursor_Evaluate',P,Cursor);E_KIND=fn('clang_EvalResult_getKind',I,P);E_I64=fn('clang_EvalResult_getAsLongLong',C.c_longlong,P);E_FREE=fn('clang_EvalResult_dispose',None,P)
class Refusal(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(ok,code,msg):
 if not ok:raise Refusal(code,msg)
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def h(x):return hashlib.sha256(x).hexdigest()
def dig(x):return h(can(x))
def k(c):return text(kindspell(c.kind))
def nm(c):return text(spell(c))
def uid(c):return text(usr(c))
def exact(t):return type_meta(t)['canonical']
def ident(s):need(isinstance(s,str)and re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,47}',s),'E_C_SCOPE','bounded ordinary nonreserved identifier');return s
def children(c):
 a=[]
 @Visit
 def f(v,p,_):a.append(v);return 1
 visit(c,f,None);return a
def refv(s):return {'op':'ref','id':s}
def const(v):return {'op':'const','value':v}
def end(v):return {'op':'end','value':v}
def cv(c):
 v=EVAL(c);need(bool(v),'E_C_TYPE','actual compiler integer evaluation')
 try:
  need(E_KIND(v)==1,'E_C_TYPE','integer constant');x=int(E_I64(v));need(-((1<<63)-1)<=x<1<<63,'E_C_UB','explicit signed long literal range');return x
 finally:E_FREE(v)
def read_set(p):
 p=Path(p);need(p.is_file()and not p.is_symlink(),'E_PIN','regular manifest');raw=p.read_bytes();need(len(raw)<=65536,'E_RESOURCE','bounded manifest')
 def pairs(xs):
  out={}
  for n,v in xs:need(n not in out,'E_INPUT','duplicate source-set member');out[n]=v
  return out
 try:m=json.loads(raw,object_pairs_hook=pairs)
 except ValueError as e:raise Refusal('E_INPUT','exact manifest JSON: '+str(e))from e
 need(isinstance(m,dict)and set(m)=={'schema','header','files','targets'}and m['schema']==SCHEMA and isinstance(m['header'],str)and re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,47}\.h',m['header'])and isinstance(m['files'],dict)and isinstance(m['targets'],list),'E_INPUT','exact closed C source set and explicit callback target set')
 header=m['header'];need(header in m['files']and 3<=len(m['files'])<=12 and 2<=len(m['targets'])<=16,'E_RESOURCE','one header, 2..11 TUs, bounded nonempty finite callback target set')
 ts=[ident(n)for n in m['targets']];need(len(ts)==len(set(ts)),'E_C_ID','distinct callback target names')
 files={}
 for n,s in sorted(m['files'].items()):
  need((n==header or re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,47}\.c',n))and isinstance(s,str)and re.fullmatch('[0-9a-f]{64}',s),'E_INPUT','exact member filename and SHA')
  f=p.parent/n;need(f.is_file()and not f.is_symlink()and f.resolve().parent==p.parent.resolve(),'E_PIN','regular exact contained member');b=f.read_bytes();need(len(b)<=131072 and h(b)==s,'E_PIN','source-set member hash differs')
  try:b.decode('utf8')
  except UnicodeError as e:raise Refusal('E_INPUT','UTF8 source required')from e
  tail=b
  if n!=header:
   pre=('#include "'+header+'"\n').encode();need(b.startswith(pre),'E_C_SCOPE','TU begins exact locked header include');tail=b[len(pre):]
  need(not any(v in tail for v in (b'#',b'\\',b'%:',b'\x00',b'\r',b'??/')),'E_C_SCOPE','no other macros/directives or escaped preprocessing')
  files[n]=b
 need(sum(map(len,files.values()))<=524288,'E_RESOURCE','bounded source set')
 return m,raw,files
class Import:
 def __init__(self,p,namespace,package,version,entry):
  self.p=Path(p);self.m,self.raw,self.files=read_set(p);self.ns=namespace;self.pkg=package;self.version=version;self.entry=ident(entry)
  need(re.fullmatch('[A-Za-z0-9_.-]{1,128}',namespace)and re.fullmatch('[A-Za-z][A-Za-z0-9_.-]{0,127}',package)and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,63}',version)and version.lower()not in ('latest','head','stable'),'E_INPUT','explicit fixed namespace/package/version')
  self.functions={};self.targets={};self.used=set();self.calls=[];self.callback_sites=[];self.edges={};self.arity=None
 def callback_arity(self,t):
  t=canonical(t);need(not CONST(t)and not VOL(t)and text(KIND(t.kind))=='Pointer'and SIZE(t)==8,'E_C_TYPE','exact LP64 function pointer type')
  q=canonical(POINTER(t));need(text(KIND(q.kind))=='FunctionProto'and CONV(q)==1 and not VAR(q)and 1<=NARGS_T(q)<=4,'E_C_ABI','fixed C calling convention callback prototype')
  a=NARGS_T(q);need(exact(RET_T(q))=='long'and SIZE(RET_T(q))==8 and all(exact(ARG_T(q,i))=='long'and SIZE(ARG_T(q,i))==8 for i in range(a)),'E_C_TYPE','exact callback signed long parameters/result')
  return a
 def type(self,t,view=False):
  q=canonical(t);need(not VOL(q)and(view or not CONST(q)),'E_C_TYPE','unqualified fixed values')
  if view:q=UNQUAL(q)
  if exact(q)=='long':
   need(SIZE(q)==8,'E_C_ABI','exact LP64 long');return 'i64'
  if self.arity is not None and text(KIND(q.kind))=='Pointer':
   need(self.callback_arity(q)==self.arity,'E_C_TYPE','exact one callback signature');return self.sum
  raise Refusal('E_C_TYPE','unsupported data/other pointer or scalar type '+exact(q))
 def fdesc(self,c):
  need(LINK(c)==4,'E_C_SCOPE','external closed-source function definition/prototype')
  u=uid(c);name=ident(nm(c));n=nargs(c);need(u and text(mangle(c))==name and 1<=n<=8,'E_C_ID','exact compiler C symbol and complete parameter list')
  ft=canonical(ctype(c));need(text(KIND(ft.kind))=='FunctionProto'and CONV(ft)==1 and not VAR(ft)and NARGS_T(ft)==n,'E_C_ABI','exact ordinary C calling convention and nonvariadic prototype')
  primary=[arg(c,i)for i in range(n)]
  ps=[{'id':'p'+str(i),'name':ident(nm(p)),'usr':uid(p),'type':self.type(ctype(p))}for i,p in enumerate(primary)]
  need(len({x['name']for x in ps})==len(ps),'E_C_ID','distinct parameter names')
  rt=self.type(result(c));sig={'params':[p['type']for p in ps],'returns':rt}
  return {'DefID':'c_callback_'+dig({'namespace':self.ns,'usr':u,'signature':sig}),'usr':u,'symbol':name,'mangled':name,'ports':ps,'returns':rt}
 def sig(self,f):return {k:v for k,v in f.items()if k!='ports'}|{'ports':[{k:v for k,v in p.items()if k!='usr'}for p in f['ports']]}
 def target(self,c,owner):
  u=uid(ref(c));f=self.targets.get(u);need(f is not None,'E_C_SCOPE','actual callback designator must be an explicitly locked target')
  self.used.add(u);self.callback_sites.append({'owner_DefID':owner['DefID'],'target_DefID':f['DefID'],'actual_target_usr':u,'case':f['tag']});self.edges[owner['DefID']].add(f['DefID'])
  return {'op':'variant','type':self.sum,'case':f['tag'],'value':const(None)},self.sum,False
 def expr(self,c,owner,depth=0):
  need(depth<=80,'E_RESOURCE','bounded AST expression depth');z=k(c);a=children(c)
  if z in ('UnexposedExpr','ParenExpr'):
   need(len(a)==1,'E_C_SCOPE','one transparent value wrapper')
   if z=='UnexposedExpr'and k(a[0])=='DeclRefExpr'and k(ref(a[0]))=='FunctionDecl':
    need(self.type(ctype(c),True)==self.sum,'E_C_TYPE','actual function-to-pointer decay');return self.target(a[0],owner)
   v,t,b=self.expr(a[0],owner,depth+1)
   need(exact(ctype(c))==exact(ctype(a[0])) or self.type(ctype(c),True)==t,'E_C_TYPE','no arbitrary implicit conversion');return v,t,b
  if z=='UnaryOperator':
   op=text(UNT(UN(c)));need(len(a)==1,'E_C_SCOPE','exact unary operand')
   if op=='&':
    need(k(a[0])=='DeclRefExpr'and k(ref(a[0]))=='FunctionDecl'and self.type(ctype(c),True)==self.sum,'E_C_SCOPE','only actual known function address; no data address');return self.target(a[0],owner)
   if op=='-'and k(a[0])=='IntegerLiteral':
    need(self.type(ctype(c),True)=='i64','E_C_TYPE','exact long literal');return const(cv(c)),'i64',False
   raise Refusal('E_C_SCOPE','unsupported unary operation '+op)
  if z=='DeclRefExpr':
   p=self.env.get(uid(ref(c)));need(p is not None and p['type']==self.type(ctype(c),True),'E_C_ID','exact initialized local/parameter reference');return refv(p['id']),p['type'],False
  if z=='IntegerLiteral':
   need(self.type(ctype(c),True)=='i64','E_C_TYPE','explicit long literal');return const(cv(c)),'i64',False
  if z=='BinaryOperator':
   op=text(BINT(BIN(c)));ops={'+':'add','-':'sub','*':'mul','<':'lt','<=':'le','>':'gt','>=':'ge','==':'eq','!=':'ne'};need(op in ops and len(a)==2,'E_C_SCOPE','exact signed-long arithmetic/comparison only')
   l,lt,lp=self.expr(a[0],owner,depth+1);r,rt,rp=self.expr(a[1],owner,depth+1);need(lt==rt=='i64','E_C_TYPE','scalar operands only; pointer equality is not admitted');need(not(lp and rp),'E_C_ORDER','competing potentially abrupt evaluations refused')
   t='i64'if op in ('+','-','*')else 'bool';need(exact(ctype(c))==('long'if t=='i64'else'int'),'E_C_TYPE','actual C comparison int used only as bool control');return {'op':'prim','name':ops[op],'args':[l,r]},t,lp or rp or t=='i64'
  if z=='CallExpr':
   q=ref(c);u=uid(q)
   if k(q)=='FunctionDecl'and u in self.functions:
    d=self.functions[u];n=nargs(c);need(n==len(d['ports']),'E_C_TYPE','exact source call prototype')
    vals=[self.expr(arg(c,i),owner,depth+1)for i in range(n)];need([x[1]for x in vals]==[p['type']for p in d['ports']]and self.type(ctype(c),True)==d['returns'],'E_C_TYPE','exact formal/actual C call port types')
    args=[{'port':p['id'],'value':v[0]}for p,v in zip(d['ports'],vals)];rt=d['returns'];target=d['DefID'];self.calls.append({'owner_DefID':owner['DefID'],'target_DefID':target,'actual_target_usr':u,'ordered_ports':[p['port']for p in args],'kind':'direct'})
   elif k(q)in ('ParmDecl','VarDecl')and u in self.env:
    p=self.env[u];need(p['type']==self.sum and nargs(c)==self.arity and self.type(ctype(c),True)=='i64','E_C_TYPE','actual exact initialized pointer binding and signature');need(a and uid(ref(a[0]))==u,'E_C_ID','actual indirect callee reference')
    vals=[self.expr(arg(c,i),owner,depth+1)for i in range(self.arity)];need(all(v[1]=='i64'for v in vals),'E_C_TYPE','callback exact positional signed long arguments')
    args=[{'port':'p0','value':refv(p['id'])}]+[{'port':'p'+str(i+1),'value':v[0]}for i,v in enumerate(vals)];rt='i64';target=self.dispatch;self.calls.append({'owner_DefID':owner['DefID'],'target_DefID':target,'actual_pointer_binding':p['id'],'actual_pointer_type':exact(ctype(q)),'ordered_ports':[p['port']for p in args],'kind':'closed_indirect'})
   else:raise Refusal('E_C_SCOPE','unknown or nonlocal callback/direct target')
   need(sum(v[2]for v in vals)<=1,'E_C_ORDER','competing potentially abrupt C call operands');self.edges[owner['DefID']].add(target);return {'op':'call','target':target,'args':args},rt,True
  raise Refusal('E_C_SCOPE','unsupported official C expression '+z)
 def body(self,c,f):
  self.env={p['usr']:p for p in f['ports']};labels={p['name']for p in f['ports']};ls=[];out=[];mutable=set();rebound=set();rebound_callbacks=set()
  a=children(c);bs=[x for x in a if k(x)=='CompoundStmt'];need(len(bs)==1 and all(k(x)in ('ParmDecl','TypeRef','CompoundStmt')for x in a),'E_C_SCOPE','one complete function body')
  st=children(bs[0]);need(st and len(st)<=80 and k(st[-1])=='ReturnStmt','E_C_SCOPE','ordered locals/control plus final return')
  control_count=0
  def ret(x):
   a=children(x);need(k(x)=='ReturnStmt'and len(a)==1,'E_C_SCOPE','complete typed return');v,t,_=self.expr(a[0],f);need(t==f['returns'],'E_C_TYPE','exact C return type');return end(v)
  def assignment(x):
   nonlocal control_count
   control_count+=1;need(control_count<=512,'E_RESOURCE','bounded actual scalar assignment/control statements')
   a=children(x);need(k(x)=='BinaryOperator'and text(BINT(BIN(x)))=='=' and len(a)==2 and k(a[0])=='DeclRefExpr','E_C_SCOPE','exact plain assignment to a direct initialized local only')
   u=uid(ref(a[0]));p=self.env.get(u);need(p and u in mutable and p['type']in ('i64',self.sum)and self.type(ctype(a[0]),True)==p['type'] and not CONST(canonical(ctype(ref(a[0]))))and not VOL(canonical(ctype(ref(a[0])))),'E_C_SCOPE','only already initialized mutable automatic signed-long or exact closed callback local; no parameter/data pointer assignment')
   v,t,_=self.expr(a[1],f);need(t==p['type']and self.type(ctype(x),True)==p['type'],'E_C_TYPE','exact same scalar or finite callback assignment type')
   (rebound if p['type']=='i64'else rebound_callbacks).add(p['id']);return {'op':'bind','target':p['id'],'value':v}
  def block(q,depth):
   need(depth<=16 and k(q)=='CompoundStmt','E_C_SCOPE','explicit bounded compound control block');a=children(q);need(a,'E_C_SCOPE','nonempty compound control block')
   out=[]
   for x in a:
    if k(x)=='IfStmt':out.append(conditional(x,depth+1))
    else:out.append(assignment(x))
   return out
  def conditional(x,depth=0):
   nonlocal control_count
   control_count+=1;need(depth<=16 and control_count<=512,'E_RESOURCE','bounded nested C conditional statements')
   a=children(x);need(len(a)in (2,3),'E_C_SCOPE','explicit C if and optional compound else')
   v,t,_=self.expr(a[0],f);need(t=='bool','E_C_TYPE','explicit comparison control only')
   if len(a)==2 and k(a[1])=='ReturnStmt':return {'op':'activate','mode':'once','cond':v,'body':[ret(a[1])],'else':[]}
   need(k(a[1])=='CompoundStmt'and(len(a)==2 or k(a[2])=='CompoundStmt'),'E_C_SCOPE','new branch requires compound scalar assignment/control blocks; old single early return retained')
   return {'op':'activate','mode':'once','cond':v,'body':block(a[1],depth+1),'else':block(a[2],depth+1)if len(a)==3 else[]}
  for x in st[:-1]:
   a=children(x)
   if k(x)=='DeclStmt':
    need(len(a)==1 and k(a[0])=='VarDecl','E_C_SCOPE','single initialized local');v=a[0];need(STORAGE(v)==1 and TLS(v)==0,'E_C_SCOPE','ordinary automatic initialized local only, no static/extern/thread storage');u=uid(v);name=ident(nm(v));t=self.type(ctype(v),True);parts=[y for y in children(v)if k(y)!='TypeRef'];need(u and u not in self.env and name not in labels and len(parts)==1,'E_C_SCOPE','unique local initialized once; no alias escape')
    e,et,_=self.expr(parts[0],f);need(t==et,'E_C_TYPE','exact local type');p={'id':'l'+str(len(ls)),'name':name,'type':t};self.env[u]=p;ls.append(p);labels.add(name);out.append({'op':'bind','target':p['id'],'value':e})
    if t in ('i64',self.sum)and not CONST(canonical(ctype(v)))and not VOL(canonical(ctype(v))):mutable.add(u)
   elif k(x)=='IfStmt':out.append(conditional(x))
   elif k(x)=='BinaryOperator':out.append(assignment(x))
   else:raise Refusal('E_C_SCOPE','no pointer assignment/loop/unknown operations: '+k(x))
  out.append(ret(st[-1]));f['locals']=ls
  if rebound:f['rebound_scalar_locals']=sorted(rebound)
  if rebound_callbacks:f['rebound_callback_locals']=sorted(rebound_callbacks)
  return {'params':{p['id']:p['type']for p in f['ports']},'returns':f['returns'],'body':out}
 def run(self):
  header=self.m['header'];units=sorted(n for n in self.files if n!=header);owners={};defs={};header_meta=None;typedef=None;ev={}
  with ExitStack()as stack:
   base=Path(stack.enter_context(TemporaryDirectory(prefix='bind-c-callback-project-'))).resolve()
   for n,b in self.files.items():(base/n).write_bytes(b)
   hp=str(base/header)
   for unit in units:
    tr=stack.enter_context(Translation(base/unit));lock=tr.include_lock([base/header]);need(set(lock)=={hp}and lock[hp]['sha256']==self.m['files'][header],'E_PIN','actual single exact locked header')
    ts=[];ps=[];fs=[]
    for c in children(root(tr.tu)):
     path=location(c)['path'];need(path in (hp,str(base/unit)),'E_C_SCOPE','exact local reviewed declaration ownership')
     if path==hp and k(c)=='TypedefDecl':ts.append(c)
     elif path==hp and k(c)=='FunctionDecl'and not DEF(c):ps.append(c)
     elif path!=hp and k(c)=='FunctionDecl'and DEF(c):fs.append(c)
     else:raise Refusal('E_C_SCOPE','only one callback typedef, header prototypes and complete TU function definitions')
    need(len(ts)==1 and ps and fs,'E_C_SCOPE','one actual callback typedef and nonempty TUs')
    q=ts[0];arity=self.callback_arity(UNDER(q));td={'name':ident(nm(q)),'usr':uid(q),'canonical':exact(UNDER(q)),'arity':arity}
    if self.arity is None:
     self.arity=arity;typedef=td
     # Tags keyed to exact declared external symbol + compiler USR of each
     # manifest-bound target; actual target type checked after prototypes.
     tags={n:'Callback_'+dig({'namespace':self.ns,'package':self.pkg,'version':self.version,'usr':uid(next(c for c in ps if nm(c)==n))})[:32] for n in self.m['targets'] if any(nm(c)==n for c in ps)}
     need(set(tags)==set(self.m['targets']) and len(set(tags.values()))==len(tags),'E_C_ID','every closed target must have actual unique header prototype');self.tags=tags;self.sum={'sum':{tag:'unit'for tag in tags.values()}}
    need(td==typedef,'E_C_TYPE','exact actual shared callback typedef')
    proto=[self.fdesc(c)for c in ps];meta=[self.sig(x)for x in proto]
    if header_meta is None:header_meta=meta
    need(meta==header_meta,'E_C_ID','actual shared header prototype identity/order differs')
    for c in fs:
     d=self.fdesc(c);u=d['usr'];need(u not in defs and self.sig(d)in header_meta,'E_C_ID','one exact function definition per actual header prototype');defs[u]=c;owners[u]=unit;self.functions[u]=d
    ev[unit]={'actual_header_sha256':lock[hp]['sha256'],'actual_prototype_usrs':[x['usr']for x in proto],'actual_definition_usrs':[uid(c)for c in fs]}
   need(set(defs)=={x['usr']for x in header_meta}and len(defs)<=128,'E_C_ID','complete exact closed external definition set')
   byname={f['symbol']:f for f in self.functions.values()};entry=byname.get(self.entry);need(entry and entry['returns']=='i64'and all(p['type']=='i64'for p in entry['ports']),'E_C_SCOPE','scalar-only public entry; no input/output callback capability')
   for n in self.m['targets']:
    f=byname[n];need(f!=entry and f['returns']=='i64'and [p['type']for p in f['ports']]==['i64']*self.arity,'E_C_TYPE','exact manifest target signature');self.targets[f['usr']]={**f,'tag':self.tags[n]}
   self.dispatch='c_callback_dispatch_'+dig({'namespace':self.ns,'signature':typedef['canonical'],'targets':sorted(x['DefID']for x in self.targets.values())});self.edges={x['DefID']:set()for x in self.functions.values()};self.edges[self.dispatch]={x['DefID']for x in self.targets.values()}
   out={self.functions[u]['DefID']:self.body(c,self.functions[u])for u,c in defs.items()}
   need(self.used==set(self.targets)and any(x['kind']=='closed_indirect'for x in self.calls),'E_C_SCOPE','exact closed target set must be positively used and actually indirectly called')
   out[self.dispatch]=dispatch_def(self.sum,self.arity,list(self.targets.values()))
  need(read_set(self.p)==(self.m,self.raw,self.files),'E_PIN','actual source set changed')
  active=set();seen=set()
  def visitf(f):
   need(f not in active,'E_C_SCOPE','recursive callback/direct activation not supported')
   if f in seen:return
   active.add(f)
   for g in self.edges[f]:visitf(g)
   active.remove(f);seen.add(f)
  for f in out:visitf(f)
  wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':self.pkg,'version':self.version,'def':entry['DefID']},'packages':[{'id':self.pkg,'version':self.version,'exports':[entry['DefID']],'defs':out}],'types':{},'role_scope':[]}
  o={'schema':ORIGIN,'actual_libclang_sha256':LIB_SHA,'actual_libclang_version':text(version()),'source_files_sha256':self.m['files'],'source_raw_sha256':h(self.raw),'header':header,'translation_units':units,'actual_tu_evidence':ev,'definition_files':{self.functions[u]['DefID']:n for u,n in owners.items()},'foreign_namespace':self.ns,'source_abi':'lp64-signed-char','source_dialect':'c11','entry_symbol':self.entry,'typedef':typedef,'targets':list(self.targets.values()),'functions':list(self.functions.values()),'calls':self.calls,'callback_sites':self.callback_sites,'dispatch_DefID':self.dispatch,'callback_type':self.sum,'ordinary_compatibility_source_sha256':dig(wire),'scope':'closed finite C function-designator target identities; managed sum and static exact dispatch, not raw function pointer ABI'}
  return wire,o
def dispatch_def(s,arity,targets):
 return {'params':{'p0':s,**{'p'+str(i+1):'i64'for i in range(arity)}},'returns':'i64','body':[{'op':'match','value':refv('p0'),'cases':{f['tag']:{'body':[end({'op':'call','target':f['DefID'],'args':[{'port':p['id'],'value':refv('p'+str(i+1))}for i,p in enumerate(f['ports'])]})]}for f in targets}}]}
def identity(o):
 return {'header':o['header'],'translation_units':o['translation_units'],'definition_files':o['definition_files'],'typedef':o['typedef'],'callback_type':o['callback_type'],'dispatch_DefID':o['dispatch_DefID'],'targets':[{k:v for k,v in f.items()if k!='ports'}|{'ports':[{k:v for k,v in p.items()if k!='usr'}for p in f['ports']]}for f in o['targets']],'functions':[{k:v for k,v in f.items()if k!='ports'}|{'ports':[{k:v for k,v in p.items()if k!='usr'}for p in f['ports']]}for f in o['functions']],'actual_tu_evidence':{n:{k:v for k,v in x.items()if k!='actual_header_sha256'}for n,x in o['actual_tu_evidence'].items()}}
def emit(w,o):
 s=o['callback_type'];arity=o['typedef']['arity'];targets=o['targets'];dispatch=o['dispatch_DefID'];defs={f['DefID']:f for f in o['functions']};tags={t['tag']:t for t in targets}
 need(w['types']=={}and w['role_scope']==[]and len(w['packages'])==1,'E_C_SCOPE','exact ordinary closed source')
 pkg=w['packages'][0];d=pkg['defs'];need(set(pkg)=={'id','version','exports','defs'}and set(d)==set(defs)|{dispatch}and d[dispatch]==dispatch_def(s,arity,targets),'E_C_SCOPE','generated exact closed dispatch must remain derived, not independently editable')
 entry=next(x for x in defs.values()if x['symbol']==o['entry_symbol']);need(w['entry']=={'package':pkg['id'],'version':pkg['version'],'def':entry['DefID']}and pkg['exports']==[entry['DefID']],'E_C_SCOPE','exact closed scalar entry')
 typedef=ident(o['typedef']['name'])
 def ty(t):
  need(t=='i64'or t==s,'E_C_TYPE','exact foreign scalar or callback type')
  return 'long'if t=='i64'else typedef
 def symbol(f):return ident(f['symbol'])
 def signature(f):return ty(f['returns'])+' '+symbol(f)+'('+', '.join(ty(p['type'])+' '+ident(p['name'])for p in f['ports'])+')'
 def expr(x,desc,depth=0):
  need(depth<=80,'E_RESOURCE','bounded expression')
  op=x.get('op')
  if op=='ref':
   names={p['id']:p['name']for p in [*desc['ports'],*desc['locals']]};need(x['id']in names,'E_C_ID','exact original parameter/local binding');return ident(names[x['id']])
  if op=='const':
   v=x['value'];need(type(v)is int and -((1<<63)-1)<=v<1<<63,'E_C_TYPE','explicit signed long constant only');return str(v)+'L'
  if op=='variant':
   need(x['type']==s and x['case']in tags and x['value']==const(None),'E_C_TYPE','exact known callback target identity and unit payload');return '&'+symbol(tags[x['case']])
  if op=='call':
   target=x['target'];a=x['args']
   if target==dispatch:
    need([r['port']for r in a]==['p'+str(i)for i in range(arity+1)]and a[0]['value'].get('op')=='ref','E_C_ORDER','exact closed callback binding and positional evaluation order')
    return expr(a[0]['value'],desc,depth+1)+'('+', '.join(expr(r['value'],desc,depth+1)for r in a[1:])+')'
   need(target in defs and [r['port']for r in a]==[p['id']for p in defs[target]['ports']],'E_C_ORDER','exact direct target and positional argument order')
   return symbol(defs[target])+'('+', '.join(expr(r['value'],desc,depth+1)for r in a)+')'
  if op=='prim':
   ops={'add':'+','sub':'-','mul':'*','lt':'<','le':'<=','gt':'>','ge':'>=','eq':'==','ne':'!='};need(x['name']in ops and len(x['args'])==2,'E_C_SCOPE','exact original scalar primitive');return '('+expr(x['args'][0],desc,depth+1)+' '+ops[x['name']]+' '+expr(x['args'][1],desc,depth+1)+')'
  raise Refusal('E_C_SCOPE','unsupported current graph operation '+str(op))
 header=['typedef long (*'+typedef+')('+', '.join('long'for i in range(arity))+');'];units={n:['#include "'+o['header']+'"','']for n in o['translation_units']}
 protos={f['usr']:signature(f)+';'for f in defs.values()};order=o['actual_tu_evidence'][o['translation_units'][0]]['actual_prototype_usrs'];need(len(order)==len(protos)and set(order)==set(protos)and all(x['actual_prototype_usrs']==order for x in o['actual_tu_evidence'].values()),'E_C_ID','exact header prototype identities/order')
 header += [protos[u]for u in order]
 for f in o['functions']:
  z=d[f['DefID']];need(z['params']=={p['id']:p['type']for p in f['ports']}and z['returns']==f['returns'],'E_C_TYPE','original exact signature');st=z['body'];need(st and st[-1].get('op')=='end','E_C_SCOPE','exact final return')
  ls={p['id']:p for p in f['locals']};seen=set();rebound=set();allowed_scalar=set(f.get('rebound_scalar_locals',[]));allowed_callbacks=set(f.get('rebound_callback_locals',[]));allowed=allowed_scalar|allowed_callbacks
  need(not allowed_scalar&allowed_callbacks and allowed<=set(ls)and all(ls[n]['type']=='i64'for n in allowed_scalar)and all(ls[n]['type']==s for n in allowed_callbacks),'E_C_SCOPE','exact original mutable scalar and closed callback local sets')
  def ret(x):
   need(x.get('op')=='end','E_C_SCOPE','exact complete return');return 'return '+expr(x['value'],f)+';'
  reverse_count=0
  def block(seq,depth=1,top=False):
   nonlocal reverse_count
   need(depth<=17,'E_RESOURCE','bounded reverse compound blocks');stm=[];pre='  '*depth
   for x in seq:
    reverse_count+=1;need(reverse_count<=592,'E_RESOURCE','bounded reverse control/local statements')
    op=x.get('op')
    if op=='bind':
     p=ls.get(x['target']);need(p,'E_C_ID','exact original local identity')
     if p['id']in seen:
      need((p['id']in allowed_scalar and p['type']=='i64')or(p['id']in allowed_callbacks and p['type']==s),'E_C_SCOPE','only original rebound scalar or exact closed callback local');rebound.add(p['id']);stm.append(pre+ident(p['name'])+' = '+expr(x['value'],f)+';')
     else:
      need(top,'E_C_SCOPE','no new lexical declaration inside compound assignment block');seen.add(p['id']);stm.append(pre+ty(p['type'])+' '+ident(p['name'])+' = '+expr(x['value'],f)+';')
    elif op=='activate':
     need(x['mode']=='once'and x['body'],'E_C_SCOPE','exact structured once branch')
     if len(x['body'])==1 and x['body'][0].get('op')=='end'and x['else']==[]:
      stm.append(pre+'if ('+expr(x['cond'],f)+') '+ret(x['body'][0]))
     else:
      stm.append(pre+'if ('+expr(x['cond'],f)+') {');stm+=block(x['body'],depth+1);stm.append(pre+'}')
      if x['else']:stm[-1]+=' else {';stm+=block(x['else'],depth+1);stm.append(pre+'}')
    else:raise Refusal('E_C_SCOPE','unsupported current compound control/body')
   return stm
  stm=block(st[:-1],top=True)
  need(seen==set(ls)and rebound==allowed,'E_C_ID','exact original local and rebound set');stm.append('  '+ret(st[-1]));units[o['definition_files'][f['DefID']]] += [signature(f)+' {',*stm,'}','']
 return {o['header']:('\n'.join(header)+'\n').encode(),**{n:('\n'.join(v)+'\n').encode()for n,v in units.items()}}
