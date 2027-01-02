#!/usr/bin/env python3
"""Source-only cumulative V183 explicit reviewed order commit and WAL readonly overlay of exact public V181 proposal projection.
Use only after these exact overlay files are committed to the public repository.
No formal install, runtime authority, native/host grant, or automatic Git fetch.
"""
import argparse,hashlib,json,os,pathlib,re,stat,subprocess
a=argparse.ArgumentParser()
for name in ('checkout','base-projection','overlay-commit','directory'):a.add_argument('--'+name,required=True)
v=a.parse_args()
repo=pathlib.Path(v.checkout).resolve(strict=True);base=pathlib.Path(v.base_projection).resolve(strict=True);out=pathlib.Path(v.directory).absolute()
ROOT='bind-public-cli-release-v169-next/'
OVERLAY='v24/bind-v183-source-local-reviewed-order-commit/current-v183-source-overlay/'
BASE_COMMIT='493b6d21dfe06e77cfe68ab4c36b7d9b9e210d0d'
BASE_TREE='14488110c09dee59c585e22715189be64410f130'
BASE_AGG='dc275a456fabff327bbc02961da7ba7eba7e1e6e0d54d19b08c18e9610957dde'
FINAL_AGG='8b6c9105854b21498f94b0a8047b39b6aaba1aa8d0f825613d4cfa003b99566c'
CLI_OLD='a4595a6b74f96d6fa5af6a3f300d24106aae69841f7536b4c00a06a4ac391091'
CLI_NEW='92ce8fea2ee766b4704de884f411bcef20690e5d35a48d7e89295507f5e8af68'
# Exact predecessor, successor, bytes, mode, Git blob. No other change.
ROWS={
'bind': ('a4595a6b74f96d6fa5af6a3f300d24106aae69841f7536b4c00a06a4ac391091', '92ce8fea2ee766b4704de884f411bcef20690e5d35a48d7e89295507f5e8af68', 306966, '0o755', 'a0543edd3675cbe782ab12c58b805b200b94cec0'),
'ordinary_readable_run.py': ('770ddd5a5f14e67e3635f1e74c2aadda92ca87b78bd3f987b5fe5e02544861a6', '3b782afe0e86ab62943711a5a673aa469d682afc1d8718536e4b0f8547c69caa', 11845, '0o644', '388fe7336003f06e66ed0a8a5c20bf24a5bacb8d'),
'project_quickstart.py': ('6e2c0bea2e8425ae19405bd08586e077d3fc9edf484e05c9958dfb6ad73474b2', '29c5db2ffaaa1538bf15da491fa33ec61356fa0d481354f42110ebda2d1041ea', 77123, '0o644', 'a1e1648867ac1a1d3f1ce151b8b8c356fd83051a'),
'source_local_flow.py': ('f89329e48e6a4769d2af8bd5e23cda55b35607f1f0b9eef999aa78b0ddd3625b', '4314ef4c10a90c087ee4b161fa04e91c01dc4b2c73f2a433061266a994031c04', 13594, '0o644', 'a7202c57a0bf4c100527d8bb98b718f02f6b461f'),
'source_local_flow_commit.py': (None, 'ea907bd9c6ce29bf5ebdd8c0a471b691781fff94c931a1238a16762871758f07', 7093, '0o644', '7160d345437c32de7f171162e2982dff6b309c40'),
'source_local_flow_repair.py': ('a7f7317e420fd90731b21ea14eb7df571ed8de7ff89e2ef22b7671a7b2321d7d', 'e36d1325a5456319d95023c8c112afd8b8c7b854683f9b85e095e978f0ba803c', 9855, '0o644', '28b16965f742261e16723c836b9af8d7668f4e37'),
'source_local_wal_read_guard.py': (None, '12959be25c110c8f3f07d564a37215b5d0b874756f6c2f9a1b2e5cb3787d9e83', 3043, '0o644', 'fff959396b3906b5e85e1773cce66cb8525621e1'),
'source_local_workspace.py': ('2b0e5029af3f74f6a660b5a0f1d1bd286fd95bcb6bae596dad23314dd7151126', 'd390130cd214258584bf94099534085c99f7563550a29e6b60e9ee0333db5b1e', 70826, '0o644', '68e767e10d77f05952fa99069ebc0ca765b758ce'),
'studio.py': ('f91d8b94a78b14c51ced7f365a4e1e9322dc06b626a7d944740c33b8926738d4', '1bebe2a009b1e4d6a92772ced4e46e0a9024cb67ac0a4135fdf09994c7803c3c', 139604, '0o644', '838474df7d710c922078bf8206c6636fbfa7f711'),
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
commit=v.overlay_commit;need(re.fullmatch('[0-9a-f]{40}',commit)is not None,'exact published V183 commit SHA required')
need(git('rev-parse',BASE_COMMIT+'^{tree}',limit=128).decode().strip()==BASE_TREE,'exact previous public source identity')
need(git('rev-parse',commit+'^{commit}',limit=128).decode().strip()==commit,'exact new public commit required')
git('merge-base','--is-ancestor',BASE_COMMIT,commit,limit=128)
tree=git('rev-parse',commit+'^{tree}',limit=128).decode().strip()
need(not out.is_relative_to(base) and not base.is_relative_to(out) and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh independent output')
r=json.loads(cap(base/'source-learning-v181.json',65536))
need(r.get('schema')=='bind-public-v181-source-local-order-repair-overlay-v1' and r.get('overlay_public_commit')==BASE_COMMIT and r.get('overlay_public_tree')==BASE_TREE and r.get('source_files')==518 and r.get('source_aggregate_sha256')==BASE_AGG and r.get('cli_sha256')==CLI_OLD and r.get('core_builder_inputs_unchanged')==97 and r.get('public_libraries')==LIBS and r.get('installation_verified')is False and r.get('authority_granted')is False and r.get('host_granted')is False and r.get('native_admitted')is False and r.get('official_equivalence_claimed')is False,'exact original V181 source learning projection required')
src=base/'source';old=inv(src);need(len(old)==518 and sum(x['bytes']for x in old.values())==8000427 and aggregate(old)==BASE_AGG,'fresh unchanged V181 source required; rerun original projector in new directory if source has caches')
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
need(len(new)==520 and sum(x['bytes']for x in new.values())==8019895 and aggregate(new)==FINAL_AGG,'exact reviewed V183 source tree differs')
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
receipt={'schema':'bind-public-v183-source-local-reviewed-order-commit-overlay-v1','base_public_commit':BASE_COMMIT,'overlay_public_commit':commit,'overlay_public_tree':tree,'source_files':520,'source_aggregate_sha256':FINAL_AGG,'cli_sha256':CLI_NEW,'core_builder_inputs_unchanged':97,'public_libraries':LIBS,'overlay_rows':records,'source_local_only':True,'official_equivalence_claimed':False,'installation_verified':False,'authority_granted':False,'host_granted':False,'native_admitted':False}
(out/'source-learning-v183.json').write_bytes(C(receipt)+b'\n')
print(json.dumps(receipt,indent=2))
