#!/usr/bin/env python3
"""Read-only observed C source provenance, never a compiler or translator.
The caller explicitly identifies the source/include roots, TUs, prior compiler
records, and known system header roots. No subprocess or shell execution.
"""
import argparse, hashlib, json, os, pathlib, re, stat
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
SCHEMA='bind-c-source-provenance-v1'
GCC=P('/usr/bin/x86_64-linux-gnu-gcc-14')
CC1=P('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1')
GCC_SHA='a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f'
CC1_SHA='02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291'
SYSTEM={P('/usr/include'):'system:usr-include',P('/usr/lib/gcc/x86_64-linux-gnu/14/include'):'system:gcc14-include',P('/usr/lib/linux/uapi/x86'):'system:linux-x86-uapi'}
TOKEN=re.compile(r'[A-Za-z0-9_./+-]{1,4096}\Z')
class Refusal(Exception):
 def __init__(self,code,message):super().__init__(message);self.code=code
def need(ok,code,message):
 if not ok:raise Refusal(code,message)
def parse(b):
 def unique(rows):
  out={}
  for k,v in rows:need(k not in out,'E_INPUT','duplicate JSON key: '+k);out[k]=v
  return out
 def bad(v):raise Refusal('E_INPUT','nonfinite JSON: '+v)
 return json.loads(b,object_pairs_hook=unique,parse_constant=bad)
def raw_path(s,allow_abs=True):
 need(type(s)is str and TOKEN.fullmatch(s),'E_PATH','simple bounded path required')
 p=P(s)
 need('..' not in s.split('/') and '.' not in s.split('/') and '//' not in s and p.name and (allow_abs or not p.is_absolute()),'E_PATH','no path traversal/alias')
 return p
def absolute(s,cwd=None):
 p=raw_path(s);need(p.is_absolute() or cwd is not None,'E_PATH','explicit absolute path required')
 return p if p.is_absolute() else cwd/p
def rel(s):return raw_path(s,False)
def under(p,roots):return next((r for r in roots if p.is_relative_to(r)),None)
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
class Reader:
 """No-follow directory FD walk; capture only explicitly checked paths."""
 def __init__(self):self.dirs={};self.files={}
 def parent(self,p,leaf_dir=False):
  fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC);curr=P('/')
  try:
   for part in (p.parts[1:] if leaf_dir else p.parts[1:-1]):
    curr=curr/part
    n=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
    os.close(fd);fd=n;s=os.fstat(fd);key=(s.st_dev,s.st_ino,s.st_mode)
    need(self.dirs.setdefault(curr,key)==key,'E_STALE','directory identity changed')
   return fd
  except BaseException:os.close(fd);raise
 def directory(self,p):
  fd=self.parent(p,True);os.close(fd)
 def get(self,p,cap,keep=False):
  parent=self.parent(p)
  try:
   fd=os.open(p.name,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
   try:
    a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size<=cap,'E_RESOURCE','bounded single-link regular file required: '+p.name)
    h=hashlib.sha256();n=0;data=[]
    while True:
     b=os.read(fd,min(1024*1024,cap+1-n))
     if not b:break
     n+=len(b);need(n<=cap,'E_RESOURCE','input exceeds byte cap');h.update(b)
     if keep:data.append(b)
    need(n==a.st_size and stamp(a)==stamp(os.fstat(fd))==stamp(os.stat(p.name,dir_fd=parent,follow_symlinks=False)),'E_STALE','file changed while reading: '+p.name)
    k=stamp(a);need(self.files.setdefault(p,k)==k,'E_STALE','file identity changed')
    return {'sha256':h.hexdigest(),'bytes':n,'mode':oct(stat.S_IMODE(a.st_mode))},b''.join(data)
   finally:os.close(fd)
  finally:os.close(parent)
 def watch(self):
  for p,key in list(self.files.items()):
   fd=self.parent(p)
   try:need(stamp(os.stat(p.name,dir_fd=fd,follow_symlinks=False))==key,'E_STALE','captured input changed')
   finally:os.close(fd)
  for p in list(self.dirs):self.directory(p)
def entrypoint():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 sub=p.add_subparsers(dest='action',required=True)
 for action in ('record','verify'):
  q=sub.add_parser(action,allow_abbrev=False)
  for n in ('project-root','compile-cwd','evidence-root','compile-db','predefines'):
   q.add_argument('--'+n,required=True)
  for n in ('source-root','include-root','unit','dep','system-root'):
   q.add_argument('--'+n,required=True,action='append')
  q.add_argument('--output' if action=='record' else '--record',required=True)
  if action=='verify':q.add_argument('--expect-record-sha256',required=True)
 return p.parse_args()
def prepare(a):
 rd=Reader();root=absolute(a.project_root);cwd=absolute(a.compile_cwd);evidence=absolute(a.evidence_root)
 need(not under(root,SYSTEM) and not any(r.is_relative_to(root)for r in SYSTEM),'E_PATH','project root must be separate from fixed system roots')
 for p in (root,cwd,evidence):rd.directory(p)
 need(not evidence.is_relative_to(root) and not under(evidence,SYSTEM),'E_PATH','explicit external evidence directory required')
 src=[root/rel(x)for x in a.source_root]; inc=[root/rel(x)for x in a.include_root]
 sysroots=[absolute(x)for x in a.system_root]
 need(len(src)==len(set(src)) and len(inc)==len(set(inc)) and len(sysroots)==len(set(sysroots)) and all(p in SYSTEM for p in sysroots),'E_PATH','unique explicit source/include/known system roots')
 need(len(src)<=16 and len(inc)<=16 and len(sysroots)<=3,'E_RESOURCE','bounded root list')
 for p in sorted(set(src+inc+sysroots)):rd.directory(p)
 units=[root/rel(x)for x in a.unit]
 need(1<=len(units)<=16 and len(set(units))==len(units) and len({p.stem for p in units})==len(units) and all(p.suffix=='.c' and under(p,src)for p in units),'E_INPUT','unique explicit bounded C units, distinct names')
 dep_paths={}
 for text in a.dep:
  need(text.count('=')==1,'E_INPUT','--dep project-relative-unit=evidence-relative-file')
  u,f=text.split('=');u=root/rel(u);f=evidence/rel(f)
  need(u in units and u not in dep_paths and f not in dep_paths.values(),'E_INPUT','duplicate or unselected dependency record')
  dep_paths[u]=f
 need(set(dep_paths)==set(units),'E_INPUT','exact dependency record for each selected TU')
 def logical(p):
  if p.is_relative_to(root):return 'project:'+p.relative_to(root).as_posix()
  for r in sysroots:
   if p.is_relative_to(r):return SYSTEM[r]+':'+p.relative_to(r).as_posix()
  if p.is_relative_to(evidence):return 'evidence:'+p.relative_to(evidence).as_posix()
  raise Refusal('E_PATH','path outside explicit source/evidence roots')
 def evidence_file(s):return evidence/rel(s)
 db_meta,db=rd.get(evidence_file(a.compile_db),1024*1024,True);rows=parse(db)
 need(type(rows)is list and len(rows)==len(units),'E_INPUT','exact selected compilation records')
 macro_meta,macro=rd.get(evidence_file(a.predefines),256*1024,True)
 for name,value in (('__SIZEOF_POINTER__','8'),('__SIZEOF_LONG__','8'),('__SIZEOF_INT__','4'),('__LP64__','1'),('__STDC_VERSION__','201112L')):
  need(macro.splitlines().count(('#define '+name+' '+value).encode())==1,'E_ABI','observed exact LP64 C11 macro missing: '+name)
 need(not re.search(rb'^#define __CHAR_UNSIGNED__\b',macro,re.M),'E_ABI','observed unsigned char differs')
 # Fixed, explicit compiler paths. Only the known Debian gcc-14 launcher
 # alias is admitted; never follow arbitrary file links from the inputs.
 need(P('/usr/bin/gcc-14').resolve()==GCC,'E_ENGINE','exact compiler launcher')
 # Verify the exact canonical single-link compiler path and bytes directly
 # without taking tool paths from the database or executing either file.
 tool={}
 for name,p,digest in [('gcc',GCC,GCC_SHA),('cc1',CC1,CC1_SHA)]:
  need(p.resolve()==p,'E_ENGINE','exact canonical compiler path')
  m,_=rd.get(p,64*1024**2)
  need(m['sha256']==digest,'E_ENGINE','exact compiler bytes differ: '+name)
  tool[name]=m
 by={}
 for row in rows:
  need(type(row)is dict and set(row)=={'directory','file','output','arguments'} and row['directory']==str(cwd),'E_INPUT','exact arguments record and explicit compile cwd; command forbidden')
  u=absolute(row['file'],cwd);out=absolute(row['output'],cwd);args=row['arguments']
  need(u in units and u not in by,'E_INPUT','unknown or duplicate compile unit')
  need(out.is_relative_to(evidence) and out.suffix=='.o','E_PATH','recorded object outside explicit evidence root')
  need(type(args)is list and 1<=len(args)<=32 and all(type(v)is str and 0<len(v)<=4096 and not any(c.isspace()for c in v)for v in args),'E_FLAGS','bounded raw arguments required')
  need(args[0] in ('/usr/bin/gcc-14',str(GCC)),'E_ENGINE','fixed known compiler token required')
  norm=['compiler:gcc14']; seen=set();incs=set(); i=1; output_seen=False;input_seen=False
  def one(k):need(k not in seen,'E_FLAGS','duplicate or conflicting flag: '+k);seen.add(k)
  while i<len(args):
   flag=args[i];i+=1
   if flag in ('-std=c11','-m64','-fsigned-char','-c'):one(flag);norm.append(flag)
   elif flag in ('-O0','-O1'):one('optimization');norm.append(flag)
   elif flag=='-I' or flag.startswith('-I'):
    if flag=='-I':need(i<len(args),'E_FLAGS','missing include path');value=args[i];i+=1
    else:value=flag[2:]
    p=absolute(value,cwd);need(p in inc and p not in incs,'E_FLAGS','unselected or duplicate include root');incs.add(p);norm.append('-I'+logical(p))
   elif flag=='-o':
    one('-o');need(i<len(args),'E_FLAGS','missing output path');p=absolute(args[i],cwd);i+=1
    need(p==out,'E_FLAGS','recorded output mismatch');norm.extend(['-o',logical(p)]);output_seen=True
   elif flag.startswith(('-fdump-tree-original-raw=','-fdump-tree-ssa-raw=')):
    k,v=flag.split('=',1);one(k);p=absolute(v,cwd)
    need(p.is_relative_to(evidence),'E_PATH','dump output outside evidence root');norm.append(k+'='+logical(p))
   elif not flag.startswith(('-', '@')) and absolute(flag,cwd)==u:
    need(not input_seen,'E_FLAGS','duplicate input');input_seen=True;norm.append(logical(u))
   else:raise Refusal('E_FLAGS','unsupported compiler argument')
  need({'-std=c11','-m64','-fsigned-char','-c','optimization','-o'}<=seen and input_seen and output_seen and incs==set(inc),'E_FLAGS','exact explicit dialect ABI optimization/includes/input/output required')
  by[u]={'raw_arguments_sha256':H(C(args)),'normalized_arguments':norm,'recorded_output':logical(out),'cwd_role':'explicit-reviewed-compile-cwd'}
 need(set(by)==set(units),'E_INPUT','exact compile records')
 # All dependency names in all records are first validated lexically against
 # selected roots. No project/system source is opened until this completes.
 dep_sets={}; dep_meta={}
 for u,p in dep_paths.items():
  m,b=rd.get(p,256*1024,True)
  text=b.decode('ascii').replace('\\\n',' ').strip()
  need('\n'not in text and '\r'not in text and '\\'not in text and text.count(':')==1,'E_DEP','simple GCC -M single-target syntax required')
  target,rest=text.split(':',1);need(target.strip()==u.stem+'.o','E_DEP','exact observed GCC object target')
  vals=[absolute(v,cwd)for v in rest.split()]
  need(1<=len(vals)<=256 and len(vals)==len(set(vals)) and u in vals,'E_DEP','bounded unique dependency paths and exact TU source')
  for v in vals:
   need(v==u or (v.suffix=='.h' and (under(v,src+inc) is not None or under(v,sysroots) is not None)),'E_PATH','dependency outside explicitly authorized C/header roots')
  dep_sets[u]=vals;dep_meta[u]=m
 all_dep=set(v for vals in dep_sets.values()for v in vals)
 need(len(all_dep)<=512,'E_RESOURCE','bounded unique source/header set')
 # Read actual exact dependency bytes only (no directory inventory).
 files={};total=0
 for p in sorted(all_dep):
  m,_=rd.get(p,2*1024*1024);total+=m['bytes'];need(total<=4*1024*1024,'E_RESOURCE','bounded closure bytes');files[logical(p)]=m
 record={'schema':SCHEMA,'source_only':True,'compiler_commands_executed':False,'closure_replayed':False,'translated':False,'business_accepted':False,'workspace_created':False,'authority_granted':False,
 'toolchain':{**tool,'target':'x86_64-linux-gnu','dialect':'c11','abi':'lp64-signed-char','observed_predefines':macro_meta,'evidence_kind':'explicit prior compiler records, not independently replayed'},
 'compile_database':db_meta,'source_roots':[r.relative_to(root).as_posix()for r in src],'include_roots':[r.relative_to(root).as_posix()for r in inc],'system_roots':[SYSTEM[r]for r in sysroots],
 'units':[{'source':logical(u),**by[u],'dependency_record':dep_meta[u],'observed_dependencies':[logical(v)for v in dep_sets[u]]}for u in units],
 'files':files,'unique_file_count':len(files),'unique_file_bytes':total}
 rd.watch()
 return record,rd,root,evidence
def publish_record(path,data,rd):
 # Keep one verified directory FD for *all* output-side operations. Even a
 # rename/replacement of the pathname cannot redirect create/link/unlink.
 pfd=rd.parent(path);fd=None;owned=None;temp=None;temp_live=False;linked=False
 def identity(name):
  try:q=os.stat(name,dir_fd=pfd,follow_symlinks=False)
  except FileNotFoundError:return None
  return (q.st_dev,q.st_ino) if stat.S_ISREG(q.st_mode) else False
 def watch_output():
  try:rd.watch()
  except (Refusal,OSError)as e:raise Refusal('E_OUTPUT_UNCONFIRMED','input or output parent identity changed; do not repeat publication') from e
 def uncertain(message):raise Refusal('E_OUTPUT_UNCONFIRMED',message+'; do not repeat publication')
 try:
  need(identity(path.name) is None,'E_OUTPUT','output already exists')
  temp='.source-intake-'+os.urandom(16).hex()
  try:fd=os.open(temp,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=pfd)
  except FileExistsError:raise Refusal('E_OUTPUT','temporary name unexpectedly exists; not overwritten')
  temp_live=True;st=os.fstat(fd);owned=(st.st_dev,st.st_ino)
  need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600,'E_OUTPUT','private regular staging file required')
  with os.fdopen(fd,'wb',closefd=False)as f:f.write(data);f.flush();os.fsync(f.fileno())
  watch_output()
  if identity(temp)!=owned:uncertain('staging identity changed')
  try:os.link(temp,path.name,src_dir_fd=pfd,dst_dir_fd=pfd,follow_symlinks=False)
  except FileExistsError:raise Refusal('E_OUTPUT','output already exists; not overwritten')
  linked=True
  if identity(path.name)!=owned or identity(temp)!=owned:uncertain('linked output or staging identity changed')
  os.unlink(temp,dir_fd=pfd);temp_live=False;os.fsync(pfd)
  os.lseek(fd,0,os.SEEK_SET)
  got=bytearray()
  while len(got)<=len(data):
   b=os.read(fd,min(65536,len(data)+1-len(got)))
   if not b:break
   got.extend(b)
  if got!=data or identity(path.name)!=owned:uncertain('published output bytes or identity changed')
  watch_output()
 except BaseException:
  if linked:uncertain('record publication attempted but cannot be reconfirmed')
  raise
 finally:
  try:
   # Never remove a replacement name, any destination, or a name through an
   # untrusted current pathname. Cleanup only our captured staging inode.
   if temp_live:
    if identity(temp)!=owned:uncertain('staging cleanup identity changed')
    os.unlink(temp,dir_fd=pfd);os.fsync(pfd)
  finally:
   if fd is not None:os.close(fd)
   os.close(pfd)
def main():
 a=entrypoint();r,rd,root,evidence=prepare(a); data=C(r)+b'\n'; digest=H(data)
 if a.action=='verify':
  path=absolute(a.record); need(not path.is_relative_to(root)and not under(path,SYSTEM),'E_PATH','explicit external provenance record')
  m,b=rd.get(path,4*1024*1024,True)
  need(m['sha256']==a.expect_record_sha256 and b==data,'E_STALE','record or current observed source differs');rd.watch()
  print(json.dumps({'ok':True,'verified_record_sha256':digest,'unique_file_count':r['unique_file_count'],'closure_replayed':False,'translated':False,'business_accepted':False,'workspace_created':False}));return
 path=absolute(a.output);need(not path.is_relative_to(root)and not under(path,SYSTEM),'E_OUTPUT','external new output only')
 publish_record(path,data,rd)
 print(json.dumps({'ok':True,'record_sha256':digest,'record':str(path),'unique_file_count':r['unique_file_count'],'unique_file_bytes':r['unique_file_bytes'],'closure_replayed':False,'translated':False,'business_accepted':False,'workspace_created':False}))
if __name__=='__main__':
 try:main()
 except (Refusal,OSError,ValueError,TypeError,KeyError)as e:print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e),'compiler_commands_executed':False,'translated':False,'business_accepted':False,'workspace_created':False}));raise SystemExit(2)
