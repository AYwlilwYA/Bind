"""User-facing discovery/preparation of the already reviewed exact V38 JDK
managed library adapter. No new language/runtime semantics or grant.
"""
import copy,hashlib,json,os,re,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
COMP='bind-v38-managed-jvm'
PINS={
 'component/generate.py':'144dffe8ea31eb8670bb30aaa30d0bca2a7c0f40e3fcf9b7748f2a5afa1a7c24',
 'component/reviewed_catalog.json':'e353ea9cbda704a7f1399c5e6d0bc72cc96f97788456d9d64d5e3503ad937a0d',
 'component/reviewed_catalog.sha256':'aea3f839a2fcbb45756c3661e85603e051ace7b2df14f73e7ae43b3f9bcb5717',
 'component/core_main.o':'978c71da422734116a0d489eb2e4cf8903eb4717dbc8bfb4c9b6a656fae30d0f',
 'component/prior_buffer.o':'33a0aa2154e4732e978b000b5765440564162912b040b790bc25f8bd39b33c1a',
 'component/src/provider.c':'267b5bcdffed26a24287b1c62095b47a32930f88cc015494ff8e5ca5ba8febcf',
 'component/include/bind_c_abi.h':'27166496c4e894fa9acd13a2fc02a0b45c3b3d324f48b082b6db2d5e73cb0704',
 'component/include/jvm_buffer_cli_host.hpp':'e6076cb42283dda845cedf9509ff0386c04ddacc757c8d7c2c8ff899969dea8a',
 'component/include/jvm_managed_cli_host.hpp':'9a47da8ebe1ee5182d40124be08ccea70d873e7aea0d880850c20092f2bccf04',
 'policies/all.json':'237354ab6f4f305ca1a52b48068dda1444d73277b4eaf76f741de2f99dc6cdab',
 'policies/compact.json':'8f50c4c800c95184053f25acea2fce4ba7d7ad73f9fe184fb608a3e381b3defe'}
KIT='bind-native-v33-typed-exits-next/kit/manifest.json'
KIT_SHA='961e2d053769a20dc05c4ca6871a9c48ce473eef4f763d0d0f451efd73ae631f'
CAT=PINS['component/reviewed_catalog.json']
JDK=Path('/usr/lib/jvm/java-21-openjdk-amd64')
JDK_PINS={'bin/java':'4b384afb65f3d79edb5b8d0a089e7d50073c954e7a0b2775fc4c47ca50355d70','lib/modules':'04c6a3549da9ce4b86d5c84c786709531dec5cb1f28389b719ec64bd75e023ac','release':'7c62f38a96da5ad023e5884844cf1b64b05d01b346065ae234d3b330995a7a11'}
CC_PINS={'/usr/bin/x86_64-linux-gnu-gcc-14':'a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f','/usr/libexec/gcc/x86_64-linux-gnu/14/cc1':'02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291'}
PREVIOUS={'all':'427ce0eadf711c91e86c70b7f31b8aba6453d905223c5b86494bb73b5a8501ac','compact':'2016d6655ce89e974abef2a6514c516d0c258cc156790ff0edf1123e774890a6'}
def h(b):return hashlib.sha256(b).hexdigest()
def fileh(p):
 z=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):z.update(b)
 return z.hexdigest()
def cls_id(s):return isinstance(s,str)and len(s)<=160 and re.fullmatch(r'[A-Za-z_$][A-Za-z0-9_$]*(?:\.[A-Za-z_$][A-Za-z0-9_$]*)+',s)
def register(subs):
 p=subs.add_parser('java-library',help='inspect exact Java signatures and prepare an already reviewed JDK capability package (no grants)')
 a=p.add_subparsers(dest='java_library_action',required=True)
 i=a.add_parser('inspect',help='actual javap read-only metadata, no code execution or approval')
 i.add_argument('--class',dest='java_class',required=True)
 i.add_argument('--jar',type=Path,help='explicit exact local JAR for metadata only')
 i.add_argument('--jar-sha256',help='required exact local JAR digest, metadata only')
 g=a.add_parser('prepare',help='prepare/link exact reviewed managed JDK method subset; no host grants')
 g.add_argument('--method',action='append',required=True,help='repeat Class#method:descriptor, exact reviewed instance overload')
 g.add_argument('--output',type=Path,required=True)
def invoke(args,*,root,read_json,canon,publish_files,need):
 base=root/COMP
 def verify_comp(selection=False):
  keys=PINS if selection else {k:v for k,v in PINS.items()if 'catalog' in k}
  need(all((base/k).is_file()and fileh(base/k)==v for k,v in keys.items()),'E_ENGINE','exact installed reviewed V38 library binding component differs')
  need((base/'component/reviewed_catalog.sha256').read_text().strip()==CAT,'E_PIN','reviewed catalog content pin differs')
 def verify_jdk():
  need(all((JDK/k).is_file()and fileh(JDK/k)==v for k,v in JDK_PINS.items()),'E_ENGINE','exact reviewed local JDK21 unavailable; no fallback installation')
 def process(cmd,w,timeout=120):
  try:z=subprocess.run(list(map(str,cmd)),capture_output=True,cwd=w,timeout=timeout,env={'PATH':os.defpath,'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','HOME':str(w),'PYTHONDONTWRITEBYTECODE':'1'})
  except subprocess.TimeoutExpired:need(False,'E_TIMEOUT','actual metadata/build tool deadline')
  need(len(z.stdout)<=4*1024*1024 and len(z.stderr)<=4*1024*1024,'E_RESOURCE','actual metadata/build response bound')
  need(z.returncode==0,'E_ENGINE','actual metadata/build tool refused: '+z.stderr.decode('utf8','replace')[:4000])
  return {'stdout':z.stdout.decode('utf8','replace'),'stderr':z.stderr.decode('utf8','replace'),'exit_code':z.returncode}
 verify_comp(args.java_library_action=='prepare');verify_jdk();catalog=read_json(base/'component/reviewed_catalog.json')
 javap=[JDK/'bin/java','-m','jdk.jdeps/com.sun.tools.javap.Main']
 if args.java_library_action=='inspect':
  name=args.java_class;need(cls_id(name),'E_INPUT','bounded exact Java binary class name required')
  need((args.jar is None)==(args.jar_sha256 is None),'E_INPUT','local JAR metadata requires exact SHA and path together')
  jar_pin=None
  with tempfile.TemporaryDirectory(prefix='bind-java-library-inspect-')as td:
   w=Path(td)
   if args.jar:
    j=args.jar;need(j.is_file()and not j.is_symlink()and j.stat().st_size<=32*1024*1024 and re.fullmatch('[0-9a-f]{64}',args.jar_sha256) and fileh(j)==args.jar_sha256,'E_PIN','exact bounded regular local JAR')
    target=name.replace('.','/')+'.class'
    try:
     with zipfile.ZipFile(j)as z:
      matches=[x for x in z.infolist()if x.filename==target]
      # Do not choose among version-specific classes, duplicate entries,
      # or run a class loader. Read only one exact bounded base classfile.
      need(len(matches)==1 and not any(x.filename.startswith('META-INF/versions/')and x.filename.endswith('/'+target)for x in z.infolist()),'E_SCOPE','exact unique non-multi-release JAR classfile required')
      info=matches[0];need(not info.is_dir()and 8<=info.file_size<=1024*1024 and not info.flag_bits&1,'E_RESOURCE','bounded unencrypted classfile')
      b=z.read(info);need(b[:4]==b'\xca\xfe\xba\xbe','E_INPUT','actual JVM classfile required')
    except (zipfile.BadZipFile,NotImplementedError,RuntimeError) as e:
     need(False,'E_INPUT','invalid or unsupported local JAR metadata: '+str(e)[:160])
    jp=w/'member.class';jp.write_bytes(b);target_arg=jp
    jar_pin={'jar_sha256':args.jar_sha256,'class_member':target,'classfile_sha256':h(b),'classfile_major':int.from_bytes(b[6:8],'big')}
   else:
    need(name.startswith(('java.','javax.')),'E_SCOPE','JDK metadata uses actual installed Java platform classes; nonplatform class requires exact local JAR')
    target_arg=name
   actual=process(javap+['-s','-public',target_arg],w)
   verbose=process(javap+['-verbose','-public',target_arg],w)
   text=verbose['stdout'];expected=name.replace('.','/')
   need(re.search(r'^\s*this_class:\s*#\d+\s+//\s+'+re.escape(expected)+r'\s*$',text,re.M)is not None,'E_PIN','actual javap declared class identity differs')
   if not jar_pin:need(text.startswith('Classfile jrt:/'),'E_PIN','actual JDK class did not resolve inside pinned modules')
   else:need(fileh(args.jar)==args.jar_sha256,'E_STALE','local JAR changed during read-only metadata inspection')
   row=catalog.get(name)if not jar_pin else None;approved={}
   if row:
    approved[('<init>',row['constructor']['descriptor'])]=row['constructor']
    approved.update({(v['name'],v['descriptor']):v for v in row['methods']})
   methods=[];seen=set()
   for declaration,desc in re.findall(r'^\s+(public [^\n]+);\s*\n\s+descriptor: ([^\s]+)',actual['stdout'],re.M):
    if not desc.startswith('('):continue
    n=declaration.split('(')[0].split()[-1];n='<init>'if n==name else n;k=(n,desc)
    need(k not in seen,'E_ENGINE','ambiguous actual public descriptor');seen.add(k)
    a=approved.get(k)
    methods.append({'name':n,'descriptor':desc,'declaration':declaration,'static':' static 'in declaration,'reviewed_managed_binding':copy.deepcopy(a)if a is not None else None,'binding_scope':'reviewed_local_JDK_catalog'if a is not None else 'metadata_only_not_admitted_by_this_preparation'})
   need(set(approved)<=seen,'E_ENGINE','reviewed descriptor absent from actual JDK metadata')
   verify_comp();verify_jdk()
   return {'ok':True,'status':'signature_metadata_only','class':name,'actual_javap_public':actual['stdout'],'actual_javap_sha256':h(actual['stdout'].encode()),'methods':methods,'jar_input':jar_pin,'jdk_pins':JDK_PINS,'reviewed_catalog_sha256':CAT,'reviewed_resource':None if not row else row['resource'],'reviewed_lifecycle':None if not row else row['lifecycle'],'reviewed_release_operation':None if not row else row['close'],'default_grants':[],'permission_granted':False,'foreign_execution':False,'jar_binding_available':False},0
 # Selection is never a review or a grant. Constructor and release use
 # exact reviewed resource lifetime, no graph-selected class/method.
 need(args.java_library_action=='prepare'and 1<=len(args.method)<=32,'E_INPUT','bounded exact reviewed method selections required')
 selected={}
 for x in args.method:
  need(isinstance(x,str)and x.count('#')==1 and x.count(':')==1,'E_INPUT','method must be Class#method:exact JVM descriptor')
  name,rest=x.split('#',1);method,desc=rest.split(':',1)
  need(cls_id(name)and name in catalog and re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',method),'E_SCOPE','class/method not in existing reviewed managed catalog')
  matches=[v for v in catalog[name]['methods']if (v['name'],v['descriptor'])==(method,desc)]
  need(len(matches)==1,'E_SCOPE','exact overload not in existing reviewed managed catalog; do not infer domain or ownership')
  key=(method,desc);chosen=selected.setdefault(name,set());need(key not in chosen,'E_INPUT','duplicate reviewed method selection');chosen.add(key)
 policy={'schema':'bind-jvm-managed-policy-v1','package':'Bind.Jdk.Managed','runtime_version':'21.0.13.1','jdk':{'home':str(JDK),'java':JDK_PINS['bin/java'],'modules':JDK_PINS['lib/modules'],'release':JDK_PINS['release']},'effect':'external','default_grants':[],'classes':[]}
 for name in sorted(selected):
  p=copy.deepcopy(catalog[name]);p['methods']=[x for x in p['methods']if (x['name'],x['descriptor'])in selected[name]];policy['classes'].append(p)
 raw=canon(policy)+b'\n';prior=None
 # Same exact historical selection: preserve the original raw policy pin,
 # provider bytes and engine SHA, not just its semantic selection identity.
 for n in ('all','compact'):
  pp=base/'policies'/(n+'.json')
  if canon(read_json(pp))==canon(policy):raw=pp.read_bytes();prior=n;break
 out=args.output.absolute();need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','new exact local binding directory required; no overwrite')
 manifest=root/KIT;need(manifest.is_file()and fileh(manifest)==KIT_SHA,'E_ENGINE','exact old runtime link kit differs');kit=read_json(manifest)
 paths=[root/p for p in kit['runtime_objects']+['bind-native-v19-gc-resource-runtime-kit/shared/jvm_objects_provider.o',kit['archive']]]
 def verify_link():
  need(fileh(manifest)==KIT_SHA and all(p.is_file()and fileh(p)==kit['files'][str(p.relative_to(root))]for p in paths),'E_ENGINE','exact existing runtime link objects differ')
  need(all(Path(p).is_file()and fileh(p)==v for p,v in CC_PINS.items()),'E_ENGINE','verified local provider compiler differs')
  for p,v in {**kit['toolchain'],**kit['system_link_inputs']}.items():
   pp=Path(p);need(pp.is_file()and str(pp.resolve())==v['resolved']and fileh(pp)==v['sha256'],'E_ENGINE','exact old link toolchain differs: '+p)
 verify_link()
 with tempfile.TemporaryDirectory(prefix='bind-java-library-prepare-')as td:
  w=Path(td);pol=w/'selection.json';pol.write_bytes(raw);g=w/'generated'
  generation=process([sys.executable,base/'component/generate.py',pol,g],w)
  binding=read_json(g/'binding.json');coord=binding['coordinate'];ver=h(canon({'selection':policy,'catalog_pin':CAT})+b'\n')
  need(coord=={'id':'Bind.Jdk.Managed','version':ver} and binding['default_grants']==[] and binding['catalog_sha256']==CAT and binding['policy_sha256']==h(raw),'E_PIN','generated selected package/catalog identity differs')
  expected=[]
  for c in policy['classes']:
   expected.append((c['class'],c['constructor']['operation'],'<init>',c['constructor']['descriptor'],True,False,c['resource']))
   expected.extend((c['class'],m['operation'],m['name'],m['descriptor'],False,False,c['resource'])for m in c['methods'])
   expected.append((c['class'],c['close'],'<release>',None,False,True,c['resource']))
  actual=[(v['class'],v['operation'],v['jvm_method'],v['descriptor'],v['constructor'],v['close'],v['resource'])for v in binding['operations']]
  need(actual==expected and all(v['effect']=='external'and v['grant']=='jvm-managed-'+v['operation'].replace('_','-')for v in binding['operations']),'E_PIN','actual generated operation/descriptor/lifecycle mapping differs')
  pkgname='Bind.Jdk.Managed@'+ver+'.json';pkg=read_json(g/pkgname);ops={v['operation']:v for v in binding['operations']}
  need(pkg['id']==coord['id']and pkg['version']==coord['version']and set(pkg['exports'])==set(ops)and set(pkg['modules']['native']['defs'])==set(ops)and pkg['modules']['native']['imports']=={'native.'+n:v['typed_import']for n,v in ops.items()},'E_PIN','actual generated ordinary typed library imports differ')
  worker=g/'BindJvmObjectWorker.class';need(fileh(worker)==binding['worker_sha256'],'E_PIN','actual generated direct Java worker differs')
  provider=g/'provider.o';provider_build=process(['/usr/bin/x86_64-linux-gnu-gcc-14','-std=c11','-O2','-Wall','-Wextra','-Werror','-fPIC','-DBIND_SHARED_SHA','-I'+str(g),'-I'+str(base/'component/include'),'-c',base/'component/src/provider.c','-o',provider],w)
  engine=g/'bind-core-managed';link=process([kit['compiler'],'-std=c++20','-pthread','-Wl,-z,noexecstack','-o',engine,base/'component/core_main.o',provider,base/'component/prior_buffer.o',*paths,'-ldl'],w)
  with engine.open('rb')as f:need(f.read(4)==b'\x7fELF','E_ENGINE','actual linked native core ELF missing')
  es=fileh(engine);need(prior is None or es==PREVIOUS[prior],'E_PIN','same actual previously reviewed selection did not rebuild exact old engine')
  verify_comp(True);verify_jdk();verify_link()
  lock={'schema':'bind-library-lock-v1','packages':[{'id':coord['id'],'version':coord['version'],'sha256':h(canon(pkg))}]}
  (g/'selection.json').write_bytes(raw);(g/'library.lock.json').write_bytes(canon(lock)+b'\n')
  files={}
  for q in sorted(g.iterdir()):
   need(q.is_file()and not q.is_symlink()and q.stat().st_size<=16*1024*1024,'E_ENGINE','unexpected generated binding member')
   files[q.name]={'sha256':fileh(q),'bytes':q.stat().st_size}
  receipt={'schema':'bind-java-library-preparation-v1','status':'prepared_reviewed_binding_no_grants','coordinate':coord,'ordinary_package_basename':pkgname,'ordinary_package_sha256':h(canon(pkg)),'engine_basename':'bind-core-managed','engine_sha256':es,'provider_sha256':fileh(provider),'reused_core_main_sha256':PINS['component/core_main.o'],'reused_prior_buffer_sha256':PINS['component/prior_buffer.o'],'runtime_kit_sha256':KIT_SHA,'reviewed_catalog_sha256':CAT,'selection_sha256':h(raw),'actual_generation':generation,'actual_provider_build':provider_build,'actual_engine_link':link,'worker_sha256':binding['worker_sha256'],'jdk_pins':JDK_PINS,'operations':binding['operations'],'default_grants':[],'required_grants_by_operation':{n:v['grant']for n,v in ops.items()},'historical_exact_engine_rebuilt':prior,'ordinary_library_lock':lock,'file_sha256':files,'permission_granted':False,'foreign_method_execution':False,'business_accepted':False,'scope':'existing reviewed JDK opaque owned receiver synchronous interpreted ordinary typed package; no arbitrary JAR/classpath/Android/native host execution; no pure-standard host admission'}
  (g/'prepare.json').write_bytes(canon(receipt)+b'\n')
  out.mkdir()
  try:publish_files([(out/q.name,q.read_bytes(),0o755)if q.name=='bind-core-managed'else(out/q.name,q.read_bytes())for q in sorted(g.iterdir())])
  except BaseException:
   try:out.rmdir()
   except OSError:pass
   raise
  need(all(fileh(out/n)==v['sha256']for n,v in files.items()),'E_OUTPUT','published exact binding member differs')
 return {'ok':True,'status':receipt['status'],'directory':str(out),'package':str(out/pkgname),'coordinate':coord,'package_sha256':receipt['ordinary_package_sha256'],'engine':str(out/'bind-core-managed'),'engine_sha256':es,'library_lock':str(out/'library.lock.json'),'binding':str(out/'binding.json'),'manifest':str(out/'prepare.json'),'manifest_sha256':fileh(out/'prepare.json'),'operations':[{k:v[k]for k in ('class','operation','jvm_method','descriptor','typed_import','resource','grant','effect','constructor','close')}for v in binding['operations']],'default_grants':[],'permission_granted':False,'business_accepted':False,'next':'Use exact ordinary package/entry and actual package-lock with this pinned alternate core; run only with explicitly required --allow-host per operation.'},0
