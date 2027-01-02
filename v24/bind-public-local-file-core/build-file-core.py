#!/usr/bin/env python3
"""Fresh build from the exact published file-capable source closure; no old objects."""
import argparse,hashlib,json,os,re,signal,stat,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
MANIFEST_SHA='8b941246ed92c0ae06e28e054e1e5f83e9dd63feacde6787043e111cbaf2d8cb'
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def h(x):return hashlib.sha256(x).hexdigest()
def capture(p,lim):
 p=Path(p).absolute();need(p.resolve(strict=True)==p,'exact non-symlink source path')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and 0<a.st_size<=lim and a.st_nlink==1,'bounded regular source file')
  with os.fdopen(fd,'rb',closefd=False)as f:raw=f.read(lim+1)
  key=lambda z:(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns,z.st_mode,z.st_nlink)
  need(len(raw)==a.st_size and key(a)==key(os.fstat(fd))==key(p.lstat()),'source changed during capture');return raw
 finally:os.close(fd)
def exact_dir(v):
 p=Path(v).absolute();need(p.resolve(strict=True)==p and p.is_dir(),'explicit real directory');return p
def avail(p):
 z=os.statvfs(p);return z.f_bavail*z.f_frsize
def usage(p):
 return sum(z.lstat().st_blocks*512 for z in p.rglob('*') if not z.is_symlink()and z.is_file())
def relative(n):
 need(type(n)is str and re.fullmatch(r'[A-Za-z0-9_./+-]+',n)and not n.startswith('/') and Path(n).as_posix()==n and not any(x in ('','.','..')for x in n.split('/')),'safe exact source relative path')
 return Path(n)
def main(argv):
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 for k in ('repo','directory','cc','cxx'):p.add_argument('--'+k,required=True)
 p.add_argument('--min-free-mib',type=int,default=128);p.add_argument('--max-build-mib',type=int,default=64)
 p.add_argument('--budget-root',help='optional explicit new-build parent for combined disk budget')
 a=p.parse_args(argv)
 repo=exact_dir(a.repo);out=Path(a.directory).absolute();need(out.parent.resolve(strict=True)==out.parent and not out.exists() and not os.path.lexists(out)and not out.is_relative_to(repo),'new build directory outside the public checkout required')
 cc=Path(a.cc).resolve(strict=True);cxx=Path(a.cxx).resolve(strict=True);need(Path(a.cc).is_absolute()and Path(a.cxx).is_absolute(),'explicit absolute local compiler paths required')
 need(16<=a.max_build_mib<=1024 and 0<=a.min_free_mib<=16384,'explicit bounded disk quota')
 mf=capture(HERE/'source-closure.json',1024*1024);need(h(mf)==MANIFEST_SHA,'reviewed source closure changed')
 doc=json.loads(mf);need(doc['schema']=='bind-local-file-core-source-closure-v1'and doc['file_count']==len(doc['files'])==76 and doc['source_bytes']==sum(x['bytes']for x in doc['files']),'exact source closure')
 out.mkdir(mode=0o700);budget=exact_dir(a.budget_root)if a.budget_root else out;need(out.is_relative_to(budget),'new build must be under explicit budget root')
 paths=[];watch=[]
 for row in doc['files']:
  rel=relative(row['target']);source=relative(row['source']);kind=row['source_kind']
  need(kind in ('repo','overlay'),'exact reviewed source kind')
  src=(repo if kind=='repo'else HERE)/source;raw=capture(src,2*1024*1024);need(len(raw)==row['bytes']and h(raw)==row['sha256'],'exact source bytes differ: '+str(rel))
  dst=out/rel;need(dst not in paths,'duplicate source target');paths.append(dst);watch.append((src,row['sha256']))
  dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw)
 floor=a.min_free_mib*1024*1024;limit=a.max_build_mib*1024*1024
 need(min(avail(out),avail(HERE))>=floor and usage(budget)<=limit,'disk quota unavailable before build')
 temp=out/'compile-tmp';temp.mkdir(mode=0o700);env={**ENV,'TMPDIR':str(temp)}
 cmd=['/usr/bin/make','-j1','build/bind-core','CC='+str(cc),'CXX='+str(cxx)];peak=usage(budget)
 with (out/'build.stdout').open('wb')as so,(out/'build.stderr').open('wb')as se:
  proc=subprocess.Popen(cmd,cwd=out,env=env,stdout=so,stderr=se,start_new_session=True)
  while proc.poll()is None:
   size=usage(budget);peak=max(peak,size)
   if min(avail(out),avail(HERE))<floor or size>limit:
    os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=15);raise ValueError('disk quota reached; partial new build retained')
   time.sleep(.5)
  need(proc.returncode==0,'fresh source build refused; see new build logs, retained')
 peak=max(peak,usage(budget));need(peak<=limit and min(avail(out),avail(HERE))>=floor,'disk quota exceeded; no local descriptor granted')
 for row,dst,(src,sha)in zip(doc['files'],paths,watch):
  need(h(capture(dst,2*1024*1024))==sha==h(capture(src,2*1024*1024)),'source changed during actual build')
 core=out/'build/bind-core';raw=capture(core,64*1024*1024);need(raw[:4]==b'\x7fELF' and raw[4:6]==bytes((2,1))and int.from_bytes(raw[18:20],'little')==62,'actual new x86-64 ELF required')
 desc={'schema':'bind-local-file-core-build-v1','source_closure_sha256':MANIFEST_SHA,'source_file_count':76,'core_sha256':h(raw),'core_bytes':len(raw),'compiler':subprocess.check_output([str(cc),'--version'],env=ENV,text=True).splitlines()[0],'cxx':subprocess.check_output([str(cxx),'--version'],env=ENV,text=True).splitlines()[0],'official_equivalence_claimed':False,'authority_granted':False,'native_target_admitted':False,'fresh_source_build':True,'peak_budget_bytes':peak}
 (out/'local-file-build.json').write_text(json.dumps(desc,sort_keys=True,separators=(',',':'))+'\n')
 print(json.dumps({'ok':True,**desc,'core':str(core)},ensure_ascii=False));return 0
if __name__=='__main__':
 try:raise SystemExit(main(sys.argv[1:]))
 except (ValueError,OSError,KeyError,subprocess.SubprocessError)as e:
  print(json.dumps({'ok':False,'code':'E_LOCAL_FILE_BUILD','error':str(e)},ensure_ascii=False));raise SystemExit(1)
