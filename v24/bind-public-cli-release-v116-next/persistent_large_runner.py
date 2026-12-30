#!/usr/bin/env python3
"""Opt-in cross-process machine template cache, only for exact prechecked Bind profiles.

Runs the frozen complete source+IR+native linker+image audit. No source, approval,
checked IR or final executable is ever recovered from the cache.
"""
from __future__ import annotations
import base64,collections,fcntl,hashlib,hmac,importlib,json,os,re,secrets,stat,subprocess,sys,tempfile,time
from pathlib import Path

SCHEMA='bind-local-authenticated-native-cache-v1'
MAX_RECORD=4*1024*1024;MAX_DISK=64*1024*1024;MAX_FILES=512;MAX_PENDING=24*1024*1024
HEX=re.compile(r'[0-9a-f]{64}\Z');SYMBOL=re.compile(r'bind_(?:host|stable)_[A-Za-z0-9_]+\Z')
class CacheError(RuntimeError):pass
def require(ok,msg):
    if not ok:raise CacheError(msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,'duplicate cache JSON key');d[k]=v
    return d
def parse(b):return json.loads(b,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(CacheError('non-finite cache JSON')))
def b64(b):return base64.b64encode(b).decode('ascii')
def unb64(s):
    require(isinstance(s,str)and len(s)<=MAX_RECORD,'bad cache bytes')
    return base64.b64decode(s,validate=True)
def private_chain(home,parts):
    # A local system account is the trust boundary; reject writable parent
    # directories, symlinks, foreign owners and nonprivate leaf directories.
    p=home
    require(p.is_absolute() and p.resolve()==p,'home must be an ordinary local directory')
    for i,name in enumerate((None,*parts)):
        if name:
            p=p/name
            try:p.mkdir(mode=0o700)
            except FileExistsError:pass
        st=p.lstat();require(stat.S_ISDIR(st.st_mode)and st.st_uid==os.getuid()and not(st.st_mode&0o022),'unsafe cache parent')
        if i==len(parts):require(not(st.st_mode&0o077),'cache/key directory not private')
    return p
def file_read(p,limit):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        st=os.fstat(fd);require(stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()and st.st_nlink==1 and not(st.st_mode&0o077)and st.st_size<=limit,'unsafe cache file')
        with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
        require(len(b)<=limit,'oversized cache file');return b
    finally:os.close(fd)
def write_atomic(p,data):
    fd,tmp=tempfile.mkstemp(prefix='.cache-tmp-',dir=p.parent)
    try:
        with os.fdopen(fd,'wb')as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
        dfd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY);os.fsync(dfd);os.close(dfd)
    finally:
        if os.path.lexists(tmp):os.unlink(tmp)
def region_out(r):
    return {**r,'text':b64(r['text']),'relocations':[list(x)for x in r['relocations']]}
def region_in(r):
    require(isinstance(r,dict)and set(r)=={'def_id','text','relocations','frozen_immediate_sha256','old_gate_count'},'wrong region fields')
    text=unb64(r['text']);require(0<len(text)<=1024*1024 and isinstance(r['def_id'],str)and 0<len(r['def_id'])<=2048 and HEX.fullmatch(r['frozen_immediate_sha256']) is not None and type(r['old_gate_count'])is int and r['old_gate_count']>=0,'wrong region shape')
    rel=r['relocations'];require(isinstance(rel,list)and len(rel)<=len(text)//4,'wrong relocation count')
    seen=set();out=[]
    for x in rel:
        require(isinstance(x,list)and len(x)==3,'wrong relocation')
        off,name,k=x;require(type(off)is int and 0<=off<=len(text)-4 and off not in seen and isinstance(name,str)and SYMBOL.fullmatch(name) and ((k==4 and name.startswith('bind_host_')) or (k==2 and name.startswith('bind_stable_index_'))),'bad region relocation')
        seen.add(off);out.append((off,name,k))
    return {**r,'text':text,'relocations':out}
def module_out(v):
    data,symbols,regions=v
    return {'object':b64(data),'symbols':symbols,'regions':{s:region_out(r)for s,r in regions.items()}}
def module_in(v,E):
    require(isinstance(v,dict)and set(v)=={'object','symbols','regions'},'wrong partition fields')
    data=unb64(v['object']);symbols=v['symbols'];regions=v['regions'];require(0<len(data)<=1024*1024 and isinstance(symbols,list)and 0<len(symbols)<=32 and len(set(symbols))==len(symbols)and isinstance(regions,dict)and set(symbols)==set(regions),'bad partition shape')
    rr={};text=bytearray();defs=[];rel=[]
    for s in symbols:
        require(isinstance(s,str)and SYMBOL.fullmatch(s),'bad region symbol')
        r=region_in(regions[s]);require(E.region_symbol(r['def_id'])==s,'wrong region identity');rr[s]=r
        while len(text)%16:text.append(0x90)
        at=len(text);text.extend(r['text']);defs.append((s,at,len(r['text'])));rel.extend((at+off,n,k)for off,n,k in r['relocations'])
    require(E.elf_part(text,defs,rel)==data,'cached partition disagrees with authenticated concrete templates')
    return data,symbols,rr
class Disk:
    def __init__(self,profile):
        home=Path.home().absolute();self.profile=profile;self.dir=private_chain(home,('.cache','bind-large-native-v1'));state=private_chain(home,('.local','state','bind-large-native-v1'))
        self.lockfd=os.open(state/'lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        st=os.fstat(self.lockfd);require(stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()and st.st_nlink==1 and not(st.st_mode&0o077),'unsafe cache lock')
        t=time.perf_counter();fcntl.flock(self.lockfd,fcntl.LOCK_EX);self.lock_seconds=time.perf_counter()-t
        key=state/'auth.key'
        try:self.key=file_read(key,32)
        except FileNotFoundError:
            # Under the private lock, never replace any prior auth key.
            fd=os.open(key,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
            try:self.key=secrets.token_bytes(32);os.write(fd,self.key);os.fsync(fd)
            finally:os.close(fd)
        require(len(self.key)==32,'invalid local cache authentication key')
        self.stats={'module_hits':0,'region_hits':0,'driver_hits':0,'module_misses':0,'region_misses':0,'driver_misses':0,'rejected_records':0,'committed_records':0,'committed_bytes':0,'pruned_records':0,'read_seconds':0.0,'commit_seconds':0.0}
        self.pending={};self.pending_bytes=0
    def close(self):os.close(self.lockfd)
    def path(self,kind,key):
        require(kind in ('module','region','driver') and HEX.fullmatch(key) is not None,'invalid cache lookup key')
        return self.dir/f'{self.profile}-{kind}-{key}.json'
    def load(self,kind,key,decoder):
        t=time.perf_counter()
        try:
            p=self.path(kind,key);b=file_read(p,MAX_RECORD);envelope=parse(b);require(isinstance(envelope,dict)and set(envelope)=={'payload','hmac'},'bad cache envelope')
            payload=envelope['payload'];tag=envelope['hmac'];require(isinstance(tag,str)and hmac.compare_digest(tag,hmac.new(self.key,canon(payload),hashlib.sha256).hexdigest()),'cache authentication mismatch')
            require(isinstance(payload,dict)and set(payload)=={'schema','profile','kind','cache_key','value'}and (payload['schema'],payload['profile'],payload['kind'],payload['cache_key'])==(SCHEMA,self.profile,kind,key),'cache identity mismatch')
            value=decoder(payload['value']);self.stats[kind+'_hits']+=1;return value
        except FileNotFoundError:self.stats[kind+'_misses']+=1;return None
        except (OSError,ValueError,TypeError,KeyError,CacheError,OverflowError):
            self.stats['rejected_records']+=1;self.stats[kind+'_misses']+=1;return None
        finally:self.stats['read_seconds']+=time.perf_counter()-t
    def stage(self,kind,key,value,encoder):
        if (kind,key)in self.pending:return
        payload={'schema':SCHEMA,'profile':self.profile,'kind':kind,'cache_key':key,'value':encoder(value)}
        raw=canon({'payload':payload,'hmac':hmac.new(self.key,canon(payload),hashlib.sha256).hexdigest()})
        if len(raw)>MAX_RECORD or self.pending_bytes+len(raw)>MAX_PENDING:return
        self.pending[(kind,key)]=raw;self.pending_bytes+=len(raw)
    def commit(self):
        t=time.perf_counter()
        for (k,key),raw in self.pending.items():
            # Only called after complete independent check, actual link,
            # final image audit and successful temporary-native publication.
            write_atomic(self.path(k,key),raw);self.stats['committed_records']+=1;self.stats['committed_bytes']+=len(raw)
        rows=[]
        for p in self.dir.iterdir():
            if not re.fullmatch(r'(?:pure|typed)-(?:module|region|driver)-[0-9a-f]{64}\.json',p.name):continue
            st=p.lstat()
            if stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()and st.st_nlink==1:rows.append((st.st_mtime_ns,p,st.st_size))
        size=sum(r[2]for r in rows);rows.sort(key=lambda x:x[0])
        while len(rows)>MAX_FILES or size>MAX_DISK:
            _,p,n=rows.pop(0);p.unlink();size-=n;self.stats['pruned_records']+=1
        self.stats['commit_seconds']=time.perf_counter()-t
    def receipt(self,ok):
        return {'schema':SCHEMA,'profile':self.profile,'full_check_and_link_image_audit_required':True,'cache_only_machine_regions_partitions_and_exact_frozen_driver':True,'private_hmac_same_os_user_trust_boundary':True,'cross_process_lock_seconds':self.lock_seconds,'successful_build':ok,**self.stats}
class CacheMap(collections.OrderedDict):
    def __init__(self,disk,owner,kind,encode,decode,size,byteattr,maxitems,maxbytes):
        super().__init__();self.disk=disk;self.owner=owner;self.kind=kind;self.encode=encode;self.decode=decode;self.size=size;self.byteattr=byteattr;self.maxitems=maxitems;self.maxbytes=maxbytes;self.disk_keys=set()
    def __contains__(self,key):
        if super().__contains__(key):return True
        value=self.disk.load(self.kind,key,self.decode)
        if value is None:return False
        super().__setitem__(key,value);self.disk_keys.add(key)
        setattr(self.owner,self.byteattr,getattr(self.owner,self.byteattr)+self.size(value))
        while len(self)>1 and(len(self)>self.maxitems or getattr(self.owner,self.byteattr)>self.maxbytes):
            _,gone=self.popitem(last=False);setattr(self.owner,self.byteattr,getattr(self.owner,self.byteattr)-self.size(gone))
        return True
    def __setitem__(self,key,value):
        super().__setitem__(key,value)
        if key not in self.disk_keys:self.disk.stage(self.kind,key,value,self.encode)
def attach_pure_driver(module,disk):
    # Driver is invariant across source programs; the exact permitted
    # artifact digest is known before compilation from the frozen source lock.
    # Verify the same source, header, compiler and ABI closure on every hit.
    D=importlib.import_module('build_large_driver');original=D.build_driver
    expected_driver='51de93d67a4137bae0dc6e575acc42369320f16d229fe037b89b4b1484d0a644'
    def build(root,kit,work):
        t=time.perf_counter();bundled=Path(D.__file__).resolve().parent.parent
        mpath=bundled/'driver-build-lock.json';require(digest(mpath.read_bytes())==D.LOCK_SHA,'exact driver source lock differs')
        m=module.link.parse(mpath.read_bytes());require(m['schema']=='bind-v35-driver-source-build-lock-v1'and m['expected_driver_sha256']==expected_driver and module.link.verify_kit(root)==kit,'exact original driver/ABI kit differs')
        origin=module.link.parse((root/'bind-native-v19-gc-resource-runtime-kit/source-lock.json').read_bytes())['all_sources']
        for v in m['original_exact_source_dependencies'].values():require(origin[v['dest']]==v['sha256'],'exact original driver source provenance differs')
        def verify_source_system():
            source=bundled/'driver-source'
            for rel,h in m['source_sha256'].items():
                p=source/rel;require(not p.is_symlink() and p.is_file() and p.resolve().is_relative_to(source) and digest(p.read_bytes())==h,'exact driver source differs')
            cc=Path(m['compiler']);cc1=Path(m['cc1plus']['path'])
            require(m['compiler']==kit['compiler']and digest(cc.read_bytes())==m['compiler_sha256']and str(cc1.resolve())==m['cc1plus']['resolved']and digest(cc1.read_bytes())==m['cc1plus']['sha256'],'exact driver toolchain differs')
            for path,x in m['system_headers'].items():
                p=Path(path);require(p.is_file()and str(p.resolve())==x['resolved']and digest(p.read_bytes())==x['sha256'],'exact driver system header differs')
            actual_cc1=subprocess.check_output([m['compiler'],'-print-prog-name=cc1plus'],text=True).strip();require(actual_cc1==m['cc1plus']['path'],'driver compiler frontend differs')
        verify_source_system()
        key=digest(canon({'schema':SCHEMA,'cache_policy':digest(Path(__file__).read_bytes()),'exact_driver_sha256':expected_driver,'driver_source_lock_sha256':D.LOCK_SHA,'exact_kit_sha256':module.link.KIT_SHA,'compiler_toolchain':kit['toolchain'],'link_inputs':kit['system_link_inputs']}))
        def decode(x):
            b=unb64(x);require(digest(b)==expected_driver,'driver bytes not exact frozen artifact');module.link.elf_header(b,1);return b
        data=disk.load('driver',key,decode)
        if data is None:
            obj,receipt=original(root,kit,work);data=obj.read_bytes();require(digest(data)==expected_driver,'new driver is not exact frozen artifact')
            disk.stage('driver',key,data,b64)
            receipt['authenticated_exact_driver_cache_hit']=False
        else:
            obj=work/'authenticated-exact-driver.o'
            with obj.open('xb')as f:f.write(data)
            receipt={'schema':'bind-v35-driver-build-result-v1','driver_sha256':expected_driver,'driver_bytes':len(data),'compile_seconds':0.0,'source_sha256':m['source_sha256'],'actual_system_header_count':len(m['system_headers']),'actual_local_header_and_source_count':len(m['source_sha256']),'toolchain_lock_sha256':D.LOCK_SHA,'actual_compile_flags':m['flags'],'original_runtime_kit_sha256':module.link.KIT_SHA,'original_public_driver_unchanged':True,'authenticated_exact_driver_cache_hit':True}
        verify_source_system();require(module.link.verify_kit(root)==kit and digest(obj.read_bytes())==expected_driver,'exact driver inputs changed before link')
        disk.stats['driver_prepare_seconds']=time.perf_counter()-t
        disk.stats['driver_actual_compile_seconds']=receipt['compile_seconds']
        return obj,receipt
    D.build_driver=build
def attach(module,clsname,profile,disk):
    old=getattr(module,clsname);E=module.E;V=module.V;policy=digest(Path(__file__).read_bytes())
    class Persistent(old):
        def __init__(self,rc,kit,env):
            env=dict(env)
            if profile=='typed':
                # Previous in-process key contained private staging paths
                # which are per invocation. Keep actual content/identity
                # and full ABI, not those accidental temporary names.
                hashes=env['runtime_sha256'];byname={Path(p).name:h for p,h in hashes.items()}
                expected={Path(p).name:kit['files'][p]for p in kit['runtime_objects']}
                require(len(byname)==len(hashes)==len(expected)and byname==expected,'actual runtime identity mismatch before cache key')
                env['runtime_sha256']={p:expected[Path(p).name]for p in kit['runtime_objects']}
            env['authenticated_cache_policy']=policy;env['cache_profile']=profile
            super().__init__(rc,kit,env)
            self.cache=CacheMap(disk,self,'module',module_out,lambda x:module_in(x,E),lambda x:len(x[0])+sum(len(r['text'])for r in x[2].values()),'bytes',V.MAX_MODULE_CACHE,V.MAX_MODULE_BYTES)
            self.region_cache=CacheMap(disk,self,'region',region_out,region_in,lambda x:len(x['text']),'region_bytes',256,8*1024*1024)
    setattr(module,clsname,Persistent)
def main():
    require(len(sys.argv)>=4,'runner requires exact fixed release script and profile');profile=sys.argv[1];script=Path(sys.argv[2]).resolve();args=sys.argv[3:]
    require(profile in ('pure','typed') and script.name==('large_module_build.py'if profile=='pure'else'typed_large_build.py'),'unknown fixed profile')
    out=Path(args[args.index('--output')+1]);disk=Disk(profile)
    try:
        sys.path.insert(0,str(script.parent));mod=importlib.import_module(script.stem)
        require(Path(mod.__file__).resolve()==script,'bad release component import')
        attach(mod,'LargeObjects'if profile=='pure'else'TypedObjects',profile,disk)
        if profile=='pure':attach_pure_driver(mod,disk)
        sys.argv=[str(script),*args];rc=mod.main()
        if rc==0:disk.commit()
        if out.is_dir():(out/'authenticated-cache.json').write_bytes(canon(disk.receipt(rc==0)))
        return rc
    finally:disk.close()
if __name__=='__main__':
    try:raise SystemExit(main())
    except (CacheError,OSError,ValueError,RuntimeError)as e:
        print(json.dumps({'ok':False,'code':getattr(e,'code','E_CACHE'),'error':str(e)}));raise SystemExit(1)
