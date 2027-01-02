#!/usr/bin/env python3
"""Project the exact public V183 520-source baseline to the combined 521-source candidate.
No formal installation, approval, host grant, build, core/attestation or Store copying.
"""
import argparse,hashlib,json,os,stat
from pathlib import Path as P

OLD_AGG='8b6c9105854b21498f94b0a8047b39b6aaba1aa8d0f825613d4cfa003b99566c'
NEW_AGG='09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345'
OLD_CLI='92ce8fea2ee766b4704de884f411bcef20690e5d35a48d7e89295507f5e8af68'
NEW_CLI='0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd'
NEW_HELPER='b789f53148d31a2f0c402bcd09e6154ef90aa2fbb0e495a9983a618bbc6fedb9'
NEW_STUDIO='7bb5dfcf3094375b94b13b67be08041e86667347965fd53a3ca4ffa5d202cba5'
MAP_SHA='706d038a28979e8007024df201ffd3924222e02ea23c8426951f5599c73f20d7'
ROOT='bind-public-cli-release-v169-next/'
FILES={'bind','ordinary_readable_run.py','project_quickstart.py','source_local_workspace.py','source_local_dependency.py','studio.py'}
LIBS={'Bind.Data.Index@1.json':'298133fa76d3f65a1f49274ba3070fc72e15643ca2154e68b2708d3625b5a2ab',
      'Bind.Data.MapPatch@1.json':'0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9'}

def need(x,why):
 if not x:raise SystemExit('E_PIN: '+why)

def H(b):return hashlib.sha256(b).hexdigest()
def C(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def capture(p,limit=8*1024*1024):
 st=p.lstat()
 need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=limit,'exact original source file '+str(p))
 b=p.read_bytes();t=p.lstat();key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
 need(key(st)==key(t) and len(b)==st.st_size,'source changed during read')
 return b,oct(stat.S_IMODE(st.st_mode))
def inventory(root):
 m={}
 for p in root.rglob('*'):
  need(p.resolve()==p and not p.is_symlink(),'source tree symlink')
  if p.is_dir():continue
  b,mode=capture(p);need(mode in ('0o644','0o755'),'unexpected file mode')
  m[p.relative_to(root).as_posix()]={'sha256':H(b),'bytes':len(b),'mode':mode}
  need(len(m)<=2048 and sum(z['bytes'] for z in m.values())<=64*1024*1024,'bounded source inventory')
 return m
def agg(m):return H(C({n:[r['sha256'],r['mode']] for n,r in m.items()}))
def main():
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('--base-projection',required=True,type=P)
 a.add_argument('--directory',required=True,type=P)
 v=a.parse_args();base=v.base_projection.absolute();out=v.directory.absolute();here=P(__file__).resolve().parent
 need(base.resolve()==base and out.parent.resolve()==out.parent and not os.path.lexists(out),'new exact output directory required')
 need(not out.is_relative_to(base) and not base.is_relative_to(out) and not out.is_relative_to(here) and not here.is_relative_to(out),'separate original, overlay and output roots')
 src=base/'source';need(src.resolve()==src and src.is_dir(),'original source projection absent')
 old=inventory(src)
 need(len(old)==520 and agg(old)==OLD_AGG and sum(r['bytes'] for r in old.values())==8019895,'exact original V183 520-source inventory required; do not use the dualguard successor or an asset-augmented tree')
 need(old[ROOT+'bind']['sha256']==OLD_CLI,'exact V183 original CLI')
 m,mode=capture(here/'source-overlay-manifest.json',65536);need(H(m)==MAP_SHA and mode=='0o644','exact published six-row source manifest')
 rows=json.loads(m);need(type(rows)is list and len(rows)==6,'exact six overlay rows')
 need({p.name for p in (here/'source-overlay').iterdir()}==FILES,'exact six packaged overlay files')
 new=dict(old);changed={};recorded=[]
 for row in rows:
  need(type(row)is dict and set(row)=={'relative_path','old_sha256','new_sha256','bytes','mode','git_blob'},'exact overlay row shape')
  k=row['relative_path']
  need(type(k)is str and k in {ROOT+n for n in FILES} and k not in changed,'exact unique overlay target')
  n=k.removeprefix(ROOT)
  need(row['mode']==('0o755'if n=='bind'else'0o644'),'exact overlay mode')
  if n=='source_local_dependency.py':
   need(row['old_sha256']is None and k not in old and not os.path.lexists(src/k),'new dependency component only')
  else:
   need(k in old and old[k]['sha256']==row['old_sha256'] and old[k]['mode']==row['mode'],'original exact replaced component')
  b,bmode=capture(here/'source-overlay'/n)
  need(H(b)==row['new_sha256'] and len(b)==row['bytes'] and bmode==row['mode'] and blob(b)==row['git_blob'],'exact overlay blob/bytes/mode')
  changed[k]=b;recorded.append(row)
  new[k]={'sha256':row['new_sha256'],'bytes':row['bytes'],'mode':row['mode']}
 need(set(changed)=={ROOT+n for n in FILES},'complete six overlay targets')
 need(len(new)==521 and sum(r['bytes']for r in new.values())==8026913 and agg(new)==NEW_AGG,'exact combined source inventory required')
 need(new[ROOT+'bind']['sha256']==NEW_CLI and new[ROOT+'ordinary_readable_run.py']['sha256']==NEW_HELPER and new[ROOT+'studio.py']['sha256']==NEW_STUDIO,'exact combined CLI, readable helper and Studio identities')
 need(changed[ROOT+'bind'].count(NEW_HELPER.encode())==2 and changed[ROOT+'studio.py'].count(NEW_CLI.encode())==1,'exact current helper and Studio binding')
 libs={}
 for n,h in LIBS.items():
  b,bmode=capture(base/'work/libraries'/n);need(H(b)==h and bmode=='0o644','exact two public library bytes');libs[n]=b
 # Exclusive fresh projection. No overwrite/rewrite of the original. Only
 # the reviewed source inventory and two public libraries are copied.
 out.mkdir(mode=0o700);dest=out/'source';dest.mkdir()
 for k,r in sorted(new.items()):
  b=changed[k]if k in changed else capture(src/k)[0]
  need(H(b)==r['sha256'] and len(b)==r['bytes'],'source changed before copy')
  q=dest/k;q.parent.mkdir(parents=True,exist_ok=True)
  with q.open('xb')as f:f.write(b)
  q.chmod(int(r['mode'],8))
 need(inventory(dest)==new and inventory(src)==old,'final/original source inventory mismatch')
 ld=out/'work/libraries';ld.mkdir(parents=True)
 for n,b in libs.items():
  q=ld/n
  with q.open('xb')as f:f.write(b)
  q.chmod(0o644)
  need(capture(q)==(b,'0o644') and capture(base/'work/libraries'/n)==(b,'0o644'),'exact final/original library bytes')
 need(capture(here/'source-overlay-manifest.json',65536)==(m,mode),'overlay manifest changed')
 for k,b in changed.items():need(capture(here/'source-overlay'/k.removeprefix(ROOT))==(b,new[k]['mode']),'overlay source changed')
 result={'schema':'bind-v183-combined-affected-source-projection-v1','source_files':521,'source_bytes':8026913,'source_aggregate_sha256':NEW_AGG,'cli_sha256':NEW_CLI,'original_source_aggregate_sha256':OLD_AGG,'source_overlay_manifest_sha256':MAP_SHA,'overlay_rows':recorded,'ordinary_readable_run_helper_sha256':NEW_HELPER,'studio_sha256':NEW_STUDIO,'core_builder_inputs_unchanged':97,'public_libraries':LIBS,'source_local_only':True,'official_equivalence_claimed':False,'installation_verified':False,'authority_granted':False,'host_granted':False,'native_admitted':False}
 with (out/'source-learning-v183-combined.json').open('xb')as f:f.write(C(result)+b'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
