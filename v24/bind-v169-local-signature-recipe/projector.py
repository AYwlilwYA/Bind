#!/usr/bin/env python3
"""Current source-only public learning projector, new V169 edition.
Generated only after exact V166, V167, V168 and V169 graph feature commits are public.
No official PACK/SCOPED manifest, copied Store, authority, host/native grant.
The original V168 public projector remains unchanged; this edition appends one exact immutable graph-only feature stage.
The original V165 projector is reused and never edited.
"""
import argparse,hashlib,json,os,re,stat,subprocess,sys,shutil
from pathlib import Path
CHAIN_SHA='2d19a167077946eeaf94f8378590492a619ad8ba14ae02cd3d0bd7dbaa818258'
BASE_PROJECTOR_COMMIT='a9a340ecca9a9f4e9d7555364011621707035cd6'
BASE_PROJECTOR_TREE='d99a7779579b54d64a1dc8d489e9ed5db3423605'
BASE_PUBLIC_COMMIT='8514e4fbfc12fdf97076f83c45dd6bf4ffa392bf'
BASE_PUBLIC_TREE='ecfc7202e49836327eba31eec78bac9d07c51581'
BASE_PROJECTOR='v24/bind-v165-public-source-learning/projector.py'
BASE_PROJECTOR_SHA='b6575579564047d17aa3cae7b515dee8aac9c194960c43748909002a4ff405e2'
BASE_PROJECTOR_BLOB='bb09bfc8638ce106955f95f2e8396e56df23cde0'
BASE_MAPS={
 'overlay-map.json':('45501c0179ed2897a93f6f0174cb2664620ef5b5d6d327f84a29619f9b32fc24','c48f728080bb1a3405a816807c9e4dbc939eb48b'),
 'overlay-v164.json':('c7117405454dbbe7a8e322a67f9202857505329d23f4ac6def0af494386c6483','d9f58d656b4a3498f0a96ea869e8a0f4fe3325d0')}
BASE_ACTIVE='bind-public-cli-release-v165-next';ACTIVE='bind-public-cli-release-v169-next'
BASE_SOURCE_SHA='b29fa77224cad6a48513ff3ee3ce24e82d3064b9a309f1479aeb383b7e7960a9'
BASE_BUILDER_SHA='8cea79264773d20a1496bdfa327adcff9419acaed6338e2f6cb6f2ece21f7c24'
INPUTS_SHA='374457c92d398ad8accf878bcebd2e0ad9c4c4e7f6ce3e3e36815e2e20f36ef5'
REQUIRED_HELPER_SHA='9ca6e8975cd193f4dc64bc112f498813a9b2e71ca26968cf8ec8241d57735f03'
LIBS={'Bind.Data.Index@1.json':'298133fa76d3f65a1f49274ba3070fc72e15643ca2154e68b2708d3625b5a2ab','Bind.Data.MapPatch@1.json':'0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9'}
SCHEMA='bind-public-current-source-local-overlay-chain-v169-v1'
def need(x,m):
 if not x:raise RuntimeError(m)
def H(b):return hashlib.sha256(b).hexdigest()
def C(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def readj(b):
 def pairs(a):
  d={}
  for k,v in a:need(k not in d,'duplicate JSON field');d[k]=v
  return d
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda x:need(False,'nonfinite JSON'))
def ident(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
def cap(p,limit=8*1024*1024):
 p=Path(p).absolute();s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode)and s.st_nlink==1 and 0<s.st_size<=limit,'exact bounded regular file: '+str(p))
 b=p.read_bytes();need(ident(s)==ident(p.lstat())and len(b)==s.st_size,'file changed during read: '+str(p));return b
def inventory(root):
 root=Path(root).absolute();need(root.is_dir()and root.resolve()==root,'exact ordinary inventory root')
 rows={};total=0
 for p in sorted(root.rglob('*')):
  need(not p.is_symlink()and p.resolve()==p,'source projection must contain no symlinks')
  if p.is_dir():continue
  b=cap(p);total+=len(b);mode=oct(stat.S_IMODE(p.stat().st_mode));need(mode in ('0o644','0o755'),'exact source file mode')
  name=p.relative_to(root).as_posix();need(name not in rows,'duplicate inventory target');rows[name]={'sha256':H(b),'bytes':len(b),'mode':mode}
  need(len(rows)<=2048 and total<=64*1024*1024,'bounded source inventory')
 return rows
def aggregate(rows):return H(C({k:[v['sha256'],v['mode']]for k,v in rows.items()}))
def summary(rows):return {'count':len(rows),'bytes':sum(x['bytes']for x in rows.values()),'aggregate_sha256':aggregate(rows)}
def nofetch_env():return {**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1'}
def exact_full_clone(repo):
 repo=Path(repo).absolute();g=repo/'.git';need(repo.resolve()==repo and g.is_dir()and g.resolve()==g and (g/'objects').is_dir()and (g/'objects').resolve()==g/'objects'and not (g/'shallow').exists(),'complete ordinary public Git clone, no shallow or symbolic object tree')
 need(not list((g/'objects/pack').glob('*.promisor')),'partial/promisor clone not admitted')
 q=subprocess.run(['git','-C',str(repo),'config','--local','--get-regexp','^(extensions[.]partialclone|remote[.].*[.]promisor)$'],env=nofetch_env(),capture_output=True,timeout=30)
 need(q.returncode==1 and not q.stdout,'partial clone config not admitted')
def git(repo,*args,limit=8*1024*1024):
 env=nofetch_env()
 z=subprocess.run(['git','-C',str(repo),*args],env=env,capture_output=True,timeout=60)
 need(z.returncode==0 and len(z.stdout)<=limit,'exact local Git object unavailable: '+' '.join(args[:2])+'; use complete public clone, no fetch by this projector');return z.stdout
def git_tree(repo,commit):
 need(re.fullmatch('[0-9a-f]{40}',commit) is not None and git(repo,'rev-parse',commit+'^{commit}').strip().decode()==commit,'exact immutable feature commit')
 return git(repo,'rev-parse',commit+'^{tree}').strip().decode()
def blob(repo,commit,path,capbytes):
 need(not Path(path).is_absolute()and all(x not in ('','.','..')for x in path.split('/'))and '\\'not in path and path.isascii(),'bounded exact public Git path')
 raw=git(repo,'ls-tree','-z',commit,'--',path,limit=8192)
 m=re.fullmatch(b'(100644|100755) blob ([0-9a-f]{40})\t'+re.escape(path.encode())+b'\0',raw)
 need(m is not None,'exact public tree path/blob absent: '+path);mode,oid=m.group(1).decode(),m.group(2).decode()
 n=int(git(repo,'cat-file','-s',oid,limit=64).strip());need(0<n<=capbytes,'bounded public blob size')
 b=git(repo,'cat-file','blob',oid,limit=n);need(len(b)==n and hashlib.sha1(b'blob '+str(n).encode()+b'\0'+b).hexdigest()==oid,'actual Git object hash mismatch')
 return b,{'path':path,'blob':oid,'git_mode':mode,'mode':'0o755'if mode=='100755'else'0o644','bytes':n,'sha256':H(b)}
def verify_base_projector(repo):
 exact_full_clone(repo)
 need(git_tree(repo,BASE_PROJECTOR_COMMIT)==BASE_PROJECTOR_TREE and git_tree(repo,BASE_PUBLIC_COMMIT)==BASE_PUBLIC_TREE,'exact published V165 baseline/learning projector commits')
 b,r=blob(repo,BASE_PROJECTOR_COMMIT,BASE_PROJECTOR,65536);need(r['sha256']==BASE_PROJECTOR_SHA and r['blob']==BASE_PROJECTOR_BLOB and cap(repo/BASE_PROJECTOR,65536)==b,'exact original public projector working bytes')
 for n,(h,oid) in BASE_MAPS.items():
  name=str(Path(BASE_PROJECTOR).parent/n);b,r=blob(repo,BASE_PROJECTOR_COMMIT,name,128*1024)
  need(r['sha256']==h and r['blob']==oid and cap(repo/name,128*1024)==b,'exact original public map bytes')
def source_map(repo,release,commit,path):
 need(re.fullmatch('v24/bind-v'+str(release)+'-[A-Za-z0-9_-]+/SOURCE-MAP[.]json',path) is not None,'explicit exact public release source map path')
 b,m=blob(repo,commit,path,65536);need(m['mode']=='0o644','source map must be normal source');d=readj(b)
 need(type(d)is dict and set(d)=={'schema','previous_release','current_release','files'} and d['schema']=='bind-v'+str(release)+'-reviewed-source-overlay-v1' and d['previous_release']=='V'+str(release-1) and d['current_release']=='V'+str(release),'exact public overlay map schema and edition chain')
 need(type(d['files'])is list and 1<=len(d['files'])<=128,'bounded reviewed flat active overlay rows')
 rows=[];seen=set();prefix=path.rsplit('/',1)[0]+'/current-v'+str(release)+'-source-overlay/'
 for z in d['files']:
  need(type(z)is dict and set(z)=={'source','old_sha256','sha256','bytes','mode'},'exact source map row')
  name=z['source'];need(type(name)is str and (name=='bind' or re.fullmatch('[A-Za-z0-9_]+[.]py',name) is not None) and name not in seen,'only explicit unique flat active source files; no package path or manifest authority')
  seen.add(name);need(z['old_sha256']is None or type(z['old_sha256'])is str and re.fullmatch('[0-9a-f]{64}',z['old_sha256']),'exact predecessor digest')
  data,r=blob(repo,commit,prefix+name,4*1024*1024)
  need(all(r[k]==z[k]for k in ('sha256','bytes','mode'))and (name=='bind')==(r['mode']=='0o755'),'exact source map/public blob agreement')
  rows.append({'source':name,'old_sha256':z['old_sha256'],**r})
 return m,rows
def apply_table(table,rows):
 t=dict(table)
 for r in rows:
  key=BASE_ACTIVE+'/'+r['source'];old=t.get(key)
  need((old['sha256']if old else None)==r['old_sha256'],'predecessor source differs: '+key)
  if old:need(old['mode']==r['mode'],'no implicit executable mode migration')
  t[key]={k:r[k]for k in ('sha256','bytes','mode')}
 return t
def rename_table(t):
 return {(ACTIVE+k[len(BASE_ACTIVE):]if k.startswith(BASE_ACTIVE+'/')else k):v for k,v in t.items()}
def derive_chain(repo,base_source,specs):
 # Read-only prepublication generator, only call after actual public feature
 # commits. No source tree writes, no HEAD/latest resolution, no online fetch.
 repo=Path(repo).absolute();base_source=Path(base_source).absolute();verify_base_projector(repo)
 t=inventory(base_source);need(summary(t)=={'count':510,'bytes':7849120,'aggregate_sha256':BASE_SOURCE_SHA},'exact original V165 independently reviewed source inventory')
 need(type(specs)is list and [x.get('release')for x in specs]==[166,167,168,169],'exact four explicit committed graph release stages')
 stages=[];prev=BASE_PUBLIC_COMMIT
 for z in specs:
  need(set(z)=={'release','commit','source_map_path'},'release spec requires explicit committed map path')
  release,commit,path=z['release'],z['commit'],z['source_map_path'];tree=git_tree(repo,commit)
  git(repo,'merge-base','--is-ancestor',prev,commit,limit=64)
  m,rows=source_map(repo,release,commit,path);t=apply_table(t,rows)
  stages.append({'release':release,'commit':commit,'tree':tree,'source_map':m,'rows':rows,'intermediate':summary(t),'active_cli_sha256':t[BASE_ACTIVE+'/bind']['sha256']});prev=commit
 need(t[BASE_ACTIVE+'/source_local_multimodule.py']['sha256']==REQUIRED_HELPER_SHA and t[BASE_ACTIVE+'/SOURCE-CORE-INPUTS.json']['sha256']==INPUTS_SHA,'actual tested module helper and original compiler inputs required')
 return {'schema':SCHEMA,'base_source':{'count':510,'bytes':7849120,'aggregate_sha256':BASE_SOURCE_SHA},'base_public_commit':BASE_PUBLIC_COMMIT,'base_public_tree':BASE_PUBLIC_TREE,'base_projector_commit':BASE_PROJECTOR_COMMIT,'base_builder':{'count':97,'bytes':1187823,'aggregate_sha256':BASE_BUILDER_SHA},'stages':stages,'final_active':ACTIVE,'final_source':summary(rename_table(t)),'source_local_only':True}
def put_new(p,data,mode=0o644):
 with p.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
 p.chmod(mode)
def replace_owned(p,data,old,mode):
 # Only a freshly materialized private source projection created in this
 # invocation. Compare exact predecessor before replace, no existing user file.
 b=cap(p);need(H(b)==old and oct(stat.S_IMODE(p.stat().st_mode))==mode,'current private source predecessor changed')
 tmp=p.with_name('.bind-source-'+p.name);put_new(tmp,data,int(mode,8))
 need(H(cap(p))==old and p.parent.resolve()==p.parent,'current private source predecessor changed')
 os.replace(tmp,p)
def verify_builder(dest):
 rows=inventory(dest/'builder');need(summary(rows)=={'count':97,'bytes':1187823,'aggregate_sha256':BASE_BUILDER_SHA},'actual original 97 builder inputs unchanged')
 for n,h in LIBS.items():need(H(cap(dest/'work/libraries'/n))==h,'actual original public library differs')
 return rows
def materialize(repo,dest,chain):
 need(not dest.exists()and not os.path.lexists(dest)and dest.parent.resolve()==dest.parent and not dest.is_relative_to(repo)and not repo.is_relative_to(dest),'fresh independent output outside public checkout')
 verify_base_projector(repo)
 # Original projector retains all public historical tree/blob checks.
 z=subprocess.run([sys.executable,'-I','-S','-B',str(repo/BASE_PROJECTOR),'--checkout',str(repo),'--directory',str(dest),'--materialize-only'],capture_output=True,timeout=300,env=nofetch_env())
 need(z.returncode==0,'original V165 source-only materialization failed; retain new output: '+z.stderr.decode(errors='replace')[-2000:])
 base=dest/'source';t=inventory(base);need(summary(t)==chain['base_source'],'exact original V165 source projection changed')
 verify_builder(dest)
 receipt=dest/'source-learning-projection.json';b=cap(receipt,65536);x=readj(b)
 need(x['current_public_commit']==BASE_PUBLIC_COMMIT and x['source_files']==510 and x['builder_inputs']==97 and x['installation_verified']is False and x['authority_granted']is False,'original projection receipt mismatch')
 old=dest/'source-learning-base-v165.json';put_new(old,b,0o600);need(cap(receipt,65536)==b,'fresh base receipt changed');receipt.unlink() # own fresh file only; no misleading final receipt on failure
 prev=BASE_PUBLIC_COMMIT
 for stage in chain['stages']:
  release,commit,m=stage['release'],stage['commit'],stage['source_map']
  need(git_tree(repo,commit)==stage['tree'],'exact public feature tree differs');git(repo,'merge-base','--is-ancestor',prev,commit,limit=64)
  actual,rows=source_map(repo,release,commit,m['path'])
  need(actual==m and rows==stage['rows'],'exact committed source map/rows differ')
  after=apply_table(t,rows)
  for r in rows:
   p=base/BASE_ACTIVE/r['source'];data,actual=blob(repo,commit,r['path'],4*1024*1024)
   need(all(actual[k]==r[k]for k in actual),'actual source blob changed')
   if r['old_sha256'] is None:put_new(p,data,int(r['mode'],8))
   else:replace_owned(p,data,r['old_sha256'],r['mode'])
  t=inventory(base);need(t==after and summary(t)==stage['intermediate'],'exact full per-stage source projection differs')
  prev=commit
 need(t[BASE_ACTIVE+'/source_local_multimodule.py']['sha256']==REQUIRED_HELPER_SHA and t[BASE_ACTIVE+'/SOURCE-CORE-INPUTS.json']['sha256']==INPUTS_SHA,'actual tested helper and unchanged compiler inputs')
 need(not os.path.lexists(base/ACTIVE),'fresh final active directory');os.rename(base/BASE_ACTIVE,base/ACTIVE)
 f=inventory(base);need(f==rename_table(t)and summary(f)==chain['final_source'],'exact final source projection identity differs')
 need(not any(Path(k).name in ('PACK-MANIFEST.json','SCOPED-MANIFEST.json','program.sqlite','locator.json')for k in f),'must not masquerade as installed authority')
 verify_builder(dest)
 final={'schema':'bind-public-current-source-local-projection-v169-v1','current_public_commit':chain['stages'][-1]['commit'],'current_public_tree':chain['stages'][-1]['tree'],'chain_sha256':CHAIN_SHA,'source_files':len(f),'source_aggregate_sha256':aggregate(f),'cli_sha256':f[ACTIVE+'/bind']['sha256'],'builder_inputs':97,'public_libraries':LIBS,'installation_verified':False,'authority_granted':False,'official_equivalence_claimed':False,'native_target_admitted':False,'host_granted':False,'scope':'local public source projection only, not official install'}
 put_new(receipt,C(final)+b'\n',0o600);return f,final
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--checkout',required=True,type=Path);p.add_argument('--directory',required=True,type=Path);p.add_argument('--chain',type=Path,default=Path(__file__).resolve().with_name('overlay-chain.json'));p.add_argument('--cc',type=Path);p.add_argument('--cxx',type=Path);p.add_argument('--materialize-only',action='store_true')
 a=p.parse_args();repo=a.checkout.absolute();dest=a.directory.absolute()
 need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,'run python3 -I -S -B')
 need(repo.resolve()==repo and (repo/'.git').is_dir()and (repo/'.git').resolve()==repo/'.git','full ordinary public Git checkout')
 raw=cap(a.chain,256*1024);need(re.fullmatch('[0-9a-f]{64}',CHAIN_SHA)and H(raw)==CHAIN_SHA,'exact released V166/V167/V168/V169 graph reviewed chain required; no pending descriptor')
 chain=readj(raw);need(chain.get('schema')==SCHEMA and chain.get('source_local_only') is True and chain.get('base_public_commit')==BASE_PUBLIC_COMMIT and [s['release']for s in chain['stages']]==[166,167,168,169] and chain['final_active']==ACTIVE,'exact released source-only chain')
 f,result=materialize(repo,dest,chain);print(json.dumps(result,ensure_ascii=False,sort_keys=True),flush=True)
 if a.materialize_only:return
 need(a.cc is not None and a.cxx is not None and sys.platform=='linux'and os.uname().machine=='x86_64'and sys.stdin.isatty()and shutil.disk_usage(dest.parent).free>=2*1024**3,'explicit Linux local compilers, terminal and 2GiB free required; materialization retained')
 cc=a.cc.resolve(strict=True);cxx=a.cxx.resolve(strict=True);B=dest/'source'/ACTIVE/'bind';need(H(cap(B))==result['cli_sha256'],'exact new public CLI')
 z=subprocess.run([str(B),'project','source-local','build','--source-root',str(dest/'builder'),'--cc',str(cc),'--cxx',str(cxx),'--directory',str(dest/'work/local-core')],cwd=dest/'work',capture_output=True,timeout=900,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 put_new(dest/'logs/build.stdout',z.stdout,0o600);put_new(dest/'logs/build.stderr',z.stderr,0o600)
 need(z.returncode==0,'actual original local builder refused; retain logs')
 r=readj(z.stdout);at=dest/'work/local-core/attestation.json'
 need(r['ok'] is True and H(cap(at,65536))==r['attestation_sha256'] and all(r['attestation'][k]is False for k in ('official_equivalence_claimed','authority_granted','native_target_admitted')),'actual original local builder receipt only')
 need(inventory(dest/'source')==f,'public source modified during build');verify_builder(dest)
 print('Local compiler attestation (review before use): '+str(at)+' SHA256 '+r['attestation_sha256'])
 print('Use the published four-module example with project source-local plan --module-manifest, explicit external library-dir, and independent rules. Review receipt before the explicit module-review start. No workspace was accepted by this projector.')
if __name__=='__main__':
 try:main()
 except Exception as e:print('STOP: '+str(e)+'; retain new output and never retry over it.',file=sys.stderr);sys.exit(1)
