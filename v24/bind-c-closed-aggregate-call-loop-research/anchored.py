"""Trusted local, bounded regular-file capture with no symlink path components.
Persistent raw/stat evidence detects ordinary replacement; not hostile-process isolation."""
import os,stat,pathlib,hashlib
P=pathlib.Path
def need(x,m):
 if not x:raise ValueError(m)
def path(p):
 p=P(p);need(p.is_absolute()and '..' not in p.parts and p!=P('/'),'absolute normalized non-root path');return p
def identity(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
def diridentity(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_ctime_ns)
def dir_anchor(p):
 p=P(p);need(p.is_absolute()and '..'not in p.parts,'absolute normalized directory')
 fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);chain=[('/',diridentity(os.fstat(fd)))];q=P('/')
 try:
  for part in p.parts[1:]:
   n=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
   os.close(fd);fd=n;q=q/part;chain.append((str(q),diridentity(os.fstat(fd))))
  return fd,tuple(chain)
 except BaseException:os.close(fd);raise
def stat_dir(p):
 fd,c=dir_anchor(p);os.close(fd);return c
def capture(p,limit):
 p=path(p);fd,chain=dir_anchor(p.parent)
 try:
  f=os.open(p.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
  try:
   a=os.fstat(f);need(stat.S_ISREG(a.st_mode)and 0<=a.st_size<=limit,'bounded regular file')
   parts=[];remaining=a.st_size
   while remaining:
    b=os.read(f,min(1024*1024,remaining));need(bool(b),'short regular capture');parts.append(b);remaining-=len(b)
   need(not os.read(f,1),'growing capture')
   z=os.fstat(f);final=os.stat(p.name,dir_fd=fd,follow_symlinks=False)
   need(identity(a)==identity(z)==identity(final),'exact file inode/mode/ctime/bytes remains')
   need(stat_dir(p.parent)==chain,'exact anchored path parent identity remains')
   return b''.join(parts),(chain,identity(a))
  finally:os.close(f)
 finally:os.close(fd)
def checked(p,limit,digest):
 b,i=capture(p,limit);need(hashlib.sha256(b).hexdigest()==digest,'exact pinned source/tool '+str(p));return b,i
def recheck(p,limit,prior):
 need(capture(p,limit)==prior,'exact anchored original identity/raw remains '+str(p))
def exclusive(fd,name,b):
 need('/'not in name and name not in ('','.','..'),'single new output member')
 f=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
 with os.fdopen(f,'wb')as out:out.write(b)
