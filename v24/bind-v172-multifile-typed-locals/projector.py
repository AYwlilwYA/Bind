#!/usr/bin/env python3
"""Source-only V172 overlay of an exact fresh public V169 materialization.
Use only after these exact overlay files are committed to the public repository.
No formal install, runtime authority, native/host grant, or automatic Git fetch.
"""
import argparse,hashlib,json,os,pathlib,re,stat,subprocess
a=argparse.ArgumentParser()
for name in ('checkout','base-projection','overlay-commit','directory'):a.add_argument('--'+name,required=True)
v=a.parse_args()
repo=pathlib.Path(v.checkout).resolve(strict=True);base=pathlib.Path(v.base_projection).resolve(strict=True);out=pathlib.Path(v.directory).absolute()
ROOT='bind-public-cli-release-v169-next/'
OVERLAY='v24/bind-v172-multifile-typed-locals/current-v172-source-overlay/'
BASE_COMMIT='a7e65d4df0a6d734ffd6e89b112a8c5c44445412'
BASE_TREE='9f64a221e0efade29846ebfe5a5764e000a942d1'
BASE_AGG='00b210bbbd6bc635dc8530dad980336bb8c291a7e2575ba44cf027fea992f074'
FINAL_AGG='9631134479bbcff60fe221eb2f54a486226943565fa3f948f9a2141277a3b8ef'
CLI_OLD='80e5fa65da6fe61e603565fc215d360b43af7ddd821caf0f918f7bf33fc58f88'
CLI_NEW='47d037b909f723308601a63b76ed40348acaa5939cfe8116c6b72f87866be0b2'
# old public V169 SHA (None for new file), new SHA, bytes, mode.
ROWS={
'bind': ('80e5fa65da6fe61e603565fc215d360b43af7ddd821caf0f918f7bf33fc58f88','47d037b909f723308601a63b76ed40348acaa5939cfe8116c6b72f87866be0b2',306326,'0o755'),
'ordinary_readable_run.py': ('1e084c77aa33a7499dff84db94f955802380ae008126c4e7d1b474038784d02b','af1c8b442af5c64ca9949ea0572868e7b47801bf90468d2517ab32e00dc34563',11845,'0o644'),
'project_multifile_catalogue.py': ('1245256c421ab70f69b75fdb42c3089cf68d3ed7889e0e0b2dfa8252ef142a9f','87ba80cd756d35d9643e2e39ca0fefde375f7353c80fcd6327c6c1ab234b0cf1',7402,'0o644'),
'project_multifile_text.py': ('14bbfe50ac4e37eed0bd2ab179b7bc3fdee34dec7d6229e24184f8dff17da55d','90a0f52cf478c1ab5a5b45cd313a8ddc8bda195effb761052101eb95dae26565',37141,'0o644'),
'project_quickstart.py': ('c364512e831a36fbb2192deb36e2616d551b784153106433c1fdef8cb8252605','37201057001f7b42662b817e875ac57cb7cac07a2fca1a0a3300968ac139616b',77123,'0o644'),
'source_local_multimodule.py': ('9ca6e8975cd193f4dc64bc112f498813a9b2e71ca26968cf8ec8241d57735f03','7377908209d00c8230d5d9ff5c24bb5a3606414c4a32e9ea74bfcdf98c89862f',14963,'0o644'),
'source_local_own_graph.py': (None,'f6ef2a8f217331bf4c89a2bd78e68988e24a536bf9871763bdcf19225ad817c5',12198,'0o644'),
'source_local_workspace.py': ('05540b4a5d20f85fee49649d7ff0eee4b4ec9a56871bf17a97cea7bf27c8dd1c','cfdbc41557e905356f874a3e4bebc0fffdd65b53308aecc48fb7b6845ae38680',51766,'0o644'),
'studio.py': ('1d07cb8425b02ae39f6a27a623ba39cb3c952a08c8ea80d965dbccd78f9b84d3','7c3a28687635f35b9300de853431a55de5919040f340c93d57830abdea6b0159',139604,'0o644')}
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
commit=v.overlay_commit;need(re.fullmatch('[0-9a-f]{40}',commit)is not None,'exact published V172 commit SHA required')
need(git('rev-parse',BASE_COMMIT+'^{tree}',limit=128).decode().strip()==BASE_TREE,'exact previous public source identity')
need(git('rev-parse',commit+'^{commit}',limit=128).decode().strip()==commit,'exact new public commit required')
git('merge-base','--is-ancestor',BASE_COMMIT,commit,limit=128)
tree=git('rev-parse',commit+'^{tree}',limit=128).decode().strip()
need(not out.is_relative_to(base) and not base.is_relative_to(out) and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh independent output')
r=json.loads(cap(base/'source-learning-projection.json',65536))
need(r.get('current_public_commit')==BASE_COMMIT and r.get('current_public_tree')==BASE_TREE and r.get('source_files')==512 and r.get('source_aggregate_sha256')==BASE_AGG and r.get('cli_sha256')==CLI_OLD and r.get('builder_inputs')==97 and r.get('public_libraries')==LIBS and r.get('installation_verified')is False and r.get('authority_granted')is False,'exact original V169 source learning projection required')
src=base/'source';old=inv(src);need(len(old)==512 and sum(x['bytes']for x in old.values())==7897119 and aggregate(old)==BASE_AGG,'fresh unchanged V169 source required; rerun original projector in new directory if source has caches')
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
need(len(new)==513 and sum(x['bytes']for x in new.values())==7913077 and aggregate(new)==FINAL_AGG,'exact reviewed V172 source tree differs')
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
receipt={'schema':'bind-public-v172-typed-local-overlay-v1','base_public_commit':BASE_COMMIT,'overlay_public_commit':commit,'overlay_public_tree':tree,'source_files':513,'source_aggregate_sha256':FINAL_AGG,'cli_sha256':CLI_NEW,'core_builder_inputs_unchanged':97,'public_libraries':LIBS,'overlay_rows':records,'source_local_only':True,'official_equivalence_claimed':False,'installation_verified':False,'authority_granted':False,'host_granted':False,'native_admitted':False}
(out/'source-learning-v172.json').write_bytes(C(receipt)+b'\n')
print(json.dumps(receipt,indent=2))
