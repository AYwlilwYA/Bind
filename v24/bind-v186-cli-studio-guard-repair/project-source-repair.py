#!/usr/bin/env python3
"""Project exact V183 source-learning files into a new source-only directory.
Only tight SHA binding of ordinary readable-run helper and Studio CLI changes. No formal
installation, new authorization, host grant, core build or C-adapter migration.
"""
import argparse,hashlib,json,os,pathlib,stat
P=pathlib.Path
OLD_AGG='8b6c9105854b21498f94b0a8047b39b6aaba1aa8d0f825613d4cfa003b99566c'
NEW_AGG='8bfcd561c34f1a7af46ec08b5d2d307c54df524c36f8fa22c3af3c904661dd6f'
OLD_CLI='92ce8fea2ee766b4704de884f411bcef20690e5d35a48d7e89295507f5e8af68'
NEW_CLI='8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f'
HELPER='3b782afe0e86ab62943711a5a673aa469d682afc1d8718536e4b0f8547c69caa'
OLD_HELPER='f92e81ab185cc0e8df174f7ab479cd9dc0d525ba67199b35636e7c67d309629f'
CLI='bind-public-cli-release-v169-next/bind'
STUDIO='bind-public-cli-release-v169-next/studio.py'
OLD_STUDIO='1bebe2a009b1e4d6a92772ced4e46e0a9024cb67ac0a4135fdf09994c7803c3c'
NEW_STUDIO='839c3cad0c041e8470efe6b256c5455bc95c9ae16cad71ed457a3abccb2e1090'
LIBS={'Bind.Data.Index@1.json':'298133fa76d3f65a1f49274ba3070fc72e15643ca2154e68b2708d3625b5a2ab','Bind.Data.MapPatch@1.json':'0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9'}
def need(x,why):
 if not x:raise SystemExit('E_PIN: '+why)
def H(b):return hashlib.sha256(b).hexdigest()
def C(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def capture(p):
 st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=8*1024*1024,'exact original source file '+str(p));b=p.read_bytes();t=p.lstat();key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
 need(key(st)==key(t) and len(b)==st.st_size,'source changed during read');return b,oct(stat.S_IMODE(st.st_mode))
def inventory(root):
 m={}
 for p in root.rglob('*'):
  need(p.resolve()==p and not p.is_symlink(),'source tree symlink')
  if p.is_dir():continue
  b,mode=capture(p);need(mode in ('0o644','0o755'),'unexpected file mode');m[str(p.relative_to(root))]={'sha256':H(b),'bytes':len(b),'mode':mode}
 return m
def agg(m):return H(C({n:[r['sha256'],r['mode']] for n,r in m.items()}))
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--base-projection',required=True,type=P);a.add_argument('--directory',required=True,type=P);v=a.parse_args()
 base=v.base_projection.absolute();out=v.directory.absolute();here=P(__file__).resolve().parent
 need(base.resolve()==base and out.parent.resolve()==out.parent and not os.path.lexists(out),'new exact output directory required')
 need(not out.is_relative_to(base) and not base.is_relative_to(out),'separate original and output root')
 src=base/'source';need(src.resolve()==src and src.is_dir(),'original source projection absent')
 old=inventory(src);need(len(old)==520 and agg(old)==OLD_AGG and sum(r['bytes']for r in old.values())==8019895,'exact V183 public source inventory required')
 ob,om=capture(src/CLI);nb,nm=capture(here/'source-overlay/bind');hb,_=capture(src/'bind-public-cli-release-v169-next/ordinary_readable_run.py')
 need(H(ob)==OLD_CLI and H(nb)==NEW_CLI and H(hb)==HELPER and om==nm=='0o755' and ob.count(OLD_HELPER.encode())==2 and ob.replace(OLD_HELPER.encode(),HELPER.encode())==nb,'exact two SHA binding correction only')
 oldstudio,osm=capture(src/STUDIO);newstudio,nsm=capture(here/'source-overlay/studio.py')
 need(H(oldstudio)==OLD_STUDIO and H(newstudio)==NEW_STUDIO and osm==nsm=='0o644' and oldstudio.count(OLD_CLI.encode())==1 and oldstudio.replace(OLD_CLI.encode(),NEW_CLI.encode())==newstudio,'exact Studio CLI identity binding correction only')
 new=dict(old);new[CLI]={'sha256':NEW_CLI,'bytes':len(nb),'mode':nm};new[STUDIO]={'sha256':NEW_STUDIO,'bytes':len(newstudio),'mode':nsm};need(agg(new)==NEW_AGG,'reviewed new source aggregate differs')
 # Verify independent library inputs; no copy of authority, attestation or core.
 libs={}
 for n,h in LIBS.items():
  b,m=capture(base/'work/libraries'/n);need(H(b)==h and m=='0o644','exact known library bytes');libs[n]=b
 out.mkdir(mode=0o700);dest=out/'source';dest.mkdir()
 for k,r in sorted(new.items()):
  b=nb if k==CLI else newstudio if k==STUDIO else capture(src/k)[0];need(H(b)==r['sha256'],'source changed before copy')
  p=dest/k;p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb')as f:f.write(b)
  p.chmod(int(r['mode'],8))
 need(inventory(dest)==new and inventory(src)==old,'final/original inventory mismatch')
 ld=out/'work/libraries';ld.mkdir(parents=True)
 for n,b in libs.items():
  with (ld/n).open('xb')as f:f.write(b)
 result={'schema':'bind-v183-cli-studio-guard-source-repair-v1','source_files':520,'source_aggregate_sha256':NEW_AGG,'cli_sha256':NEW_CLI,'original_source_aggregate_sha256':OLD_AGG,'ordinary_readable_run_helper_sha256':HELPER,'studio_sha256':NEW_STUDIO,'official_equivalence_claimed':False,'installation_verified':False,'authority_granted':False,'host_granted':False,'native_admitted':False,'public_libraries':LIBS}
 (out/'source-learning-cli-studio-repair.json').write_bytes(C(result)+b'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
