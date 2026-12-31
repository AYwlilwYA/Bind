"""Read actual official libclang main-file cursor AST, not a compiler simulator.
Only bounded self-selected local source; path and library digest supplied by caller.
"""
import ctypes as C, hashlib,json,sys
from pathlib import Path
class CXString(C.Structure):_fields_=[('data',C.c_void_p),('flags',C.c_uint)]
class CXCursor(C.Structure):_fields_=[('kind',C.c_int),('xdata',C.c_int),('data',C.c_void_p*3)]
class CXType(C.Structure):_fields_=[('kind',C.c_int),('data',C.c_void_p*2)]
class CXLocation(C.Structure):_fields_=[('ptr_data',C.c_void_p*2),('int_data',C.c_uint)]
def capture(source,library,expected_library_sha):
 source=Path(source);library=Path(library);assert source.is_file() and source.stat().st_size<=16384 and library.is_file() and hashlib.sha256(library.read_bytes()).hexdigest()==expected_library_sha
 lib=C.CDLL(str(library.resolve()))
 def fn(n,ret,*args):f=getattr(lib,n);f.restype=ret;f.argtypes=list(args);return f
 idx=fn('clang_createIndex',C.c_void_p,C.c_int,C.c_int);drop_idx=fn('clang_disposeIndex',None,C.c_void_p)
 parse=fn('clang_parseTranslationUnit2',C.c_int,C.c_void_p,C.c_char_p,C.POINTER(C.c_char_p),C.c_int,C.c_void_p,C.c_uint,C.c_uint,C.POINTER(C.c_void_p));drop=fn('clang_disposeTranslationUnit',None,C.c_void_p)
 get=fn('clang_getCString',C.c_char_p,CXString);free=fn('clang_disposeString',None,CXString)
 def st(x):
  try:return (get(x)or b'').decode('utf-8')
  finally:free(x)
 version=fn('clang_getClangVersion',CXString);kind=fn('clang_getCursorKindSpelling',CXString,C.c_int);spelling=fn('clang_getCursorSpelling',CXString,CXCursor);ct=fn('clang_getCursorType',CXType,CXCursor);result=fn('clang_getCursorResultType',CXType,CXCursor);ts=fn('clang_getTypeSpelling',CXString,CXType);size=fn('clang_Type_getSizeOf',C.c_longlong,CXType);defin=fn('clang_isCursorDefinition',C.c_uint,CXCursor);loc=fn('clang_getCursorLocation',CXLocation,CXCursor);main=fn('clang_Location_isFromMainFile',C.c_int,CXLocation);bc=fn('clang_getCursorBinaryOperatorKind',C.c_int,CXCursor);bs=fn('clang_getBinaryOperatorKindSpelling',CXString,C.c_int)
 root=fn('clang_getTranslationUnitCursor',CXCursor,C.c_void_p);VC=C.CFUNCTYPE(C.c_uint,CXCursor,CXCursor,C.c_void_p);visit=fn('clang_visitChildren',C.c_uint,CXCursor,VC,C.c_void_p);diag_count=fn('clang_getNumDiagnostics',C.c_uint,C.c_void_p)
 ix=idx(0,0);tu=C.c_void_p();args=[b'-std=c11'];arr=(C.c_char_p*len(args))(*args)
 try:
  assert parse(ix,str(source).encode(),arr,len(args),None,0,0,C.byref(tu))==0 and tu and diag_count(tu)==0
  count=0
  def record(c,depth):
   nonlocal count
   count+=1;assert count<=512 and depth<=32 and main(loc(c));k=st(kind(c.kind));t=ct(c);d={'kind':k,'spelling':st(spelling(c)),'type':{'spelling':st(ts(t)),'bytes':int(size(t))},'children':[]}
   if k=='FunctionDecl':
    rt=result(c);d['definition']=bool(defin(c));d['result']={'spelling':st(ts(rt)),'bytes':int(size(rt))}
   if k=='BinaryOperator':d['operator']=st(bs(bc(c)))
   errors=[]
   @VC
   def child(x,parent,unused):
    try:d['children'].append(record(x,depth+1));return 1
    except BaseException as e:errors.append(e);return 0
   visit(c,child,None)
   if errors:raise errors[0]
   return d
  rows=[];errors=[]
  @VC
  def first(c,parent,unused):
   try:
    if main(loc(c)):rows.append(record(c,0))
    return 1
   except BaseException as e:errors.append(e);return 0
  visit(root(tu),first,None)
  if errors:raise errors[0]
  return {'version':st(version()),'api':'official libclang cursor traversal','arguments':['-std=c11'],'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'library_sha256':expected_library_sha,'diagnostics':0,'cursor_count':count,'main_file_ast':rows}
 finally:
  if tu:drop(tu)
  drop_idx(ix)
if __name__=='__main__':print(json.dumps(capture(*sys.argv[1:]),sort_keys=True,separators=(',',':')))
