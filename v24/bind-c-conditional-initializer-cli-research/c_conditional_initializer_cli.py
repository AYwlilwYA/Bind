"""Explicit research C11 conditional-initializer source projection into Bind 0.1.
Original V175 structured switch CLI algorithm; only adapter selection/identity bound here.
"""
from pathlib import Path
import hashlib,os,sys,tempfile,importlib.util
import direct_translation_candidate as direct
from normalize_translation_candidate import NORMATIVE_SHA
PINS={'clang_meta.py': '48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697', 'structured_switch.py': 'b733bcc0d808d2d4d17c2bb623067e78753ea7a375d20d8624f5a8519f50833e'}
def h(b):return hashlib.sha256(b).hexdigest()
def invoke(a,*,root,adapter,clang,installation_identity,bounded,need,canon,parse,preflight,publish_files):
 paths={'structured_switch.py':adapter,'clang_meta.py':clang}
 for n,s in PINS.items():need(paths[n].is_file()and h(paths[n].read_bytes())==s,'E_ENGINE','exact research C source-set frontend differs')
 need(not any(n.removesuffix('.py')in sys.modules for n in PINS),'E_ENGINE','fresh isolated research C frontend')
 sys.path.insert(0,str(clang.parent));sys.path.insert(0,str(adapter.parent))
 for name,path in (('structured_switch',adapter),('clang_meta',clang)):
  spec=importlib.util.find_spec(name);need(spec and Path(spec.origin).resolve()==path,'E_ENGINE','exact research import resolution before execution')
 import structured_switch as I
 need(Path(I.__file__).resolve()==adapter and Path(sys.modules['clang_meta'].__file__).resolve()==clang,'E_ENGINE','exact loaded research/source frontend identities')
 raw=bounded(a.source);need(not a.source.is_symlink()and (not a.expect_input_sha256 or h(raw)==a.expect_input_sha256),'E_PIN','exact supplied source/manifest')
 out=a.output.absolute();need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new artifact path')
 need(not any((a.map,a.cpp_namespace,a.cpp_entry_symbol,a.java_namespace,a.java_entry_name,a.java_entry_descriptor,a.java_managed_selection,a.c_callback_namespace)),'E_INPUT','unrelated foreign adapter options')
 try:
  if a.from_language=='c':
   need(a.c_struct_namespace and a.entry and a.target_package and a.target_version and not any((a.standard_base_source,a.identity_map,a.expect_map_sha256)),'E_INPUT','explicit C closed source-set namespace/entry/package/version')
   before=I.read_set(a.source);wire,o=I.Import(a.source,a.c_struct_namespace,a.target_package,a.target_version,a.entry).run()
   need(I.read_set(a.source)==before and bounded(a.source)==raw,'E_PIN','original exact source set changed')
   d=direct.mod();_,defs=d.up.views(wire);reg=d.tp.initial(d.bn.port_view(defs));names={f['DefID']:{p['id']:p['name']for p in f['ports']}for f in o['functions']}
   labels={pid:names[row['definition_id'].split('::')[-1]][row['name']]for pid,row in reg['live'].items()}
   s=d.direct_from_wire(wire,reg,labels);fixed,r,l=d.wire_from_direct(s);need(canon(fixed)==canon(wire)and canon(r)==canon(reg)and canon(l)==canon(labels),'E_ROUNDTRIP','exact direct canonical constructor inverse')
   with tempfile.TemporaryDirectory(prefix='bind-c-callback-project-check-')as td:
    p=Path(td)/'source.json';p.write_bytes(canon(s));ck=preflight(p,s,parse,canon,need,root)
   if not ck['ok']:return ck,1
   o.update({'research_adapter_sha256':PINS['structured_switch.py'],'research_installation_identity':installation_identity,'normative_sha256':NORMATIVE_SHA,'standard':'bind-0.1','canonical_source_sha256':h(canon(s)),'port_registry_sha256':h(canon(reg)),'standard_preflight':ck,'foreign_source_executed':False})
   side=Path(str(out)+'.origin.json');files=[(out,canon(s)+b'\n'),(side,canon(o)+b'\n')];publish_files(files)
   return {'ok':True,'published':True,'status':ck['status'],'standard':ck['standard'],'program':ck['program'],'checked_ir_sha256':ck['core']['checked_ir_sha256'],'identity_map_sha256':h(canon(o)),'business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(p),'sha256':h(b)}for p,b in files]},0
  need(a.from_language=='bind'and a.standard_base_source and a.identity_map and a.expect_map_sha256 and not any((a.entry,a.c_struct_namespace,a.target_package,a.target_version)),'E_INPUT','exact prior source and structured switch origin')
  br=bounded(a.standard_base_source);orr=bounded(a.identity_map);base=parse(br);o=parse(orr);current=parse(raw)
  need(o.get('research_adapter_sha256')==PINS['structured_switch.py'] and o.get('research_installation_identity')==installation_identity,'E_PIN','exact research adapter and explicit installed preflight identity')
  need(h(canon(o))==a.expect_map_sha256 and o.get('schema')==I.ORIGIN and o.get('normative_sha256')==NORMATIVE_SHA and o.get('source_abi')=='lp64-signed-char'and o.get('source_dialect')=='c11'and o.get('canonical_source_sha256')==h(canon(base)),'E_PIN','exact original C switch source-set origin')
  prev,pr,pl=direct.decode(base);wire,r,l=direct.decode(current);need(h(canon(prev))==o['ordinary_compatibility_source_sha256']and h(canon(pr))==o['port_registry_sha256']and canon(pr)==canon(r)and canon(pl)==canon(l)and current['retired_fields']==base['retired_fields'],'E_SCOPE','exact original stable function/PortID registry')
  ck=preflight(a.source,current,parse,canon,need,root)
  if not ck['ok']:return ck,1
  derived=I.emit(wire,o);manifest={'schema':I.SCHEMA,'header':o['header'],'files':{n:h(v)for n,v in derived.items()}}
  with tempfile.TemporaryDirectory(prefix='bind-c-callback-project-inverse-')as td:
   w=Path(td)
   for n,v in derived.items():need(Path(n).name==n and n.endswith(('.h','.c')),'E_SCOPE','exact C source-set member');(w/n).write_bytes(v)
   p=w/'project.json';p.write_bytes(canon(manifest));again,oo=I.Import(p,o['foreign_namespace'],wire['entry']['package'],wire['entry']['version'],o['entry_symbol']).run()
  need(canon(again)==canon(wire)and I.identity(oo)==I.identity(o),'E_ROUNDTRIP','actual separate C AST reimport differs from current graph or closed target identity')
  direct.restore_with_registry(again,r,l,current['retired_fields'],current)
  need(bounded(a.source)==raw and bounded(a.standard_base_source)==br and bounded(a.identity_map)==orr,'E_PIN','projection inputs changed')
  receipt={'schema':'bind-c-structured-switch-project-reverse-v1','standard':'bind-0.1','source_sha256':h(canon(current)),'c_files_sha256':manifest['files'],'actual_separate_libclang_semantic_reimport_exact':True,'actual_direct_authority_reimport_exact':True,'business_accepted':False,'workspace_created':False,'foreign_source_executed':False}
  files=[(out/n,v)for n,v in derived.items()]+[(out/'project.json',canon(manifest)+b'\n'),(out/'receipt.json',canon(receipt)+b'\n')]
  try:out.mkdir();publish_files(files)
  except BaseException:
   try:out.rmdir()
   except OSError:pass
   raise
  return {'ok':True,'published':True,'status':ck['status'],'standard':ck['standard'],'projection':receipt,'artifacts':[{'path':str(p),'sha256':h(b)}for p,b in files]},0
 except I.Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False},1
 except (ValueError,OSError,UnicodeError)as e:return {'ok':False,'code':'E_C_PARSE','error':str(e),'published':False},1
