"""C11 closed structured switch source-set via actual libclang AST.
No arbitrary jump, loop-entry case, raw pointer, host or C grammar parser.
"""
from clang_meta import *
from contextlib import ExitStack
from tempfile import TemporaryDirectory
import re,json,hashlib
ARGS[:]=['-x','c','-std=c11','-target','x86_64-linux-gnu','-nostdinc','-pedantic-errors']
SCHEMA='bind-c-structured-switch-project-v1';ORIGIN='bind-c-structured-switch-project-origin-v1'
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
 need(isinstance(m,dict)and set(m)=={'schema','header','files'}and m['schema']==SCHEMA and isinstance(m['header'],str)and re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,47}\.h',m['header'])and isinstance(m['files'],dict),'E_INPUT','exact closed C switch source set')
 header=m['header'];need(header in m['files']and 2<=len(m['files'])<=12,'E_RESOURCE','one header, 1..11 TUs')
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
def prim(n,*a):return {'op':'prim','name':n,'args':list(a)}
def bind(i,v):return {'op':'bind','target':i,'value':v}
def activate(c,body):return {'op':'activate','mode':'once','cond':c,'body':body,'else':[]}
class Import:
 def __init__(self,p,namespace,package,version,entry):
  self.p=Path(p);self.m,self.raw,self.files=read_set(p);self.ns=namespace;self.pkg=package;self.version=version;self.entry=ident(entry)
  need(re.fullmatch('[A-Za-z0-9_.-]{1,128}',namespace)and re.fullmatch('[A-Za-z][A-Za-z0-9_.-]{0,127}',package)and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,63}',version)and version.lower()not in ('latest','head','stable'),'E_INPUT','explicit fixed namespace/package/version')
  self.functions={};self.calls=[];self.edges={}
 def type(self,t,view=False):
  q=canonical(t);need(not VOL(q)and(view or not CONST(q)),'E_C_TYPE','unqualified signed long values')
  if view:q=UNQUAL(q)
  need(exact(q)=='long'and SIZE(q)==8,'E_C_TYPE','exact LP64 signed long only');return 'i64'
 def fdesc(self,c):
  need(LINK(c)==4,'E_C_SCOPE','external closed-source function')
  u=uid(c);name=ident(nm(c));n=nargs(c);need(u and text(mangle(c))==name and 1<=n<=8,'E_C_ID','exact actual C symbol and complete formal list')
  ft=canonical(ctype(c));need(text(KIND(ft.kind))=='FunctionProto'and CONV(ft)==1 and not VAR(ft)and NARGS_T(ft)==n,'E_C_ABI','exact ordinary C calling convention and nonvariadic prototype')
  ps=[{'id':'p'+str(i),'name':ident(nm(arg(c,i))),'usr':uid(arg(c,i)),'type':self.type(ctype(arg(c,i)))}for i in range(n)]
  need(len({p['name']for p in ps})==len(ps),'E_C_ID','distinct parameter names')
  rt=self.type(result(c));sig={'params':[p['type']for p in ps],'returns':rt}
  return {'DefID':'c_switch_'+dig({'namespace':self.ns,'usr':u,'signature':sig}),'usr':u,'symbol':name,'ports':ps,'returns':rt}
 def sig(self,f):return {k:v for k,v in f.items()if k!='ports'}|{'ports':[{k:v for k,v in p.items()if k!='usr'}for p in f['ports']]}
 def expr(self,c,f,depth=0):
  need(depth<=80,'E_RESOURCE','bounded expression');z=k(c);a=children(c)
  if z in ('UnexposedExpr','ParenExpr'):
   need(len(a)==1,'E_C_SCOPE','one transparent expression wrapper');v,t,b=self.expr(a[0],f,depth+1);need(exact(ctype(c))==exact(ctype(a[0])) or self.type(ctype(c),True)==t,'E_C_TYPE','no arbitrary implicit conversion');return v,t,b
  if z=='DeclRefExpr':
   p=self.env.get(uid(ref(c)));need(p is not None and self.type(ctype(c),True)==p['type'],'E_C_ID','exact initialized local/param');return refv(p['id']),p['type'],False
  if z=='IntegerLiteral' or z=='UnaryOperator'and text(UNT(UN(c)))=='-'and len(a)==1 and k(a[0])=='IntegerLiteral':
   need(self.type(ctype(c),True)=='i64','E_C_TYPE','explicit signed-long literal');return const(cv(c)),'i64',False
  if z=='UnaryOperator' and text(UNT(UN(c)))=='!':
   need(len(a)==1 and exact(ctype(c))=='int','E_C_TYPE','actual C logical not')
   v,t,abrupt=self.expr(a[0],f,depth+1);need(t=='bool','E_C_TYPE','explicit comparison/logical control operand')
   return prim('not',v),'bool',abrupt
  if z=='BinaryOperator' and text(BINT(BIN(c))) in ('&&','||'):
   op=text(BINT(BIN(c)));need(len(a)==2 and exact(ctype(c))=='int','E_C_TYPE','actual C logical short circuit')
   l,lt,lp=self.expr(a[0],f,depth+1);r,rt,rp=self.expr(a[1],f,depth+1)
   need(lt==rt=='bool','E_C_TYPE','explicit comparison/logical control operands')
   return prim('and' if op=='&&' else 'or',l,r),'bool',lp or rp
  if z=='BinaryOperator':
   op=text(BINT(BIN(c)));ops={'+':'add','-':'sub','*':'mul','/':'div','%':'mod','<':'lt','<=':'le','>':'gt','>=':'ge','==':'eq','!=':'ne'}
   need(op in ops and len(a)==2,'E_C_SCOPE','ordinary checked signed-long arithmetic/comparison')
   l,lt,lp=self.expr(a[0],f,depth+1);r,rt,rp=self.expr(a[1],f,depth+1);need(lt==rt=='i64','E_C_TYPE','scalar operands only');need(not(lp and rp),'E_C_ORDER','competing potentially abrupt C operand evaluations refused')
   if op=='%':need(r.get('op')=='const'and r['value']>0,'E_C_UB','signed remainder requires positive literal divisor to avoid MIN/-1 domain mismatch')
   t='i64'if op in ('+','-','*','/','%')else'bool';need(exact(ctype(c))==('long'if t=='i64'else'int'),'E_C_TYPE','actual C comparison int only bool control')
   return prim(ops[op],l,r),t,lp or rp or t=='i64'
  if z=='CallExpr':
   q=ref(c);u=uid(q);need(k(q)=='FunctionDecl'and u in self.functions,'E_C_SCOPE','actual known direct external source call')
   d=self.functions[u];n=nargs(c);need(n==len(d['ports']),'E_C_TYPE','exact source call arity');vs=[self.expr(arg(c,i),f,depth+1)for i in range(n)]
   need(all(x[1]=='i64'for x in vs)and self.type(ctype(c),True)=='i64','E_C_TYPE','exact scalar port types');need(sum(v[2]for v in vs)<=1,'E_C_ORDER','competing potentially abrupt call operands')
   self.calls.append({'owner_DefID':f['DefID'],'callee_DefID':d['DefID'],'actual_callee_usr':u,'ordered_ports':[p['id']for p in d['ports']]});self.edges[f['DefID']].add(d['DefID'])
   return {'op':'call','target':d['DefID'],'args':[{'port':p['id'],'value':v[0]}for p,v in zip(d['ports'],vs)]},'i64',True
  raise Refusal('E_C_SCOPE','unsupported official scalar C expression '+z)
 def assign(self,x,f):
  a=children(x);need(k(x)=='BinaryOperator'and text(BINT(BIN(x)))=='='and len(a)==2 and k(a[0])=='DeclRefExpr','E_C_SCOPE','ordinary assignment to a predeclared scalar local')
  p=self.env.get(uid(ref(a[0])));need(p and p.get('mutable'),'E_C_SCOPE','only initialized mutable local assign, no parameter/pointer/global')
  v,t,_=self.expr(a[1],f);need(t==p['type'],'E_C_TYPE','exact scalar assignment');return bind(p['id'],v)
 def ret(self,x,f):
  a=children(x);need(k(x)=='ReturnStmt'and len(a)==1,'E_C_SCOPE','complete scalar return');v,t,_=self.expr(a[0],f);need(t=='i64','E_C_TYPE','exact scalar return');return end(v)
 def switch(self,c,f,index):
  a=children(c);need(len(a)==2 and k(a[1])=='CompoundStmt','E_C_SWITCH','ordinary switch with direct ordered compound labels')
  sel,t,_=self.expr(a[0],f);need(t=='i64','E_C_TYPE','exact scalar selector')
  arms=[]
  def label(x):
   z=k(x);cc=children(x)
   if z=='CaseStmt':
    need(len(cc)==2,'E_C_SWITCH','exact actual constant case label')
    effective=cc[0];q=effective
    # Clang represents ordinary unsuffixed int labels in a long switch as
    # an actual integral promotion wrapper. Admit only exact value-preserving
    # signed int -> long here (not implicit arithmetic in ordinary expressions).
    if k(q)=='UnexposedExpr':
     inner=children(q);need(len(inner)==1 and exact(ctype(q))=='long'and exact(ctype(inner[0]))=='int','E_C_SWITCH','exact compiler signed case conversion')
     q=inner[0]
    need(k(q)in ('IntegerLiteral','UnaryOperator')and exact(ctype(q))in ('long','int'),'E_C_SWITCH','explicit signed case literal only')
    if k(q)=='UnaryOperator':need(text(UNT(UN(q)))=='-'and len(children(q))==1 and k(children(q)[0])=='IntegerLiteral','E_C_SWITCH','explicit signed case literal')
    v=cv(effective);need(v==cv(q),'E_C_SWITCH','actual compiler case label conversion preserves signed value');arms.append({'kind':'case','value':v,'nodes':[]});tail=cc[1]
   else:
    need(z=='DefaultStmt'and len(cc)==1,'E_C_SWITCH','exact default label');arms.append({'kind':'default','nodes':[]});tail=cc[0]
   if k(tail)in ('CaseStmt','DefaultStmt'):label(tail)
   else:arms[-1]['nodes'].append(tail)
  for x in children(a[1]):
   if k(x)in ('CaseStmt','DefaultStmt'):label(x)
   else:need(arms,'E_C_SWITCH','no unlabelled switch prefix');arms[-1]['nodes'].append(x)
  need(1<=len(arms)<=32,'E_RESOURCE','bounded nonempty switch labels')
  vs=[x['value']for x in arms if x['kind']=='case'];defaults=[i for i,z in enumerate(arms)if z['kind']=='default']
  need(len(vs)==len(set(vs))and len(defaults)<=1,'E_C_SWITCH','unique effective case/default identities')
  sid='_switch'+str(index)+'_value';start='_switch'+str(index)+'_start';n=len(arms);default=defaults[0]if defaults else n
  out=[bind(sid,sel),bind(start,const(default))]
  for i,z in enumerate(arms):
   if z['kind']=='case':out.append(activate(prim('eq',refv(sid),const(z['value'])),[bind(start,const(i))]))
  meta=[]
  for i,z in enumerate(arms):
   st=z.pop('nodes');body=[];terminal='fallthrough'
   for j,x in enumerate(st):
    kind=k(x)
    if kind=='NullStmt':need(j==len(st)-1 and not body,'E_C_SWITCH','only standalone empty arm');continue
    if kind=='BreakStmt':
     need(j==len(st)-1,'E_C_SWITCH','break must terminate direct arm');terminal='break';continue
    if kind=='ReturnStmt':
     need(j==len(st)-1,'E_C_SWITCH','return must terminate direct arm');terminal='return';body.append(self.ret(x,f));continue
    if kind=='BinaryOperator':body.append(self.assign(x,f));continue
    raise Refusal('E_C_SWITCH','unsupported nested/control/declaration in switch arm: '+kind+'; no jump into loop or nested case body')
   if terminal=='break':body.append(bind(start,const(n)))
   # Empty labels need no guarded body, but selector still selects that exact
   # ordinal and next source arm executes by normal ordered fallthrough.
   z.update({'terminal':terminal,'body_count':len(body),'guarded_body':bool(body)});meta.append(z)
   if body:out.append(activate(prim('le',refv(start),const(i)),body))
  return out,{'selector_id':sid,'start_id':start,'arms':meta,'default_ordinal':default,'derived_statement_count':len(out)}
 def compound_control(self,c,f,depth=0):
  need(depth<=16 and k(c)=='CompoundStmt','E_C_SCOPE','bounded explicit compound structured body')
  xs=children(c);need(xs and len(xs)<=128,'E_C_SCOPE','nonempty bounded compound body')
  out=[];layout=[]
  for i,x in enumerate(xs):
   z=k(x);a=children(x)
   if z=='BinaryOperator':out.append(self.assign(x,f));layout.append({'kind':'assign'})
   elif z=='ReturnStmt':
    need(i==len(xs)-1,'E_C_SCOPE','direct return must terminate compound body');out.append(self.ret(x,f));layout.append({'kind':'return'})
   elif z=='IfStmt' and len(a)==2 and k(a[1])=='ReturnStmt':
    v,t,_=self.expr(a[0],f);need(t=='bool','E_C_TYPE','explicit comparison/logical control');out.append(activate(v,[self.ret(a[1],f)]));layout.append({'kind':'if-return'})
   elif z in ('IfStmt','WhileStmt'):
    y,m=self.control(x,f,depth+1);out.append(y);layout.append(m)
   else:raise Refusal('E_C_SCOPE','unsupported nested structured statement '+z+'; no declaration, label, jump, break, continue or arbitrary loop entry')
  return out,layout
 def control(self,x,f,depth=0):
  a=children(x);z=k(x)
  need(depth<=16 and z in ('IfStmt','WhileStmt') and len(a) in ((2,3) if z=='IfStmt' else (2,)) and all(k(q)=='CompoundStmt' for q in a[1:]),'E_C_SCOPE','explicit compound if/else or while only')
  cond,t,_=self.expr(a[0],f);need(t=='bool','E_C_TYPE','explicit comparison/logical condition')
  yes,yl=self.compound_control(a[1],f,depth+1);no,nl=self.compound_control(a[2],f,depth+1) if len(a)==3 else ([],[])
  mode='once' if z=='IfStmt' else 'keep'
  return {'op':'activate','mode':mode,'cond':cond,'body':yes,'else':no},{'kind':'compound-if' if mode=='once' else 'while','body':yl,'else':nl}
 def body(self,c,f):
  self.env={p['usr']:p for p in f['ports']};labels={p['name']for p in f['ports']};ls=[];out=[];layout=[];switches=[]
  a=children(c);bs=[x for x in a if k(x)=='CompoundStmt'];need(len(bs)==1 and all(k(x)in ('ParmDecl','CompoundStmt')for x in a),'E_C_SCOPE','complete ordinary body')
  st=children(bs[0]);need(st and len(st)<=128 and k(st[-1])=='ReturnStmt','E_C_SCOPE','ordinary ordered body and final return')
  for x in st[:-1]:
   z=k(x);a=children(x)
   if z=='DeclStmt':
    need(len(a)==1 and k(a[0])=='VarDecl','E_C_SCOPE','single initialized local');v=a[0];need(STORAGE(v)==1 and TLS(v)==0,'E_C_SCOPE','automatic local only');u=uid(v);name=ident(nm(v));t=self.type(ctype(v),True);parts=children(v);need(u and u not in self.env and name not in labels and len(parts)==1,'E_C_SCOPE','unique explicit scalar initializer')
    e,et,_=self.expr(parts[0],f);need(et==t,'E_C_TYPE','exact local type');p={'id':'l'+str(len(ls)),'name':name,'type':t,'mutable':not bool(CONST(canonical(ctype(v))))};ls.append(p);self.env[u]=p;labels.add(name);out.append(bind(p['id'],e));layout.append({'kind':'decl','id':p['id']})
   elif z=='BinaryOperator':out.append(self.assign(x,f));layout.append({'kind':'assign'})
   elif z=='IfStmt' and len(a)==2 and k(a[1])=='ReturnStmt':
    v,t,_=self.expr(a[0],f);need(t=='bool','E_C_TYPE','explicit comparison control');out.append(activate(v,[self.ret(a[1],f)]));layout.append({'kind':'if-return'})
   elif z in ('IfStmt','WhileStmt'):
    y,m=self.control(x,f);out.append(y);layout.append(m)
   elif z=='SwitchStmt':
    v,meta=self.switch(x,f,len(switches));switches.append(meta);out.extend(v);layout.append({'kind':'switch','index':len(switches)-1})
   else:raise Refusal('E_C_SCOPE','unsupported ordinary statement '+z)
  out.append(self.ret(st[-1],f));layout.append({'kind':'return'});f['locals']=ls;f['layout']=layout;f['switches']=switches
  return {'params':{p['id']:p['type']for p in f['ports']},'returns':'i64','body':out}
 def run(self):
  header=self.m['header'];units=sorted(n for n in self.files if n!=header);owners={};defs={};header_meta=None;ev={}
  with ExitStack()as stack:
   base=Path(stack.enter_context(TemporaryDirectory(prefix='bind-c-switch-project-'))).resolve()
   for n,b in self.files.items():(base/n).write_bytes(b)
   hp=str(base/header)
   for unit in units:
    tr=stack.enter_context(Translation(base/unit));lock=tr.include_lock([base/header]);need(set(lock)=={hp}and lock[hp]['sha256']==self.m['files'][header],'E_PIN','actual single exact locked header')
    ps=[];fs=[]
    for c in children(root(tr.tu)):
     path=location(c)['path'];need(path in (hp,str(base/unit)),'E_C_SCOPE','exact local declaration ownership')
     if path==hp and k(c)=='FunctionDecl'and not DEF(c):ps.append(c)
     elif path!=hp and k(c)=='FunctionDecl'and DEF(c):fs.append(c)
     else:raise Refusal('E_C_SCOPE','only shared header prototypes and complete closed scalar function definitions')
    need(ps and fs,'E_C_SCOPE','nonempty prototypes and TUs');proto=[self.fdesc(c)for c in ps];meta=[self.sig(x)for x in proto]
    if header_meta is None:header_meta=meta
    need(meta==header_meta,'E_C_ID','actual shared header prototype identities/order')
    for c in fs:
     d=self.fdesc(c);u=d['usr'];need(u not in defs and self.sig(d)in header_meta,'E_C_ID','exact one definition per declared prototype');defs[u]=c;owners[u]=unit;self.functions[u]=d
    ev[unit]={'actual_header_sha256':lock[hp]['sha256'],'actual_prototype_usrs':[x['usr']for x in proto],'actual_definition_usrs':[uid(c)for c in fs]}
   need(set(defs)=={x['usr']for x in header_meta}and len(defs)<=128,'E_C_ID','complete closed source definitions')
   entry=next((x for x in self.functions.values()if x['symbol']==self.entry),None);need(entry is not None,'E_C_ID','exact entry symbol')
   self.edges={x['DefID']:set()for x in self.functions.values()}
   out={self.functions[u]['DefID']:self.body(c,self.functions[u])for u,c in defs.items()}
   need(any(f['switches'] or any(q['kind'] in ('while','compound-if') for q in f['layout']) for f in self.functions.values()),'E_C_SWITCH','explicit ordinary switch or structured compound control required')
  need(read_set(self.p)==(self.m,self.raw,self.files),'E_PIN','actual source-set changed')
  active=set();seen=set()
  def visitf(f):
   need(f not in active,'E_C_SCOPE','recursive closed project unsupported')
   if f in seen:return
   active.add(f)
   for g in self.edges[f]:visitf(g)
   active.remove(f);seen.add(f)
  for f in out:visitf(f)
  wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':self.pkg,'version':self.version,'def':entry['DefID']},'packages':[{'id':self.pkg,'version':self.version,'exports':[entry['DefID']],'defs':out}],'types':{},'role_scope':[]}
  o={'schema':ORIGIN,'actual_libclang_sha256':LIB_SHA,'actual_libclang_version':text(version()),'source_files_sha256':self.m['files'],'source_raw_sha256':h(self.raw),'header':header,'translation_units':units,'actual_tu_evidence':ev,'definition_files':{self.functions[u]['DefID']:n for u,n in owners.items()},'foreign_namespace':self.ns,'source_abi':'lp64-signed-char','source_dialect':'c11','entry_symbol':self.entry,'functions':list(self.functions.values()),'calls':self.calls,'ordinary_compatibility_source_sha256':dig(wire),'scope':('structured direct switch and explicit compound if/else/while; existing once/keep; no arbitrary jump/loop entry' if any(any(q['kind'] in ('while','compound-if') for q in f['layout']) for f in self.functions.values()) else 'structured direct switch labels+fallthrough+break; selector once, ordered single body per arm; no arbitrary jump/loop entry')}
  return wire,o
def identity(o):
 return {'header':o['header'],'translation_units':o['translation_units'],'definition_files':o['definition_files'],'functions':[{k:v for k,v in f.items()if k!='ports'}|{'ports':[{k:v for k,v in p.items()if k!='usr'}for p in f['ports']]}for f in o['functions']],'actual_tu_evidence':{n:{k:v for k,v in x.items()if k!='actual_header_sha256'}for n,x in o['actual_tu_evidence'].items()}}
def emit(w,o):
 need(w['types']=={}and w['role_scope']==[]and len(w['packages'])==1,'E_C_SCOPE','exact ordinary structured source')
 pkg=w['packages'][0];d=pkg['defs'];defs={f['DefID']:f for f in o['functions']};need(set(pkg)=={'id','version','exports','defs'}and set(d)==set(defs),'E_C_ID','exact function set')
 entry=next(f for f in defs.values()if f['symbol']==o['entry_symbol']);need(w['entry']=={'package':pkg['id'],'version':pkg['version'],'def':entry['DefID']}and pkg['exports']==[entry['DefID']],'E_C_SCOPE','exact scalar entry')
 def signature(f):return 'long '+ident(f['symbol'])+'('+', '.join('long '+ident(p['name'])for p in f['ports'])+')'
 def expr(x,f,depth=0):
  need(depth<=80,'E_RESOURCE','bounded expression');op=x.get('op')
  if op=='ref':
   names={p['id']:p['name']for p in [*f['ports'],*f['locals']]};need(x['id']in names,'E_C_ID','exact source parameter/local, no generated switch state source escape');return ident(names[x['id']])
  if op=='const':
   v=x['value'];need(type(v)is int and -((1<<63)-1)<=v<1<<63,'E_C_TYPE','exact signed long literal');return str(v)+'L'
  if op=='call':
   t=x['target'];need(t in defs and [r['port']for r in x['args']]==[p['id']for p in defs[t]['ports']],'E_C_ORDER','exact source call argument identity/order');return ident(defs[t]['symbol'])+'('+', '.join(expr(a['value'],f,depth+1)for a in x['args'])+')'
  if op=='prim':
   if x['name']=='not':
    need(len(x['args'])==1,'E_C_SCOPE','exact unary logical operation');return '(!'+expr(x['args'][0],f,depth+1)+')'
   ops={'and':'&&','or':'||','add':'+','sub':'-','mul':'*','div':'/','mod':'%','lt':'<','le':'<=','gt':'>','ge':'>=','eq':'==','ne':'!='};need(x['name']in ops and len(x['args'])==2,'E_C_SCOPE','exact supported scalar operation');return '('+expr(x['args'][0],f,depth+1)+' '+ops[x['name']]+' '+expr(x['args'][1],f,depth+1)+')'
  raise Refusal('E_C_SCOPE','unsupported current source expression '+str(op))
 def ret(x,f):
  need(x.get('op')=='end'and set(x)=={'op','value'},'E_C_SCOPE','exact return');return 'return '+expr(x['value'],f)+';'
 def assign(x,f):
  p=next((p for p in f['locals']if p['id']==x.get('target')),None);need(x.get('op')=='bind'and p and p['mutable'],'E_C_SCOPE','only exact predeclared mutable scalar user local, generated state not editable');return ident(p['name'])+' = '+expr(x['value'],f)+';'
 def trans_switch(xs,meta,f):
  sid=meta['selector_id'];start=meta['start_id'];arms=meta['arms'];n=len(arms);default=meta['default_ordinal'];i=0
  need(len(xs)==meta['derived_statement_count']and xs[0].get('op')=='bind'and xs[0]['target']==sid and xs[1]==bind(start,const(default)),'E_C_SWITCH','exact original selector/start state scaffold')
  lines=['  switch ('+expr(xs[0]['value'],f)+') {'];i=2
  for j,a in enumerate(arms):
   if a['kind']=='case':
    need(xs[i]==activate(prim('eq',refv(sid),const(a['value'])),[bind(start,const(j))]),'E_C_SWITCH','derived case-selection identity/order altered');i+=1
  for j,a in enumerate(arms):
   lines.append('    case '+str(a['value'])+'L:' if a['kind']=='case'else '    default:')
   b=[]
   if a['guarded_body']:
    z=xs[i];i+=1;need(z.get('op')=='activate'and z['mode']=='once'and z['else']==[]and z['cond']==prim('le',refv(start),const(j))and len(z['body'])==a['body_count'],'E_C_SWITCH','derived sequential arm activation/order altered');b=list(z['body'])
   term=a['terminal']
   if term=='break':
    need(b and b[-1]==bind(start,const(n)),'E_C_SWITCH','derived source break sentinel altered');b.pop()
   if term=='return':
    need(b and b[-1].get('op')=='end','E_C_SWITCH','exact source terminating return');r=b.pop()
   for x in b:lines.append('      '+assign(x,f))
   if term=='break':lines.append('      break;')
   elif term=='return':lines.append('      '+ret(r,f))
   elif b:lines.append('      /* fall through */')
   elif j==n-1:lines.append('      ;')
  need(i==len(xs),'E_C_SWITCH','exact complete original switch body consumption');lines.append('  }');return lines
 def trans_control(x,q,f,indent):
  pad='  '*indent;mode='keep' if q['kind']=='while' else 'once'
  need(x.get('op')=='activate' and x.get('mode')==mode and isinstance(x.get('body'),list) and isinstance(x.get('else'),list) and (mode=='once' or x['else']==[]),'E_C_SCOPE','exact original compound structured activation')
  ans=[pad+('while' if mode=='keep' else 'if')+' ('+expr(x['cond'],f)+') {']
  ans+=trans_compound(x['body'],q['body'],f,indent+1)
  if q['else']:
   ans+=[pad+'} else {'];ans+=trans_compound(x['else'],q['else'],f,indent+1)
  else:need(x['else']==[],'E_C_SCOPE','no unrecorded else')
  ans.append(pad+'}');return ans
 def trans_compound(st,layout,f,indent):
  need(len(st)==len(layout),'E_C_SCOPE','exact recorded compound body structure');pad='  '*indent;out=[]
  for x,q in zip(st,layout):
   k=q['kind']
   if k=='assign':out.append(pad+assign(x,f))
   elif k=='return':out.append(pad+ret(x,f))
   elif k=='if-return':
    need(x.get('op')=='activate' and x['mode']=='once' and x['else']==[] and len(x['body'])==1,'E_C_SCOPE','exact original early return branch');out.append(pad+'if ('+expr(x['cond'],f)+') '+ret(x['body'][0],f))
   elif k in ('while','compound-if'):out+=trans_control(x,q,f,indent)
   else:raise Refusal('E_C_SCOPE','unknown original compound layout')
  return out
 order=o['actual_tu_evidence'][o['translation_units'][0]]['actual_prototype_usrs'];protos={f['usr']:signature(f)+';'for f in defs.values()}
 need(len(order)==len(protos)and set(order)==set(protos)and all(x['actual_prototype_usrs']==order for x in o['actual_tu_evidence'].values()),'E_C_ID','exact shared header prototype order')
 header=[protos[u]for u in order];units={n:['#include "'+o['header']+'"','']for n in o['translation_units']}
 for f in o['functions']:
  z=d[f['DefID']];need(z['params']=={p['id']:p['type']for p in f['ports']}and z['returns']=='i64','E_C_TYPE','exact original scalar signature')
  st=z['body'];i=0;lines=[];loc={p['id']:p for p in f['locals']}
  for q in f['layout']:
   if q['kind']=='switch':
    m=f['switches'][q['index']];n=m['derived_statement_count'];lines+=trans_switch(st[i:i+n],m,f);i+=n;continue
   need(i<len(st),'E_C_SCOPE','exact original body statement count');x=st[i];i+=1
   if q['kind']=='decl':
    p=loc[q['id']];need(x.get('op')=='bind'and x['target']==p['id'],'E_C_ID','exact original local init');lines.append('  '+(''if p['mutable']else'const ')+'long '+ident(p['name'])+' = '+expr(x['value'],f)+';')
   elif q['kind']=='assign':lines.append('  '+assign(x,f))
   elif q['kind']=='if-return':
    need(x.get('op')=='activate'and x['mode']=='once'and x['else']==[]and len(x['body'])==1,'E_C_SCOPE','exact early return branch');lines.append('  if ('+expr(x['cond'],f)+') '+ret(x['body'][0],f))
   elif q['kind'] in ('while','compound-if'):lines+=trans_control(x,q,f,1)
   elif q['kind']=='return':lines.append('  '+ret(x,f))
   else:raise Refusal('E_C_SCOPE','unknown original layout')
  need(i==len(st),'E_C_SCOPE','exact original statement count and structure')
  units[o['definition_files'][f['DefID']]] += [signature(f)+' {',*lines,'}','']
 return {o['header']:('\n'.join(header)+'\n').encode(),**{n:('\n'.join(v)+'\n').encode()for n,v in units.items()}}
