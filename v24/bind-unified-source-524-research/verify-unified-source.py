#!/usr/bin/env python3
"""Verify an independent unified Bind 524-source candidate; no writes or setup."""
import argparse,hashlib,json,os,re,stat,sys
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda a:json.dumps(a,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
BASE='4631a1163289a439f4855f8c97ad6a5a76ed867024a265d1d3f2a457e49d5bf7'
ADDED='2767813ea9687dcda13651cb22bc554ac4f5ac0b67d708264001983b833cb479'
FINAL='e8879082a398f007f0be470ea8dfdef9200741cc8c35b0452e9495557430f87a'
MAP='35e960050626e54ccc3e9d4aa670e26e19592e947840e3cd5a39858dbdd7855a'
EXTRA={'bind-native-scalar-next/src/abi64.py':'fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a',
'bind-native-mixed-next/src/mixed_admission.py':'79cdfaad72f00de888b1988261c5e07437b34d3b2c6058a84f8cd70c8558c41b'}
def need(x,msg):
 if not x:raise ValueError(msg)
def capture(p):
 need(p.is_absolute() and p.resolve()==p,'exact absolute source file required')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 ident=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=2*1024*1024,'exact bounded regular file required')
  mode=oct(stat.S_IMODE(a.st_mode));need(mode in ('0o644','0o755'),'unexpected source mode')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(a.st_size+1)
  need(len(b)==a.st_size and ident(a)==ident(os.fstat(fd))==ident(p.lstat()),'source file changed')
  return b,mode
 finally:os.close(fd)
def inventory(root,n):
 need(root.is_absolute() and root.resolve()==root and root.is_dir(),'exact absolute source root')
 out={}
 for p in root.rglob('*'):
  need(not p.is_symlink() and p.resolve()==p,'source alias refused')
  if p.is_dir():continue
  b,mode=capture(p);out[str(p.relative_to(root))]=[H(b),mode]
  need(len(out)<=n,'unexpected source file')
 need(len(out)==n,'source count differs')
 return out
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--indexed-source',type=Path,required=True);p.add_argument('--unified-source',type=Path,required=True);p.add_argument('--child-source-map',type=Path,required=True);a=p.parse_args()
 need(sys.dont_write_bytecode and not sys.flags.optimize,'use Python -B')
 base,new=a.indexed_source,a.unified_source
 need(not base.is_relative_to(new)and not new.is_relative_to(base),'independent source roots required')
 raw,_=capture(a.child_source_map);need(H(raw)==MAP,'exact independently published child source map')
 m=json.loads(raw)['indexed_522'];u=inventory(base,522);v=dict(u)
 need(H(canon(u))==BASE==m['base_sha'],'exact indexed source aggregate')
 for path,h in EXTRA.items():
  need(path not in v,'unexpected preexisting LLVM dependency')
  b,mode=capture(new/path);need(H(b)==h and mode=='0o644','exact public LLVM dependency')
  v[path]=[h,mode]
 need(H(canon(v))==ADDED,'unexpected combined base')
 changes=m['paths_old_new'];need(len(changes)==20,'exact 20-file closure')
 mapping={h.encode():n.encode() for h,n in changes.values()}
 for path,(h,n) in changes.items():
  b,mode=capture(base/path);need(H(b)==h,'exact closure base file '+path)
  b2,m2=capture(new/path);need(H(b2)==n and mode==m2,'exact closure candidate file '+path)
  if path!=m['levels'][0][0]:
   calculated=re.sub(rb'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])',lambda x:mapping.get(x.group(),x.group()),b)
   need(calculated==b2,'only exact known SHA literals may change: '+path)
  v[path]=[n,mode]
 need(inventory(new,524)==v and H(canon(v))==FINAL and inventory(base,522)==u,'full aggregate or source preservation failure')
 return {'ok':True,'source_only':True,'source_files':524,'indexed_base':BASE,'combined_base':ADDED,'unified_source':FINAL,'changed_paths':20,'added_paths':sorted(EXTRA),'toolset_registered':False,'official_install':False,'setup_performed':False,'authority_granted':False}
if __name__=='__main__':
 try:out=main();rc=0
 except Exception as e:out={'ok':False,'code':'E_UNIFIED_SOURCE','error':str(e)};rc=2
 print(json.dumps(out,ensure_ascii=False,indent=2));sys.exit(rc)
