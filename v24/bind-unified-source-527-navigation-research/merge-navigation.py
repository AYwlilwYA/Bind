#!/usr/bin/env python3
"""Exact historical 74+78+79 source-only composition. No project or setup."""
import argparse,hashlib,json,re,difflib,ast
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
P='bind-public-cli-release-v169-next/'
A='v24/bind-unified-source-527-shld-add-research/'
N='v24/bind-graph-navigation-batch-research/'
O='v24/bind-own-affected-design/'
C74='43583695b71172ce1dc65a55e6ef186f07bf4b6f';T74='a440929d04580bfd640fe06b0881257075cce866'
C78='01a2539d7e13c62b69387c4e25846c6d5cdec91c';T78='b43757fc35b231a97beb90c468aeac7a238f6da1'
C79='1e31048863e621e090d26dd67793130de035f30f';T79='aefe2a507cecb62154422723fefaf1c3694f7cc7'
L74={A+'README.zh-CN.md':'d64d9a733978873a6f8ab7c3fd5cce5cc8a56056b9861b0ae1f032e82d597994',A+'SOURCE-MAP.json':'c6ff4260cc61f79fcebdbdec8421e7cbc4180b950fbba8452fb1c244684f863a',A+'merge-add.py':'222f97128c2d2b436d34e819523f12099731ce21e4220a453ace46184bfc5389'}
L78={N+'README.zh-CN.md':'456e28383304cbbad7ebd55b5188ac18a295f1c785d40b2b36330e5420561f2c',N+'SOURCE-MAP.json':'4925642c2a0ef7a0798eeaae451c04c6a7afe797a625aa7e7494856ec7d7b0ab',N+'check-source.py':'c8814da59f3f5eee6dc820a1b9819d6725e8d7c9080cada1e135b1b117c698dd',N+'navigation-batch.patch':'240125f35bb79729623db40625fac85be8851a421af2fc285243b0cab22f1911'}
L79={O+'OWN-AFFECTED-DESIGN.zh-CN.md':'b08469e9bcd9972fbc64ec592a10e4b052825229ebb47c597877866d11848b3b',O+'own-affected-design.patch':'3228b51e681be81858fc4a273a96bba94b1689871e99ca9a5a8977a97a32cb51'}
W='source_local_workspace.py';D='source_local_dependency.py';G='source_local_own_graph.py'
OLD={W:'61cb904638fe05bf36d6fee7b8de4d4cce08a2468de0c202ebf5b4c4660cf20e',D:'a1e7aa58b3078b6477b0cadc2a4beeed5afcd909f208062677cb305007548b9f',G:'f6ef2a8f217331bf4c89a2bd78e68988e24a536bf9871763bdcf19225ad817c5'}
OWN_D='2cb1e3cf408850116b3f1b91f51e64ac9e79119b0ab1f82db32c89922fe46421'
OWN_G='f6dbb9ead2fddd0c7575cdd62611a76af59e679ec2b974f92c492bead82c475b'
PIN=re.compile(rb'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])')
def need(x,m):
 if not x:raise ValueError(m)
# Bootstrap exact historical 74 bytes using identical read-only Git object
# capture rules; no mutable checkout identity or previous installed guard.
import os,subprocess,types
def fixed(repo,commit,tree,locks):
 env={k:v for k,v in os.environ.items()if not k.startswith('GIT_')}
 env.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
 need(repo.is_absolute()and repo.resolve()==repo and repo.is_dir(),'exact explicit Git repository directory')
 def git(*args):
  z=subprocess.run(['git','-C',str(repo),*args],env=env,capture_output=True,timeout=60);need(z.returncode==0 and len(z.stdout)<=2*1024*1024,'fixed public Git blob unavailable');return z.stdout
 need(git('rev-parse',commit+'^{commit}').decode().strip()==commit and git('rev-parse',commit+'^{tree}').decode().strip()==tree,'exact commit/tree')
 out={}
 for p,h in locks.items():
  b=git('show',commit+':'+p);need(H(b)==h,'exact Git blob '+p);out[p]=b
 return out
def module(raw,path):
 m=types.ModuleType(Path(path).stem.replace('-','_'));m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def patch_sections(base,raw):
 lines=raw.splitlines(keepends=True);i=0;out={}
 while i<len(lines):
  m=re.fullmatch(rb'--- a/([^\n]+)\n',lines[i]);need(m is not None,'patch file header')
  n=m[1].decode();need(n in OLD and n not in out and lines[i+1]==('+++ b/'+n+'\n').encode(),'exact patch path');i+=2
  b=base[P+n][0];need(H(b)==OLD[n],'original 522 file identity '+n)
  src=b.splitlines(keepends=True);body=[];pos=0
  while i<len(lines)and not lines[i].startswith(b'--- a/'):
   m=re.fullmatch(rb'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@.*\n',lines[i]);need(m is not None,'patch hunk')
   a,k,b,l=int(m[1]),int(m[2]or b'1'),int(m[3]),int(m[4]or b'1')
   need(pos<=a-1<=len(src),'ordered hunk');body.extend(src[pos:a-1]);pos=a-1;need(len(body)==b-1,'new hunk position');i+=1;nc=mc=0
   while i<len(lines)and not lines[i].startswith((b'@@ ',b'--- a/')):
    t,v=lines[i][:1],lines[i][1:];need(t in (b' ',b'+',b'-'),'patch line')
    if t in (b' ',b'-'):need(pos<len(src)and src[pos]==v,'exact original context, no fuzz');pos+=1;nc+=1
    if t in (b' ',b'+'):body.append(v);mc+=1
    i+=1
   need((nc,mc)==(k,l),'exact hunk counts')
  body.extend(src[pos:]);out[n]=b''.join(body)
 return out
def replace(s,a,b):
 need(s.count(a)==1,'exact contextual transformation must be unique');return s.replace(a,b,1)
def slice1(s,a,b):
 need(s.count(a)==1,'exact start marker');i=s.index(a);j=s.index(b,i);return s[i:j]
def changes_between(a,b):
 a=a.splitlines(keepends=True);b=b.splitlines(keepends=True)
 return [(i,j,b[x:y])for tag,i,j,x,y in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes()if tag!='equal']
def disjoint_merge(old,side1,side2):
 a=old.splitlines(keepends=True);l1=changes_between(old,side1);l2=changes_between(old,side2)
 for i,j,_ in l1:
  for k,l,_ in l2:
   need(not(max(i,k)<min(j,l)or(i==j and k<=i<l)or(k==l and i<=k<j)or(i==j==k==l)),'overlap with prior expression batch semantic change')
 cur=0;out=[]
 for i,j,b in sorted(l1+l2,key=lambda v:(v[0],v[1])):
  need(cur<=i,'overlap');out.extend(a[cur:i]);out.extend(b);cur=j
 out.extend(a[cur:]);return b''.join(out)
def merge(repo,root524,root522):
 f74=fixed(repo,C74,T74,L74);f78=fixed(repo,C78,T78,L78);f79=fixed(repo,C79,T79,L79)
 x=module(f74[A+'merge-add.py'],repo/(A+'merge-add.py'));r74=json.loads(f74[A+'SOURCE-MAP.json'])
 # Restore 74 using previously published pure components and compare both
 # independently computed earlier maps on exact historical blobs.
 p0=x.fixed_git(repo,x.PREV,x.PREVTREE,x.PREV_LOCKS);shld=x.module(p0[x.S+'merge-shld.py'],repo/(x.S+'merge-shld.py'));sf=x.fixed_git(repo,shld.ANCHOR,shld.TREE,shld.LOCKS);m=x.module(sf[shld.B+'merge-source.py'],repo/(shld.B+'merge-source.py'));mf=x.fixed_git(repo,m.ANCHOR,m.TREE,m.LOCKS)
 real=m.inventory(root524,524);need(m.agg(real)==shld.BASE524,'real original 524')
 b,rr=m.merge(real,mf,repo);need(rr==json.loads(sf[shld.B+'SOURCE-MAP.json'])and m.agg(b)==shld.BASE527,'historical 527')
 au=shld.patch_sections(b,sf[shld.S+'shld-audit.patch']);base,sc,sl=m.closed(b,au,{});ib,ic,il=x.independent(b,au);pm=json.loads(p0[x.S+'SOURCE-MAP.json'])
 need(ib==base and sc==ic==pm['changed_paths']and il==pm['levels']and m.agg(base)==pm['new_527_aggregate']==x.BASE61,'historical SHLD')
 fadd=x.fixed_git(repo,x.ANCHOR,x.TREE,x.NEW_LOCKS);q=P+x.SOURCE;add=x.patch(base[q][0],fadd[x.N+'checked-add.patch']);prior,pc,pl=m.closed(base,{q:add},{})
 ip,ipc,ipl=x.independent(base,{q:add});need(ip==prior and pc==ipc==r74['changed_paths']and pl==ipl==r74['levels']and m.agg(prior)==r74['new_527_aggregate']and H(prior[P+'bind'][0])==r74['new_cli_sha'],'historical exact 74 map')
 # Independent original 522 and both exact published patch results.
 original=m.inventory(root522,522);old=m.agg(original)
 nav=module(f78[N+'check-source.py'],repo/(N+'check-source.py'));nm=json.loads(f78[N+'SOURCE-MAP.json'])
 need(old==nav.BASE==nm['base'],'exact original 522')
 w0=original[P+W][0];n=nav.reconstruct(w0,f78[N+'navigation-batch.patch']);n2,nc,nl=nav.close(original,n)
 need(m.agg(n2)==nm['new']and nc==nm['changed_paths']and nl==nm['levels']and nav.fixtures(n)==nm['fixtures'],'exact original 78 candidate and pure fixture')
 own=patch_sections(original,f79[O+'own-affected-design.patch']);need(set(own)==set(OLD)and H(own[D])==OWN_D and H(own[G])==OWN_G,'79 exact three authored source bytes')
 # Explicit overlapping workspace edits: nav always dispatches bounded
 # subqueries FIRST; affected remains a separate top-level relation.
 start=b"   elif action=='query':\n";end=b'    elif dev_ops is not None:'
 start_pre=b'  graph_ops=None;find_ops=None;dev_ops=None\n';end_pre=b'  if not own_graph and type(req)is dict and '
 oldq=slice1(w0,start,end);ownq=slice1(own[W],start,end)
 oldpre=slice1(w0,start_pre,end_pre);ownpre=slice1(own[W],start_pre,end_pre)
 h=slice1(n,b'def navigation_batch(',b'def invoke(')
 pre=slice1(n,b"  navigation_batch_requested=",start_pre)
 navq=slice1(n,start,end)
 block=slice1(navq,b'    if navigation_batch_requested:',b'    elif own_graph:')
 need(ownq.startswith(start+b'    if dependency_ops is not None:'),'79 exact affected ordering')
 mergedq=start+block+ownq[len(start):].replace(b'    if dependency_ops is not None:',b'    elif dependency_ops is not None:',1)
 graph_old=("GRAPH_SHA='"+OLD[G]+"'").encode();graph_new=("GRAPH_SHA='"+OWN_G+"'").encode()
 def add_nav(s):
  s=replace(s,b'def invoke(',h+b'def invoke(')
  s=replace(s,start_pre,pre+start_pre)
  return replace(s,ownq,mergedq)
 def add_own(s):
  s=replace(s,graph_old,graph_new);s=replace(s,oldpre,ownpre)
  return replace(s,navq,mergedq)
 combined=add_nav(own[W]);need(combined==add_own(n),'explicit independent 78/79 composition differs')
 # Old 527 pin substitutions are normalized for SOURCE comparison only,
 # never a current engine/pin. Carry prior semantic batch edits by
 # disjoint line ranges, independent of the direct exact contextual merge.
 prior_map={};reverse={}
 for p in sorted(set(original)&set(prior)):
  a,z=H(original[p][0]),H(prior[p][0])
  if a!=z:
   need(a.encode()not in prior_map and z.encode()not in reverse,'ambiguous 522-to-527 normalized pin')
   prior_map[a.encode()]=z.encode();reverse[z.encode()]=a.encode()
 def normalize(b):return PIN.sub(lambda z:reverse.get(z.group(),z.group()),b)
 def forward(b):return PIN.sub(lambda z:prior_map.get(z.group(),z.group()),b)
 def direct_combined(s):
  s=replace(s,graph_old,graph_new);s=replace(s,oldpre,ownpre);s=replace(s,oldq,ownq);return add_nav(s)
 normalized=normalize(prior[P+W][0])
 combined527=disjoint_merge(w0,combined,normalized)
 need(combined527==direct_combined(normalized),'explicit and independent prior expression-batch merge differs')
 need(normalize(prior[P+D][0])==original[P+D][0]and normalize(prior[P+G][0])==original[P+G][0],'unexpected prior authored changes to own/dependency')
 # 79 embeds new dependency/adapter pins computed for 522. Restore their
 # precise old-digest slots before forward rebind, so final actual 527
 # dependency order is computed from actual existing identity, not copied
 # provisional 522 digests.
 def replace_pin(b,h,old,expected_count):
  need(b.count(h.encode())==expected_count,'exact new pinned literal count '+h);return b.replace(h.encode(),old.encode())
 authored_d=forward(own[D])
 authored_g=forward(replace_pin(own[G],OWN_D,OLD[D],1))
 authored_w=forward(replace_pin(replace_pin(combined527,OWN_D,OLD[D],1),OWN_G,OLD[G],1))
 authored={P+D:authored_d,P+G:authored_g,P+W:authored_w}
 out,changes,levels=m.closed(prior,authored,{})
 # x.independent demands authored byte equality after rebind. Our authored
 # files deliberately retain old references for dependency ordering, so
 # independent normalization must compare authored prebind identities.
 idx={H(v[0]).encode():k for k,v in prior.items()};need(len(idx)==len(prior),'unique prior source member identities')
 refs={p:{idx[h]for h in PIN.findall(authored.get(p,b))if h in idx}for p,(b,_)in prior.items()}
 active=set(authored)
 while True:
  more=active|{p for p,v in refs.items()if v&active}
  if more==active:break
  active=more
 pending=set(active);alpha={};second=dict(prior);second_levels=[];second_changes={}
 while pending:
  ripe=sorted(p for p in pending if not refs[p]&pending);need(ripe,'independent dependency topology cycle')
  for p in ripe:
   old,mode=prior[p];h=H(old);b=PIN.sub(lambda z:alpha.get(z.group(),z.group()),authored.get(p,old));nh=H(b);need(nh!=h,'independent no-op')
   second[p]=(b,mode);alpha[h.encode()]=nh.encode();second_changes[p]=[h,nh]
  second_levels.append(ripe);pending-=set(ripe)
 need(second==out and second_changes==changes and second_levels==levels,'independent full closure')
 inv={n:h for h,n in alpha.items()};need(len(inv)==len(alpha),'unique new digest')
 for p,(b,mode)in out.items():
  need(mode==prior[p][1] and not set(PIN.findall(b))&set(alpha),'old digest/mode stale')
  need(PIN.sub(lambda z:inv.get(z.group(),z.group()),b)==authored.get(p,prior[p][0]),'unreviewed authored or pin change')
 for p in authored:ast.parse(out[p][0],filename=p)
 # Check the now-bound real exact dependency identity; own identity itself
 # must change on use, not inherited from old accepted snapshot.
 dep=H(out[P+D][0]);graph=H(out[P+G][0])
 need(dep.encode() in out[P+G][0]and dep.encode() in out[P+W][0]and graph.encode() in out[P+W][0],'actual final dependency and own engine pin')
 for p in ('source_local_expression_batch.py','llvm_lower_bool_return_schema4.py','llvm_local_bool_return.py','machine_cfg.py','machine_facts.py','llvm_signed_i64_optimized_stack.py','llvm_lower_signed_i64_schema4.py','source_core_build.py','SOURCE-CORE-INPUTS.json'):
  need(out[P+p]==prior[P+p],'unrelated stable component changed '+p)
 need(m.inventory(root524,524)==real and m.inventory(root522,522)==original,'physical original source identity changed')
 return {'scope':'same historical 527 source-only candidate; explicit navigation and own affected merge, no registered identity','anchors':[[C74,T74],[C78,T78],[C79,T79]],'base524':m.agg(real),'base522':m.agg(original),'prior527':m.agg(prior),'new527':m.agg(out),'new_cli_sha':H(out[P+'bind'][0]),'source_files':len(out),'authored_pre_rebind':{p:H(b)for p,b in authored.items()},'changed_paths':changes,'levels':levels,'own_dependency_sha':dep,'own_engine_adapter_sha':graph,'old_engine_requires_new_own_project':True,'independent_full_closure_equal':True,'old_batch_bool_machine_builder_unchanged':True,'physical_projection_tested':False,'registered':False}
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 for n in ('checkout','base524','base522'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--map-output',type=Path);a=p.parse_args();result=merge(a.checkout,a.base524,a.base522)
 if a.map_output:
  need(a.map_output.is_absolute()and a.map_output.parent.resolve()==a.map_output.parent and all(not a.map_output.is_relative_to(b)for b in(a.checkout,a.base524,a.base522)),'fresh external map')
  with a.map_output.open('xb')as f:f.write(canon(result)+b'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
