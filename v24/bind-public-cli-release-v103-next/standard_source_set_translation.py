"""Foreign source closure snapshot for existing adapters. No Bind primitives."""
import hashlib,os,re,stat,copy,tempfile,subprocess,sys
from pathlib import Path,PurePosixPath
from normalize_translation_candidate import candidate,transport_for_evidence,Refusal,NORMATIVE_SHA
import direct_translation_candidate as direct
def h(b):return hashlib.sha256(b).hexdigest()
SSA='c-gcc14-closed-ssa'
JAVA={'java-javac21-composition','java-javac21-arrays','java-javac21-exceptions','java-javac21-sum-exceptions','java-javac21-managed','java-javac21-ownership','java-javac21-object'}
JAVA_MULTI={'java-javac21-composition','java-javac21-arrays','java-javac21-exceptions','java-javac21-sum-exceptions'}
PROFILES={SSA}|JAVA
JVM_CORES={'all':'427ce0eadf711c91e86c70b7f31b8aba6453d905223c5b86494bb73b5a8501ac','compact':'2016d6655ce89e974abef2a6514c516d0c258cc156790ff0edf1123e774890a6'}
SUM_CORE='338c13f0ae169c35cd0b51a406ecfdad0443fb9cee39011b44c780d8757de929'
def source_snapshot(path,profile,bounded,parse,need):
 path=Path(path).absolute();need(path.is_file()and not path.is_symlink(),'E_SCOPE','ordinary bounded regular source manifest required')
 raw=bounded(path);root=path.parent
 if profile==SSA or profile in JAVA_MULTI:
  m=parse(raw)
  if profile==SSA:
   need(isinstance(m,dict)and set(m)=={'schema','project_id','units','files','include_dirs','defines','entry'}and m['schema']=='bind-c-gcc14-closed-ssa-project-v1','E_INPUT','explicit GCC source closure manifest required')
   need(isinstance(m['files'],list)and 1<=len(m['files'])<=256 and all(isinstance(n,str)for n in m['files']),'E_INPUT','bounded source closure names required')
   declared={n:None for n in m['files']};need(len(declared)==len(m['files']),'E_INPUT','duplicate closure member')
  else:
   need(isinstance(m,dict)and set(m)=={'schema','primary','files'}and m['schema']=='bind-java-source-set-v1'and isinstance(m['files'],list)and 1<=len(m['files'])<=16,'E_INPUT','explicit official Java source set required')
   declared={}
   for row in m['files']:
    need(isinstance(row,dict)and set(row)=={'path','sha256'}and isinstance(row['path'],str)and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.java',row['path'])and re.fullmatch('[0-9a-f]{64}',row['sha256'])and row['path']not in declared,'E_INPUT','unique pinned Java member required')
    declared[row['path']]=row['sha256']
   need(m['primary']in declared,'E_INPUT','source set primary required')
  files={}
  for n,expect in declared.items():
   q=PurePosixPath(n);need(not q.is_absolute()and str(q)==n and all(i not in ('..','.')and re.fullmatch(r'[A-Za-z0-9_+.-]+',i)for i in q.parts)and q.parts and n!=path.name,'E_SCOPE','unsafe source member path')
   p=root
   for i in q.parts:
    p=p/i;need(not p.is_symlink(),'E_SCOPE','source member symlink forbidden')
   need(p.is_file(),'E_SCOPE','source member missing: '+n);v=bounded(p);need(expect is None or h(v)==expect,'E_PIN','source member exact raw SHA differs: '+n)
   files[n]=v
  need(sum(map(len,files.values()))<=8*1024*1024,'E_RESOURCE','source closure exceeds 8 MiB')
 else:
  need(path.suffix=='.java','E_INPUT','explicit Java compilation unit required')
  files={}
 return raw,files

def invoke(a,*,root,bounded,need,canon,parse,legacy_call,artifact_files,preflight,publish_files,clear):
 if a.profile==SSA and a.from_language=='bind' and a.to_language=='c':
  return export_c(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,legacy_call=legacy_call,artifact_files=artifact_files,preflight=preflight,publish_files=publish_files,clear=clear)
 need(a.to_language=='bind' and not any((a.standard_base_source,a.identity_map,a.map,a.target_package,a.target_version,a.expect_map_sha256)),'E_STANDARD_PROJECTION','source-set adapter currently creates new canonical candidate; source package coordinates kept exact, no reverse or relocation')
 raw,files=source_snapshot(a.source,a.profile,bounded,parse,need);need(a.expect_input_sha256 is None or a.expect_input_sha256==h(raw),'E_PIN','foreign manifest/source raw pin differs')
 out=a.output.absolute();op=Path(str(out)+'.origin.json');need(out.parent.is_dir()and not any(os.path.lexists(p)for p in (out,op)),'E_OUTPUT','new canonical source and origin map required')
 with tempfile.TemporaryDirectory(prefix='bind-standard-source-set-')as td:
  w=Path(td);src=w/'foreign';src.mkdir();p=src/a.source.name;p.write_bytes(raw)
  for n,v in files.items():
   f=src/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
  b=clear(a);b.source=p;b.expect_input_sha256=h(raw)
  if a.profile==SSA:b.output=w/'legacy'
  else:
   b.output=w/'legacy.json'
   if a.profile=='java-javac21-sum-exceptions':
    b.core=root/'bind-native-v45-local-heap-sum-next/bind-core-local-heap-sum';b.core_sha256=SUM_CORE
   else:
    need(a.java_managed_selection in JVM_CORES,'E_INPUT','explicit reviewed managed selection required; no grant')
    b.core=root/'bind-v38-managed-jvm/component'/a.java_managed_selection/'bind-core-managed';b.core_sha256=JVM_CORES[a.java_managed_selection]
   need(b.core.is_file()and h(b.core.read_bytes())==b.core_sha256,'E_PIN','actual pinned historical foreign adapter checker unavailable')
  q,rc=legacy_call(b)
  if rc or not q.get('ok'):return {**q,'published':False,'standard':'bind-0.1'},rc or 1
  artifacts=artifact_files(q,w,bounded,need)
  if a.profile==SSA:
   raw_graph=artifacts[(b.output/'source.json').resolve()];old=parse(raw_graph);digest=h(canon(old));m=parse(artifacts[(b.output/'map.json').resolve()]);r=parse(artifacts[(b.output/'receipt.json').resolve()])
   need(digest==q['source_sha256']==r['actual_source_sha256']==m['source_sha256']and r['manifest_sha256']==h(raw)and r['source_inputs']=={n:h(v)for n,v in files.items()},'E_PIN','actual GCC compiler receipt does not prove exact input closure and graph')
   meta={'map':m,'compiler_receipt_sha256':h(canon(r)),'compiler_inputs':r['source_inputs'],'compiler_identity':{k:r[k]for k in ('gcc_sha256','cc1_sha256','core_sha256')},'compiler_units':{k:{n:v for n,v in x.items()if n in ('actual_dependencies','official_raw_ast_sha256','official_ssa_sha256','official_assembly_sha256')}for k,x in r['actual_compiler_units'].items()}}
  else:
   old=parse(artifacts[b.output.resolve()]);digest=h(canon(old));m=parse(artifacts[Path(str(b.output)+'.map.json').resolve()]);bundle=parse(artifacts[Path(str(b.output)+'.bundle.json').resolve()]);lock=parse(artifacts[Path(str(b.output)+'.lock.json').resolve()])
   need(digest==q['package_sha256']==m['package_sha256']and m['source_raw_sha256']==h(raw)and m['library_lock']==lock and (a.profile not in JAVA_MULTI or m['source_set']==parse(raw)),'E_PIN','actual javac source package/lock/closure proof differs')
   need(m.get('required_grants',[])==q.get('required_grants',[]),'E_PIN','actual Java provider requirements not identical')
   meta={'map':m,'lock':lock,'required_grants':m.get('required_grants',[]),'grant_source':'none'}
  try:
   standard,mig=direct.fresh(old,expected_source_sha256=digest,**({}if a.profile==SSA else {'entry':bundle['entry']['def'],'locked_bundle':bundle}),source_origin_sha=h(canon(meta)))
  except Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False,'standard':'bind-0.1','legacy_checked_source_sha256':digest,'foreign_adapter':a.profile,'source_closure_count':len(files),'required_grants':meta.get('required_grants',[]),'candidate_published':False,'grants_authorized':False,'translation_boundary':'actual_direct_standard_constructor_refusal_no_legacy_fallback'},1
  p2=w/'standard.json';p2.write_bytes(canon(standard));ck=preflight(p2,standard,parse,canon,need,root)
  if ck['ok'] and a.profile==SSA:need(ck['core']['checked_ir_sha256']==q['checked_ir_sha256'],'E_PIN','actual direct source standard IR differs from original mature GCC SSA checked IR')
  # The exact source closure is checked again before either publication or
  # reporting the candidate receipt. No unadmitted candidate graph escapes.
  last_raw,last_files=source_snapshot(a.source,a.profile,bounded,parse,need);need(last_raw==raw and last_files==files,'E_PIN','foreign source closure changed after actual semantic analysis')
  origin={'schema':'bind-standard-external-origin-v0.1','standard':'bind-0.1','normative_sha256':NORMATIVE_SHA,'source_language':a.from_language,'source_dialect':a.source_dialect,'source_abi':a.source_abi,'legacy_adapter':a.profile,'legacy_core_sha256':q.get('checked_core_sha256'),'source_raw_sha256':h(raw),'source_closure':{n:h(v)for n,v in files.items()},'migration':mig,'legacy_projection_metadata':meta,'legacy_artifact_sha256':{str(f.relative_to(w)):h(v)for f,v in artifacts.items()},'standard_preflight':ck,'authority':'foreign_projection_metadata_only_not_second_program_source'}
  if not ck['ok']:return {**ck,'standard_candidate_sha256':mig['candidate_source_sha256'],'legacy_checked_source_sha256':digest,'foreign_adapter':a.profile,'source_closure_count':len(files),'definition_count':len(mig['definition_id_map']),'required_grants':meta.get('required_grants',[]),'grants_authorized':False,'candidate_published':False},1
  publish_files([(out,canon(standard)+b'\n'),(op,canon(origin)+b'\n')])
  return {'ok':True,'published':True,'standard':ck['standard'],'status':ck['status'],'source_dialect':a.source_dialect,'source_abi':a.source_abi,'foreign_adapter':a.profile,'program':ck['program'],'transport_source_sha256':ck['transport_source_sha256'],'checked_ir_sha256':ck['core']['checked_ir_sha256'],'identity_map_sha256':h(canon(origin)),'source_closure_count':len(files),'definition_count':len(mig['definition_id_map']),'business_accepted':False,'workspace_created':False,'grants_authorized':False,'artifacts':[{'path':str(out),'sha256':h(out.read_bytes())},{'path':str(op),'sha256':h(op.read_bytes())}]},0

def export_c(a,*,root,bounded,need,canon,parse,legacy_call,artifact_files,preflight,publish_files,clear):
 need(not any((a.standard_base_source,a.identity_map,a.map,a.target_package,a.target_version,a.expect_map_sha256,a.entry)),'E_INPUT','C executable target derives from current exact standard source, not external old map or alternate root')
 out=a.output.absolute();need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new derived C output directory required')
 raw=bounded(a.source);current=parse(raw);need(a.expect_input_sha256 is None or a.expect_input_sha256==h(raw),'E_PIN','canonical source raw pin differs')
 direct_source=current.get('port_encoding')=='direct-static-v1';need(direct_source or 'port_encoding'not in current,'E_SCHEMA','known direct or historical compatibility source encoding required')
 ck=preflight(a.source.absolute(),current,parse,canon,need,root,allow_historical=not direct_source)
 if not ck['ok']:return ck,1
 try:lowered=direct.checked_transport_for_target(current)if direct_source else transport_for_evidence(current)
 except Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False,'standard':'bind-0.1'},1
 need(h(canon(lowered))==ck['transport_source_sha256'],'E_PIN','derived closed ordinary transport differs from actual standard lowering')
 with tempfile.TemporaryDirectory(prefix='bind-standard-c-target-')as td:
  w=Path(td);src=w/'derived-transport.json';src.write_bytes(canon(lowered));b=clear(a);b.source=src;b.output=w/'target';b.expect_input_sha256=h(src.read_bytes())
  # Existing bundle converter flattens definitions, but a detached
  # executable root's checked transport retains only *reachable* functions.
  # Retain precisely those actual verified IDs for target projection, never
  # remove them from the standard authority or guess graph reachability.
  comp=root/'bind-c-gcc14-ssa';core=root/'bind-v37-flow-fix/bind-core-flow-fix'
  pins={'derive_c.py':'188aae338de2b7265bf484c49e1468472b2eda069882a9c1facfef8d931441ef','ssa_bridge.py':'95a40d43e8f5c52e60b3ed1d807ebb28132ad43dc5744d5478da90057f3da053'}
  need(all((comp/k).is_file()and h((comp/k).read_bytes())==v for k,v in pins.items())and core.is_file()and h(core.read_bytes())=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8','E_ENGINE','exact checked ordinary converter/core required')
  def run(argv):
   q=subprocess.run([str(x)for x in argv],capture_output=True,timeout=180)
   need(q.returncode==0,'E_TARGET_UNSUPPORTED','existing checked C target/transport refused: '+q.stderr.decode(errors='replace')[-400:])
   return parse(q.stdout)
  tr=run([core,'translate',src,'--expect-source-sha',h(canon(lowered))]);ir=tr['ir'];need(tr.get('independent_transport_verified')and h(canon(ir))==ck['core']['checked_ir_sha256']==tr['checked_ir_sha256'],'E_PIN','actual independent original wire differs')
  # Use exact existing converter rather than invent another source mapping.
  qualified,local_target_aliases=direct.qualify_target_transport(lowered);qsrc=w/'explicit-target-transport.json';qsrc.write_bytes(canon(qualified))
  qt=run([core,'translate',qsrc,'--expect-source-sha',h(canon(qualified))]);need(qt.get('independent_transport_verified') and canon(qt['ir'])==canon(ir),'E_PIN','qualified target compatibility spelling changes actual standard IR')
  flat=run([sys.executable,'-I','-c','import sys,json;sys.path.insert(0,sys.argv[1]);from derive_c import convert;print(json.dumps(convert(json.load(open(sys.argv[2])))))',comp,qsrc])
  reachable={f['id']for f in ir['functions']};need(reachable<=set(flat['defs'])and flat['entry']in reachable,'E_PIN','checked reachable stable function identity differs')
  omitted=sorted(set(flat['defs'])-reachable);flat['defs']={i:x for i,x in flat['defs'].items()if i in reachable}
  f=w/'flat.json';f.write_bytes(canon(flat));tr2=run([core,'translate',f,'--expect-source-sha',h(canon(flat))]);need(tr2.get('independent_transport_verified')and canon(tr2['ir'])==canon(ir)and tr2['checked_ir_sha256']==tr['checked_ir_sha256'],'E_PIN','actual checked executable-root projection wire differs')
  z=w/'target';z.mkdir();q=run([Path(__file__).resolve().parent/'bind','compile-target','--target','c','--source',f,'--output',z/'program.c'])
  need(q.get('ok')and q['checked_ir_sha256']==tr['checked_ir_sha256'],'E_PIN','existing actual C compile target proof differs')
  fs=artifact_files({'artifacts':[{'path':q[k],'sha256':q[k+'_sha256']}for k in ('artifact','helper','manifest')]},w,bounded,need)
  names={'program.c','program.c.manifest.json','bind_checked_width.h'}
  need({file.name for file in fs}==names,'E_PIN','actual expected C executable target artifacts differ')
  proof={'exact_independently_checked_ir_equal':True,'original_source_sha256':h(canon(lowered)),'flat_source_sha256':h(canon(flat)),'checked_ir_sha256':tr['checked_ir_sha256'],'qualified_static_target_transport_sha256':h(canon(qualified)),'explicit_static_target_aliases':local_target_aliases,'included_reachable_DefIDs':sorted(reachable),'omitted_unreachable_DefIDs':omitted,'scope':'selected original executable root, not complete library export','backend_receipt':q}
  rec={'schema':'bind-standard-executable-c-projection-v0.1','standard':'bind-0.1','normative_sha256':NORMATIVE_SHA,'canonical_source_sha256':h(canon(current)),'transport_source_sha256':ck['transport_source_sha256'],'checked_ir_sha256':ck['core']['checked_ir_sha256'],'exact_independent_checked_ir_equal':True,'authority':'derived_c_target_only_not_second_program_source','source_encoding':'direct-static-v1'if direct_source else 'historical_named_compatibility_only','standard_preflight':ck,'business_accepted':False,'projection_proof_sha256':h(canon(proof))}
  need(bounded(a.source)==raw,'E_PIN','canonical source changed after deriving C')
  publish=[(out/f.name,v)for f,v in fs.items() if f.name in names];publish.append((out/'standard-receipt.json',canon(rec)+b'\n'));publish.append((out/'projection-proof.json',canon(proof)+b'\n'))
  out.mkdir(mode=0o700)
  try:publish_files(publish)
  except BaseException:
   try:out.rmdir()
   except OSError:pass
   raise
 return {'ok':True,'published':True,'standard':ck['standard'],'status':'derived_c_projection_exact_independently_checked_ir','source_encoding':'direct-static-v1'if direct_source else 'historical_named_compatibility_only','program':ck['program'],'checked_ir_sha256':ck['core']['checked_ir_sha256'],'business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(f),'sha256':h(v)}for f,v in publish]},0
