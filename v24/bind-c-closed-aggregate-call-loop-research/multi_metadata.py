"""Read-only official libclang19 AST/type/layout supplement to GCC raw/SSA."""
import pathlib,sys,json,hashlib
P=pathlib.Path; A=P(__file__).resolve().parent;D=A.parent; M=D/'bind-c-structured-control-project-v136'
def need(x,m):
 if not x:raise ValueError(m)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
need(h(M/'clang_meta.py')=='48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697','exact original libclang metadata binding')
sys.path.insert(0,str(M));import clang_meta as L
C=L.C; U=L.U; I=L.I; Cursor=L.Cursor; Type=L.Type
SIZE=L.fn('clang_Type_getSizeOf',C.c_longlong,Type)
ALIGN=L.fn('clang_Type_getAlignOf',C.c_longlong,Type)
OFFSET=L.fn('clang_Cursor_getOffsetOfField',C.c_longlong,Cursor)
DECL=L.fn('clang_getTypeDeclaration',Cursor,Type)
UNDER=L.fn('clang_getTypedefDeclUnderlyingType',Type,Cursor)
ARRSIZE=L.fn('clang_getArraySize',C.c_longlong,Type)
ARRELEM=L.fn('clang_getArrayElementType',Type,Type)
ISDEF=L.fn('clang_isCursorDefinition',U,Cursor)
GETDEF=L.fn('clang_getCursorDefinition',Cursor,Cursor)
GETCAN=L.fn('clang_getCanonicalCursor',Cursor,Cursor)
EQ=L.fn('clang_equalCursors',U,Cursor,Cursor)
KIND=L.fn('clang_getTypeKindSpelling',L.CXString,U)
LINK=L.fn('clang_getCursorLinkage',U,Cursor)
VAR=L.fn('clang_isFunctionTypeVariadic',U,Type)
CONV=L.fn('clang_getFunctionTypeCallingConv',U,Type)
NARGS_T=L.fn('clang_getNumArgTypes',I,Type)
CONST=L.fn('clang_isConstQualifiedType',U,Type)
VOL=L.fn('clang_isVolatileQualifiedType',U,Type)
BIT=L.fn('clang_Cursor_isBitField',U,Cursor)
BIN=L.fn('clang_Cursor_getBinaryOpcode',U,Cursor);BINT=L.fn('clang_getBinaryOperatorKindSpelling',L.CXString,U)
UN=L.fn('clang_getCursorUnaryOperatorKind',U,Cursor);UNT=L.fn('clang_getUnaryOperatorKindSpelling',L.CXString,U)
# Actual source GCC-compatible compilation target, not C++ or fallback parser.
L.ARGS[:]=['-x','c','-std=gnu11','-target','x86_64-linux-gnu','-nostdinc',
 '-isystem','/usr/lib/gcc/x86_64-linux-gnu/14/include',
 '-isystem','/usr/include/x86_64-linux-gnu','-isystem','/usr/include']
def k(c):return L.text(L.kindspell(c.kind))
def nm(c):return L.text(L.spell(c))
def uid(c):return L.text(L.usr(c))
def ch(c):
 out=[]
 @L.Visit
 def f(v,p,_):out.append(v);return 1
 L.visit(c,f,None);return out
def ident(c):
 d=L.cursor_meta(c);need(not L.null(c),'actual non-null semantic cursor')
 return d
def tinfo(t,depth=0):
 need(depth<5,'finite type nesting')
 t=L.canonical(t);z=L.text(KIND(t.kind));sz=SIZE(t);al=ALIGN(t);x=dict(kind=z,canonical=L.text(L.typespell(t)),bytes=sz,alignment_bytes=al,const=bool(CONST(t)),volatile=bool(VOL(t)))
 if z=='ConstantArray':
  x.update(count=ARRSIZE(t),element=tinfo(ARRELEM(t),depth+1));need(x['count']>0 and x['count']*x['element']['bytes']==sz,'actual array size exact')
 elif z=='Record':
  o=DECL(t);need(k(o)=='StructDecl'and ISDEF(o) and uid(o),'actual defined record identity')
  x['declaration']=ident(o);fields=[]
  for f in ch(o):
   need(k(f)=='FieldDecl' and EQ(L.semantic_parent(f),o) and not BIT(f),'actual ordinary field owned by record')
   ft=tinfo(L.ctype(f),depth+1);off=OFFSET(f)
   need(uid(f) and off>=0 and off+ft['bytes']*8<=sz*8,'actual field layout')
   fields.append(dict(declaration=ident(f),bit_offset=off,type=ft))
  need(fields and len({uid(f)for f in ch(o)})==len(fields),'all actual field identities distinct')
  x['fields']=fields
 return x
def sig(c):
 t=L.canonical(L.ctype(c));count=L.nargs(c)
 need(count>=0 and count==NARGS_T(t)and not VAR(t)and CONV(t)==1,'actual C prototype')
 return {'declaration':ident(c),'linkage':LINK(c),'definition':bool(ISDEF(c)),'result':tinfo(L.result(c)),'parameters':[{'declaration':ident(L.arg(c,i)),'type':tinfo(L.ctype(L.arg(c,i)))}for i in range(count)]}
def probe(p,symbol,source_sha):
 p=P(p);header=p.parent/'bind_checked_width.h'
 need(h(p)==source_sha,'exact captured C source')
 need(h(header)=='2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc','exact existing helper header')
 with L.Translation(p,extra_args=('-I'+str(p.parent),))as t:
  top=[c for c in ch(L.root(t.tu))if L.main(L.loc(c))]
  need(all(k(c) in ('TypedefDecl','StructDecl','FunctionDecl') for c in top),'closed main declarations only')
  f=[c for c in top if k(c)=='FunctionDecl' and ISDEF(c)]
  need(len(f)==2 and len({nm(x)for x in f})==2,'actual two distinct defined functions')
  defs={uid(x):x for x in f}; selected=[x for x in f if nm(x)==symbol];need(len(selected)==1,'unique explicit selected function')
  fn=selected[0];root=sig(fn)
  need(all(LINK(x)==2 for x in f),'static closed definitions')
  calls=[];members=[];designated=[];arrays=[];locals_=[];ast_kinds=[];ops=[];refs=[]
  def scan(c):
   kind=k(c);ast_kinds.append(kind)
   if kind in ('BinaryOperator','UnaryOperator'):
    op=L.text(BINT(BIN(c))) if kind=='BinaryOperator' else L.text(UNT(UN(c)))
    ops.append({'kind':kind,'operator':op,'use':ident(c)})
   if kind=='DeclRefExpr':
    r=L.ref(c);need(not L.null(r),'actual referenced declaration')
    if k(r) in ('ParmDecl','VarDecl'):need(EQ(L.semantic_parent(r),fn),'actual selected-function local/formal reference only')
    else:
     d=GETDEF(r);need(k(r)=='FunctionDecl' and not L.null(d) and EQ(GETCAN(r),GETCAN(d)) and (P(L.location(d)['path']).resolve()==header.resolve() or (uid(d) in defs and EQ(d,defs[uid(d)]))),'exact closed helper or actual user definition ref')
    refs.append({'use':ident(c),'reference':ident(r)})
   if kind=='VarDecl':
    need(not VOL(L.ctype(c)) and not CONST(L.ctype(c)),'unqualified local')
    locals_.append(dict(declaration=ident(c),type=tinfo(L.ctype(c))))
   if kind=='CallExpr':
    r=L.ref(c);need(not L.null(r)and k(r)=='FunctionDecl','actual direct call reference')
    d=GETDEF(r);need(not L.null(d)and ISDEF(d)and EQ(GETCAN(r),GETCAN(d)),'actual call reference exact definition')
    need(P(L.location(d)['path']).resolve()==header.resolve() or (uid(d) in defs and EQ(d,defs[uid(d)])),'call actual canonical definition within closure')
    calls.append(dict(call=ident(c),reference=ident(r),definition=sig(d),canonical_same_decl=True))
   if kind=='MemberRefExpr':
    r=L.ref(c);need(k(r)=='FieldDecl','actual member reference to field')
    members.append(dict(use=ident(c),actual_field=ident(r),bit_offset=OFFSET(r),owner=ident(L.semantic_parent(r))))
   if kind=='MemberRef':
    r=L.ref(c);need(k(r)=='FieldDecl','actual designated initializer field reference')
    designated.append(dict(use=ident(c),actual_field=ident(r),bit_offset=OFFSET(r),owner=ident(L.semantic_parent(r))))
   if kind=='ArraySubscriptExpr':
    arrays.append(dict(use=ident(c),element=tinfo(L.ctype(c)),children=[ident(q)for q in ch(c)]))
   for q in ch(c):scan(q)
  scan(fn)
  return dict(actual_libclang_version=L.text(L.version()),actual_libclang_sha256=L.LIB_SHA,actual_source_sha256=h(p),actual_header_sha256=h(header),actual_args=L.ARGS,actual_diagnostics=t.diagnostics,actual_selected_signature=root,actual_closed_definitions=[sig(x)for x in f],actual_typedefs=[{'declaration':ident(c),'underlying':tinfo(UNDER(c))}for c in top if k(c)=='TypedefDecl'],actual_calls=calls,actual_members=members,actual_designated_fields=designated,actual_arrays=arrays,actual_locals=locals_,actual_AST_kinds=ast_kinds,actual_AST_operators=ops,actual_decl_refs=refs,actual_includes=t.include_lock([header]))
