"""Genuine libclang19 AST type/declaration/layout metadata bound to exact original C. No execution or lowering."""
import pathlib as P,sys,hashlib,json,re,importlib.util,stat
D=P.Path(sys.argv[1]);src=P.Path(sys.argv[2]);headers=[P.Path(sys.argv[3]),P.Path(sys.argv[4])];mod=P.Path(sys.argv[5])
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();can=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
assert H(mod)=='48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697'
sp=importlib.util.spec_from_file_location('exact_clang_meta',mod);L=importlib.util.module_from_spec(sp);sp.loader.exec_module(L)
C=L.C;U=L.U;I=L.I;Cursor=L.Cursor;Type=L.Type
SIZE=L.fn('clang_Type_getSizeOf',C.c_longlong,Type);ALIGN=L.fn('clang_Type_getAlignOf',C.c_longlong,Type);OFFSET=L.fn('clang_Cursor_getOffsetOfField',C.c_longlong,Cursor);UNDER=L.fn('clang_getTypedefDeclUnderlyingType',Type,Cursor);DECL=L.fn('clang_getTypeDeclaration',Cursor,Type);ARRSIZE=L.fn('clang_getArraySize',C.c_longlong,Type);ARRELEM=L.fn('clang_getArrayElementType',Type,Type);POINTEE=L.fn('clang_getPointeeType',Type,Type);ISDEF=L.fn('clang_isCursorDefinition',U,Cursor);GETDEF=L.fn('clang_getCursorDefinition',Cursor,Cursor);GETCAN=L.fn('clang_getCanonicalCursor',Cursor,Cursor);EQ=L.fn('clang_equalCursors',U,Cursor,Cursor);KIND=L.fn('clang_getTypeKindSpelling',L.CXString,U);LINK=L.fn('clang_getCursorLinkage',U,Cursor);CONST=L.fn('clang_isConstQualifiedType',U,Type);VOL=L.fn('clang_isVolatileQualifiedType',U,Type);BIT=L.fn('clang_Cursor_isBitField',U,Cursor)
L.ARGS[:]=['-x','c','-std=gnu11','-target','x86_64-linux-gnu','-ffreestanding','-fno-builtin','-nostdinc','-isystem','/usr/lib/gcc/x86_64-linux-gnu/14/include','-isystem','/usr/include/x86_64-linux-gnu','-isystem','/usr/include']
names={'statement_args','valid_sql','params_decode','utf8','le'}
k=lambda c:L.text(L.kindspell(c.kind));nm=lambda c:L.text(L.spell(c));uid=lambda c:L.text(L.usr(c))
def children(c):
 out=[]
 @L.Visit
 def f(v,p,_):out.append(v);return 1
 L.visit(c,f,None);return out
def tinfo(t,depth=0):
 assert depth<5
 t=L.canonical(t);kind=L.text(KIND(t.kind));x={'kind':kind,'canonical':L.text(L.typespell(t)),'bytes':SIZE(t),'alignment':ALIGN(t),'const':bool(CONST(t)),'volatile':bool(VOL(t))}
 if kind=='Pointer':x['pointee']=tinfo(POINTEE(t),depth+1)
 elif kind=='ConstantArray':x['count']=ARRSIZE(t);x['element']=tinfo(ARRELEM(t),depth+1)
 elif kind=='Record':x['declaration']=L.cursor_meta(DECL(t))
 return x
def sig(c):
 return {'declaration':L.cursor_meta(c),'linkage':LINK(c),'defined':bool(ISDEF(c)),'result':tinfo(L.result(c)),'parameters':[{'declaration':L.cursor_meta(L.arg(c,i)),'type':tinfo(L.ctype(L.arg(c,i)))}for i in range(L.nargs(c))]}
before={str(p):H(p)for p in [src,*headers,mod,L.LIB]}
with L.Translation(src,extra_args=tuple('-I'+str(x.parent)for x in headers))as tr:
 top=children(L.root(tr.tu)); selected={nm(c):c for c in top if k(c)=='FunctionDecl' and ISDEF(c)and L.main(L.loc(c))and nm(c)in names}
 assert set(selected)==names and all(LINK(x)==2 for x in selected.values())
 defs={uid(x):x for x in selected.values()};records={}
 for c in top:
  if k(c)=='TypedefDecl'and nm(c)in {'BindCArg','BindCResult','Params','Cell'}:
   t=L.canonical(UNDER(c));owner=DECL(t);assert k(owner)=='StructDecl'and ISDEF(owner)
   ff=[]
   for f in children(owner):
    if k(f)!='FieldDecl':continue
    assert EQ(L.semantic_parent(f),owner)and not BIT(f);ft=tinfo(L.ctype(f));off=OFFSET(f)
    assert off>=0 and off+ft['bytes']*8<=SIZE(t)*8;ff.append({'field':L.cursor_meta(f),'bit_offset':off,'type':ft})
   records[nm(c)]={'declaration':L.cursor_meta(owner),'size':SIZE(t),'alignment':ALIGN(t),'fields':ff}
 assert set(records)=={'BindCArg','BindCResult','Params','Cell'}
 functions={}
 for n,fn in selected.items():
  calls=[];members=[];operators=[];locals_=[];kinds=[]
  def walk(c):
   kind=k(c);kinds.append(kind)
   if kind=='CallExpr':
    r=L.ref(c);assert not L.null(r)and k(r)=='FunctionDecl';name=nm(r);d=GETDEF(r)
    if name in names:assert not L.null(d)and uid(d)in defs and EQ(GETCAN(r),GETCAN(d))
    else:assert name in {'memchr','memcmp'} and L.null(d) and P.Path(L.location(r)['path']).resolve().is_relative_to('/usr/include')
    calls.append({'use':L.cursor_meta(c),'callee':name,'declaration':sig(r),'actual_closed_definition':name in names,'canonical_decl':L.cursor_meta(GETCAN(r))})
   if kind=='MemberRefExpr':
    r=L.ref(c);assert k(r)=='FieldDecl';members.append({'use':L.cursor_meta(c),'field':L.cursor_meta(r),'owner':L.cursor_meta(L.semantic_parent(r)),'bit_offset':OFFSET(r)})
   if kind=='VarDecl':locals_.append({'declaration':L.cursor_meta(c),'type':tinfo(L.ctype(c))})
   if kind in ('BinaryOperator','UnaryOperator','ArraySubscriptExpr'):operators.append({'kind':kind,'use':L.cursor_meta(c),'children':[L.cursor_meta(q)for q in children(c)]})
   for z in children(c):walk(z)
  walk(fn);functions[n]={'signature':sig(fn),'calls':calls,'members':members,'locals':locals_,'operators':operators,'kinds':kinds}
 inc=tr.include_lock(headers)
 meta={'actual_libclang_version':L.text(L.version()),'libclang_sha':L.LIB_SHA,'actual_args':L.ARGS,'diagnostics':tr.diagnostics,'input_sha':before,'records':records,'functions':functions,'actual_headers':inc}
(D/'clang-metadata.json').open('xb').write(can(meta))
assert {str(p):H(p)for p in [src,*headers,mod,L.LIB]}==before
assert all(H(P.Path(p))==x['sha256']for p,x in inc.items())
print({n:[x['callee']for x in f['calls']]for n,f in functions.items()})
print({n:(x['size'],x['alignment'])for n,x in records.items()},len(inc),meta['actual_libclang_version'])
