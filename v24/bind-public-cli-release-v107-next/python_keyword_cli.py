"""Standard-only exact closed Python finite result projection. No foreign exec."""
from pathlib import Path
import hashlib,os,sys,tempfile
import direct_translation_candidate as direct
from normalize_translation_candidate import NORMATIVE_SHA
PINS={'py_result_emit.py': '2c6d1c00120cc73d45b85a814bfa7e71c58b1c8367a3144a947240f8ad34f927', 'py_result_import.py': '8674b38c561842160d4ce4c35511419ad5e4898627b331dc97ead34f2720c45a'}
def h(b):return hashlib.sha256(b).hexdigest()
def invoke(a,*,root,bounded,need,canon,parse,preflight,publish_files):
 comp=root/'bind-python-keyword-project-v127';sdk=root/'bind-selfhost-v2/experiments/python-bidir-range/bind_checked_py.py'
 for n,s in PINS.items():need((comp/n).is_file()and h((comp/n).read_bytes())==s,'E_ENGINE','exact CPython finite-result adapter differs')
 need(sdk.is_file()and h(sdk.read_bytes())=='474758e2ca7b8927ae4b80857da00a4b860ee5e64949a99f946f7007e49c1d2b','E_ENGINE','exact existing checked scalar SDK')
 need(not any(n.removesuffix('.py')in sys.modules for n in PINS),'E_ENGINE','fresh isolated Python finite result adapter')
 sys.path.insert(0,str(comp));import py_result_import as I;import py_result_emit as E
 raw=bounded(a.source);need(not a.source.is_symlink()and (not a.expect_input_sha256 or h(raw)==a.expect_input_sha256),'E_PIN','exact supplied source/manifest')
 out=a.output.absolute();need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new exact artifact path')
 need(not any((a.map,a.entry,a.cpp_namespace,a.cpp_entry_symbol,a.java_namespace,a.java_entry_name,a.java_entry_descriptor,a.java_managed_selection,a.c_callback_namespace,a.c_struct_namespace)),'E_INPUT','unrelated foreign adapter options')
 try:
  if a.from_language=='python':
   need(a.target_package and a.target_version and not any((a.standard_base_source,a.identity_map,a.expect_map_sha256)),'E_INPUT','exact original module source-set manifest and package/version coordinates')
   before=I.read_set(a.source);wire,o=I.Import(a.source,a.target_package,a.target_version).lower()
   need(I.read_set(a.source)==before and bounded(a.source)==raw,'E_PIN','exact original Python source-set changed')
   s,r,w2,aliases=direct.initial(wire);need(canon(w2)==canon(wire)and not aliases,'E_ROUNDTRIP','exact original canonical constructor inverse')
   with tempfile.TemporaryDirectory(prefix='bind-py-result-check-')as td:
    p=Path(td)/'source.json';p.write_bytes(canon(s));ck=preflight(p,s,parse,canon,need,root)
   if not ck['ok']:return ck,1
   o.update({'normative_sha256':NORMATIVE_SHA,'standard':'bind-0.1','source_abi':'none','source_dialect':'python3.12','canonical_source_sha256':h(canon(s)),'port_registry_sha256':h(canon(r)),'standard_preflight':ck,'no_foreign_source_execution_during_import':True})
   side=Path(str(out)+'.origin.json');files=[(out,canon(s)+b'\n'),(side,canon(o)+b'\n')];publish_files(files)
   return {'ok':True,'published':True,'status':ck['status'],'standard':ck['standard'],'program':ck['program'],'checked_ir_sha256':ck['core']['checked_ir_sha256'],'identity_map_sha256':h(canon(o)),'business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(p),'sha256':h(b)}for p,b in files]},0
  need(a.from_language=='bind'and a.standard_base_source and a.identity_map and a.expect_map_sha256 and not any((a.target_package,a.target_version)),'E_INPUT','exact prior canonical source plus original Python source-set origin')
  br=bounded(a.standard_base_source);orr=bounded(a.identity_map);base=parse(br);o=parse(orr);current=parse(raw)
  need(h(canon(o))==a.expect_map_sha256 and o.get('schema')==I.ORIGIN and o.get('normative_sha256')==NORMATIVE_SHA and o.get('source_abi')=='none'and o.get('source_dialect')=='python3.12'and o.get('canonical_source_sha256')==h(canon(base)),'E_PIN','exact original Python finite-result origin')
  prev,pr,pl=direct.decode(base);wire,r,l=direct.decode(current)
  need(h(canon(prev))==o['wire_sha256']and h(canon(pr))==o['port_registry_sha256']and canon(r)==canon(pr)and canon(l)==canon(pl)and current['retired_fields']==base['retired_fields'],'E_SCOPE','exact original stable function/PortID registry')
  ck=preflight(a.source,current,parse,canon,need,root)
  if not ck['ok']:return ck,1
  derived=E.emit(wire,o);derived['bind_checked_py.py']=sdk.read_bytes();manifest={'schema':I.SCHEMA,'entry':o['entry'],'files':{n:h(v)for n,v in derived.items()}}
  with tempfile.TemporaryDirectory(prefix='bind-py-result-inverse-')as td:
   w=Path(td)
   for n,v in derived.items():need(Path(n).name==n and n.endswith('.py'),'E_SCOPE','exact closed Python member');(w/n).write_bytes(v)
   p=w/'project.json';p.write_bytes(canon(manifest));again,oo=I.Import(p,o['prefix'],o['version']).lower()
  need(canon(again)==canon(wire)and E.identity(oo)==E.identity(o),'E_ROUNDTRIP','actual CPython AST/compile/symtable reimport differs from current canonical source or original identities')
  direct.restore_with_registry(again,r,l,current['retired_fields'],current)
  need(bounded(a.source)==raw and bounded(a.standard_base_source)==br and bounded(a.identity_map)==orr,'E_PIN','exact projection inputs changed')
  receipt={'schema':'bind-python-keyword-result-project-reverse-v1','standard':'bind-0.1','source_sha256':h(canon(current)),'python_source_files_sha256':manifest['files'],'actual_cpython_ast_compile_symtable_reimport_exact':True,'actual_direct_authority_reimport_exact':True,'business_accepted':False,'workspace_created':False,'no_foreign_source_execution_during_projection':True}
  files=[(out/n,v)for n,v in derived.items()]+[(out/'project.json',canon(manifest)+b'\n'),(out/'receipt.json',canon(receipt)+b'\n')]
  try:out.mkdir();publish_files(files)
  except BaseException:
   try:out.rmdir()
   except OSError:pass
   raise
  return {'ok':True,'published':True,'status':ck['status'],'standard':ck['standard'],'projection':receipt,'artifacts':[{'path':str(p),'sha256':h(v)}for p,v in files]},0
 except I.Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False},1
