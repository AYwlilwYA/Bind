#!/usr/bin/env python3
"""Source-built independent Wave1 IR-only checker, exact local pinned build.
No historical verifier binary, lower(), source parser or evaluator used.
"""
import argparse,hashlib,json,os,pathlib,shlex,subprocess,sys
LOCK_SHA='d36bfe2abd23f18d1d1e5334c6376c4cddb15296678ed44b45470d60aa771712'
class Refusal(ValueError):pass
def need(x,msg):
 if not x:raise Refusal(msg)
def fileh(p):
 p=pathlib.Path(p);z=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):z.update(b)
 return z.hexdigest()
def pinfo(p):
 p=pathlib.Path(p);return {'resolved':str(p.resolve()),'sha256':fileh(p)}
def load(here):
 f=here/'build-lock.json';need(f.is_file()and fileh(f)==LOCK_SHA,'exact source verifier build lock differs')
 x=json.loads(f.read_text());need(x['schema']=='bind-wave1-source-independent-ir-checker-build-lock-v1','unknown source verifier build lock')
 return x
def verify(here,lock):
 for p,v in lock['source_sha256'].items():
  q=here/p;need(q.is_file()and not q.is_symlink()and fileh(q)==v,'exact original checker/build source file differs: '+p)
 sysfiles={**lock['toolchain'],**lock['system_link_inputs']}
 for row in lock['compilation_dependencies'].values():
  for p,v in row['system'].items():
   need(p not in sysfiles or sysfiles[p]==v,'conflicting exact compiler dependency pin');sysfiles[p]=v
 for p,v in sysfiles.items():need(pathlib.Path(p).is_file()and pinfo(p)==v,'exact supported GCC14/system dependency differs: '+p)
 return len(sysfiles)
def build(here,work):
 here=pathlib.Path(here);work=pathlib.Path(work);lock=load(here);count=verify(here,lock)
 need(work.parent.is_dir()and not os.path.lexists(work),'new private verifier build directory required')
 work.mkdir();(work/'build').mkdir();(work/'src').mkdir();(work/'include').mkdir()
 for p,v in lock['source_sha256'].items():
  b=(here/p).read_bytes();need(hashlib.sha256(b).hexdigest()==v,'source changed during build copy');(work/p).write_bytes(b)
 env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','LANG':'C.UTF-8','HOME':str(work),'TZ':'UTC','TMPDIR':str(work/'build')}
 def command(argv):
  try:r=subprocess.run(list(map(str,argv)),cwd=work,env=env,capture_output=True,text=True,timeout=120)
  except subprocess.TimeoutExpired as e:raise Refusal('actual source checker build deadline')from e
  need(len(r.stdout)<=4*1024*1024 and len(r.stderr)<=4*1024*1024,'bounded actual build tool output')
  need(r.returncode==0,'actual source checker build refused: '+r.stderr[-3000:]);return {'argv':argv,'stdout':r.stdout,'stderr':r.stderr,'exit_code':r.returncode}
 compile=[]
 for name in lock['units']:
  o='build/'+name+'.o';d='build/'+name+'.d'
  r=command([lock['compiler'],*lock['flags'],'-MD','-MF',d,'-c','src/'+name+'.cpp','-o',o])
  files=shlex.split((work/d).read_text().replace('\\\n',' ').split(':',1)[1]);actual={'local':{},'system':{}}
  for p in files:
   q=pathlib.Path(p)
   if q.is_absolute():actual['system'][p]=pinfo(q)
   else:
    need(p in lock['source_sha256'],'unlocked local source checker header: '+p)
    actual['local'][p]=fileh(work/q)
  need(actual==lock['compilation_dependencies'][name],'actual compiler include dependency set/hash differs: '+name)
  need(fileh(work/o)==lock['object_sha256'][name],'exact source checker object differs: '+name)
  compile.append({'unit':name,'object_sha256':fileh(work/o),'dependency_proof_sha256':hashlib.sha256(json.dumps(actual,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'actual_compiler':r})
 link=command([lock['compiler'],'-Wl,-t',*['build/'+n+'.o'for n in lock['units']],'-o','build/checker'])
 need(link['stdout'].splitlines()==lock['exact_link_trace'],'actual exact independent checker linker input order differs')
 checker=work/'build/checker';need(checker.is_file()and fileh(checker)==lock['expected_checker_sha256'],'source-built checker exact bytes differ')
 verify(here,lock);need(all(fileh(work/p)==v for p,v in lock['source_sha256'].items()),'source checker local build sources changed')
 receipt={'schema':'bind-wave1-source-built-independent-checker-receipt-v1','build_lock_sha256':LOCK_SHA,'source_sha256':lock['source_sha256'],'actual_object_sha256':lock['object_sha256'],'actual_checker_sha256':fileh(checker),'actual_compiles':compile,'actual_link':link,'checked_system_dependencies':count,'historical_verifier_binary_required':False,'source_scope':'original delivered Wave1 independent pure IR loader and JSON, new minimal check-ir launcher; not historical closure-extended binary'}
 (work/'build/receipt.json').write_text(json.dumps(receipt,sort_keys=True,separators=(',',':'))+'\n')
 return checker,receipt
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',type=pathlib.Path,required=True);x=a.parse_args()
 try:p,r=build(pathlib.Path(__file__).resolve().parent,x.output.absolute());print(json.dumps({'ok':True,'checker':str(p),**r}))
 except (Refusal,OSError,KeyError,ValueError)as e:print(json.dumps({'ok':False,'code':'E_ENGINE','error':str(e)}));raise SystemExit(1)
