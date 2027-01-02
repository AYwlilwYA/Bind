#!/usr/bin/env python3
"""In-memory source closure and synthetic orchestration fixture only."""
import argparse,ast,copy,hashlib,json,re,stat
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
BASE='be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3'
PATCH='240125f35bb79729623db40625fac85be8851a421af2fc285243b0cab22f1911'
OLD='61cb904638fe05bf36d6fee7b8de4d4cce08a2468de0c202ebf5b4c4660cf20e'
NEW='6c0fbb18d9b6ee0c16eae5847b4f6c74935bd9260d727e4671f757d78e2066dc'
PATH='bind-public-cli-release-v169-next/source_local_workspace.py'
PIN=re.compile(rb'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])')
def inventory(root):
 assert root.is_absolute()and root.resolve()==root and root.is_dir()
 out={}
 for p in root.rglob('*'):
  assert not p.is_symlink()and p.resolve()==p
  if p.is_dir():continue
  a=p.lstat();assert stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=2*1024*1024
  b=p.read_bytes();assert len(b)==a.st_size and p.lstat()==a
  mode=oct(stat.S_IMODE(a.st_mode));assert mode in ('0o644','0o755')
  out[str(p.relative_to(root))]=(b,mode)
 assert len(out)==522
 return out
def aggregate(x):return H(canon({k:[H(b),m]for k,(b,m)in x.items()}))
def reconstruct(raw,delta):
 assert H(raw)==OLD and H(delta)==PATCH
 lines=delta.splitlines(keepends=True);src=raw.splitlines(keepends=True);out=[];pos=0;i=2
 assert lines[:2]==[b'--- a/source_local_workspace.py\n',b'+++ b/source_local_workspace.py\n']
 while i<len(lines):
  m=re.fullmatch(rb'@@ -(\d+),(\d+) \+(\d+),(\d+) @@.*\n',lines[i]);assert m
  a,k,b,l=map(int,m.groups());assert pos<=a-1<=len(src)
  out.extend(src[pos:a-1]);pos=a-1;assert len(out)==b-1;i+=1;nc=mc=0
  while i<len(lines)and not lines[i].startswith(b'@@ '):
   t,v=lines[i][:1],lines[i][1:];assert t in (b' ',b'+',b'-')
   if t in (b' ',b'-'):assert src[pos]==v;pos+=1;nc+=1
   if t in (b' ',b'+'):out.append(v);mc+=1
   i+=1
  assert(nc,mc)==(k,l)
 out.extend(src[pos:]);result=b''.join(out);assert H(result)==NEW;return result
def close(base,new):
 assert H(base[PATH][0])==OLD
 index={}
 for p,(b,_)in base.items():index.setdefault(H(b).encode(),[]).append(p)
 refs={p:{n for h in PIN.findall(b)+PIN.findall(new if p==PATH else b)for n in index.get(h,[])}for p,(b,_)in base.items()}
 affected={PATH}
 while True:
  a=affected|{p for p,r in refs.items()if r&affected}
  if a==affected:break
  affected=a
 todo=set(affected);mapping={};out=dict(base);changes={};levels=[]
 while todo:
  ripe=sorted(p for p in todo if not refs[p]&todo);assert ripe
  for p in ripe:
   b,mode=base[p];h=H(b);assert index[h.encode()]==[p]
   z=PIN.sub(lambda x:mapping.get(x.group(),x.group()),new if p==PATH else b);n=H(z)
   assert n!=h
   out[p]=(z,mode);changes[p]=[h,n];mapping[h.encode()]=n.encode();ast.parse(z,filename=p)
  levels.append(ripe);todo-=set(ripe)
 back={n:h for h,n in mapping.items()};assert len(back)==len(mapping)
 for p,(b,mode)in out.items():
  assert mode==base[p][1] and not set(PIN.findall(b))&set(mapping)
  if p==PATH:assert b==new
  else:assert PIN.sub(lambda x:back.get(x.group(),x.group()),b)==base[p][0]
 return out,changes,levels
class Refusal(Exception):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(x,code,msg):
 if not x:raise Refusal(code,msg)
def fixtures(new):
 # Execute only exact authored helper function AST, never copied/patched CLI,
 # original live engine, project, database or selected Pin. These are fake
 # data and pure callbacks to test orchestration, not an authority test.
 a=ast.parse(new);f=[n for n in a.body if isinstance(n,ast.FunctionDef)and n.name=='navigation_batch'];assert len(f)==1
 ns={};exec(compile(ast.Module(body=f,type_ignores=[]),'<synthetic-only>','exec'),ns);go=ns['navigation_batch']
 selected={'store_id':'synthetic-fixture','revision':2,'snapshot_sha256':'synthetic'}
 snap={'source':{'defs':{'a':{'ports':['x']},'b':{'calls':['a']}}}}
 requests=[{'relation':'standard-ports','definition_id':'A','max_bytes':2048},{'relation':'standard-refs','definition_id':'A','max_bytes':2048},{'relation':'node','node_id':'N1','max_bytes':2048}]
 def req(rows=requests,budget=8192):return {'relation':'standard-navigation-batch','max_bytes':budget,'requests':copy.deepcopy(rows)}
 traces=[];watches=[]
 def read(s,r):
  assert s is snap;traces.append(r['relation'])
  return {'ok':True,'program':copy.deepcopy(selected),'payload':copy.deepcopy(r)}
 def watch():watches.append(1)
 positive=0;negative=[]
 for count in (2,3):
  q=req(requests[:count]);expected=[read(snap,r)for r in q['requests']];traces.clear();watches.clear()
  actual=go(snap,q,selected,read,watch,need,canon)
  assert actual['results']==expected and traces==[r['relation']for r in q['requests']] and len(watches)==2+2*count
  positive+=1
 def control(name,q,code,callback=read,watcher=watch):
  saved=copy.deepcopy(snap)
  try:go(snap,q,selected,callback,watcher,need,canon)
  except Refusal as e:assert e.code==code,(name,e.code);negative.append(name)
  else:raise AssertionError(name+' accepted')
  snap.clear();snap.update(saved)
 control('too few',req(requests[:1]),'E_INPUT')
 control('too many',req(requests+[requests[2]]),'E_INPUT')
 control('duplicate',req([requests[0],requests[0]]),'E_INPUT')
 control('nested',req([requests[0],{'relation':'standard-navigation-batch'}]),'E_SCOPE')
 control('write',req([requests[0],{'relation':'commit'}]),'E_SCOPE')
 control('unknown key',req([requests[0],{**requests[1],'extra':1}]),'E_INPUT')
 control('bad type budget',req(requests,'8192'),'E_BUDGET')
 control('bad leaf budget',req([requests[0],{**requests[1],'max_bytes':2}]),'E_BUDGET')
 control('whole result exceeds',req(requests,512),'E_BUDGET',lambda s,r:{**read(s,r),'extra':'x'*400})
 control('individual exceeds',req(requests), 'E_BUDGET',lambda s,r:{**read(s,r),'extra':'x'*7000})
 control('wrong Pin',req(requests),'E_PIN',lambda s,r:{**read(s,r),'program':{**selected,'revision':1}})
 def mutated(s,r):s['source']['extra']=1;return read(s,r)
 control('query mutates snapshot',req(requests),'E_STALE',mutated)
 counter=[0]
 def stale():
  counter[0]+=1
  if counter[0]==4:raise Refusal('E_STALE','synthetic external watcher changed')
 control('watcher stale between requests',req(requests),'E_STALE',watcher=stale)
 counter=[0]
 def bad_second(s,r):
  counter[0]+=1
  if counter[0]==2:raise Refusal('E_REFERENCE','synthetic original query failed')
  return read(s,r)
 control('later original query refusal',req(requests),'E_REFERENCE',bad_second)
 return {'fixture_only':True,'positive':positive,'negative':negative,'authenticated_project_tested':False}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,required=True);p.add_argument('--patch',type=Path,required=True);p.add_argument('--map-output',type=Path);a=p.parse_args()
 base=inventory(a.base);assert aggregate(base)==BASE
 new=reconstruct(base[PATH][0],a.patch.read_bytes());out,changes,levels=close(base,new);assert inventory(a.base)==base
 report={'scope':'historical current-flow source-only candidate; no physical new CLI, no accepted identity test','base':BASE,'new':aggregate(out),'source_files':len(out),'changed_paths':changes,'levels':levels,'new_cli_sha':H(out['bind-public-cli-release-v169-next/bind'][0]),'fixtures':fixtures(new)}
 if a.map_output:
  assert not a.map_output.exists()and not a.map_output.is_relative_to(a.base)
  with a.map_output.open('xb')as f:f.write(canon(report)+b'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
