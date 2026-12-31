"""Narrow trusted-local file transport. No program business logic or authority writes."""
from __future__ import annotations
import hashlib, os, secrets, stat
from pathlib import Path

class Refusal(Exception):
    def __init__(self, code, message, **evidence):
        super().__init__(message); self.code=code; self.evidence=evidence

def need(condition, code, message):
    if not condition: raise Refusal(code,message)

def digest(data): return hashlib.sha256(data).hexdigest()
def di(st): return (st.st_dev, st.st_ino, st.st_mode)
def fi(st): return (*di(st),st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_nlink)
DIR_FLAGS=os.O_RDONLY|os.O_CLOEXEC|os.O_DIRECTORY|os.O_NOFOLLOW
READ_FLAGS=os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK
def parts(path):
    path=os.fspath(path)
    need(type(path) is str and path.startswith('/') and path!='/' and
         all(x not in ('','.','..') for x in path.split('/')[1:]),'E_PATH','exact absolute path required')
    return path.split('/')[1:]

class Directory:
    def __init__(self,path):
        self.path=os.fspath(path); self.names=parts(path); self.fds=[]
        try:
            self.fds.append(os.open('/',DIR_FLAGS))
            for n in self.names:self.fds.append(os.open(n,DIR_FLAGS,dir_fd=self.fds[-1]))
            self.chain=[di(os.fstat(fd)) for fd in self.fds]
        except BaseException:
            self.close();raise
    @property
    def fd(self):return self.fds[-1]
    def guard(self):
        d=Directory(self.path)
        try:
            need(d.chain==self.chain and [di(os.fstat(fd)) for fd in self.fds]==self.chain,
                 'E_STALE','directory chain changed')
        finally:d.close()
    def record(self):
        return {'path':self.path,'chain':[list(x) for x in self.chain]}
    def close(self):
        while self.fds:os.close(self.fds.pop())

class Held:
    def __init__(self,path,maximum):
        xs=parts(path);self.path=os.fspath(path);self.name=xs[-1];self.maximum=maximum
        need(len(xs)>1,'E_PATH','root-level files unsupported')
        self.directory=Directory('/'+'/'.join(xs[:-1]));self.fd=None
        try:
            self.fd=os.open(self.name,READ_FLAGS,dir_fd=self.directory.fd)
            self.identity=fi(os.fstat(self.fd))
            need(stat.S_ISREG(self.identity[2]) and self.identity[-1]==1 and 0<=self.identity[3]<=maximum,
                 'E_RESOURCE','bounded regular single-link input required')
            self.data=self._read();self.guard()
        except BaseException:
            self.close();raise
    def _read(self):
        before=fi(os.fstat(self.fd));need(before==self.identity,'E_STALE','held input changed')
        blocks=[];off=0
        while off<=self.maximum:
            b=os.pread(self.fd,min(65536,self.maximum+1-off),off)
            if not b:break
            blocks.append(b);off+=len(b)
        data=b''.join(blocks)
        need(len(data)==self.identity[3] and fi(os.fstat(self.fd))==before,'E_STALE','input size/identity changed')
        return data
    def guard(self):
        self.directory.guard()
        need(fi(os.stat(self.name,dir_fd=self.directory.fd,follow_symlinks=False))==self.identity and
             self._read()==self.data,'E_STALE','input path or bytes changed')
    def close(self):
        if self.fd is not None:os.close(self.fd);self.fd=None
        self.directory.close()

class Watch:
    def __init__(self):self.files={};self.dirs={}
    def file(self,p,maximum):
        p=os.fspath(p)
        if p in self.files:
            f=self.files[p];need(len(f.data)<=maximum,'E_RESOURCE','reused input exceeds bound');f.guard();return f
        f=Held(p,maximum)
        try:
            need(all(f.identity[:2]!=v.identity[:2] for v in self.files.values()),'E_PATH','distinct file aliases prohibited')
        except BaseException:f.close();raise
        self.files[p]=f;return f
    def directory(self,p):
        p=os.fspath(p)
        if p not in self.dirs:self.dirs[p]=Directory(p)
        self.dirs[p].guard();return self.dirs[p]
    def guard(self):
        for f in self.files.values():f.guard()
        for d in self.dirs.values():d.guard()
    def close(self):
        for f in reversed(list(self.files.values())):f.close()
        for d in reversed(list(self.dirs.values())):d.close()
        self.files.clear();self.dirs.clear()

def absent(directory,name):
    need(type(name)is str and name not in ('','.','..') and '/' not in name,'E_PATH','explicit new file name required')
    directory.guard()
    try:os.stat(name,dir_fd=directory.fd,follow_symlinks=False)
    except FileNotFoundError:return
    raise Refusal('E_OUTPUT','destination already exists')

def publish_new(directory,name,data,guard):
    """Publish only after final authority recheck. A late failure never hides a successful link."""
    absent(directory,name);stage='.bind-value-'+secrets.token_hex(16);own=None;linked=False
    try:
        fd=os.open(stage,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC|os.O_NOFOLLOW,0o600,dir_fd=directory.fd)
        with os.fdopen(fd,'wb') as f:
            own=di(os.fstat(f.fileno()));f.write(data);f.flush();os.fsync(f.fileno())
            staged=fi(os.fstat(f.fileno()))
        guard();absent(directory,name)
        need(fi(os.stat(stage,dir_fd=directory.fd,follow_symlinks=False))==staged,'E_STALE','staged file changed')
        os.link(stage,name,src_dir_fd=directory.fd,dst_dir_fd=directory.fd,follow_symlinks=False);linked=True
        os.fsync(directory.fd)
        # The staging name is ours; never remove the destination or another inode.
        need(di(os.stat(stage,dir_fd=directory.fd,follow_symlinks=False))==own,'E_STALE','staging identity changed')
        os.unlink(stage,dir_fd=directory.fd);own=None;os.fsync(directory.fd)
        directory.guard()
        with os.fdopen(os.open(name,READ_FLAGS,dir_fd=directory.fd),'rb') as f:
            st=fi(os.fstat(f.fileno()))
            need(st[:3]==staged[:3] and st[-1]==1 and f.read(len(data)+1)==data,'E_OUTPUT','published bytes unconfirmed')
            guard();directory.guard()
            f.seek(0)
            need(fi(os.fstat(f.fileno()))==st and f.read(len(data)+1)==data and
                 fi(os.fstat(f.fileno()))==st and fi(os.stat(name,dir_fd=directory.fd,follow_symlinks=False))==st,
                 'E_OUTPUT','published identity or bytes changed')
        return {'status':'published','published':True,'report_sha256':digest(data)}
    except BaseException as exc:
        if linked:raise Refusal('E_OUTPUT',str(exc),published=True,published_state='unconfirmed_after_link',intended_sha256=digest(data),never_retry_or_overwrite=True) from exc
        raise
    finally:
        if own is not None:
            try:
                if di(os.stat(stage,dir_fd=directory.fd,follow_symlinks=False))==own:os.unlink(stage,dir_fd=directory.fd)
            except OSError:pass
