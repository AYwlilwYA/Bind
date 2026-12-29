"""Inspect actual existing reviewed SQLite provider's C pointer declarations
via already installed official libclang API. Not official sqlite3.h.
No SQLite code is loaded/executed by this metadata component."""
import json,sys,hashlib
from pathlib import Path
CLANG_PIN='48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697'
SRC_PIN='d833c521a403bc93f8c390f838d8fe97a704493c261e7b6dddcfe5685509cc64'
CUT_PIN='9944ebb946df81b8f0aa59aa2839714cb9c315c1955b62df38715cd38f5f0853'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def main():
 module,src,inc=map(Path,sys.argv[1:]);need(sha(module)==CLANG_PIN and sha(src)==SRC_PIN and sha(inc/'sqlite3_opaque_api_cut.h')==CUT_PIN,'exact reviewed provider/API cut/AST component required')
 sys.path.insert(0,str(module.parent));import clang_meta as c
 need(Path(c.__file__).resolve()==module.resolve(),'exact pinned AST module')
 c.ARGS[:]=['-x','c','-std=gnu11','-target','x86_64-linux-gnu','-nostdinc','-I',str(inc),'-isystem','/usr/lib/gcc/x86_64-linux-gnu/14/include','-isystem','/usr/include/x86_64-linux-gnu','-isystem','/usr/include']
 SIZE=c.fn('clang_Type_getSizeOf',c.C.c_longlong,c.Type);POINTER=c.fn('clang_getPointeeType',c.Type,c.Type);KIND=c.fn('clang_getTypeKindSpelling',c.CXString,c.U);VAR=c.fn('clang_isFunctionTypeVariadic',c.U,c.Type);CONV=c.fn('clang_getFunctionTypeCallingConv',c.U,c.Type);NARGS=c.fn('clang_getNumArgTypes',c.I,c.Type);ARG=c.fn('clang_getArgType',c.Type,c.Type,c.U);RET=c.fn('clang_getResultType',c.Type,c.Type)
 with c.Translation(src)as t:
  groups={};errors=[]
  @c.Visit
  def cb(v,p,_):
   try:
    n=c.text(c.spell(v))
    if c.text(c.kindspell(v.kind))!='StructDecl' or n not in ('Api','SnapshotApi')or Path(c.location(v)['path']).resolve()!=src.resolve():return 1
    need(n not in groups,'exact unique provider API struct')
    rows={}
    @c.Visit
    def fld(y,p,_):
     try:
      if c.text(c.kindspell(y.kind))!='FieldDecl':return 1
      name=c.text(c.spell(y));typ=c.ctype(y);q=c.canonical(typ);need(c.text(KIND(q.kind))=='Pointer' and SIZE(q)==8,'actual LP64 function pointer declaration')
      ft=c.canonical(POINTER(q));arity=NARGS(ft);need(c.text(KIND(ft.kind))=='FunctionProto'and CONV(ft)==1 and arity>=0,'exact C calling convention/prototype')
      rows['sqlite3_'+name]={'symbol':'sqlite3_'+name,'actual_reviewed_provider_field':name,'declaration':c.type_meta(typ),'pointer_bits':SIZE(q)*8,'calling_convention':CONV(ft),'variadic':bool(VAR(ft)),'params':[c.type_meta(ARG(ft,i))for i in range(arity)],'result':c.type_meta(RET(ft)),'scope':'internal fixed reviewed provider pointer; NOT public arbitrary C callable'}
      return 1
     except Exception as e:errors.append(e);return 0
    c.visit(v,fld,None);groups[n]=rows;return 1
   except Exception as e:errors.append(e);return 0
  c.visit(c.root(t.tu),cb,None)
  if errors:raise errors[0]
  need(set(groups)=={'Api','SnapshotApi'}and len(groups['Api'])==35 and set(groups['SnapshotApi'])=={'sqlite3_serialize','sqlite3_deserialize','sqlite3_malloc64','sqlite3_free'},'actual reviewed provider API field set differs')
  deps=t.include_lock(allowed_local=[inc/'bind_c_abi.h',inc/'sqlite3_opaque_api_cut.h'])
  need(sha(src)==SRC_PIN and sha(inc/'sqlite3_opaque_api_cut.h')==CUT_PIN,'reviewed source changed')
  print(json.dumps({'ok':True,'source_basis':'actual reviewed provider opaque function-pointer fields, not official SQLite header or inferred DSO signature','actual_libclang_version':c.text(c.version()),'actual_libclang_sha256':c.LIB_SHA,'source_sha256':SRC_PIN,'opaque_api_cut_sha256':CUT_PIN,'diagnostics':t.diagnostics,'include_lock':deps,'provider_api_groups':groups},sort_keys=True,separators=(',',':')))
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'ok':False,'code':'E_C_DECLARATION','error':str(e)}));sys.exit(1)
