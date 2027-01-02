"""Official libclang19 C semantic cross-check (public C API), exact source lock."""
import collections,hashlib,importlib.util,os,pathlib,tempfile
from embedded_c_compiler import source_set
from embedded_c_deps import need,sha
def inspect(path,importer):
 root=pathlib.Path(__file__).resolve().parent.parent
 if not (root/'bind-cpp-pod-v55').is_dir():root=pathlib.Path(os.environ.get('BIND_STRUCT_READONLY_ROOT','/dev/null'))
 mod=root/'bind-cpp-pod-v55/clang_meta.py';need(sha(mod.read_bytes())=='48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697','E_ENGINE','exact installed libclang API bridge')
 spec=importlib.util.spec_from_file_location('embedded_clang',mod);C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
 C.ARGS=['-x','c','-std=c11','-target','x86_64-linux-gnu','-nostdinc','-pedantic-errors']
 pointee=C.fn('clang_getPointeeType',C.Type,C.Type);isconst=C.fn('clang_isConstQualifiedType',C.U,C.Type);size=C.fn('clang_Type_getSizeOf',C.C.c_longlong,C.Type);array_size=C.fn('clang_getArraySize',C.C.c_longlong,C.Type);array_elem=C.fn('clang_getArrayElementType',C.Type,C.Type);isdef=C.fn('clang_isCursorDefinition',C.U,C.Cursor)
 m,raw,files=source_set(path);header=m['header']['path'];field_ids={f['name']:f for f in importer.st['fields']};fields={};functions={};calls=[];members=[];units={};loops=[];breaks=[]
 def txt(c):return C.text(C.spell(c))
 def typ(t):return C.type_meta(t)['canonical']
 def k(c):return C.text(C.kindspell(c.kind))
 def type_contract(t):
  x=C.canonical(t);s=typ(x)
  if s=='long':need(size(x)==8,'E_ABI','official libclang long width');return 'long'
  p=pointee(x);q=typ(p);prefix='const 'if isconst(p)else ''
  need(q==prefix+'struct '+importer.st['tag'] and size(x)==8,'E_ABI','official actual struct pointer type');return {'ptr':importer.st['tag'],'const':bool(isconst(p))}
 with tempfile.TemporaryDirectory(prefix='bind-embedded-clang-')as td:
  w=pathlib.Path(td)
  for n,b in files.items():(w/n).write_bytes(b)
  for n in files:
   if n==header:continue
   with C.Translation(w/n)as t:
    includes=t.include_lock((w/header,));need(set(pathlib.Path(p).name for p in includes)=={header},'E_SCOPE','exact closed libclang header includes');units[n]={'header_sha256':includes[str((w/header).resolve())]['sha256'],'diagnostics':t.diagnostics}
    errors=[]
    def walk(cursor,fn=None):
     kind=k(cursor);nm=txt(cursor);loc=C.location(cursor);file=pathlib.Path(loc['path']).name if loc['path'] else None
     if file not in (n,header):return
     if kind=='FunctionDecl':
      rt=type_contract(C.result(cursor));params=[type_contract(C.ctype(C.arg(cursor,i)))for i in range(C.nargs(cursor))];f=importer.defs.get(nm)
      need(f and rt=='long'and params==[p['type']for p in f['ports']],'E_AST','official actual function signature differs')
      row={'usr':C.text(C.usr(cursor)),'name':nm,'signature':params,'return':rt}
      if nm in functions:need(functions[nm]==row,'E_AST','official exact function identity across TUs')
      else:functions[nm]=row
      fn=nm if isdef(cursor) else None
     elif kind=='FieldDecl':
      f=field_ids.get(nm);need(f is not None,'E_AST','official known field');ct=C.canonical(C.ctype(cursor))
      if f['extent']:need(array_size(ct)==f['extent']and typ(array_elem(ct))=='long'and size(array_elem(ct))==8,'E_AST','official fixed long array extent')
      else:need(typ(ct)=='long'and size(ct)==8,'E_AST','official long scalar member')
      row={'usr':C.text(C.usr(cursor)),'field_id':f['id'],'name':nm,'extent':f['extent'],'canonical':typ(ct)}
      if nm in fields:need(fields[nm]==row,'E_AST','actual same field declaration identity')
      else:fields[nm]=row
     elif kind=='ForStmt'and fn:loops.append(fn)
     elif kind=='BreakStmt'and fn:breaks.append(fn)
     elif kind=='CallExpr'and fn:
      r=C.ref(cursor);need(not C.null(r)and k(r)=='FunctionDecl'and txt(r)in importer.defs,'E_AST','official selected direct C call');calls.append({'caller':fn,'target':txt(r),'target_usr':C.text(C.usr(r))})
     elif kind=='MemberRefExpr'and fn:
      r=C.ref(cursor);need(not C.null(r)and k(r)=='FieldDecl'and txt(r)in field_ids,'E_AST','official selected member reference');members.append({'caller':fn,'field':txt(r),'field_usr':C.text(C.usr(r))})
     @C.Visit
     def child(c,_,data):
      try:walk(c,fn);return 1
      except Exception as e:errors.append(e);return 0
     C.visit(cursor,child,None)
    @C.Visit
    def root_child(c,_,data):
     try:walk(c);return 1
     except Exception as e:errors.append(e);return 0
    C.visit(C.root(t.tu),root_child,None)
    if errors:raise errors[0]
 need(set(functions)==set(importer.defs)and set(fields)==set(field_ids),'E_AST','actual complete declared function and field identities')
 actual=collections.Counter((x['caller'],x['target'])for x in calls);expected=collections.Counter((x['owner'],x['target'].split('::')[-1])for x in importer.calls);need(actual==expected,'E_AST','actual selected call sites differ')
 byid={f['id']:f['name']for f in field_ids.values()};need(collections.Counter((x['caller'],x['field'])for x in members)==collections.Counter((x['caller'],byid[x['field_id']])for x in importer.fields),'E_AST','actual selected member sites differ')
 need(collections.Counter(loops)==collections.Counter(x['function']for x in importer.loops)and collections.Counter(breaks)==collections.Counter(importer.loop_breaks),'E_AST','actual counted for/break owning AST sites differ')
 need(source_set(path)==(m,raw,files),'E_PIN','actual C source set changed')
 return {'version':C.text(C.version()),'library_sha256':C.LIB_SHA,'functions':functions,'fields':fields,'calls':calls,'members':members,'units':units,'selected_sites_exact':True,**({'counted_for_functions':loops,'break_functions':breaks}if loops else {})}
