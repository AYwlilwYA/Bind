#!/usr/bin/env python3
"""Source-only cumulative V181 adjacent order repair preview overlay of exact public V180 flow projection.
Use only after these exact overlay files are committed to the public repository.
No formal install, runtime authority, native/host grant, or automatic Git fetch.
"""
import argparse,hashlib,json,os,pathlib,re,stat,subprocess
a=argparse.ArgumentParser()
for name in ('checkout','base-projection','overlay-commit','directory'):a.add_argument('--'+name,required=True)
v=a.parse_args()
repo=pathlib.Path(v.checkout).resolve(strict=True);base=pathlib.Path(v.base_projection).resolve(strict=True);out=pathlib.Path(v.directory).absolute()
ROOT='bind-public-cli-release-v169-next/'
OVERLAY='v24/bind-v181-source-local-order-repair/current-v181-source-overlay/'
BASE_COMMIT='61bbfedbc34303156fb592cf34b28336afa37c0c'
BASE_TREE='285425104f93f55761a5f6ac6aa5f485bf05a637'
BASE_AGG='470d487cec811f3ec7ad3a4343a77985c0f94d730f62543bc2dc4e29ab3ec2e7'
FINAL_AGG='dc275a456fabff327bbc02961da7ba7eba7e1e6e0d54d19b08c18e9610957dde'
CLI_OLD='cdc317f9364e17fe116a9aa1e29c08a57143822f360d78b4129f1cfe2d621574'
CLI_NEW='a4595a6b74f96d6fa5af6a3f300d24106aae69841f7536b4c00a06a4ac391091'
# Exact predecessor, successor, bytes, mode, Git blob. No other change.
ROWS={
'bind': ('cdc317f9364e17fe116a9aa1e29c08a57143822f360d78b4129f1cfe2d621574', 'a4595a6b74f96d6fa5af6a3f300d24106aae69841f7536b4c00a06a4ac391091', 306966, '0o755', '780d77bebca695964b2f4cf310b7bb9731abfbb4'),
'ordinary_readable_run.py': ('639af67694fc387d03dbd6c259556efaf0efd8fbfd6993d8785c40840783546a', '770ddd5a5f14e67e3635f1e74c2aadda92ca87b78bd3f987b5fe5e02544861a6', 11845, '0o644', '974eaf32b30e08268ed29d81dd321e8fe86fb187'),
'project_quickstart.py': ('abbd967b8083d4255b04b7ea7a5dc41ff92448a66095449962de50422c317c93', '6e2c0bea2e8425ae19405bd08586e077d3fc9edf484e05c9958dfb6ad73474b2', 77123, '0o644', '3b424128e259584676af5ee007bb22eef6f4bc23'),
'source_local_flow.py': ('fd0f7b63ec74a4b0512b1c3f31d867da2a135de2414e1b1f4ed5a8614bd66019', 'f89329e48e6a4769d2af8bd5e23cda55b35607f1f0b9eef999aa78b0ddd3625b', 13450, '0o644', 'f40f3eb1c8be4fcf270161c2be605e4dfeef10b6'),
'source_local_flow_repair.py': (None, 'a7f7317e420fd90731b21ea14eb7df571ed8de7ff89e2ef22b7671a7b2321d7d', 9265, '0o644', '88cc369386bd2a3870f37f1bd4db28713679c4a7'),
'source_local_workspace.py': ('3074836eb20c2b071238c1d4fba3742f0d73548e25ede658e3a6039ebe1ae639', '2b0e5029af3f74f6a660b5a0f1d1bd286fd95bcb6bae596dad23314dd7151126', 62228, '0o644', 'c42a7cf645aff8ea9140232184c6d9d03afcc6cb'),
'studio.py': ('822c92163c9fb83153c5438973a63420f17e170328d2a77fa234069be7789be4', 'f91d8b94a78b14c51ced7f365a4e1e9322dc06b626a7d944740c33b8926738d4', 139604, '0o644', '243e16dc6425971b166543512e242bdbae1c0e44'),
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
commit=v.overlay_commit;need(re.fullmatch('[0-9a-f]{40}',commit)is not None,'exact published V181 commit SHA required')
need(git('rev-parse',BASE_COMMIT+'^{tree}',limit=128).decode().strip()==BASE_TREE,'exact previous public source identity')
need(git('rev-parse',commit+'^{commit}',limit=128).decode().strip()==commit,'exact new public commit required')
git('merge-base','--is-ancestor',BASE_COMMIT,commit,limit=128)
tree=git('rev-parse',commit+'^{tree}',limit=128).decode().strip()
need(not out.is_relative_to(base) and not base.is_relative_to(out) and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh independent output')
r=json.loads(cap(base/'source-learning-v180.json',65536))
need(r.get('schema')=='bind-public-v180-source-local-flow-reference-overlay-v1' and r.get('overlay_public_commit')==BASE_COMMIT and r.get('overlay_public_tree')==BASE_TREE and r.get('source_files')==517 and r.get('source_aggregate_sha256')==BASE_AGG and r.get('cli_sha256')==CLI_OLD and r.get('core_builder_inputs_unchanged')==97 and r.get('public_libraries')==LIBS and r.get('installation_verified')is False and r.get('authority_granted')is False and r.get('host_granted')is False and r.get('native_admitted')is False and r.get('official_equivalence_claimed')is False,'exact original V180 source learning projection required')
src=base/'source';old=inv(src);need(len(old)==517 and sum(x['bytes']for x in old.values())==7989002 and aggregate(old)==BASE_AGG,'fresh unchanged V180 source required; rerun original projector in new directory if source has caches')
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
need(len(new)==518 and sum(x['bytes']for x in new.values())==8000427 and aggregate(new)==FINAL_AGG,'exact reviewed V181 source tree differs')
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
receipt={'schema':'bind-public-v181-source-local-order-repair-overlay-v1','base_public_commit':BASE_COMMIT,'overlay_public_commit':commit,'overlay_public_tree':tree,'source_files':518,'source_aggregate_sha256':FINAL_AGG,'cli_sha256':CLI_NEW,'core_builder_inputs_unchanged':97,'public_libraries':LIBS,'overlay_rows':records,'source_local_only':True,'official_equivalence_claimed':False,'installation_verified':False,'authority_granted':False,'host_granted':False,'native_admitted':False}
(out/'source-learning-v181.json').write_bytes(C(receipt)+b'\n')
print(json.dumps(receipt,indent=2))
