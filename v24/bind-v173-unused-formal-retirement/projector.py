#!/usr/bin/env python3
"""Source-only V173 unused-formal retirement overlay of an exact fresh public V172 materialization.
Use only after these exact overlay files are committed to the public repository.
No formal install, runtime authority, native/host grant, or automatic Git fetch.
"""
import argparse,hashlib,json,os,pathlib,re,stat,subprocess
a=argparse.ArgumentParser()
for name in ('checkout','base-projection','overlay-commit','directory'):a.add_argument('--'+name,required=True)
v=a.parse_args()
repo=pathlib.Path(v.checkout).resolve(strict=True);base=pathlib.Path(v.base_projection).resolve(strict=True);out=pathlib.Path(v.directory).absolute()
ROOT='bind-public-cli-release-v169-next/'
OVERLAY='v24/bind-v173-unused-formal-retirement/current-v173-source-overlay/'
BASE_COMMIT='63f65a20fd6628565c36c6f118768e1e6154996b'
BASE_TREE='eca49c0a057e84dab2389e8c334ce35a5347e4a5'
BASE_AGG='9631134479bbcff60fe221eb2f54a486226943565fa3f948f9a2141277a3b8ef'
FINAL_AGG='e80f4096602f5a5f418ebc6d38ef0502e6e56e1a9be80b85c9bfc34c12f08981'
CLI_OLD='47d037b909f723308601a63b76ed40348acaa5939cfe8116c6b72f87866be0b2'
CLI_NEW='db810f1837687b72ce8f25418807be215f1e00cac22950abc0e39a77851602a6'
# Exact predecessor and successor source SHA, bytes, mode. No new file.
ROWS={
'bind': ('47d037b909f723308601a63b76ed40348acaa5939cfe8116c6b72f87866be0b2','db810f1837687b72ce8f25418807be215f1e00cac22950abc0e39a77851602a6',306326,'0o755'),
'ordinary_graph_development.py': ('3b6eaba81db0e608a6140839ec12f2f370f4db1139c8cb76fcd26b1fc2ba6e6f','d4783d38f0425cbe1c33c60419380fd3d079a5a0d7dbe4f4fede464352048d30',52458,'0o644'),
'ordinary_project_impact.py': ('6f7ce03ebb8dbc3f71fcbae1e540aa2fbaae3e146a7abcbde44500537a3b4d65','b98cc08d4108ec0708203aa64a2700e53eebad69e387af6d6e57485be7d96c33',14536,'0o644'),
'ordinary_readable_run.py': ('af1c8b442af5c64ca9949ea0572868e7b47801bf90468d2517ab32e00dc34563','e537d396cfc26055cb22a5907b045f5445a74ffc08d8df49d61a014a91ee0ad7',11845,'0o644'),
'project_quickstart.py': ('37201057001f7b42662b817e875ac57cb7cac07a2fca1a0a3300968ac139616b','1ff34790ed774cabef909acd349143cd95ac0c92e2f28d8dfae379df02215db0',77123,'0o644'),
'source_local_workspace.py': ('cfdbc41557e905356f874a3e4bebc0fffdd65b53308aecc48fb7b6845ae38680','1c26352ce92b2f3bbf5bf582e5500322d33414f38575d84c5e4b45e14bbc047e',52825,'0o644'),
'studio.py': ('7c3a28687635f35b9300de853431a55de5919040f340c93d57830abdea6b0159','a18447bd24a416fa5bd64b3faf85f8de5608ccdf867eda7891ac7098ff2b3189',139604,'0o644')}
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
commit=v.overlay_commit;need(re.fullmatch('[0-9a-f]{40}',commit)is not None,'exact published V173 commit SHA required')
need(git('rev-parse',BASE_COMMIT+'^{tree}',limit=128).decode().strip()==BASE_TREE,'exact previous public source identity')
need(git('rev-parse',commit+'^{commit}',limit=128).decode().strip()==commit,'exact new public commit required')
git('merge-base','--is-ancestor',BASE_COMMIT,commit,limit=128)
tree=git('rev-parse',commit+'^{tree}',limit=128).decode().strip()
need(not out.is_relative_to(base) and not base.is_relative_to(out) and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh independent output')
r=json.loads(cap(base/'source-learning-v172.json',65536))
need(r.get('schema')=='bind-public-v172-typed-local-overlay-v1' and r.get('overlay_public_commit')==BASE_COMMIT and r.get('overlay_public_tree')==BASE_TREE and r.get('source_files')==513 and r.get('source_aggregate_sha256')==BASE_AGG and r.get('cli_sha256')==CLI_OLD and r.get('core_builder_inputs_unchanged')==97 and r.get('public_libraries')==LIBS and r.get('installation_verified')is False and r.get('authority_granted')is False and r.get('host_granted')is False and r.get('native_admitted')is False and r.get('official_equivalence_claimed')is False,'exact original V172 source learning projection required')
src=base/'source';old=inv(src);need(len(old)==513 and sum(x['bytes']for x in old.values())==7913077 and aggregate(old)==BASE_AGG,'fresh unchanged V172 source required; rerun original projector in new directory if source has caches')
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
need(len(new)==513 and sum(x['bytes']for x in new.values())==7923163 and aggregate(new)==FINAL_AGG,'exact reviewed V173 source tree differs')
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
receipt={'schema':'bind-public-v173-private-unused-formal-overlay-v1','base_public_commit':BASE_COMMIT,'overlay_public_commit':commit,'overlay_public_tree':tree,'source_files':513,'source_aggregate_sha256':FINAL_AGG,'cli_sha256':CLI_NEW,'core_builder_inputs_unchanged':97,'public_libraries':LIBS,'overlay_rows':records,'source_local_only':True,'official_equivalence_claimed':False,'installation_verified':False,'authority_granted':False,'host_granted':False,'native_admitted':False}
(out/'source-learning-v173.json').write_bytes(C(receipt)+b'\n')
print(json.dumps(receipt,indent=2))
