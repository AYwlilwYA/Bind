"""Reviewed local precompiled C library user workflow. Read actual system
header/ELF metadata, reuse the already linked approved provider; no dlopen.
"""
from pathlib import Path
import hashlib,json,os,re,subprocess,sys,tempfile
COMP='bind-c-header-native-next'
META='bind-c-library-workflow-v87/c_library_metadata.py'
META_SHA='7715c1eb84d255f4282dd2d5eaa62bcc2ea910b2d7f8c4788c6d94cff0a8c1b4'
CLANG='bind-c-structured-switch-project-v81/clang_meta.py'
CLANG_SHA='48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697'
CORE='bind-v37-flow-fix/bind-core-flow-fix'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
KIT='bind-native-v37-flow-fix-next/kit/manifest.json'
KIT_SHA='006d9265e158eac10e25f53b08e40972f52958bc3a86bde40cdca0756d9e9856'
PROVIDER='bind-unified-sum-mixed-host-next/build/provider.o'
PROVIDER_SHA='633d367ba3a639f5db29bb89185b26861a471fb7ee304449a5067c8bac856074'
ARCHIVE='bind-native-shared-public-next/kit/libz.a'
ARCHIVE_SHA='7818da3ec35f602c6f3ea5b0e574a208bb3e492a247e9c2fa994ee539d3c5069'
ABI_HEADER='bind-v38-managed-jvm/component/include/bind_c_abi.h'
ABI_HEADER_SHA='27166496c4e894fa9acd13a2fc02a0b45c3b3d324f48b082b6db2d5e73cb0704'
PINS={'header_bind.py':'ad9bf1cfe7022707899da93d2650e64b6c768f2895eea1857ab03e15362e17c8',
 'examples/zlib.host-policy.json':'9ed3ad727af4bb99628a5a88c7f0e33924f0b197a7938928a9e4aed9cba9320a',
 'generated-final/Bind.Zlib@1.3.1.json':'616e98b38825defeadf4b76fc53ad813f23ebeaa1e0730f9b8904dbe1a6bf5d0',
 'generated-final/binding.json':'0cba61faf69cc43a7449eacf48e8e6f35b22c7d4d2b61d8f84a87e94cf40c47e',
 'generated-final/generated_host.hpp':'86b29813a9afcf865e5e23f5310bf85235e17ef9d1a8f54273a9040c78d9ad89',
 'generated-final/provider.c':'cbf7cf4c83d1e208e3ee7ca96ca23bdac9d181e5a56647e77357b15b3336ece9'}
HDR=Path('/usr/include/zlib.h')
DSO=Path('/usr/lib/x86_64-linux-gnu/libz.so.1.3.1')
SYS_ARCHIVE=Path('/usr/lib/x86_64-linux-gnu/libz.a')
SYSTEM_PINS={str(HDR):'55190843e28bfeb23d0fc1afb7d067f4443462b42ad81515cc80872da71c95bf',
 '/usr/include/zconf.h':'44e543ff4514c7a9a01d648019c2c9a81d1105cbfa3c77f1faf6cd86eafa8abd',
 str(DSO):'6c13931760210e8b391b63a337dfe4071346c4ad6e3827694edb7b6989bb16dd',str(SYS_ARCHIVE):ARCHIVE_SHA,
 '/usr/bin/x86_64-linux-gnu-gcc-14':'a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f',
 '/usr/bin/x86_64-linux-gnu-readelf':'4a387d80a70e6e97ef940a666fab59d5c38e7cf19ff907192fa983cb8505a7de',
 '/usr/bin/x86_64-linux-gnu-nm':'ddb55c0685721bf494aa2d090056b8b32a40614ad4464b305896f527d882c3c1',
 '/usr/lib/x86_64-linux-gnu/libclang-19.so.19':'a376ffcb5b1714685f7deec6ba344cf5e1eadde83c7ccb74bd557d75f9096b6d'}
CC=Path('/usr/bin/x86_64-linux-gnu-gcc-14');READELF=Path('/usr/bin/x86_64-linux-gnu-readelf');NM=Path('/usr/bin/x86_64-linux-gnu-nm')
REVIEWED={'crc32','adler32','crc32_combine'}
def h(b):return hashlib.sha256(b).hexdigest()
def fileh(p):
 z=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):z.update(b)
 return z.hexdigest()
def register(subs):
 p=subs.add_parser('c-library',help='inspect the exact reviewed local C library and prepare its existing typed capability package (no grants)')
 a=p.add_subparsers(dest='c_library_action',required=True)
 i=a.add_parser('inspect',help='actual trusted C header/ABI/static and DSO symbol metadata; no execution')
 i.add_argument('--library',choices=('zlib',),required=True)
 i.add_argument('--symbol',action='append',default=[],help='optional exact declared C symbol; unreviewed metadata only')
 g=a.add_parser('prepare',help='prepare the full already-reviewed package and exact existing core; no recompile or grants')
 g.add_argument('--library',choices=('zlib',),required=True)
 g.add_argument('--output',type=Path,required=True)
def invoke(a,*,root,read_json,canon,publish_files,need):
 base=root/COMP;gen_old=base/'generated-final';core=root/CORE
 def verify():
  need(all((base/n).is_file()and fileh(base/n)==s for n,s in PINS.items()),'E_ENGINE','exact existing reviewed C header/provider evidence differs')
  need(all((root/n).is_file()and fileh(root/n)==s for n,s in {META:META_SHA,CLANG:CLANG_SHA,CORE:CORE_SHA,KIT:KIT_SHA,PROVIDER:PROVIDER_SHA,ARCHIVE:ARCHIVE_SHA,ABI_HEADER:ABI_HEADER_SHA}.items()),'E_ENGINE','exact installed AST/static core/link components differ')
  need(all(Path(n).is_file()and fileh(n)==s for n,s in SYSTEM_PINS.items()),'E_PIN','exact reviewed local header/archive/DSO/compiler changed; no replacement or loader fallback')
 def process(cmd,w,source=None):
  try:z=subprocess.run(list(map(str,cmd)),input=source,capture_output=True,cwd=w,timeout=120,env={'PATH':os.defpath,'LANG':'C','LC_ALL':'C','HOME':str(w),'PYTHONDONTWRITEBYTECODE':'1'})
  except subprocess.TimeoutExpired:need(False,'E_TIMEOUT','actual C metadata/tool deadline')
  need(len(z.stdout)<=8*1024*1024 and len(z.stderr)<=4*1024*1024,'E_RESOURCE','bounded actual C metadata/tool output')
  need(z.returncode==0,'E_ENGINE','actual C metadata/tool refused: '+(z.stderr or z.stdout).decode('utf8','replace')[:2000])
  return {'stdout':z.stdout.decode('utf8','replace'),'stderr':z.stderr.decode('utf8','replace'),'exit_code':z.returncode}
 verify();old=read_json(gen_old/'binding.json');policy=read_json(base/'examples/zlib.host-policy.json');kit=read_json(root/KIT)
 need(kit['core']==CORE and kit['core_sha256']==CORE_SHA and kit['archive']==ARCHIVE and kit['files'][ARCHIVE]==ARCHIVE_SHA and kit['files'][PROVIDER]==PROVIDER_SHA,'E_PIN','existing actual static core/provider/archive link receipt differs')
 need(old['header']==policy['header'] and old['archive']==policy['archive'] and old['runtime_grants_default']==[] and {x['symbol']for x in old['operations']}==REVIEWED and old['target']=='linux-x86_64-sysv','E_PIN','exact reviewed ABI policy differs')
 need(all(Path(n).is_file()and fileh(n)==v for n,v in old['header_dependency_sha256'].items()),'E_PIN','exact original compiler header dependencies changed')
 with tempfile.TemporaryDirectory(prefix='bind-c-library-')as td:
  w=Path(td);ar=process([sys.executable,root/META,root/CLANG,w],w);ast=json.loads(ar['stdout']);need(ast['ok'] and ast['clang_metadata_sha256']==CLANG_SHA and ast['actual_libclang_sha256']==SYSTEM_PINS['/usr/lib/x86_64-linux-gnu/libclang-19.so.19'],'E_ENGINE','actual official C semantic metadata differs')
  need(all(Path(n).is_file()and fileh(n)==v['sha256']for n,v in ast['include_lock'].items()),'E_PIN','actual AST include closure changed')
  dec=ast['declarations'];selected=REVIEWED if a.c_library_action=='prepare'or not a.symbol else set(a.symbol)
  need(len(selected)<=64 and selected<=set(dec)and (a.c_library_action=='prepare'or len(a.symbol)==len(set(a.symbol))),'E_SCOPE','exact unique C symbols actually declared in reviewed header')
  # Official compiler's true machine ABI macros and original generated
  # wrapper's static type/size/signedness assertions, not its declarations
  # used as evidence alone. No machine-code library recompilation.
  mac=process([CC,'-std=c11','-dM','-E','-x','c','-'],w,source=b'#include "/usr/include/zlib.h"\n')['stdout']
  macros=dict(re.findall(r'^#define\s+(\w+)\s+(\S+)$',mac,re.M))
  mm={'__CHAR_BIT__':'8','__SIZEOF_POINTER__':'8','__SIZEOF_LONG__':'8','__SIZEOF_INT__':'4','__BYTE_ORDER__':'__ORDER_LITTLE_ENDIAN__'}
  need(all(macros.get(k)==v for k,v in mm.items())and '__CHAR_UNSIGNED__'not in macros and '__x86_64__'in macros,'E_PIN','actual target C ABI not reviewed LP64 signed-char Linux')
  syntax=process([CC,'-std=c11','-fsyntax-only','-I'+str((root/ABI_HEADER).parent),gen_old/'provider.c'],w)
  by={x['symbol']:x for x in old['operations']}
  for n,o in by.items():
   d=dec[n];p=o['physical_declaration'];need(d['symbol']==n and d['calling_convention']==1 and not d['variadic']and d['result'].get('reviewable_carrier')==p['return_abi']and [v.get('reviewable_carrier')for v in d['params']]==[v['abi']for v in p['params']],'E_PIN','actual libclang signature/width/pointee/C convention differs from approved typed ABI '+n)
  # ELF metadata is read-only. The DSO is NEVER opened with dlopen, linked
  # into the prepared core, or selected by graph-controlled symbol address.
  eh=process([READELF,'-h','-W',DSO],w)['stdout'];ed=process([READELF,'-d','-W',DSO],w)['stdout'];ds=process([READELF,'--dyn-syms','-W',DSO],w)['stdout']
  need('ELF64'in eh and 'little endian'in eh and 'DYN (Shared object file)'in eh and 'Advanced Micro Devices X86-64'in eh and '(SONAME)'in ed and '[libz.so.1]'in ed,'E_PIN','actual reviewed local DSO ELF/SVR4 SONAME differs')
  sym={}
  for l in ds.splitlines():
   m=re.fullmatch(r'\s*\d+:\s+([0-9a-fA-F]+)\s+(\d+)\s+(FUNC|IFUNC)\s+(GLOBAL|WEAK)\s+(DEFAULT|PROTECTED)\s+(\S+)\s+(\S+)(?:\s+\(\d+\))?\s*',l)
   if m and m[6]!='UND':
    n=m[7].split('@',1)[0];sym.setdefault(n,[]).append({'symbol':m[7],'kind':m[3],'binding':m[4],'visibility':m[5],'size_bytes':int(m[2]),'defined_section':m[6]})
  need(REVIEWED<=set(sym),'E_PIN','actual DSO lacks defined reviewed function symbols')
  an=process([NM,'-A','-g','--defined-only',root/ARCHIVE],w)['stdout'];members={}
  for line in an.splitlines():
   m=re.fullmatch(r'.+:([^:]+):[0-9a-fA-F]+\s+([TW])\s+(\S+)',line)
   if m and m[3]in REVIEWED:members.setdefault(m[3],[]).append(m[1])
  need(set(members)==REVIEWED and all(len(v)==1 for v in members.values()),'E_PIN','actual precompiled archive reviewed function member identity differs')
  pn=process([NM,'-g','--undefined-only',root/PROVIDER],w)['stdout'];cn=process([NM,'-g','--defined-only',core],w)['stdout'];cd=process([READELF,'-d','-W',core],w)['stdout']
  need(all(re.search(r'\bU\s+'+n+r'\s*$',pn,re.M)and re.search(r'\bT\s+'+n+r'\s*$',cn,re.M)for n in REVIEWED)and re.search(r'\bD\s+bind_generated_c_v1\s*$',cn,re.M)and not re.search(r'NEEDED.*libz\.so',cd),'E_PIN','actual pre-existing static provider/core symbol linkage differs')
  rows=[]
  for n in sorted(selected):
   o=by.get(n);rows.append({'actual_declaration':dec[n],'actual_dso_symbols':sym.get(n,[]),'reviewed_static_binding':o,'execution_scope':'existing_reviewed_static_archive_call_requires_explicit_grant'if o else 'metadata_only_no_ownership_effect_or_provider_approval','actual_archive_members':members.get(n,[])})
  inspection={'schema':'bind-c-library-inspection-v1','library':'zlib','version':'1.3.1','target':'linux-x86_64-sysv-lp64-signed-char','actual_compiler_abi':mm,'actual_libclang_sha256':ast['actual_libclang_sha256'],'actual_libclang_version':ast['actual_libclang_version'],'actual_header_include_lock':ast['include_lock'],'actual_header_diagnostics':ast['diagnostics'],'actual_header_declaration_count':len(dec),'actual_header_symbols':sorted(dec),'actual_dso_exported_header_symbols':sorted(set(dec)&set(sym)),'actual_reviewed_symbol_rows':rows,'actual_compiler_wrapper_static_assertions':syntax,'actual_static_core_link':{'core_sha256':CORE_SHA,'kit_sha256':KIT_SHA,'provider_sha256':PROVIDER_SHA,'archive_sha256':ARCHIVE_SHA,'actual_archive_member_names':members,'actual_provider_undefined_symbols':pn,'actual_core_dynamic_section':cd,'actual_core_reviewed_symbols':[l for l in cn.splitlines()if l.split()and l.split()[-1]in REVIEWED|{'bind_generated_c_v1'}]},'actual_dso_metadata':{'path':str(DSO),'sha256':SYSTEM_PINS[str(DSO)],'elf_header':eh,'dynamic_section':ed,'soname':'libz.so.1','execution':'metadata_only_never_loaded_or_executed'},'default_grants':[],'permission_granted':False,'foreign_execution':False}
  if a.c_library_action=='inspect':
   verify();need(all(fileh(n)==v['sha256']for n,v in ast['include_lock'].items()),'E_PIN','header dependency changed before metadata return')
   return {'ok':True,'status':'reviewed_library_metadata_only','inspection':inspection},0
  need(a.c_library_action=='prepare','E_INPUT','exact C library action')
  out=a.output.absolute();need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new exact local C library binding directory required')
  # Regenerate the exact previously reviewed interface from current real
  # header/archive using historic generator. No library or provider machine
  # code is rebuilt, no new binding policy/version or dynamic loading.
  g=w/'generated';receipt=process([sys.executable,base/'header_bind.py','--policy',base/'examples/zlib.host-policy.json','--output',g],w)
  rr=json.loads(receipt['stdout']);need(rr['ok'] and rr['binding_sha256']==PINS['generated-final/binding.json'],'E_PIN','actual existing header generator no longer reproduces approved binding')
  names={'Bind.Zlib@1.3.1.json','binding.json','generated_host.hpp','provider.c'}
  need({p.name for p in g.iterdir()}==names and all(fileh(g/n)==PINS['generated-final/'+n]and (g/n).read_bytes()==(gen_old/n).read_bytes()for n in names),'E_PIN','actual generated typed package/adapter differs from reviewed exact version')
  pkg=read_json(g/'Bind.Zlib@1.3.1.json');lock={'schema':'bind-library-lock-v1','packages':[{'id':pkg['id'],'version':pkg['version'],'sha256':h(canon(pkg))}]}
  need(pkg['id']=='Bind.Zlib'and pkg['version']=='1.3.1'and set(pkg['exports'])==REVIEWED and not any(x.get('resources')for x in by.values()),'E_PIN','exact no-owning-resource reviewed library package')
  (g/'inspection.json').write_bytes(canon(inspection)+b'\n');(g/'library.lock.json').write_bytes(canon(lock)+b'\n')
  (g/'binding-core').write_bytes(core.read_bytes());need(fileh(g/'binding-core')==CORE_SHA,'E_PIN','existing pre-linked core copy changed')
  files={q.name:{'sha256':fileh(q),'bytes':q.stat().st_size}for q in g.iterdir()}
  result={'schema':'bind-c-library-preparation-v1','status':'prepared_exact_existing_static_binding_no_grants','library':'zlib','coordinate':{'id':pkg['id'],'version':pkg['version']},'ordinary_package_sha256':h(canon(pkg)),'ordinary_library_lock':lock,'core_basename':'binding-core','core_sha256':CORE_SHA,'provider_sha256':PROVIDER_SHA,'archive_sha256':ARCHIVE_SHA,'actual_original_generator':rr,'actual_compiler_wrapper_static_assertions':syntax,'operations':old['operations'],'required_grants_by_operation':{o['operation']:o['grant']for o in old['operations']},'default_grants':[],'permission_granted':False,'foreign_method_execution':False,'business_accepted':False,'static_archive_execution_scope':'existing actual precompiled libz.a linked in pinned original core; DSO metadata only, no dynamic loader or arbitrary pointer/resource approval','language_scope':'ordinary typed package with existing interpreted capability ABI; no new standard host/native admission','file_sha256':files}
  (g/'prepare.json').write_bytes(canon(result)+b'\n');verify()
  need(all(fileh(n)==v['sha256']for n,v in ast['include_lock'].items())and all(fileh(n)==v for n,v in old['header_dependency_sha256'].items()),'E_PIN','actual exact headers changed during preparation')
  out.mkdir()
  try:publish_files([(out/q.name,q.read_bytes(),0o755)if q.name=='binding-core'else(out/q.name,q.read_bytes())for q in sorted(g.iterdir())])
  except BaseException:
   try:out.rmdir()
   except OSError:pass
   raise
  need(all(fileh(out/n)==v['sha256']for n,v in files.items()),'E_OUTPUT','published reviewed C library member differs')
 return {'ok':True,'status':result['status'],'directory':str(out),'package':str(out/'Bind.Zlib@1.3.1.json'),'coordinate':result['coordinate'],'package_sha256':result['ordinary_package_sha256'],'core':str(out/'binding-core'),'core_sha256':CORE_SHA,'library_lock':str(out/'library.lock.json'),'binding':str(out/'binding.json'),'manifest':str(out/'prepare.json'),'manifest_sha256':fileh(out/'prepare.json'),'operations':old['operations'],'default_grants':[],'permission_granted':False,'business_accepted':False,'dso_execution':False,'next':'Use exact ordinary package-lock/check with this core; run with the explicit required --allow-host operation grants.'},0
