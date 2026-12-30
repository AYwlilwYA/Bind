"""Peripheral exact official TS readonly project adapter to one Bind 0.1 source."""
from pathlib import Path
import hashlib,json,os,re,subprocess,sys,tempfile
import direct_translation_candidate as direct
from normalize_translation_candidate import NORMATIVE_SHA
PROFILE='typescript-discriminated-project-v1'
IMPORT_SHA='90daef0303a9577e24fd677feca61a79db2d0af36f2f35e0fa7a7a1f0c5fc787'
EMIT_SHA='c210481765cf70cdcb08114a6b64eee4c66bfd9f4ff57b102384add78c7b992a'
VALUE_SHA='b1fbfb2cb0cc02d03766d8616e2f0b0fb28f9615c926fcf1f20b1ca5da3701f0'
I64_SHA='b9b9b4553e142f6e67d315e1fe726894237157951fe06fdd15cbc1bf560efa86'
PREP_SHA='247c41d8681f65c23c72246008b49793649aca41703749dd9053e67b56813068'
def h(b):return hashlib.sha256(b).hexdigest()
def invoke(a,*,root,bounded,need,canon,parse,preflight,publish_files):
 comp=root/'bind-typescript-discriminated-v110-reduce';vendor=root/'bind-typescript-ast-v27';sdk={'bind_i64.mts':vendor/'bind_i64.mts','bind_value.mts':comp/'bind_value.mts'}
 for p,sha0 in ((comp/'import_sum_ts.cjs',IMPORT_SHA),(comp/'emit_sum_ts.py',EMIT_SHA),(sdk['bind_i64.mts'],I64_SHA),(sdk['bind_value.mts'],VALUE_SHA),(vendor/'prepare_vendor.py',PREP_SHA)):
  need(p.is_file()and h(p.read_bytes())==sha0,'E_ENGINE','exact original official TS adapter dependency differs')
 need('emit_sum_ts' not in sys.modules,'E_ENGINE','fresh isolated official TS project adapter')
 sys.path.insert(0,str(comp));import emit_sum_ts as emit
 d=direct.mod();raw=bounded(a.source);need(not a.source.is_symlink()and (not a.expect_input_sha256 or h(raw)==a.expect_input_sha256),'E_PIN','regular exact supplied source/manifest')
 out=a.output.absolute();need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new exact artifact path')
 need(not any((a.map,a.cpp_namespace,a.cpp_entry_symbol,a.java_namespace,a.java_entry_name,a.java_entry_descriptor,a.java_managed_selection,a.c_callback_namespace,a.c_struct_namespace)),'E_INPUT','unrelated foreign adapter options')
 def snapshot(p):
  b=bounded(p);x=parse(b)
  need(isinstance(x,dict)and set(x)=={'schema','files'}and x['schema']=='bind-ts-discriminated-project-v1'and isinstance(x['files'],dict)and 3<=len(x['files'])<=32 and all(isinstance(n,str)and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,63}\.mts',n)for n in x['files']),'E_INPUT','exact explicit TS source-set manifest')
  rs={}
  for n,sha0 in x['files'].items():
   f=p.parent/n;need(f.is_file()and not f.is_symlink(),'E_INPUT','regular exact source set member');v=bounded(f);need(h(v)==sha0,'E_PIN','exact source member SHA differs');rs[n]=sha0
  return b,rs
 def run_import(p,w,prefix,ver,entry):
  before=snapshot(p);vv=w/'vendor';z=subprocess.run([sys.executable,str(vendor/'prepare_vendor.py'),str(vv)],capture_output=True,timeout=60)
  need(z.returncode==0,'E_ENGINE','exact local official TypeScript archive preparation refused')
  q=w/'wire.json';o=w/'origin.json';cmd=['node',str(comp/'import_sum_ts.cjs'),'--manifest',str(p),'--typescript-dir',str(vv/'package'),'--lib-lock',str(vendor/'typescript-5.9.3.files.json'),'--prefix',prefix,'--version',ver,'--entry',entry,'--output',str(q),'--origin',str(o)]
  z=subprocess.run(cmd,capture_output=True,timeout=120);r=parse(z.stdout);need(isinstance(r,dict)and type(r.get('ok'))is bool,'E_ENGINE','exact official TS adapter response')
  if z.returncode or not r['ok']:raise emit.Refusal(r.get('code','E_AST_IMPORT'),r.get('error','official TS adapter refused')+' '+str(r.get('location','')))
  need(snapshot(p)==before,'E_PIN','exact original TS source-set changed while translating')
  wire=parse(bounded(q));orig=parse(bounded(o));need(r['wire_sha256']==orig['wire_sha256']==h(canon(wire))and orig['source_files_sha256']==before[1]and orig['source_set_sha256']==h(before[0]),'E_PIN','exact official TS candidate source/lock receipt')
  return wire,orig
 try:
  if a.from_language=='typescript':
   need(a.entry and a.target_package and a.target_version and not any((a.standard_base_source,a.identity_map,a.expect_map_sha256)),'E_INPUT','explicit fresh TS source-set, module.entry, package prefix and version')
   inp=snapshot(a.source)
   with tempfile.TemporaryDirectory(prefix='bind-ts-discriminated-source-')as td:
    w=Path(td);wire,origin=run_import(a.source,w,a.target_package,a.target_version,a.entry);source,reg,w2,aliases=direct.initial(wire);need(canon(w2)==canon(wire)and not aliases,'E_ROUNDTRIP','exact actual standard canonical constructor inverse');p=w/'source.json';p.write_bytes(canon(source));ck=preflight(p,source,parse,canon,need,root)
   if not ck['ok']:return ck,1
   origin.update({'normative_sha256':NORMATIVE_SHA,'standard':'bind-0.1','source_abi':'none','canonical_source_sha256':h(canon(source)),'port_registry_sha256':h(canon(reg)),'standard_preflight':ck,'machine_object_abi_claimed':False})
   need(snapshot(a.source)==inp and bounded(a.source)==raw,'E_PIN','exact TS source-set changed')
   side=Path(str(out)+'.origin.json');files=[(out,canon(source)+b'\n'),(side,canon(origin)+b'\n')];publish_files(files)
   return {'ok':True,'published':True,'standard':ck['standard'],'status':ck['status'],'program':ck['program'],'checked_ir_sha256':ck['core']['checked_ir_sha256'],'identity_map_sha256':h(canon(origin)),'business_accepted':False,'workspace_created':False,'artifacts':[{'path':str(p),'sha256':h(v)}for p,v in files]},0
  need(a.from_language=='bind'and a.standard_base_source and a.identity_map and a.expect_map_sha256 and not any((a.entry,a.target_package,a.target_version)),'E_INPUT','current canonical source plus exact prior TS origin and prior canonical source')
  br=bounded(a.standard_base_source);orr=bounded(a.identity_map);base=parse(br);origin=parse(orr);current=parse(raw)
  need(h(canon(origin))==a.expect_map_sha256 and origin.get('schema')=='bind-typescript-discriminated-project-origin-v1' and origin.get('normative_sha256')==NORMATIVE_SHA and origin.get('source_abi')=='none' and origin.get('canonical_source_sha256')==h(canon(base)),'E_PIN','exact original official TypeScript standard-source origin')
  prev,pr,pl=direct.decode(base);wire,reg,labels=direct.decode(current)
  need(h(canon(prev))==origin['wire_sha256']and h(canon(pr))==origin['port_registry_sha256']and canon(pr)==canon(reg)and canon(pl)==canon(labels)and current['retired_fields']==base['retired_fields'],'E_SCOPE','original exact TS stable definition/port registry required')
  ck=preflight(a.source,current,parse,canon,need,root)
  if not ck['ok']:return ck,1
  derived=emit.emit(wire,origin);derived.update({n:p.read_bytes()for n,p in sdk.items()});manifest={'schema':'bind-ts-discriminated-project-v1','files':{n:h(v)for n,v in derived.items()}}
  with tempfile.TemporaryDirectory(prefix='bind-ts-discriminated-reverse-')as td:
   w=Path(td)
   for n,v in derived.items():(w/n).write_bytes(v)
   m=w/'project.json';m.write_bytes(canon(manifest));again,orig=run_import(m,w,origin['package_prefix'],origin['version'],origin['entry'])
  need(canon(again)==canon(wire)and emit.identity(orig)==emit.identity(origin)and orig['sums']==origin['sums'],'E_ROUNDTRIP','actual official TS semantic cross-module reimport differs from current canonical graph')
  direct.restore_with_registry(again,reg,labels,current['retired_fields'],current)
  need(bounded(a.source)==raw and bounded(a.standard_base_source)==br and bounded(a.identity_map)==orr,'E_PIN','exact original projection inputs changed')
  receipt={'schema':'bind-typescript-discriminated-project-reverse-v1','standard':'bind-0.1','source_sha256':h(canon(current)),'typescript_source_files_sha256':manifest['files'],'actual_official_ts_ast_reimport_exact':True,'actual_direct_authority_reimport_exact':True,'business_accepted':False,'workspace_created':False}
  files=[(out/n,v)for n,v in derived.items()]+[(out/'project.json',canon(manifest)+b'\n'),(out/'receipt.json',canon(receipt)+b'\n')]
  try:out.mkdir();publish_files(files)
  except Exception:
   try:out.rmdir()
   except OSError:pass
   raise
  return {'ok':True,'published':True,'standard':ck['standard'],'status':ck['status'],'projection':receipt,'artifacts':[{'path':str(p),'sha256':h(v)}for p,v in files]},0
 except emit.Refusal as e:return {'ok':False,'code':e.code,'error':str(e),'published':False},1
