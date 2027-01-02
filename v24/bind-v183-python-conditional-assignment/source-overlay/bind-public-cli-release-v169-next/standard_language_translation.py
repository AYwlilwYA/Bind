"""Peripheral existing source adapters -> one Bind 0.1 candidate authority.
The sole actual public standard preflight owns admission; no fallback or
workspace creation/approval. Legacy translator files are temporary proof."""
import copy,hashlib,json,os,re,subprocess,tempfile
from pathlib import Path
from normalize_translation_candidate import candidate,inverse_for_legacy_flat,partition,transport_for_evidence,Refusal,NORMATIVE_SHA
import direct_translation_candidate as direct
PROFILE='bind-0.1'
ROUTES={
 'python-collections':('python','python3',('none',)),
 'python-value-collections':('python','python3',('none',)),
 'python-range':('python','python3',('none',)),
 'python-map':('python','python3',('none',)),
 'python-keyword-result-project-v1':('python','python3.12',('none',)),
 'python-closed-result-project-v1':('python','python3.12',('none',)),
 'c-i64':('c','c11',('lp64-signed-char',)),
 'c-fixed32':('c','c11',('lp64-signed-char',)),
 'c-fixed32-multi':('c','c11',('lp64-signed-char',)),
 'c-fixed32-const-data-multi':('c','c11',('lp64-signed-char',)),
 'c-fixed32-mutable-data-multi':('c','c11',('lp64-signed-char',)),
 'c-fixed-width':('c','gnu11',('lp64-signed-char','lp64-unsigned-char')),
 'c-fixed-width-multi':('c','c11',('lp64-signed-char','lp64-unsigned-char')),
 'c-lp64-structured-switch-project-v1':('c','c11',('lp64-signed-char',)),
 'c-lp64-closed-callback-project-v1':('c','c11',('lp64-signed-char',)),
 'c-lp64-closed-callback':('c','c11',('lp64-signed-char',)),
 'c-lp64-embedded-array-project':('c','c11',('lp64-signed-char',)),
 'c-lp64-local-struct':('c','c11',('lp64-signed-char',)),
 'c-lp64-struct-array-project':('c','c11',('lp64-signed-char',)),
 'c-gcc14-byte-memory':('c','gnu11',('lp64-signed-char',)),
 'c-gcc14-reachable-ssa':('c','gnu11',('lp64-signed-char',)),
 'c-gcc14-closed-ssa':('c','gnu11',('lp64-signed-char',)),
 'cpp-gcc14-closed':('cpp','c++20',('lp64',)),
 'cpp-gcc14-control':('cpp','c++20',('lp64',)),
 'cpp-libclang19-enum-value':('cpp','c++20',('lp64',)),
 'cpp-libclang19-role-template-project-v1':('cpp','c++20',('lp64',)),
 'cpp-libclang19-template-project-v1':('cpp','c++20',('lp64',)),
 'cpp-libclang19-pod-project-v1':('cpp','c++20',('lp64',)),
 'cpp-libclang19-pod-value':('cpp','c++20',('lp64',)),
 'cpp-gcc14-width':('cpp','c++20',('lp64',)),
 'java-javac21-role-sum-project':('java','java21',('jvm21',)),
 'java-javac21-sealed-record-project':('java','java21',('jvm21',)),
 'java-javac21-record-project':('java','java21',('jvm21',)),
 'java-javac21-record-value':('java','java21',('jvm21',)),
 'java-javac21-static':('java','java21',('jvm21',)),
 'java-javac21-managed':('java','java21',('jvm21',)),
 'java-javac21-ownership':('java','java21',('jvm21',)),
 'java-javac21-object':('java','java21',('jvm21',)),
 'java-javac21-composition':('java','java21',('jvm21',)),
 'java-javac21-arrays':('java','java21',('jvm21',)),
 'java-javac21-exceptions':('java','java21',('jvm21',)),
 'java-javac21-sum-exceptions':('java','java21',('jvm21',)),
 'typescript-discriminated-project-v1':('typescript','typescript5.9',('none',)),
 'typescript-readonly-generic-project-v1':('typescript','typescript5.9',('none',)),
 'typescript-readonly-package-v1':('typescript','typescript5.9',('none',)),
 'typescript-checked-i64-sdk':('typescript','typescript5.9',('none',)),
 'typescript-number-f64':('typescript','typescript5.9',('none',))}
REVERSE_FLAT={'c-fixed-width','python-collections','python-value-collections','python-range','python-map','cpp-gcc14-closed','cpp-gcc14-control','cpp-gcc14-width','java-javac21-static','c-lp64-local-struct','c-lp64-closed-callback','c-i64'}
FLAGS=('entry','cpp_namespace','cpp_entry_symbol','java_namespace','java_entry_name','java_entry_descriptor','java_managed_selection','c_callback_namespace','c_struct_namespace','c_abi')
STD_FLAGS=('standard','source_dialect','source_abi','target_package','target_version','standard_base_source','editable_projection')
def h(v):return hashlib.sha256(v).hexdigest()
def register(p):
 p.add_argument('--standard',choices=(PROFILE,),help='统一目标 Bind 0.1 标准对象；旧 adapter 仅外围兼容')
 p.add_argument('--source-dialect',help='外语方言（c11/gnu11/c++20/python3/java21/typescript5.9）；反导时为目标外语方言')
 p.add_argument('--source-abi',help='外语 ABI（如lp64-signed-char/lp64/jvm21/none），不改变Bind语义')
 p.add_argument('--target-package',help='历史flat外语译入时明确新包身份')
 p.add_argument('--target-version',help='明确新包版本，非移动版本')
 p.add_argument('--editable-projection',action='store_true',help='selected GCC route: actual editable C projection with exact map and limited literal edits, not executable hosted target')
 p.add_argument('--standard-base-source',type=Path,help='反导时明确原标准候选源；不使用历史旧graph作为第二权威')
def clear(a):
 b=copy.copy(a)
 for k in STD_FLAGS:setattr(b,k,None)
 return b
def artifact_files(result,root,bounded,need):
 d={}
 for row in result.get('artifacts',[]):
  p=Path(row['path']);need(p.resolve().is_relative_to(root.resolve()) and p.is_file()and not p.is_symlink(),'E_SCOPE','legacy adapter artifact escaped detached scratch')
  v=bounded(p);need(h(v)==row['sha256'],'E_PIN','actual legacy artifact receipt differs')
  d[p.resolve()]=v
 return d
def stage_meta(files,legacy_output,parse):
 out={}
 for p,b in files.items():
  if p==legacy_output.resolve():continue
  for suffix,k in (('.notes.json','notes'),('.map.json','map'),('.lock.json','lock'),('.bundle.json','bundle')):
   if p.name==legacy_output.name+suffix:out[k]=parse(b)
 return out
def preflight(path,canonical,parse,canon,need,root,allow_historical=False,role_control=False):
 cmd=[str(Path(__file__).resolve().parent/'bind'),'check','--standard',PROFILE,'--source',str(path)]+(['--role-control']if role_control else [])
 # Use the actual current public CLI in this module's own directory. A
 # later release directory can differ; never guess via a historical path.
 try:p=subprocess.run(cmd,capture_output=True,timeout=180)
 except subprocess.TimeoutExpired:return {'ok':False,'code':'E_TIMEOUT','error':'actual standard preflight timed out','published':False}
 x=parse(p.stdout);need(type(x.get('ok'))is bool,'E_ENGINE','actual standard preflight reply')
 if p.returncode or not x['ok']:return {**x,'published':False,'standard':'bind-0.1','translation_boundary':'standard_source_not_admitted_no_legacy_fallback'}
 need(x.get('status')=='standard_source_checked_not_business_accepted'and x.get('standard',{}).get('id')==PROFILE and (canonical.get('port_encoding')=='direct-static-v1' or allow_historical and 'port_encoding'not in canonical) and x.get('program',{}).get('source_sha256')==h(canon(canonical)) and x.get('business_accepted') is False and x.get('workspace_created') is False and x.get('core',{}).get('independent_transport_verified') is True and re.fullmatch('[0-9a-f]{64}',x.get('core',{}).get('checked_ir_sha256','')) and x.get('transport_program',{}).get('source_sha256')==x.get('transport_source_sha256'),'E_PIN','exact public standard preflight source/transport evidence differs')
 return x
def invoke(a,*,root,bounded,need,canon,parse,legacy,core_identity,file_pin,pin_validate,read_json,core_call,publish_files):
 need(h((Path(__file__).resolve().parent/'direct_translation_candidate.py').read_bytes())=='1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769','E_ENGINE','exact direct standard translation constructor differs')
 inbound=a.to_language=='bind'and a.from_language!='bind';outbound=a.from_language=='bind'and a.to_language!='bind'
 if inbound and a.from_language=='c'and a.profile is None:
  p=Path(__file__).resolve().parent/'c_auto_selection.py'
  need(p.is_file()and p.resolve()==p,'E_ENGINE','exact automatic C selection path differs')
  raw=p.read_bytes();need(h(raw)=='cb4248dde63eedec8e40361a61ccb830a960146a76d3967d553faa2b269018ee','E_ENGINE','exact automatic C selection component differs')
  import types
  ca=types.ModuleType('_bind_c_auto_exact');ca.__file__=str(p);ca._SELF_BYTES=raw
  exec(compile(raw,str(p),'exec'),ca.__dict__)
  need(p.read_bytes()==raw,'E_ENGINE','automatic C selection bytes changed after exact loading')
  def selected(b,safe_publish):return invoke(b,root=root,bounded=bounded,need=need,canon=canon,parse=parse,legacy=legacy,core_identity=core_identity,file_pin=file_pin,pin_validate=pin_validate,read_json=read_json,core_call=core_call,publish_files=safe_publish)
  return ca.invoke(a,root,selected,publish_files)
 foreign=a.from_language if inbound else a.to_language;route=ROUTES.get(a.profile)
 need(a.standard==PROFILE and (inbound or outbound) and route and route[0]==foreign and a.source_dialect==route[1]and a.source_abi in route[2],'E_FOREIGN_DIALECT','explicit supported foreign adapter/dialect/ABI required; no automatic dialect or ABI guessing')
 need(a.core_sha256 is None and Path(a.core).resolve()==Path(a.standard_default_core).resolve() and a.typescript_dir is None,'E_INPUT','standard translation uses exact bundled historical adapter and standard checker; no explicit core override')
 need(a.output and not any((a.apply_to,a.pin,a.notes,a.notes_out,a.runtime_out,a.cpp_base_source,a.java_base_source,a.c_callback_base_source,a.c_struct_base_source)),'E_INPUT','standard translation outputs new candidates/derived projections only, no old authority or unrelated override')
 need(a.c_abi is None,'E_FOREIGN_ABI','use only explicit --source-abi in standard translation')
 if a.profile=='python-keyword-result-project-v1':
  need(h((Path(__file__).resolve().parent/'python_keyword_cli.py').read_bytes())=='22b8347d2e0007ccd21430026905c8197e471a26c348572b32ab3920f1b022fc','E_ENGINE','exact CPython keyword result adapter differs')
  import python_keyword_cli
  return python_keyword_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='python-closed-result-project-v1':
  need(h((Path(__file__).resolve().parent/'python_result_cli.py').read_bytes())=='4604ce4bb67c6a2c22360733737e252d071eb56bfa9a736801d5523fac0e151b','E_ENGINE','exact CPython finite-result project adapter differs')
  import python_result_cli
  return python_result_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.editable_projection:
  need(a.profile=='c-gcc14-reachable-ssa','E_INPUT','editable projection only in explicit selected GCC C adapter')
  need(h((Path(__file__).resolve().parent/'c_editable_projection_cli.py').read_bytes())=='96a460c4fea9f1a2b50e9e9de9a0f304d20e6b23eb320aafc94f9f7532118ae9','E_ENGINE','exact editable C projection adapter differs')
  import c_editable_projection_cli
  return c_editable_projection_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='c-gcc14-byte-memory':
  need(h((Path(__file__).resolve().parent/'c_gcc_byte_memory_standard_cli.py').read_bytes())=='fa6bda2c733bf8b6e10757cebf6cf3041dae9d829aa8cb07e0babf7acf0a11fd','E_ENGINE','exact GCC14 byte-region source-set adapter differs')
  import c_gcc_byte_memory_standard_cli
  return c_gcc_byte_memory_standard_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='c-gcc14-reachable-ssa':
  need(h((Path(__file__).resolve().parent/'c_gcc_reachable_cli.py').read_bytes())=='fdfb43837e07a16bd58147e6f4040a450f7a44d837670d12888603af5d031ddb','E_ENGINE','exact selected GCC14 SSA source-set adapter differs')
  import c_gcc_reachable_cli
  return c_gcc_reachable_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='c-lp64-structured-switch-project-v1':
  need(h((Path(__file__).resolve().parent/'c_structured_switch_cli.py').read_bytes())=='397d0d3d4725a1fcf36b4b46a5d80af3201a81e01071fdb6c872391b0f71dbc8','E_ENGINE','exact C structured switch source-set adapter differs')
  import c_structured_switch_cli
  return c_structured_switch_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='c-lp64-closed-callback-project-v1':
  need(h((Path(__file__).resolve().parent/'c_closed_callback_project_cli.py').read_bytes())=='fb7d6c3c197c6761c798bee7533f9a375f95b6a33ab747be41267d325eb9865a','E_ENGINE','exact closed C callback source-set adapter differs')
  import c_closed_callback_project_cli
  return c_closed_callback_project_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='c-lp64-embedded-array-project':
  need(h((Path(__file__).resolve().parent/'c_embedded_array_cli.py').read_bytes())=='8018f612429112b684e5e646d347960f5abc31d7d2fc3fe13e8fd4867b3bfe05','E_ENGINE','exact C embedded-array project adapter differs')
  import c_embedded_array_cli
  return c_embedded_array_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='typescript-discriminated-project-v1':
  need(h((Path(__file__).resolve().parent/'ts_sum_project_cli.py').read_bytes())=='aaf4b87ca5b151a196528b91aed86165ec82b03cbbec034e3d875017d63553cc','E_ENGINE','exact official TS discriminated project adapter differs')
  import ts_sum_project_cli
  return ts_sum_project_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='typescript-readonly-generic-project-v1':
  need(h((Path(__file__).resolve().parent/'ts_generic_project_cli.py').read_bytes())=='4b37aca000100372ba3e078be5d2dc9dbb817ba75d38267419a699db4c815e17','E_ENGINE','exact official TS readonly generic project adapter differs')
  import ts_generic_project_cli
  return ts_generic_project_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='typescript-readonly-package-v1':
  need(h((Path(__file__).resolve().parent/'ts_readonly_project_cli.py').read_bytes())=='c864dd81e29d9c9a8a6ba4748a6f5bd5a2c4179c4700405396946a01c262513c','E_ENGINE','exact official TS readonly project adapter differs')
  import ts_readonly_project_cli
  return ts_readonly_project_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='java-javac21-role-sum-project':
  need(h((Path(__file__).resolve().parent/'java_role_sum_cli.py').read_bytes())=='c821dbe2905080de4f6f2b783949a4358d358016d1f167323ab68307f9794b5b','E_ENGINE','exact Java role/sum adapter differs')
  import java_role_sum_cli
  return java_role_sum_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='java-javac21-sealed-record-project':
  need(h((Path(__file__).resolve().parent/'java_adt_cli.py').read_bytes())=='dce037ff8cbbd8f8e116b79f3864a921d90a493c00e2dce869dfb9a8be5e11a2','E_ENGINE','exact Java sealed-record adapter differs')
  import java_adt_cli
  return java_adt_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='java-javac21-record-project':
  need(h((Path(__file__).resolve().parent/'java_record_project_cli.py').read_bytes())=='cadc4e6f4a6ad82594ebed9f9262f6382882b644b2fd92ab8af99073c07ca0df','E_ENGINE','exact Java record project adapter differs')
  import java_record_project_cli
  return java_record_project_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='java-javac21-record-value':
  need(h((Path(__file__).resolve().parent/'java_record_cli.py').read_bytes())=='aae7c4ec69d97a9e9d9305dcda4e8c71c404bb5e072417269b6937ca411b1a3f','E_ENGINE','exact Java record adapter differs')
  import java_record_cli
  return java_record_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='cpp-libclang19-enum-value':
  need(h((Path(__file__).resolve().parent/'cpp_enum_cli.py').read_bytes())=='543b2bd115a5a3ed866d9d585b26604b29a93fcd52b39f21887cb85cd091c956','E_ENGINE','exact C++ scoped enum adapter differs')
  import cpp_enum_cli
  return cpp_enum_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='cpp-libclang19-role-template-project-v1':
  need(h((Path(__file__).resolve().parent/'cpp_role_template_cli.py').read_bytes())=='5bf4782459f90269f638f75ee3778cbadf6e5fa5e0376d9ad9569211684566c6','E_ENGINE','exact C++ POD template source-set adapter differs')
  import cpp_role_template_cli
  return cpp_role_template_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='cpp-libclang19-template-project-v1':
  need(h((Path(__file__).resolve().parent/'cpp_template_cli.py').read_bytes())=='fca1465faa090bfcddbc1b7ed8d576113b2a6dc8fc046db8a30df98b50e0b532','E_ENGINE','exact C++ template source-set adapter differs')
  import cpp_template_cli
  return cpp_template_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='cpp-libclang19-pod-project-v1':
  need(h((Path(__file__).resolve().parent/'cpp_project_cli.py').read_bytes())=='0089a014dbf9026c2698876888603beb2f16cae3b537eb1a302120a884ee6252','E_ENGINE','exact C++ POD source-set adapter differs')
  import cpp_project_cli
  return cpp_project_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 if a.profile=='cpp-libclang19-pod-value':
  need(h((Path(__file__).resolve().parent/'cpp_pod_cli.py').read_bytes())=='706509e862174653cc42f211454f26445f43a43c1fc7dd63a4adf2b0926b1ff9','E_ENGINE','exact C++ POD adapter differs')
  import cpp_pod_cli
  return cpp_pod_cli.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,preflight=preflight,publish_files=publish_files)
 # Until source-set locks can be admitted by the standard workbench, only
 # exact single-file foreign source inputs can be published.
 managed_profiles={'c-gcc14-closed-ssa','java-javac21-managed','java-javac21-ownership','java-javac21-object','java-javac21-composition','java-javac21-arrays','java-javac21-exceptions','java-javac21-sum-exceptions'}
 if a.profile in managed_profiles:
  need(h((Path(__file__).resolve().parent/'standard_source_set_translation.py').read_bytes())=='4029e791cf5e0993e4b9c68401e0d981151d5388edc287d08c733d6c2657a74d','E_ENGINE','exact source-set adapter differs')
  import standard_source_set_translation as sts
  def call_legacy(args):return legacy(args,core_identity=core_identity,core_call=core_call,file_pin=file_pin,pin_validate=pin_validate,read_json=read_json,parse=parse,publish_files=publish_files)
  return sts.invoke(a,root=root,bounded=bounded,need=need,canon=canon,parse=parse,legacy_call=call_legacy,artifact_files=artifact_files,preflight=preflight,publish_files=publish_files,clear=clear)
 need(a.profile in {'python-collections','python-value-collections','python-range','python-map','c-i64','cpp-gcc14-closed','cpp-gcc14-control','cpp-gcc14-width','java-javac21-static','c-lp64-local-struct','c-lp64-closed-callback','c-fixed-width','typescript-checked-i64-sdk','typescript-number-f64'},'E_STANDARD_PROJECTION','standard adapter route requires verified single-file source lock; historical other adapters remain separate')
 raw=bounded(a.source);need(a.expect_input_sha256 is None or a.expect_input_sha256==h(raw),'E_PIN','translation source pin differs')
 source_closure={}
 if inbound and foreign=='typescript':
  need(a.source.suffix=='.mts' and not a.source.is_symlink(),'E_SCOPE','bounded regular original TypeScript compilation unit required')
  if a.profile=='typescript-checked-i64-sdk':
   sdk=a.source.absolute().parent/'bind_i64.mts'
   need(sdk.is_file() and not sdk.is_symlink(),'E_SCOPE','exact checked SDK sibling required')
   sr=bounded(sdk);need(h(sr)=='b9b9b4553e142f6e67d315e1fe726894237157951fe06fdd15cbc1bf560efa86','E_PIN','exact TypeScript SDK sibling differs')
   source_closure[sdk.name]=h(sr)

 def call(args):return legacy(args,core_identity=core_identity,core_call=core_call,file_pin=file_pin,pin_validate=pin_validate,read_json=read_json,parse=parse,publish_files=publish_files)
 out=a.output.absolute()
 need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new standard/foreign output required')
 if inbound:
  need(not a.standard_base_source and not a.identity_map,'E_INPUT','new standard candidate, no existing authority migration')
  if a.map:need((foreign=='python'or a.profile in ('c-i64','c-fixed-width'))and a.expect_map_sha256 is not None,'E_INPUT','only exact explicit prior Python/C text projection map for reimport')
  else:need(not a.expect_map_sha256,'E_INPUT','projection map hash requires actual map')
  origin_path=Path(str(out)+'.origin.json');need(not os.path.lexists(origin_path),'E_OUTPUT','new standard origin evidence required')
  with tempfile.TemporaryDirectory(prefix='bind-standard-translate-')as td:
   w=Path(td);legacy_out=w/'legacy.json';b=clear(a);b.output=legacy_out;b.notes_out=None;b.runtime_out=None
   if a.profile=='c-fixed-width':b.c_abi=a.source_abi
   if a.profile=='typescript-number-f64':
    # Actual existing historical adapter checker only. Standard preflight
    # below remains the sole current standard authority; no alternate run.
    b.core=root/'bind-float-interpreted-runtime-kit/shared/bind-core';b.core_sha256='a0b35098d663d88e1c872d4cccd1ab5214c3b6f08bb4588c4386f9cba5f4be4f'
    need(b.core.is_file()and h(b.core.read_bytes())==b.core_sha256,'E_ENGINE','exact existing TypeScript Number checker unavailable')
   q,rc=call(b)
   if rc or not q.get('ok'):return {**q,'published':False,'standard':'bind-0.1'},rc or 1
   files=artifact_files(q,w,bounded,need);need(legacy_out.resolve()in files,'E_PIN','actual legacy translator source missing')
   old=parse(files[legacy_out.resolve()]);meta=stage_meta(files,legacy_out,parse);old_sha=h(canon(old))
   need(q.get('program',{}).get('source_sha256')==old_sha,'E_PIN','legacy actual checked source receipt differs')
   origin_meta={k:v for k,v in meta.items()if k in ('map','notes','lock')}
   if foreign=='typescript':
    tm=origin_meta.get('map',{});need(tm.get('source_sha256')==h(raw) and tm.get('bind_source_sha256')==old_sha and tm.get('typescript_version')=='5.9.3','E_PIN','actual official TypeScript source/semantic mapping receipt differs')
    if a.profile=='typescript-checked-i64-sdk':need(tm.get('sdk_sha256')==source_closure.get('bind_i64.mts'),'E_PIN','actual official SDK dependency differs')
   if a.profile=='c-fixed-width' and origin_meta.get('notes',{}).get('uses_exact_generated_helper'):
    helper=a.source.absolute().parent/'bind_checked_width.h';need(helper.is_file()and not helper.is_symlink()and h(bounded(helper))=='2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc','E_PIN','exact existing generated C helper required')
    source_closure[helper.name]=h(bounded(helper))

   source_origin_sha=h(canon(origin_meta))
   try:
    if old.get('schema')==1:
     need(a.target_package and a.target_version,'E_INPUT','explicit target package/version required for legacy flat source')
     # Historical flat ordinary graph has no module ownership. Use one
     # explicit imported module rather than infer source lexical names.
     standard,migrate=direct.fresh(old,expected_source_sha256=old_sha,package=a.target_package,version=a.target_version,module_map={i:'imported'for i in old['defs']},exports=[old['entry']],entry=old['entry'],source_origin_sha=source_origin_sha)
    elif old.get('schema')=='bind-bundle-v1':
     need(not a.target_package and not a.target_version,'E_INPUT','ordinary bundle keeps exact declared coordinate')
     standard,migrate=direct.fresh(old,expected_source_sha256=old_sha,source_origin_sha=source_origin_sha)
    else:
     need(not a.target_package and not a.target_version and 'bundle'in meta,'E_SCOPE','ordinary package requires actual adapter-assembled bundle; no coordinate rewrite')
     standard,migrate=direct.fresh(old,expected_source_sha256=old_sha,entry=meta['bundle']['entry']['def'],locked_bundle=meta['bundle'],source_origin_sha=source_origin_sha)
   except Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'standard':'bind-0.1','published':False},1
   p=w/'standard.json';p.write_bytes(canon(standard))
   ck=preflight(p,standard,parse,canon,need,root)
   if not ck['ok']:return {**ck,'foreign_adapter':a.profile,'legacy_checked_source_sha256':old_sha,'actual_historical_checker_sha256':q.get('checked_core_sha256')or origin_meta.get('map',{}).get('bind_core_sha256'),'direct_candidate_sha256':migrate['candidate_source_sha256'],'source_closure_count':len(source_closure),'candidate_published':False,'grant_source':'none'},1
   origin={'schema':'bind-standard-external-origin-v0.1','standard':'bind-0.1','normative_sha256':NORMATIVE_SHA,'source_language':foreign,'source_dialect':a.source_dialect,'source_abi':a.source_abi,'legacy_adapter':a.profile,'legacy_core_sha256':q.get('checked_core_sha256')or origin_meta.get('map',{}).get('bind_core_sha256'),'source_raw_sha256':h(raw),'source_closure':source_closure,'forward_flags':{k:getattr(b,k,None)for k in FLAGS},'migration':migrate,'legacy_projection_metadata':origin_meta,'legacy_artifact_sha256':{p.name:h(v)for p,v in files.items()},'standard_preflight':ck,'authority':'foreign_projection_metadata_only_not_second_program_source'}
   need(bounded(a.source)==raw,'E_PIN','foreign source changed before standard publication')
   if a.map:need(h(canon(parse(bounded(a.map))))==a.expect_map_sha256,'E_PIN','foreign input map changed before standard publication')
   for name,digest in source_closure.items():
    p0=a.source.absolute().parent/name;need(p0.is_file()and not p0.is_symlink()and h(bounded(p0))==digest,'E_PIN','foreign source closure member changed: '+name)

   publish_files([(out,canon(standard)+b'\n'),(origin_path,canon(origin)+b'\n')])
   return {'ok':True,'published':True,'standard':ck['standard'],'status':ck['status'],'source_dialect':a.source_dialect,'source_abi':a.source_abi,'foreign_adapter':a.profile,'program':ck['program'],'transport_source_sha256':ck['transport_source_sha256'],'checked_ir_sha256':ck['core']['checked_ir_sha256'],'identity_map_sha256':h(canon(origin)),'business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(out),'sha256':h((out).read_bytes())},{'path':str(origin_path),'sha256':h(origin_path.read_bytes())}]},0
 # Exact canonical inverse: current graph only, with pinned original canonical
 # base and origin evidence. Initial subset is the proven flat pure adapters.
 need(a.profile in REVERSE_FLAT and a.standard_base_source and a.identity_map and a.expect_map_sha256 and not any((a.map,a.target_package,a.target_version,a.entry,a.cpp_namespace,a.cpp_entry_symbol,a.java_namespace,a.java_entry_name,a.java_entry_descriptor,a.java_managed_selection,a.c_callback_namespace,a.c_struct_namespace)),'E_STANDARD_PROJECTION','exact current/prior canonical source and pinned origin; supported flat adapter only')
 origin_raw=bounded(a.identity_map);origin=parse(origin_raw);need(h(canon(origin))==a.expect_map_sha256 and origin.get('schema')=='bind-standard-external-origin-v0.1'and origin.get('normative_sha256')==NORMATIVE_SHA and origin.get('legacy_adapter')==a.profile and origin.get('source_language')==foreign and origin.get('source_dialect')==a.source_dialect and origin.get('source_abi')==a.source_abi,'E_PIN','exact foreign origin standard/dialect/ABI/map required')
 base_raw=bounded(a.standard_base_source);base=parse(base_raw);current=parse(raw);mig=origin['migration'];need(h(canon(base))==mig['candidate_source_sha256']and mig['mode']=='explicit_closed_flat_to_ordinary_package','E_PIN','exact original canonical flat projection candidate required')
 try:
  direct_origin=mig.get('schema')=='bind-external-standard-direct-candidate-v1'
  if direct_origin:
   base_wire,base_registry,base_labels=direct.decode(base);current_wire,current_registry,current_labels=direct.decode(current)
   need(h(canon(base_wire))==mig['compatibility_wire_sha256'] and h(canon(base_registry))==mig['fresh_port_identity_registry_sha256'],'E_PIN','sealed original direct source/registry cannot be derived exactly')
  else:
   need(mig.get('schema')=='bind-external-standard-candidate-v1' and 'port_encoding'not in base and 'port_encoding'not in current,'E_SCHEMA','exact prior historical compatibility origin/source; no implicit migration')
   base_wire,current_wire=base,current

  pack=base_wire['packages'][0];defs=partition(pack);previous={'schema':1,'entry':base_wire['entry']['def'],'defs':{f:d for f,(_,d)in defs.items()}}
  need(h(canon(previous))==mig['source_object_sha256'],'E_PIN','sealed original historical graph cannot be derived exactly')
  graph=inverse_for_legacy_flat(current_wire,direct.inverse_wire_migration(mig)if direct_origin else mig,previous)
  if direct_origin:need(all(canon(current_registry[k])==canon(base_registry[k])for k in ('schema','live','retired','next_serial')) and set(current_labels)==set(base_labels) and current['retired_fields']==base['retired_fields'],'E_SCOPE','foreign inverse needs exact original stable PortIDs/ABI aliases; signature or role edits require explicit new foreign mapping')
 except Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False,'standard':'bind-0.1'},1
 ck=preflight(a.source.absolute(),current,parse,canon,need,root,allow_historical=not direct_origin)
 if not ck['ok']:return ck,1
 with tempfile.TemporaryDirectory(prefix='bind-standard-reverse-')as td:
  w=Path(td);gp=w/'legacy-current.json';bp=w/'legacy-base.json';gp.write_bytes(canon(graph));bp.write_bytes(canon(previous));meta=origin['legacy_projection_metadata'];n=w/'derived';n.mkdir();dest=n/out.name
  b=clear(a);b.source=gp;b.output=dest;b.expect_input_sha256=None;b.expect_map_sha256=None;b.identity_map=None
  if 'notes'in meta and a.profile!='c-fixed-width':
   f=w/'legacy-notes.json';f.write_bytes(canon(meta['notes']));b.notes=f
  if 'map'in meta:
   f=w/'legacy-map.json';f.write_bytes(canon(meta['map']));b.identity_map=f;b.expect_map_sha256=h(canon(meta['map']))
  if a.profile=='c-fixed-width':
   b.c_abi=a.source_abi
   # Existing width exporter asks for exact detached file ProgramPin for
   # edited graph. It does not authorize or mutate a workspace.
   f=w/'detached-current-pin.json';f.write_bytes(canon(file_pin(graph)));b.pin=f
  if foreign=='cpp':b.cpp_base_source=bp
  elif foreign=='java':b.java_base_source=bp
  elif a.profile=='c-lp64-local-struct':b.c_struct_base_source=bp
  elif a.profile=='c-lp64-closed-callback':b.c_callback_base_source=bp
  q,rc=call(b)
  if rc or not q.get('ok'):return {**q,'published':False,'standard':'bind-0.1'},rc or 1
  files=artifact_files(q,w,bounded,need);need(dest.resolve()in files,'E_PIN','actual foreign projection output missing')
  # Independently actual-reimport the newly generated foreign source, then
  # normalize to the same exact edited canonical authority for inverse proof.
  again=clear(a);again.from_language=foreign;again.to_language='bind';again.source=dest;again.output=w/'again.json';again.expect_input_sha256=None;again.identity_map=None;again.expect_map_sha256=None;again.notes=None
  for k,v in origin['forward_flags'].items():setattr(again,k,v)
  if foreign=='python'or a.profile in ('c-i64','c-fixed-width'):
   f=Path(str(dest)+'.map.json');need(f.resolve()in files,'E_PIN','actual Python/C projection map required for reimport')
   again.map=f;again.expect_map_sha256=h(canon(parse(files[f.resolve()])))
  else:again.map=None
  if a.profile in ('c-i64','c-fixed-width'):
   # The legacy C adapter deliberately forbids an already-loaded parser
   # instance. Reimport through a fresh actual public CLI process instead.
   argv=[str(Path(__file__).resolve().parent/'bind'),'translate-language','--from','c','--to','bind','--profile',a.profile,'--source',str(again.source),'--output',str(again.output),'--map',str(again.map),'--expect-map-sha256',again.expect_map_sha256,'--entry',graph['entry']]
   if a.profile=='c-fixed-width':argv+=['--c-abi',a.source_abi]
   if again.core is not None:argv+=['--core',str(again.core)]
   if again.core_sha256 is not None:argv+=['--core-sha256',again.core_sha256]
   qproc=subprocess.run(argv,capture_output=True,timeout=180);q2,r2=parse(qproc.stdout),qproc.returncode
  else:q2,r2=call(again)
  if r2 or not q2.get('ok'):return {**q2,'published':False,'standard':'bind-0.1','translation_boundary':'foreign_reimport_failed'},r2 or 1
  ff=artifact_files(q2,w,bounded,need);z=parse(ff[again.output.resolve()]);need(canon(z)==canon(graph),'E_ROUNDTRIP','actual foreign reimport differs from current ordinary graph')
  p0=pack;normalize,_=candidate(z,expected_source_sha256=h(canon(z)),package=p0['id'],version=p0['version'],module_map={f:v[0]for f,v in defs.items()},exports=p0['exports'],entry=z['entry'],source_origin_sha=mig['source_origin_sha256'])
  if direct_origin:direct.restore_with_registry(normalize,current_registry,current_labels,current['retired_fields'],current)
  else:need(canon(normalize)==canon(current),'E_ROUNDTRIP','actual historical compatibility projection did not reimport exact original source')
  publish=[(out,files[dest.resolve()])]
  # Python runtime helper and precise source projection map, not old graph/IR.
  if foreign=='python'or a.profile in ('c-i64','c-fixed-width'):
   for p,v in files.items():
    if p!=dest.resolve() and p.parent==n.resolve()and (p.suffix in ('.py','.h') or p.name==dest.name+'.map.json'):publish.append((out.parent/p.name,v))
  rec={'schema':'bind-standard-foreign-projection-v0.1','standard':'bind-0.1','normative_sha256':NORMATIVE_SHA,'origin_sha256':h(canon(origin)),'canonical_source_sha256':h(canon(current)),'actual_reimport_canonical_byte_identical':True,'canonical_presentation_preserved_from_current_source':direct_origin,'foreign_abi_identity_unchanged':True,'source_encoding':'direct-static-v1'if direct_origin else 'historical_named_compatibility_only','foreign_source_sha256':h(files[dest.resolve()]),'standard_preflight':ck,'authority':'derived_foreign_projection_not_second_program_source'}
  rp=Path(str(out)+'.receipt.json');publish.append((rp,canon(rec)+b'\n'))
  need(len({f.resolve()for f,v in publish})==len(publish)and all(f.parent.is_dir()and not os.path.lexists(f)for f,v in publish),'E_OUTPUT','new projection destinations required (including runtime adapter/map)')
  need(bounded(a.source)==raw and bounded(a.standard_base_source)==base_raw and bounded(a.identity_map)==origin_raw,'E_PIN','standard source/base/origin changed before publication')
  publish_files(publish)
 return {'ok':True,'published':True,'standard':ck['standard'],'status':'derived_foreign_projection_exact_reimport','program':ck['program'],'canonical_roundtrip_exact':True,'source_encoding':'direct-static-v1'if direct_origin else 'historical_named_compatibility_only','business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(f),'sha256':h(v),'bytes':len(v)}for f,v in publish]},0
