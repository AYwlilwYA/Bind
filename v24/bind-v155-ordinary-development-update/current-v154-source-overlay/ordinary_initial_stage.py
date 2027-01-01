"""Ordinary fresh initial DB staging only; original Gate/Project unchanged.
Never migrate authority, overwrite an output, or discard any possibly accepted DB.
"""
from pathlib import Path
import ctypes,hashlib,json,os,secrets,sqlite3,stat
class Refusal(ValueError):
 def __init__(self,code,message):super().__init__(message);self.code=code
def need(ok,code,message):
 if not ok:raise Refusal(code,message)
def ident(s):return (s.st_dev,s.st_ino)
def full(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def exact_parent(p):
 p=Path(p).absolute();need(p.parent.is_dir()and p.parent.resolve()==p.parent,'E_OUTPUT','exact existing output parent required: '+str(p.parent))
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  z=ident(os.fstat(fd));need(ident(p.parent.stat())==z,'E_OUTPUT','output parent changed')
  return p,fd,z
 except BaseException:os.close(fd);raise
def parent_guard(p,fd,z):
 need(p.parent.resolve()==p.parent and ident(p.parent.stat())==z and ident(os.fstat(fd))==z,'E_OUTPUT','exact output parent identity changed')
def absent(fd,n):
 try:os.stat(n,dir_fd=fd,follow_symlinks=False)
 except FileNotFoundError:return True
 return False
def rename_exclusive(sf,sn,df,dn):
 fn=getattr(ctypes.CDLL(None,use_errno=True),'renameat2',None)
 need(fn is not None,'E_OUTPUT','exclusive publication unavailable (Linux renameat2 required)')
 fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
 if fn(sf,os.fsencode(sn),df,os.fsencode(dn),1)!=0:
  n=ctypes.get_errno();raise OSError(n,os.strerror(n))
def mismatch(e,canonical):
 ev=getattr(e,'evidence',None)
 if not isinstance(ev,dict)or not all(k in ev for k in ('case','expected','actual')):return {'available':False}
 try:
  detail={k:ev[k]for k in ('case','expected','actual')};raw=canonical(detail)
  if len(raw)<=4096:return detail
  def summarize(v):
   b=canonical(v);return {'sha256':hashlib.sha256(b).hexdigest(),'encoded_bytes':len(b),'omitted':True}
  return {'truncated':True,'sha256':hashlib.sha256(raw).hexdigest(),'encoded_bytes':len(raw),'case':detail['case']if len(canonical(detail['case']))<=256 else summarize(detail['case']),'expected':summarize(detail['expected']),'actual':summarize(detail['actual'])}
 except (ValueError,TypeError,OverflowError,RecursionError):return {'available':False,'reason':'mismatch is not canonical JSON'}
def read_head(path,canonical):
 # Original new_project has closed its SQLite connection, and the
 # caller requires the exact private main file with no WAL, SHM or
 # journal before and after readback. Immutable read-only prevents
 # SQLite from creating fresh shared-memory sidecars during verification.
 # No recovery, checkpoint, journal or row modification is performed.
 conn=sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True)
 try:
  conn.execute('PRAGMA query_only=ON')
  need({r[0]for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}=={'approved','head','history'},'E_STORE','exact original initial DB table set')
  return (conn.execute('SELECT id,rev,digest,snapshot FROM head').fetchall(),conn.execute('SELECT digest,data FROM approved').fetchall(),conn.execute('SELECT rev FROM history').fetchall())
 finally:conn.close()
def init_db(database,policy,profile,source,new_project,canonical,flat_pin):
 target,parent,pid=exact_parent(database);name=None;sf=None;published=False;snapshot=None;actual=False
 try:
  parent_guard(target,parent,pid)
  need(all(absent(parent,target.name+s)for s in ('','-wal','-shm','-journal')),'E_OUTPUT','database or SQLite sidecar already exists; no overwrite: '+str(target))
  for _ in range(16):
   name='.bind-ordinary-init-'+secrets.token_hex(16)
   try:os.mkdir(name,0o700,dir_fd=parent);break
   except FileExistsError:continue
  else:raise Refusal('E_OUTPUT','cannot reserve private initial DB stage')
  path=target.parent/name;sf=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent);sid=ident(os.fstat(sf))
  def guard():
   parent_guard(target,parent,pid);need(ident(os.stat(name,dir_fd=parent,follow_symlinks=False))==sid==ident(os.fstat(sf))and stat.S_IMODE(os.fstat(sf).st_mode)==0o700,'E_OUTPUT','private initial DB stage identity changed')
  stage=path/'program.sqlite'
  known={'program.sqlite','program.sqlite-wal','program.sqlite-shm','program.sqlite-journal'}
  def rows():
   guard();ns=os.listdir(sf);need(set(ns)<=known,'E_OUTPUT','unknown private stage entries; retaining stage')
   out={}
   for n in ns:
    z=os.stat(n,dir_fd=sf,follow_symlinks=False);need(stat.S_ISREG(z.st_mode)and z.st_nlink==1,'E_OUTPUT','nonregular or linked stage entry');out[n]=full(z)
   return out
  def clean_rejected():
   try:
    a=rows();need(set(a)=={'program.sqlite'},'E_STORE','original private rejected DB absent or sidecars present; preserve')
    guard();h,ap,history=read_head(stage,canonical)
    need(not h and not ap and not history,'E_STORE','possibly accepted DB; preserve')
    need(rows()==a,'E_OUTPUT','private rejected DB or sidecar changed during read; retaining stage');guard()
    for n,z in a.items():
     need(full(os.stat(n,dir_fd=sf,follow_symlinks=False))==z,'E_OUTPUT','stage entry identity changed')
     os.unlink(n,dir_fd=sf)
    guard();os.rmdir(name,dir_fd=parent);os.fsync(parent);return True
   except Exception:return False
  try:
   guard();snapshot=new_project(stage,policy,profile,source)
  except Exception as e:
   if getattr(e,'code',None)!='E_VALIDATOR':raise
   cleaned=clean_rejected()
   return None,{'ok':False,'code':'E_VALIDATOR','error':str(e),'ordinary_initial_rejection':{'schema':'bind-ordinary-initial-gate-rejection-v1','gate_rejected':True,'accepted_initial_db_created':False if cleaned else None,'database_published':False,'stage_removed':cleaned,'retained_stage':None if cleaned else str(path)},'independent_case_mismatch':mismatch(e,canonical),'acceptance_state':'not_accepted'if cleaned else'unconfirmed'}
  # Verify the closed SQLite file holds the original accepted snapshot and
  # exact policy. A WAL/SHM after closure is never copied or ignored.
  a=rows();need(set(a)=={'program.sqlite'},'E_OUTPUT','SQLite sidecars remain after original close; accepted private stage retained')
  guard();h,ap,history=read_head(stage,canonical);pin=flat_pin(snapshot)
  need(len(h)==len(ap)==1 and not history and h[0][:3]==(pin['store_id'],pin['revision'],pin['snapshot_sha256']) and canonical(json.loads(h[0][3]))==canonical(snapshot) and ap[0][0]==policy.hash and canonical(json.loads(ap[0][1]))==canonical(policy.doc),'E_STORE','actual private initial head/policy not confirmed')
  actual=True
  need(rows()==a,'E_OUTPUT','SQLite DB or sidecars changed during accepted readback; accepted private stage retained')
  dbfd=os.open('program.sqlite',os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=sf)
  try:
   z=full(os.fstat(dbfd));need(z==a['program.sqlite'],'E_OUTPUT','staged SQLite identity changed');os.fsync(dbfd)
  finally:os.close(dbfd)
  guard();need(all(absent(parent,target.name+s)for s in ('','-wal','-shm','-journal')),'E_OUTPUT','database or SQLite sidecar appeared; no overwrite')
  need(full(os.stat('program.sqlite',dir_fd=sf,follow_symlinks=False))==z,'E_OUTPUT','staged SQLite identity changed before publication')
  rename_exclusive(sf,'program.sqlite',parent,target.name);published=True;os.fsync(parent);os.fsync(sf)
  parent_guard(target,parent,pid);need(ident(os.stat(target.name,dir_fd=parent,follow_symlinks=False))==z[:2] and all(absent(parent,target.name+s)for s in ('-wal','-shm','-journal')),'E_OUTPUT','published DB identity or sidecar differs')
  guard();need(not os.listdir(sf),'E_OUTPUT','private stage no longer empty');os.rmdir(name,dir_fd=parent);os.fsync(parent)
  return snapshot,None
 except Exception as e:
  # Post-Gate or missing/uncertain receipt never deletes accepted/unknown DB.
  # A successful rename is separately identified even if directory fsync failed.
  return None,{'ok':False,'code':getattr(e,'code','E_OUTPUT'if isinstance(e,OSError)else'E_INPUT'),'error':str(e),'acceptance_state':'confirmed_accepted_private_stage'if actual and not published else 'confirmed_accepted_database'if actual and published else 'unconfirmed','ordinary_initial_stage':{'database_rename_occurred':published,'database_location':str(target if published else target.parent/name/'program.sqlite')if name else None,'retained_stage':str(target.parent/name)if name else None,'normal_workspace_publication_complete':False,'accepted_initial_program':flat_pin(snapshot)if actual else None,'do_not_retry':True}}
 finally:
  if sf is not None:os.close(sf)
  os.close(parent)
def save_owned_policy(path,doc,canonical):
 p,fd,pid=exact_parent(path);tmp='.bind-ordinary-policy-'+secrets.token_hex(16);created=None;published=False
 try:
  parent_guard(p,fd,pid);need(absent(fd,p.name),'E_OUTPUT','generated policy already exists: '+str(p))
  raw=canonical(doc)+b'\n'
  f=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=fd);created=ident(os.fstat(f))
  with os.fdopen(f,'wb')as stream:
   stream.write(raw);stream.flush();os.fsync(stream.fileno());z=full(os.fstat(stream.fileno()))
  parent_guard(p,fd,pid);need(absent(fd,p.name)and full(os.stat(tmp,dir_fd=fd,follow_symlinks=False))==z,'E_OUTPUT','generated policy output identity changed')
  rename_exclusive(fd,tmp,fd,p.name);published=True;os.fsync(fd)
  parent_guard(p,fd,pid);final=full(os.stat(p.name,dir_fd=fd,follow_symlinks=False))
  need(final[:4]==z[:4],'E_OUTPUT','generated policy publication identity differs')
  return (pid,final,hashlib.sha256(raw).hexdigest())
 finally:
  if not published and created is not None:
   try:
    if ident(os.stat(tmp,dir_fd=fd,follow_symlinks=False))==created:os.unlink(tmp,dir_fd=fd)
   except FileNotFoundError:pass
  os.close(fd)
def is_rejected_clean(x):
 if not isinstance(x,dict):return False
 m=x.get('ordinary_initial_rejection')
 return x.get('ok')is False and x.get('code')=='E_VALIDATOR'and x.get('acceptance_state')=='not_accepted'and type(m)is dict and m=={'schema':'bind-ordinary-initial-gate-rejection-v1','gate_rejected':True,'accepted_initial_db_created':False,'database_published':False,'stage_removed':True,'retained_stage':None}
def remove_owned_policy(path,owned,workspace,db,pin):
 # Only call after exact actual staged initial E_VALIDATOR and cleanup.
 # No existing user policy, workspace, DB, sidecar or Pin may be removed.
 try:
  p,fd,pid=exact_parent(path)
  try:
   parent_guard(p,fd,pid);need(pid==owned[0]and all(Path(v).absolute().parent==p.parent for v in (workspace,db,pin)),'E_OUTPUT','output parent differs')
   need(all(absent(fd,n)for n in (Path(workspace).name,Path(db).name,Path(db).name+'-wal',Path(db).name+'-shm',Path(db).name+'-journal',Path(pin).name)),'E_OUTPUT','workspace/database/Pin appeared; policy retained')
   f=os.open(p.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=fd)
   with os.fdopen(f,'rb')as stream:
    z=os.fstat(stream.fileno());need(stat.S_ISREG(z.st_mode)and z.st_nlink==1 and full(z)==owned[1]and z.st_size<=8*1024*1024,'E_OUTPUT','generated policy identity differs')
    raw=stream.read(8*1024*1024+1);need(hashlib.sha256(raw).hexdigest()==owned[2]and full(os.fstat(stream.fileno()))==owned[1],'E_OUTPUT','generated policy bytes changed')
   parent_guard(p,fd,pid);need(full(os.stat(p.name,dir_fd=fd,follow_symlinks=False))==owned[1],'E_OUTPUT','generated policy replaced')
   # Same exact newly published policy inode; existing unrelated files untouched.
   os.unlink(p.name,dir_fd=fd);os.fsync(fd);return True
  finally:os.close(fd)
 except Exception:return False
