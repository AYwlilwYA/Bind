#!/usr/bin/env python3
"""Merge exact published 525 batch and 526 Bool source changes on real 524, in memory only."""
import argparse,ast,hashlib,json,os,re,stat,subprocess,types
from pathlib import Path
ANCHOR='bbe11a3d897a1fb0e48ff99708da13ba8912b455'
TREE='ab2994f4f96af7177e4eed45af5ac0ae0e2f9412'
BASE='e8879082a398f007f0be470ea8dfdef9200741cc8c35b0452e9495557430f87a'
BATCH='a1a700ab563a0c1117526ccc43a3c34aed0bfde1eb11f4eba42c9a706db7d36a'
BOOL='862b6e3c142a7a10b73d7e124af7175a26a08717eb6035ead48fc3948d4658f3'
P='bind-public-cli-release-v169-next/'
B='v24/bind-expression-batch-registration/'
L='v24/bind-llvm-bool-dispatch-research/'
LOCKS={
 B+'README.zh-CN.md':'aa849e7a50c5c8125fabb4ef2303fb6144482247adb82bf96ad53ccdd754b33a',
 B+'registration.patch':'21827a45268dea22d0fb5284d616fdb82e4de53425bce6013942a51c55bb9b7a',
 B+'source-map.json':'f60db26d6523ef66244aa06efed86dc76902c4105f2b5f65ec7770b85649446f',
 B+'source_local_expression_batch.py':'52c9173a7cc238888e637ab0c3b6fac74a7167576e37eeb914826d0241e0ce54',
 B+'verify-registration-source.py':'52698ecee5f14e7cf01cceef4f58d4a308fa97d5642b6f68ca58978c77301b99',
 L+'README.zh-CN.md':'8795e79b345525440b75cee244b733f69b876d25238cee11b6e0c15308898a70',
 L+'SOURCE-MAP.json':'da206a3a6df315c69b89f1bef432a1f1e5625ca960d672eed0436da3378c18ec',
 L+'construct-closure.py':'f7ff673a299c136d33cd2f0f9abdebb3a229db18d3dd09b64c94f7180470f3ae',
 L+'llvm_local_bool_return.py':'73f54fcbcf2710043456bdf2e9aceafef9b90bbc0df2aa79ac8bc9cc98e98ace',
 L+'llvm_lower_bool_return_schema4.py':'de8172c9a34d79861e4afa2b28df2aaea2c391d4eb8a767e02e73d9e5f6deff6',
 L+'local-compile-bool.patch':'1e0be8674d12a77c61b1b80b3a0848c1c02bd2ccb9afb4721660041df31de99f'}
PIN=re.compile(rb'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])')
H=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def need(x,m):
 if not x:raise ValueError(m)
def capture(p):
 need(p.is_absolute()and p.resolve()==p,'exact source path')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 ident=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=2*1024*1024,'exact bounded regular file')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(a.st_size+1)
  need(len(b)==a.st_size and ident(a)==ident(os.fstat(fd))==ident(p.lstat()),'source changed')
  mode=oct(stat.S_IMODE(a.st_mode));need(mode in ('0o644','0o755'),'exact source mode')
  return b,mode
 finally:os.close(fd)
def inventory(root,n):
 need(root.is_absolute()and root.resolve()==root and root.is_dir(),'exact base root')
 out={}
 for p in root.rglob('*'):
  need(not p.is_symlink()and p.resolve()==p,'source alias')
  if p.is_dir():continue
  out[str(p.relative_to(root))]=capture(p);need(len(out)<=n,'extra source file')
 need(len(out)==n,'source file count differs');return out
def agg(d):return H(canon({p:[H(b),m]for p,(b,m)in d.items()}))
def public(repo):
 env={k:v for k,v in os.environ.items()if not k.startswith('GIT_')}
 env.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
 def git(*args):
  r=subprocess.run(['git','-C',str(repo),*args],env=env,capture_output=True,timeout=60);need(r.returncode==0 and len(r.stdout)<=2*1024*1024,'exact fixed public object unavailable');return r.stdout
 need(repo.is_absolute()and repo.resolve()==repo and repo.is_dir(),'exact public checkout')
 need(git('rev-parse',ANCHOR+'^{commit}').decode().strip()==ANCHOR and git('rev-parse',ANCHOR+'^{tree}').decode().strip()==TREE,'fixed real publication')
 files={}
 for path,h in LOCKS.items():
  b=git('show',ANCHOR+':'+path);need(H(b)==h and capture(repo/path)[0]==b,'exact published research member '+path);files[path]=b
 return files
def strict_local_patch(base,patch):
 lines=patch.splitlines(keepends=True);src=base.splitlines(keepends=True);out=[];pos=0;i=2
 need(lines[:2]==[b'--- a/local_llvm_compile.py\n',b'+++ b/local_llvm_compile.py\n'],'exact single-file patch headers')
 while i<len(lines):
  m=re.fullmatch(rb'@@ -(\d+),(\d+) \+(\d+),(\d+) @@\n',lines[i]);need(m is not None,'exact patch hunk header')
  a,n,b,k=map(int,m.groups());need(a-1>=pos,'overlapping patch')
  out.extend(src[pos:a-1]);pos=a-1;need(len(out)==b-1,'new patch position');i+=1;oldcount=newcount=0
  while i<len(lines)and not lines[i].startswith(b'@@ '):
   t,v=lines[i][:1],lines[i][1:];need(t in (b' ',b'+',b'-'),'exact patch line')
   if t in (b' ',b'-'):
    need(pos<len(src)and src[pos]==v,'exact patch context, no fuzz');pos+=1;oldcount+=1
   if t in (b' ',b'+'):out.append(v);newcount+=1
   i+=1
  need(oldcount==n and newcount==k,'exact patch counts')
 out.extend(src[pos:]);return b''.join(out)
def closed(base,authored,added):
 # Recompute the complete source pin graph, including authored source literals
 # before rebind. No iteration-order choice or conflicting old digest allowed.
 need(set(authored)<=set(base) and not(set(added)&set(base)),'disjoint authored/additional paths')
 digests={}
 for p,(b,_) in base.items():digests.setdefault(H(b).encode(),[]).append(p)
 refs={p:{n for h in PIN.findall(authored.get(p,b))for n in digests.get(h,[])}for p,(b,_)in base.items()}
 affect=set(authored)
 while True:
  more=affect|{p for p,r in refs.items() if r&affect}
  if more==affect:break
  affect=more
 pending=set(affect);done={};mapping={};levels=[];changes={}
 while pending:
  ripe=sorted(p for p in pending if not refs[p]&pending);need(ripe,'source pin cycle')
  for p in ripe:
   old,m=base[p];h=H(old);b=authored.get(p,old);new=PIN.sub(lambda x:mapping.get(x.group(),x.group()),b);n=H(new)
   need(h!=n and len(digests[h.encode()])==1,'ambiguous or unchanged source digest '+p)
   mapping[h.encode()]=n.encode();done[p]=(new,m);changes[p]=[h,n]
  levels.append(ripe);pending-=set(ripe)
 out={**base,**done,**added}
 need(all(not(set(PIN.findall(b))&set(mapping))for b,_ in out.values()),'stale original source pin')
 need(all(out[p]==base[p]for p in base if p not in affect),'unreviewed source bytes differ')
 for p in set(changes)|set(added):ast.parse(out[p][0],filename=p)
 return out,changes,levels
def normalized(path,data,changes):
 b,m=data[path];back={n.encode():h.encode()for h,n in changes.values()}
 need(len(back)==len(changes),'ambiguous normalization')
 return PIN.sub(lambda x:back.get(x.group(),x.group()),b),m
def difference(x,y):return {p:[H(x[p][0]),H(y[p][0])] for p in sorted(set(x)&set(y)) if x[p]!=y[p]}
def merge(base,files,repo):
 need(len(base)==524 and agg(base)==BASE,'exact real 524 input')
 v=types.ModuleType('published_batch_verifier');v.__file__=str(repo/(B+'verify-registration-source.py'));exec(compile(files[B+'verify-registration-source.py'],v.__file__,'exec'),v.__dict__)
 batch=v.construct_data(base,files[B+'registration.patch'],files[B+'source-map.json'],files[B+'source_local_expression_batch.py'])
 bm=json.loads(files[B+'source-map.json']);lm=json.loads(files[L+'SOURCE-MAP.json'])
 need(agg(batch)==BATCH and len(batch)==525,'exact published batch independent reconstruction')
 ba=v.patch_sections(base,files[B+'registration.patch']);need({p:H(b)for p,b in ba.items()}==bm['authored_pre_rebind'],'exact authored batch')
 be={P+'source_local_expression_batch.py':(files[B+'source_local_expression_batch.py'],'0o644')}
 la={P+'local_llvm_compile.py':strict_local_patch(base[P+'local_llvm_compile.py'][0],files[L+'local-compile-bool.patch'])}
 le={P+n:(files[L+n],'0o644')for n in ('llvm_local_bool_return.py','llvm_lower_bool_return_schema4.py')}
 b2,bc,bl=closed(base,ba,be);need(b2==batch and bc==bm['paths_old_new'],'batch independent closure differs')
 boolsrc,lc,ll=closed(base,la,le);need(agg(boolsrc)==BOOL and len(boolsrc)==526 and lc==lm['changed_paths'] and ll==lm['levels'],'exact published Bool independent reconstruction')
 need(not(set(ba)&set(la))and not(set(be)&set(le)),'overlapping independently authored source')
 overlap=set(bc)&set(lc)
 need(overlap=={P+'local_llvm_compile.py',P+'bind',P+'studio.py'},'unexpected common closure')
 # In every shared file, remove only reviewed SHA literal changes. This proves
 # one side's authored edit never conflicts with the other's rebinding.
 for p in overlap:
  need(normalized(p,batch,bc)==(ba.get(p,base[p][0]),base[p][1]),'unexpected batch edit in overlap '+p)
  need(normalized(p,boolsrc,lc)==(la.get(p,base[p][0]),base[p][1]),'unexpected Bool edit in overlap '+p)
 combined,changes,levels=closed(base,{**ba,**la},{**be,**le})
 need(len(combined)==527 and set(changes)==set(bc)|set(lc),'complete merged closure')
 # Verify both independently reconstructed source views can be normalized
 # and reconciled to the one reviewed union, not simply one overwrite order.
 for source,side in ((batch,bc),(boolsrc,lc)):
  for p in set(base)&set(source):
   expected=(ba if source is batch else la).get(p,base[p][0]),base[p][1]
   need(normalized(p,source,side)==expected,'unexpected branch source change '+p)
 for p,(b,m)in combined.items():
  if p in base:need(normalized(p,combined,changes)==({**ba,**la}.get(p,base[p][0]),base[p][1]),'unexpected combined edit '+p)
  else:need((b,m)=={**be,**le}[p],'added independent source changed')
 for n in ('ordinary_llvm_compile.py','llvm_lower_signed_i64_schema4.py','source_core_build.py','SOURCE-CORE-INPUTS.json'):
  need(combined[P+n]==base[P+n],'original formal/Builder source changed')
 return combined,{'scope':'source-only in-memory merged candidate, not physical or registered','anchor':ANCHOR,'anchor_tree':TREE,'base_aggregate':BASE,'independent_batch_525':BATCH,'independent_bool_526':BOOL,'source_files':len(combined),'new_aggregate':agg(combined),'new_cli_sha':H(combined[P+'bind'][0]),'authored_paths':{p:[H(base[p][0]),H(b)]for p,b in {**ba,**la}.items()},'added':{p:[H(b),md]for p,(b,md)in {**be,**le}.items()},'shared_derived_paths':sorted(overlap),'levels':levels,'changed_paths':changes,'delta_from_real_524':{'changed':len(changes),'added':len(combined)-len(base),'unchanged':len(base)-len(changes)},'delta_from_batch_525':{'changed_paths':difference(batch,combined),'added':sorted(set(combined)-set(batch))},'delta_from_bool_526':{'changed_paths':difference(boolsrc,combined),'added':sorted(set(combined)-set(boolsrc))},'old_formal_and_builder_unchanged':True}
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--checkout',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--map-output',type=Path);a=p.parse_args()
 files=public(a.checkout);base=inventory(a.base,524);combined,report=merge(base,files,a.checkout)
 need(inventory(a.base,524)==base,'real base changed during merge')
 if a.map_output:
  need(a.map_output.is_absolute()and a.map_output.parent.resolve()==a.map_output.parent and not a.map_output.is_relative_to(a.checkout)and not a.map_output.is_relative_to(a.base),'fresh external map output')
  with a.map_output.open('xb')as f:f.write(canon(report)+b'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
