"""Public managed Java compatibility projection: ordinary app package, no grants."""
import hashlib,os,re,subprocess,sys,tempfile
from pathlib import Path
AST='d65f258a5c9317d29161aac2705be151b5e08e227a19761258e2ab24bc53521e'
BRIDGE='3c86301ebe1a2cc4ee797ed75bf98cb3f9c513ff7dd082cbd12fbaa8a29f47d4'
ARRAY_BRIDGE='f034830a17749ff757cfd5ad88dadc9994381f1346b6e18d58edd3b9cd0848d6'
HELPERS='1323cfea2647dda8c7c63cc80c0ca5b92ef919bec2a8b13b8f024dcdff1d2ce6'
CORE_SHA='338c13f0ae169c35cd0b51a406ecfdad0443fb9cee39011b44c780d8757de929'
def h(v):return hashlib.sha256(v).hexdigest()
def invoke(a,*,root,bounded,need,canon,parse,core_identity,core_call,publish_files):
 inbound=a.from_language=='java'and a.to_language=='bind';outbound=a.from_language=='bind'and a.to_language=='java'
 need((inbound or outbound)and a.java_managed_selection is None,'E_PROFILE','explicit Java Sum direction; no managed JVM/host selection')
 need(a.output and not any((a.apply_to,a.pin,a.entry,a.notes,a.notes_out,a.runtime_out,a.typescript_dir,a.cpp_namespace,a.cpp_entry_symbol,a.cpp_base_source,a.c_abi,a.c_callback_namespace,a.c_callback_base_source)),'E_INPUT','managed Java only publishes new checked package or derived source; no CAS/other profile options')
 d=root/'bind-java-sum-exceptions-v46';b=root/'bind-native-v45-local-heap-sum-next';imp=d/'sum_exception_bridge.py';ast=d/'BindJavaExceptionAst.java'
 def verify():need(h(imp.read_bytes())==BRIDGE and h(ast.read_bytes())==AST and h((d/'array_helpers.py').read_bytes())==HELPERS and h((d/'array_bridge.py').read_bytes())==ARRAY_BRIDGE,'E_PIN','exact official managed Java adapter differs')
 verify();core,cs=core_identity(a);need(cs==CORE_SHA and core.resolve()==(b/'bind-core-local-heap-sum').resolve(),'E_ENGINE','explicit exact local heap Sum core path and SHA required')
 raw=bounded(a.source);rs=h(raw);need(a.expect_input_sha256 is None or a.expect_input_sha256==rs,'E_PIN','raw source pin differs')
 def source_files(manifest,folder):
  need(isinstance(manifest,dict)and set(manifest)=={'schema','primary','files'}and manifest['schema']=='bind-java-source-set-v1'and isinstance(manifest['files'],list)and 1<=len(manifest['files'])<=16,'E_INPUT','exact Java source set required')
  files={}
  for row in manifest['files']:
   need(isinstance(row,dict)and set(row)=={'path','sha256'}and isinstance(row['path'],str),'E_INPUT','exact source set row');n=row['path'];need(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.java',n)and n not in files,'E_INPUT','unique adjacent Java basenames required')
   member=folder/n;need(member.is_file()and not member.is_symlink()and member.stat().st_size<=128*1024,'E_INPUT','bounded regular source member required');v=bounded(member);need(h(v)==row['sha256'],'E_PIN','Java source member SHA differs: '+n);files[n]=v
  need(manifest['primary']in files,'E_INPUT','exact primary source file required')
  return files
 if inbound:original_files=source_files(parse(raw),a.source.absolute().parent)
 out=a.output.absolute();mp=(a.map or Path(str(out)+'.map.json')).absolute();ip=Path(str(out)+'.ir.json');bp=Path(str(out)+'.bundle.json');lp=Path(str(out)+'.lock.json');rp=Path(str(out)+'.receipt.json')
 if inbound:
  need(a.java_namespace and re.fullmatch('[A-Za-z0-9_.-]{1,80}',a.java_namespace)and a.java_entry_name and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',a.java_entry_name)and a.java_entry_descriptor and re.fullmatch(r'\([IZ]*\)I',a.java_entry_descriptor)and not any((a.identity_map,a.java_base_source,a.expect_map_sha256)),'E_INPUT','explicit managed namespace/name/descriptor and new package')
  outputs=(out,mp,ip,bp,lp)
 else:
  need(a.identity_map and a.java_base_source and not any((a.java_namespace,a.java_entry_name,a.java_entry_descriptor)),'E_INPUT','exact earlier managed package and identity map required')
  br=bounded(a.java_base_source);mr=bounded(a.identity_map);mh=h(canon(parse(mr)));need(a.expect_map_sha256==mh,'E_PIN','Java origin map pin differs')
  need(out.suffix=='.json','E_OUTPUT','reverse Java source-set output is a new manifest JSON file')
  outputs=(out,mp,ip,bp,lp,rp)
 need(len({p.resolve()for p in outputs})==len(outputs)and all(p.parent.is_dir()and not os.path.lexists(p)for p in outputs),'E_OUTPUT','new distinct managed package/source/map/IR/lock paths required')
 with tempfile.TemporaryDirectory(prefix='bind-public-java-managed-')as td:
  w=Path(td);p=w/'result'
  cmd=[sys.executable,str(imp),'import'if inbound else'export','--source',str(a.source.absolute()),'--core',str(core),'--cli-dir',str(Path(__file__).resolve().parent),'--output',str(p)]
  if inbound:cmd+=['--namespace',a.java_namespace,'--entry-name',a.java_entry_name,'--entry-descriptor',a.java_entry_descriptor]
  else:cmd+=['--base-source',str(a.java_base_source.absolute()),'--identity-map',str(a.identity_map.absolute())]
  try:r=subprocess.run(cmd,capture_output=True,timeout=180)
  except subprocess.TimeoutExpired:return {'ok':False,'code':'E_TIMEOUT','error':'actual managed Java analysis timed out','published':False},1
  x=parse(r.stdout);need(isinstance(x,dict)and type(x.get('ok'))is bool,'E_ENGINE','invalid managed Java receipt')
  if r.returncode or not x['ok']:return {**x,'published':False},1
  m=parse(bounded(p/'map.json'));ir=parse(bounded(p/'checked-ir.json'));bundle=parse(bounded(p/'bundle.json'));lock=parse(bounded(p/'library.lock.json'))
  need(m['package_sha256']==x['package_sha256']and m['checked_core_sha256']==cs and m['library_lock']==lock and x['grant_source']=='none' and m['completion_type']=={'sum':{'Normal':'unit','Return':'i64','IllegalArgumentException':'unit','IllegalStateException':'unit','ArithmeticException':'unit'}} and lock=={'schema':'bind-library-lock-v1','packages':[]} and ir.get('schema')==5 and m['selection']=='local-heap-sum-v45' and isinstance(m['object_layouts'],dict),'E_PIN','managed checked metadata differs')
  if inbound:
   g=parse(bounded(p/'package.json'));need(h(canon(g))==m['package_sha256']and m['source_raw_sha256']==rs and m['source_set']==parse(raw),'E_PIN','ordinary package source identity differs')
   files=[(out,canon(g)+b'\n')]
  else:
   receipt=parse(bounded(p/'receipt.json'));manifest_raw=bounded(p/'project.json');manifest=parse(manifest_raw);generated=source_files(manifest,p)
   need(receipt['canonical_package_byte_identical']and receipt['method_port_local_identity_exact']and receipt['object_layout_sha256']==h(canon(m['object_layouts']))and receipt['runtime_helpers_sha256']==m['runtime_helpers_sha256']and receipt['source_sha256']==h(canon(parse(raw)))and receipt['prior_map_sha256']==mh and receipt['java_manifest_raw_sha256']==h(manifest_raw)and manifest==m['source_set'],'E_PIN','actual Java source set reimport identity differs')
   destinations=[out.parent/n for n in generated];need(len({p.resolve()for p in (*outputs,*destinations)})==len(outputs)+len(destinations)and all(not os.path.lexists(t)for t in destinations),'E_OUTPUT','new Java source-set members must not already exist')
   files=[(out,manifest_raw),(rp,canon(receipt)+b'\n')]+[(out.parent/n,v)for n,v in generated.items()]
  files += [(mp,canon(m)+b'\n'),(ip,canon(ir)),(bp,canon(bundle)),(lp,canon(lock)+b'\n')]
  check,rc=core_call([str(core),'check',str(p/'bundle.json'),'--expect-source-sha',h(canon(bundle))],core,cs)
  need(rc==0 and check.get('ok')and check.get('independent_transport_verified')and check.get('checked_ir_sha256')==h(canon(ir)),'E_CHECK','actual public independent managed package check differs')
  verify();need(bounded(a.source)==raw and h(core.read_bytes())==cs,'E_PIN','source/core changed before publication')
  if inbound:need(source_files(parse(raw),a.source.absolute().parent)==original_files,'E_PIN','source set member changed before publication')
  if outbound:need(bounded(a.java_base_source)==br and bounded(a.identity_map)==mr,'E_PIN','earlier package/map changed before publication')
  publish_files(files)
 return {'ok':True,'published':True,'profile_selection':'java-javac21-sum-exceptions','package_sha256':m['package_sha256'],'entry':m['entry'],'required_grants':m['required_grants'],'identity_map_sha256':h(canon(m)),'object_layout_sha256':h(canon(m['object_layouts'])),'object_scope':m['array_representation'],'completion_contract':m['completion_contract'],'width_contract':m['width_contract'],'checked_definition_count':len(m['checked_definition_ids']),'required_execution_profile':'local-heap-sum-v45','runtime_helpers_sha256':m['runtime_helpers_sha256'],'grant_source':'none; explicitly authorize run','checked_core_sha256':cs,'checked_ir_sha256':h(canon(ir)),'authority_scope':'new_checked_application_package_not_workspace_commit'if inbound else'derived_java_source_not_second_authority','artifacts':[{'path':str(p),'sha256':h(v),'bytes':len(v)}for p,v in files],**({}if inbound else{'exact_reimport':True,'edited_definitions':receipt['edited_definitions']})},0
