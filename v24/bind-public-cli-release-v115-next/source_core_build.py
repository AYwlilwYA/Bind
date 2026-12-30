#!/usr/bin/env python3
"""Rebuild original reviewed pure core locally; explicit trusted local compiler, no official binary claim."""
from pathlib import Path
import argparse,ctypes,hashlib,json,os,re,shutil,stat,struct,subprocess,tempfile,platform
INPUTS_SHA='374457c92d398ad8accf878bcebd2e0ad9c4c4e7f6ce3e3e36815e2e20f36ef5'
SCHEMA='bind-local-source-core-attestation-v1'
def need(x,msg):
 if not x:raise ValueError(msg)
def raw(p):
 with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def write(p,x):
 with Path(p).open('xb')as f:f.write(canonical(x)+b'\n');f.flush();os.fsync(f.fileno())
def exact_file(p):
 p=Path(p).absolute();need(p.is_file()and p.resolve()==p and not p.is_symlink(),'exact regular local file required');return p
def elf(p):
 with Path(p).open('rb')as f:h=f.read(64)
 need(len(h)==64 and h[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<H',h,18)[0]==62 and struct.unpack_from('<H',h,16)[0] in (2,3),'actual Linux x86-64 executable ELF required')
def exclusive_directory(src,dst):
 libc=ctypes.CDLL(None,use_errno=True);fn=getattr(libc,'renameat2',None);need(fn is not None,'exclusive directory publication unavailable')
 fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
 a=os.open(src.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);b=os.open(dst.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:
  if fn(a,os.fsencode(src.name),b,os.fsencode(dst.name),1)!=0:raise OSError(ctypes.get_errno(),'exclusive directory publication refused')
  os.fsync(b)
 finally:os.close(a);os.close(b)
def inputs():
 p=Path(__file__).resolve().parent/'SOURCE-CORE-INPUTS.json';need(raw(p)==INPUTS_SHA,'exact reviewed source input declaration required');return json.loads(p.read_bytes())
def cleanenv():
 return {'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
def command(argv,cwd=None,timeout=300,expected=0):
 r=subprocess.run(list(map(str,argv)),cwd=cwd,env=cleanenv(),capture_output=True,timeout=timeout);need(r.returncode==expected,'actual command failed '+str(argv[0])+': '+r.stderr[-1000:].decode('utf8','replace'));return r.stdout
def compiler(p):
 p=Path(p).resolve();need(p.is_file()and os.access(p,os.X_OK)and re.fullmatch(r'/[A-Za-z0-9_./+\-]+',str(p)),'explicit trusted local compiler path required')
 toolset={}
 for n in ('cc1','cc1plus','as','ld'):
  v=command([p,'-print-prog-name='+n],timeout=20).decode().strip()
  q=Path(v).resolve() if '/' in v else Path(shutil.which(v,path=cleanenv()['PATH'])or '/nonexistent').resolve()
  if q.is_file():toolset[n]={'sha256':raw(q),'bytes':q.stat().st_size}
 z=Path(command([p,'-print-file-name=libz.a'],timeout=20).decode().strip()).resolve()
 if z.is_file():toolset['libz.a']={'sha256':raw(z),'bytes':z.stat().st_size}
 return p,{'sha256':raw(p),'version':command([p,'--version'],timeout=20).decode().splitlines()[0],'observed_compiler_components':toolset}
def fixture():
 # Independent fixed arithmetic specification: f(a)=2*a+3. Cross-package static target.
 r=lambda n:{'op':'ref','id':n};k=lambda n:{'op':'const','value':n}
 prim=lambda n,*a:{'op':'prim','name':n,'args':list(a)}
 end=lambda v:[{'op':'end','value':v}]
 lib={'id':'SourceLocal.TestLib','version':'1','exports':['twice'],'modules':{'math':{'defs':{'twice':{'params':{'x':'i64'},'returns':'i64','body':end(prim('add',r('x'),r('x')))}}}}}
 app={'id':'SourceLocal.TestApp','version':'1','exports':['f'],'modules':{'main':{'defs':{'f':{'params':{'a':'i64'},'returns':'i64','body':end(prim('add',{'op':'call','target':{'package':'SourceLocal.TestLib','version':'1','def':'twice'},'args':[{'port':'x','value':r('a')}]},k(3)))}}}}}
 return {'schema':'bind-bundle-v1','entry':{'package':app['id'],'version':'1','def':'f'},'packages':[app,lib]}
def probes(core,d):
 # The new compiler artifact must really execute, not merely emit a digest.
 # Source/independent IR compare actual values and ticks, independent Python
 # arithmetic oracle, then a real wrong static target must refuse.
 src=fixture();f=d/'fixture.json';write(f,src)
 def call(*args,expected=0):
  return json.loads(command([core,*args],timeout=45,expected=expected))
 ck=call('check',f);tr=call('translate',f);ir=tr['ir'];ih=digest(ir)
 need(ck['ok'] and ck['effect_mask']==0 and ck['independent_transport_verified'] is True and tr['checked_ir_sha256']==ck['checked_ir_sha256']==ih and not ir['imports'],'actual independent source/IR check differs')
 wire=d/'checked.json';wire.write_bytes(canonical(ir));z=call('check-ir',wire,'--expect-ir-sha',ih);need(z['ok'],'independent checked IR refusal')
 pairs=[]
 for n in (-12,0,17):
  a=d/f'args-{n}.json';write(a,{'a':n})
  s=call('run',f,'--args-file',a,'--budget','15000000');i=call('run-ir',wire,'--expect-ir-sha',ih,'--args-file',a,'--budget','15000000')
  need(s['ok'] and i['ok'] and s['value']==i['value']==2*n+3 and s['steps']==i['steps'] and s['checked_ir_sha256']==i['checked_ir_sha256']==ih,'actual independent compatibility example differs')
  pairs.append({'input':n,'value':s['value'],'ticks':s['steps']})
 bad=fixture();bad['packages'][0]['modules']['main']['defs']['f']['body'][0]['value']['args'][0]['target']['def']='missing'
 bf=d/'bad.json';write(bf,bad);q=subprocess.run([str(core),'check',str(bf)],env=cleanenv(),capture_output=True,timeout=45);v=json.loads(q.stdout)
 need(q.returncode!=0 and v['ok'] is False,'invalid target did not refuse')
 return {'schema':'bind-local-source-core-compatibility-probe-v1','fixture_sha256':digest(src),'checked_ir_sha256':ih,'pairs':pairs,'missing_target_refused':True,'missing_target_code':v.get('code'),'not_all_inputs_proved':True}
def build(source,cc,cxx,dest,existing=None):
 need(platform.system()=='Linux' and platform.machine()=='x86_64','Linux x86-64 local source development only');source=Path(source).resolve();dest=Path(dest).absolute();need(dest.parent.resolve()==dest.parent and dest.parent.is_dir()and not os.path.lexists(dest),'new separate local build directory required')
 need(not dest.is_relative_to(source),'build directory must be outside source checkout')
 cc,cr=compiler(cc);cxx,cxr=compiler(cxx);rows=inputs()['files'];raw_source={};make_hash=raw('/usr/bin/make');sh_hash=raw('/bin/sh')
 # Build only the immutable verified snapshot; never compile from an
 # unchecked mutable user source tree or accept caller-provided object files.
 with tempfile.TemporaryDirectory(prefix='.bind-local-core-',dir=dest.parent)as td:
  t=Path(td);s=t/'source';s.mkdir()
  for r in rows:
   p=exact_file(source/r['path']);b=p.read_bytes();need(len(b)==r['bytes']and hashlib.sha256(b).hexdigest()==r['sha256'],'reviewed source input mismatch: '+r['path'])
   q=s/r['path'];q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b);raw_source[p]=r['sha256']
  b=t/'build';command(['/bin/sh',s/'build-standard-pure-v55.sh',b,'--source-only'])
  # Reuse the original ordinary reviewed Makefile and explicit trusted
  # compiler paths. Different toolchain output has a distinct raw identity.
  command(['/usr/bin/make','-C',b,'-j1','CXX='+str(cxx),'CC='+str(cc),'build/bind-core'],timeout=1200)
  core=exact_file(b/'build/bind-core');elf(core)
  if existing is not None:
   p=exact_file(existing);need(raw(p)==raw(core) and p.stat().st_size==core.stat().st_size,'existing core is not exact reproducible output; no attestation')
  pr=t/'probe';pr.mkdir();proof=probes(core,pr)
  need(all(raw(p)==h for p,h in raw_source.items())and compiler(cc)[1]==cr and compiler(cxx)[1]==cxr and raw('/usr/bin/make')==make_hash and raw('/bin/sh')==sh_hash,'source/compiler/recipe tools changed during build')
  # New directory publication is exclusive. No old artifacts or stores touched.
  result=t/'result';result.mkdir();shutil.copy2(core,result/'bind-core');shutil.copy2(b/'src/vm.cpp',result/'vm.cpp');need(raw(result/'vm.cpp')=='bd41344809ce74628cb87319178e90313224ff88eaf6986d9d8d595d3df6ac99','exact reconstructed VM source differs');write(result/'compatibility.json',proof)
  doc={'schema':SCHEMA,'language_standard':'bind-0.1','source_inputs_sha256':INPUTS_SHA,'cc':cr,'cxx':cxr,'recipe':'original V55 source chain and Makefile build/bind-core with explicit local CC/CXX','make_sha256':make_hash,'sh_sha256':sh_hash,'system_headers_not_independently_locked':True,'core_sha256':raw(result/'bind-core'),'core_bytes':(result/'bind-core').stat().st_size,'compatibility_sha256':raw(result/'compatibility.json'),'vm_source_sha256':raw(result/'vm.cpp'),'official_equivalence_claimed':False,'authority_granted':False,'native_target_admitted':False,'existing_core_exact_reproduced':existing is not None}
  write(result/'attestation.json',doc)
  for q in result.iterdir():
   with q.open('rb')as f:os.fsync(f.fileno())
  fd=os.open(result,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
  exclusive_directory(result,dest)
 return {'ok':True,'attestation_sha256':raw(dest/'attestation.json'),'attestation':doc}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',required=True,type=Path,help='actual public checkout v24');p.add_argument('--cc',required=True,type=Path);p.add_argument('--cxx',required=True,type=Path);p.add_argument('--directory',required=True,type=Path);p.add_argument('--expect-existing-core',type=Path,help='optional exact byte comparison with actual reproduced build, never execute existing before compare');a=p.parse_args()
 try:print(json.dumps(build(a.source_root,a.cc,a.cxx,a.directory,a.expect_existing_core),ensure_ascii=False))
 except (ValueError,OSError,subprocess.TimeoutExpired)as e:print(json.dumps({'ok':False,'code':'E_SOURCE_BUILD','error':str(e)},ensure_ascii=False));return 2
 return 0
if __name__=='__main__':raise SystemExit(main())
