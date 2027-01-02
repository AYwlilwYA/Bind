#!/usr/bin/env python3
"""Read-only exact current-flow+LLVM source research verifier; no setup or writes."""
import argparse,hashlib,json,os,stat,subprocess,sys
from pathlib import Path
ANCHOR='d82bd86eb7385ccc7fc840f7dc5143429f165123'
BASE='be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3'
CANDIDATE='965414b11a43cdea7e34d6a286266522f31d205530e197a5777696c503240970'
EXTRA={'bind-native-scalar-next/src/abi64.py':('fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a','36a2523e9339c30b773f971d015bffb53152504a',774),
       'bind-native-mixed-next/src/mixed_admission.py':('79cdfaad72f00de888b1988261c5e07437b34d3b2c6058a84f8cd70c8558c41b','872b3947bb25f2f2cb01a09a1421e511f362cf28',10695)}
H=lambda b:hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def exact(p):
 need(p.is_absolute()and p.resolve()==p,'exact absolute path required');return p
def sep(a,b):need(not a.is_relative_to(b)and not b.is_relative_to(a),'independent source roots required')
def capture(p):
 exact(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 ident=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=2*1024*1024,'exact bounded regular file')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(a.st_size+1)
  need(len(b)==a.st_size and ident(a)==ident(os.fstat(fd))==ident(p.lstat()),'source file changed')
  mode=oct(stat.S_IMODE(a.st_mode));need(mode in ('0o644','0o755'),'exact source file mode')
  return b,mode
 finally:os.close(fd)
def inventory(root,n):
 need(exact(root).is_dir(),'exact source directory');rows={};size=0
 for p in root.rglob('*'):
  need(p.resolve()==p and not p.is_symlink(),'source alias refused')
  if p.is_dir():continue
  data,mode=capture(p);rows[p.relative_to(root).as_posix()]=[H(data),mode];size+=len(data)
  need(len(rows)<=n,'unexpected extra source')
 need(len(rows)==n,'source count differs');return rows,size
def git(repo,*args):
 env={k:v for k,v in os.environ.items()if not k.startswith('GIT_')}
 env.update(GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
 r=subprocess.run(['git','-C',str(repo),*args],env=env,capture_output=True,timeout=30)
 need(r.returncode==0 and len(r.stdout)<=2*1024*1024,'exact public Git object unavailable');return r.stdout
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--checkout',required=True,type=Path);p.add_argument('--base-source',required=True,type=Path);p.add_argument('--candidate-source',required=True,type=Path);a=p.parse_args()
 need(sys.dont_write_bytecode and not sys.flags.optimize,'use Python -B with assertions enabled')
 repo,base,new=map(exact,(a.checkout,a.base_source,a.candidate_source));need(base.name=='source'and base.parent.name=='tool','original current-flow source layout')
 sep(new,base.parent.parent);sep(new,repo)
 a0,size=inventory(base,522);need(size==8050977 and H(canon(a0))==BASE,'exact original public522 aggregate required')
 want=dict(a0);added={}
 for path,(sha,blob,n)in EXTRA.items():
  pub='v24/'+path;b=git(repo,'show',ANCHOR+':'+pub)
  need(git(repo,'rev-parse',ANCHOR+':'+pub).decode().strip()==blob and H(b)==sha and len(b)==n and capture(repo/pub)==(b,'0o644'),'exact public additional LLVM component')
  need(path not in want,'original should not contain new component')
  want[path]=[sha,'0o644'];added[path]={'sha256':sha,'bytes':n,'public_blob':blob}
 got,total=inventory(new,524)
 need(got==want and H(canon(got))==CANDIDATE and total==8062446,'exact new independent LLVM source identity')
 need(inventory(base,522)==(a0,size),'original source changed')
 return {'ok':True,'source_only':True,'source_files':524,'old_aggregate':BASE,'new_aggregate':CANDIDATE,'added_exact_public_paths':added,'public_anchor':ANCHOR,'toolset_registered':False,'official_install':False,'authority_granted':False,'setup_performed':False}
if __name__=='__main__':
 try:out=main();rc=0
 except Exception as e:out={'ok':False,'code':'E_LLVM_SOURCE_PROJECTION','error':str(e)};rc=2
 print(json.dumps(out,indent=2,ensure_ascii=False));sys.exit(rc)
