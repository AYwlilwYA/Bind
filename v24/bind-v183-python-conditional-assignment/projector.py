#!/usr/bin/env python3
"""V183 exact public source projection; optionally copy two explicitly supplied
existing exact compiler executables. No official install, Store, host grant,
core build, network fetch, or default learn integration."""
import argparse,hashlib,json,os,re,shutil,stat,subprocess,sys,types
from pathlib import Path
MAP_SHA='90886393196a68975fae4155526fb24c9388f49c17b78d57574afd3ca3d06b1d'
PROJECTOR='v24/bind-v169-local-signature-recipe/projector.py'
PROJECTOR_SHA='a5960689a39641012b821b76d2142d023f40480e268cdf195c6d61f4800227db'
PROJECTOR_BLOB='d6e209ad0c7fa8aefa02d7f635db8a80dae19b66'
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def H(b):return hashlib.sha256(b).hexdigest()
def C(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def ident(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def bounded(p,cap=16*1024*1024):
 p=Path(p).absolute();need(p.resolve()==p,'exact regular path, no symbolic ancestor')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  s=os.fstat(fd);need(stat.S_ISREG(s.st_mode)and s.st_nlink==1 and 0<s.st_size<=cap,'bounded ordinary single-linked input')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(cap+1)
  need(len(b)==s.st_size and ident(s)==ident(os.fstat(fd))==ident(p.stat(follow_symlinks=False))and p.resolve()==p,'exact input changed during read')
  return b,{'bytes':len(b),'mode':oct(stat.S_IMODE(s.st_mode)),'sha256':H(b)}
 finally:os.close(fd)
def load_map():
 path=Path(__file__).resolve().with_name('projection-map.json');b,_=bounded(path,128*1024);need(H(b)==MAP_SHA,'exact projection map required')
 def pairs(a):
  d={}
  for k,v in a:need(k not in d,'duplicate map field');d[k]=v
  return d
 m=json.loads(b,object_pairs_hook=pairs);need(m['schema']=='bind-v183-detached-public-source-projection-v1','exact map schema')
 return m
def git(repo,*args,maxbytes=16*1024*1024):
 env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1'}
 q=subprocess.run(['git','-C',str(repo),*args],env=env,capture_output=True,timeout=60)
 need(q.returncode==0 and len(q.stdout)<=maxbytes,'exact local public Git object unavailable; obtain complete public clone manually')
 return q.stdout
def prior_projector(repo,m):
 repo=Path(repo).absolute();g=repo/'.git'
 need(repo.resolve()==repo and g.is_dir()and g.resolve()==g and not (g/'shallow').exists()and not list((g/'objects/pack').glob('*.promisor')),'complete ordinary public Git clone')
 need(git(repo,'rev-parse',m['base_commit']+'^{tree}',maxbytes=128).decode().strip()==m['base_tree'],'exact immutable public base tree')
 row=git(repo,'ls-tree','-z',m['base_commit'],'--',PROJECTOR,maxbytes=8192)
 need(row==('100644 blob '+PROJECTOR_BLOB+'\t'+PROJECTOR+'\0').encode(),'original public V169 projector Git identity')
 b=git(repo,'cat-file','blob',PROJECTOR_BLOB,maxbytes=65536)
 need(H(b)==PROJECTOR_SHA and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==PROJECTOR_BLOB,'exact V169 projector bytes')
 need(bounded(repo/PROJECTOR,65536)[0]==b,'exact original working public projector required')
 module=types.ModuleType('_v169_public_projector_exact');module.__file__=str(repo/PROJECTOR);exec(compile(b,module.__file__,'exec'),module.__dict__)
 module.exact_full_clone(repo)
 return module
def selection(r):return {k:r[k]for k in ('bytes','mode','sha256')}
def target_name(n):
 need(isinstance(n,str)and n.isascii()and not n.startswith('/')and '\\'not in n and all(x not in ('','.','..')for x in n.split('/')),'bounded exact relative target')
 return n
def public_blob(module,repo,commit,row,old_blob=False):
 b,r=module.blob(repo,commit,row['path'],4*1024*1024)
 need(selection(r)==selection(row)and (not old_blob or r['blob']==row['blob']),'exact public blob bytes/mode mismatch: '+row['target'])
 return b
def base_source(repo,destination,module,m,supplied):
 if supplied is None:
  d=destination/'base-v169'
  q=subprocess.run([sys.executable,'-I','-S','-B',str(repo/PROJECTOR),'--checkout',str(repo),'--directory',str(d),'--materialize-only'],capture_output=True,timeout=360,env=module.nofetch_env())
  (destination/'base-projector.stdout').write_bytes(q.stdout);(destination/'base-projector.stderr').write_bytes(q.stderr)
  need(q.returncode==0,'original public V169 materialization refused; inspect retained output')
  p=d/'source'
 else:p=Path(supplied).absolute()
 rows=module.inventory(p);need(len(rows)==512 and H(C(rows))==m['base_512_sha256'],'exact original 512-member public V169 source projection')
 return p,rows
def materialize(repo,destination,module,m,base,base_rows,overlay_bytes,core_root=None):
 """Internal composition of exact prechecked bytes; public CLI sources overlay
 from immutable Git only. This function does not confer authority."""
 table=dict(base_rows);payload={}
 for k,v in sorted(base_rows.items()):
  target_name(k);b,row=bounded(base/k,4*1024*1024);need(row==v,'base member changed');payload[k]=b
 need(module.inventory(base)==base_rows,'base inventory changed')
 sdk=m['sdk_target'];sdkrow=None
 for r in m['public_delta']:
  k=target_name(r['target']);b=public_blob(module,repo,m['base_commit'],r,True)
  if k==sdk:sdkrow=(k,b,r);continue
  need(table.get(k)==r['predecessor'],'exact V177 predecessor mismatch')
  table[k]=selection(r);payload[k]=b
 need(len(table)==533 and H(C(table))==m['v177_source_533_sha256'],'exact 533-source V177 predecessor')
 need(sdkrow is not None,'locked SDK source');k,b,r=sdkrow;need(table.get(k)==r['predecessor'],'SDK predecessor mismatch');table[k]=selection(r);payload[k]=b
 need(set(overlay_bytes)=={r['target']for r in m['feature_overlay']},'exact feature member set')
 for r in m['feature_overlay']:
  k=target_name(r['target']);b=overlay_bytes[k];need(H(b)==r['sha256']and len(b)==r['bytes']and table.get(k)==r['predecessor'],'exact V183 feature bytes/predecessor mismatch')
  table[k]=selection(r);payload[k]=b
 need(len(table)==536 and H(C(table))==m['v183_source_536_sha256'],'exact public V183 source set')
 if core_root is not None:
  core_root=Path(core_root).absolute();need(core_root.resolve()==core_root and core_root.is_dir()and not destination.is_relative_to(core_root),'explicit pre-existing authorized exact core directory')
  for k,r in m['explicit_existing_core_files'].items():
   target_name(k);b,row=bounded(core_root/k);need(row==r and k not in table,'exact existing core bytes/mode required; do not substitute local learning core');table[k]=row;payload[k]=b
  need(len(table)==538 and H(C(table))==m['v183_with_explicit_existing_cores_538_sha256'],'exact actual 538-member detached compatibility kit')
 kit=destination/'kit';kit.mkdir(mode=0o700)
 for k,v in sorted(table.items()):
  p=kit/target_name(k);p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb')as f:f.write(payload[k])
  p.chmod(int(v['mode'],8))
 need(module.inventory(kit)==table,'actual physically materialized exact source set')
 need(not (kit/'SCOPED-MANIFEST.json').exists()and not (kit/'bind-public-cli-release-v169-next/PACK-MANIFEST.json').exists(),'no installation authority')
 return {'selected_files':len(table),'selected_bytes':sum(v['bytes']for v in table.values()),'selected_scope_sha256':H(C(table)),'explicit_existing_cores_supplied':core_root is not None,'source_only':core_root is None,'compiler_built':False,'installation_verified':False,'authority_granted':False,'host_granted':False,'default_learn_feature':False}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--checkout',required=True,type=Path);p.add_argument('--directory',required=True,type=Path);p.add_argument('--overlay-commit',required=True);p.add_argument('--base-source',type=Path,help='optional exact already materialized 512-source V169 directory');p.add_argument('--core-root',type=Path,help='optional explicit existing exact authorized V169 core root with both required executables')
 a=p.parse_args();repo=a.checkout.absolute();dest=a.directory.absolute();m=load_map();module=prior_projector(repo,m)
 need(re.fullmatch('[0-9a-f]{40}',a.overlay_commit)is not None,'explicit immutable public V183 overlay commit')
 feature_tree=module.git_tree(repo,a.overlay_commit);git(repo,'merge-base','--is-ancestor',m['base_commit'],a.overlay_commit,maxbytes=128)
 overlay={r['target']:public_blob(module,repo,a.overlay_commit,r)for r in m['feature_overlay']}
 need(not os.path.lexists(dest)and dest.parent.resolve()==dest.parent and dest.parent.is_dir()and not dest.is_relative_to(repo)and (a.core_root is None or not dest.is_relative_to(a.core_root.absolute()))and (a.base_source is None or not dest.is_relative_to(a.base_source.absolute()))and shutil.disk_usage(dest.parent).free>=64*1024*1024,'new separate canonical destination and 64 MiB free required for source-only projection')
 dest.mkdir(mode=0o700);base,rows=base_source(repo,dest,module,m,a.base_source)
 result=materialize(repo,dest,module,m,base,rows,overlay,a.core_root)
 result.update({'public_base_commit':m['base_commit'],'public_base_tree':m['base_tree'],'public_overlay_commit':a.overlay_commit,'public_overlay_tree':feature_tree,'actual_source_projection':True})
 (dest/'projection-result.json').write_bytes(C(result)+b'\n');print(json.dumps(result,sort_keys=True,ensure_ascii=False))
if __name__=='__main__':main()
