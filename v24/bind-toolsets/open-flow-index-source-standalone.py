#!/usr/bin/env python3
"""Verify an explicitly supplied existing wire-index source tree; never create a learner or project."""
import argparse,hashlib,json,os,pathlib,stat,subprocess,sys
P=pathlib.Path
ANCHOR='1d2aaae171762b47a2a61089abb35e64741a60a3'
TREE='7047438e8b3db60f1ad2a0597e7e126af85cf96b'
BASE_ANCHOR='243b4ef967f247abf620f1a9934e7e8c0e89570d'
BASE_AGG='be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3'
AGG='4631a1163289a439f4855f8c97ad6a5a76ed867024a265d1d3f2a457e49d5bf7'
BASE_CLI='a680df673e565d88096972354b107337245e82ea9e074cb38e16d0b4f7d814d2'
CLI='296876e4435fb80e870f51c17ef9e271cdc43145ef14815635000653558b4f97'
TOOLSET='current-flow-index'
SCHEMA='bind-public-source-toolset-local-v1'
BASE_LEARN='v24/bind-toolsets/learn-flow.py'
DIRECTORY='v24/bind-direct-wire-index-research/'
PROJECTOR=DIRECTORY+'project-source.py'
LOCKS={BASE_LEARN:'3a00a90b1b87a06c192a33d46a88d921b6aaa8a3433e815b704710a34a1c9786',
 PROJECTOR:'6e8ed84e7d6434806654b31f2e6e336aed7767543cf7ca461dfd631c0d233211',
 DIRECTORY+'SOURCE-MAP.json':'44b19e3d551c1cf9696d4c892a444318298344ad5bfbeab03cf45deaf6b46c4e',
 DIRECTORY+'direct-wire-index.patch':'b3cbc35596dd84759313f0b62efa42ce84540f63dc23eca52b2e48bc89da49d1'}
LIBS={'Bind.Data.Index@1.json':'298133fa76d3f65a1f49274ba3070fc72e15643ca2154e68b2708d3625b5a2ab','Bind.Data.MapPatch@1.json':'0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9'}
ACTIVE='bind-public-cli-release-v169-next'
BUILDER='79d783401d9fefd4dca8d6dda2c3e823edb119bc0b2e598a0365ccd82d7cbfa6'
ENV={**{k:v for k,v in os.environ.items() if not k.startswith('GIT_')},'GIT_CONFIG_GLOBAL':os.devnull,'PYTHONDONTWRITEBYTECODE':'1','GIT_NO_LAZY_FETCH':'1','GIT_NO_REPLACE_OBJECTS':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1'}
RUNNER="import sys;raw=sys.argv[1];sys.argv=sys.argv[2:];exec(compile(raw,sys.argv[0],'exec'),{'__name__':'__main__','__file__':sys.argv[0],'__package__':None})"
def H(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def path(v):
 p=P(v);need(p.is_absolute()and p.resolve()==p,'explicit exact absolute path required');return p
def separate(a,b):need(not a.is_relative_to(b)and not b.is_relative_to(a),'new independent root required')
def capture(p,limit=1024*1024):
 p=path(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 key=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=limit,'bounded exact regular file')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
  need(len(b)==a.st_size and key(a)==key(os.fstat(fd))==key(p.lstat())and p.resolve()==p,'captured file changed');return b
 finally:os.close(fd)
def parse(b):
 def pairs(rows):
  d={}
  for k,v in rows:need(k not in d,'duplicate JSON field');d[k]=v
  return d
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def C(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*args):
 p=subprocess.run(['git','-C',str(repo),*args],env=ENV,capture_output=True,timeout=60)
 need(p.returncode==0 and len(p.stdout)<=1024*1024,'exact public Git source unavailable');return p.stdout
def execute(repo,files,name,args):
 r=subprocess.run([sys.executable,'-I','-S','-B','-c',RUNNER,files[name].decode(),str(repo/name),*map(str,args)],env=ENV,capture_output=True,timeout=180)
 need(r.returncode==0,'exact published operation refused: '+(r.stdout[-500:]+r.stderr[-200:]).decode(errors='replace'));return r.stdout
def public(repo):
 need(git(repo,'rev-parse',ANCHOR+'^{commit}').decode().strip()==ANCHOR and git(repo,'rev-parse',ANCHOR+'^{tree}').decode().strip()==TREE,'exact published research anchor')
 files={}
 for n,h in LOCKS.items():
  b=git(repo,'show',ANCHOR+':'+n);need(H(b)==h and capture(repo/n)==b,'exact published research member '+n);files[n]=b
 return files
def base_info(repo,base,files):
 descriptor=capture(base/'learning-current.json',65536);d=parse(descriptor)
 need(d.get('toolset')=='current-flow' and d.get('source_aggregate')==BASE_AGG and d.get('repo')==str(repo),'explicit verified current-flow predecessor required')
 stdout=execute(repo,files,BASE_LEARN,['--directory',base,'tool-info']);x=parse(stdout)
 need(x.get('ok')is True and x.get('toolset')=='current-flow' and x.get('public_commit')==BASE_ANCHOR and x.get('source_aggregate')==BASE_AGG and x.get('official_install')is False and x.get('authority_granted')is False,'actual original tool-info differs')
 need(path(x['bind_executable'])==base/'tool/source'/ACTIVE/'bind' and H(capture(path(x['bind_executable'])))==BASE_CLI and path(x['library_dir'])==base/'tool/work/libraries','exact original source CLI and libraries')
 roots=x['protected_learning_roots'];need(type(roots)is list and len(roots)==2,'original protected predecessor roots')
 protected=[base,*map(path,roots)];need(len(set(protected))==3,'three distinct protected roots required')
 core=path(x['attestation']);need(H(capture(core,65536))==x['attestation_sha256'],'original exact trusted Core attestation')
 need(d['core_sha256']==parse(capture(core,65536))['core_sha256'],'verified original local Core')
 need(capture(base/'learning-current.json',65536)==descriptor,'predecessor descriptor changed')
 return x,descriptor,protected,d['core_sha256']
def libraries(base,root):
 ld=base/'tool/work/libraries';need({q.name for q in ld.iterdir()}==set(LIBS),'exact two baseline libraries')
 out=root/'tool/work/libraries'
 values={}
 for n,h in LIBS.items():
  b=capture(ld/n);need(H(b)==h,'original public library differs');values[n]=b
 return out,values
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--checkout',type=P,required=True)
 p.add_argument('--base-learning',type=P,required=True)
 p.add_argument('--candidate-source',type=P,required=True)
 a=p.parse_args()
 need(sys.dont_write_bytecode,'use Python -B')
 repo,base,source=map(lambda q:path(str(q.absolute())),(a.checkout,a.base_learning,a.candidate_source))
 files=public(repo);x,d,protected,core=base_info(repo,base,files)
 for root in [repo,*protected,path(x['attestation']).parent]:separate(source,root)
 proof=parse(execute(repo,files,PROJECTOR,['--base-source',base/'tool/source','--verify-candidate',source]))
 expected={'ok':True,'source_files':522,'old_aggregate':BASE_AGG,'new_aggregate':AGG,'changed_paths':93,'source_only':True,'authority_granted':False,'host_granted':False,'native_admitted':False,'formal_installation_claimed':False}
 need(proof==expected,'exact original read-only public source verification failed')
 c=source/ACTIVE/'bind'
 need(H(capture(c))==CLI and os.access(c,os.X_OK),'exact executable source CLI')
 need(H(capture(source/ACTIVE/'source_core_build.py'))==BUILDER,'exact original builder')
 library,values=libraries(base,base)
 need(all(H(capture(library/n))==LIBS[n]for n in values),'exact two original validated read-only libraries')
 need(capture(base/'learning-current.json',65536)==d,'original descriptor changed')
 return {'ok':True,'mode':'existing_verified_source','toolset_registered':False,'official_install':False,
  'source_only':True,'authority_granted':False,'native_admitted':False,'host_granted':False,
  'source_aggregate':AGG,'public_source_anchor':ANCHOR,'cli_sha256':CLI,
  'bind_executable':str(c),'attestation':x['attestation'],'attestation_sha256':x['attestation_sha256'],
  'core_sha256':core,'library_dir':str(library),'protected_learning_roots':list(map(str,protected)),
  'no_new_descriptor_or_receipt_written':True}
if __name__=='__main__':
 try:r=main();rc=0
 except Exception as e:r={'ok':False,'code':'E_EXISTING_INDEX_SOURCE','error':str(e)};rc=2
 print(json.dumps(r,ensure_ascii=False,indent=2));sys.exit(rc)
