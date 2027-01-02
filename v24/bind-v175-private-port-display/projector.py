#!/usr/bin/env python3
"""Source-only V175 private port display rename overlay of an exact fresh public V174 materialization.
Use only after these exact overlay files are committed to the public repository.
No formal install, runtime authority, native/host grant, or automatic Git fetch.
"""
import argparse,hashlib,json,os,pathlib,re,stat,subprocess
a=argparse.ArgumentParser()
for name in ('checkout','base-projection','overlay-commit','directory'):a.add_argument('--'+name,required=True)
v=a.parse_args()
repo=pathlib.Path(v.checkout).resolve(strict=True);base=pathlib.Path(v.base_projection).resolve(strict=True);out=pathlib.Path(v.directory).absolute()
ROOT='bind-public-cli-release-v169-next/'
OVERLAY='v24/bind-v175-private-port-display/current-v175-source-overlay/'
BASE_COMMIT='45e5c869934c1ebff923bf63c5974f76ccad6be9'
BASE_TREE='7afcb4bebf60c26da625409160833bf088572e06'
BASE_AGG='1ec5c7055e13fbce47bce872bb773e83c4f407ba704f6490856753c8e82b559d'
FINAL_AGG='5dd2773aac6dbed074047626ec31cea2a08bbb6955067a695533b98317a8fdab'
CLI_OLD='60a771008909faf62e84a1ac2a72af83cc5f06b249a53e9308acf683a69b1419'
CLI_NEW='c3121c78546a1b8e0c0857901463c9ff3ead02fdf616a3a0e74f0982efd1110f'
# Exact predecessor and successor source SHA, bytes, mode. No new file.
ROWS={
'bind': ('60a771008909faf62e84a1ac2a72af83cc5f06b249a53e9308acf683a69b1419','c3121c78546a1b8e0c0857901463c9ff3ead02fdf616a3a0e74f0982efd1110f',306326,'0o755'),
'ordinary_graph_development.py': ('070c7c76f422860da62bccc8a204268e8fb53bc016bef37ebab7c6b6c44a17cb','4de0c9f4ffb920983ce18adbfea6c4294da25f3cde35bf4bf85a09ad94de183b',70999,'0o644'),
'ordinary_project_impact.py': ('58392e052da491c5454dcba5913d2708a0b3615001f158974fb78801868e9513','51ec6dede31f3814fd1d3581150370a892eb064a93296ec2a99b89d2ac02c933',14536,'0o644'),
'ordinary_readable_run.py': ('4f7807510323f4677014e87614a02bc7278dac969c7ce5d2224c11c6ef9124c4','41900a05f0186425eab6498f8f0c1be77f8b17d9bf2aa4eff6fb2729d367965d',11845,'0o644'),
'project_quickstart.py': ('74051614eed68cbe4c1713cc734862dc54c52364768929e7d8333725d9394bb0','95c5dd785bc0b81edae8489f2252366ab1bf35584dfee2a70e1af6998fd32515',77123,'0o644'),
'source_local_workspace.py': ('f0a3ab52a780ff81bc8a4845f0c42dc1f524a5788c22891a398df082d6a751aa','a3907510694cbdfc40e28bb9055a9982f1278ecb19fc1efc3c7083433c7c6a94',53217,'0o644'),
'studio.py': ('4192ce183c5da20ff3a6e5f32fbb1ef5ac7d1dcbeba7c789748f3727ba143cf1','ce34c20007e5215550e73db03acb5913d88bdeb326014fc8b9226b0b04a00509',139604,'0o644')}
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
commit=v.overlay_commit;need(re.fullmatch('[0-9a-f]{40}',commit)is not None,'exact published V175 commit SHA required')
need(git('rev-parse',BASE_COMMIT+'^{tree}',limit=128).decode().strip()==BASE_TREE,'exact previous public source identity')
need(git('rev-parse',commit+'^{commit}',limit=128).decode().strip()==commit,'exact new public commit required')
git('merge-base','--is-ancestor',BASE_COMMIT,commit,limit=128)
tree=git('rev-parse',commit+'^{tree}',limit=128).decode().strip()
need(not out.is_relative_to(base) and not base.is_relative_to(out) and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh independent output')
r=json.loads(cap(base/'source-learning-v174.json',65536))
need(r.get('schema')=='bind-public-v174-explicit-site-signature-overlay-v1' and r.get('overlay_public_commit')==BASE_COMMIT and r.get('overlay_public_tree')==BASE_TREE and r.get('source_files')==513 and r.get('source_aggregate_sha256')==BASE_AGG and r.get('cli_sha256')==CLI_OLD and r.get('core_builder_inputs_unchanged')==97 and r.get('public_libraries')==LIBS and r.get('installation_verified')is False and r.get('authority_granted')is False and r.get('host_granted')is False and r.get('native_admitted')is False and r.get('official_equivalence_claimed')is False,'exact original V174 source learning projection required')
src=base/'source';old=inv(src);need(len(old)==513 and sum(x['bytes']for x in old.values())==7934150 and aggregate(old)==BASE_AGG,'fresh unchanged V174 source required; rerun original projector in new directory if source has caches')
new=dict(old);blobs={};records=[]
for name,(prior,h,n,mode)in ROWS.items():
 key=ROOT+name;need((old[key]['sha256']if key in old else None)==prior and (key not in old or old[key]['mode']==mode),'exact predecessor source differs')
 p=OVERLAY+name
 raw=git('ls-tree','-z',commit,'--',p,limit=8192)
 m=re.fullmatch(b'(100644|100755) blob ([0-9a-f]{40})\t'+re.escape(p.encode())+b'\0',raw)
 need(m is not None,'exact overlay blob not present in published commit: '+p)
 gm,oid=m.group(1).decode(),m.group(2).decode();need(gm==('100755'if mode=='0o755'else'100644'),'overlay executable mode differs')
 b=git('cat-file','blob',oid,limit=n)
 need(len(b)==n and H(b)==h and hashlib.sha1(b'blob '+str(n).encode()+b'\0'+b).hexdigest()==oid,'exact Git blob SHA/bytes differ')
 blobs[key]=b;new[key]={'sha256':h,'bytes':n,'mode':mode};records.append({'source':name,'public_path':p,'blob':oid,'old_sha256':prior,**new[key]})
need(len(new)==513 and sum(x['bytes']for x in new.values())==7942096 and aggregate(new)==FINAL_AGG,'exact reviewed V175 source tree differs')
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
receipt={'schema':'bind-public-v175-private-port-display-overlay-v1','base_public_commit':BASE_COMMIT,'overlay_public_commit':commit,'overlay_public_tree':tree,'source_files':513,'source_aggregate_sha256':FINAL_AGG,'cli_sha256':CLI_NEW,'core_builder_inputs_unchanged':97,'public_libraries':LIBS,'overlay_rows':records,'source_local_only':True,'official_equivalence_claimed':False,'installation_verified':False,'authority_granted':False,'host_granted':False,'native_admitted':False}
(out/'source-learning-v175.json').write_bytes(C(receipt)+b'\n')
print(json.dumps(receipt,indent=2))
