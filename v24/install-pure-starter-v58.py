#!/usr/bin/env python3
"""Build exact historic pure core and install the verified V58 standard beginner scope. No external downloads."""
from pathlib import Path
import argparse,ctypes,errno,hashlib,json,os,platform,shutil,subprocess,tempfile,sys
V=Path(__file__).resolve().parent
ROOT=V.parent
LOCK=json.loads((V/'PURE-STARTER-BUILD-LOCK-V58.json').read_bytes())
CLI='bind-public-cli-release-v24-next'
DIRS=(CLI,'bind-object-model-unify','bind-object-model-v30-next','bind-flat-authority-next','bind-program-authority-bridge')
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
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('new_install_directory',type=Path);x=a.parse_args()
 dst=x.new_install_directory.absolute()
 require(platform.system()=='Linux' and platform.machine()=='x86_64','E_TARGET_UNSUPPORTED: Linux x86-64 (including compatible WSL) only')
 require(dst.name not in ('','..','.') and dst.parent.is_dir() and dst.parent.resolve()==dst.parent and not os.path.lexists(dst) and not dst.is_relative_to(ROOT),'E_OUTPUT: choose an unused directory outside source checkout')
 subprocess.run([sys.executable,str(V/'verify-v58-source.py')],check=True)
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
  checked(ROOT/'LICENSE','15725ab27c839e1879e8f5d3dfe37d3b4b68998d204c4ba6460b57f128957a1a','repository LICENSE')
  shutil.copyfile(ROOT/'LICENSE',install/'LICENSE')
  shutil.copyfile(V/'docs/PURE-SOURCE-STARTER-V58.zh-CN.md',install/'START-HERE.zh-CN.md')
  (install/'bind-v37-flow-fix').mkdir();shutil.copy2(core,install/'bind-v37-flow-fix/bind-core-flow-fix')
  wm=install/'bind-v37-restored-large-typed-native';(wm/'source/src').mkdir(parents=True)
  shutil.copyfile(b/'src/vm.cpp',wm/'source/src/vm.cpp');shutil.copyfile(witness,wm/witness.name)
  # This tests separate synthetic example workspaces only; no user project and
  # no production or host approval. All test projects are discarded.
  entry=install/CLI/'bind';tests=[]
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
  (install/'SOURCE-STARTER-RECEIPT.json').write_text(json.dumps({'ok':True,'schema':'bind-v58-pure-source-starter-v1','source_release':'V58','standard':'bind-0.1','core_sha256':sha(core),'tests':tests,'standard_capability_card':True,'full_kit_doctor_inspect_refused':True,'native_kit_installed':False,'scope':'standard pure interpreted beginner workspaces only; no optional native kit, host grants, foreign toolchains or full historical install'},indent=2)+'\n')
  # Publish only by exclusive same-filesystem rename; never replace a destination.
  atomic_move(install,dst)
 print('Installed exact pure interpreted beginner scope. CLI:',dst/CLI/'bind')
 print('Studio:',dst/CLI/'studio.py')
 print('No native kit or production approval was installed.')
if __name__=='__main__':main()
