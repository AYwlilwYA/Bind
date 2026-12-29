#!/usr/bin/env python3
"""Build a new explicit external TypeScript source-set manifest, not Bind authority."""
import argparse,hashlib,json,os,re,stat
from pathlib import Path
schemas={'readonly':'bind-ts-readonly-project-v1','generic':'bind-ts-readonly-generic-project-v1','discriminated':'bind-ts-discriminated-project-v1'}
p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--kind',choices=sorted(schemas),required=True);p.add_argument('--file',action='append',required=True);p.add_argument('--output',required=True);a=p.parse_args()
d=a.directory.resolve(strict=True)
if not d.is_dir()or Path(a.output).name!=a.output or not a.output.endswith('.json') or os.path.lexists(d/a.output):raise SystemExit('new JSON manifest inside explicit source directory required')
if not 3<=len(a.file)<=32 or len(set(a.file))!=len(a.file)or not all(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,63}\.mts',n)for n in a.file):raise SystemExit('3..32 exact distinct explicit .mts source names required')
expected={'bind_i64.mts':'b9b9b4553e142f6e67d315e1fe726894237157951fe06fdd15cbc1bf560efa86','bind_value.mts':'b1fbfb2cb0cc02d03766d8616e2f0b0fb28f9615c926fcf1f20b1ca5da3701f0'}
files={};total=0
for n in a.file:
 f=d/n;st=f.lstat()
 if not stat.S_ISREG(st.st_mode)or st.st_size>1024*1024:raise SystemExit('regular bounded explicit source file required: '+n)
 fd=os.open(f,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb')as q:
  z=os.fstat(q.fileno())
  if (z.st_dev,z.st_ino,z.st_size)!=(st.st_dev,st.st_ino,st.st_size)or not stat.S_ISREG(z.st_mode):raise SystemExit('source identity changed: '+n)
  b=q.read(1024*1024+1);end=os.fstat(q.fileno())
 y=f.lstat()
 if len(b)!=st.st_size or (end.st_dev,end.st_ino,end.st_size,end.st_mtime_ns)!=(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)or (y.st_dev,y.st_ino,y.st_size,y.st_mtime_ns)!=(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns):raise SystemExit('source changed: '+n)
 total+=len(b);files[n]=hashlib.sha256(b).hexdigest()
if total>1024*1024 or any(files.get(n)!=h for n,h in expected.items()):raise SystemExit('bounded exact source-set + original project SDK required')
raw=json.dumps({'schema':schemas[a.kind],'files':files},sort_keys=True,separators=(',',':')).encode()+b'\n'
with (d/a.output).open('xb')as f:f.write(raw)
print(json.dumps({'ok':True,'manifest':str(d/a.output),'source_sha256':files,'foreign_source_executed':False,'workspace_created':False,'business_accepted':False},ensure_ascii=False))
