"""Existing ordinary scalar/list control from exact libclang CXXForRangeStmt.
No C++ parser, pointer value, new core primitive, or nominal-role bypass.
"""
from pod_bridge import *
STORAGE=fn('clang_Cursor_getStorageClass',U,Cursor);TLS=fn('clang_getCursorTLSKind',U,Cursor)
UN=fn('clang_getCursorUnaryOperatorKind',U,Cursor);UNSPELL=fn('clang_getUnaryOperatorKindSpelling',CXString,U)
def K(v):return {'op':'const','value':v}
def R(n):return {'op':'ref','id':n}
def P(n,*a):return {'op':'prim','name':n,'args':list(a)}
def B(k,v):return {'op':'bind','target':k,'value':v}
def array_type(t):return isinstance(t,dict)and set(t)=={'list'}
def lower_body(imp,c,role_control=False):
 owner=imp.funcs[identity(c)];a=kids(c)
 need(all(k(x)in ('TypeRef','NamespaceRef','ParmDecl','CompoundStmt')for x in a),'E_CPP_SCOPE','complete scalar free function declaration')
 blocks=[x for x in a if k(x)=='CompoundStmt'];need(len(blocks)==1,'E_CPP_SCOPE','one compound function body')
 imp.locals={};labels={p['name']for p in owner['ports']};display=[];ranges=[];indexed=[];count=0
 def val(c,ty=None):
  v,t,_=imp.expression(c,owner);need(ty is None or ty==t,'E_CPP_TYPE','exact declared scalar/array expression type');return v,t
 def local(c,t,mutable,extent=None,range_item=False,index_limit=None):
  n=ident(name(c));u=identity(c)
  need(n not in labels and bool(u)and u not in imp.locals,'E_CPP_ID','unique source name and actual local declaration')
  need(STORAGE(c)==1 and TLS(c)==0 and not VOL(canonical(ctype(c))),'E_CPP_SCOPE','automatic nonvolatile local only; no static/thread-local storage')
  ident0='l'+str(len(display));row={'id':ident0,'name':n,'type':t,'mutable':mutable}
  if extent is not None:row['fixed_extent']=extent
  if range_item:row['range_item']=True
  if index_limit is not None:row['index_limit']=index_limit
  display.append(row);labels.add(n);imp.locals[u]={'abi_name':ident0,'type':t,'mutable':mutable,**({'fixed_extent':extent}if extent is not None else{}),**({'index_limit':index_limit}if index_limit is not None else{})};return ident0
 def block(c,depth=0):
  nonlocal count
  need(k(c)=='CompoundStmt' and depth<=16,'E_CPP_SCOPE','explicit bounded compound blocks')
  before=imp.locals.copy();out=[]
  for x in kids(c):
   count+=1;need(count<=512,'E_RESOURCE','bounded source control statement count');tag=k(x);ch=kids(x)
   if tag=='DeclStmt':
    need(len(ch)==1 and k(ch[0])=='VarDecl','E_CPP_SCOPE','single initialized local declaration')
    v=ch[0];vt=canonical(ctype(v));parts=[z for z in kids(v)if k(z)not in ('TypeRef','NamespaceRef')]
    t=imp.typename(vt,view=True,array=True);ext=ARRAY_SIZE(vt);mutable=not CONST(vt)
    if ext>=0:
     need(not mutable and array_type(t)and t['list']in ('i64','bool')and 1<=ext<=64 and len(parts)==2 and k(parts[0])=='IntegerLiteral'and constant(parts[0])==ext and k(parts[1])=='InitListExpr','E_CPP_SCOPE','exact const local fixed scalar array with complete explicit initializer')
     value,_=val(parts[1],t);target=local(v,t,False,ext)
    else:
     need((t in ('i64','bool') or role_control and isinstance(t,dict)and set(t)=={'role'}and not mutable)and len(parts)==1,'E_CPP_SCOPE','explicit initialized scalar or immutable by-value POD local')
     value,_=val(parts[0],t);target=local(v,t,mutable)
    out.append(B(target,value));continue
   if tag=='BinaryOperator' and text(BINSPELL(BIN(x)))=='=':
    need(len(ch)==2 and k(ch[0])=='DeclRefExpr','E_CPP_SCOPE','assignment only to exact local scalar, never array/member/alias')
    y=imp.locals.get(identity(ref(ch[0])));need(y and y['mutable']and y['type']in ('i64','bool'),'E_CPP_SCOPE','mutable automatic scalar local required')
    v,_=val(ch[1],y['type']);out.append(B(y['abi_name'],v));continue
   if tag=='IfStmt':
    need(len(ch)in (2,3) and all(k(z)=='CompoundStmt'for z in ch[1:]),'E_CPP_SCOPE','explicit compound if/else; no init, declaration condition or noncompound arm')
    cond,_=val(ch[0],'bool');yes=block(ch[1],depth+1);no=block(ch[2],depth+1)if len(ch)==3 else []
    need(yes and (len(ch)==2 or no),'E_CPP_SCOPE','nonempty conditional arms')
    out.append({'op':'activate','mode':'once','cond':cond,'body':yes,'else':no});continue
   if tag=='ForStmt':
    need(len(ch)==4 and k(ch[0])=='DeclStmt' and k(ch[1])=='BinaryOperator' and k(ch[2])=='UnaryOperator' and k(ch[3])=='CompoundStmt','E_CPP_SCOPE','exact bounded indexed for initialization/condition/increment/block')
    a=kids(ch[0]);need(len(a)==1 and k(a[0])=='VarDecl','E_CPP_SCOPE','one actual fresh loop index declaration');v=a[0];vt=canonical(ctype(v));parts=kids(v)
    need(exact(vt)=='long' and not CONST(vt)and not VOL(vt)and len(parts)==1 and k(parts[0])=='IntegerLiteral'and exact(ctype(parts[0]))=='long'and constant(parts[0])==0,'E_CPP_SCOPE','fresh exact LP64 long index initialized with literal zero')
    u=identity(v);cond=kids(ch[1]);need(text(BINSPELL(BIN(ch[1])))=='<'and len(cond)==2 and exact(ctype(ch[1]))=='bool'and exact(ctype(cond[0]))=='long'and exact(ctype(cond[1]))=='long'and k(cond[1])=='IntegerLiteral','E_CPP_SCOPE','exact index < bounded long literal')
    left=cond[0]
    while k(left) in ('UnexposedExpr','ParenExpr'):
     xs=kids(left);need(len(xs)==1 and exact(ctype(left))==exact(ctype(xs[0])),'E_CPP_TYPE','exact index reference identity');left=xs[0]
    need(k(left)=='DeclRefExpr'and identity(ref(left))==u,'E_CPP_SCOPE','exact original loop index in comparison')
    bound=constant(cond[1]);need(1<=bound<=64,'E_CPP_SCOPE','positive fixed index bound at most 64')
    inc=kids(ch[2]);need(text(UNSPELL(UN(ch[2])))=='++'and len(inc)==1 and k(inc[0])=='DeclRefExpr'and identity(ref(inc[0]))==u and exact(ctype(ch[2]))=='long','E_CPP_SCOPE','actual unit prefix/postfix increment of same index')
    before_index=imp.locals.copy();ix=local(v,'i64',False,index_limit=bound);statements=block(ch[3],depth+1);imp.locals=before_index;need(statements,'E_CPP_SCOPE','nonempty indexed loop body')
    indexed.append({'index':ix,'limit':bound});out.extend([B(ix,K(0)),{'op':'activate','mode':'keep','cond':P('lt',R(ix),K(bound)),'body':[*statements,B(ix,P('add',R(ix),K(1)))],'else':[]}]);continue
   if tag=='CXXForRangeStmt':
    need(len(ch)==3 and k(ch[0])=='VarDecl'and k(ch[2])=='CompoundStmt','E_CPP_SCOPE','range-for over exact fixed scalar array by value, explicit block')
    item,arr,body=ch;member=None
    if k(arr)=='DeclRefExpr':
     v=imp.locals.get(identity(ref(arr)));need(v and v.get('fixed_extent') and not v['mutable']and array_type(v['type']),'E_CPP_SCOPE','range source must be actual const local array declaration')
     arrval=R(v['abi_name']);extent=v['fixed_extent'];et=v['type']['list']
    elif role_control and k(arr)=='MemberRefExpr':
     f=imp.fields.get(identity(ref(arr)));need(f and f.get('fixed_extent') and array_type(f['type']),'E_CPP_SCOPE','actual known fixed POD array member')
     arrval,t,tr=imp.expression(arr,owner);need(not tr and t==f['type'],'E_CPP_SCOPE','inert immutable value POD member only')
     # Only a direct field chain rooted in a reviewed by-value parameter or
     # immutable local. No temporary/pointer/method/overloaded iterator.
     y=arrval
     while y.get('op')=='get_role':y=y['value']
     need(y.get('op')=='ref','E_CPP_SCOPE','immutable by-value member chain root required')
     extent=f['fixed_extent'];et=t['list'];member=arrval
    else:raise Refusal('E_CPP_SCOPE','unsupported range expression; no pointer/iterator')
    it=canonical(ctype(item));need(CONST(it)and imp.typename(it,view=True)==et and et in ('i64','bool') and len(kids(item))==1,'E_CPP_SCOPE','explicit const scalar by-value iteration variable; no reference/pointer/iterator')
    # CXXForRangeStmt's implicit begin/deref subtree is compiler mechanics,
    # not source pointer semantics. Its recognized range VarDecl and type
    # are sufficient for the fixed-array C++ traversal rule.
    before_item=imp.locals.copy();iid=local(item,et,False,range_item=True);ix='rangeIndex'+str(len(ranges));row={'index':ix,'item':iid,'extent':extent,**({'member':member}if member is not None else {'array':v['abi_name']})};ranges.append(row)
    statements=block(body,depth+1);need(statements,'E_CPP_SCOPE','nonempty range body');imp.locals=before_item
    out.extend([B(ix,K(0)),{'op':'activate','mode':'keep','cond':P('lt',R(ix),K(extent)),'body':[B(iid,P('get',arrval,R(ix))),*statements,B(ix,P('add',R(ix),K(1)))],'else':[]}]);continue
   if tag=='ReturnStmt':
    need(len(ch)==1,'E_CPP_SCOPE','explicit return value');v,_=val(ch[0],owner['returns']);out.append({'op':'end','value':v});continue
   raise Refusal('E_CPP_SCOPE','unsupported actual scalar control statement '+tag)
  imp.locals=before;return out
 body=block(blocks[0])
 need(body and body[-1]['op']=='end','E_CPP_SCOPE','explicit final return required')
 owner['scalar_control']=True
 if display:owner['locals']=display
 if ranges:owner['ranges']=ranges
 if indexed:owner['indexed_ranges']=indexed
 return {'params':{p['abi_name']:p['type']for p in owner['ports']},'returns':owner['returns'],'body':body}

def emit_body(fn,d,expr,typename):
 locals_={v['id']:v for v in d.get('locals',[])};ranges={v['index']:v for v in d.get('ranges',[])};indexed={v['index']:v for v in d.get('indexed_ranges',[])}
 def emit(xs,scope,depth):
  out=[];scope=set(scope);i=0;pre='  '*depth
  while i<len(xs):
   x=xs[i];i+=1;op=x.get('op')
   if op=='bind'and x['target']in indexed:
    z=indexed[x['target']];ix=z['index'];bound=z['limit'];v=locals_.get(ix);need(v and v.get('index_limit')==bound and 1<=bound<=64 and x==B(ix,K(0))and i<len(xs),'E_CPP_SCOPE','exact indexed loop initialization and declaration')
    y=xs[i];i+=1;b=y.get('body',[]);need(y.get('op')=='activate'and y.get('mode')=='keep'and y.get('cond')==P('lt',R(ix),K(bound))and y.get('else')==[]and len(b)>=2 and b[-1]==B(ix,P('add',R(ix),K(1))),'E_CPP_SCOPE','exact proved indexed loop bounds and unit update; edited mechanics not projected')
    name=ident(v['name']);out.append(pre+'for (long '+name+' = 0L; '+name+' < '+str(bound)+'L; ++'+name+') {');out+=emit(b[:-1],scope|{ix},depth+1);out.append(pre+'}');continue
   if op=='bind' and x['target']in ranges:
    q=ranges[x['target']];ix=q['index'];item=q['item'];arr=q.get('array');member=q.get('member');ext=q['extent'];need(x==B(ix,K(0))and i<len(xs)and (member is not None or arr in scope) and item in locals_,'E_CPP_SCOPE','exact prior range index/source');arrval=member if member is not None else R(arr)
    y=xs[i];i+=1;b=y.get('body',[]);need(y.get('op')=='activate'and y.get('mode')=='keep'and y.get('cond')==P('lt',R(ix),K(ext))and y.get('else')==[] and len(b)>=3 and b[0]==B(item,P('get',arrval,R(ix))) and b[-1]==B(ix,P('add',R(ix),K(1))),'E_CPP_SCOPE','exact prior range traversal mechanics; no arbitrary pointer/edited iterator')
    v=locals_[item];need(v.get('range_item'),'E_CPP_SCOPE','exact original range item identity')
    if member is not None:
     y=member
     while y.get('op')=='get_role':y=y['value']
     need(y.get('op')=='ref'and y['id'] in scope|{p['abi_name']for p in d['ports']},'E_CPP_SCOPE','exact original lexical range member base');source=expr(arrval,d)
    else:
     a=locals_[arr];need(a.get('fixed_extent')==ext and a['type']=={'list':v['type']},'E_CPP_SCOPE','exact original local fixed extent');source=ident(a['name'])
    out.append(pre+'for (const '+typename(v['type'])+' '+ident(v['name'])+' : '+source+') {')
    out+=emit(b[1:-1],scope|{item},depth+1);out.append(pre+'}');continue
   if op=='bind':
    k0=x['target'];v=locals_.get(k0);need(v and not v.get('range_item')and 'index_limit'not in v,'E_CPP_ID','exact original ordinary local identity')
    if k0 in scope:
     need(v['mutable']and v['type']in ('i64','bool'),'E_CPP_SCOPE','assignment only to mutable scalar');out.append(pre+ident(v['name'])+' = '+expr(x['value'],d)+';')
    else:
     if 'fixed_extent'in v:
      a=x['value'];ext=v['fixed_extent'];need(a.get('op')=='list'and len(a['items'])==ext,'E_CPP_SCOPE','exact source fixed array initializer')
      out.append(pre+'const '+typename(v['type']['list'])+' '+ident(v['name'])+'['+str(ext)+'] = {'+', '.join(expr(q,d)for q in a['items'])+'};')
     else:out.append(pre+(''if v['mutable']else'const ')+typename(v['type'])+' '+ident(v['name'])+' = '+expr(x['value'],d)+';')
     scope.add(k0)
   elif op=='activate':
    need(x['mode']=='once'and x['body'],'E_CPP_SCOPE','ordinary exact if only');out.append(pre+'if ('+expr(x['cond'],d)+') {');out+=emit(x['body'],scope,depth+1);out.append(pre+'}')
    if x['else']:out[-1]+=' else {';out+=emit(x['else'],scope,depth+1);out.append(pre+'}')
   elif op=='end':out.append(pre+'return '+expr(x['value'],d)+';')
   else:raise Refusal('E_CPP_SCOPE','unsupported ordinary scalar control projection '+str(op))
  return out
 return emit(fn['body'],set(),1)
