#!/usr/bin/env python3
"""Independent source-only 527 projection; default dry run, no setup/descriptor."""
import argparse,hashlib,json,os,stat,subprocess,sys,types,tempfile,shutil
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
MERGE_ANCHOR='58e2b2ab7f4aab3664e88d6bd5f440226bae110f';MERGE_TREE='d07c7cf0ab93d9cfc59d5495c610dcccf9a4b8c2'
MERGE_DIR='v24/bind-unified-source-527-navigation-research/'
MERGE=MERGE_DIR+'merge-navigation.py';MAP=MERGE_DIR+'SOURCE-MAP.json'
MERGE_LOCKS={MERGE:'f4b1910076a3be5c4044dafd91088c1b64d561228fb73fe5d50cf1d11c4ce7ea',MAP:'a26507e959a166e91f39b99803f9056f5da415638eee43c69023598bf6734917'}
OPEN_ANCHOR='e043f0f44e26711286164874fdcbcf6f3a97200d';OPEN_TREE='33138ca3ef42f63bbd6b549212d4f09b47b835a2'
OPEN='v24/bind-toolsets/open-flow-index-source-standalone.py'
PROJECTOR='v24/bind-direct-wire-index-research/project-source.py'
OPEN_LOCKS={OPEN:'5502dc695f0e22f13f843f33d7d1882d9df19140fcd77bdb2182a0570ded3264',PROJECTOR:'6e8ed84e7d6434806654b31f2e6e336aed7767543cf7ca461dfd631c0d233211'}
INDEX='4631a1163289a439f4855f8c97ad6a5a76ed867024a265d1d3f2a457e49d5bf7'
FINAL='bbe84a70020a800552bbbca84aeb5a488ec809b1679b5dd5ac03c99193c924a3'
CLI='b10ba42bc1052b3745a9057f5a7d1e86987e20aa0cde6455b264b8076d6bf878'
ENV={**{k:v for k,v in os.environ.items()if not k.startswith('GIT_')},'GIT_CONFIG_GLOBAL':os.devnull,'PYTHONDONTWRITEBYTECODE':'1','GIT_NO_LAZY_FETCH':'1','GIT_NO_REPLACE_OBJECTS':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1'}
RUNNER="import sys;raw=sys.argv[1];sys.argv=sys.argv[2:];exec(compile(raw,sys.argv[0],'exec'),{'__name__':'__main__','__file__':sys.argv[0],'__package__':None})"
def need(ok,msg):
 if not ok:raise ValueError(msg)
def exact(p):need(p.is_absolute()and p.resolve()==p,'exact absolute path');return p
def capture(p,limit=2*1024*1024):
 p=exact(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 key=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=limit,'bounded regular source file')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(a.st_size+1)
  need(len(b)==a.st_size and key(a)==key(os.fstat(fd))==key(p.lstat())and p.resolve()==p,'captured file changed')
  mode=oct(stat.S_IMODE(a.st_mode));return b,mode
 finally:os.close(fd)
def fixed(repo,commit,tree,locks):
 def git(*args):
  r=subprocess.run(['git','-C',str(repo),*args],env=ENV,capture_output=True,timeout=60);need(r.returncode==0 and len(r.stdout)<=2*1024*1024,'exact Git object unavailable');return r.stdout
 need(git('rev-parse',commit+'^{commit}').decode().strip()==commit and git('rev-parse',commit+'^{tree}').decode().strip()==tree,'exact published commit/tree')
 out={}
 for p,h in locks.items():
  b=git('show',commit+':'+p);need(H(b)==h and capture(repo/p)[0]==b,'exact published active source '+p);out[p]=b
 return out
def module(raw,path):
 m=types.ModuleType(Path(path).stem.replace('-','_'));m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def open_index(repo,base,indexed,public):
 r=subprocess.run([sys.executable,'-I','-S','-B','-c',RUNNER,public[OPEN].decode(),str(repo/OPEN),'--checkout',str(repo),'--base-learning',str(base),'--candidate-source',str(indexed)],env=ENV,capture_output=True,timeout=180)
 need(r.returncode==0,'original existing-source verification refused: '+(r.stdout[-500:]+r.stderr[-200:]).decode(errors='replace'))
 x=json.loads(r.stdout)
 need(x.get('ok')is True and x.get('source_aggregate')==INDEX and x.get('mode')=='existing_verified_source'and x.get('source_only')is True and x.get('toolset_registered')is False and x.get('official_install')is False and x.get('authority_granted')is False and x.get('no_new_descriptor_or_receipt_written')is True,'exact original source-only identity')
 need(type(x.get('protected_learning_roots'))is list and len(x['protected_learning_roots'])==3 and exact(Path(x['protected_learning_roots'][0]))==base,'original protected learners')
 return x
def construct(repo,base,base524,files):
 # A separate pure source adapter, no installed module modified. Return the
 # calculated full bytes as well as the exact same public report, changing
 # only the return container of the fixed public pure merge function.
 old=files[MERGE];s=old.decode();a=" return {'scope':'same historical 527 source-only candidate; explicit navigation and own affected merge, no registered identity'"
 b=" return out, {'scope':'same historical 527 source-only candidate; explicit navigation and own affected merge, no registered identity'"
 need(s.count(a)==1,'fixed pure merge return statement')
 m=module(s.replace(a,b,1).encode(),repo/MERGE)
 data,report=m.merge(repo,base524,base/'tool/source')
 need(report==json.loads(files[MAP])and report['new527']==FINAL and report['new_cli_sha']==CLI and len(data)==527,'exact public 527 source map')
 need(H(C({p:[H(raw),mode]for p,(raw,mode)in data.items()}))==FINAL,'exact full source aggregate')
 return data,report
def separate(a,b):need(not a.is_relative_to(b)and not b.is_relative_to(a),'disjoint independent output/source roots required')
def inventory(root):
 root=exact(root);need(root.is_dir(),'exact actual source root')
 out={}
 for p in root.rglob('*'):
  need(not p.is_symlink()and p.resolve()==p,'source alias')
  if p.is_dir():continue
  b,mode=capture(p);need(mode in ('0o644','0o755'),'exact source mode');out[str(p.relative_to(root))]=(b,mode)
  need(len(out)<=527,'extra source member')
 need(len(out)==527,'actual source member count');return out
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 for n in ('checkout','base-learning','indexed-source','base524'):p.add_argument('--'+n,type=Path,required=True)
 g=p.add_mutually_exclusive_group();g.add_argument('--output-source',type=Path);g.add_argument('--verify-existing',type=Path)
 a=p.parse_args();need(sys.dont_write_bytecode and not sys.flags.optimize,'use Python -B')
 repo,base,indexed,base524=map(exact,(a.checkout,a.base_learning,a.indexed_source,a.base524))
 for z in (repo,base,indexed,base524):need(z.is_dir(),'explicit existing source/checkout/learning directories required')
 public=fixed(repo,OPEN_ANCHOR,OPEN_TREE,OPEN_LOCKS);files=fixed(repo,MERGE_ANCHOR,MERGE_TREE,MERGE_LOCKS)
 x=open_index(repo,base,indexed,public)
 roots=[exact(Path(q))for q in x['protected_learning_roots']]
 protected=[repo,*roots,exact(Path(x['attestation'])).parent,indexed,base524]
 for z in [repo,*roots,exact(Path(x['attestation'])).parent,indexed]:separate(base524,z)
 data,report=construct(repo,base,base524,files)
 index=module(public[PROJECTOR],repo/PROJECTOR)
 created=False;verified=False
 if a.verify_existing:
  target=exact(a.verify_existing)
  for z in protected:separate(target,z)
  need(inventory(target)==data,'existing 527 exact actual bytes/modes differ');verified=True
 elif a.output_source:
  target=exact(a.output_source)
  for z in protected:separate(target,z)
  # Exactly the original public wire-index projector guard; never use the
  # differently guarded historical 524 helper as an alternate output path.
  index.require_external_output(base/'tool/source',target)
  need(shutil.disk_usage(target.parent).free>=256*1024**2,'original source-only disk floor')
  with tempfile.TemporaryDirectory(prefix='bind-527-source-only-',dir=target.parent)as tmp:
   stage=Path(tmp)/'source'
   index.require_external_output(base/'tool/source',stage)
   for z in protected:separate(stage,z)
   stage.mkdir(mode=0o700)
   for n,(b,mode)in sorted(data.items()):
    rel=Path(n);need(not rel.is_absolute()and all(v not in ('.','..','/')for v in rel.parts),'exact source relative path')
    q=stage/rel;q.parent.mkdir(parents=True,exist_ok=True)
    with q.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno());os.fchmod(f.fileno(),int(mode,8))
   need(inventory(stage)==data,'actual stage source differs')
   need(open_index(repo,base,indexed,public)==x,'original predecessor identity changed')
   need(construct(repo,base,base524,files)==(data,report),'exact original source input changed')
   # Repeat original guard, then original atomic no-replacement publisher.
   index.require_external_output(base/'tool/source',target);index.no_replace(stage,target)
  need(inventory(target)==data,'published physical source differs')
  created=True;verified=True
 need(open_index(repo,base,indexed,public)==x,'original predecessor identity changed')
 return {'ok':True,'source_only':True,'toolset_registered':False,'official_install':False,'setup_performed':False,'authority_granted':False,'native_admitted':False,'source_files':527,'source_aggregate':FINAL,'cli_sha256':CLI,'logical_source_bytes':sum(len(b)for b,_ in data.values()),'file_blocks4096':sum((len(b)+4095)//4096*4096 for b,_ in data.values()),'dry_run':not created and not verified,'output_created':created,'existing_exact_bytes_and_modes_verified':verified,'source_map':report}
if __name__=='__main__':
 try:out=main();rc=0
 except Exception as e:out={'ok':False,'code':'E_SOURCE_527_PROPOSAL','error':str(e)};rc=2
 print(json.dumps(out,ensure_ascii=False,indent=2));sys.exit(rc)
