#!/usr/bin/env python3
"""Construct exact unified524 in memory; optionally write a new external source tree."""
import argparse,json,os,re,stat,subprocess,sys
from pathlib import Path
import hashlib,importlib.util
verifier=Path(__file__).resolve().with_name('verify-unified-source.py')
if hashlib.sha256(verifier.read_bytes()).hexdigest()!='e336a8002ff2d1e8546f7bcb7b6f7c7ce65300c9ff7e3779720c5a83f99338c2':
 raise ValueError('exact sibling verifier required')
spec=importlib.util.spec_from_file_location('verify_unified_source',verifier)
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
H,canon,need,capture,inventory,BASE,ADDED,FINAL,MAP,EXTRA=(getattr(v,k)for k in ('H','canon','need','capture','inventory','BASE','ADDED','FINAL','MAP','EXTRA'))
ANCHOR='d82bd86eb7385ccc7fc840f7dc5143429f165123'
BLOBS={'bind-native-scalar-next/src/abi64.py':'36a2523e9339c30b773f971d015bffb53152504a',
'bind-native-mixed-next/src/mixed_admission.py':'872b3947bb25f2f2cb01a09a1421e511f362cf28'}
PATCH='5853a7e41da56c5be2cf44fbf5f040df6890c976b6f565a9e2c31d657bd0f040'
CLI='1bb5cb40b4d868d08f922841f5b29b10e33b1f4bcb09110fd5ba44f19932d023'
ENV={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
ENV.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,LC_ALL='C')
def git(repo,*args):
 r=subprocess.run(['git','-C',str(repo),*args],env=ENV,capture_output=True,timeout=30)
 need(r.returncode==0 and len(r.stdout)<=2*1024*1024,'exact public object unavailable')
 return r.stdout
def patch_exact(orig,patch):
 """Strict single-file unified diff, no fuzz, no guessed context."""
 lines=patch.splitlines(keepends=True); base=orig.splitlines(keepends=True)
 need(lines[:2]==[b'--- a/standard_semantic_nodes.py\n',b'+++ b/standard_semantic_nodes.py\n'],'patch header differs')
 i=2;pos=0;out=[]
 while i<len(lines):
  m=re.fullmatch(rb'@@ -(\d+),(\d+) \+(\d+),(\d+) @@\n',lines[i]);need(m is not None,'patch hunk differs')
  a,n,b,k=map(int,m.groups());need(a-1>=pos,'overlapping patch')
  out.extend(base[pos:a-1]);pos=a-1;need(len(out)==b-1,'new hunk position differs');i+=1;oldcount=newcount=0
  while i<len(lines) and not lines[i].startswith(b'@@ '):
   p,line=lines[i][:1],lines[i][1:];need(p in (b' ',b'-',b'+'),'invalid patch line')
   if p in (b' ',b'-'):
    need(pos<len(base) and base[pos]==line,'exact patch context mismatch')
    pos+=1;oldcount+=1
   if p in (b' ',b'+'):out.append(line);newcount+=1
   i+=1
  need(oldcount==n and newcount==k,'patch hunk count differs')
 out.extend(base[pos:]);return b''.join(out)
def construct(repo,base,mapfile,patchfile):
 source=inventory(base,522);need(H(canon(source))==BASE,'exact indexed source aggregate')
 raw,_=capture(mapfile);need(H(raw)==MAP,'exact child map');m=json.loads(raw)['indexed_522']
 patch,_=capture(patchfile);need(H(patch)==PATCH,'exact child patch')
 data={p:capture(base/p) for p in source}
 need({p:[H(b),md]for p,(b,md)in data.items()}==source,'original source changed')
 for path,h in EXTRA.items():
  need(path not in data,'unexpected LLVM base file')
  obj=ANCHOR+':v24/'+path;b=git(repo,'show',obj)
  need(H(b)==h and git(repo,'rev-parse',obj).decode().strip()==BLOBS[path],'exact public LLVM source identity')
  data[path]=b,'0o644'
 agg=lambda d:H(canon({p:[H(b),md]for p,(b,md)in d.items()}))
 need(agg(data)==ADDED and len(data)==524,'combined base differs')
 changes=m['paths_old_new'];need(len(changes)==20,'exact closure')
 mapping={h.encode():n.encode() for h,n in changes.values()};need(len(mapping)==20,'ambiguous closure SHA')
 for path,(h,n) in changes.items():
  b,md=data[path];need(H(b)==h,'original SHA differs '+path)
  new=patch_exact(b,patch) if path==m['levels'][0][0] else re.sub(rb'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])',lambda x:mapping.get(x.group(),x.group()),b)
  need(H(new)==n,'candidate SHA differs '+path)
  data[path]=new,md
 need(agg(data)==FINAL and H(data['bind-public-cli-release-v169-next/bind'][0])==CLI and inventory(base,522)==source,'final exact source differs')
 return data
def compare(root,data):
 want={p:[H(b),md]for p,(b,md)in data.items()}
 need(inventory(root,524)==want,'existing candidate aggregate differs')
 need(all(capture(root/p)==v for p,v in data.items()),'existing candidate differs in bytes or mode')
def output(target,data,protected):
 """Explicit external new root only. Never replace or remove existing paths."""
 need(target.is_absolute() and target.parent.resolve()==target.parent and target.parent.is_dir(),'exact external existing parent required')
 need(not target.exists() and not target.is_symlink(),'target must not exist')
 need(all(not target.is_relative_to(p) and not p.is_relative_to(target) for p in protected),'source/output paths must be disjoint')
 # Don't override any repository determination or setup guard. Unknown errors
 # fail closed; this is source construction, not installer/projector setup.
 r=subprocess.run(['git','-C',str(target.parent),'rev-parse','--git-dir'],env=ENV,capture_output=True,timeout=10)
 need(r.returncode==128 and not r.stdout and r.stderr==b'fatal: not a git repository (or any of the parent directories): .git\n','output parent repository status not demonstrably ordinary')
 flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
 parent=os.open(target.parent,flags)
 try:
  # Atomic ownership of the new name, no overwrite even with racing creator.
  os.mkdir(target.name,0o700,dir_fd=parent)
  root=os.open(target.name,flags,dir_fd=parent)
  try:
   for path,(b,md) in sorted(data.items()):
    parts=Path(path).parts;need(all(x not in ('.','..','/') for x in parts),'bad source path')
    d=os.dup(root)
    try:
     for part in parts[:-1]:
      try:os.mkdir(part,0o755,dir_fd=d)
      except FileExistsError:pass
      n=os.open(part,flags,dir_fd=d);os.close(d);d=n
     fd=os.open(parts[-1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,int(md,8),dir_fd=d)
     with os.fdopen(fd,'wb')as f:f.write(b);os.fchmod(f.fileno(),int(md,8))
    finally:os.close(d)
  finally:os.close(root)
 finally:os.close(parent)
 compare(target,data)
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 for n in ('checkout','indexed-source','child-source-map','child-patch'):p.add_argument('--'+n,required=True,type=Path)
 p.add_argument('--compare-existing',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
 need(sys.dont_write_bytecode and not sys.flags.optimize,'use Python -B')
 repo,base=a.checkout,a.indexed_source;need(repo.is_absolute() and repo.resolve()==repo and repo.is_dir(),'exact public checkout')
 for x in (a.child_source_map,a.child_patch):need(x.is_absolute() and x.resolve()==x,'exact source material path')
 data=construct(repo,base,a.child_source_map,a.child_patch)
 if a.compare_existing:compare(a.compare_existing,data)
 if a.output:
  protected=[repo,base,a.child_source_map.parent,a.child_patch.parent]
  if a.compare_existing:protected.append(a.compare_existing)
  output(a.output,data,protected)
 return {'ok':True,'source_only':True,'source_files':len(data),'aggregate':FINAL,'cli_sha256':CLI,'dry_run':a.output is None,'existing_exact_bytes_and_modes_verified':a.compare_existing is not None,'output_created':a.output is not None,'toolset_registered':False,'official_install':False,'setup_performed':False,'authority_granted':False}
if __name__=='__main__':
 try:out=main();rc=0
 except Exception as e:out={'ok':False,'code':'E_UNIFIED_SOURCE','error':str(e)};rc=2
 print(json.dumps(out,ensure_ascii=False,indent=2));sys.exit(rc)
