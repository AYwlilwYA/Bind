#!/usr/bin/env python3
"""Merge published strict SHLD audit into the single 527-source candidate.
Exact fixed Git reconstruction in memory; never installs or writes source trees.
"""
import argparse,ast,hashlib,json,os,re,stat,subprocess,types
from pathlib import Path
ANCHOR='f981edb3f8339943ca367460c6de95d1f72e19ff'
TREE='6c2f342c3b98c0bd79480385045b753aed801ab8'
BASE524='e8879082a398f007f0be470ea8dfdef9200741cc8c35b0452e9495557430f87a'
BASE527='d7e7f0d015d7b065ebe931b3e60be40fe452e7e70dc351ac6d5a93eb1a3b6013'
P='bind-public-cli-release-v169-next/'
B='v24/bind-unified-source-527-research/'
S='v24/bind-llvm-shld-audit-research/'
LOCKS={B+'README.zh-CN.md':'b914cdd5af1423d8329cec68d88cc4f523b5812cc27c3c7471361b91b25abcc9',
 B+'SOURCE-MAP.json':'5668bbf6156eca139abdb01aada397bcd61ef5ae482fca951ed8f73bcb5876ec',
 B+'merge-source.py':'cc8d03b8c6991dd6b4d444d4938c9f8d037dc9858a53cf2e356d4985fac04b16',
 S+'README.zh-CN.md':'bd2c5c1b4bec6f1929addb325b75affef9edc6bc8f9a610bce894b99906b2032',
 S+'shld-audit.patch':'2f6a923d8d5b0aba801c96d42b5ec5f551830c3362e8ddcb486406136a4f0079',
 S+'verify-admitted-o2.py':'fc0a9db5f982bba8a8336b1c6bb3cf05f32b5dd11bec3a397177a4fde23d37a9',
 S+'verify-shld-semantics.py':'72ab1d35af8ac6c379a5e6d223588cf6b6f04c8abb13757c9d3751272d228d8c'}
COMPONENTS={
 'machine_cfg.py':('47ae456df7c9307f3cc6e5f4c17f63c0b3fbe822e4306fdd39d043325030eeb8','2abf7009bcd0e4051cf3e70ae7f385c4cba8c11905f74b0e67df46c16ba6014c'),
 'machine_facts.py':('7f9f3fce942e1a0ea20fe630ee9bf86ec860c3b61e4db29172f434a8d900fc75','9526eb6360e55dd62c1efbbc4cccf6c637471bb2ec0bc21a67f96e994c6152d0'),
 'llvm_signed_i64_optimized_stack.py':('6be422b227360219291a85d5ac52c9ed8fc5488af4229410636349068fd52d80','0e53a20b6e4d17485ce4dca5bf4306ee5f7c8dc49846593faf7a5c0b9829bbdc')}
LEVELS=[['machine_cfg.py','machine_facts.py'],['llvm_signed_i64_optimized_stack.py'],['llvm_local_bool_return.py','ordinary_llvm_compile.py'],['local_llvm_compile.py','project_llvm_schema1.py'],['bind','project_quickstart.py'],['studio.py']]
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
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=2*1024*1024,'exact bounded source')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(a.st_size+1)
  need(len(b)==a.st_size and ident(a)==ident(os.fstat(fd))==ident(p.lstat()),'source changed')
  return b
 finally:os.close(fd)
def public(repo):
 env={k:v for k,v in os.environ.items()if not k.startswith('GIT_')}
 env.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
 def git(*args):
  r=subprocess.run(['git','-C',str(repo),*args],env=env,capture_output=True,timeout=60);need(r.returncode==0 and len(r.stdout)<=2*1024*1024,'exact fixed Git object unavailable');return r.stdout
 need(repo.is_absolute()and repo.resolve()==repo and repo.is_dir(),'exact public checkout')
 need(git('rev-parse',ANCHOR+'^{commit}').decode().strip()==ANCHOR and git('rev-parse',ANCHOR+'^{tree}').decode().strip()==TREE,'exact published SHLD anchor/tree')
 out={}
 for p,h in LOCKS.items():
  b=git('show',ANCHOR+':'+p);need(H(b)==h and capture(repo/p)==b,'exact published member '+p);out[p]=b
 return out
def patch_sections(base,raw):
 lines=raw.splitlines(keepends=True);i=0;out={}
 while i<len(lines):
  m=re.fullmatch(rb'--- a/([^\n]+)\n',lines[i]);need(m is not None,'exact patch file header')
  n=m.group(1).decode();need(n in COMPONENTS and n not in out and lines[i+1]==('+++ b/'+n+'\n').encode(),'exact patch file identity');i+=2
  old=base[P+n][0];need(H(old)==COMPONENTS[n][0],'exact old SHLD component')
  src=old.splitlines(keepends=True);body=[];pos=0
  while i<len(lines)and not lines[i].startswith(b'--- a/'):
   m=re.fullmatch(rb'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@.*\n',lines[i]);need(m is not None,'exact patch hunk header')
   a,k,b,l=int(m[1]),int(m[2]or b'1'),int(m[3]),int(m[4]or b'1')
   need(pos<=a-1<=len(src),'ordered patch hunk');body.extend(src[pos:a-1]);pos=a-1;need(len(body)==b-1,'exact new hunk position');i+=1;nc=mc=0
   while i<len(lines)and not lines[i].startswith((b'@@ ',b'--- a/')):
    t,v=lines[i][:1],lines[i][1:];need(t in (b' ',b'+',b'-'),'exact patch line')
    if t in (b' ',b'-'):
     need(pos<len(src)and src[pos]==v,'exact patch original context, no fuzz');pos+=1;nc+=1
    if t in (b' ',b'+'):body.append(v);mc+=1
    i+=1
   need(nc==k and mc==l,'exact patch hunk counts')
  body.extend(src[pos:]);new=b''.join(body);need(H(new)==COMPONENTS[n][1],'exact independently audited new SHLD component '+n);out[n]=new
 need(set(out)==set(COMPONENTS),'complete three SHLD components')
 return {P+n:b for n,b in out.items()}
def merge_shld(repo,original_root,files):
 m=types.ModuleType('original_527_merge');m.__file__=str(repo/(B+'merge-source.py'));exec(compile(files[B+'merge-source.py'],m.__file__,'exec'),m.__dict__)
 real=m.inventory(original_root,524);need(m.agg(real)==BASE524,'exact existing materialized 524')
 base,report=m.merge(real,m.public(repo),repo)
 need(base and m.agg(base)==BASE527 and len(base)==527 and report==json.loads(files[B+'SOURCE-MAP.json']),'exact public 527 map reconstruction')
 authored=patch_sections(base,files[S+'shld-audit.patch'])
 old_hashes={}
 for p,(b,_)in base.items():old_hashes.setdefault(H(b).encode(),[]).append(p)
 # Use actual old dependency graph, plus authored refs. New explicit proof
 # pins in the audited patch are independently fixed, not inferred.
 refs={p:{n for h in PIN.findall(b)+PIN.findall(authored.get(p,b))for n in old_hashes.get(h,[])}for p,(b,_)in base.items()}
 affect=set(authored)
 while True:
  more=affect|{p for p,r in refs.items() if r&affect}
  if more==affect:break
  affect=more
 pending=set(affect);mapping={};done={};changes={};levels=[]
 while pending:
  ripe=sorted(p for p in pending if not refs[p]&pending);need(ripe,'unique dependency order / no hash cycle')
  for p in ripe:
   b,md=base[p];h=H(b);z=PIN.sub(lambda x:mapping.get(x.group(),x.group()),authored.get(p,b));n=H(z)
   need(h!=n and len(old_hashes[h.encode()])==1,'unambiguous changed source identity')
   done[p]=(z,md);changes[p]=[h,n];mapping[h.encode()]=n.encode()
  levels.append(ripe);pending-=set(ripe)
 need(levels==[[P+n for n in l]for l in LEVELS]and len(changes)==10,'exact complete ten-member closure')
 out={**base,**done}
 need(len(out)==527 and all(not(set(PIN.findall(b))&set(mapping))for b,_ in out.values()),'no stale source references')
 need(all(out[p]==base[p]for p in base if p not in affect),'unreviewed source change')
 # Independently use previous merge algorithm, then compare full bytes/modes.
 independent,ic,_=m.closed(base,authored,{})
 need(independent==out and ic==changes,'independent complete closure differs')
 back={n.encode():h.encode()for h,n in changes.values()};need(len(back)==10,'unique normalized identity')
 for p,(b,md)in out.items():
  if p not in authored:need(PIN.sub(lambda x:back.get(x.group(),x.group()),b)==base[p][0] and md==base[p][1],'non-SHLD semantic source changed')
  else:need(b==authored[p] and md==base[p][1],'actual three audited bytes changed')
 for p in changes:ast.parse(out[p][0],filename=p)
 for p in (P+'source_local_expression_batch.py',P+'source_local_locked.py',P+'source_local_workspace.py',P+'llvm_lower_bool_return_schema4.py',P+'llvm_lower_signed_i64_schema4.py',P+'source_core_build.py',P+'SOURCE-CORE-INPUTS.json'):
  need(out[p]==base[p],'original batch/language/Builder source changed '+p)
 # Independent original ordinary and old signed paths are only exact pin rebindings.
 need(m.inventory(original_root,524)==real,'real 524 source changed')
 return out,{'scope':'one 527-file source candidate; SHLD audit rebinding only, no physical tree or setup','anchor':ANCHOR,'anchor_tree':TREE,'real_base524':BASE524,'prior_527_aggregate':BASE527,'new_527_aggregate':m.agg(out),'source_files':len(out),'new_cli_sha':H(out[P+'bind'][0]),'authored_three_components':{P+n:list(hs)for n,hs in COMPONENTS.items()},'levels':levels,'changed_paths':changes,'unchanged_from_527':len(out)-len(changes),'added':0,'old_batch_and_signed_bool_lower_builder_unchanged':True,'independent_full_closure_equal':True,'physical_projection_tested':False,'registered':False}
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--checkout',type=Path,required=True);p.add_argument('--base524',type=Path,required=True);p.add_argument('--map-output',type=Path);a=p.parse_args()
 files=public(a.checkout);out,report=merge_shld(a.checkout,a.base524,files)
 if a.map_output:
  need(a.map_output.is_absolute()and a.map_output.parent.resolve()==a.map_output.parent and not a.map_output.is_relative_to(a.checkout)and not a.map_output.is_relative_to(a.base524),'fresh external map path')
  with a.map_output.open('xb')as f:f.write(canon(report)+b'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
