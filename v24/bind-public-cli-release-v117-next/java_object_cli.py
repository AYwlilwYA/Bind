"""Public managed Java compatibility projection: ordinary app package, no grants."""
import hashlib,os,re,subprocess,sys,tempfile
from pathlib import Path
AST='df34ad24d4281e2c38e87541e907db5e0ac982e64eeb3cf4a4bd9c44d2b7bb39'
BRIDGE='9c4f716e0d83ed5db4b5382dc3280b843a4f67b1aeae9d71a5d1197a49cd5fba'
CORES={'all':'427ce0eadf711c91e86c70b7f31b8aba6453d905223c5b86494bb73b5a8501ac','compact':'2016d6655ce89e974abef2a6514c516d0c258cc156790ff0edf1123e774890a6'}
def h(v):return hashlib.sha256(v).hexdigest()
def invoke(a,*,root,bounded,need,canon,parse,core_identity,core_call,publish_files):
 inbound=a.from_language=='java'and a.to_language=='bind';outbound=a.from_language=='bind'and a.to_language=='java'
 need((inbound or outbound)and a.java_managed_selection in CORES,'E_PROFILE','explicit managed Java direction and installed reviewed selection required')
 need(a.output and not any((a.apply_to,a.pin,a.entry,a.notes,a.notes_out,a.runtime_out,a.typescript_dir,a.cpp_namespace,a.cpp_entry_symbol,a.cpp_base_source,a.c_abi,a.c_callback_namespace,a.c_callback_base_source)),'E_INPUT','managed Java only publishes new checked package or derived source; no CAS/other profile options')
 d=root/'bind-java-object-v41';b=root/'bind-v38-managed-jvm/component';imp=d/'object_bridge.py';ast=d/'BindJavaObjectAst.java'
 def verify():need(h(imp.read_bytes())==BRIDGE and h(ast.read_bytes())==AST,'E_PIN','exact official managed Java adapter differs')
 verify();core,cs=core_identity(a);need(cs==CORES[a.java_managed_selection]and core.resolve()==(b/a.java_managed_selection/'bind-core-managed').resolve(),'E_ENGINE','explicit exact reviewed managed core path and SHA required')
 raw=bounded(a.source);rs=h(raw);need(a.expect_input_sha256 is None or a.expect_input_sha256==rs,'E_PIN','raw source pin differs')
 out=a.output.absolute();mp=(a.map or Path(str(out)+'.map.json')).absolute();ip=Path(str(out)+'.ir.json');bp=Path(str(out)+'.bundle.json');lp=Path(str(out)+'.lock.json');rp=Path(str(out)+'.receipt.json')
 if inbound:
  need(a.java_namespace and re.fullmatch('[A-Za-z0-9_.-]{1,80}',a.java_namespace)and a.java_entry_name and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',a.java_entry_name)and a.java_entry_descriptor and re.fullmatch(r'\([JZ]*\)(?:[IJZ]|\[B)',a.java_entry_descriptor)and not any((a.identity_map,a.java_base_source,a.expect_map_sha256)),'E_INPUT','explicit managed namespace/name/descriptor and new package')
  outputs=(out,mp,ip,bp,lp)
 else:
  need(a.identity_map and a.java_base_source and not any((a.java_namespace,a.java_entry_name,a.java_entry_descriptor)),'E_INPUT','exact earlier managed package and identity map required')
  br=bounded(a.java_base_source);mr=bounded(a.identity_map);mh=h(canon(parse(mr)));need(a.expect_map_sha256==mh,'E_PIN','Java origin map pin differs')
  outputs=(out,mp,ip,bp,lp,rp)
 need(len({p.resolve()for p in outputs})==len(outputs)and all(p.parent.is_dir()and not os.path.lexists(p)for p in outputs),'E_OUTPUT','new distinct managed package/source/map/IR/lock paths required')
 with tempfile.TemporaryDirectory(prefix='bind-public-java-managed-')as td:
  w=Path(td);p=w/'result'
  cmd=[sys.executable,str(imp),'import'if inbound else'export','--source',str(a.source.absolute()),'--selection',a.java_managed_selection,'--binding-root',str(b),'--cli-dir',str(Path(__file__).resolve().parent),'--output',str(p)]
  if inbound:cmd+=['--namespace',a.java_namespace,'--entry-name',a.java_entry_name,'--entry-descriptor',a.java_entry_descriptor]
  else:cmd+=['--base-source',str(a.java_base_source.absolute()),'--identity-map',str(a.identity_map.absolute())]
  try:r=subprocess.run(cmd,capture_output=True,timeout=180)
  except subprocess.TimeoutExpired:return {'ok':False,'code':'E_TIMEOUT','error':'actual managed Java analysis timed out','published':False},1
  x=parse(r.stdout);need(isinstance(x,dict)and type(x.get('ok'))is bool,'E_ENGINE','invalid managed Java receipt')
  if r.returncode or not x['ok']:return {**x,'published':False},1
  m=parse(bounded(p/'map.json'));ir=parse(bounded(p/'checked-ir.json'));bundle=parse(bounded(p/'bundle.json'));lock=parse(bounded(p/'library.lock.json'))
  need(m['package_sha256']==x['package_sha256']and m['checked_core_sha256']==cs and m['library_lock']==lock and x['grant_source']=='none' and isinstance(m['object_layouts'],dict),'E_PIN','managed checked metadata differs')
  if inbound:
   g=parse(bounded(p/'package.json'));need(h(canon(g))==m['package_sha256']and m['source_raw_sha256']==rs,'E_PIN','ordinary package source identity differs')
   files=[(out,canon(g)+b'\n')]
  else:
   receipt=parse(bounded(p/'receipt.json'));need(out.name==m['class']+'.java'and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.java',out.name),'E_OUTPUT','Java output basename must match actual class')
   j=bounded(p/out.name);need(receipt['canonical_package_byte_identical']and receipt['method_port_local_identity_exact']and receipt['object_layout_sha256']==h(canon(m['object_layouts']))and receipt['source_sha256']==h(canon(parse(raw))) and receipt['prior_map_sha256']==mh and receipt['java_raw_sha256']==h(j),'E_PIN','actual Java reimport identity differs')
   files=[(out,j),(rp,canon(receipt)+b'\n')]
  files += [(mp,canon(m)+b'\n'),(ip,canon(ir)),(bp,canon(bundle)),(lp,canon(lock)+b'\n')]
  check,rc=core_call([str(core),'check',str(p/'bundle.json'),'--expect-source-sha',h(canon(bundle))],core,cs)
  need(rc==0 and check.get('ok')and check.get('independent_transport_verified')and check.get('checked_ir_sha256')==h(canon(ir)),'E_CHECK','actual public independent managed package check differs')
  verify();need(bounded(a.source)==raw and h(core.read_bytes())==cs,'E_PIN','source/core changed before publication')
  if outbound:need(bounded(a.java_base_source)==br and bounded(a.identity_map)==mr,'E_PIN','earlier package/map changed before publication')
  publish_files(files)
 return {'ok':True,'published':True,'profile_selection':'java-javac21-object','package_sha256':m['package_sha256'],'entry':m['entry'],'required_grants':m['required_grants'],'identity_map_sha256':h(canon(m)),'object_layout_sha256':h(canon(m['object_layouts'])),'object_scope':'actual local mutable fields use shared heap cells; final immutable value slots; projection checks exact layouts','grant_source':'none; explicitly authorize run','checked_core_sha256':cs,'checked_ir_sha256':h(canon(ir)),'authority_scope':'new_checked_application_package_not_workspace_commit'if inbound else'derived_java_source_not_second_authority','artifacts':[{'path':str(p),'sha256':h(v),'bytes':len(v)}for p,v in files],**({}if inbound else{'exact_reimport':True,'edited_definitions':receipt['edited_definitions']})},0
