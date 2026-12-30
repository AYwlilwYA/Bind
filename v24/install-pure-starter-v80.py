#!/usr/bin/env python3
"""Build exact historic pure core and install the verified V80 standard beginner scope. No external downloads."""
from pathlib import Path
import argparse,ctypes,errno,hashlib,json,os,platform,shutil,subprocess,tempfile,sys
V=Path(__file__).resolve().parent
ROOT=V.parent
LOCK=json.loads((V/'PURE-STARTER-BUILD-LOCK-V80.json').read_bytes())
CLI='bind-public-cli-release-v24-next'
DIRS=(CLI,'bind-object-model-unify','bind-object-model-v30-next','bind-flat-authority-next','bind-program-authority-bridge')
NATIVE_DIRS=('bind-freestanding-i386-probe','bind-native-scalar-next','bind-native-mixed-next','bind-machine-core-probe','bind-native-mixed-loop-v82')
NATIVE_POLICY_SHA='7b152a7aa61fffab370f5c641c5f51aae654cca97e81fb034919359060600d54'
NATIVE_SAMPLE_SHA='2920a1b22517d0faa1382edffa11fb8ecce1d896b278ffed39e9ee457b27acfe'
NATIVE_POLICY_RAW_SHA='2113967a9fd059052069262513bae870cb00d8d3801e22c3bfb8d85b049e8286'
DEMO={'hello':('hello-exact-v1',1,'hello bind'),'add':('add-three-cases-v1',3,5),'graph':('graph-four-cases-v1',4,5)}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise SystemExit(msg)
def checked(p,s,label=None):
 require(Path(p).is_file() and sha(p)==s,'E_ENGINE: exact '+(label or str(p))+' differs or missing')
def call(*args,cwd=None):
 return subprocess.check_output([str(x)for x in args],cwd=cwd,text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
def tool(name,key):
 t=shutil.which(name);require(t is not None,'E_TOOLCHAIN: install '+name+' (exact Debian GCC 14.2.0-19 tested)')
 checked(t,LOCK[key],name);return t
def atomic_move(src,dst):
 libc=ctypes.CDLL(None,use_errno=True);fn=getattr(libc,'renameat2',None)
 require(fn is not None,'E_TARGET_UNSUPPORTED: exclusive directory publication unavailable')
 fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
 fd=os.open(dst.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW)
 sd=os.open(src.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  if fn(sd,os.fsencode(src.name),fd,os.fsencode(dst.name),1)!=0:
   raise OSError(ctypes.get_errno(),'E_OUTPUT: new directory could not be exclusively published')
 finally:os.close(sd);os.close(fd)
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('new_install_directory',type=Path);a.add_argument('--native-scalars',action='store_true',help='also install the original limited mixed-width scalar native source emitter; not the full native kit');a.add_argument('--c-projects',action='store_true',help='test bounded C11 compound control source roundtrip using exact local libclang19/GCC14');a.add_argument('--cpp-projects',action='store_true',help='test original limited C++20 two-TU project translations; needs exact official libclang19');a.add_argument('--pure-libraries',action='store_true',help='install twenty-one exact ordinary package sources and verify four prior pure examples and three Glob samples');a.add_argument('--java-target',action='store_true',help='install original ordinary scalar Java target and verify a separate actual JVM consumer; requires exact host JDK21 modules');a.add_argument('--c-abi-target',action='store_true',help='install original ordinary scalar C ABI target and verify actual independent C/C++ consumers (exact local GCC14)');a.add_argument('--c-abi-native-source',action='store_true',help='build new independent Wave1 IR checker from exact original source and test true native machine C ABI (not old historical checker or POD)');a.add_argument('--python-projects',action='store_true',help='install and independently test closed Python typed-list project source roundtrip via CPython 3.12, not native workspace approval');a.add_argument('--typescript-sdk-sources',action='store_true',help='install exact original optional TypeScript source adapters only; user must explicitly supply official local archive, no compiler download');a.add_argument('--java-projects',action='store_true',help='test bounded Java21 immutable record enhanced-for source import and reverse using exact local JDK');x=a.parse_args()
 dst=x.new_install_directory.absolute()
 require(platform.system()=='Linux' and platform.machine()=='x86_64','E_TARGET_UNSUPPORTED: Linux x86-64 (including compatible WSL) only')
 require(dst.name not in ('','..','.') and dst.parent.is_dir() and dst.parent.resolve()==dst.parent and not os.path.lexists(dst) and not dst.is_relative_to(ROOT),'E_OUTPUT: choose an unused directory outside source checkout')
 subprocess.run([sys.executable,str(V/'verify-v80-source.py')],check=True)
 if x.cpp_projects:
  import cpp_source_starter_v62 as cpp
  cpp.check_dependencies(V)
 gcc=tool('gcc-14','gcc14_sha256');gxx=tool('g++-14','gxx14_sha256')
 checked(call(gcc,'-print-prog-name=cc1').strip(),LOCK['cc1_sha256'],'cc1')
 checked(call(gxx,'-print-prog-name=cc1plus').strip(),LOCK['cc1plus_sha256'],'cc1plus')
 z=Path(call(gcc,'-print-file-name=libz.a').strip()).resolve()
 checked(z,LOCK['libz_sha256'],'system libz.a (exact reviewed development library)')
 witness=V/'bind-v37-restored-large-typed-native/runtime-build-expected.json';checked(witness,LOCK['vm_build_lock_sha256'])
 for t in ('make','patch','sha256sum'):require(shutil.which(t) is not None,'E_TOOLCHAIN: missing '+t)
 with tempfile.TemporaryDirectory(prefix='.bind-pure-source-build-',dir=dst.parent)as td:
  d=Path(td);b=d/'build';install=d/'install';install.mkdir()
  subprocess.run(['sh',str(V/'build-standard-pure-v55.sh'),str(b),'--source-only'],check=True)
  # The historical pure core was linked in the listed exact order. Recompile
  # its five original ordinary C units with the historical -O1 non-PIC recipe.
  subprocess.run(['make','-C',str(b),'-j2'],check=True)
  for name in ('c_provider','event_provider','stdlib_host','provider'):
   subprocess.run([gcc,'-std=c11','-O1','-Wall','-Wextra','-Werror','-Iinclude','-Isrc','-c','src/'+name+'.c','-o','build/'+name+'.o'],cwd=b,check=True)
  # Preserve original translation-unit basename recorded by ELF STT_FILE.
  shutil.copyfile(b/'providers/sqlite/manifest.c',b/'sqlite_provider_manifest.c')
  subprocess.run([gcc,'-std=c11','-O1','-Wall','-Wextra','-Werror','-Iinclude','-Isrc','-c','sqlite_provider_manifest.c','-o','build/sqlite_manifest.o'],cwd=b,check=True)
  objs=[b/'build/core_main.o']
  for o in LOCK['ordered_runtime_objects']:
   p=b/'build'/o['name'];checked(p,o['sha256']);objs.append(p)
  jvm=b/'build/jvm_objects_provider.o';checked(jvm,LOCK['jvm_objects_provider_sha256']);objs.append(jvm)
  core=d/'bind-core-flow-fix';subprocess.run([gxx,'-std=c++20','-pthread','-Wl,-z,noexecstack','-o',str(core),*[str(p)for p in objs],str(z),'-ldl'],check=True)
  checked(core,LOCK['core_sha256'],'historical accepted pure core')
  checked(b/'src/vm.cpp',LOCK['vm_source_sha256'])
  for n in DIRS:shutil.copytree(V/n,install/n,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
  # The actual V80 parser needs this pinned read-only catalog for all CLI
  # commands. Installing the metadata is not installing its host runtimes.
  catalog_rel=Path('bind-c-library-catalog-v88/reviewed_catalog.json')
  checked(V/catalog_rel,'c8ad842b6800f58738ee24b74f4416c3143fc9754fff51c7d00a62ceb5bb54b0','original reviewed C library catalog metadata')
  (install/catalog_rel).parent.mkdir();shutil.copyfile(V/catalog_rel,install/catalog_rel)
  checked(ROOT/'LICENSE','15725ab27c839e1879e8f5d3dfe37d3b4b68998d204c4ba6460b57f128957a1a','repository LICENSE')
  shutil.copyfile(ROOT/'LICENSE',install/'LICENSE')
  shutil.copyfile(V/'docs/PURE-SOURCE-STARTER-V80.zh-CN.md',install/'START-HERE.zh-CN.md')
  (install/'bind-v37-flow-fix').mkdir();shutil.copy2(core,install/'bind-v37-flow-fix/bind-core-flow-fix')
  wm=install/'bind-v37-restored-large-typed-native';(wm/'source/src').mkdir(parents=True)
  shutil.copyfile(b/'src/vm.cpp',wm/'source/src/vm.cpp');shutil.copyfile(witness,wm/witness.name)
  # This tests separate synthetic example workspaces only; no user project and
  # no production or host approval. All test projects are discarded.
  entry=install/CLI/'bind';tests=[]
  c_catalog=json.loads(call(entry,'c-library','list'))
  require(c_catalog.get('ok') and c_catalog.get('default_grants')==[] and c_catalog.get('foreign_execution') is False and c_catalog.get('permission_granted') is False,'E_VALIDATOR: reviewed C metadata must not grant host execution')
  for t,(policy,count,value)in DEMO.items():
   p=d/('test-'+t)
   result=json.loads(call(entry,'new-project','--standard','bind-0.1','--template',t,'--directory',p,'--demo-policy',policy))
   require(result.get('ok') and result.get('gate_case_count')==count and result.get('example_run',{}).get('core',{}).get('value')==value,'E_VALIDATOR: independent '+t+' sample failed')
   tests.append({'template':t,'gate_count':count,'returned':value})
  p=d/'test-graph'
  base=['--workspace',str(p/'workspace.json'),'--pin',str(p/'pin.json')]
  card=json.loads(call(entry,'project','standard','--capabilities-only',*base))
  require(card.get('ok'),'E_VALIDATOR: exact accepted capability card failed')
  for args in (('doctor',),('inspect','--capabilities')):
   q=subprocess.run([str(entry),'project',*args,*base],capture_output=True,text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
   require(q.returncode!=0 and json.loads(q.stdout).get('code')=='E_INSTALL','E_VALIDATOR: full-kit verification must remain enforced')
  # Fresh explicit role namespace check, never a workspace or prior approval.
  role_dir=install/'examples/role-control';role_dir.mkdir(parents=True)
  role_source=role_dir/'source.json';shutil.copyfile(V/'bind-v96-role-control/tests/source.json',role_source)
  q=subprocess.run([str(entry),'check','--standard','bind-0.1','--source',str(role_source)],capture_output=True,text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  require(q.returncode!=0 and json.loads(q.stdout).get('code')=='E_SCOPE','E_VALIDATOR: old default role scope must still refuse composition')
  role=json.loads(call(entry,'check','--standard','bind-0.1','--role-control','--source',role_source));ck=role['core']
  require(role['ok'] and not role['business_accepted'] and not role['workspace_created'] and ck['effect_mask']==0 and not ck['may_pause'] and not ck['requires_atomic'] and ck['independent_transport_verified'] and role['engine']['sha256']==LOCK['core_sha256'],'E_VALIDATOR: role-control source-only preflight')
  role_result={'ok':True,'old_default':'E_SCOPE','checked_ir_sha256':ck['checked_ir_sha256'],'source_sha256':role['program']['source_sha256'],'business_approved':False,'native_not_claimed':True}
  native=None
  if x.native_scalars:
   # Preserve exact original backend module names, hashes and emitter/ABI checks.
   for n in NATIVE_DIRS:shutil.copytree(V/n,install/n,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
   demo_src=V/'docs/examples/native-add';checked(demo_src/'main.bind.json',NATIVE_SAMPLE_SHA);checked(demo_src/'demo-policy.json',NATIVE_POLICY_RAW_SHA)
   require((demo_src/'demo-policy.sha256').read_text().strip()==NATIVE_POLICY_SHA,'E_PIN: native demo policy digest differs')
   examples=install/'examples/native-add';shutil.copytree(demo_src,examples)
   shutil.copyfile(V/'docs/NATIVE-SOURCE-STARTER-V80.zh-CN.md',install/'NATIVE-START-HERE.zh-CN.md')
   native_dir=d/'test-native';native_dir.mkdir()
   # This isolated built-in sample accepts ONLY its independent synthetic six-case policy.
   accepted=json.loads(call(entry,'init','--standard','bind-0.1','--source',examples/'main.bind.json','--workspace',native_dir/'workspace.json','--database',native_dir/'program.sqlite','--policy',examples/'demo-policy.json','--approved-spec-sha256',NATIVE_POLICY_SHA))
   require(accepted.get('ok') and len(accepted['gate']['cases'])==6,'E_VALIDATOR: original native demo VM Gate failed')
   pin=native_dir/'pin.json';pin.write_text(json.dumps(accepted['program']))
   elf=native_dir/'add.elf';mf=native_dir/'add.manifest.json'
   compiled=json.loads(call(entry,'compile-large-workspace','--workspace',native_dir/'workspace.json','--pin',pin,'--output',elf,'--manifest',mf))
   m=json.loads(mf.read_bytes())
   require(compiled.get('ok') and compiled['actual_wire_schema']==4 and compiled['native_case_count']==6 and m['stored_gate_sha256']==m['fresh_gate_sha256'] and m['core_sha256']==LOCK['core_sha256'] and not m['gate_cache_used'] and sha(elf)==m['artifact_sha256'],'E_VALIDATOR: original native Gate or artifact identity failed')
   require(elf.read_bytes()[:6]==b'\x7fELF\x02\x01','E_TARGET_UNSUPPORTED: expected actual ELF64')
   for av,expected in ((('2','3'),'5\n'),(('4294967295','4294967295'),'8589934590\n')):
    require(call(elf,*av)==expected,'E_VALIDATOR: direct process result differs')
   for av in (('4294967296','0'),('-1','1'),('2',),('1','foo'),('2','3','4')):
    q=subprocess.run([str(elf),*av],capture_output=True,text=True)
    require(q.returncode==3 and not q.stdout and q.stderr=='E_BAD_ARGUMENT\n','E_VALIDATOR: original native scalar input rejection differs')
   native={'actual_wire_schema':4,'native_original_gate_cases':6,'fresh_gate_matches_stored':True,'artifact_sha256':sha(elf),'abi':'bind-x86_64-checked-carrier-v2','actual_values':[5,8589934590],'invalid_argument_cases':5,'scope':'only admitted fixed-entry ordinary mixed scalar checked IR; native full kit remains absent'}
   # V80's existing capability card independently inspects the exact
   # accepted schema4 wire and original backend assets; full kit stays absent.
   def scalar_card(ws,pinfile):
    c=json.loads(call(entry,'project','standard','--workspace',ws,'--pin',pinfile,'--capabilities-only'))
    def find(x,key):
     if isinstance(x,dict):
      if x.get('id')==key:return x
      for v in x.values():
       q=find(v,key)
       if q:return q
     elif isinstance(x,list):
      for v in x:
       q=find(v,key)
       if q:return q
     return None
    row=find(c,'direct_scalar_native')
    require(c.get('ok') and row and row.get('status')=='requires_explicit_request_and_original_gate','E_VALIDATOR: exact direct scalar capability discovery differs')
    return row['status']
   native['direct_scalar_capability']=scalar_card(native_dir/'workspace.json',pin)
   parcel_src=V/'docs/examples/native-parcel-fee'
   checked(parcel_src/'main.bind.json','45f3a5944566a482c3356fc24ee733edc9b337ed556f45cd28a6b243b643a600')
   checked(parcel_src/'demo-policy.json','5889478f4eccaa1b8050d661d747ff06cb28e7f65cecd4630ca6af48de13cb0e')
   parcel_policy='2ebce07f92526e9a3a8ff365584e361b57bee044c940f9309130c62df5a55ce1'
   require((parcel_src/'demo-policy.sha256').read_text().strip()==parcel_policy,'E_PIN: parcel demo independent policy pin differs')
   parcel_example=install/'examples/native-parcel-fee';shutil.copytree(parcel_src,parcel_example)
   shutil.copyfile(V/'docs/NATIVE-PARCEL-FEE.zh-CN.md',install/'NATIVE-PARCEL-FEE.zh-CN.md')
   pd=d/'test-parcel';pd.mkdir()
   accepted=json.loads(call(entry,'init','--standard','bind-0.1','--source',parcel_example/'main.bind.json','--workspace',pd/'workspace.json','--database',pd/'program.sqlite','--policy',parcel_example/'demo-policy.json','--approved-spec-sha256',parcel_policy))
   require(accepted.get('ok') and len(accepted['gate']['cases'])==17,'E_VALIDATOR: original parcel VM Gate failed')
   pp=pd/'pin.json';pp.write_text(json.dumps(accepted['program']))
   pe=pd/'parcel.elf';pm=pd/'parcel.manifest.json'
   compiled=json.loads(call(entry,'compile-large-workspace','--workspace',pd/'workspace.json','--pin',pp,'--output',pe,'--manifest',pm))
   m=json.loads(pm.read_bytes())
   require(compiled.get('ok') and compiled['actual_wire_schema']==4 and compiled['native_case_count']==17 and m['stored_gate_sha256']==m['fresh_gate_sha256'] and m['core_sha256']==LOCK['core_sha256'] and not m['gate_cache_used'] and sha(pe)==m['artifact_sha256'],'E_VALIDATOR: original parcel native Gate or artifact identity failed')
   require(call(pe,'100','true','6')=='459\n' and call(pe,'1000000','true','1000')=='899973081\n','E_VALIDATOR: direct parcel process values differ')
   native['parcel_fee']={'native_original_gate_cases':17,'fresh_gate_matches_stored':True,'artifact_sha256':sha(pe),'actual_values':[459,899973081],'direct_scalar_capability':scalar_card(pd/'workspace.json',pp)}
  cpp_range=None;cpp_role_range=None
  if x.cpp_projects:
   import cpp_range_source_starter_v74 as cr
   import cpp_role_range_source_starter_v76 as crr
   shutil.copytree(V/'bind-cpp-pod-project-v97',install/'bind-cpp-pod-project-v97',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
   shutil.copytree(V/'bind-cpp-pod-project-v95',install/'bind-cpp-pod-project-v95',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
  cpp_results=cpp.install_and_test(V,install,d,entry,gxx) if x.cpp_projects else None
  if x.cpp_projects:
   cpp_range=cr.install_and_test(V,install,d,entry,gxx)
   cpp_role_range=crr.install_and_test(V,install,d,entry,gxx)
  c_control=None
  if x.c_projects:
   import c_control_source_starter_v80 as cc
   c_control=cc.install_and_test(V,install,d,entry,gcc)
  libraries=None
  if x.pure_libraries:
   import pure_library_starter_v64 as libs
   libraries=libs.install_and_test(V,install,d,entry)
  glob_result=None
  if x.pure_libraries:
   import glob_source_starter_v73 as glob_demo
   glob_result=glob_demo.install_and_test(V,install,d,entry)
   shutil.copyfile(V/'glob_source_starter_v73.py',install/'glob-source-verify.py')
  json_regex=None
  if x.pure_libraries:
   import json_regex_source_starter_v74 as jr
   json_regex=jr.install_and_test(V,install,d,entry)
  decimal_frame=None
  if x.pure_libraries:
   import decimal_frame_source_starter_v75 as df
   decimal_frame=df.install_and_test(V,install,d,entry)
  unicode_result=None
  if x.pure_libraries:
   import unicode_source_starter_v76 as un
   unicode_result=un.install_and_test(V,install,d,entry)
  ordered_interval=None
  if x.pure_libraries:
   import ordered_interval_source_starter_v77 as oi
   ordered_interval=oi.install_and_test(V,install,d,entry)
  semver_result=None
  if x.pure_libraries:
   import semver_source_starter_v78 as sv
   semver_result=sv.install_and_test(V,install,d,entry)
  receiving_result=None
  if x.pure_libraries:
   import receiving_source_starter_v79 as rr
   receiving_result=rr.install_and_test(V,install,d,entry)
  ts_sdk=None
  if x.typescript_sdk_sources:
   import typescript_source_setup_v77 as ts
   ts_sdk=ts.install_and_test(V,install,d,entry)
  python_result=None;dictionary_result=None;raw_index_result=None
  if x.python_projects:
   # Only exact authored AST adapter/SDK/closed synthetic source fixture and
   # detached policy body; no prior Pin, approval or native test artifact.
   comp='bind-python-keyword-project-v93';shutil.copytree(V/comp,install/comp,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
   shutil.copytree(V/'bind-python-keyword-project-v94',install/'bind-python-keyword-project-v94',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
   shutil.copytree(V/'bind-python-keyword-project-v98',install/'bind-python-keyword-project-v98',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
   # Active exact CPython frontend also handles all older source fixtures.
   shutil.copytree(V/'bind-python-keyword-project-v103',install/'bind-python-keyword-project-v103',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
   sdk=Path('bind-selfhost-v2/experiments/python-bidir-range/bind_checked_py.py');(install/sdk).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(V/sdk,install/sdk)
   shutil.copyfile(V/'python_project_starter_v76.py',install/'python-project-verify.py')
   shutil.copyfile(V/'docs/PYTHON-LIST-STARTER-V80.zh-CN.md',install/'PYTHON-LIST-START-HERE.zh-CN.md')
   python_result=json.loads(call(sys.executable,install/'python-project-verify.py','--bind',entry,'--fixtures',install/comp/'tests','--directory',d/'test-python-list'))
   require(python_result.get('ok') and python_result.get('independent_cpython_cases')==266 and python_result.get('source_checked_not_business_accepted') and python_result.get('no_workspace_or_policy_approval'),'E_VALIDATOR: closed Python typed list roundtrip failed')
   dictionary_result=json.loads(call(sys.executable,install/'python-project-verify.py','--dictionary','--bind',entry,'--fixtures',install/'bind-python-keyword-project-v94/tests','--directory',d/'test-python-dict'))
   require(dictionary_result.get('ok') and dictionary_result.get('independent_cpython_cases')==350 and not dictionary_result.get('business_accepted',False),'E_VALIDATOR dictionary roundtrip')
   raw_index_result=json.loads(call(sys.executable,install/'python-project-verify.py','--raw-index','--bind',entry,'--fixtures',install/'bind-python-keyword-project-v98/tests','--directory',d/'test-python-index'))
   require(raw_index_result.get('ok') and raw_index_result.get('independent_cpython_cases')==194 and raw_index_result.get('no_workspace_or_policy_approval'),'E_VALIDATOR raw index roundtrip')
  comprehension_result=None
  if x.python_projects:
   import python_comprehension_source_starter_v80 as pc
   comprehension_result=pc.install_and_test(V,install,d,entry)
  java_project_result=None
  if x.java_projects:
   import java_record_source_starter_v78 as jp
   java_project_result=jp.install_and_test(V,install,d,entry)
  java_result=None
  if x.java_target:
   shutil.copytree(V/'bind-java-execution-target-v85',install/'bind-java-execution-target-v85',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
   shutil.copyfile(V/'java_target_starter_v66.py',install/'java-target-verify.py')
   shutil.copyfile(V/'docs/JAVA-SOURCE-STARTER-V80.zh-CN.md',install/'JAVA-START-HERE.zh-CN.md')
   java_result=json.loads(call(sys.executable,install/'java-target-verify.py','--bind',entry,'--fixtures',install/'bind-java-execution-target-v85/tests','--directory',d/'test-java-target'))
   require(java_result.get('ok') and java_result.get('independent_consumer_cases')==166 and java_result.get('business_accepted') is False,'E_VALIDATOR: actual Java target consumer failed or authority scope differs')
  cabi_result=None
  if x.c_abi_target:
   # Shared original scalar ordering generator, not a requirement to install
   # or execute a Java toolchain for the distinct C ABI target.
   jgen=Path('bind-java-execution-target-v85/java_codegen.py')
   if not (install/jgen).is_file():
    (install/jgen).parent.mkdir(exist_ok=True);shutil.copyfile(V/jgen,install/jgen)
   shutil.copytree(V/'bind-c-abi-target-v89',install/'bind-c-abi-target-v89',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
   shutil.copyfile(V/'cabi_target_starter_v69.py',install/'cabi-target-verify.py')
   shutil.copyfile(V/'docs/CABI-SOURCE-STARTER-V80.zh-CN.md',install/'CABI-START-HERE.zh-CN.md')
   cabi_result=json.loads(call(sys.executable,install/'cabi-target-verify.py','--bind',entry,'--fixtures',install/'bind-c-abi-target-v89/tests','--directory',d/'test-cabi-target'))
   require(cabi_result.get('ok')and cabi_result.get('actual_static_C_cases')==170 and cabi_result.get('actual_dynamic_CPP_cases')==170 and cabi_result.get('business_accepted') is False,'E_VALIDATOR: actual C ABI consumers failed or authority scope differs')
  source_cabi=None
  if x.c_abi_native_source:
   # Only explicit original authored source; the old opaque historical
   # independent checker binary and V19 product carrier are not installed.
   component='bind-source-independent-checker-v92'
   shutil.copytree(V/component,install/component,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
   for rel in ('bind-native-cabi-v90/native_admission.py','bind-native-cabi-v90/native_emit.py','bind-native-cabi-v90/native_library.py','bind-native-scalar-next/src/direct_legacy_amd64.py','bind-native-scalar-next/src/legacy_admission.py','bind-native-scalar-next/src/abi64.py','bind-freestanding-i386-probe/src/i386.py','bind-freestanding-i386-probe/src/x86_64.py','bind-v35-bounded-large-native/component/stable_module_build.py','bind-v35-bounded-large-native/component/module_build.py','bind-v35-bounded-large-native/component/shared_link.py','bind-v35-bounded-large-native/component/stable_encoder.py','bind-v35-bounded-large-native/component/region_cache.py'):
    source=V/rel; target=install/rel; target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():require(sha(target)==sha(source),'E_ENGINE: copied original source collision')
    else:shutil.copyfile(source,target)
   shutil.copyfile(V/'cabi_native_source_starter_v72.py',install/'cabi-native-source-verify.py')
   shutil.copyfile(V/'docs/CABI-NATIVE-SOURCE-STARTER-V80.zh-CN.md',install/'CABI-NATIVE-SOURCE-START-HERE.zh-CN.md')
   source_cabi=json.loads(call(sys.executable,install/'cabi-native-source-verify.py','--bind',entry,'--fixtures',install/component/'tests','--directory',d/'test-cabi-native-source'))
   require(source_cabi.get('ok') and source_cabi.get('actual_static_C_cases')==170 and source_cabi.get('actual_dynamic_CPP_cases')==170 and not source_cabi.get('historical_checker_binary_required',True) and source_cabi.get('business_accepted') is False,'E_VALIDATOR: source-built native C ABI target failed')
  (install/'SOURCE-STARTER-RECEIPT.json').write_text(json.dumps({'ok':True,'schema':'bind-v80-pure-source-starter-v1','source_release':'V80','standard':'bind-0.1','core_sha256':sha(core),'tests':tests,'standard_capability_card':True,'full_kit_doctor_inspect_refused':True,'native_kit_installed':False,'direct_scalar_native':native,'cpp_projects':cpp_results,'c_control_projects':c_control,'pure_libraries':libraries,'glob_pure_library':glob_result,'python_projects':python_result,'python_dictionary':dictionary_result,'cpp_range':cpp_range,'json_regex':json_regex,'decimal_frame':decimal_frame,'unicode_scalar':unicode_result,'ordered_interval':ordered_interval,'typescript_optional_source_adapters':ts_sdk,'semver_pure':semver_result,'receiving_application':receiving_result,'java_record_project':java_project_result,'cpp_role_range':cpp_role_range,'python_raw_index':raw_index_result,'python_comprehension':comprehension_result,'role_control_preflight':role_result,'java_target':java_result,'cabi_target':cabi_result,'cabi_native_source':source_cabi,'c_catalog_metadata_only':True,'host_granted':False,'scope':'standard pure interpreted beginner workspaces; optional exact mixed scalar native source backend only; optional bounded C++/Java/C ABI target and pure library examples; optional source-built independent scalar machine C ABI; no full native kit, host grants or historical install'},indent=2)+'\n')
  # Publish only by exclusive same-filesystem rename; never replace a destination.
  atomic_move(install,dst)
 print('Installed exact pure interpreted beginner scope. CLI:',dst/CLI/'bind')
 print('Studio:',dst/CLI/'studio.py')
 print('Full native kit and production approval were not installed.')
 if x.pure_libraries:print('Verified exact ordinary library examples:',dst/'LIBRARIES-START-HERE.zh-CN.md')
 if x.cpp_projects:print('Verified limited C++ project translation:',dst/'CPP-START-HERE.zh-CN.md')
 if x.python_projects:print('Verified limited Python typed-list project roundtrip:',dst/'PYTHON-LIST-START-HERE.zh-CN.md')
 if x.java_target:print('Verified limited ordinary Java JAR target:',dst/'JAVA-START-HERE.zh-CN.md')
 if x.c_abi_native_source:print('Verified source-built independent scalar machine C ABI:',dst/'CABI-NATIVE-SOURCE-START-HERE.zh-CN.md')
 if x.c_abi_target:print('Verified limited ordinary C ABI .so/.a target:',dst/'CABI-START-HERE.zh-CN.md')
 if x.native_scalars:print('Verified limited direct scalar native path:',dst/'NATIVE-START-HERE.zh-CN.md')
if __name__=='__main__':main()
