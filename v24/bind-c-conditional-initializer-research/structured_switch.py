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
   quoted=('#include "'+header+'"\n').encode();angle=('#include <'+header+'>\n').encode()
   pre=quoted if b.startswith(quoted) else angle
   need(b.startswith(pre),'E_C_SCOPE','TU begins exact locked local header include');tail=b[len(pre):]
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
   need(len(a)==1,'E_C_SCOPE','one transparent expression wrapper')
   if z=='UnexposedExpr' and k(a[0])=='IntegerLiteral' and exact(ctype(c))=='long' and exact(ctype(a[0]))=='int':
    need(SIZE(canonical(ctype(a[0])))==4 and self.type(ctype(c),True)=='i64','E_C_TYPE','actual signed int literal promotion to LP64 long')
    val=cv(a[0]);need(0<=val<=((1<<31)-1),'E_C_TYPE','exact nonnegative signed int literal value');return const(val),'i64',False
   v,t,b=self.expr(a[0],f,depth+1);need(exact(ctype(c))==exact(ctype(a[0])) or self.type(ctype(c),True)==t,'E_C_TYPE','no arbitrary implicit conversion');return v,t,b
  if z=='DeclRefExpr':
   p=self.env.get(uid(ref(c)));need(p is not None and self.type(ctype(c),True)==p['type'],'E_C_ID','exact initialized local/param');return refv(p['id']),p['type'],False
  if z=='IntegerLiteral' or z=='UnaryOperator'and text(UNT(UN(c)))=='-'and len(a)==1 and k(a[0])=='IntegerLiteral':
   need(self.type(ctype(c),True)=='i64','E_C_TYPE','explicit signed-long literal');return const(cv(c)),'i64',False
  if z=='UnaryOperator' and text(UNT(UN(c)))=='-':
   need(len(a)==1 and self.type(ctype(c),True)=='i64','E_C_TYPE','actual ordinary signed-long arithmetic negation')
   v,t,_=self.expr(a[0],f,depth+1);need(t=='i64','E_C_TYPE','exact signed-long negation operand')
   return prim('sub',const(0),v),'i64',True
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
 def assign(self,x,f,extended=False):
  a=children(x);z=k(x);need(z in ('BinaryOperator','CompoundAssignOperator','UnaryOperator') and a and k(a[0])=='DeclRefExpr','E_C_SCOPE','ordinary assignment to a predeclared scalar local')
  p=self.env.get(uid(ref(a[0])));need(p and p.get('mutable'),'E_C_SCOPE','only initialized mutable local assign, no parameter/pointer/global')
  if z=='BinaryOperator':
   need(text(BINT(BIN(x)))=='='and len(a)==2,'E_C_SCOPE','ordinary assignment to a predeclared scalar local')
   v,t,_=self.expr(a[1],f);need(t==p['type'],'E_C_TYPE','exact scalar assignment');return bind(p['id'],v)
  need(extended and self.type(ctype(x),True)==self.type(ctype(a[0]),True)==p['type']=='i64','E_C_SCOPE','only discarded exact signed-long compound update of a mutable local')
  if z=='UnaryOperator':
   op=text(UNT(UN(x)));need(op in ('++','--')and len(a)==1,'E_C_SCOPE','discarded local prefix/postfix increment/decrement only')
   return bind(p['id'],prim('add'if op=='++'else'sub',refv(p['id']),const(1)))
  op=text(BINT(BIN(x)));ops={'+=':'add','-=':'sub','*=':'mul','/=':'div','%=':'mod'}
  need(op in ops and len(a)==2,'E_C_SCOPE','exact scalar arithmetic compound update only')
  v,t,_=self.expr(a[1],f);need(t=='i64','E_C_TYPE','exact signed-long compound RHS, no implicit width change')
  if op=='%=':need(v.get('op')=='const'and v['value']>0,'E_C_UB','signed remainder requires positive literal divisor to avoid MIN/-1 domain mismatch')
  # LHS is a nonvolatile direct automatic local; RHS admits pure values or
  # closed pure calls only, never local mutation/alias escape. Its old value
  # may be read without C's otherwise unspecified operand order ambiguity.
  return bind(p['id'],prim(ops[op],refv(p['id']),v))
 def ret(self,x,f):
  a=children(x);need(k(x)=='ReturnStmt'and len(a)==1,'E_C_SCOPE','complete scalar return');v,t,_=self.expr(a[0],f);need(t=='i64','E_C_TYPE','exact scalar return');return end(v)
 def conditional_cursor(self,z):
  for _ in range(80):
   if k(z) not in ('ParenExpr','UnexposedExpr'):break
   b=children(z)
   if len(b)!=1 or exact(ctype(z))!=exact(ctype(b[0])):break
   z=b[0]
  return z
 def conditional_tree(self,x,f,leaf,depth=0):
  need(depth<=16,'E_RESOURCE','bounded lazy conditional tree')
  z=self.conditional_cursor(x)
  if k(z)!='ConditionalOperator':
   v,t,_=self.expr(x,f);need(t=='i64','E_C_TYPE','exact same signed-long conditional branch result')
   return leaf(v)
  q=children(z);need(len(q)==3 and self.type(ctype(z),True)=='i64','E_C_SCOPE','exact ordinary signed-long conditional')
  v,t,_=self.expr(q[0],f);need(t=='bool','E_C_TYPE','explicit comparison or logical conditional selector')
  return {'op':'activate','mode':'once','cond':v,'body':[self.conditional_tree(q[1],f,leaf,depth+1)],'else':[self.conditional_tree(q[2],f,leaf,depth+1)]}
 def assignment_control(self,x,f):
  a=children(x)
  if k(x)=='BinaryOperator' and text(BINT(BIN(x)))=='=' and len(a)==2 and k(self.conditional_cursor(a[1]))=='ConditionalOperator':
   need(k(a[0])=='DeclRefExpr','E_C_SCOPE','conditional assignment requires initialized mutable local')
   p=self.env.get(uid(ref(a[0])));need(p and p.get('mutable') and p['type']=='i64' and self.type(ctype(a[0]),True)==self.type(ctype(x),True)=='i64','E_C_SCOPE','conditional assignment requires exact initialized mutable signed-long local')
   return self.conditional_tree(a[1],f,lambda v:bind(p['id'],v)),{'kind':'conditional-assign','id':p['id']}
  return self.assign(x,f,True),{'kind':'assign'}
 def final_return(self,x,f):
  a=children(x);need(k(x)=='ReturnStmt'and len(a)==1,'E_C_SCOPE','complete final return')
  if k(self.conditional_cursor(a[0]))!='ConditionalOperator':return self.ret(x,f),{'kind':'return'}
  return self.conditional_tree(a[0],f,end),{'kind':'conditional-return'}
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
   if len(st)==1 and k(st[0])=='CompoundStmt':
    # Exact braced arm has its own lexical declaration scope. Even a
    # fallthrough exits this scope before the next direct case label.
    xs=children(st[0]);need(len(xs)<=128,'E_C_SWITCH','bounded explicit braced switch arm')
    before=dict(self.env)
    try:
     tail=xs[-1] if xs and k(xs[-1]) in ('BreakStmt','ReturnStmt') else None
     if tail is not None:
      terminal='break'if k(tail)=='BreakStmt'else'return';xs=xs[:-1]
     body,cl=self.compound_nodes(xs,f,1,None,allow_decl=True)
     if terminal=='return':body.append(self.ret(tail,f))
     elif terminal=='break':need(not children(tail),'E_C_SWITCH','exact direct terminal switch break')
     z['compound_layout']=cl
    finally:self.env=before
   else:
    for j,x in enumerate(st):
     kind=k(x)
     if kind=='NullStmt':need(j==len(st)-1 and not body,'E_C_SWITCH','only standalone empty arm');continue
     if kind=='BreakStmt':
      need(j==len(st)-1,'E_C_SWITCH','break must terminate direct arm');terminal='break';continue
     if kind=='ReturnStmt':
      need(j==len(st)-1,'E_C_SWITCH','return must terminate direct arm');terminal='return';body.append(self.ret(x,f));continue
     if kind in ('BinaryOperator','CompoundAssignOperator','UnaryOperator'):body.append(self.assign(x,f,True));continue
     raise Refusal('E_C_SWITCH','unsupported nested/control/declaration in switch arm: '+kind+'; no jump into loop or nested case body')
   if terminal=='break':body.append(bind(start,const(n)))
   # Empty labels need no guarded body, but selector still selects that exact
   # ordinal and next source arm executes by normal ordered fallthrough.
   z.update({'terminal':terminal,'body_count':len(body),'guarded_body':bool(body)});meta.append(z)
   if body:out.append(activate(prim('le',refv(start),const(i)),body))
  return out,{'selector_id':sid,'start_id':start,'arms':meta,'default_ordinal':default,'derived_statement_count':len(out)}
 def local_continue(self,c):
  # Find continue belonging to this C loop, not a nested loop.
  z=k(c)
  if z in ('WhileStmt','ForStmt','DoStmt','SwitchStmt'):return False
  return z=='ContinueStmt' or any(self.local_continue(q) for q in children(c))
 def loop_exit(self,x,ctx):
  z=k(x);need(z in ('BreakStmt','ContinueStmt') and not children(x) and ctx is not None,'E_C_SCOPE','ordinary exit from exact nearest structured C loop')
  op='break' if z=='BreakStmt' else 'continue';kind=ctx['kind']
  if kind=='for-wrapper':
   if op=='continue':return [{'op':'break'}],{'kind':'continue','lowered':'wrapper-break'}
   flag=ctx['flag'];return [bind(flag,const(True)),{'op':'break'}],{'kind':'break','lowered':'wrapper-stop','stop_id':flag}
  need(kind=='while' or kind=='for-direct' and op=='break','E_C_SCOPE','continue must reach original for step')
  return [{'op':op}],{'kind':op,'lowered':'direct'}
 def control_arm(self,x,f,depth,ctx):
  if k(x) in ('BreakStmt','ContinueStmt'):
   b,m=self.loop_exit(x,ctx);return b,[m]
  return self.compound_control(x,f,depth,ctx)
 def for_control(self,x,f,depth=0):
  # Official libclang omits absent clauses. Require exact four actual
  # children (init, condition, step, compound body), never guess their role.
  a=children(x);need(depth<=16 and k(x)=='ForStmt' and len(a)==4 and k(a[3])=='CompoundStmt','E_C_SCOPE','explicit three-clause for and compound body')
  before=dict(self.env);init_decl=k(a[0])=='DeclStmt'
  try:
   if init_decl:
    vs=children(a[0]);need(len(vs)==1 and k(vs[0])=='VarDecl','E_C_SCOPE','single initialized automatic for local')
    v=vs[0];u=uid(v);name=ident(nm(v));t=self.type(ctype(v),True);parts=children(v)
    need(STORAGE(v)==1 and TLS(v)==0 and u and u not in self.env and not CONST(canonical(ctype(v))) and len(parts)==1,'E_C_SCOPE','unique initialized mutable loop-local signed long')
    e,et,_=self.expr(parts[0],f);need(et==t,'E_C_TYPE','exact loop initializer type')
    p={'id':'l'+str(len(self.locals)),'name':name,'type':t,'mutable':True};self.locals.append(p);self.env[u]=p;initial=bind(p['id'],e)
   else:initial=self.assign(a[0],f)
   loop_id=initial['target']
   cond,t,_=self.expr(a[1],f);need(t=='bool','E_C_TYPE','explicit comparison/logical for condition')
   q=a[2];z=k(q);aa=children(q)
   if z=='UnaryOperator':
    op=text(UNT(UN(q)));need(op in ('++','--') and len(aa)==1 and k(aa[0])=='DeclRefExpr','E_C_SCOPE','discarded increment/decrement of exact loop local')
    p=self.env.get(uid(ref(aa[0])));need(p and p['mutable'] and p['id']==loop_id and self.type(ctype(q),True)=='i64','E_C_SCOPE','step must write exact same initialized loop local')
    step=bind(loop_id,prim('add'if op=='++'else'sub',refv(loop_id),const(1)))
   elif z=='CompoundAssignOperator':
    op=text(BINT(BIN(q)));need(op in ('+=','-=') and len(aa)==2 and k(aa[0])=='DeclRefExpr','E_C_SCOPE','explicit checked compound for step')
    p=self.env.get(uid(ref(aa[0])));need(p and p['mutable'] and p['id']==loop_id and self.type(ctype(q),True)=='i64','E_C_SCOPE','compound step must write same exact initialized loop local')
    e,t,_=self.expr(aa[1],f);need(t=='i64','E_C_TYPE','exact signed-long for step operand');step=bind(loop_id,prim('add'if op=='+='else'sub',refv(loop_id),e))
   else:
    step=self.assign(q,f);need(step['target']==loop_id,'E_C_SCOPE','for step must write same initialized loop local')
   wrap=self.local_continue(a[3]);ctx={'kind':'for-direct'}
   if wrap:
    self.for_stop_serial+=1;flag='_cForStop'+str(self.for_stop_serial);ctx={'kind':'for-wrapper','flag':flag}
   body,layout=self.compound_control(a[3],f,depth+1,ctx)
  finally:self.env=before
  # One source step is the single authority. A C continue in a for must
  # reach it; an ordinary Bind continue would skip it. A derived one-pass
  # structured body scope directs continuation to that exact shared step.
  meta={'kind':'for','init_decl':init_decl,'loop_id':loop_id,'body':layout}
  if wrap:
   flag=ctx['flag'];meta['continue_wrapper']={'stop_id':flag}
   body=[bind(flag,const(False)),{'op':'activate','mode':'keep','cond':const(True),'body':body+[{'op':'break'}],'else':[]},activate(refv(flag),[{'op':'break'}])]
  return [initial,{'op':'activate','mode':'keep','cond':cond,'body':body+[step],'else':[]}],meta
 def do_control(self,x,f,depth=0):
  # libclang DoStmt reports body then condition. No label-entry or general
  # goto. Evaluate the original condition once after normal body/continue,
  # never before first iteration or after a nearest break/return.
  a=children(x);need(depth<=16 and k(x)=='DoStmt' and len(a)==2 and k(a[0])=='CompoundStmt','E_C_SCOPE','explicit braced do body and actual postcondition')
  wrap=self.local_continue(a[0]);ctx={'kind':'while'}
  if wrap:
   self.do_stop_serial+=1;flag='_cDoStop'+str(self.do_stop_serial);ctx={'kind':'for-wrapper','flag':flag}
  body,layout=self.compound_control(a[0],f,depth+1,ctx)
  cond,t,_=self.expr(a[1],f);need(t=='bool','E_C_TYPE','explicit comparison/logical do postcondition')
  meta={'kind':'do-while','body':layout}
  if wrap:
   flag=ctx['flag'];meta['continue_wrapper']={'stop_id':flag}
   body=[bind(flag,const(False)),{'op':'activate','mode':'keep','cond':const(True),'body':body+[{'op':'break'}],'else':[]},
         activate(refv(flag),[{'op':'break'}])]
  return {'op':'activate','mode':'keep','cond':const(True),'body':body+[activate(prim('not',cond),[{'op':'break'}])],'else':[]},meta
 def compound_control(self,c,f,depth=0,ctx=None):
  need(depth<=16 and k(c)=='CompoundStmt','E_C_SCOPE','bounded explicit compound structured body')
  xs=children(c);need(xs and len(xs)<=128,'E_C_SCOPE','nonempty bounded compound body')
  return self.compound_nodes(xs,f,depth,ctx)
 def compound_nodes(self,xs,f,depth=0,ctx=None,allow_decl=False):
  need(depth<=16 and isinstance(xs,list)and len(xs)<=128,'E_C_SCOPE','bounded explicit compound statements')
  out=[];layout=[]
  for i,x in enumerate(xs):
   z=k(x);a=children(x)
   if z=='DeclStmt' and allow_decl:
    need(len(a)==1 and k(a[0])=='VarDecl','E_C_SCOPE','single initialized automatic scoped case local')
    v=a[0];u=uid(v);name=ident(nm(v));t=self.type(ctype(v),True);parts=children(v)
    need(STORAGE(v)==1 and TLS(v)==0 and u and u not in self.env and name not in {p['name']for p in self.env.values()}and len(parts)==1,'E_C_SCOPE','exact unique initialized scoped case scalar, no shadow/static or alias')
    e,et,_=self.expr(parts[0],f);need(et==t,'E_C_TYPE','exact scoped local initializer type')
    p={'id':'l'+str(len(self.locals)),'name':name,'type':t,'mutable':not bool(CONST(canonical(ctype(v))))};self.locals.append(p);self.env[u]=p;out.append(bind(p['id'],e));layout.append({'kind':'decl','id':p['id']})
   elif z in ('BinaryOperator','CompoundAssignOperator','UnaryOperator'):
    v,m=self.assignment_control(x,f);out.append(v);layout.append(m)
   elif z=='ReturnStmt':
    need(i==len(xs)-1,'E_C_SCOPE','direct return must terminate compound body');v,m=self.final_return(x,f);out.append(v);layout.append(m)
   elif z in ('BreakStmt','ContinueStmt'):
    need(i==len(xs)-1,'E_C_SCOPE','direct loop exit must terminate compound arm');b,m=self.loop_exit(x,ctx);out.extend(b);layout.append(m)
   elif z=='IfStmt' and len(a)==2 and k(a[1])=='ReturnStmt':
    v,t,_=self.expr(a[0],f);need(t=='bool','E_C_TYPE','explicit comparison/logical control');rv,rm=self.final_return(a[1],f);out.append(activate(v,[rv]));layout.append({'kind':'if-conditional-return' if rm['kind']=='conditional-return' else 'if-return'})
   elif z=='ForStmt':
    y,m=self.for_control(x,f,depth+1);out.extend(y);layout.append(m)
   elif z=='DoStmt':
    y,m=self.do_control(x,f,depth+1);out.append(y);layout.append(m)
   elif z in ('IfStmt','WhileStmt'):
    y,m=self.control(x,f,depth+1,ctx);out.append(y);layout.append(m)
   else:raise Refusal('E_C_SCOPE','unsupported nested structured statement '+z+'; no declaration, label, jump, break, continue or arbitrary loop entry')
  return out,layout
 def control(self,x,f,depth=0,ctx=None):
  a=children(x);z=k(x)
  need(depth<=16 and z in ('IfStmt','WhileStmt') and len(a) in ((2,3) if z=='IfStmt' else (2,)) and all(k(q)=='CompoundStmt' or z=='IfStmt' and k(q) in ('BreakStmt','ContinueStmt') for q in a[1:]),'E_C_SCOPE','explicit compound if/else or while; direct conditional loop exit allowed')
  cond,t,_=self.expr(a[0],f);need(t=='bool','E_C_TYPE','explicit comparison/logical condition')
  cctx={'kind':'while'} if z=='WhileStmt' else ctx
  yes,yl=self.control_arm(a[1],f,depth+1,cctx);no,nl=self.control_arm(a[2],f,depth+1,cctx) if len(a)==3 else ([],[])
  mode='once' if z=='IfStmt' else 'keep'
  return {'op':'activate','mode':mode,'cond':cond,'body':yes,'else':no},{'kind':'compound-if' if mode=='once' else 'while','body':yl,'else':nl}
 def body(self,c,f):
  self.env={p['usr']:p for p in f['ports']};labels={p['name']for p in f['ports']};ls=[];self.locals=ls;self.for_stop_serial=0;self.do_stop_serial=0;out=[];layout=[];switches=[]
  a=children(c);bs=[x for x in a if k(x)=='CompoundStmt'];need(len(bs)==1 and all(k(x)in ('ParmDecl','CompoundStmt')for x in a),'E_C_SCOPE','complete ordinary body')
  st=children(bs[0]);need(st and len(st)<=128 and k(st[-1])=='ReturnStmt','E_C_SCOPE','ordinary ordered body and final return')
  for x in st[:-1]:
   z=k(x);a=children(x)
   if z=='DeclStmt':
    need(len(a)==1 and k(a[0])=='VarDecl','E_C_SCOPE','single initialized local');v=a[0];need(STORAGE(v)==1 and TLS(v)==0,'E_C_SCOPE','automatic local only');u=uid(v);name=ident(nm(v));t=self.type(ctype(v),True);parts=children(v);need(u and u not in self.env and name not in labels and len(parts)==1,'E_C_SCOPE','unique explicit scalar initializer')
    p={'id':'l'+str(len(ls)),'name':name,'type':t,'mutable':not bool(CONST(canonical(ctype(v))))}
    if k(self.conditional_cursor(parts[0]))=='ConditionalOperator':
     # Source-local C declaration: no target in env until the complete
     # initializer has been checked, so C self-initialization is refused.
     # The bound zero is private scaffold, never a source-visible value.
     need(t=='i64' and p['mutable'],'E_C_SCOPE','conditional declaration requires ordinary mutable signed-long local')
     tree=self.conditional_tree(parts[0],f,lambda value:bind(p['id'],value))
     out.extend([bind(p['id'],const(0)),tree]);layout.append({'kind':'conditional-decl','id':p['id']})
    else:
     e,et,_=self.expr(parts[0],f);need(et==t,'E_C_TYPE','exact local type')
     out.append(bind(p['id'],e));layout.append({'kind':'decl','id':p['id']})
    ls.append(p);self.env[u]=p;labels.add(name)
   elif z in ('BinaryOperator','CompoundAssignOperator','UnaryOperator'):
    v,m=self.assignment_control(x,f);out.append(v);layout.append(m)
   elif z=='IfStmt' and len(a)==2 and k(a[1])=='ReturnStmt':
    v,t,_=self.expr(a[0],f);need(t=='bool','E_C_TYPE','explicit comparison control');rv,rm=self.final_return(a[1],f);out.append(activate(v,[rv]));layout.append({'kind':'if-conditional-return' if rm['kind']=='conditional-return' else 'if-return'})
   elif z=='ForStmt':
    y,m=self.for_control(x,f);out.extend(y);layout.append(m)
   elif z=='DoStmt':
    y,m=self.do_control(x,f);out.append(y);layout.append(m)
   elif z in ('IfStmt','WhileStmt'):
    y,m=self.control(x,f);out.append(y);layout.append(m)
   elif z=='SwitchStmt':
    v,meta=self.switch(x,f,len(switches));switches.append(meta);out.extend(v);layout.append({'kind':'switch','index':len(switches)-1})
   else:raise Refusal('E_C_SCOPE','unsupported ordinary statement '+z)
  v,m=self.final_return(st[-1],f);out.append(v);layout.append(m);f['locals']=ls;f['layout']=layout;f['switches']=switches
  return {'params':{p['id']:p['type']for p in f['ports']},'returns':'i64','body':out}
 def run(self):
  header=self.m['header'];units=sorted(n for n in self.files if n!=header);owners={};defs={};header_meta=None;ev={}
  with ExitStack()as stack:
   base=Path(stack.enter_context(TemporaryDirectory(prefix='bind-c-switch-project-'))).resolve()
   for n,b in self.files.items():(base/n).write_bytes(b)
   hp=str(base/header)
   for unit in units:
    angle=self.files[unit].startswith(('#include <'+header+'>\n').encode());tr=stack.enter_context(Translation(base/unit,('-I',str(base)) if angle else ()));lock=tr.include_lock([base/header]);need(set(lock)=={hp}and lock[hp]['sha256']==self.m['files'][header],'E_PIN','actual single exact locked header')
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
   need(any(f['switches'] or any(q['kind'] in ('while','compound-if','for','do-while','conditional-return','conditional-assign','if-conditional-return') for q in f['layout']) for f in self.functions.values()),'E_C_SWITCH','explicit ordinary switch or structured compound control required')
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
  def has_loop_exit(rows):return any(q['kind'] in ('break','continue') or has_loop_exit(q.get('body',[])) or has_loop_exit(q.get('else',[])) for q in rows)
  def has_for(rows):return any(q['kind']=='for' or has_for(q.get('body',[])) or has_for(q.get('else',[])) for q in rows)
  o={'schema':ORIGIN,'actual_libclang_sha256':LIB_SHA,'actual_libclang_version':text(version()),'source_files_sha256':self.m['files'],'source_raw_sha256':h(self.raw),'header':header,'translation_units':units,'actual_tu_evidence':ev,'definition_files':{self.functions[u]['DefID']:n for u,n in owners.items()},'foreign_namespace':self.ns,'source_abi':'lp64-signed-char','source_dialect':'c11','entry_symbol':self.entry,'functions':list(self.functions.values()),'calls':self.calls,'ordinary_compatibility_source_sha256':dig(wire),'scope':('structured direct switch and explicit compound if/else/while/for with nearest structured break/continue and single ordered for step; no arbitrary jump or loop entry' if any(has_loop_exit(f['layout']) for f in self.functions.values()) else 'structured direct switch and explicit compound if/else/while/for; existing once/keep and ordered local loop step; no arbitrary jump/loop entry' if any(has_for(f['layout']) for f in self.functions.values()) else 'structured direct switch and explicit compound if/else/while; existing once/keep; no arbitrary jump/loop entry' if any(any(q['kind'] in ('while','compound-if','for') for q in f['layout']) for f in self.functions.values()) else 'structured direct switch labels+fallthrough+break; selector once, ordered single body per arm; no arbitrary jump/loop entry')}
  if any('compound_layout'in a for f in self.functions.values()for sw in f['switches']for a in sw['arms']):o['scope']='structured direct C switch selector once, explicit braced arm lexical locals and existing compound if/while/for, ordered fallthrough and direct terminal switch break/return; no nested case entry or arbitrary jump'
  def has_do(rows):return any(q['kind']=='do-while' or has_do(q.get('body',[])) or has_do(q.get('else',[])) for q in rows)
  if any(has_do(f['layout']) or any(has_do(a.get('compound_layout',[]))for sw in f['switches']for a in sw['arms'])for f in self.functions.values()):
   o['scope']+='; structured do-while with one postcondition, nearest break/continue; no arbitrary loop entry'
  if any(q['kind']=='conditional-return' for f in self.functions.values()for q in f['layout']):o['scope']+='; terminal signed-long lazy conditional return; one selected expression only, exact compiler literal promotion and checked arithmetic negation'
  def has_cond_assign(rows):return any(q['kind']=='conditional-assign' or has_cond_assign(q.get('body',[])) or has_cond_assign(q.get('else',[])) for q in rows)
  if any(has_cond_assign(f['layout']) or any(has_cond_assign(a.get('compound_layout',[]))for sw in f['switches']for a in sw['arms']) for f in self.functions.values()):
   o['scope']+='; lazy signed-long conditional assignment to preinitialized mutable local; selected branch only, no placeholder initialization'
  def has_guard_return(rows,nested=False):return any(q['kind']=='if-conditional-return' or nested and q['kind']=='conditional-return' or has_guard_return(q.get('body',[]),True) or has_guard_return(q.get('else',[]),True) for q in rows)
  if any(has_guard_return(f['layout']) or any(has_guard_return(a.get('compound_layout',[]),True) for sw in f['switches'] for a in sw['arms']) for f in self.functions.values()):
   o['scope']+='; lazy signed-long conditional guard return or terminal compound return; exact selected branch only'
  if any(q['kind']=='conditional-decl' for f in self.functions.values() for q in f['layout']):
   o['scope']+='; ordinary mutable signed-long conditional declaration with inaccessible exact zero scaffold and complete lazy initialization before use'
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
 def conditional_value(x,f,target=None,depth=0):
  need(depth<=16,'E_RESOURCE','bounded lazy conditional tree')
  if x.get('op')!='activate':
   if target is None:need(set(x)=={'op','value'} and x['op']=='end','E_C_SCOPE','exact selected scalar return')
   else:need(set(x)=={'op','target','value'} and x['op']=='bind' and x['target']==target,'E_C_SCOPE','exact selected assignment to original local')
   return expr(x['value'],f)
  need(set(x)=={'op','mode','cond','body','else'} and x['mode']=='once' and len(x['body'])==len(x['else'])==1,'E_C_SCOPE','exact original lazy conditional tree')
  return '('+expr(x['cond'],f)+' ? '+conditional_value(x['body'][0],f,target,depth+1)+' : '+conditional_value(x['else'][0],f,target,depth+1)+')'
 def conditional_ret(x,f):
  need(x.get('op')=='activate','E_C_SCOPE','exact original terminal conditional return graph')
  return 'return '+conditional_value(x,f)+';'
 def conditional_assign(x,q,f):
  p=next((p for p in f['locals'] if p['id']==q['id']),None)
  need(p and p['mutable'] and p['type']=='i64' and x.get('op')=='activate','E_C_SCOPE','exact original initialized mutable local conditional assignment')
  return ident(p['name'])+' = '+conditional_value(x,f,p['id'])+';'
 def conditional_decl(pair,q,f):
  p=next((p for p in f['locals'] if p['id']==q['id']),None)
  need(p and p['mutable'] and p['type']=='i64' and len(pair)==2 and pair[0]==bind(p['id'],const(0))
       and pair[1].get('op')=='activate','E_C_SCOPE','exact original inaccessible conditional declaration scaffold')
  # An edited graph must not read the scaffold through a self-reference.
  # Match by stable ID, not spelling, including every selector and leaf.
  def reads_target(z):
   if isinstance(z,dict):
    return (z.get('op')=='ref' and z.get('id')==p['id']) or any(reads_target(v) for v in z.values())
   if isinstance(z,list):return any(reads_target(v) for v in z)
   return False
  need(not reads_target(pair[1]),'E_C_ID','conditional declaration initializer cannot read its own target')
  return 'long '+ident(p['name'])+' = '+conditional_value(pair[1],f,p['id'])+';'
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
   if 'compound_layout'in a:
    lines[-1]+=' {';lines+=trans_compound(b,a['compound_layout'],f,3)
    if term=='break':lines.append('      break;')
    elif term=='return':lines.append('      '+ret(r,f))
    lines.append('    }')
    if term=='fallthrough'and j<n-1:lines.append('      /* fall through */')
   else:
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
 def trans_for(pair,q,f,indent):
  pad='  '*indent;need(len(pair)==2,'E_C_SCOPE','exact original for initialization + keep')
  x,y=pair;lid=q['loop_id']
  need(x.get('op')=='bind' and x.get('target')==lid and y.get('op')=='activate' and y.get('mode')=='keep' and y.get('else')==[] and isinstance(y.get('body'),list) and len(y['body'])>=2,'E_C_SCOPE','exact current for traversal shape')
  p=next((p for p in f['locals'] if p['id']==lid),None);need(p and p['mutable'],'E_C_ID','exact originally initialized mutable loop-local identity')
  if q['init_decl']:init='long '+ident(p['name'])+' = '+expr(x['value'],f)
  else:init=assign(x,f)[:-1]
  step=y['body'][-1];need(step.get('op')=='bind' and step.get('target')==lid,'E_C_SCOPE','exact ordered for step target')
  # C discarded ++/--/compound step is normalized to an assignment, so
  # a legitimate changed graph step expression can be emitted truthfully.
  ans=[pad+'for ('+init+'; '+expr(y['cond'],f)+'; '+assign(step,f)[:-1]+') {']
  body=y['body'][:-1]
  if 'continue_wrapper'in q:
   flag=q['continue_wrapper']['stop_id'];need(len(body)==3 and body[0]==bind(flag,const(False)) and body[2]==activate(refv(flag),[{'op':'break'}]),'E_C_SCOPE','exact for continue stop-state scaffold')
   w=body[1];need(w.get('op')=='activate' and w.get('mode')=='keep' and w.get('cond')==const(True) and w.get('else')==[] and isinstance(w.get('body'),list) and w['body'] and w['body'][-1]=={'op':'break'},'E_C_SCOPE','exact one-pass continue body scaffold')
   body=w['body'][:-1]
  ans+=trans_compound(body,q['body'],f,indent+1);ans.append(pad+'}');return ans
 def trans_do(x,q,f,indent):
  pad='  '*indent
  need(x.get('op')=='activate' and x.get('mode')=='keep' and x.get('cond')==const(True) and x.get('else')==[]
       and isinstance(x.get('body'),list) and len(x['body'])>=2,'E_C_SCOPE','exact original do loop scaffold')
  body=x['body'][:-1];tail=x['body'][-1];a=tail.get('cond',{})
  need(a.get('op')=='prim' and a.get('name')=='not' and len(a.get('args',[]))==1
       and tail==activate(a,[{'op':'break'}]),'E_C_SCOPE','exact current do postcondition guard')
  if 'continue_wrapper'in q:
   flag=q['continue_wrapper']['stop_id']
   need(len(body)==3 and body[0]==bind(flag,const(False))and body[2]==activate(refv(flag),[{'op':'break'}]),
        'E_C_SCOPE','exact do continue stop scaffold')
   w=body[1];need(w.get('op')=='activate' and w.get('mode')=='keep' and w.get('cond')==const(True)
       and w.get('else')==[] and isinstance(w.get('body'),list)and w['body'] and w['body'][-1]=={'op':'break'},
       'E_C_SCOPE','exact do one-pass continue body scaffold')
   body=w['body'][:-1]
  return [pad+'do {',*trans_compound(body,q['body'],f,indent+1),pad+'} while ('+expr(a['args'][0],f)+');']
 def trans_compound(st,layout,f,indent):
  need(len(st)==sum(2 if q['kind']=='for' or q.get('lowered')=='wrapper-stop' else 1 for q in layout),'E_C_SCOPE','exact recorded compound body structure');pad='  '*indent;out=[];i=0
  for q in layout:
   k=q['kind']
   if k=='for':out+=trans_for(st[i:i+2],q,f,indent);i+=2;continue
   if k in ('break','continue'):
    mode=q.get('lowered')
    if mode=='wrapper-stop':
     need(k=='break' and st[i:i+2]==[bind(q['stop_id'],const(True)),{'op':'break'}],'E_C_SCOPE','exact source break stop-state sequence');i+=2
    else:
     need((mode=='direct' and st[i]=={'op':k}) or (mode=='wrapper-break' and k=='continue' and st[i]=={'op':'break'}),'E_C_SCOPE','exact nearest loop exit mechanics');i+=1
    out.append(pad+k+';');continue
   x=st[i];i+=1
   if k=='decl':
    p=next((p for p in f['locals']if p['id']==q['id']),None);need(p and x.get('op')=='bind'and x.get('target')==p['id'],'E_C_ID','exact scoped case local initializer')
    out.append(pad+(''if p['mutable']else'const ')+'long '+ident(p['name'])+' = '+expr(x['value'],f)+';')
   elif k=='assign':out.append(pad+assign(x,f))
   elif k=='conditional-assign':out.append(pad+conditional_assign(x,q,f))
   elif k=='return':out.append(pad+ret(x,f))
   elif k=='conditional-return':out.append(pad+conditional_ret(x,f))
   elif k in ('if-return','if-conditional-return'):
    need(x.get('op')=='activate' and x['mode']=='once' and x['else']==[] and len(x['body'])==1,'E_C_SCOPE','exact original early return branch');out.append(pad+'if ('+expr(x['cond'],f)+') '+(conditional_ret if k=='if-conditional-return' else ret)(x['body'][0],f))
   elif k=='do-while':out+=trans_do(x,q,f,indent)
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
   if q['kind']=='for':lines+=trans_for(st[i:i+2],q,f,1);i+=2;continue
   if q['kind']=='conditional-decl':lines.append('  '+conditional_decl(st[i:i+2],q,f));i+=2;continue
   need(i<len(st),'E_C_SCOPE','exact original body statement count');x=st[i];i+=1
   if q['kind']=='decl':
    p=loc[q['id']];need(x.get('op')=='bind'and x['target']==p['id'],'E_C_ID','exact original local init');lines.append('  '+(''if p['mutable']else'const ')+'long '+ident(p['name'])+' = '+expr(x['value'],f)+';')
   elif q['kind']=='assign':lines.append('  '+assign(x,f))
   elif q['kind']=='conditional-assign':lines.append('  '+conditional_assign(x,q,f))
   elif q['kind'] in ('if-return','if-conditional-return'):
    need(x.get('op')=='activate'and x['mode']=='once'and x['else']==[]and len(x['body'])==1,'E_C_SCOPE','exact early return branch');lines.append('  if ('+expr(x['cond'],f)+') '+(conditional_ret if q['kind']=='if-conditional-return' else ret)(x['body'][0],f))
   elif q['kind']=='do-while':lines+=trans_do(x,q,f,1)
   elif q['kind'] in ('while','compound-if','for'):lines+=trans_control(x,q,f,1)
   elif q['kind']=='return':lines.append('  '+ret(x,f))
   elif q['kind']=='conditional-return':lines.append('  '+conditional_ret(x,f))
   else:raise Refusal('E_C_SCOPE','unknown original layout')
  need(i==len(st),'E_C_SCOPE','exact original statement count and structure')
  units[o['definition_files'][f['DefID']]] += [signature(f)+' {',*lines,'}','']
 return {o['header']:('\n'.join(header)+'\n').encode(),**{n:('\n'.join(v)+'\n').encode()for n,v in units.items()}}
