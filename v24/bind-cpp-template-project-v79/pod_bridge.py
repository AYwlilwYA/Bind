"""C++20 POD immutable products via actual official libclang cursors.
Maps to existing nominal role values and ordinary ordered calls. No source
grammar parser, raw addresses/layout ABI, host grants, or new language rules.
"""
from pathlib import Path
import re,hashlib,json,ctypes as C
from clang_meta import *
DECL=fn('clang_getTypeDeclaration',Cursor,Type);SIZE=fn('clang_Type_getSizeOf',C.c_longlong,Type)
POD=fn('clang_isPODType',U,Type);DEF=fn('clang_isCursorDefinition',U,Cursor);BIT=fn('clang_Cursor_isBitField',U,Cursor)
CONST=fn('clang_isConstQualifiedType',U,Type);VOL=fn('clang_isVolatileQualifiedType',U,Type)
ARRAY_ELEM=fn('clang_getArrayElementType',Type,Type);ARRAY_SIZE=fn('clang_getArraySize',C.c_longlong,Type)
UNQUAL=fn('clang_getUnqualifiedType',Type,Type);COPY_CTOR=fn('clang_CXXConstructor_isCopyConstructor',U,Cursor);DEFAULTED=fn('clang_CXXMethod_isDefaulted',U,Cursor);DELETED=fn('clang_CXXMethod_isDeleted',U,Cursor)
BIN=fn('clang_Cursor_getBinaryOpcode',U,Cursor);BINSPELL=fn('clang_getBinaryOperatorKindSpelling',CXString,U)
EVAL=fn('clang_Cursor_Evaluate',P,Cursor);EVAL_KIND=fn('clang_EvalResult_getKind',I,P);EVAL_I64=fn('clang_EvalResult_getAsLongLong',C.c_longlong,P);EVAL_FREE=fn('clang_EvalResult_dispose',None,P)
def can(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def dig(o):return hashlib.sha256(can(o)).hexdigest()
class Refusal(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(c,code,msg):
 if not c:raise Refusal(code,msg)
def k(c):return text(kindspell(c.kind))
def name(c):return text(spell(c))
def identity(c):return text(usr(c))
def exact(t):return type_meta(t)['canonical']
def kids(c):
 a=[]
 @Visit
 def walk(v,p,_):a.append(v);return 1
 visit(c,walk,None)
 return a
def ident(s):
 need(isinstance(s,str)and re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,62}',s),'E_CPP_SCOPE','ordinary C++ identifier required');return s
def qname(c):
 n=ident(name(c));p=semantic_parent(c);ns=[]
 while k(p)=='Namespace':
  ns.append(ident(name(p)));p=semantic_parent(p)
 need(k(p)=='TranslationUnit','E_CPP_SCOPE','only namespace free declarations and public POD struct')
 return '::'.join([*reversed(ns),n])
def constant(c):
 v=EVAL(c);need(bool(v),'E_CPP_CONST','actual libclang integer literal evaluation required')
 try:
  need(EVAL_KIND(v)==1,'E_CPP_CONST','exact integer AST constant')
  return int(EVAL_I64(v))
 finally:EVAL_FREE(v)
class Import:
 def __init__(self,source,ns,package,version,entry):
  self.source=Path(source);self.raw=self.source.read_bytes();need(len(self.raw)<=128*1024 and b'#'not in self.raw and b'\x00'not in self.raw,'E_CPP_SCOPE','bounded closed preprocessor-free source required')
  need(self.source.is_file()and not self.source.is_symlink(),'E_CPP_SCOPE','regular source required')
  self.ns=ns;self.pkg=package;self.version=version;self.entrysym=entry
  need(re.fullmatch('[A-Za-z0-9_.-]{1,128}',ns)and re.fullmatch('[A-Za-z][A-Za-z0-9_.-]{0,127}',package)and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,63}',version) and version.lower()not in ('latest','head','stable'),'E_CPP_SCOPE','explicit fixed namespace/package/version')
  self.roles={};self.fields={};self.funcs={};self.calls=[];self.uses=[];self.locals={};self.Q=package+'@'+version+'::'
 def declarations(self,rootc):
  ds=[]
  def walk(c):
   for ch in kids(c):
    need(main(loc(ch)),'E_CPP_SCOPE','all declarations must be from reviewed main source')
    z=k(ch)
    if z=='Namespace':ident(name(ch));walk(ch)
    else:
     need(z in ('StructDecl','FunctionDecl')and DEF(ch),'E_CPP_SCOPE','only closed namespace POD struct and free-function definitions: '+z)
     ds.append(ch)
  walk(rootc);need(1<=len(ds)<=64,'E_CPP_SCOPE','bounded complete source declarations')
  self.decls=ds
 def typename(self,t,view=False,array=False):
  t=canonical(t);need(not VOL(t) and (view or not CONST(t)),'E_CPP_TYPE','volatile or non-value cv not admitted')
  if view:t=UNQUAL(t)
  count=ARRAY_SIZE(t)
  if count>=0:
   need(array and 1<=count<=64,'E_CPP_SCOPE','bounded fixed array only inside nominal aggregate')
   return {'list':self.typename(ARRAY_ELEM(t),view=view)}
  ct=exact(t)
  if ct=='long':
   need(SIZE(t)==8,'E_CPP_ABI','explicit LP64 long must be exactly 64bit')
   return 'i64'
  if ct=='bool':return 'bool'
  decl=DECL(t);uid=identity(decl)if not null(decl) else ''
  need(uid in self.roles and POD(t),'E_CPP_TYPE','only i64 long, bool and reviewed by-value POD role: '+ct)
  return {'role':self.roles[uid]['role_id']}
 def describe(self):
  structs=[c for c in self.decls if k(c)=='StructDecl'];need(structs,'E_CPP_SCOPE','POD declarations required')
  # New explicit identities use existing role/field schema allocation R/F;
  # actual Clang USR distinguishes same-layout records even if names repeat.
  for i,c in enumerate(structs,1):
   u=identity(c);q=qname(c);need(bool(u)and u not in self.roles and POD(ctype(c)),'E_CPP_TYPE','unique actual POD type declaration required')
   self.roles[u]={'role_id':'R'+str(i),'usr':u,'qualified_name':q,'display_name':ident(name(c)),'fields':[]}
  fieldno=0
  for c in structs:
   u=identity(c);r=self.roles[u];fields=kids(c);need(1<=len(fields)<=32,'E_CPP_SCOPE','bounded complete immutable aggregate fields')
   for f in fields:
    need(k(f)=='FieldDecl'and access(f)==1 and not BIT(f),'E_CPP_TYPE','public nonbitfield member only; constructors/methods/base/initializers refused')
    ext=ARRAY_SIZE(canonical(ctype(f)));meta=[v for v in kids(f)if k(v)not in ('TypeRef','NamespaceRef')]
    need(not meta if ext<0 else len(meta)==1 and k(meta[0])=='IntegerLiteral' and constant(meta[0])==ext,'E_CPP_SCOPE','no implicit member initializer; exact compiler fixed extent literal only')
    fieldno+=1;fid='F'+str(fieldno);key=identity(f);need(key and key not in self.fields,'E_CPP_ID','unique actual member declaration')
    row={'field_id':fid,'usr':key,'name':ident(name(f)),'type':self.typename(ctype(f),array=True),'owner_role_id':r['role_id'],'position':len(r['fields'])}
    if ext>=0:row['fixed_extent']=ext
    self.fields[key]=row;r['fields'].append(row)
   need(len({x['name']for x in r['fields']})==len(r['fields']),'E_CPP_ID','unique field names')
  need(len({r['display_name']for r in self.roles.values()})==len(self.roles),'E_CPP_SCOPE','unique reviewed role display labels required')
  for c in self.decls:
   if k(c)!='FunctionDecl':continue
   u=identity(c);sym=text(mangle(c));q=qname(c);need(u and re.fullmatch('_Z[A-Za-z0-9_]+',sym)and u not in self.funcs,'E_CPP_ID','exact actual current free C++ symbol')
   args=[arg(c,i)for i in range(nargs(c))];need(0<=len(args)<=8 and all(k(x)=='ParmDecl'for x in args),'E_CPP_SCOPE','bounded actual function parameter list')
   ps=[]
   for i,a in enumerate(args):
    ps.append({'abi_name':'p'+str(i),'name':ident(name(a)),'position':i,'usr':identity(a),'type':self.typename(ctype(a))})
   r=self.typename(result(c));sig={'params':[x['type']for x in ps],'returns':r}
   did='cpp_pod_'+dig({'namespace':self.ns,'usr':u,'mangled':sym,'signature':sig})
   need(len({p['name']for p in ps})==len(ps)and len({p['usr']for p in ps})==len(ps),'E_CPP_ID','exact unique parameter declaration')
   self.funcs[u]={'DefID':did,'usr':u,'mangled':sym,'qualified_name':q,'ports':ps,'returns':r}
  need(self.funcs and len({f['DefID']for f in self.funcs.values()})==len(self.funcs),'E_CPP_ID','closed exact function identity required')
 def expression(self,c,owner,depth=0):
  need(depth<=80,'E_RESOURCE','bounded AST depth');tag=k(c);a=kids(c)
  # Explicit subscript is the only permitted AST array-to-pointer decay. No pointer value exists in Bind.
  if tag=='ArraySubscriptExpr':
   need(len(a)==2 and k(a[0])=='UnexposedExpr','E_CPP_SCOPE','exact fixed array subscript required');ch=kids(a[0]);need(len(ch)==1,'E_CPP_SCOPE','exact array decay child');m=ch[0]
   while k(m)=='ParenExpr':
    cc=kids(m);need(len(cc)==1 and exact(ctype(m))==exact(ctype(cc[0])),'E_CPP_SCOPE','identity array parenthesis');m=cc[0]
   need(k(m)=='MemberRefExpr' and identity(ref(m))in self.fields,'E_CPP_SCOPE','only known fixed array member subscript')
   f=self.fields[identity(ref(m))];need('fixed_extent'in f,'E_CPP_SCOPE','no pointer subscript');v,vt,tr=self.expression(ch[0],owner,depth+1);i,it,ir=self.expression(a[1],owner,depth+1);t=self.typename(ctype(c),view=True);need(vt=={'list':t}and it=='i64'and sum([tr,ir])<=1,'E_CPP_TYPE','exact array element/index type and ordering');return {'op':'prim','name':'get','args':[v,i]},t,True
  t=self.typename(ctype(c),view=True,array=True)
  if tag in ('UnexposedExpr','ParenExpr'):
   need(len(a)==1,'E_CPP_SCOPE','only actual transparent identity AST wrapper');v,q,trap=self.expression(a[0],owner,depth+1);need(t==q,'E_CPP_TYPE','implicit value conversion not admitted');return v,t,trap
  if tag=='DeclRefExpr':
   q=identity(ref(c));ps={p['usr']:p for p in owner['ports']}|self.locals;need(q in ps and ps[q]['type']==t,'E_CPP_ID','only actual current by-value parameter or immutable local reference');return {'op':'ref','id':ps[q]['abi_name']},t,False
  if tag=='IntegerLiteral':
   need(t=='i64','E_CPP_TYPE','exact long literal required');return {'op':'const','value':constant(c)},t,False
  if tag=='CXXBoolLiteralExpr':
   need(t=='bool','E_CPP_TYPE','exact boolean literal');return {'op':'const','value':bool(constant(c))},t,False
  if tag=='CXXFunctionalCastExpr':
   body=[x for x in a if k(x) not in ('TypeRef','NamespaceRef')];need(len(body)==1 and k(body[0])=='InitListExpr','E_CPP_SCOPE','only aggregate POD value initialization');return self.expression(body[0],owner,depth+1)
  if tag=='InitListExpr':
   if isinstance(t,dict)and 'list'in t:
    count=ARRAY_SIZE(canonical(ctype(c)));need(1<=count<=64 and len(a)==count,'E_CPP_SCOPE','complete fixed-array initializer required');vs=[self.expression(x,owner,depth+1)for x in a];need(all(v[1]==t['list']for v in vs),'E_CPP_TYPE','exact fixed-array homogeneous element role');return {'op':'list','items':[v[0]for v in vs]},t,any(v[2]for v in vs)
   need(isinstance(t,dict)and 'role'in t,'E_CPP_TYPE','only reviewed nominal aggregate')
   r=next(v for v in self.roles.values()if v['role_id']==t['role']);need(len(a)==len(r['fields']),'E_CPP_SCOPE','complete aggregate list, no omitted/designated fields')
   # C++ list initialization has source order. Existing role field dictionary
   # has no separate evaluation order, so accept at most one potentially
   # trapping initializer; never change competing exception priority.
   vals=[self.expression(x,owner,depth+1)for x in a];need(sum(x[2]for x in vals)<=1,'E_CPP_ORDER','multiple potentially trapping aggregate fields need explicit ordered locals')
   need([x[1]for x in vals]==[f['type']for f in r['fields']],'E_CPP_TYPE','aggregate actual field type differs')
   return {'op':'make_role','role':r['role_id'],'fields':{f['field_id']:v[0]for f,v in zip(r['fields'],vals)}},t,any(x[2]for x in vals)
  if tag=='MemberRefExpr':
   u=identity(ref(c));need(u in self.fields and len(a)==1,'E_CPP_ID','actual reviewed member declaration required');f=self.fields[u];v,vt,tr=self.expression(a[0],owner,depth+1)
   need(vt=={'role':f['owner_role_id']}and t==f['type'],'E_CPP_TYPE','exact nominal owner and field type required')
   self.uses.append({'owner_DefID':owner['DefID'],'field_usr':u,'RoleID':f['owner_role_id'],'FieldID':f['field_id']})
   return {'op':'get_role','role':f['owner_role_id'],'field':f['field_id'],'value':v},t,tr
  if tag=='BinaryOperator':
   op=text(BINSPELL(BIN(c)));need(op in ('+','-','*','/','%','==','<')and len(a)==2,'E_CPP_SCOPE','only exact existing i64 arithmetic/comparison')
   l,lt,lp=self.expression(a[0],owner,depth+1);r,rt,rp=self.expression(a[1],owner,depth+1)
   need(lt==rt=='i64'and t==('bool'if op in ('==','<')else'i64'),'E_CPP_TYPE','exact i64 operands/result')
   need(not(lp and rp),'E_CPP_ORDER','two potentially trapping operands without C++ evaluation order')
   if op=='%':need(r.get('op')=='const'and r['value']>0,'E_CPP_UB','signed modulo requires positive constant divisor; no MIN/-1 mismatch')
   return {'op':'prim','name':{'+':'add','-':'sub','*':'mul','/':'div','%':'mod','==':'eq','<':'lt'}[op],'args':[l,r]},t,lp or rp or op not in ('==','<')
  if tag=='CallExpr':
   q=ref(c);u=identity(q)
   if k(q)=='CXXConstructor':
    need(COPY_CTOR(q)and DEFAULTED(q)and not DELETED(q)and POD(UNQUAL(canonical(ctype(c))))and len(a)==1,'E_CPP_SCOPE','only compiler defaulted trivial POD copy; no custom constructor');v,vt,tr=self.expression(a[0],owner,depth+1);need(vt==t,'E_CPP_TYPE','exact POD copy identity');return v,t,tr
   need(k(q)=='FunctionDecl'and u in self.funcs,'E_CPP_SCOPE','only actual static free-function call; no methods/function pointers')
   d=self.funcs[u];n=nargs(c);need(n==len(d['ports'])and t==d['returns'],'E_CPP_TYPE','exact compiler call signature')
   vals=[self.expression(arg(c,i),owner,depth+1)for i in range(n)]
   need([x[1]for x in vals]==[p['type']for p in d['ports']],'E_CPP_TYPE','exact nominal argument type differs')
   need(sum(x[2]for x in vals)<=1,'E_CPP_ORDER','unspecified call operand order for multiple potential traps')
   self.calls.append({'caller_DefID':owner['DefID'],'callee_DefID':d['DefID'],'actual_callee_usr':u,'actual_callee_mangled':d['mangled'],'ordered_abi_names':[p['abi_name']for p in d['ports']]})
   return {'op':'call','target':d['DefID'],'args':[{'port':p['abi_name'],'value':v[0]}for p,v in zip(d['ports'],vals)]},t,True
  raise Refusal('E_CPP_SCOPE','unsupported actual libclang value cursor '+tag)
 def body(self,c):
  owner=self.funcs[identity(c)];a=kids(c);need(all(k(x)in ('TypeRef','NamespaceRef','ParmDecl','CompoundStmt')for x in a),'E_CPP_SCOPE','only complete value function declarations')
  blocks=[x for x in a if k(x)=='CompoundStmt'];need(len(blocks)==1,'E_CPP_SCOPE','one actual function body required')
  st=kids(blocks[0]);need(1<=len(st)<=80 and k(st[-1])=='ReturnStmt','E_CPP_SCOPE','ordered immutable locals then one final return')
  self.locals={};body=[];labels={p['name']for p in owner['ports']};display=[]
  for z in st[:-1]:
   ch=kids(z);need(k(z)=='DeclStmt'and len(ch)==1 and k(ch[0])=='VarDecl','E_CPP_SCOPE','one immutable local declaration per statement')
   local=ch[0];localt=canonical(ctype(local));need(CONST(localt)and not VOL(localt),'E_CPP_TYPE','only explicit immutable const value locals');lt=self.typename(localt,view=True);n=ident(name(local));u=identity(local);need(n not in labels and u and u not in self.locals,'E_CPP_ID','unique local name/identity');parts=[x for x in kids(local)if k(x)not in ('TypeRef','NamespaceRef')];need(len(parts)==1,'E_CPP_SCOPE','one explicit immutable value initializer');v,vt,_=self.expression(parts[0],owner);need(vt==lt,'E_CPP_TYPE','exact local declared type')
   target='l'+str(len(body));self.locals[u]={'abi_name':target,'type':lt};labels.add(n);display.append({'id':target,'name':n,'type':lt});body.append({'op':'bind','target':target,'value':v})
  if display:owner['locals']=display
  vals=kids(st[-1]);need(len(vals)==1,'E_CPP_SCOPE','one actual return value')
  v,t,_=self.expression(vals[0],owner);need(t==owner['returns'],'E_CPP_TYPE','exact nominal return type differs');body.append({'op':'end','value':v})
  return {'params':{p['abi_name']:p['type']for p in owner['ports']},'returns':t,'body':body}
 def run(self):
  with Translation(self.source)as t:
   need(t.include_lock()=={},'E_CPP_SCOPE','no external includes permitted')
   self.declarations(root(t.tu));self.describe()
   ds={self.funcs[identity(c)]['DefID']:self.body(c)for c in self.decls if k(c)=='FunctionDecl'}
  need(self.source.read_bytes()==self.raw,'E_PIN','foreign source changed')
  exact_entry=[v for v in self.funcs.values()if v['mangled']==self.entrysym];need(len(exact_entry)==1,'E_CPP_ID','exact compiler-selected entry symbol required')
  e=exact_entry[0];need(e['returns']in ('i64','bool') and all(p['type']in ('i64','bool')for p in e['ports']),'E_CPP_ABI','public root is a scalar bridge; no claim aggregate machine ABI')
  adj={f:set()for f in ds}
  for q in self.calls:adj[q['caller_DefID']].add(q['callee_DefID'])
  seen=set();active=set()
  def dfs(f):
   need(f not in active,'E_CPP_SCOPE','recursive call graph unsupported')
   if f in seen:return
   active.add(f)
   for g in adj[f]:dfs(g)
   active.remove(f);seen.add(f)
  for f in ds:dfs(f)
  types={r['role_id']:{'name':r['display_name'],'fields':{x['field_id']:{'name':x['name'],'type':x['type']}for x in r['fields']}}for r in self.roles.values()}
  wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':self.pkg,'version':self.version,'def':e['DefID']},'packages':[{'id':self.pkg,'version':self.version,'exports':sorted(ds),'defs':ds}],'types':types,'role_scope':sorted(self.Q+f for f in ds)}
  origin={'schema':'bind-cpp-pod-origin-v1','actual_libclang_sha256':LIB_SHA,'actual_libclang_version':text(version()),'source_raw_sha256':hashlib.sha256(self.raw).hexdigest(),'foreign_namespace':self.ns,'source_dialect':'c++20','source_abi':'lp64-value-only','entry_symbol':self.entrysym,'roles':list(self.roles.values()),'functions':list(self.funcs.values()),'calls':self.calls,'field_references':self.uses,'ordinary_compatibility_source_sha256':dig(wire),'scope':'actual compiler semantic identities for immutable scalar/POD values, not physical C++ struct address/ABI or foreign host grants'}
  return wire,origin

def emit(wire,origin,project=False):
 """Derive source from current typed products and precise compiler identity.
 Actual libclang reimport must prove exact canonical source; never source copy.
 """
 types=wire['types'];roles={x['role_id']:x for x in origin['roles']};defs={f['DefID']:f for f in origin['functions']}
 pkg=wire['packages'][0];need(len(wire['packages'])==1 and set(pkg)=={'id','version','exports','defs'} and set(pkg['defs'])==set(defs),'E_CPP_ID','exact original closed package/DefID set required')
 need(types=={r['role_id']:{'name':r['display_name'],'fields':{v['field_id']:{'name':v['name'],'type':v['type']}for v in r['fields']}}for r in roles.values()},'E_CPP_TYPE','foreign role declaration changes require explicit new source mapping')
 def typename(t):
  if t=='i64':return 'long'
  if t=='bool':return 'bool'
  if isinstance(t,str) and t in {v for f in defs.values()for v in f.get('type_params',[])}:return ident(t)
  need(isinstance(t,dict)and set(t)=={'role'}and t['role']in roles,'E_CPP_TYPE','known nominal POD role required')
  return '::'+roles[t['role']]['qualified_name']
 def wrap(q,lines):
  names=q.split('::');need(all(ident(x)for x in names),'E_CPP_ID','actual qualified source name')
  return lines+['']if len(names)==1 else ['namespace '+'::'.join(names[:-1])+' {',*lines,'}','']
 def expr(x,desc,depth=0):
  need(depth<=80,'E_RESOURCE','bounded expression depth');op=x.get('op')
  if op=='const':
   v=x['value'];need(type(v)is bool or type(v)is int and 0<=v<1<<63,'E_CPP_SCOPE','literal requires exact nonnegative long or bool')
   return ('true'if v else'false')if type(v)is bool else str(v)+'L'
  if op=='ref':
   names={p['abi_name']:p['name']for p in desc['ports']}|{p['id']:p['name']for p in desc.get('locals',[])};need(x['id']in names,'E_CPP_ID','exact foreign local/parameter identity required');return ident(names[x['id']])
  if op=='make_role':
   r=roles[x['role']];need(set(x['fields'])=={f['field_id']for f in r['fields']},'E_CPP_TYPE','exact declared aggregate fields')
   values=[]
   for f in r['fields']:
    v=x['fields'][f['field_id']]
    if 'fixed_extent'in f:
     need(v.get('op')=='list'and len(v['items'])==f['fixed_extent'],'E_CPP_SCOPE','exact foreign fixed array extent; dynamic list not a C++ fixed array');values.append('{'+', '.join(expr(e,desc,depth+1)for e in v['items'])+'}')
    else:values.append(expr(v,desc,depth+1))
   return '::'+r['qualified_name']+'{'+', '.join(values)+'}'
  if op=='get_role':
   r=roles[x['role']];f=next(f for f in r['fields']if f['field_id']==x['field']);return '('+expr(x['value'],desc,depth+1)+').'+ident(f['name'])
  if op=='call':
   t=x['target'];need(isinstance(t,str)and t in defs,'E_CPP_ID','exact local compiler call required')
   d=defs[t];need([v['port']for v in x['args']]==[p['abi_name']for p in d['ports']],'E_CPP_ORDER','source C++ formal order differs; do not guess reordering')
   return '::'+d['qualified_name']+'('+', '.join(expr(x['value'],desc,depth+1)for x in x['args'])+')'
  if op=='prim':
   if x['name']=='get':
    need(len(x['args'])==2 and x['args'][0].get('op')=='get_role','E_CPP_SCOPE','exact fixed foreign member array access required');a=x['args'][0];field=next(f for f in roles[a['role']]['fields']if f['field_id']==a['field']);need('fixed_extent'in field,'E_CPP_SCOPE','no arbitrary list-to-array mapping');return '('+expr(a,desc,depth+1)+')['+expr(x['args'][1],desc,depth+1)+']'
   ops={'add':'+','sub':'-','mul':'*','div':'/','mod':'%','eq':'==','lt':'<'};need(x['name']in ops and len(x['args'])==2,'E_CPP_SCOPE','only admitted role scalar arithmetic')
   return '('+expr(x['args'][0],desc,depth+1)+' '+ops[x['name']]+' '+expr(x['args'][1],desc,depth+1)+')'
  raise Refusal('E_CPP_SCOPE','unadmitted current graph expression '+str(op))
 lines=['// Derived from current Bind 0.1 nominal value authority. No raw layout ABI.','']
 for r in origin['roles']:
  q=r['qualified_name'];lines+=wrap(q,['struct '+q.split('::')[-1]+' {',*['  '+typename(f['type']['list']if 'fixed_extent'in f else f['type'])+' '+ident(f['name'])+('['+str(f['fixed_extent'])+']'if 'fixed_extent'in f else '')+';'for f in r['fields']],'};'])
 if project: header=lines; proto_lines={}; template_lines={}; units={n:['#include "'+origin['header']+'"',''] for n in origin['translation_units']}
 for d in origin['functions']:
  fn=pkg['defs'][d['DefID']];q=d['qualified_name'];need(fn['params']=={p['abi_name']:p['type']for p in d['ports']}and fn['returns']==d['returns'],'E_CPP_TYPE','foreign signature change requires explicit mapping')
  if d.get('type_params'):
   need(project and fn.get('type_params')==d['type_params'] and len(d['type_params'])==1,'E_CPP_TEMPLATE','exact original generic signature')
   st=fn['body'];tv=d['type_params'][0];params=', '.join(typename(p['type'])+' '+ident(p['name'])for p in d['ports'])
   def ret(z):
    need(z.get('op')=='end'and z['value'].get('op')=='ref','E_CPP_TEMPLATE','exact generic parameter return');return 'return '+expr(z['value'],d)+';'
   need(len(st)in (1,2),'E_CPP_TEMPLATE','exact admitted generic control shape')
   if len(st)==1:stm=['  '+ret(st[0])]
   else:
    v=st[0];need(v.get('op')=='activate'and v['mode']=='once'and v['cond'].get('op')=='ref'and len(v['body'])==1 and not v['else'],'E_CPP_TEMPLATE','exact bool-selected generic value')
    stm=['  if ('+expr(v['cond'],d)+') '+ret(v['body'][0]),'  '+ret(st[1])]
   template_lines[d['usr']]=wrap(q,['template<class '+ident(tv)+'>',typename(d['returns'])+' '+q.split('::')[-1]+'('+params+') {',*stm,'}'])
   continue
  locals_=d.get('locals',[]);need(len(fn['body'])==len(locals_)+1 and fn['body'][-1]['op']=='end','E_CPP_SCOPE','exact prior immutable local identities then return; explicit new mapping otherwise')
  statements=[]
  for local,st in zip(locals_,fn['body'][:-1]):
   need(st.get('op')=='bind'and st['target']==local['id'],'E_CPP_ID','exact immutable local identity required');statements.append('  const '+typename(local['type'])+' '+ident(local['name'])+' = '+expr(st['value'],d)+';')
  params=', '.join(typename(p['type'])+' '+ident(p['name'])for p in d['ports'])
  signature=typename(d['returns'])+' '+q.split('::')[-1]+'('+params+')'
  body=wrap(q,[signature+' {',*statements,'  return '+expr(fn['body'][-1]['value'],d)+';','}'])
  if project:
   proto_lines[d['usr']]=wrap(q,[signature+';']);units[origin['definition_files'][d['DefID']]]+=body
  else:lines+=body
 if project:
  # Header declaration order is independent from definition order.
  # Existing origin records the exact official Clang prototype USRs;
  # preserve that order without altering source authority or identity checks.
  e=origin['actual_tu_evidence'][origin['translation_units'][0]]
  order=e['actual_prototype_usrs'];torder=e.get('actual_template_usrs',[])
  need(len(order)==len(proto_lines) and set(order)==set(proto_lines) and len(torder)==len(template_lines) and set(torder)==set(template_lines),'E_CPP_ID','exact complete original header declarations')
  need(all(x['actual_prototype_usrs']==order and x.get('actual_template_usrs',[])==torder for x in origin['actual_tu_evidence'].values()),'E_CPP_ID','one exact recorded shared header declaration order')
  for u in order:header+=proto_lines[u]
  for u in torder:header+=template_lines[u]
  return {origin['header']:('\n'.join(header)+'\n').encode(),**{n:('\n'.join(v)+'\n').encode() for n,v in units.items()}}
 return ('\n'.join(lines)+'\n').encode()
def identity_contract(o):
 return {'roles':o['roles'],'functions':[{k:v for k,v in f.items()if k!='ports'}|{'ports':[{k:v for k,v in p.items()if k!='usr'}for p in f['ports']]}for f in o['functions']]}
