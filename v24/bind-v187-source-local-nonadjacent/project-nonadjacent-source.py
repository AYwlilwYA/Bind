#!/usr/bin/env python3
"""Exact source-only overlay for the bounded detached nonadjacent proposal. No install or authority."""
import argparse,hashlib,json,os,pathlib,stat
P=pathlib.Path;here=P(__file__).resolve().parent
MAP_SHA='93e3eb2e77ed5a8b534fcc7ca456aa4a371f7d275fa15c465efd31e373274b46'
LIBS={'Bind.Data.Index@1.json':'298133fa76d3f65a1f49274ba3070fc72e15643ca2154e68b2708d3625b5a2ab','Bind.Data.MapPatch@1.json':'0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9'}
def need(x,why):
 if not x:raise SystemExit('E_PIN: '+why)
def H(b):return hashlib.sha256(b).hexdigest()
def C(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def capture(p):
 st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode)and st.st_nlink==1 and 0<st.st_size<=8*1024*1024,'exact regular single link input')
 b=p.read_bytes();t=p.lstat();key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
 need(key(st)==key(t)and len(b)==st.st_size,'source changed during read')
 m=oct(stat.S_IMODE(st.st_mode));need(m in ('0o644','0o755'),'expected regular source mode');return b,m
def inventory(root):
 m={}
 for p in root.rglob('*'):
  need(p.resolve()==p and not p.is_symlink(),'no source symlinks')
  if p.is_dir():continue
  b,mode=capture(p);m[str(p.relative_to(root))]={'sha256':H(b),'bytes':len(b),'mode':mode}
 return m
def agg(m):return H(C({n:[r['sha256'],r['mode']]for n,r in m.items()}))
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--repo',required=True,type=P);a.add_argument('--base-projection',required=True,type=P);a.add_argument('--directory',required=True,type=P);v=a.parse_args()
 repo,base,out=map(lambda p:p.absolute(),(v.repo,v.base_projection,v.directory))
 need(repo.resolve()==repo and base.resolve()==base and out.parent.resolve()==out.parent and not os.path.lexists(out),'exact new directory')
 need(not out.is_relative_to(base)and not base.is_relative_to(out)and not out.is_relative_to(repo)and not repo.is_relative_to(out),'separate output')
 mb,_=capture(here/'SOURCE-MAP.json');need(H(mb)==MAP_SHA,'exact source provenance map');m=json.loads(mb)
 src=base/'source';need(src.resolve()==src and src.is_dir(),'original V183 source projection')
 old=inventory(src);need(len(old)==m['base_source_files']==520 and agg(old)==m['base_aggregate_sha256'] and sum(x['bytes']for x in old.values())==8019895,'exact original V183 source inventory')
 new=dict(old);overlay={}
 for n,r in m['overlay'].items():
  k='bind-public-cli-release-v169-next/'+n
  need((old.get(k)or {}).get('sha256')==r['old_sha256'],'exact old component identity')
  b,mode=capture(repo/r['source'] if n=='bounded_nonadjacent_call_swap.py'else here/r['source'])
  need(H(b)==r['sha256'] and mode==r['mode']and len(b)==r['bytes'],'exact new source component')
  overlay[k]=b;new[k]={j:r[j]for j in ('sha256','bytes','mode')}
 need(len(new)==m['target_source_files']==521 and agg(new)==m['target_aggregate_sha256'],'exact reviewed aggregate')
 libs={}
 for n,h in LIBS.items():
  b,mode=capture(base/'work/libraries'/n);need(H(b)==h and mode=='0o644','exact public library input');libs[n]=b
 out.mkdir(mode=0o700);d=out/'source';d.mkdir()
 for k,r in sorted(new.items()):
  b=overlay[k]if k in overlay else capture(src/k)[0];need(H(b)==r['sha256'],'source changed before copy')
  p=d/k;p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb')as f:f.write(b)
  p.chmod(int(r['mode'],8))
 need(inventory(d)==new and inventory(src)==old,'exact final and original inventories')
 ld=out/'work/libraries';ld.mkdir(parents=True)
 for n,b in libs.items():
  with(ld/n).open('xb')as f:f.write(b)
 result={'ok':True,'source_files':521,'source_aggregate_sha256':agg(new),'cli_sha256':new['bind-public-cli-release-v169-next/bind']['sha256'],'official_equivalence_claimed':False,'installation_verified':False,'authority_granted':False,'production_commit_admitted':False,'scope':'detached source-local CLI only; no Studio claim'}
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
