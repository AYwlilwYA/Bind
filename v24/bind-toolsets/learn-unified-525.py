#!/usr/bin/env python3
"""Independent explicit registered 525 learner candidate. No default update.
The fixed published release anchor must be bound before any setup/tool-info.
"""
import argparse,hashlib,json,os,shutil,stat,subprocess,sys,tempfile,types
from pathlib import Path
P=Path
TOOLSET='current-unified-525'
SCHEMA='bind-public-source-toolset-local-v1'
# Actual fixed jointly published projector and batch material anchor.
# No caller-supplied anchor or descriptor admission.
RELEASE_ANCHOR='37cab438ccb2c16c046a70e8dc7d03cfa7f697c0'
RELEASE_TREE='fb750341be148713e94031ba2ea784dcc0f31dd5'
PROJECT='v24/bind-unified-source-525-registration/project-525.py'
PROJECT_SHA='87c1949c5bd0fe97e67a3977618589e782cd2f4cd8007b1bc57b897a6bb30d68'
BATCH_DIR='v24/bind-expression-batch-registration'
BATCH_README='aa849e7a50c5c8125fabb4ef2303fb6144482247adb82bf96ad53ccdd754b33a'
BATCH_NAMES={'verify-registration-source.py':'52698ecee5f14e7cf01cceef4f58d4a308fa97d5642b6f68ca58978c77301b99',
 'registration.patch':'21827a45268dea22d0fb5284d616fdb82e4de53425bce6013942a51c55bb9b7a',
 'source-map.json':'f60db26d6523ef66244aa06efed86dc76902c4105f2b5f65ec7770b85649446f',
 'source_local_expression_batch.py':'52c9173a7cc238888e637ab0c3b6fac74a7167576e37eeb914826d0241e0ce54'}
BASE_ANCHOR='243b4ef967f247abf620f1a9934e7e8c0e89570d'
BASE='be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3'
BASE_CLI='a680df673e565d88096972354b107337245e82ea9e074cb38e16d0b4f7d814d2'
FINAL='a1a700ab563a0c1117526ccc43a3c34aed0bfde1eb11f4eba42c9a706db7d36a'
CLI='36809a1e9f712ed7765913b433d71201b677cf2124c80be04a81e16ff7f1d92f'
BUILDER='79d783401d9fefd4dca8d6dda2c3e823edb119bc0b2e598a0365ccd82d7cbfa6'
ACTIVE='bind-public-cli-release-v169-next'
LIBS={'Bind.Data.Index@1.json':'298133fa76d3f65a1f49274ba3070fc72e15643ca2154e68b2708d3625b5a2ab','Bind.Data.MapPatch@1.json':'0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9'}
H=lambda b:hashlib.sha256(b).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def exact(p):
 need(p.is_absolute()and p.resolve()==p,'exact absolute path required');return p
def separate(a,b):need(not a.is_relative_to(b)and not b.is_relative_to(a),'independent fresh root required')
def capture(p,limit=2*1024*1024):
 p=exact(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 key=lambda a:(a.st_dev,a.st_ino,a.st_mode,a.st_size,a.st_mtime_ns,a.st_ctime_ns,a.st_nlink)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=limit,'exact bounded regular file')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
  need(len(b)==a.st_size and key(a)==key(os.fstat(fd))==key(p.lstat())and p.resolve()==p,'captured file changed');return b
 finally:os.close(fd)
def parse(b):
 def pairs(rows):
  d={}
  for k,v in rows:need(k not in d,'duplicate JSON field');d[k]=v
  return d
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
ENV={k:v for k,v in os.environ.items()if not k.startswith('GIT_')}
ENV.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,PYTHONDONTWRITEBYTECODE='1')
RUNNER="import sys;raw=sys.argv[1];sys.argv=sys.argv[2:];exec(compile(raw,sys.argv[0],'exec'),{'__name__':'__main__','__file__':sys.argv[0],'__package__':None})"
def git(repo,*args):
 r=subprocess.run(['git','-C',str(repo),*args],env=ENV,capture_output=True,timeout=60);need(r.returncode==0 and len(r.stdout)<=2*1024*1024,'exact public Git unavailable');return r.stdout
def public(repo):
 need(RELEASE_ANCHOR is not None and RELEASE_TREE is not None and BATCH_DIR is not None,'E_RELEASE_UNBOUND: actual published release anchor required')
 need(git(repo,'rev-parse',RELEASE_ANCHOR+'^{commit}').decode().strip()==RELEASE_ANCHOR and git(repo,'rev-parse',RELEASE_ANCHOR+'^{tree}').decode().strip()==RELEASE_TREE,'exact published release commit and tree')
 locks={PROJECT:PROJECT_SHA,BATCH_DIR+'/README.zh-CN.md':BATCH_README,**{BATCH_DIR+'/'+p:h for p,h in BATCH_NAMES.items()}}
 data={}
 for p,h in locks.items():
  b=git(repo,'show',RELEASE_ANCHOR+':'+p);need(H(b)==h and capture(repo/p)==b,'exact published source '+p);data[p]=b
 p=types.ModuleType('unified_projection');p.__file__=str(repo/PROJECT);exec(compile(data[PROJECT],p.__file__,'exec'),p.__dict__)
 previous=p.members(repo,p.A524,p.TREE524,p.LOCKS)
 batch={x:data[BATCH_DIR+'/'+x]for x in BATCH_NAMES}
 return p,previous,batch
def predecessor(repo,base,project,previous):
 path=base/'learning-current.json';raw=capture(path,65536);d=parse(raw)
 need(d.get('schema')==SCHEMA and d.get('toolset')=='current-flow' and d.get('repo')==str(repo) and d.get('source_aggregate')==BASE and d.get('cli_sha256')==BASE_CLI,'explicit genuine current-flow predecessor required')
 name='v24/bind-toolsets/learn-flow.py'
 r=subprocess.run([sys.executable,'-I','-S','-B','-c',RUNNER,previous[name].decode(),str(repo/name),'--directory',str(base),'tool-info'],env=ENV,capture_output=True,timeout=180)
 need(r.returncode==0,'genuine predecessor refused: '+(r.stdout[-500:]+r.stderr[-200:]).decode(errors='replace'))
 x=parse(r.stdout)
 need(x.get('ok')is True and x.get('toolset')=='current-flow' and x.get('public_commit')==BASE_ANCHOR and x.get('source_aggregate')==BASE and x.get('official_install')is False and x.get('authority_granted')is False,'exact genuine predecessor verified')
 need(exact(P(x['bind_executable']))==base/'tool/source'/ACTIVE/'bind' and H(capture(P(x['bind_executable'])))==BASE_CLI and exact(P(x['library_dir']))==base/'tool/work/libraries','exact predecessor CLI and libraries')
 roots=x['protected_learning_roots'];need(type(roots)is list and len(roots)==2,'exact original protected roots')
 protected=[base,*map(lambda q:exact(P(q)),roots)];need(len(set(protected))==3,'distinct protected roots')
 att=exact(P(x['attestation']));at=capture(att,65536)
 need(H(at)==x['attestation_sha256'] and parse(at)['core_sha256']==d['core_sha256'],'exact original verified local Core')
 need(capture(path,65536)==raw,'original descriptor changed')
 lib=base/'tool/work/libraries';need({q.name for q in lib.iterdir()}==set(LIBS),'exact original libraries');values={n:capture(lib/n)for n in LIBS}
 need({n:H(b)for n,b in values.items()}==LIBS,'exact library bytes')
 return x,raw,protected,d['core_sha256'],values
def build(repo,base,p,previous,batch):
 data525base,index=p.project524(repo,base/'tool/source',previous)
 data=p.project525(data525base,repo/BATCH_DIR,batch)
 need(p.agg(data)==FINAL and len(data)==525 and H(data[ACTIVE+'/source_core_build.py'][0])==BUILDER,'exact 525 with unchanged builder')
 return data,index
def receipt():
 return {'ok':True,'source_files':525,'old_aggregate':BASE,'new_aggregate':FINAL,'cli_sha256':CLI,'source_only':True,'authority_granted':False,'host_granted':False,'native_admitted':False,'formal_installation_claimed':False,'studio_admitted':False}
def descriptor(repo,base,x,raw,protected,core,r):
 return {'schema':SCHEMA,'toolset':TOOLSET,'repo':str(repo),'base_learning':str(base),'protected_learning_roots':list(map(str,protected)),'public_anchor_commit':RELEASE_ANCHOR,'public_anchor_tree':RELEASE_TREE,'source_aggregate':FINAL,'cli_sha256':CLI,'base_descriptor_sha256':H(raw),'projection_receipt_sha256':H(r),'attestation':x['attestation'],'attestation_sha256':x['attestation_sha256'],'core_sha256':core,'official_install':False,'studio_admitted':False}
def verified(repo,root,base,p,previous,batch):
 x,raw,protected,core,values=predecessor(repo,base,p,previous)
 for old in [repo,*protected,P(x['attestation']).parent]:separate(root,old)
 data,index=build(repo,base,p,previous,batch);source=root/'tool/source'
 need(p.inventory(source,525)==data,'exact actual projected sources')
 cli=source/ACTIVE/'bind';need(H(capture(cli))==CLI and os.access(cli,os.X_OK),'exact projected CLI')
 r=capture(root/'projection-receipt.json',65536);need(parse(r)==receipt(),'actual projection receipt differs')
 libs=root/'tool/work/libraries';need(exact(libs).is_dir()and {q.name for q in libs.iterdir()}==set(values),'exact copied libraries')
 for n,b in values.items():need(capture(libs/n)==b,'copied library differs')
 need(capture(base/'learning-current.json',65536)==raw,'original predecessor changed')
 return descriptor(repo,base,x,raw,protected,core,r)
def result(d,root,repo):
 return {'ok':True,'toolset':TOOLSET,'bind_executable':str(root/'tool/source'/ACTIVE/'bind'),'library_dir':str(root/'tool/work/libraries'),'attestation':d['attestation'],'attestation_sha256':d['attestation_sha256'],'public_commit':RELEASE_ANCHOR,'source_aggregate':FINAL,'official_install':False,'authority_granted':False,'graph_guide':str(repo/'v24/bind-graph-guide/graph-guide.py'),'protected_learning_roots':d['protected_learning_roots'],'studio_admitted':False}
def put(p,raw,mode=0o600):
 with p.open('xb')as f:f.write(raw);os.fchmod(f.fileno(),mode)
def main(a):
 root=exact(a.directory)
 if a.action=='setup':
  repo,base=map(exact,(a.checkout,a.base_learning))
  need(not os.path.lexists(root)and root.parent.is_dir(),'fresh independent learning root only')
  p,previous,batch=public(repo)
  x,raw,protected,core,values=predecessor(repo,base,p,previous)
  for old in [repo,*protected,P(x['attestation']).parent]:separate(root,old)
  need(shutil.disk_usage(root.parent).free>=256*1024**2,'original source-only disk floor')
  data,index=build(repo,base,p,previous,batch)
  # Original published projector protects all recognized root markers and uses
  # Linux/WSL atomic no-replace. No marker inspection or rule relaxation here.
  index.require_external_output(base/'tool/source',root)
  with tempfile.TemporaryDirectory(prefix='bind-unified-525-',dir=root.parent)as tmp:
   stage=P(tmp)/'learning';stage.mkdir(mode=0o700);(stage/'tool').mkdir()
   index.require_external_output(base/'tool/source',stage/'tool/source')
   src=stage/'tool/source';src.mkdir()
   for name,(b,mode)in data.items():
    q=src/name;q.parent.mkdir(parents=True,exist_ok=True);put(q,b,int(mode,8))
   need(p.inventory(src,525)==data,'physical source projection differs')
   put(stage/'projection-receipt.json',canon(receipt())+b'\n')
   lib=stage/'tool/work/libraries';lib.mkdir(parents=True)
   for name,b in values.items():put(lib/name,b,0o644)
   new=verified(repo,stage,base,p,previous,batch)
   put(stage/'learning-current.json',canon(new)+b'\n')
   need(capture(base/'learning-current.json',65536)==raw,'original descriptor changed')
   index.require_external_output(base/'tool/source',root)
   index.no_replace(stage,root)
  need(verified(repo,root,base,p,previous,batch)==new,'published new learning identity differs')
  return result(new,root,repo)
 raw=capture(root/'learning-current.json',65536);d=parse(raw)
 need(d.get('schema')==SCHEMA and d.get('toolset')==TOOLSET,'exact registered unified 525 descriptor required')
 repo,base=map(lambda q:exact(P(q)),(d['repo'],d['base_learning']))
 p,previous,batch=public(repo);need(verified(repo,root,base,p,previous,batch)==d and capture(root/'learning-current.json',65536)==raw,'actual original identity changed')
 return result(d,root,repo)
def entry():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--directory',type=P,required=True);s=p.add_subparsers(dest='action',required=True);a=s.add_parser('setup');a.add_argument('--checkout',type=P,required=True);a.add_argument('--base-learning',type=P,required=True);s.add_parser('tool-info')
 try:
  a=p.parse_args();need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,'run python3 -I -S -B');out=main(a);rc=0
 except Exception as e:out={'ok':False,'code':'E_UNIFIED_525_LEARN','error':str(e)};rc=2
 print(json.dumps(out,ensure_ascii=False,indent=2));return rc
if __name__=='__main__':raise SystemExit(entry())
