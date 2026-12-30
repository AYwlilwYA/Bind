"""Actual local libclang C ABI metadata only. This is a small fixed public
C API cut, not a parser of C++ syntax or a machine-code compiler.
"""
from pathlib import Path
import ctypes as C,sys,json,hashlib
LIB=Path('/usr/lib/x86_64-linux-gnu/libclang-19.so.19')
LIB_SHA='a376ffcb5b1714685f7deec6ba344cf5e1eadde83c7ccb74bd557d75f9096b6d'
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for v in iter(lambda:f.read(1024*1024),b''):h.update(v)
    return h.hexdigest()
assert sha(LIB)==LIB_SHA
lib=C.CDLL(str(LIB))
# Public libclang by-value C transport types from stable clang-c/Index.h
# and CXString.h ABI. No private Clang AST structure/layout is read.
class CXString(C.Structure):_fields_=[('data',C.c_void_p),('flags',C.c_uint)]
class Cursor(C.Structure):_fields_=[('kind',C.c_uint),('xdata',C.c_int),('data',C.c_void_p*3)]
class Type(C.Structure):_fields_=[('kind',C.c_uint),('data',C.c_void_p*2)]
class Loc(C.Structure):_fields_=[('ptr_data',C.c_void_p*2),('int_data',C.c_uint)]
assert C.sizeof(Cursor)==32 and C.sizeof(Type)==24 and C.sizeof(CXString)==16 and C.sizeof(Loc)==24
P=C.c_void_p;U=C.c_uint;I=C.c_int;Z=C.c_char_p
Visit=C.CFUNCTYPE(U,Cursor,Cursor,P)
def fn(n,ret,*args):
    v=getattr(lib,n);v.restype=ret;v.argtypes=list(args);return v
cstr=fn('clang_getCString',Z,CXString);dispose=fn('clang_disposeString',None,CXString)
def text(v):
    try:return (cstr(v) or b'').decode('utf-8','replace')
    finally:dispose(v)
create=fn('clang_createIndex',P,I,I);destroy_idx=fn('clang_disposeIndex',None,P)
parse=fn('clang_parseTranslationUnit2',I,P,Z,C.POINTER(Z),I,P,U,U,C.POINTER(P))
delete=fn('clang_disposeTranslationUnit',None,P)
root=fn('clang_getTranslationUnitCursor',Cursor,P)
visit=fn('clang_visitChildren',U,Cursor,Visit,P)
loc=fn('clang_getCursorLocation',Loc,Cursor);main=fn('clang_Location_isFromMainFile',I,Loc)
spell=fn('clang_getCursorSpelling',CXString,Cursor);display=fn('clang_getCursorDisplayName',CXString,Cursor)
kindspell=fn('clang_getCursorKindSpelling',CXString,U)
ctype=fn('clang_getCursorType',Type,Cursor);typespell=fn('clang_getTypeSpelling',CXString,Type);canonical=fn('clang_getCanonicalType',Type,Type)
ref=fn('clang_getCursorReferenced',Cursor,Cursor);null=fn('clang_Cursor_isNull',I,Cursor)
usr=fn('clang_getCursorUSR',CXString,Cursor);mangle=fn('clang_Cursor_getMangling',CXString,Cursor)
methodconst=fn('clang_CXXMethod_isConst',U,Cursor);methodstatic=fn('clang_CXXMethod_isStatic',U,Cursor)
access=fn('clang_getCXXAccessSpecifier',U,Cursor)
exc=fn('clang_getCursorExceptionSpecificationType',I,Cursor)
nargs=fn('clang_Cursor_getNumArguments',I,Cursor);arg=fn('clang_Cursor_getArgument',Cursor,Cursor,U)
result=fn('clang_getCursorResultType',Type,Cursor)
exp=fn('clang_getExpansionLocation',None,Loc,C.POINTER(P),C.POINTER(U),C.POINTER(U),C.POINTER(U))
fname=fn('clang_getFileName',CXString,P)
diags=fn('clang_getNumDiagnostics',U,P);diag=fn('clang_getDiagnostic',P,P,U);severity=fn('clang_getDiagnosticSeverity',U,P)
diagfmt=fn('clang_formatDiagnostic',CXString,P,U);ddiag=fn('clang_disposeDiagnostic',None,P)
version=fn('clang_getClangVersion',CXString)
Inclusion=C.CFUNCTYPE(None,P,C.POINTER(Loc),U,P)
get_inclusions=fn('clang_getInclusions',None,P,Inclusion,P)
semantic_parent=fn('clang_getCursorSemanticParent',Cursor,Cursor)
ARGS=['-x','c++','-std=c++20','-target','x86_64-linux-gnu','-D_GLIBCXX_USE_CXX11_ABI=1','-nostdinc',
       '-isystem','/usr/include/c++/14','-isystem','/usr/include/x86_64-linux-gnu/c++/14',
       '-isystem','/usr/include/c++/14/backward','-isystem','/usr/lib/gcc/x86_64-linux-gnu/14/include',
       '-isystem','/usr/include/x86_64-linux-gnu','-isystem','/usr/include']
def location(c):
    f=P();line=U();col=U();off=U();exp(loc(c),C.byref(f),C.byref(line),C.byref(col),C.byref(off))
    return {'path':text(fname(f)) if f else None,'line':line.value,'column':col.value}
def type_meta(t):
    return {'spelling':text(typespell(t)),'canonical':text(typespell(canonical(t)))}
def cursor_meta(c):
    typ=ctype(c)
    return {'kind':text(kindspell(c.kind)),'name':text(spell(c)),'display':text(display(c)),'type':type_meta(typ),
            'usr':text(usr(c)), 'location':location(c)}
def method_meta(c):
    d=cursor_meta(c);n=nargs(c);d.update({'owner':type_meta(ctype(semantic_parent(c))),'owner_usr':text(usr(semantic_parent(c))),'mangling':text(mangle(c)),'const':bool(methodconst(c)), 'static':bool(methodstatic(c)), 'access':access(c),'exception_specification':exc(c),
        'parameters':[dict(name=text(spell(arg(c,i))),**type_meta(ctype(arg(c,i))))for i in range(max(n,0))],'result':type_meta(result(c))});return d
class Translation:
    def __init__(self,path,extra_args=()):
        self.path=str(Path(path).resolve());self.index=create(0,0);self.tu=P();self.diagnostics=[]
        args=ARGS+list(extra_args)
        arr=(Z*len(args))(*(a.encode()for a in args))
        rc=parse(self.index,self.path.encode(),arr,len(args),None,0,0,C.byref(self.tu))
        if rc or not self.tu:destroy_idx(self.index);raise ValueError('actual libclang parse failed rc='+str(rc))
        for i in range(diags(self.tu)):
            d=diag(self.tu,i);self.diagnostics.append({'severity':severity(d),'text':text(diagfmt(d,0))});ddiag(d)
        if any(d['severity']>=3 for d in self.diagnostics):
            self.close();raise ValueError(json.dumps(self.diagnostics,ensure_ascii=False))
    def close(self):
        delete(self.tu);destroy_idx(self.index);self.tu=P()
    def __enter__(self):return self
    def __exit__(self,*_):self.close()
    def selected_declarations(self):
        rows={};errors=[]
        @Visit
        def outer(c,parent,_):
            try:
                if not main(loc(c)):return 1
                name=text(spell(c));k=text(kindspell(c.kind))
                if (k=='VarDecl' and name.startswith('pick_')) or (k=='FunctionDecl' and name.startswith(('ctor_','dtor_'))):
                    selections={}
                    @Visit
                    def inner(child,parent,_):
                        try:
                            q=ref(child)
                            if not null(q) and text(kindspell(q.kind)) in ('CXXMethod','CXXConstructor','CXXDestructor'):
                                m=method_meta(q)
                                selections[m['usr']]=m
                            return 2
                        except Exception as e:errors.append(e);return 0
                    visit(c,inner,None)
                    if len(selections)!=1:raise ValueError(f'{name}: actual selection not unique: {list(selections)}')
                    rows[name]=next(iter(selections.values()));return 1
                return 2
            except Exception as e:errors.append(e);return 0
        visit(root(self.tu),outer,None)
        if errors:raise errors[0]
        return rows
    def include_lock(self,allowed_local=()):
        from pathlib import Path
        files={};errors=[]
        @Inclusion
        def cb(f,stack,n,_):
            try:
                path=Path(text(fname(f))).resolve()
                if path==Path(self.path):return
                if path not in tuple(Path(x).resolve() for x in allowed_local) and not (path.is_relative_to('/usr/include') or path.is_relative_to('/usr/lib/gcc/x86_64-linux-gnu/14/include') or path.is_relative_to('/usr/lib/linux/uapi')):
                    raise ValueError('untrusted include '+str(path))
                files[str(path)]={'sha256':sha(path),'bytes':path.stat().st_size}
            except Exception as e:errors.append(e)
        get_inclusions(self.tu,cb,None)
        if errors:raise errors[0]
        return dict(sorted(files.items()))
    def walk_main(self):
        rows=[]
        @Visit
        def cb(c,parent,_):
            if not main(loc(c)):return 1
            r=cursor_meta(c);r['parent']=text(spell(parent));q=ref(c)
            if not null(q):
                r['reference']=method_meta(q) if text(kindspell(q.kind)) in ('CXXMethod','CXXConstructor','CXXDestructor') else cursor_meta(q)
            rows.append(r);return 2
        visit(root(self.tu),cb,None);return rows
if __name__=='__main__':
    with Translation(sys.argv[1]) as t:
        x={'libclang_version':text(version()),'diagnostics':t.diagnostics,'main_ast':t.walk_main()}
        print(json.dumps(x,sort_keys=True,indent=2))
