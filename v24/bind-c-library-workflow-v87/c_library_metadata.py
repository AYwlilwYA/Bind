"""Official libclang metadata for the exact reviewed local zlib C header.
Never loads the selected library. No foreign source execution.
"""
import json,sys,hashlib
from pathlib import Path
H=Path('/usr/include/zlib.h')
CLANG_PIN='48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697'
HDR_PIN='55190843e28bfeb23d0fc1afb7d067f4443462b42ad81515cc80872da71c95bf'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def main():
 module=Path(sys.argv[1]);scratch=Path(sys.argv[2]);need(sha(module)==CLANG_PIN and sha(H)==HDR_PIN,'exact installed AST/header pins')
 sys.path.insert(0,str(module.parent));import clang_meta as c
 need(Path(c.__file__).resolve()==module.resolve(),'exact pinned AST module path')
 c.ARGS[:]=['-x','c','-std=c11','-target','x86_64-linux-gnu','-nostdinc','-isystem','/usr/lib/gcc/x86_64-linux-gnu/14/include','-isystem','/usr/include/x86_64-linux-gnu','-isystem','/usr/include']
 SIZE=c.fn('clang_Type_getSizeOf',c.C.c_longlong,c.Type);POINTER=c.fn('clang_getPointeeType',c.Type,c.Type);KIND=c.fn('clang_getTypeKindSpelling',c.CXString,c.U)
 CONST=c.fn('clang_isConstQualifiedType',c.U,c.Type);VOL=c.fn('clang_isVolatileQualifiedType',c.U,c.Type);VAR=c.fn('clang_isFunctionTypeVariadic',c.U,c.Type);CONV=c.fn('clang_getFunctionTypeCallingConv',c.U,c.Type);LINK=c.fn('clang_getCursorLinkage',c.U,c.Cursor)
 def typ(t):
  q=c.canonical(t);k=c.text(KIND(q.kind));sz=SIZE(q);r={**c.type_meta(t),'kind':k,'size_bytes':sz if sz>=0 else None,'const':bool(CONST(q)),'volatile':bool(VOL(q))}
  if k=='Pointer':
   b=c.canonical(POINTER(q));r['pointee']={**c.type_meta(b),'kind':c.text(KIND(b.kind)),'const':bool(CONST(b)),'volatile':bool(VOL(b))}
   if r['pointee']['kind']=='UChar'and r['pointee']['const']and not r['pointee']['volatile']:r['reviewable_carrier']={'category':'const_bytes','bits':sz*8}
  elif k in ('SChar','Short','Int','Long','LongLong','UChar','UShort','UInt','ULong','ULongLong','Char_S','Char_U') and sz in (1,2,4,8):
   r['reviewable_carrier']={'category':'integer','bits':sz*8,'signed':k in ('SChar','Short','Int','Long','LongLong','Char_S')}
  return r
 src=scratch/'reviewed-header.c';src.write_text('#include "/usr/include/zlib.h"\n',encoding='ascii')
 with c.Translation(src)as t:
  rows={};errors=[]
  @c.Visit
  def cb(v,parent,_):
   try:
    if c.text(c.kindspell(v.kind))!='FunctionDecl' or c.location(v)['path']!=str(H):return 1
    name=c.text(c.spell(v));n=c.nargs(v);ft=c.canonical(c.ctype(v));u=c.text(c.usr(v))
    if LINK(v)!=4 or n<0 or n>64:return 1
    m={'name':name,'usr':u,'symbol':c.text(c.mangle(v)),'declaration_type':c.type_meta(c.ctype(v)),'location':c.location(v),'calling_convention':CONV(ft),'variadic':bool(VAR(ft)),'params':[dict(name=c.text(c.spell(c.arg(v,i))),**typ(c.ctype(c.arg(v,i))))for i in range(n)],'result':typ(c.result(v))}
    if name in rows:
     old=rows[name];sig=lambda x:(x['usr'],x['symbol'],x['declaration_type']['canonical'],x['calling_convention'],x['variadic'],[p['canonical']for p in x['params']],x['result']['canonical'])
     need(sig(old)==sig(m),'actual header redeclaration has ambiguous signature '+name)
     if sum(bool(p['name'])for p in m['params'])<=sum(bool(p['name'])for p in old['params']):return 1
    rows[name]=m
    return 1
   except Exception as e:errors.append(e);return 0
  c.visit(c.root(t.tu),cb,None)
  if errors:raise errors[0]
  need(all(n in rows for n in ('crc32','adler32','crc32_combine')),'reviewed C symbols not found in actual header')
  deps=t.include_lock()
  need(deps[str(H)]['sha256']==HDR_PIN and sha(H)==HDR_PIN and sha(module)==CLANG_PIN,'actual AST header changed')
  result={'ok':True,'actual_libclang_version':c.text(c.version()),'actual_libclang_sha256':c.LIB_SHA,'clang_metadata_sha256':CLANG_PIN,'target':'x86_64-linux-gnu','dialect':'c11','diagnostics':t.diagnostics,'include_lock':deps,'declarations':rows}
 print(json.dumps(result,sort_keys=True,separators=(',',':')))
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'ok':False,'code':'E_C_DECLARATION','error':str(e)}));sys.exit(1)
