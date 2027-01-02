#!/usr/bin/env python3
"""Opt-in exact existing 521 learner verifier, independent of mutable bindlang dispatch."""
import hashlib,json,os,pathlib,runpy,stat,subprocess,sys
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
HELPER='v24/bind-current-learning/learn-current.py'
HELPER_SHA='e174be73974f736edb131cbb611145906be5880e3d9d35ec8a6a92d712700468'
HELPER_COMMIT='8670521aceeba9062811d7360cbf5ad2db5afe40'
CURRENT=('e74da824a14642047a4e4a0b4311345570f8056b','09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345','0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd')
RUNNER="import sys;raw=sys.argv[1];sys.argv=sys.argv[2:];exec(compile(raw,sys.argv[0],'exec'),{'__name__':'__main__','__file__':sys.argv[0],'__package__':None})"
def need(ok,msg):
 if not ok:raise ValueError(msg)
def exact(p):
 p=P(p).absolute();need(p.resolve()==p,'exact non-symlink path required');return p
def capture(p,limit=1024*1024):
 p=exact(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=limit,'bounded exact regular file required')
  with os.fdopen(fd,'rb',closefd=False)as f:raw=f.read(limit+1)
  key=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_nlink)
  need(len(raw)==a.st_size and key(a)==key(os.fstat(fd))==key(p.lstat())and p.resolve()==p,'versioned verifier input changed')
  return raw
 finally:os.close(fd)
def resolve(repo,learning):
 repo=exact(repo);learning=exact(learning);need(repo.is_dir()and learning.is_dir()and not repo.is_relative_to(learning)and not learning.is_relative_to(repo),'explicit independent existing learner')
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','GIT_NO_LAZY_FETCH':'1','GIT_NO_REPLACE_OBJECTS':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1'}
 script=repo/HELPER;raw=capture(script);need(H(raw)==HELPER_SHA,'exact versioned verifier bytes differ')
 old=subprocess.run(['/usr/bin/git','-C',str(repo),'show',HELPER_COMMIT+':'+HELPER],env=env,capture_output=True,timeout=30)
 need(old.returncode==0 and old.stdout==raw,'exact fixed published verifier Git source required')
 descriptor=learning/'learning-current.json';desc=capture(descriptor,65536);d=json.loads(desc)
 need(d.get('schema')=='bind-public-combined-learning-local-v1' and d.get('repo')==str(repo),'explicit original learner descriptor context differs')
 # This is the original full 521 resolver: verifies public anchors, projected
 # source inventories, existing core builder inputs and local attestation.
 z=subprocess.run([sys.executable,'-I','-S','-B','-c',RUNNER,raw.decode(),str(script),'--directory',str(learning),'tool-info'],env=env,capture_output=True,timeout=120)
 result=json.loads(z.stdout)
 need(z.returncode==0 and result.get('ok')is True and result.get('official_install')is False and result.get('authority_granted')is False,'actual versioned learner verification refused: '+str(result.get('error')))
 cli=exact(result['bind_executable']);att=exact(result['attestation']);ab=capture(att,65536)
 need(cli==learning/'tool/source/bind-public-cli-release-v169-next/bind' and (result['public_commit'],result['source_aggregate'],H(capture(cli)))==CURRENT and H(ab)==result['attestation_sha256']==d['attestation_sha256']and exact(d['attestation'])==att,'exact verified original CLI/attestation differs')
 need(capture(script)==raw and capture(descriptor,65536)==desc,'verified learner or verifier changed')
 return cli,{'versioned_learner_resolver':PathSelf,'versioned_learner_verifier':script,'versioned_learner_descriptor':descriptor,'versioned_learner_attestation':att}
PathSelf=P(__file__).resolve()
def load(repo,learning):
 cli,components=resolve(repo,learning)
 sys.path.insert(0,str(cli.parent));m=runpy.run_path(str(cli),run_name='bind_file_versioned_loader');m['get_flat_project'](edit_profile='standard-0.1-workbench-direct-file-locked')
 need(H(capture(cli))==CURRENT[2],'exact original CLI changed during load')
 return cli,components
