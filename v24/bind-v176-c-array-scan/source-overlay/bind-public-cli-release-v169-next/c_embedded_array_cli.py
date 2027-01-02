"""Explicit standard-only C source-set adapter; no alternate source authority."""
from pathlib import Path
import hashlib,os,sys,tempfile
import direct_translation_candidate as direct
from normalize_translation_candidate import NORMATIVE_SHA
def h(b):return hashlib.sha256(b).hexdigest()
PINS={'embedded_c_adapter.py': 'bf6c4c9cd154eeea7d2c739296861c64d8160d2979168f0cef1479c2f87d5fc7', 'embedded_c_bridge.py': '408167af6bafa42d38c509192e51176c1ceed7d9b25ac2dcee67bb7e6635ff82', 'embedded_c_clang.py': '4dfc05742da31ebf0ca7d209381aeba93da7644e084cdeea5eb8a55756de07db', 'embedded_c_compiler.py': '43fcdd74c772a4603eff903c37f26d2cb50a69441aeef78e8cf2c3987cae0368', 'embedded_c_deps.py': '3b5fd10267b440dce62b99c18bc92e0081a5394e91c4efbe655b042abedec7c3', 'embedded_c_reverse.py': 'a8cfb9e0edfe8e2ee1c10e540e7cede85c18744a75280e066d2ec9573eea4282'}
def invoke(a,*,root,bounded,need,canon,parse,preflight,publish_files):
 comp=root/'bind-c-embedded-array-v167'
 need(comp.is_dir()and comp.resolve()==comp,'E_ENGINE','exact current C embedded-array component directory required')
 for n,s in PINS.items():need((comp/n).is_file()and h((comp/n).read_bytes())==s,'E_ENGINE','exact C embedded array semantic adapter differs')
 need(not any(n.removesuffix('.py')in sys.modules for n in PINS),'E_ENGINE','fresh isolated C embedded-array adapter')
 sys.path.insert(0,str(comp));import embedded_c_adapter as E
 need(all(Path(sys.modules[n.removesuffix('.py')].__file__).resolve()==comp/n for n in PINS),'E_ENGINE','exact loaded current C embedded-array module identities required')
 raw=bounded(a.source);need(not a.source.is_symlink()and (not a.expect_input_sha256 or h(raw)==a.expect_input_sha256),'E_PIN','exact source or manifest file')
 out=a.output.absolute();need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new exact artifact path')
 need(not any((a.map,a.entry,a.cpp_namespace,a.cpp_entry_symbol,a.java_namespace,a.java_entry_name,a.java_entry_descriptor,a.java_managed_selection,a.c_callback_namespace,a.c_struct_namespace)),'E_INPUT','unrelated foreign adapter options')
 try:
  if a.from_language=='c':
   need(a.target_package and a.target_version and not any((a.standard_base_source,a.identity_map,a.expect_map_sha256)),'E_INPUT','explicit fresh exact C project manifest and target package/version')
   before=E.source_set(a.source);wire,o=E.ingest(a.source,a.target_package,a.target_version)
   need(E.source_set(a.source)==before and bounded(a.source)==raw,'E_PIN','original exact C source set changed')
   s,r,w2,aliases=direct.initial(wire);need(canon(w2)==canon(wire)and not aliases,'E_ROUNDTRIP','exact direct source constructor inverse')
   with tempfile.TemporaryDirectory(prefix='bind-c-embedded-check-')as td:
    p=Path(td)/'source.json';p.write_bytes(canon(s));ck=preflight(p,s,parse,canon,need,root)
   if not ck['ok']:return ck,1
   o.update({'normative_sha256':NORMATIVE_SHA,'standard':'bind-0.1','source_abi':a.source_abi,'canonical_source_sha256':h(canon(s)),'port_registry_sha256':h(canon(r)),'standard_preflight':ck,'machine_pointer_abi_claimed':False,'scope':'closed initialized stack owners, non-escaping borrowed struct pointer region tags in one current pure record/list state, explicit immutable parameter range guards, C defined domain only'+('; fixed counted array scan with nearest break, exact non-aliasing index bound'if o.get('loop_contracts')else '')})
   side=Path(str(out)+'.origin.json');files=[(out,canon(s)+b'\n'),(side,canon(o)+b'\n')];publish_files(files)
   return {'ok':True,'published':True,'status':ck['status'],'standard':ck['standard'],'program':ck['program'],'checked_ir_sha256':ck['core']['checked_ir_sha256'],'identity_map_sha256':h(canon(o)),'business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(p),'sha256':h(v)}for p,v in files]},0
  need(a.from_language=='bind'and a.standard_base_source and a.identity_map and a.expect_map_sha256 and not any((a.target_package,a.target_version)),'E_INPUT','exact original canonical and C project origin required')
  br=bounded(a.standard_base_source);orr=bounded(a.identity_map);base=parse(br);o=parse(orr);current=parse(raw)
  need(h(canon(o))==a.expect_map_sha256 and o.get('schema')=='bind-c-embedded-array-origin-v1'and o.get('normative_sha256')==NORMATIVE_SHA and o.get('source_abi')==a.source_abi and o.get('canonical_source_sha256')==h(canon(base)),'E_PIN','exact original C embedded array origin')
  prev,pr,pl=direct.decode(base);wire,r,l=direct.decode(current)
  need(h(canon(prev))==o['wire_sha256']and h(canon(pr))==o['port_registry_sha256']and canon(r)==canon(pr)and canon(l)==canon(pl)and current['retired_fields']==base['retired_fields'],'E_SCOPE','original exact stable function/port registry required')
  ck=preflight(a.source,current,parse,canon,need,root)
  if not ck['ok']:return ck,1
  derived,manifest=E.Emit(wire,o).emit()
  with tempfile.TemporaryDirectory(prefix='bind-c-embedded-inverse-')as td:
   w=Path(td)
   for n,x in derived.items():
    need(Path(n).name==n and n.endswith(('.h','.c')),'E_SCOPE','exact local C output member');(w/n).write_bytes(x)
   p=w/'project.json';p.write_bytes(canon(manifest));again,oo=E.ingest(p,o['prefix'],o['version'])
  need(canon(again)==canon(wire)and E.identity(oo)==E.identity(o),'E_ROUNDTRIP','actual GCC/libclang mature AST reimport differs from current canonical source or original identities')
  direct.restore_with_registry(again,r,l,current['retired_fields'],current)
  need(bounded(a.source)==raw and bounded(a.standard_base_source)==br and bounded(a.identity_map)==orr,'E_PIN','projection inputs changed')
  receipt={'schema':'bind-c-embedded-array-project-reverse-v1','standard':'bind-0.1','source_sha256':h(canon(current)),'c_source_files_sha256':{n:h(v)for n,v in derived.items()},'actual_GCC_clang_semantic_reimport_exact':True,'actual_direct_authority_reimport_exact':True,'business_accepted':False,'workspace_created':False}
  files=[(out/n,v)for n,v in derived.items()]+[(out/'project.json',canon(manifest)+b'\n'),(out/'receipt.json',canon(receipt)+b'\n')]
  try:out.mkdir();publish_files(files)
  except BaseException:
   try:out.rmdir()
   except OSError:pass
   raise
  return {'ok':True,'published':True,'status':ck['status'],'standard':ck['standard'],'projection':receipt,'artifacts':[{'path':str(p),'sha256':h(v)}for p,v in files]},0
 except E.Reject as e:return {'ok':False,'code':e.code,'error':str(e),'published':False},1
