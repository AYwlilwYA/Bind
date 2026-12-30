"""Public checked local C struct value/pointer source projection; exact pins."""
import hashlib,os,re,subprocess,sys,tempfile
from pathlib import Path
BRIDGE='f78081ad2d63f19b2f33c19dd521100758047d422361ea53564f05d655d03ac1'
CORE='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
PROFILE='c-lp64-local-struct'
PINS={'bind-c-struct-v47/struct_bridge.py':BRIDGE,'bind-c-callback-v35/callback_bridge.py':'c0daaaecab537954ed33e29012048f7e2b637519fef9e7dbfef5bd94006f257b','bind-c-function-types/declare.py':'856f3f78e4105bb062367e1a63021cf1e2476692be07ed3cbd9b222dd3d8a5cf','bind-cpp-semantic-v27/inspect_cpp.py':'dfdc9af263fbe5e428d4c954eab994cfdc8b5ee8db735209994948c7a4e45043'}
def h(x):return hashlib.sha256(x).hexdigest()
def invoke(a,*,root,bounded,need,canon,parse,read_json,file_pin,pin_validate,core_identity,core_call,publish_files):
 inbound=a.from_language=='c' and a.to_language=='bind';outbound=a.from_language=='bind' and a.to_language=='c'
 need((inbound or outbound)and a.profile==PROFILE,'E_PROFILE','explicit closed local struct C profile only')
 need(a.output and not any((a.apply_to,a.notes,a.notes_out,a.runtime_out,a.typescript_dir,a.cpp_namespace,a.cpp_entry_symbol,a.cpp_base_source,a.c_callback_namespace,a.c_callback_base_source,a.java_namespace,a.java_entry_name,a.java_entry_descriptor,a.java_base_source,a.java_managed_selection))and a.c_abi in (None,'lp64-signed-char'),'E_INPUT','new checked candidate/derived C only; no unrelated ABI or authority flags')
 def verify():
  for rel,d in PINS.items():
   p=root/rel;need(p.is_file()and h(p.read_bytes())==d,'E_PIN','exact C AST/compiler component differs '+rel)
 verify();core,cs=core_identity(a);need(cs==CORE,'E_ENGINE','exact ordinary checked core required')
 raw=bounded(a.source);rs=h(raw);need(a.expect_input_sha256 is None or a.expect_input_sha256==rs,'E_PIN','input raw SHA differs')
 out=a.output.absolute();mp=(a.map or Path(str(out)+'.map.json')).absolute();ip=Path(str(out)+'.ir.json');rp=Path(str(out)+'.receipt.json')
 if inbound:
  need(a.c_struct_namespace and re.fullmatch('[A-Za-z0-9_.-]{1,80}',a.c_struct_namespace) and a.entry and re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',a.entry)and not any((a.identity_map,a.expect_map_sha256,a.pin,a.c_struct_base_source)),'E_INPUT','explicit namespace and scalar C entry required')
  outputs=(out,mp,ip)
 else:
  need(a.identity_map and a.c_struct_base_source and not any((a.c_struct_namespace,a.entry)),'E_INPUT','exact prior graph/map required')
  br=bounded(a.c_struct_base_source);mr=bounded(a.identity_map);mh=h(canon(parse(mr)));need(a.expect_map_sha256==mh,'E_PIN','canonical prior struct map pin required')
  pin=file_pin(parse(raw))
  if a.pin:pin_validate(read_json(a.pin),pin)
  outputs=(out,mp,ip,rp)
 need(len({f.resolve()for f in outputs})==len(outputs) and all(f.parent.is_dir()and not os.path.lexists(f)for f in outputs),'E_OUTPUT','new distinct struct projection destinations required')
 with tempfile.TemporaryDirectory(prefix='bind-public-c-struct-')as td:
  p=Path(td)/'result';cmd=[sys.executable,str(root/'bind-c-struct-v47/struct_bridge.py'),'import'if inbound else'export','--source',str(a.source.absolute()),'--core',str(core),'--core-sha256',cs,'--output',str(p)]
  if inbound:cmd+=['--namespace',a.c_struct_namespace,'--entry',a.entry]
  else:cmd+=['--base-source',str(a.c_struct_base_source.absolute()),'--identity-map',str(a.identity_map.absolute())]
  try:r=subprocess.run(cmd,capture_output=True,timeout=120)
  except subprocess.TimeoutExpired:return {'ok':False,'code':'E_TIMEOUT','error':'actual C struct analysis timed out','published':False},1
  x=parse(r.stdout);need(isinstance(x,dict)and type(x.get('ok'))is bool,'E_ENGINE','invalid actual C struct receipt')
  if r.returncode or not x['ok']:return {**x,'published':False},1
  m=parse(bounded(p/'map.json'));ir=parse(bounded(p/'checked-ir.json'))
  need(m['checked_core_sha256']==cs and x['checked_ir_sha256']==h(canon(ir)) and m['program_source_sha256']==x['source_sha256'] and ir['schema']==1,'E_PIN','checked C struct metadata differs')
  if inbound:
   g=parse(bounded(p/'source.json'));pin=file_pin(g);need(pin['source_sha256']==m['program_source_sha256'] and m['source_raw_sha256']==rs,'E_PIN','actual ordinary graph/source identity differs')
   check_source=p/'source.json';files=[(out,canon(g)+b'\n'),(mp,canon(m)+b'\n'),(ip,canon(ir))]
  else:
   c=bounded(p/'program.c');rr=parse(bounded(p/'receipt.json'));need(rr['canonical_graph_byte_identical']and rr['stable_identities_exact']and rr['prior_map_sha256']==mh and rr['current_source_sha256']==pin['source_sha256']==m['program_source_sha256'] and rr['c_sha256']==h(c) and rr['actual_reimport_ir_sha256']==h(canon(ir)),'E_PIN','actual inverse graph/C/IR identity differs')
   check_source=a.source.absolute();files=[(out,c),(mp,canon(m)+b'\n'),(ip,canon(ir)),(rp,canon(rr)+b'\n')]
  z,rc=core_call([str(core),'check',str(check_source),'--expect-source-sha',pin['source_sha256']],core,cs)
  need(rc==0 and z.get('ok')and z.get('independent_transport_verified')and z.get('checked_ir_sha256')==h(canon(ir)),'E_CHECK','actual independent public C struct check differs')
  verify();need(bounded(a.source)==raw and h(core.read_bytes())==cs,'E_PIN','source/core changed before publication')
  if outbound:need(bounded(a.c_struct_base_source)==br and bounded(a.identity_map)==mr,'E_PIN','base/map changed before publication')
  publish_files(files)
 return {'ok':True,'published':True,'profile_selection':PROFILE,'program':pin,'checked_core_sha256':cs,'checked_ir_sha256':h(canon(ir)),'identity_map_sha256':h(canon(m)),'pointer_contract':m['pointer_contract'],'struct_count':len(m['structs']),'function_count':len(m['functions']),'authority_scope':'new_checked_ordinary_source_candidate_not_workspace_commit'if inbound else'derived_c_projection_not_second_authority','artifacts':[{'path':str(f),'sha256':h(v),'bytes':len(v)}for f,v in files],**({}if inbound else{'exact_reimport':True,'edited_definitions':rr['edited_definitions']})},0
