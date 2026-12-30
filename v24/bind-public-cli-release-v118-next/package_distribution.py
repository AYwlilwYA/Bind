"""Deterministic data-only release pack and explicit local package installation.
No registry, network, scripts, provider grants, implicit execution or authority.
"""
import hashlib, os, re, secrets, stat, subprocess, sys, tempfile
from pathlib import Path
import library_lock as L
import package_resolution as R

SCHEMA='bind-package-distribution-v1'
# A package and its checked exact dependency set have the existing 64 MiB
# combined bound. The envelope is also bounded; no archive expansion occurs.
MAX_BYTES=L.MAX_BYTES
SHA=re.compile(r'[0-9a-f]{64}\Z')

def need(ok,msg):L.need(ok,msg)
def rawsha(data):return hashlib.sha256(data).hexdigest()
def digest(s):return isinstance(s,str) and SHA.fullmatch(s) is not None

def register(subs):
    p=subs.add_parser('package-pack',help='create deterministic checked local data-only package distribution')
    p.add_argument('--package',type=Path,required=True)
    p.add_argument('--package-entry',required=True)
    p.add_argument('--library-dir',type=Path,required=True)
    p.add_argument('--library-lock',type=Path,required=True)
    p.add_argument('--license-file',type=Path,required=True,help='explicit coordinate-to-license declarations, NOASSERTION allowed')
    p.add_argument('--core',type=Path);p.add_argument('--core-sha256')
    p.add_argument('--output','-o',type=Path,required=True)
    p=subs.add_parser('package-install',help='install a pinned data-only distribution into explicit local directory')
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--archive-sha256',required=True,help='independently trusted raw archive digest')
    p.add_argument('--directory',type=Path,required=True,help='new or existing explicit local package directory')
    p.add_argument('--core',type=Path);p.add_argument('--core-sha256')

def coordinate(k):return '@'.join(k)
def filename(k):return coordinate(k)+'.json'

def licenses(doc,coords):
    need(isinstance(doc,dict) and set(doc)=={coordinate(k) for k in coords},'license declaration required for every exact package coordinate')
    for name,value in doc.items():
        need(isinstance(value,str) and 0<len(value)<=200 and value.strip()==value and value.isprintable(),
             'invalid license declaration: '+name)
    # Metadata only; NOASSERTION intentionally does not invent license rights.
    return doc

def read_archive(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and s.st_size<=MAX_BYTES,'bounded regular archive file required')
        with os.fdopen(fd,'rb',closefd=False) as f:data=f.read(MAX_BYTES+1)
        need(len(data)<=MAX_BYTES,'archive exceeds bound')
        return data
    finally:os.close(fd)

def row(pkg):
    k=L.package_coordinate(pkg)
    return {'id':k[0],'version':k[1],'sha256':L.digest(pkg),'source':pkg}

def load_members(app,lock,lib):
    rows=L.validate_lock(lock);root=L.package_coordinate(app);xs=[row(app)]
    fd=os.open(lib,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        for r in rows:
            k=L.coord(r['id'],r['version']);need(k!=root,'application must not shadow locked library')
            p=L.read_package(fd,*k);need(L.digest(p)==r['sha256'],'locked package changed: '+coordinate(k))
            xs.append(row(p))
    finally:os.close(fd)
    return sorted(xs,key=lambda x:(x['id'],x['version']))

def validate(doc):
    need(isinstance(doc,dict) and set(doc)=={'schema','application','lock','packages','licenses','checked_build'} and doc['schema']==SCHEMA,
         'invalid data-only distribution schema; no filenames, scripts or provider grants allowed')
    a=doc['application']
    need(isinstance(a,dict) and set(a)=={'id','version','entry','sha256'} and isinstance(a['entry'],str) and 0<len(a['entry'])<=128 and digest(a['sha256']),'invalid application identity')
    ak=L.coord(a['id'],a['version']);rows=L.validate_lock(doc['lock'])
    pkgs=doc['packages']
    need(isinstance(pkgs,list) and len(pkgs)==len(rows)+1,'exact application and locked package members required')
    found={};total=0
    for p in pkgs:
        need(isinstance(p,dict) and set(p)=={'id','version','sha256','source'},'invalid package member; no paths or executable files')
        k=L.coord(p['id'],p['version']);need(k not in found,'duplicate package coordinate')
        need(L.package_coordinate(p['source'])==k and digest(p['sha256']) and L.digest(p['source'])==p['sha256'],'package coordinate/content mismatch: '+coordinate(k))
        total+=len(L.canonical(p['source']));need(total<=MAX_BYTES,'combined package bytes exceed bound')
        found[k]=p
    need(list(found)==sorted(found),'noncanonical package member order')
    need(ak in found and found[ak]['sha256']==a['sha256'],'application content mismatch')
    need([{k:v for k,v in p.items() if k!='source'} for k,p in found.items() if k!=ak]==rows,
         'package members do not equal exact lock')
    licenses(doc['licenses'],found)
    build=doc['checked_build']
    need(isinstance(build,dict) and set(build)=={'core_sha256','checked_ir_sha256','derived_bundle_sha256','lock_sha256','application_sha256','entry','independent_transport_verified'} and
         all(digest(build[k]) for k in ('core_sha256','checked_ir_sha256','derived_bundle_sha256','lock_sha256','application_sha256')) and
         build['entry']==coordinate(ak)+'::'+a['entry'] and build['independent_transport_verified'] is True and
         build['lock_sha256']==L.digest(doc['lock']) and build['application_sha256']==a['sha256'],'invalid checked-build provenance fields')
    return ak,found

def scratch_materialize(dir,found):
    for k,p in found.items():
        (dir/filename(k)).write_bytes(L.canonical(p['source'])+b'\n')

def verify_closure(doc,ak,found,dir):
    # Re-derive dependency closure from actual semantic references in a data-only
    # scratch directory. No evaluator, shell, or unknown build script invoked.
    lock,_=R.discover(found[ak]['source'],dir)
    need(lock==doc['lock'],'package lock is not exact declared semantic dependency closure')
    bundle,e=L.assemble(found[ak]['source'],doc['application']['entry'],lock,dir)
    need(e['derived_bundle_sha256']==doc['checked_build']['derived_bundle_sha256'],'claimed checked bundle identity differs')
    return bundle

def checked_metadata(a,cli,lib,ak,entry,lf,ev):
    need(bool(a.core)==bool(a.core_sha256),'explicit alternate core requires exact SHA')
    cmd=[sys.executable,str(cli),'check','--package',str(lib/filename(ak)),'--package-entry',entry,
         '--library-lock',str(lf),'--library-dir',str(lib)]
    if a.core:cmd+=['--core',str(a.core),'--core-sha256',a.core_sha256]
    try:p=subprocess.run(cmd,capture_output=True,timeout=180)
    except subprocess.TimeoutExpired as e:raise L.LibraryError('actual selected-entry check timed out') from e
    try:r=L.parse(p.stdout)
    except ValueError:raise L.LibraryError('actual selected-entry check returned invalid receipt')
    if p.returncode or not r.get('ok'):
        e=L.LibraryError('actual selected-entry check rejected: '+str(r.get('error',r.get('code'))));e.evidence={'checker':r};raise e
    c=r['core'];need(r['library_input']==ev and c['source_sha256']==ev['derived_bundle_sha256'] and c['entry']==coordinate(ak)+'::'+entry and
          c['independent_transport_verified'] is True and c['checked_ir_serializable'] is True,'actual checked package identity differs')
    build={'core_sha256':r['engine']['sha256'],'checked_ir_sha256':c['checked_ir_sha256'],
            'derived_bundle_sha256':ev['derived_bundle_sha256'],'lock_sha256':ev['lock_sha256'],'application_sha256':ev['application_sha256'],
            'entry':c['entry'],'independent_transport_verified':True}
    return build

def pack(a,read_json,cli,publish_files):
    need(a.output.parent.is_dir() and not os.path.lexists(a.output),'new distribution output required')
    need(bool(a.core)==bool(a.core_sha256),'explicit alternate core requires exact SHA')
    app=read_json(a.package);ak=L.package_coordinate(app)
    lock=read_json(a.library_lock);L.validate_lock(lock)
    members=load_members(app,lock,a.library_dir)
    found={(p['id'],p['version']):p for p in members}
    declarations=licenses(read_json(a.license_file),found)
    # Snapshot only locked bytes; every checked input is from this private
    # staging set, not a mutable installed directory or a later read of app.
    with tempfile.TemporaryDirectory(prefix='bind-dist-pack-') as t:
        t=Path(t);lib=t/'packages';lib.mkdir();scratch_materialize(lib,found)
        auto,_=R.discover(app,lib)
        need(auto==lock,'lock must equal exact declared dependency closure; regenerate with package-lock')
        bundle,ev=L.assemble(app,a.package_entry,lock,lib)
        lf=t/'lock.json';lf.write_bytes(L.canonical(lock)+b'\n')
        build=checked_metadata(a,cli,lib,ak,a.package_entry,lf,ev)
        doc={'schema':SCHEMA,'application':{'id':ak[0],'version':ak[1],'entry':a.package_entry,'sha256':L.digest(app)},
             'lock':lock,'packages':members,'licenses':declarations,'checked_build':build}
        validate(doc)
    data=L.canonical(doc)+b'\n';need(len(data)<=MAX_BYTES,'distribution archive exceeds bound')
    publish_files([(a.output.absolute(),data)])
    return {'ok':True,'schema':'bind-package-pack-result-v1','archive':str(a.output.absolute()),'archive_sha256':rawsha(data),
            'bytes':len(data),'application':doc['application'],'lock':lock,'checked_build':build,
            'licenses':declarations,'license_scope':'caller declarations, not permission or rights verification',
            'runtime_execution':False,'business_approval':False},0

def install_members(directory,found):
    # Explicit operator directory only. No archive member name is used as a
    # filesystem path; strict exact coordinates determine every target name.
    created=False
    if not os.path.lexists(directory):
        directory.mkdir();created=True
    try:fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    except BaseException:
        if created:
            try:directory.rmdir()
            except OSError:pass
        raise
    dir_stat=os.fstat(fd);stages=[];linked=[];reused=[]
    def read_existing(k):
        try:os.stat(filename(k),dir_fd=fd,follow_symlinks=False)
        except FileNotFoundError:return False
        pkg=L.read_package(fd,*k)
        need(L.digest(pkg)==found[k]['sha256'],'installed coordinate has different content: '+coordinate(k))
        return True
    try:
        # Full conflict preflight before staging any new data.
        missing=[]
        for k in found:
            if read_existing(k):reused.append(coordinate(k))
            else:missing.append(k)
        for k in missing:
            name='.bind-install-'+secrets.token_hex(16)
            sf=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o644,dir_fd=fd)
            st=os.fstat(sf);stages.append((name,k,st.st_dev,st.st_ino))
            with os.fdopen(sf,'wb') as f:
                f.write(L.canonical(found[k]['source'])+b'\n');f.flush();os.fsync(f.fileno())
        for name,k,dev,ino in stages:
            os.link(name,filename(k),src_dir_fd=fd,dst_dir_fd=fd,follow_symlinks=False)
            linked.append((k,dev,ino))
        # Recheck reused files and every published coordinate, same actual dirfd.
        need(all(read_existing(k) for k in found),'installed package disappeared')
        os.fsync(fd)
        visible=directory.lstat()
        need(stat.S_ISDIR(visible.st_mode) and (visible.st_dev,visible.st_ino)==(dir_stat.st_dev,dir_stat.st_ino),
             'explicit install directory changed during publication')
        return [coordinate(k) for k,_,_ in linked],reused
    except BaseException:
        # Never unlink a concurrent replacement. Roll back only exact inodes
        # this call successfully linked. This is not a crash-atomic transaction.
        for k,dev,ino in reversed(linked):
            try:
                st=os.stat(filename(k),dir_fd=fd,follow_symlinks=False)
                if(st.st_dev,st.st_ino)==(dev,ino):os.unlink(filename(k),dir_fd=fd)
            except FileNotFoundError:pass
        raise
    finally:
        for name,_,dev,ino in stages:
            try:
                st=os.stat(name,dir_fd=fd,follow_symlinks=False)
                if(st.st_dev,st.st_ino)==(dev,ino):os.unlink(name,dir_fd=fd)
            except FileNotFoundError:pass
        os.close(fd)
        # If newly created and empty after failure, remove only our dir.
        if created:
            try:
                st=directory.lstat()
                if (st.st_dev,st.st_ino)==(dir_stat.st_dev,dir_stat.st_ino):directory.rmdir()
            except OSError:pass

def install(a,cli):
    data=read_archive(a.archive)
    need(digest(a.archive_sha256) and rawsha(data)==a.archive_sha256,'archive raw SHA differs from trusted pin')
    doc=L.parse(data);need(L.canonical(doc)+b'\n'==data,'archive not canonical deterministic format')
    ak,found=validate(doc)
    with tempfile.TemporaryDirectory(prefix='bind-dist-admit-') as t:
        t=Path(t);lib=t/'packages';lib.mkdir();scratch_materialize(lib,found);verify_closure(doc,ak,found,lib)
        _,ev=L.assemble(found[ak]['source'],doc['application']['entry'],doc['lock'],lib)
        lf=t/'lock.json';lf.write_bytes(L.canonical(doc['lock'])+b'\n')
        # Run only the trusted public static checker on the supplied ordinary
        # data. No graph execution or package-supplied commands. Engine version
        # must be explicit if not the default; never select from archive claims.
        actual=checked_metadata(a,cli,lib,ak,doc['application']['entry'],lf,ev)
        need(actual==doc['checked_build'],'claimed checked build differs from independent local static check')
    installed,reused=install_members(a.directory.absolute(),found)
    return {'ok':True,'schema':'bind-package-install-result-v1','archive_sha256':a.archive_sha256,
            'application':doc['application'],'application_path':str(a.directory.absolute()/filename(ak)),
            'directory':str(a.directory.absolute()),'installed':installed,'reused':reused,'lock':doc['lock'],
            'licenses':doc['licenses'],'checked_build':actual,
            'install_scope':'exact content, dependency and independently rechecked selected-entry build; not a signature or runtime verification',
            'runtime_execution':False,'authority_granted':False},0
