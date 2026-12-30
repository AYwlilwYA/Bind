"""Explicit C++20 multi-TU source-set, one Bind 0.1 graph authority."""
from pathlib import Path
import hashlib,os,sys,tempfile
import direct_translation_candidate as direct
from normalize_translation_candidate import NORMATIVE_SHA
PINS={'clang_meta.py': '48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697', 'cpp_project.py': '6ff210e93f5afad72c82c46fde914192818e7cf4490c862cdb6fbea19277992e', 'pod_bridge.py': '64e1d6d9a41f274eeae319471b7bfe7011e7534cd5168e18ec8cb242f6c67282', 'scalar_control.py': '7c3998f834528f92ab73f80aae5ccab153797027dd88a2b857377bc95b7ef7c9'}
ROLE_PINS={'role_control.py': 'df093ec85ea58c14c894cc95583d3a4151f7d8c68d37a6f2de438e88172c48bd', 'role_control_profile.py': '25d0b5a75cf30f8905ac8d2ecd08b402a81266764ec700938ea5685555adda0a'}
def h(b):return hashlib.sha256(b).hexdigest()
def role_decoder(d,o):
 if 'role_control_scope' not in o:return d.wire_from_direct
 need_scope=o['role_control_scope']=='standard-0.1-workbench-direct-role-control'
 if not need_scope:raise d.Error('E_PIN','exact role-control origin scope required')
 # Exact existing V96 decoder, never mutate the old decoder/validator.
 here=Path(__file__).resolve().parent
 for n,pin in ROLE_PINS.items():
  if not (here/n).is_file()or h((here/n).read_bytes())!=pin:raise d.Error('E_ENGINE','exact role-control component differs')
 import role_control_profile as rc
 return rc.decode
def invoke(a,*,root,bounded,need,canon,parse,preflight,publish_files):
 component=root/'bind-cpp-pod-project-v112'
 for name,digest in PINS.items():need((component/name).is_file()and h((component/name).read_bytes())==digest,'E_ENGINE','exact C++ source-set frontend differs')
 need(not any(n.removesuffix('.py')in sys.modules for n in PINS),'E_ENGINE','fresh isolated C++ AST frontend')
 sys.path.insert(0,str(component));import cpp_project as I;import pod_bridge as P
 raw=bounded(a.source);need(not a.source.is_symlink()and (not a.expect_input_sha256 or h(raw)==a.expect_input_sha256),'E_PIN','exact supplied source-set manifest')
 out=a.output.absolute();need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new artifact path')
 need(not any((a.map,a.entry,a.java_namespace,a.java_entry_name,a.java_entry_descriptor,a.java_managed_selection,a.c_callback_namespace,a.c_struct_namespace)),'E_INPUT','unrelated foreign adapter options')
 try:
  if a.from_language=='cpp':
   need(a.cpp_namespace and a.cpp_entry_symbol and a.target_package and a.target_version and not any((a.standard_base_source,a.identity_map,a.expect_map_sha256)),'E_INPUT','explicit C++ source-set namespace, entry symbol and package/version')
   before=I.read_set(a.source);wire,o=I.ProjectImport(a.source,a.cpp_namespace,a.target_package,a.target_version,a.cpp_entry_symbol).run()
   need(I.read_set(a.source)==before and bounded(a.source)==raw,'E_PIN','exact original source set changed')
   d=direct.mod();_,defs=d.up.views(wire);reg=d.tp.initial(d.bn.port_view(defs));names={f['DefID']:{p['abi_name']:p['name']for p in f['ports']}for f in o['functions']}
   labels={pid:names[row['definition_id'].split('::')[-1]][row['name']]for pid,row in reg['live'].items()}
   decode=role_decoder(d,o);s=d.direct_from_wire(wire,reg,labels);w2,r,l=decode(s);need(canon(w2)==canon(wire)and canon(r)==canon(reg)and canon(l)==canon(labels),'E_ROUNDTRIP','exact canonical original identities')
   with tempfile.TemporaryDirectory(prefix='bind-cpp-project-check-')as td:
    p=Path(td)/'source.json';p.write_bytes(canon(s));ck=preflight(p,s,parse,canon,need,root,role_control=bool(o.get('role_control_scope')))
   if not ck['ok']:return ck,1
   o.update({'normative_sha256':NORMATIVE_SHA,'standard':'bind-0.1','source_abi':'lp64','machine_aggregate_abi_claimed':False,'canonical_source_sha256':h(canon(s)),'port_registry_sha256':h(canon(reg)),'standard_preflight':ck,'foreign_source_executed':False})
   side=Path(str(out)+'.origin.json');files=[(out,canon(s)+b'\n'),(side,canon(o)+b'\n')];publish_files(files)
   return {'ok':True,'published':True,'status':ck['status'],'standard':ck['standard'],'program':ck['program'],'checked_ir_sha256':ck['core']['checked_ir_sha256'],'identity_map_sha256':h(canon(o)),'business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(p),'sha256':h(b)}for p,b in files]},0
  need(a.from_language=='bind'and a.standard_base_source and a.identity_map and a.expect_map_sha256 and not any((a.cpp_namespace,a.cpp_entry_symbol,a.target_package,a.target_version)),'E_INPUT','exact prior canonical source and source-set origin')
  br=bounded(a.standard_base_source);orr=bounded(a.identity_map);base=parse(br);o=parse(orr);current=parse(raw)
  need(h(canon(o))==a.expect_map_sha256 and o.get('schema')==I.ORIGIN and o.get('normative_sha256')==NORMATIVE_SHA and o.get('source_abi')=='lp64'and o.get('source_dialect')=='c++20'and o.get('canonical_source_sha256')==h(canon(base)),'E_PIN','exact original C++ project origin')
  d=direct.mod();decode=role_decoder(d,o);prev,pr,pl=decode(base);wire,r,l=decode(current)
  need(h(canon(prev))==o['ordinary_compatibility_source_sha256']and h(canon(pr))==o['port_registry_sha256']and canon(r)==canon(pr)and canon(l)==canon(pl)and current['retired_fields']==base['retired_fields'],'E_SCOPE','exact original stable definitions/PortID/FieldID registry')
  ck=preflight(a.source,current,parse,canon,need,root,role_control=bool(o.get('role_control_scope')))
  if not ck['ok']:return ck,1
  derived=P.emit(wire,o,project=True);manifest={'schema':I.SCHEMA,'header':o['header'],'files':{n:h(v)for n,v in derived.items()}}
  with tempfile.TemporaryDirectory(prefix='bind-cpp-project-inverse-')as td:
   w=Path(td)
   for n,v in derived.items():need(Path(n).name==n and n.endswith(('.hpp','.cpp')),'E_SCOPE','exact source-set projection member');(w/n).write_bytes(v)
   p=w/'project.json';p.write_bytes(canon(manifest));again,oo=I.ProjectImport(p,o['foreign_namespace'],wire['entry']['package'],wire['entry']['version'],o['entry_symbol']).run()
  need(canon(again)==canon(wire)and I.project_identity(oo)==I.project_identity(o),'E_ROUNDTRIP','actual separate compiler AST reimport differs from semantic project or identity')
  if o.get('role_control_scope'):
   reconstructed=d.direct_from_wire(again,r,l,current['retired_fields']);w2,r2,l2=decode(reconstructed)
   need(canon(w2)==canon(again)and canon(r2)==canon(r)and canon(l2)==canon(l)and canon(reconstructed)==canon(current),'E_ROUNDTRIP','actual role-control direct authority reimport differs')
  else:direct.restore_with_registry(again,r,l,current['retired_fields'],current)
  need(bounded(a.source)==raw and bounded(a.standard_base_source)==br and bounded(a.identity_map)==orr,'E_PIN','projection inputs changed')
  receipt={'schema':'bind-cpp-pod-project-reverse-v1','standard':'bind-0.1','source_sha256':h(canon(current)),'cpp_files_sha256':manifest['files'],'actual_separate_libclang_semantic_reimport_exact':True,'actual_direct_authority_reimport_exact':True,'business_accepted':False,'workspace_created':False,'foreign_source_executed':False}
  files=[(out/n,v)for n,v in derived.items()]+[(out/'project.json',canon(manifest)+b'\n'),(out/'receipt.json',canon(receipt)+b'\n')]
  try:out.mkdir();publish_files(files)
  except BaseException:
   try:out.rmdir()
   except OSError:pass
   raise
  return {'ok':True,'published':True,'status':ck['status'],'standard':ck['standard'],'projection':receipt,'artifacts':[{'path':str(p),'sha256':h(b)}for p,b in files]},0
 except I.Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False},1
 except (ValueError,OSError,UnicodeError)as e:return {'ok':False,'code':'E_CPP_PARSE','error':str(e),'published':False},1
