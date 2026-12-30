#!/usr/bin/env python3
"""Separate exact V143→V144 scoped checkpoint delta; Linux/Python stdlib.
Not the adjacent updater. A final release receipt pin is mandatory.
"""
from __future__ import annotations
import argparse,ctypes,errno,hashlib,json,os,re,secrets,shutil,stat,sys,zipfile
from pathlib import Path
from contextlib import contextmanager
SCHEMA='bind-scoped-checkpoint-v143-to-v144-v1'
NAME='UPDATE-MANIFEST.json'
WRAPPERS=('LICENSE','SCOPED-MANIFEST.json','SCOPED-RECEIPT.json','START-HERE.zh-CN.md','verify-scoped-kit.py')
# Fixed release-specific trust, not caller-supplied arbitrary version jumps.
BASE_PIN={'version': 143, 'scope_sha256': 'd1f2b3b35a01e72af0fd4c70b98c8395df19d3e025866437aa488ad7852663cf', 'formal_sha256': '80bc98e1ce7e2c5f1149595ef834ae1720e243ff0c18ce88a367282b3337dbd3', 'wrappers': {'LICENSE': {'bytes': 5180, 'mode': '0o644', 'sha256': '15725ab27c839e1879e8f5d3dfe37d3b4b68998d204c4ba6460b57f128957a1a'}, 'SCOPED-MANIFEST.json': {'bytes': 1525883, 'mode': '0o644', 'sha256': 'd1f2b3b35a01e72af0fd4c70b98c8395df19d3e025866437aa488ad7852663cf'}, 'SCOPED-RECEIPT.json': {'bytes': 6828, 'mode': '0o644', 'sha256': '3f7687b1d29d260a0f7f2da0941b413803e9837410ea553e66c10ccde8bcde76'}, 'START-HERE.zh-CN.md': {'bytes': 406, 'mode': '0o644', 'sha256': '85084c9dca24d40d708880fa275da9acbbeb1375a667eae1483a52b20d8066e5'}, 'bind-public-cli-release-v143-next/PACK-MANIFEST.json': {'bytes': 23868094, 'mode': '0o644', 'sha256': '80bc98e1ce7e2c5f1149595ef834ae1720e243ff0c18ce88a367282b3337dbd3'}, 'verify-scoped-kit.py': {'bytes': 2118, 'mode': '0o644', 'sha256': '4006f4eb2cff1541cc8794f5ee328f3ce779371eac25c0891e961b5850e68451'}}}
TARGET_PIN={'version': 144, 'scope_sha256': 'cfae28d5d590c40ca063e7273522b35f6d848db68a516b4e9fff0c760a7c5423', 'formal_sha256': '76bb16b106dcd63d28199d12027bb65e8cb51bc16def81986f45e042556e604f', 'wrappers': {'LICENSE': {'bytes': 5180, 'mode': '0o644', 'sha256': '15725ab27c839e1879e8f5d3dfe37d3b4b68998d204c4ba6460b57f128957a1a'}, 'SCOPED-MANIFEST.json': {'bytes': 1629740, 'mode': '0o644', 'sha256': 'cfae28d5d590c40ca063e7273522b35f6d848db68a516b4e9fff0c760a7c5423'}, 'SCOPED-RECEIPT.json': {'bytes': 7073, 'mode': '0o644', 'sha256': '0c12a378ddc03e897b0b2ace84cba3aa33e0580bf970c8c318e496f77c4f5439'}, 'START-HERE.zh-CN.md': {'bytes': 370, 'mode': '0o644', 'sha256': 'd95a922faec998dd8b7815d6119505f703398b5ded6d89e68399027e0dead7c9'}, 'bind-public-cli-release-v144-next/PACK-MANIFEST.json': {'bytes': 23972014, 'mode': '0o644', 'sha256': '76bb16b106dcd63d28199d12027bb65e8cb51bc16def81986f45e042556e604f'}, 'verify-scoped-kit.py': {'bytes': 2118, 'mode': '0o644', 'sha256': '7ff86c77ccbc8e105466c5aed8c81d0bc8e2c4143d3b42089b44b4b780e705ab'}}}
# Final actual target receipt and wrapper identities are fixed above.
LIMIT_FILES=50000; LIMIT_FORMAL_FILES=500000; LIMIT_JSON=128*1024**2; LIMIT_FILE=512*1024**2; LIMIT_TOTAL=8*1024**3
HEX=re.compile(r'[0-9a-f]{64}\Z')
MODE={'0o600':0o600,'0o644':0o644,'0o755':0o755}
C=1024*1024
class Refusal(Exception):pass
def need(ok,msg):
    if not ok:raise Refusal(msg)
def strict_pairs(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,'duplicate JSON key');out[k]=v
    return out
def parse(raw):
    try:return json.loads(raw,object_pairs_hook=strict_pairs,parse_constant=lambda x:(_ for _ in ()).throw(Refusal('nonfinite JSON')))
    except (ValueError,UnicodeError,RecursionError) as e:raise Refusal('invalid JSON metadata')from e
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()+b'\n'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def hexsha(x):return isinstance(x,str)and HEX.fullmatch(x) is not None
def pathparts(n):
    need(isinstance(n,str)and 0<len(n.encode('utf8'))<=2048 and not n.startswith('/') and '\\' not in n and not any(ord(x)<32 or ord(x)==127 for x in n),'unsafe member path')
    p=n.split('/');need(all(x not in ('','.','..')and len(x.encode('utf8'))<=255 for x in p),'unsafe member component')
    return p
def valid_path_set(names):
    names=set(names);need(len(names)<=LIMIT_FILES,'too many scoped files')
    for n in names:
        ps=pathparts(n)
        need(all('/'.join(ps[:i])not in names for i in range(1,len(ps))),'file/directory collision')
def row(r):
    need(isinstance(r,dict)and {'sha256','bytes','mode'}<=set(r),'malformed file row')
    need(hexsha(r['sha256'])and type(r['bytes'])is int and 0<=r['bytes']<=LIMIT_FILE and r['mode']in MODE,'invalid file identity')
    return {x:r[x]for x in ('sha256','bytes','mode')}
def row_set(rows):
    need(isinstance(rows,dict),'missing file map');valid_path_set(rows)
    r={n:row(v)for n,v in rows.items()}
    need(rows==r and sum(v['bytes']for v in r.values())<=LIMIT_TOTAL,'bounded exact file map required')
    return r
def abs_normal(p):
    p=Path(p).absolute();need(str(p)==os.path.normpath(str(p)),'noncanonical local path')
    return p
def open_abs_dir(p):
    p=abs_normal(p);f=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
    try:
        for n in p.parts[1:]:
            z=os.open(n,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=f);os.close(f);f=z
        return f
    except BaseException:os.close(f);raise
class Tree:
    def __init__(self,path,fd=None):
        self.path=abs_normal(path);self.fd=open_abs_dir(self.path)if fd is None else os.dup(fd)
    def close(self):os.close(self.fd)
    def __enter__(self):return self
    def __exit__(self,*a):self.close()
    @contextmanager
    def parent(self,name,create=False):
        ps=pathparts(name);fd=os.dup(self.fd)
        try:
            for n in ps[:-1]:
                if create:
                    try:os.mkdir(n,0o755,dir_fd=fd);os.fsync(fd)
                    except FileExistsError:pass
                a=os.open(n,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd);os.close(fd);fd=a
            yield fd,ps[-1]
        finally:os.close(fd)
    @contextmanager
    def reader(self,name):
        with self.parent(name) as(fd,n):
            f=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fd)
            try:
                st=os.fstat(f);need(stat.S_ISREG(st.st_mode)and stat.S_IMODE(st.st_mode)in MODE.values()and 0<=st.st_size<=LIMIT_FILE,'nonregular/bad mode/size: '+name)
                with os.fdopen(f,'rb',closefd=False)as r:yield r,st.st_size,oct(stat.S_IMODE(st.st_mode))
            finally:os.close(f)
    def identify(self,name,expect=None,single_link=False):
        with self.reader(name) as(r,size,mode):
            if single_link:need(os.fstat(r.fileno()).st_nlink==1,'new install member is not a distinct single-link file')
            return checked_read(r,size,mode,expect)
    def metadata(self,name,expect=None):
        with self.reader(name)as(r,size,mode):
            need(size<=LIMIT_JSON,'metadata too large');parts=[]
            actual=checked_read(r,size,mode,expect,parts.append)
            return b''.join(parts),actual
    @contextmanager
    def writer(self,name,mode):
        with self.parent(name,True)as(fd,n):
            f=os.open(n,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=fd)
            try:
                with os.fdopen(f,'wb',closefd=False)as w:yield w;w.flush()
                os.fchmod(f,MODE[mode]);os.fsync(f)
            finally:os.close(f)
            os.fsync(fd)
def checked_read(f,size,mode,expect=None,sink=None):
    need(type(size)is int and 0<=size<=LIMIT_FILE and mode in MODE,'invalid member mode/size')
    if expect is not None:need(size==expect['bytes']and mode==expect['mode'],'member declared size/mode differs')
    h=hashlib.sha256();total=0
    while True:
        x=f.read(C)
        if not x:break
        total+=len(x);need(total<=size,'member grew while read');h.update(x)
        if sink:sink(x)
    r={'sha256':h.hexdigest(),'bytes':total,'mode':mode};need(total==size,'member truncated')
    if expect is not None:need(r==expect,'member exact SHA/size/mode differs')
    return r
def scope_version(x):
    need(isinstance(x,dict),'invalid scope')
    m=re.fullmatch(r'bind-v([1-9][0-9]*)-scoped-kit-study-v1',x.get('schema',''))
    need(m is not None,'unsupported scoped manifest schema');return int(m[1])
def catalog(reader,expected_scope,declared=None):
    sr,ss=reader.metadata('SCOPED-MANIFEST.json')
    need(hexsha(expected_scope)and ss['sha256']==expected_scope,'fixed scope manifest SHA differs')
    sc=parse(sr);v=scope_version(sc);active=f'bind-public-cli-release-v{v}-next';fp=active+'/PACK-MANIFEST.json'
    fr,fs=reader.metadata(fp);need(fs['sha256']==sc.get('original_manifest_sha256'),'original formal manifest SHA differs')
    formal=parse(fr);need(isinstance(formal,dict)and formal.get('schema')==f'bind-public-pack-v{v}' and formal.get('entry')==active+'/bind','formal original version/entry differs')
    original=formal.get('files');selected=sc.get('files')
    need(isinstance(original,dict)and len(original)<=LIMIT_FORMAL_FILES and isinstance(selected,dict)and 0<len(selected)<=LIMIT_FILES,'invalid formal/selected file maps')
    mandatory={active+'/bind',active+'/studio.py'}
    need(mandatory<=set(selected)and not(set(selected)&(set(WRAPPERS)|{fp})),'scope entry/Studio or wrapper separation differs')
    valid_path_set(selected)
    rows={}
    for n,r in selected.items():
        need(original.get(n)==r,'selected original manifest row differs: '+n);rows[n]=row(r)
    need(type(sc.get('selected_bytes'))is int and sum(r['bytes']for r in rows.values())==sc['selected_bytes'],'selected byte count differs')
    extras={fp:fs,'SCOPED-MANIFEST.json':ss}
    for n in WRAPPERS:
        if n not in extras:extras[n]=reader.identify(n)
    rows.update(extras);rows=row_set(rows)
    rec={'version':v,'scope_sha256':ss['sha256'],'formal_sha256':fs['sha256'],'formal_path':fp,'selected_original_members':len(selected),'selected_original_bytes':sc['selected_bytes'],'files':rows}
    if declared is not None:need(rec==declared,'declared kit inventory differs from physical/metadata truth')
    return rec,sc,formal
def verify_tree(tree,files,single_link=False):
    for n,r in files.items():
        try:tree.identify(n,r,single_link)
        except (OSError,Refusal)as e:raise Refusal('kit member '+n+': '+str(e))from e
def sealed_pair():
    need(all(isinstance(p['wrappers'].get('SCOPED-RECEIPT.json'),dict)
             for p in (BASE_PIN,TARGET_PIN)),
         'final exact release receipt not pinned; source review candidate cannot create or apply')
def fixed_catalog(rec,pin):
    need(type(rec['version'])is int and rec['version']==pin['version']
         and rec['scope_sha256']==pin['scope_sha256'] and rec['formal_sha256']==pin['formal_sha256']
         and rec['formal_path']==f"bind-public-cli-release-v{pin['version']}-next/PACK-MANIFEST.json",
         'fixed V143/V144 checkpoint identity differs')
    need(all(rec['files'].get(n)==r for n,r in pin['wrappers'].items()),
         'fixed release wrapper SHA/size/mode differs')
def chain(base,bsc,bf,target,tsc,tf):
    sealed_pair()
    fixed_catalog(base,BASE_PIN);fixed_catalog(target,TARGET_PIN)
    need(base['version']==143 and target['version']==144 and
         tsc.get('previous_scope_sha256')==base['scope_sha256']and
         tf.get('previous_public_cli_manifest_sha256')==base['formal_sha256'],
         'checkpoint must be exact explicit V143→V144 scope/formal predecessor')
    need(base['files']['LICENSE']==target['files']['LICENSE'],'original project license differs')
    need(all(tf['files'].get(n)==r for n,r in bf['files'].items()),'target formal history changes an old manifest row')
def key(r):return r['sha256'],r['bytes'],r['mode']
def payload_name(r):return 'payload/'+r['sha256']+'-'+r['mode'][2:]
def mapping(base,target):
    by={}
    for n,r in sorted(base.items()):by.setdefault(key(r),n)
    out={};payload={}
    for n,r in sorted(target.items()):
        src=n if n in base and base[n]==r else by.get(key(r))
        if src is not None:out[n]={'base':src}
        else:
            z=payload_name(r)
            need(z not in payload or payload[z]==r,'payload content identity conflict')
            payload[z]=r;out[n]={'payload':z}
    return out,payload
def info(z,n,r):
    i=z.getinfo(n);mode=i.external_attr>>16
    need(i.create_system==3 and stat.S_ISREG(mode) and stat.S_IMODE(mode)==MODE[r['mode']]and i.file_size==r['bytes']and not(i.flag_bits&1)and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),'invalid zip member mode/type/size')
    return i
def zipinfo(n,mode):
    i=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));i.create_system=3;i.external_attr=(stat.S_IFREG|MODE[mode])<<16;i.compress_type=zipfile.ZIP_DEFLATED;return i
@contextmanager
def standalone_file(p):
    p=abs_normal(p)
    with Tree(p.parent)as t:
        fd=os.open(p.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=t.fd)
        try:
            st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and 0<st.st_size<=LIMIT_TOTAL,'archive must be bounded regular file')
            with os.fdopen(fd,'rb',closefd=False)as f:yield f,st.st_size
        finally:os.close(fd)
def archive_identity(f):
    st=os.fstat(f.fileno());return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
def archive_sha(f,size):
    f.seek(0);h=hashlib.sha256();n=0
    while x:=f.read(C):
        h.update(x);n+=len(x);need(n<=size,'archive grew')
    need(n==size,'archive truncated');f.seek(0);return h.hexdigest()
class Mapped:
    def __init__(self,tree,z,files,mp,payload):
        self.tree,self.z,self.files,self.mp,self.payload=tree,z,files,mp,payload
    @contextmanager
    def reader(self,name):
        need(name in self.files,'target member absent')
        r=self.files[name];m=self.mp[name]
        if 'base'in m:
            with self.tree.reader(m['base'])as x:yield x
        else:
            n=m['payload'];i=info(self.z,n,r)
            with self.z.open(i,'r')as f:yield f,i.file_size,r['mode']
    def identify(self,name,expect=None):
        with self.reader(name)as(f,size,mode):return checked_read(f,size,mode,self.files[name]if expect is None else expect)
    def metadata(self,name,expect=None):
        need(name in self.files and self.files[name]['bytes']<=LIMIT_JSON,'target metadata too large');parts=[]
        with self.reader(name)as(f,size,mode):r=checked_read(f,size,mode,self.files[name]if expect is None else expect,parts.append)
        return b''.join(parts),r
def assemble_update(old,new,out,base_sha,target_sha):
    sealed_pair()
    need(base_sha==BASE_PIN['scope_sha256'] and target_sha==TARGET_PIN['scope_sha256'],
         'explicit fixed V143/V144 scope hashes required')
    out=abs_normal(out);need(not out.is_relative_to(abs_normal(old))and not out.is_relative_to(abs_normal(new)),'archive must be outside both kit roots')
    with Tree(old)as a,Tree(new)as b:
        ar,asc,af=catalog(a,base_sha);br,bsc,bf=catalog(b,target_sha);chain(ar,asc,af,br,bsc,bf)
        verify_tree(a,ar['files']);verify_tree(b,br['files'])
        mp,payload=mapping(ar['files'],br['files'])
        meta={'schema':SCHEMA,'base':ar,'target':br,'map':mp,'payload':payload}
        raw=canonical(meta);need(len(raw)<=LIMIT_JSON,'update metadata too large')
        source_by={v['payload']:n for n,v in mp.items()if 'payload'in v}
        with Tree(out.parent)as parent:
            fd=os.open(out.name,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=parent.fd)
            initial=os.fstat(fd)
            try:
                with os.fdopen(fd,'w+b',closefd=False)as f:
                    with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True)as z:
                        z.writestr(zipinfo(NAME,'0o644'),raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
                        for n,r in sorted(payload.items()):
                            with b.reader(source_by[n])as(reader,size,mode),z.open(zipinfo(n,r['mode']),'w',force_zip64=True)as writer:
                                checked_read(reader,size,mode,r,writer.write)
                    f.flush();os.fsync(fd);size=os.fstat(fd).st_size;digest=archive_sha(f,size)
                os.fchmod(fd,0o644);os.fsync(fd);os.fsync(parent.fd)
            except BaseException:
                st=os.stat(out.name,dir_fd=parent.fd,follow_symlinks=False)
                if(st.st_dev,st.st_ino)==(initial.st_dev,initial.st_ino):os.unlink(out.name,dir_fd=parent.fd)
                raise
            finally:os.close(fd)
    return {'ok':True,'status':'scoped_checkpoint_v143_to_v144_created','archive_sha256':digest,'archive_bytes':size,'base_scope_sha256':base_sha,'target_scope_sha256':target_sha,'target_files':len(br['files']),'copied_from_base':sum('base'in x for x in mp.values()),'payload_files':len(payload),'payload_uncompressed_bytes':sum(r['bytes']for r in payload.values()),'original_full_history_verified':False}
def verify_archive(z,base):
    names=z.namelist();need(len(names)==len(set(names))and len(names)<=LIMIT_FILES+1 and NAME in names and all(i.orig_filename==i.filename for i in z.infolist()),'duplicate/unknown zip members')
    i=z.getinfo(NAME);mode=i.external_attr>>16
    need(i.create_system==3 and stat.S_ISREG(mode)and stat.S_IMODE(mode)==0o644 and not(i.flag_bits&1)and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)and 0<i.file_size<=LIMIT_JSON,'invalid update manifest member')
    raw=z.read(i);need(len(raw)==i.file_size,'manifest truncated');u=parse(raw)
    need(isinstance(u,dict)and set(u)=={'schema','base','target','map','payload'}and u['schema']==SCHEMA,'invalid update manifest schema')
    for v in ('base','target'):
        a=u[v];need(isinstance(a,dict)and set(a)=={'version','scope_sha256','formal_sha256','formal_path','selected_original_members','selected_original_bytes','files'}and hexsha(a['scope_sha256'])and hexsha(a['formal_sha256']),'malformed kit descriptor');row_set(a['files'])
    sealed_pair();fixed_catalog(u['base'],BASE_PIN);fixed_catalog(u['target'],TARGET_PIN)
    ar,asc,af=catalog(base,BASE_PIN['scope_sha256'],u['base']);verify_tree(base,ar['files'])
    target=u['target']['files'];expected,payload=mapping(ar['files'],target)
    need(expected==u['map']and payload==u['payload']and set(names)=={NAME,*payload},'complete deterministic base/target mapping or payload member set differs')
    for n,r in payload.items():
        with z.open(info(z,n,r),'r')as f:checked_read(f,r['bytes'],r['mode'],r)
    mapped=Mapped(base,z,target,expected,payload)
    br,bsc,bf=catalog(mapped,TARGET_PIN['scope_sha256'],u['target']);chain(ar,asc,af,br,bsc,bf)
    # Each base and ZIP content was already read independently; mapping exact
    # row equality proves every target content identity, no execution required.
    return ar,br,expected,payload,mapped
def absent(fd,name):
    try:os.stat(name,dir_fd=fd,follow_symlinks=False)
    except FileNotFoundError:return
    raise Refusal('target already exists; never overwrite')
def rename_noreplace(fd,old,new):
    libc=ctypes.CDLL(None,use_errno=True);fn=getattr(libc,'renameat2',None)
    need(fn is not None,'atomic no-overwrite renameat2 unavailable (Linux required)')
    fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
    if fn(fd,os.fsencode(old),fd,os.fsencode(new),1)!=0:
        n=ctypes.get_errno()
        if n==errno.EEXIST:raise Refusal('target already exists; never overwrite')
        raise OSError(n,os.strerror(n))
def apply_update(base_path,archive,expected_sha,target=None,verify_only=False):
    sealed_pair()
    need(hexsha(expected_sha),'explicit release archive SHA256 required');base_path=abs_normal(base_path)
    target=abs_normal(target)if target is not None else None
    need(verify_only or target is not None,'new target directory required')
    if target is not None:need(not target.is_relative_to(base_path),'target must be outside old installation')
    with Tree(base_path)as base,standalone_file(archive)as(f,size):
        initial=archive_identity(f)
        need(size<=LIMIT_TOTAL and archive_sha(f,size)==expected_sha and archive_identity(f)==initial,'exact update archive SHA differs')
        with zipfile.ZipFile(f,'r')as z:
            ar,br,mp,payload,mapped=verify_archive(z,base)
            summary={'ok':True,'status':'scoped_checkpoint_v143_to_v144_verified_only'if verify_only else 'scoped_checkpoint_v143_to_v144_installed','base_scope_sha256':ar['scope_sha256'],'target_scope_sha256':br['scope_sha256'],'verified_base_files':len(ar['files']),'target_files':len(br['files']),'copied_from_base':sum('base'in x for x in mp.values()),'payload_files':len(payload),'target_bytes':sum(r['bytes']for r in br['files'].values()),'original_full_history_verified':False,'executed_or_granted_anything':False}
            if verify_only:
                if target is not None:
                    with Tree(target.parent)as parent:absent(parent.fd,target.name)
                need(archive_sha(f,size)==expected_sha and archive_identity(f)==initial,'archive changed during verification')
                return summary
            with Tree(target.parent)as parent:
                absent(parent.fd,target.name)
                name='.bind-scoped-checkpoint-v143-v144-'+secrets.token_hex(16);os.mkdir(name,0o700,dir_fd=parent.fd)
                sf=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent.fd);inode=os.fstat(sf);published=False
                try:
                    with Tree(target.parent/name,sf)as stage:
                        for n,r in br['files'].items():
                            with mapped.reader(n)as(reader,nbytes,mode),stage.writer(n,r['mode'])as writer:
                                checked_read(reader,nbytes,mode,r,writer.write)
                        verify_tree(stage,br['files'],single_link=True);verify_tree(base,ar['files'])
                        need(archive_sha(f,size)==expected_sha and archive_identity(f)==initial,'archive changed during installation')
                        check=os.stat(name,dir_fd=parent.fd,follow_symlinks=False);need((check.st_dev,check.st_ino)==(inode.st_dev,inode.st_ino),'temporary install directory changed')
                        os.fsync(sf);rename_noreplace(parent.fd,name,target.name);published=True
                        try:os.fsync(parent.fd)
                        except OSError as e:summary['parent_sync_warning']=str(e)
                    summary['target']=str(target);summary['distinct_new_files_no_links']=True
                finally:
                    os.close(sf)
                    if not published:
                        try:check=os.stat(name,dir_fd=parent.fd,follow_symlinks=False)
                        except FileNotFoundError:check=None
                        if check is not None and (check.st_dev,check.st_ino)==(inode.st_dev,inode.st_ino):shutil.rmtree(name,dir_fd=parent.fd)
                return summary
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    a=s.add_parser('create',help='release author: make fixed V143→V144 scoped checkpoint, no old history payload required')
    for x in ('base','target','output'):a.add_argument('--'+x,required=True,type=Path)
    a.add_argument('--base-scope-sha256',required=True);a.add_argument('--target-scope-sha256',required=True)
    a=s.add_parser('apply',help='user: verify exact V143→V144 release checkpoint, then copy into a new directory')
    a.add_argument('--base',required=True,type=Path);a.add_argument('--archive',required=True,type=Path);a.add_argument('--update-sha256',required=True);a.add_argument('--target',type=Path);a.add_argument('--verify-only',action='store_true')
    a=p.parse_args()
    try:
        result=assemble_update(a.base,a.target,a.output,a.base_scope_sha256,a.target_scope_sha256)if a.action=='create'else apply_update(a.base,a.archive,a.update_sha256,a.target,a.verify_only)
        print(json.dumps(result,ensure_ascii=False,sort_keys=True));return 0
    except (Refusal,OSError,ValueError,TypeError,KeyError,UnicodeError,RecursionError,zipfile.BadZipFile,RuntimeError)as e:
        print(json.dumps({'ok':False,'code':'E_INSTALL','error':str(e),'executed_or_granted_anything':False},ensure_ascii=False,sort_keys=True));return 1
if __name__=='__main__':raise SystemExit(main())
