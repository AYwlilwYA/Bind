#!/usr/bin/env python3
"""Registration projection candidate: exact genuine current-flow -> 525 in memory.
No descriptor, setup or authorization is performed by the read-only CLI.
"""
import argparse,hashlib,json,os,re,stat,subprocess,sys,types
from pathlib import Path
P=Path
A524='2d448ed169e5b29ef299d39f13509f846913530a'
TREE524='f5e6d70f756477654b1dfa661cf215afd41c0060'
ENTRY='v24/bind-direct-wire-index-research/'
CHILD='v24/bind-semantic-walk-child-kind-research/'
UNIFIED='v24/bind-unified-source-524-research/'
LOCKS={
 ENTRY+'project-source.py':'6e8ed84e7d6434806654b31f2e6e336aed7767543cf7ca461dfd631c0d233211',
 ENTRY+'SOURCE-MAP.json':'44b19e3d551c1cf9696d4c892a444318298344ad5bfbeab03cf45deaf6b46c4e',
 ENTRY+'direct-wire-index.patch':'b3cbc35596dd84759313f0b62efa42ce84540f63dc23eca52b2e48bc89da49d1',
 CHILD+'SOURCE-MAP.json':'35e960050626e54ccc3e9d4aa670e26e19592e947840e3cd5a39858dbdd7855a',
 CHILD+'child-kind.patch':'5853a7e41da56c5be2cf44fbf5f040df6890c976b6f565a9e2c31d657bd0f040',
 UNIFIED+'build-unified-source.py':'dae19fd5bfabd158663505cceb029924e5e7ee0eb0ad6d12d2eb759bab5ca646',
 UNIFIED+'verify-unified-source.py':'e336a8002ff2d1e8546f7bcb7b6f7c7ce65300c9ff7e3779720c5a83f99338c2',
 'v24/bind-toolsets/learn-flow.py':'3a00a90b1b87a06c192a33d46a88d921b6aaa8a3433e815b704710a34a1c9786'}
OLD='be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3'
INDEX='4631a1163289a439f4855f8c97ad6a5a76ed867024a265d1d3f2a457e49d5bf7'
COMBINED='2767813ea9687dcda13651cb22bc554ac4f5ac0b67d708264001983b833cb479'
U524='e8879082a398f007f0be470ea8dfdef9200741cc8c35b0452e9495557430f87a'
FINAL='a1a700ab563a0c1117526ccc43a3c34aed0bfde1eb11f4eba42c9a706db7d36a'
CLI='36809a1e9f712ed7765913b433d71201b677cf2124c80be04a81e16ff7f1d92f'
BUILDER='79d783401d9fefd4dca8d6dda2c3e823edb119bc0b2e598a0365ccd82d7cbfa6'
ACTIVE='bind-public-cli-release-v169-next/'
LLVM_ANCHOR='d82bd86eb7385ccc7fc840f7dc5143429f165123'
EXTRA={'bind-native-scalar-next/src/abi64.py':('fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a','36a2523e9339c30b773f971d015bffb53152504a'),
'bind-native-mixed-next/src/mixed_admission.py':('79cdfaad72f00de888b1988261c5e07437b34d3b2c6058a84f8cd70c8558c41b','872b3947bb25f2f2cb01a09a1421e511f362cf28')}
H=lambda b:hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def agg(data):return H(canonical({k:[H(b),m]for k,(b,m)in data.items()}))
def exact(p):
 need(p.is_absolute()and p.resolve()==p,'exact absolute path');return p
def capture(p,limit=2*1024*1024):
 p=exact(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 key=lambda a:(a.st_dev,a.st_ino,a.st_mode,a.st_size,a.st_mtime_ns,a.st_ctime_ns,a.st_nlink)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=limit,'exact bounded regular file')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
  need(len(b)==a.st_size and key(a)==key(os.fstat(fd))==key(p.lstat())and p.resolve()==p,'captured source changed')
  return b,oct(stat.S_IMODE(a.st_mode))
 finally:os.close(fd)
ENV={k:v for k,v in os.environ.items()if not k.startswith('GIT_')}
ENV.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,PYTHONDONTWRITEBYTECODE='1')
def git(repo,*args):
 r=subprocess.run(['git','-C',str(repo),*args],env=ENV,capture_output=True,timeout=60);need(r.returncode==0 and len(r.stdout)<=2*1024*1024,'exact public Git unavailable');return r.stdout
def members(repo,anchor,tree,locks):
 need(git(repo,'rev-parse',anchor+'^{commit}').decode().strip()==anchor and git(repo,'rev-parse',anchor+'^{tree}').decode().strip()==tree,'exact public source anchor')
 data={}
 for p,h in locks.items():
  b=git(repo,'show',anchor+':'+p);need(H(b)==h and capture(repo/p)[0]==b,'exact public member '+p);data[p]=b
 return data
def module(repo,n,raw):
 m=types.ModuleType(Path(n).stem.replace('-','_'));m.__file__=str(repo/n);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def inventory(root,n):
 need(exact(root).is_dir(),'exact source root');d={}
 for p in root.rglob('*'):
  need(not p.is_symlink()and p.resolve()==p,'source alias')
  if p.is_dir():continue
  b,m=capture(p);need(m in ('0o644','0o755'),'exact file mode');d[str(p.relative_to(root))]=(b,m);need(len(d)<=n,'extra source')
 need(len(d)==n,'source count');return d
def project524(repo,base,files):
 # The originally published strict projector verifies exact base and all 93 changed digests.
 index=module(repo,ENTRY+'project-source.py',files[ENTRY+'project-source.py'])
 old,modes,new=index.project(base)
 need(inventory(base,522)=={p:(b,modes[p])for p,b in old.items()},'original source aliases or change')
 d={p:(b,modes[p])for p,b in new.items()};need(agg(d)==INDEX,'exact indexed source')
 for path,(h,blob)in EXTRA.items():
  obj=LLVM_ANCHOR+':v24/'+path;b=git(repo,'show',obj);need(H(b)==h and git(repo,'rev-parse',obj).decode().strip()==blob and path not in d,'exact public LLVM member')
  d[path]=b,'0o644'
 need(len(d)==524 and agg(d)==COMBINED,'combined source differs')
 # Reuse original public exact child patch parser; its fixed verifier is also
 # already captured and pinned. The builder's import independently rechecks it.
 unified=module(repo,UNIFIED+'build-unified-source.py',files[UNIFIED+'build-unified-source.py'])
 mp=json.loads(files[CHILD+'SOURCE-MAP.json'])['indexed_522'];changes=mp['paths_old_new']
 need(len(changes)==20,'exact child closure');mapping={h.encode():n.encode()for h,n in changes.values()};need(len(mapping)==20,'ambiguous digest')
 for p,(h,n)in changes.items():
  b,mode=d[p];need(H(b)==h,'old child digest '+p)
  z=unified.patch_exact(b,files[CHILD+'child-kind.patch']) if p==mp['levels'][0][0] else re.sub(rb'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])',lambda m:mapping.get(m.group(),m.group()),b)
  need(H(z)==n,'new child digest '+p);d[p]=z,mode
 need(agg(d)==U524 and H(d[ACTIVE+'source_core_build.py'][0])==BUILDER,'exact combined 524')
 need(inventory(base,522)=={p:(b,modes[p])for p,b in old.items()},'original source changed')
 return d,index
BATCH_NAMES={
 'verify-registration-source.py':'52698ecee5f14e7cf01cceef4f58d4a308fa97d5642b6f68ca58978c77301b99',
 'registration.patch':'21827a45268dea22d0fb5284d616fdb82e4de53425bce6013942a51c55bb9b7a',
 'source-map.json':'f60db26d6523ef66244aa06efed86dc76902c4105f2b5f65ec7770b85649446f',
 'source_local_expression_batch.py':'52c9173a7cc238888e637ab0c3b6fac74a7167576e37eeb914826d0241e0ce54'}
def project525(data,location,batch):
 need(agg(data)==U524 and len(data)==524,'exact 524 predecessor')
 need(set(batch)==set(BATCH_NAMES)and all(H(batch[p])==h for p,h in BATCH_NAMES.items()),'exact batch source materials')
 v=module(location,'verify-registration-source.py',batch['verify-registration-source.py'])
 out=v.construct_data(data,batch['registration.patch'],batch['source-map.json'],batch['source_local_expression_batch.py'])
 need(agg(out)==FINAL and len(out)==525 and H(out[ACTIVE+'bind'][0])==CLI and H(out[ACTIVE+'source_core_build.py'][0])==BUILDER,'exact combined 525 candidate')
 return out
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--checkout',type=P,required=True);p.add_argument('--flow-source',type=P,required=True);p.add_argument('--compare-524',type=P,required=True);p.add_argument('--batch-research-dir',type=P);a=p.parse_args()
 need(sys.dont_write_bytecode and not sys.flags.optimize,'use python -B')
 files=members(a.checkout,A524,TREE524,LOCKS);d,_=project524(a.checkout,a.flow_source,files)
 need(inventory(a.compare_524,524)==d,'actual prior 524 source differs')
 if a.batch_research_dir:
  d=project525(d,exact(a.batch_research_dir),{p:capture(a.batch_research_dir/p)[0]for p in BATCH_NAMES})
 print(json.dumps({'ok':True,'source_only':True,'all_524_exact_bytes_and_modes':True,'source_files':len(d),'source_aggregate':agg(d),'setup_performed':False,'toolset_registered':False,'authority_granted':False}))
if __name__=='__main__':
 try:main()
 except Exception as e:print(json.dumps({'ok':False,'code':'E_REGISTRATION_PROJECTION','error':str(e)}));sys.exit(2)
