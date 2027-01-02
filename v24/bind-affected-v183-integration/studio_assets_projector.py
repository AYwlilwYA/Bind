#!/usr/bin/env python3
"""Optional public historical Studio asset addon, exact source anchors only.
Does not execute Studio, install a compiler, grant authority, or fetch Git.
"""
import argparse,ast,hashlib,json,os,re,stat,subprocess
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--checkout',required=True,type=Path,help='complete local AYwlilwYA/Bind public Git checkout')
p.add_argument('--source',required=True,type=Path,help='exact independent V183 or reviewed combined 521-file source root')
p.add_argument('--manifest',required=True,type=Path,help='new external output manifest path')
p.add_argument('--verify-only',action='store_true',help='verify existing exact 23 assets without modifying them')
a=p.parse_args()
G=a.checkout.resolve(strict=True);root=a.source.resolve(strict=True);D=root/'bind-public-cli-release-v169-next';dest=D/'static';output=a.manifest.absolute()
commit='d95349541c36d0cfb510a8992dce548bcba1b0c8'
known={
 '8b6c9105854b21498f94b0a8047b39b6aaba1aa8d0f825613d4cfa003b99566c':(520,8019895,'92ce8fea2ee766b4704de884f411bcef20690e5d35a48d7e89295507f5e8af68'),
 '09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345':(521,8026913,'0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd')}
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def require(ok,why):
 if not ok:raise ValueError(why)
def cap(f):
 s=f.lstat();require(f.resolve()==f and stat.S_ISREG(s.st_mode)and s.st_nlink==1 and 0<s.st_size<=8*1024*1024,'exact bounded regular source/asset')
 b=f.read_bytes();t=f.lstat()
 require((s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns,t.st_mode),'source changed during capture')
 return b,oct(stat.S_IMODE(s.st_mode))
def source_inventory():
 rows={}
 for f in root.rglob('*'):
  require(not f.is_symlink() and f.resolve()==f,'source contains symlink or alias')
  if f.is_relative_to(dest) or f.is_dir():continue
  b,m=cap(f);require(m in ('0o644','0o755'),'source mode mismatch');rows[f.relative_to(root).as_posix()]=(H(b),m,len(b))
 return rows
before=source_inventory();agg=H(C({k:[v[0],v[1]]for k,v in before.items()}))
require(agg in known,'exact known V183 baseline or independently verified combined source required')
count,size,cli=known[agg]
require(len(before)==count and sum(v[2]for v in before.values())==size and H(cap(D/'bind')[0])==cli,'pinned backend count/bytes/CLI mismatch')
require(output.parent.resolve()==output.parent and not os.path.lexists(output) and not output.is_relative_to(root)and not output.is_relative_to(G),'fresh external manifest path required')
require(not root.is_relative_to(G) and not G.is_relative_to(root),'independent checkout/source paths required')
g=G/'.git'
require(g.is_dir() and g.resolve()==g and not (g/'shallow').exists() and not list((g/'objects/pack').glob('*.promisor')),'complete local public Git object store required')
env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1'}
def git(*v):
 z=subprocess.run(['git','-C',str(G),*v],env=env,capture_output=True,timeout=60)
 require(z.returncode==0 and len(z.stdout)<=8*1024*1024,'exact local Git object missing')
 return z.stdout
require(git('rev-parse',commit+'^{commit}').decode().strip()==commit,'exact public asset source commit required')
def obj(path):
 b=git('show',commit+':'+path)
 line=git('ls-tree','-z',commit,'--',path)
 m=re.fullmatch(b'100644 blob ([0-9a-f]{40})\t'+re.escape(path.encode())+b'\0',line)
 require(m is not None,'exact Git blob path/mode missing')
 oid=m.group(1).decode()
 require(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==oid,'Git blob verification differs')
 return b,{'public_path':path,'git_blob':oid,'sha256':H(b),'bytes':len(b),'mode':'0o644'}
def readj(path):return json.loads(obj(path)[0])

tree=ast.parse(cap(D/'studio.py')[0]);routes=next(ast.literal_eval(n.value)for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='STATIC_FILES'for k in n.targets));names={n for n,_ in routes.values()}
require(len(names)==len(routes)==23,'unsupported Studio static route closure')
selected={n:obj('v24/bind-public-cli-release-v122-next/static/'+n)for n in names}
chain=[{'stage':'V122 exact 23-file base','files':{n:row for n,(_,row)in sorted(selected.items())}}]
q='v24/bind-v142-real-browser-graph-clipboard/'
delta=[]
for z in readj(q+'DEPENDENCY-SCOPE.json')['source_files']:
 n=z['target'].split('/')[-1];old=selected[n][1]
 require(old['sha256']==z['prior_sha256'],'V142 predecessor differs')
 b,r=obj(q+'source/'+z['target']);require(r['sha256']==z['new_sha256'],'V142 published SHA differs')
 selected[n]=(b,r);delta.append({'name':n,'previous':old,'next':r})
chain.append({'stage':'V142 exact two-owned-assets delta','authority':q+'DEPENDENCY-SCOPE.json','files':delta})
q='v24/bind-v147-unified-toolchain/SOURCE-MAP.json';delta=[]
rows={r['path'].split('/')[-1]:r for r in readj(q)['rows']if '/static/'in r['path']}
require(set(rows)=={'index.html','standard-workbench.js'},'V147 two-source closure mismatch')
for n,z in rows.items():
 old=selected[n][1];b,r=obj(z['path'])
 require(r['sha256']==z['raw_sha256'] and r['git_blob']==z['git_blob'] and r['bytes']==z['bytes'],'V147 published content mismatch')
 selected[n]=(b,r);delta.append({'name':n,'previous_available_public_asset':old,'next':r})
chain.append({'stage':'V147 separately published exact pair, no claim of hidden predecessor','authority':q,'files':delta})
q='v24/bind-v161-index-studio-c-roundtrip/SOURCE-MAP.json';delta=[]
rows=[r for r in readj(q)['files']if r['source'].startswith('static/')]
require({r['source'].split('/')[-1]for r in rows}=={'index.html','standard-workbench.js'},'V161 two-source closure mismatch')
for z in rows:
 n=z['source'].split('/')[-1];old=selected[n][1]
 require(old['sha256']==z['old_sha256'],'V161 predecessor hash mismatch')
 b,r=obj('v24/bind-v161-index-studio-c-roundtrip/current-v161-source-overlay/'+z['source']);require(r['sha256']==z['sha256'] and r['bytes']==z['bytes'],'V161 source-map hash differs')
 selected[n]=(b,r);delta.append({'name':n,'previous':old,'next':r})
chain.append({'stage':'V161 exact two-asset delta','authority':q,'files':delta})
html=selected['index.html'][0].decode();refs={x for pair in re.findall(r'<script[^>]+src="([^"]+)"|<link[^>]+href="([^"]+)"',html)for x in pair if x}
require(refs==set(routes)-{'/'},'HTML links must cover precisely declared local routes')
def assets_at(path):
 require(path.resolve()==path and path.is_dir(),'exact static assets directory required')
 require({f.name for f in path.iterdir()}==set(selected),'exact 23 static asset files required')
 for name,(b,r)in selected.items():
  z,m=cap(path/name);require(z==b and m=='0o644','static asset byte/mode mismatch '+name)
if a.verify_only:
 assets_at(dest)
else:
 require(not os.path.lexists(dest),'refuse replacing existing assets')
 # Exclusive fresh directory and exclusive asset paths. Never overwrite or
 # rename over a preexisting destination, even if another process creates it.
 # On partial failure preserve this new directory for diagnosis.
 dest.mkdir(mode=0o755,exist_ok=False)
 for n,(b,_)in selected.items():
  f=dest/n
  with f.open('xb')as q:q.write(b)
  f.chmod(0o644)
 assets_at(dest)
require(source_inventory()==before,'original source lock changed')
lock={'schema':'bind.optional-public-studio-assets-v1','scope':'optional historical public route closure; not official V183 GUI, browser-render or installed proof','public_git_commit':commit,'backend_source_aggregate_sha256':agg,'backend_source_count':count,'backend_cli_sha256':cli,'asset_count':len(selected),'asset_bytes':sum(r['bytes']for _,r in selected.values()),'asset_aggregate_sha256':H(C({k:[r['sha256'],r['mode']]for k,(_,r)in selected.items()})),'all_declared_static_routes_present':True,'original_source_inventory_unchanged':True,'verified_public_update_chain':chain,'assets':{n:r for n,(_,r)in sorted(selected.items())}}
with output.open('xb')as f:f.write(C(lock)+b'\n')
print(json.dumps({k:v for k,v in lock.items()if k not in ('assets','verified_public_update_chain')},indent=2))
