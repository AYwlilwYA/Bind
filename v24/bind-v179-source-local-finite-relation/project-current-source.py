#!/usr/bin/env python3
"""Source-only V179 finite relation overlay of an exact fresh unified public V178 materialization.
Use only after these exact overlay files are committed to the public repository.
No formal install, runtime authority, native/host grant, or automatic Git fetch.
"""
import argparse,hashlib,json,os,pathlib,re,stat,subprocess
a=argparse.ArgumentParser()
for name in ('checkout','base-projection','overlay-commit','directory'):a.add_argument('--'+name,required=True)
v=a.parse_args()
repo=pathlib.Path(v.checkout).resolve(strict=True);base=pathlib.Path(v.base_projection).resolve(strict=True);out=pathlib.Path(v.directory).absolute()
ROOT='bind-public-cli-release-v169-next/'
OVERLAY='v24/bind-v179-source-local-finite-relation/current-v179-source-overlay/'
BASE_COMMIT='cd41da9816d1105ad9183d88aa2b7d6a711685a1'
BASE_TREE='ba53435771cbea2c1f527ecc636f71f5adbd32b7'
BASE_AGG='549c512ce6fbbdb607fdf88f4c3abc4f5ad4a91ec766d6b11e8a892fa0652063'
FINAL_AGG='708fb9deb0a5986edf23bc4c6cd36e8c27cb30c6a9d6fca5276bb938a1f73959'
CLI_OLD='4f7f12c4df0555d16e104d60d124f7a9041517ffa72f08a47bd54f1dfc64d7d8'
CLI_NEW='38edc241cc108ad4bb3069bb00c26f2b636ddd9b3c7f8ca31340f6fe477248fe'
# Exact predecessor, successor, bytes, mode, Git blob. No other change.
ROWS={
'bind': (CLI_OLD, CLI_NEW, 306966, '0o755', 'a5a7c4c77cf7beaf3fa95d7fb23107f9f7dd8b6e'),
'source_local_workspace.py': ('7f4556642575d2cb3dacb2ee4bb0dbb009a21e08035c8b68a58e25507caeeeb0','ca5c348971dcedcb252aa1bbf26aff71157a80aa37ae5d2ab27c4bae4f6fc8c4',58197,'0o644','26833c26dbb54bc55036b9f787cbb366d20ededb'),
'source_local_relation.py': (None,'d9e3a06813c3dc86f9d765e8e2e32f3d76ab6904613e84fc057e488ffc5c4932',9043,'0o644','6acf79598056840a53a8d25b1250b5585ea8203f'),
'project_quickstart.py': ('0fc2f03b5657078b1cc1ba795cf449c8ed608cb7274d8dc1746dddeb4d56afb3','a6289cf6989ab2ccee6edad27ead00af5cea66fdbf14542abbfdb83ab6e38bd4',77123,'0o644','982a6fbc4f6830805d0f00fe083a99d13df986f8'),
'ordinary_readable_run.py': ('5c3c47d195b4b66ddc927df8e6af4d934ea07377d10f416e4d7a6d73978ead4d','045b4dba0b3ea6758f363024abaf2ae925b96e92890a08a5a3598da38649b4b3',11845,'0o644','d8b20cdfc77045d3e43fc77e468eced37a723a0a'),
'studio.py': ('9b3b0b43124d3d1394b1670a06e0707919c8f03158d90676c6dc71049f4c2d96','6b0106a37aa2dca5bb496ba1e2b22ad169190f97de728445220a7130afd25c0c',139604,'0o644','a8a7f0403a02aafc884d44a0a861868351b891b5'),
}
LIBS={'Bind.Data.Index@1.json':'298133fa76d3f65a1f49274ba3070fc72e15643ca2154e68b2708d3625b5a2ab','Bind.Data.MapPatch@1.json':'0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9'}
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def H(b):return hashlib.sha256(b).hexdigest()
def C(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def cap(p,limit=8*1024*1024):
 s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode)and s.st_nlink==1 and 0<s.st_size<=limit,'bounded exact regular source file '+str(p))
 b=p.read_bytes();t=p.lstat();need((s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns,t.st_mode),'source changed during capture')
 return b
def inv(d):
 t={}
 for p in d.rglob('*'):
  need(p.resolve()==p and not p.is_symlink(),'source projection contains symlink')
  if p.is_dir():continue
  b=cap(p);mode=oct(stat.S_IMODE(p.stat().st_mode));need(mode in ('0o644','0o755'),'source mode differs')
  t[p.relative_to(d).as_posix()]={'sha256':H(b),'bytes':len(b),'mode':mode}
 return t
def aggregate(t):return H(C({k:[v['sha256'],v['mode']]for k,v in t.items()}))
def git(*args,limit=4*1024*1024):
 env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1'}
 p=subprocess.run(['git','-C',str(repo),*args],env=env,capture_output=True,timeout=60)
 need(p.returncode==0 and len(p.stdout)<=limit,'local Git object missing or differs: '+str(args[:2]))
 return p.stdout
g=repo/'.git'
need(g.is_dir()and g.resolve()==g and (g/'objects').is_dir()and (g/'objects').resolve()==g/'objects' and not (g/'shallow').exists() and not list((g/'objects/pack').glob('*.promisor')),'complete ordinary public Git clone required')
env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0'}
q=subprocess.run(['git','-C',str(repo),'config','--local','--get-regexp','^(extensions[.]partialclone|remote[.].*[.]promisor)$'],env=env,capture_output=True,timeout=30)
need(q.returncode==1 and not q.stdout,'partial clone not admitted')
commit=v.overlay_commit;need(re.fullmatch('[0-9a-f]{40}',commit)is not None,'exact published V179 commit SHA required')
need(git('rev-parse',BASE_COMMIT+'^{tree}',limit=128).decode().strip()==BASE_TREE,'exact previous public source identity')
need(git('rev-parse',commit+'^{commit}',limit=128).decode().strip()==commit,'exact new public commit required')
git('merge-base','--is-ancestor',BASE_COMMIT,commit,limit=128)
tree=git('rev-parse',commit+'^{tree}',limit=128).decode().strip()
need(not out.is_relative_to(base) and not base.is_relative_to(out) and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh independent output')
r=json.loads(cap(base/'source-learning-v178.json',65536))
need(r.get('schema')=='bind-public-v178-unified-source-local-overlay-v1' and r.get('overlay_public_commit')==BASE_COMMIT and r.get('overlay_public_tree')==BASE_TREE and r.get('source_files')==515 and r.get('source_aggregate_sha256')==BASE_AGG and r.get('cli_sha256')==CLI_OLD and r.get('core_builder_inputs_unchanged')==97 and r.get('public_libraries')==LIBS and r.get('installation_verified')is False and r.get('authority_granted')is False and r.get('host_granted')is False and r.get('native_admitted')is False and r.get('official_equivalence_claimed')is False,'exact original V178 source learning projection required')
src=base/'source';old=inv(src);need(len(old)==515 and sum(x['bytes']for x in old.values())==7962210 and aggregate(old)==BASE_AGG,'fresh unchanged V178 source required; rerun original projector in new directory if source has caches')
new=dict(old);blobs={};records=[]
for name,(prior,h,n,mode,expected_oid)in ROWS.items():
 key=ROOT+name;need((old[key]['sha256']if key in old else None)==prior and (key not in old or old[key]['mode']==mode),'exact predecessor source differs')
 p=OVERLAY+name
 raw=git('ls-tree','-z',commit,'--',p,limit=8192)
 m=re.fullmatch(b'(100644|100755) blob ([0-9a-f]{40})\t'+re.escape(p.encode())+b'\0',raw)
 need(m is not None,'exact overlay blob not present in published commit: '+p)
 gm,oid=m.group(1).decode(),m.group(2).decode();need(gm==('100755'if mode=='0o755'else'100644') and oid==expected_oid,'overlay executable mode or Git blob identity differs')
 b=git('cat-file','blob',oid,limit=n)
 need(len(b)==n and H(b)==h and hashlib.sha1(b'blob '+str(n).encode()+b'\0'+b).hexdigest()==oid,'exact Git blob SHA/bytes differ')
 blobs[key]=b;new[key]={'sha256':h,'bytes':n,'mode':mode};records.append({'source':name,'public_path':p,'blob':oid,'old_sha256':prior,**new[key]})
need(len(new)==516 and sum(x['bytes']for x in new.values())==7973681 and aggregate(new)==FINAL_AGG,'exact reviewed V179 source tree differs')
library_bytes={}
for n,h in LIBS.items():
 b=cap(base/'work/libraries'/n,1024*1024);need(H(b)==h,'exact prior public library changed');library_bytes[n]=b
out.mkdir(exist_ok=False);dest=out/'source';dest.mkdir()
for key,row in sorted(new.items()):
 b=blobs[key]if key in blobs else cap(src/key)
 need(len(b)==row['bytes']and H(b)==row['sha256'],'original source changed before write')
 p=dest/key;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb')as f:f.write(b)
 p.chmod(int(row['mode'],8))
need(inv(dest)==new and inv(src)==old,'exact final and original source inventories required')
libdir=out/'work/libraries';libdir.mkdir(parents=True)
for n,b in library_bytes.items():
 with (libdir/n).open('xb')as f:f.write(b)
receipt={'schema':'bind-public-v179-source-local-finite-relation-overlay-v1','base_public_commit':BASE_COMMIT,'overlay_public_commit':commit,'overlay_public_tree':tree,'source_files':516,'source_aggregate_sha256':FINAL_AGG,'cli_sha256':CLI_NEW,'core_builder_inputs_unchanged':97,'public_libraries':LIBS,'overlay_rows':records,'source_local_only':True,'official_equivalence_claimed':False,'installation_verified':False,'authority_granted':False,'host_granted':False,'native_admitted':False}
(out/'source-learning-v179.json').write_bytes(C(receipt)+b'\n')
print(json.dumps(receipt,indent=2))
