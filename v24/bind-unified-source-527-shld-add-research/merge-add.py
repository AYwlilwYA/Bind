#!/usr/bin/env python3
"""Reconstruct fixed historical source objects, merge exact checked-add source.
No installation, no current-worktree authority, no source-tree writes.
"""
import argparse,hashlib,json,os,re,subprocess,types,ast
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
ANCHOR='7b0bc54b496e54732f118fcb2dcd5aa05b71198e';TREE='d1452e69f68bda27bbf5bd274f1428ea9d23b4de'
PREV='dccfa9b7590a5f4f96d50009f6403a4fa850b8f1';PREVTREE='e69e2f34322eaf98a44aafc74c4cc6f4e31f6173'
P='bind-public-cli-release-v169-next/'
S='v24/bind-unified-source-527-shld-research/'
N='v24/bind-llvm-checked-add-intrinsic-research/'
PREV_LOCKS={S+'merge-shld.py':'f83f5e665144c8a63a844fff6d6ca428cb0904962b669b45923ac6b0bb500365',S+'SOURCE-MAP.json':'23395bf1d2785b137f3f0356b77e6b51735daf864e3e8aeaac024b484af4a8b7',S+'README.zh-CN.md':'40254caeb7d34d97971613963c5aff2e4fae5db476f61ee5a97ba97e913d3568'}
NEW_LOCKS={N+'checked-add.patch':'f1c961daf50e97abe1c2fefd39bade14a5f2f5709cbc8684380e331ac5e17db4',N+'verify-intrinsic.py':'da6d684859f728f47cb37ed14679a38c40ecb07411e05a0768635a3f958f8cef',N+'check-add-equivalence.py':'eb0a951eca944525a5c797e30c6476b0b87dfc9844b4ba907928d80c2bbf4815',N+'README.zh-CN.md':'4798f6096bc6bbcca63b37b614013a0da0ba61e8f475066b539994602c9b3922',N+'compare-timing-fixed.py':'c303826d5afb3b1c2c15bd434c83abf78f273e539cc656f0a8cd2dbdbfc79bb6'}
SOURCE='llvm_lower_signed_i64_schema4.py'
OLD='b8b8309474756a3541674e284c684d4a09c329f93d966fa4e2851bf024c29d23'
NEW='1debc8f2b76a8cd868c5930e1b139b71649eea737a2b8900d3e4edfd6ec2f4c4'
BASE61='2302e8f2eef7b0629e7b8c841f350443fd9b1f887f94db86d87b4d2795add14c'
PIN=re.compile(rb'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])')
def need(x,m):
 if not x:raise ValueError(m)
def fixed_git(repo,commit,tree,locks):
 # Historic fixed Git object reader, not an installation/checkout verifier.
 # Refuse missing objects rather than remote fetching, replace objects or
 # using mutable worktree bytes as a substitute.
 env={k:v for k,v in os.environ.items()if not k.startswith('GIT_')}
 env.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
 need(repo.is_absolute()and repo.resolve()==repo and repo.is_dir(),'exact explicit Git repository directory')
 def git(*args):
  r=subprocess.run(['git','-C',str(repo),*args],env=env,capture_output=True,timeout=60)
  need(r.returncode==0 and len(r.stdout)<=2*1024*1024,'historical fixed Git blob unavailable')
  return r.stdout
 need(git('rev-parse',commit+'^{commit}').decode().strip()==commit and git('rev-parse',commit+'^{tree}').decode().strip()==tree,'actual historical commit/tree differs')
 out={}
 for p,h in locks.items():
  b=git('show',commit+':'+p);need(H(b)==h,'actual fixed historical blob differs '+p);out[p]=b
 return out
def module(raw,path):
 m=types.ModuleType(Path(path).stem.replace('-','_'));m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def patch(raw,delta):
 need(H(raw)==OLD,'exact checked add base')
 lines=delta.splitlines(keepends=True)
 need(lines[:2]==[('--- a/'+SOURCE+'\n').encode(),('+++ b/'+SOURCE+'\n').encode()],'exact patch path')
 i=2;src=raw.splitlines(keepends=True);pos=0;out=[]
 while i<len(lines):
  x=re.fullmatch(rb'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@.*\n',lines[i]);need(x is not None,'exact patch hunk')
  a,k,b,l=int(x[1]),int(x[2]or b'1'),int(x[3]),int(x[4]or b'1')
  need(pos<=a-1<=len(src),'exact ordered patch hunk');out.extend(src[pos:a-1]);pos=a-1;need(len(out)==b-1,'exact new patch position');i+=1;nc=mc=0
  while i<len(lines)and not lines[i].startswith(b'@@ '):
   t,v=lines[i][:1],lines[i][1:];need(t in (b' ',b'+',b'-'),'exact patch line')
   if t in (b' ',b'-'):
    need(pos<len(src)and src[pos]==v,'exact patch context, no fuzz');pos+=1;nc+=1
   if t in (b' ',b'+'):out.append(v);mc+=1
   i+=1
  need(nc==k and mc==l,'exact patch hunk counts')
 out.extend(src[pos:]);b=b''.join(out);need(H(b)==NEW,'exact independently verified intrinsic candidate bytes');return b
def independent(base,authored):
 # Independent complete old digest dependency closure and topological order.
 dig={}
 for p,(b,_)in base.items():dig.setdefault(H(b).encode(),[]).append(p)
 refs={p:{n for h in PIN.findall(b)+PIN.findall(authored.get(p,b))for n in dig.get(h,[])}for p,(b,_)in base.items()}
 affected=set(authored)
 while True:
  grow=affected|{p for p,v in refs.items()if v&affected}
  if grow==affected:break
  affected=grow
 pending=set(affected);mapping={};out=dict(base);changes={};levels=[]
 while pending:
  ripe=sorted(p for p in pending if not refs[p]&pending);need(ripe,'cyclic or ambiguous digest dependency')
  for p in ripe:
   b,mode=base[p];old=H(b);need(dig[old.encode()]==[p],'nonunique old source identity')
   z=PIN.sub(lambda x:mapping.get(x.group(),x.group()),authored.get(p,b));new=H(z);need(old!=new,'no-op closure')
   out[p]=(z,mode);changes[p]=[old,new];mapping[old.encode()]=new.encode();ast.parse(z,filename=p)
  levels.append(ripe);pending-=set(ripe)
 need(all(not(set(PIN.findall(b))&set(mapping))for b,_ in out.values()),'stale source references')
 back={n:h for h,n in mapping.items()};need(len(back)==len(mapping),'unique normalized identity')
 for p,(b,mode)in out.items():
  need(mode==base[p][1],'source mode changed')
  if p in authored:need(b==authored[p],'reviewed exact authored bytes differ')
  else:need(PIN.sub(lambda x:back.get(x.group(),x.group()),b)==base[p][0],'unreviewed semantic change')
 return out,changes,levels
def merge(repo,root):
 prior=fixed_git(repo,PREV,PREVTREE,PREV_LOCKS);new=fixed_git(repo,ANCHOR,TREE,NEW_LOCKS)
 shld=module(prior[S+'merge-shld.py'],repo/(S+'merge-shld.py'))
 # Use published pure historical functions only. Earlier helper's mutable
 # checkout verifier still correctly rejects changed historical README; no
 # attempt to invoke it as a current install/descriptor verification.
 sf=fixed_git(repo,shld.ANCHOR,shld.TREE,shld.LOCKS)
 m=module(sf[shld.B+'merge-source.py'],repo/(shld.B+'merge-source.py'))
 mf=fixed_git(repo,m.ANCHOR,m.TREE,m.LOCKS)
 real=m.inventory(root,524);need(m.agg(real)==shld.BASE524,'real materialized 524 source identity')
 b,report=m.merge(real,mf,repo)
 need(len(b)==527 and m.agg(b)==shld.BASE527 and report==json.loads(sf[shld.B+'SOURCE-MAP.json']),'prior complete 527 fixed map')
 authored=shld.patch_sections(b,sf[shld.S+'shld-audit.patch'])
 base,sc,sl=m.closed(b,authored,{})
 independent_base,isc,isl=independent(b,authored)
 oldmap=json.loads(prior[S+'SOURCE-MAP.json'])
 need(independent_base==base and isc==sc and sc==oldmap['changed_paths'] and isl==oldmap['levels'] and len(base)==oldmap['source_files']==527 and oldmap['new_527_aggregate']==m.agg(base)==BASE61 and oldmap['new_cli_sha']==H(base[P+'bind'][0]),'exact old SHLD closure/map')
 q=P+SOURCE;newsrc=patch(base[q][0],new[N+'checked-add.patch'])
 out,changes,levels=m.closed(base,{q:newsrc},{})
 actual,achanges,alevels=independent(base,{q:newsrc})
 need(out==actual and changes==achanges and levels==alevels and len(out)==len(base)==527,'independent complete new closure differs')
 # Old batch/Bool and actual reviewer bytes stay completely identical. Any
 # path not listed in the fixed digest rebind closure must be byte unchanged.
 for p in ('source_local_expression_batch.py','source_local_locked.py','source_local_workspace.py','llvm_lower_bool_return_schema4.py','llvm_local_bool_return.py','machine_cfg.py','machine_facts.py','llvm_signed_i64_optimized_stack.py','source_core_build.py','SOURCE-CORE-INPUTS.json'):
  need(out[P+p]==base[P+p],'independent old program component changed '+p)
 need(m.inventory(root,524)==real,'real 524 source changed during reconstruction')
 return {'scope':'historical fixed Git objects; one updated 527-file source-only candidate; no current registered identity','anchor':ANCHOR,'anchor_tree':TREE,'prior_anchor':PREV,'prior_anchor_tree':PREVTREE,'real_base524':shld.BASE524,'prior_527_shld_aggregate':BASE61,'new_527_aggregate':m.agg(out),'new_cli_sha':H(out[P+'bind'][0]),'source_files':len(out),'authored':{q:[OLD,NEW]},'changed_paths':changes,'levels':levels,'unchanged':len(out)-len(changes),'added':0,'old_batch_bool_machine_builder_unchanged':True,'independent_complete_closure_equal':True,'physical_projection_tested':False,'registered':False}
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--checkout',type=Path,required=True);p.add_argument('--base524',type=Path,required=True);p.add_argument('--map-output',type=Path);a=p.parse_args()
 result=merge(a.checkout,a.base524)
 if a.map_output:
  need(a.map_output.is_absolute()and a.map_output.parent.resolve()==a.map_output.parent and not a.map_output.is_relative_to(a.checkout)and not a.map_output.is_relative_to(a.base524),'new external map path')
  with a.map_output.open('xb')as f:f.write(canon(result)+b'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
