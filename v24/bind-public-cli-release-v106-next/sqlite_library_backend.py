"""Existing reviewed sealed SQLite provider, user-facing metadata and exact
typed package preparation. No arbitrary SQLite symbol/path execution.
"""
from pathlib import Path
import hashlib,json,os,re,subprocess,sys,tempfile
META='bind-c-library-catalog-v88/sqlite_metadata.py'
META_SHA='c6cd1f22720915e0de4db16494b681844f600cbefb4be63069f769ed69ab29ce'
CLANG='bind-c-structured-switch-project-v81/clang_meta.py'
CLANG_SHA='48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697'
PROVIDER='bind-v42-db-snapshot'
PINS={'src/sqlite_provider.c':'d833c521a403bc93f8c390f838d8fe97a704493c261e7b6dddcfe5685509cc64',
 'include/sqlite3_opaque_api_cut.h':'9944ebb946df81b8f0aa59aa2839714cb9c315c1955b62df38715cd38f5f0853',
 'include/sqlite_cli_host.hpp':'1853c9e0d78a96f452f7c63db78624a77506621b4d3a9597911dc3ac7249a6fd',
 'include/bind_c_abi.h':'27166496c4e894fa9acd13a2fc02a0b45c3b3d324f48b082b6db2d5e73cb0704',
 'src/sqlite_snapshot_manifest.c':'4bee8242995ba5f22487ebe712ba65be7584fc4570f2b710712cb7489b1c3c81',
 'src/core_main.cpp':'2cfcd89ee55811826926ed9e77a98f01f49f989aafbbb213f4d764014cb8e3a4'}
DSO=Path('/usr/lib/x86_64-linux-gnu/libsqlite3.so.0.8.6')
DSO_SHA='317d80bf5d592f98a71e14d2330591d6a339f631f37c5977835af748a1f26715'
SOURCE_ID='2024-08-13 09:16:08 c9c2ab54ba1f5f46360f1b4f35d849cd3f080e6fc2b6c60e91b16c63f69aalt1'
SYS_PINS={str(DSO):DSO_SHA,'/usr/bin/x86_64-linux-gnu-readelf':'4a387d80a70e6e97ef940a666fab59d5c38e7cf19ff907192fa983cb8505a7de','/usr/bin/x86_64-linux-gnu-nm':'ddb55c0685721bf494aa2d090056b8b32a40614ad4464b305896f527d882c3c1','/usr/lib/x86_64-linux-gnu/libclang-19.so.19':'a376ffcb5b1714685f7deec6ba344cf5e1eadde83c7ccb74bd557d75f9096b6d'}
READELF=Path('/usr/bin/x86_64-linux-gnu-readelf');NM=Path('/usr/bin/x86_64-linux-gnu-nm')
def h(b):return hashlib.sha256(b).hexdigest()
def fileh(p):
 z=hashlib.sha256()
 with Path(p).open('rb')as f:
  for v in iter(lambda:f.read(1024*1024),b''):z.update(v)
 return z.hexdigest()
def invoke(a,entry,catalog_sha,*,root,read_json,canon,publish_files,need):
 pdir=root/PROVIDER;pkgpath=root/entry['package_path'];core=root/entry['core_path'];snapshot=a.library=='sqlite-snapshot'
 def verify():
  need(all((pdir/n).is_file()and fileh(pdir/n)==s for n,s in PINS.items()),'E_ENGINE','exact existing reviewed SQLite provider source/API cut differs')
  need(all((root/n).is_file()and fileh(root/n)==s for n,s in {META:META_SHA,CLANG:CLANG_SHA,entry['package_path']:entry['package_raw_sha256'],entry['core_path']:entry['core_sha256']}.items()),'E_ENGINE','exact installed reviewed SQLite typed package/core/AST differs')
  need(all(Path(n).is_file()and fileh(n)==s for n,s in SYS_PINS.items()),'E_PIN','exact local SQLite DSO and ELF metadata tools changed; no replacement')
 def process(cmd,w):
  try:z=subprocess.run(list(map(str,cmd)),capture_output=True,cwd=w,timeout=120,env={'PATH':os.defpath,'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','HOME':str(w),'PYTHONDONTWRITEBYTECODE':'1'})
  except subprocess.TimeoutExpired:need(False,'E_TIMEOUT','actual SQLite C metadata tool deadline')
  need(len(z.stdout)<=8*1024*1024 and len(z.stderr)<=4*1024*1024,'E_RESOURCE','bounded actual C metadata output')
  need(z.returncode==0,'E_ENGINE','actual C metadata refused: '+(z.stderr or z.stdout).decode('utf8','replace')[:2000])
  return {'stdout':z.stdout.decode('utf8','replace'),'stderr':z.stderr.decode('utf8','replace'),'exit_code':z.returncode}
 verify();pkg=read_json(pkgpath);native=pkg['modules']['db']['imports'];defs=pkg['modules']['db']['defs']
 need(pkg['id']+'@'+pkg['version']==entry['package'] and pkg['exports']==entry['exports'] and set(v['operation']for v in native.values())==set(entry['native_operations']) and all(v['package']==entry['native_package'] and v['version']=='1' and v['abi']=='bind-c-v1' for v in native.values()),'E_PIN','exact reviewed ordinary typed SQLite API differs')
 open_op='open_snapshot'if snapshot else 'open_memory';need(native['native.'+open_op]['returns']=={'resource':entry['resource']} and all(v['params'].get('db')=={'resource':entry['resource']} for v in native.values()if v['operation']!=open_op),'E_PIN','reviewed opaque resource role/borrow receiver mismatch')
 typed=[{'name':n,'definition_id':entry['package']+'::'+n,'parameters':defs[n]['params'],'returns':defs[n]['returns']}for n in pkg['exports']]
 with tempfile.TemporaryDirectory(prefix='bind-sqlite-library-')as td:
  w=Path(td);tx=process([sys.executable,root/META,root/CLANG,pdir/'src/sqlite_provider.c',pdir/'include'],w);ast=json.loads(tx['stdout'])
  need(ast['ok'] and ast['source_sha256']==PINS['src/sqlite_provider.c']and ast['opaque_api_cut_sha256']==PINS['include/sqlite3_opaque_api_cut.h']and ast['actual_libclang_sha256']==SYS_PINS['/usr/lib/x86_64-linux-gnu/libclang-19.so.19'],'E_PIN','actual existing opaque-provider AST differs')
  need(all(Path(n).is_file()and fileh(n)==v['sha256']for n,v in ast['include_lock'].items()),'E_PIN','actual provider AST dependency closure changed')
  api=ast['provider_api_groups'];fields={**api['Api'],**(api['SnapshotApi']if snapshot else {})}
  allfields={**api['Api'],**api['SnapshotApi']}
  eh=process([READELF,'-h','-W',DSO],w)['stdout'];ed=process([READELF,'-d','-W',DSO],w)['stdout'];ds=process([READELF,'--dyn-syms','-W',DSO],w)['stdout']
  need('ELF64'in eh and 'little endian'in eh and 'DYN (Shared object file)'in eh and 'Advanced Micro Devices X86-64'in eh and '(SONAME)'in ed and '[libsqlite3.so.0]'in ed,'E_PIN','exact reviewed SQLite DSO ELF identity differs')
  syms={}
  for l in ds.splitlines():
   m=re.fullmatch(r'\s*\d+:\s+([0-9a-fA-F]+)\s+(\d+)\s+(FUNC|IFUNC)\s+(GLOBAL|WEAK)\s+(DEFAULT|PROTECTED)\s+(\S+)\s+(\S+)(?:\s+\(\d+\))?\s*',l)
   if m and m[6]!='UND':
    n=m[7].split('@',1)[0];syms.setdefault(n,[]).append({'symbol':m[7],'kind':m[3],'binding':m[4],'visibility':m[5],'size_bytes':int(m[2]),'defined_section':m[6]})
  need(set(allfields)<=set(syms),'E_PIN','reviewed provider fixed SQLite pointers absent from actual pinned DSO')
  selected=set(fields)if a.c_library_action=='prepare'or not a.symbol else set(a.symbol)
  need(len(selected)<=64 and selected<=set(syms)and(a.c_library_action=='prepare'or not a.symbol or len(selected)==len(a.symbol)),'E_SCOPE','exact unique actual defined SQLite DSO symbol required for metadata only')
  rows=[{'symbol':n,'actual_defined_dso_symbols':syms[n],'actual_reviewed_provider_declaration':allfields.get(n),'scope':'internal_fixed_provider_api_not_raw_bind_callable'if n in fields else'export_metadata_only_no_reviewed_call_in_this_scope'}for n in sorted(selected)]
  cn=process([NM,'-g','--defined-only',core],w)['stdout'];cd=process([READELF,'-d','-W',core],w)['stdout'];required={entry['manifest_symbol'],'bind_db_prepare_verified','bind_db_image_verified','bind_db_open_total','bind_db_release_total'}
  if snapshot:required|={'bind_db_snapshot_configure','bind_db_publish_snapshot'}
  need(all(re.search(r'\b[TD]\s+'+n+r'\s*$',cn,re.M)for n in required)and not re.search(r'NEEDED.*libsqlite3\.so',cd),'E_PIN','exact installed reviewed SQLite core symbols/loader separation differ')
  provider={'fixed_dso_path':str(DSO),'sha256':DSO_SHA,'pinned_version':'3.46.1','pinned_source_id':SOURCE_ID,'existing_verified_loader_contract':'private memfd immutable seals, exact hash before dlopen, every symbol inode verified, version/sourceID/threadsafe checked; graph never selects bytes, symbol or path','actual_dso_export_count':len(syms),'actual_dso_soname':'libsqlite3.so.0','actual_core_symbols':[l for l in cn.splitlines()if l.split()and l.split()[-1]in required],'actual_core_dynamic_section':cd,'actual_core_sha256':entry['core_sha256'],'metadata_execution':'none; runtime provider performs existing sealed library verification only after explicit grant'}
  modes={'memory_only':not snapshot,'opaque_role':entry['resource'],'open':'private owned connection, no raw pointer exposed','execute':'bounded typed parameters, actual SQLite statement transaction/rollback, recoverable sqlite_code vs wrapper_error','query':'bounded complete typed rows/columns; no partial result or Float narrowing','close':'explicit release and VM cleanup; never implicit publication','resource_limits':{'sql_bytes':8192,'parameter_frame_bytes':16384,'result_bytes':65536,'bound_params':32,'rows':32,'columns':32,'max_live_handles':16},'external_effect':64,'foreign_execution_mode':'synchronous interpreted, no scheduler/native/atomic/unknown code'}
  if snapshot:modes.update({'publish':'explicit authorized exclusive new standalone SQLite snapshot, same old provider; close never publishes','endpoint_policy':entry['endpoint_policy'],'snapshot_cap_bytes':1048576,'snapshot_page_bytes':4096})
  else:modes['endpoint_policy']=entry['endpoint_policy']
  meta={'schema':'bind-c-library-sqlite-inspection-v1','library':a.library,'reviewed_catalog_sha256':catalog_sha,'coordinate':entry['package'],'source_basis':entry['source_basis'],'official_local_header_present':Path('/usr/include/sqlite3.h').is_file(),'provider_ast_source_sha256':ast['source_sha256'],'opaque_api_cut_sha256':ast['opaque_api_cut_sha256'],'actual_libclang_version':ast['actual_libclang_version'],'actual_libclang_sha256':ast['actual_libclang_sha256'],'actual_ast_diagnostics':ast['diagnostics'],'actual_ast_include_lock':ast['include_lock'],'provider_pointer_count':len(fields),'raw_symbol_rows':rows,'typed_public_api':typed,'exact_native_imports':native,'resource_lifecycle':modes,'actual_sealed_provider':provider,'grant_scope':entry['grant_scope'],'required_explicit_profile':entry['grant'],'default_grants':[],'permission_granted':False,'foreign_execution':False}
  verify()
  if a.c_library_action=='inspect':return {'ok':True,'status':'reviewed_library_metadata_only','inspection':meta},0
  out=a.output.absolute();need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new exact reviewed library package directory required')
  package_name=entry['package']+'.json';lock={'schema':'bind-library-lock-v1','packages':[{'id':pkg['id'],'version':pkg['version'],'sha256':h(canon(pkg))}]}
  payload={package_name:pkgpath.read_bytes(),'binding-core':core.read_bytes(),'inspection.json':canon(meta)+b'\n','library.lock.json':canon(lock)+b'\n'}
  result={'schema':'bind-c-library-sqlite-preparation-v1','status':'prepared_exact_reviewed_sealed_binding_no_grants','coordinate':{'id':pkg['id'],'version':pkg['version']},'ordinary_package_sha256':h(canon(pkg)),'ordinary_library_lock':lock,'core_sha256':entry['core_sha256'],'catalog_sha256':catalog_sha,'typed_public_api':typed,'exact_native_imports':native,'lifecycle':modes,'provider':provider,'required_explicit_profile':entry['grant'],'default_grants':[],'permission_granted':False,'foreign_method_execution':False,'business_accepted':False,'file_sha256':{k:{'sha256':h(v),'bytes':len(v)}for k,v in payload.items()},'scope':'existing typed SQLite provider only; no raw arbitrary C function, graph-controlled DSO/path or pure-standard host/native admission'}
  payload['prepare.json']=canon(result)+b'\n';need(h(payload['binding-core'])==entry['core_sha256']and h(payload[package_name])==entry['package_raw_sha256'],'E_PIN','existing exact package/core copy differs')
  verify();need(all(fileh(n)==v['sha256']for n,v in ast['include_lock'].items()),'E_STALE','actual provider declaration dependencies changed')
  out.mkdir()
  try:publish_files([(out/n,b,0o755)if n=='binding-core'else(out/n,b)for n,b in sorted(payload.items())])
  except BaseException:
   try:out.rmdir()
   except OSError:pass
   raise
  need(all(fileh(out/n)==h(b)for n,b in payload.items()),'E_OUTPUT','published exact reviewed SQLite library member differs')
 return {'ok':True,'status':result['status'],'directory':str(out),'package':str(out/package_name),'coordinate':result['coordinate'],'package_sha256':result['ordinary_package_sha256'],'core':str(out/'binding-core'),'core_sha256':entry['core_sha256'],'library_lock':str(out/'library.lock.json'),'inspection':str(out/'inspection.json'),'manifest':str(out/'prepare.json'),'manifest_sha256':fileh(out/'prepare.json'),'typed_public_api':typed,'resource_lifecycle':modes,'required_explicit_profile':entry['grant'],'default_grants':[],'permission_granted':False,'business_accepted':False,'dso_execution_during_prepare':False,'next':'Use exact ordinary package and package-lock/check; explicit existing SQLite host profile and, for snapshot, authorized immutable/new endpoints required.'},0
