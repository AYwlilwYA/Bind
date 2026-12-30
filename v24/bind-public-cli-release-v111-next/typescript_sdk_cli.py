"""Explicit offline install of the exact already-acquired TypeScript SDK.

Never fetch or run npm/install scripts. The original archive and official
license are the only published local dependency files. Source adapters,
existing workspace/authority and release manifests remain untouched.
"""
from pathlib import Path
import base64,hashlib,json,os,shutil,stat,subprocess,sys,tempfile
VERSION='5.9.3'
SIZE=4377468
ARCHIVE='typescript-5.9.3.tgz'
SHA256='10e108c9cf7d5f2879053dff18515fb405abf2ccef63eaaf017d9c571687a1d3'
SHA1='5b4f59e15310ab17a216f5d6cf53ee476ede670f'
SHA512='jl1vZzPDinLr9eUt3J/t7V6FgNEw9QjvBPdysz9KfQDD41fQrC2Y4vKQdiaUpFT4bXlb1RHhLpp8wtm6M5TgSw=='
LICENSE='TYPESCRIPT-LICENSE.txt'
LICENSE_SHA='a7d00bfd54525bc694b6e32f64c7ebcf5e6b7ae3657be5cc12767bce74654a47'
VENDOR='bind-typescript-ast-v27'
HELPER={'prepare_vendor.py':'247c41d8681f65c23c72246008b49793649aca41703749dd9053e67b56813068',
 'typescript-5.9.3.files.json':'9eb97a18581c4bcfacc4e82b062622d4cf99c94faedd353fe8e873cd79fbf6a7',
 'bind_i64.mts':'b9b9b4553e142f6e67d315e1fe726894237157951fe06fdd15cbc1bf560efa86',
 'import_ts.cjs':'8436e45bf5c3ccd1c17d5514ffbc8185e4314fc413273f4cf94b047998cb1e6a'}
VALUE='b1fbfb2cb0cc02d03766d8616e2f0b0fb28f9615c926fcf1f20b1ca5da3701f0'
PROJECTS={
 'typescript-readonly-package-v1':('bind-typescript-readonly-v69',{'import_readonly_ts.cjs':'e52723c81d445a58233231acce522569b2f77b1d5133d7849a55a65fd74ecd3b','emit_readonly_ts.py':'769b40a31da6117556211b435f45f42eec884b65b8917489e95c28f97eddfdae','bind_value.mts':VALUE}),
 'typescript-readonly-generic-project-v1':('bind-typescript-generic-v70',{'import_generic_ts.cjs':'a1dce114a43527428e09dde6e686cd689ac3881dcf8ce968b3cb3c4697a7b399','emit_generic_ts.py':'6b33a8602b76b983ec979c43d6f551dbd7b7c1ca5259563302fc804b3232160d','bind_value.mts':VALUE}),
 'typescript-discriminated-project-v1':('bind-typescript-discriminated-v99',{'import_sum_ts.cjs':'ea3895c92bfcf85ecb57337e12e67db4250da02f234a7d33545d9e3f71d2940b','emit_sum_ts.py':'b820147658671144c913f950f7bc57bfe96c29dcf72809acbaea03257d77ad2d','bind_value.mts':VALUE})}

def h(b):return hashlib.sha256(b).hexdigest()
def register(subs):
    p=subs.add_parser('typescript-sdk',help='查看或从显式本地 TypeScript 5.9.3 官方已获取归档安装可选兼容依赖（无联网）')
    a=p.add_subparsers(dest='typescript_sdk_action',required=True)
    s=a.add_parser('status',help='只读准确检查已安装依赖')
    s.add_argument('--verify',action='store_true',help='临时私有展开并实际验证官方编译器版本与全部锁文件')
    i=a.add_parser('install',help='显式从本地准确归档安装到当前 CLI 安装副本；不覆盖任何文件')
    i.add_argument('--archive',type=Path,required=True,help='已获取的官方 typescript-5.9.3.tgz 文件')

def regular(p,need,maximum=8*1024*1024,exact_size=None):
    # Never follow the named leaf or read arbitrary devices/FIFOs.
    try:
        st=p.lstat()
        need(stat.S_ISREG(st.st_mode) and st.st_size<=maximum and (exact_size is None or st.st_size==exact_size),'E_PIN','regular bounded exact input required: '+str(p))
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as f:
            a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode)and (a.st_dev,a.st_ino,a.st_size)==(st.st_dev,st.st_ino,st.st_size),'E_PIN','input identity changed')
            b=f.read(maximum+1);z=os.fstat(f.fileno())
        y=p.lstat()
        need(stat.S_ISREG(z.st_mode) and stat.S_ISREG(y.st_mode) and len(b)==st.st_size and len(b)<=maximum and (z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns)==(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(y.st_dev,y.st_ino,y.st_size,y.st_mtime_ns),'E_PIN','input changed during snapshot: '+str(p))
        return b
    except OSError as e:need(False,'E_INPUT','cannot read explicit regular input '+str(p)+': '+str(e))

def archive_bytes(p,need):
    b=regular(p,need,maximum=SIZE,exact_size=SIZE)
    need(h(b)==SHA256 and hashlib.sha1(b).hexdigest()==SHA1 and base64.b64encode(hashlib.sha512(b).digest()).decode()==SHA512,'E_PIN','official TypeScript 5.9.3 archive size/hash differs; no install or fallback')
    return b

def source_status(root):
    result={}
    for directory,pins in [(VENDOR,HELPER),*PROJECTS.values()]:
        d=root/directory
        for n,digest in pins.items():
            p=d/n;key=directory+'/'+n
            if not os.path.lexists(p):s='missing'
            elif d.is_symlink()or not d.is_dir()or p.is_symlink()or not p.is_file()or not p.resolve().is_relative_to(root):s='not_regular_contained'
            else:
                try:s='exact' if p.stat().st_size<=1024*1024 and h(p.read_bytes())==digest else 'digest_mismatch'
                except OSError:s='unreadable'
            result[key]={'status':s,'expected_sha256':digest}
    return result

def existing(p,size,digest):
    if not os.path.lexists(p):return 'missing'
    if p.is_symlink()or not p.is_file():return 'not_regular'
    class Refused(Exception):pass
    def guard(ok,code,msg):
        if not ok:raise Refused(msg)
    try:return 'exact'if h(regular(p,guard,maximum=size,exact_size=size))==digest else 'digest_mismatch'
    except Refused:return 'digest_mismatch_or_unreadable'

def node_runtime():
    return shutil.which('node')

def compiler_check(b,root,node,need):
    # Original local helper is executed only from independently verified
    # project source, against the known exact archive bytes in private temp.
    v=root/VENDOR
    helper=regular(v/'prepare_vendor.py',need,maximum=4096);lock=regular(v/'typescript-5.9.3.files.json',need,maximum=65536)
    need(h(helper)==HELPER['prepare_vendor.py']and h(lock)==HELPER['typescript-5.9.3.files.json'],'E_ENGINE','exact original dependency helper/lock differs')
    files=json.loads(lock);need(isinstance(files,dict)and len(files)==101,'E_ENGINE','exact original compiler/lib lock')
    with tempfile.TemporaryDirectory(prefix='bind-ts-sdk-verify-')as td:
        w=Path(td);(w/ARCHIVE).write_bytes(b);(w/'prepare_vendor.py').write_bytes(helper)
        env=os.environ.copy()
        for k in ('NODE_OPTIONS','NODE_PATH','PYTHONPATH','PYTHONOPTIMIZE'):env.pop(k,None)
        try:
            z=subprocess.run([sys.executable,'-I',str(w/'prepare_vendor.py'),str(w/'vendor')],cwd=w,env=env,capture_output=True,timeout=60)
            need(z.returncode==0,'E_ENGINE','exact original local archive preparation failed')
            p=w/'vendor/package';pkg=json.loads(regular(p/'package.json',need,maximum=65536))
            need(pkg.get('name')=='typescript'and pkg.get('version')==VERSION and pkg.get('license')=='Apache-2.0','E_PIN','exact official package metadata')
            license=regular(p/'LICENSE.txt',need,maximum=65536,exact_size=9197)
            need(h(license)==LICENSE_SHA,'E_PIN','exact official license differs')
            for n,digest in files.items():
                need(Path(n).name==n and h(regular(p/'lib'/n,need,maximum=16*1024*1024))==digest,'E_PIN','official compiler/lib lock differs: '+n)
            # Exact archived official tsc, not a global tsc or alternate version.
            n=subprocess.run([node,'--version'],cwd=w,env=env,capture_output=True,text=True,timeout=30)
            t=subprocess.run([node,str(p/'lib/tsc.js'),'--version'],cwd=w,env=env,capture_output=True,text=True,timeout=60)
            need(n.returncode==0 and n.stdout.strip().startswith('v')and not n.stderr and t.returncode==0 and t.stdout.strip()=='Version '+VERSION and not t.stderr,'E_ENGINE','actual local Node/official compiler version check failed')
        except (subprocess.TimeoutExpired,OSError,ValueError)as e:need(False,'E_ENGINE','local exact compiler verification failed: '+str(e))
    return license,{'node_version':n.stdout.strip(),'typescript_version':VERSION,'license':'Apache-2.0','official_file_lock_verified_count':len(files),'official_tsc_version_verified':True,'official_archive_sha256':SHA256,'official_license_sha256':LICENSE_SHA}

def invoke(a,*,root,need,publish_files):
    root=Path(root).resolve();v=root/VENDOR;dst=v/ARCHIVE;lic=v/LICENSE
    source=source_status(root);source_exact=all(x['status']=='exact'for x in source.values())
    safe_vendor=v.is_dir()and not v.is_symlink()and v.resolve().is_relative_to(root)
    archive=existing(dst,SIZE,SHA256)if safe_vendor else 'unsafe_or_missing_directory';license_state=existing(lic,9197,LICENSE_SHA)if safe_vendor else 'unsafe_or_missing_directory'
    node=node_runtime()
    status={'ok':True,'schema':'bind-typescript-sdk-local-v1','installation_root':str(root),'typescript_version':VERSION,'archive_expected_bytes':SIZE,
            'archive_expected_sha256':SHA256,'license':'Apache-2.0','license_expected_sha256':LICENSE_SHA,'archive_path':str(dst),'archive_status':archive,'license_status':license_state,
            'source_adapters':source,'all_source_adapters_exact':source_exact,'node_present':node is not None,'installed_dependency_ready':source_exact and archive==license_state=='exact'and node is not None,
            'actual_compiler_verified_now':False,'network_used':False,'npm_or_install_scripts_run':False,'workspace_created':False,'authority_changed':False,
            'scope':'Optional exact local compiler dependency only; supported source subsets still checked per original adapter; no arbitrary TS/JS or Android/Windows claims.',
            'standard_project_profiles':list(PROJECTS),'legacy_standard_inbound_profiles':['typescript-checked-i64-sdk'],'legacy_historical_number_profile':'typescript-number-f64','legacy_reverse_not_supported':True}
    if a.typescript_sdk_action=='status':
        if a.verify:
            need(status['installed_dependency_ready'],'E_ENGINE','exact source closure, local archive/license and Node required for actual compiler verification')
            _,proof=compiler_check(archive_bytes(dst,need),root,node,need);status.update(actual_compiler_verified_now=True,compiler=proof)
        return status,0
    need(a.typescript_sdk_action=='install','E_INPUT','explicit local setup action')
    need(source_exact and v.is_dir()and not v.is_symlink()and v.resolve().is_relative_to(root),'E_ENGINE','exact optional source adapter closure missing or differs; install the matching source release first')
    need(node is not None,'E_ENGINE','local Node executable unavailable; no automatic installation')
    need(archive in ('missing','exact')and license_state in ('missing','exact'),'E_PIN','existing optional archive/license differs; no overwrite or automatic repair')
    data=archive_bytes(a.archive.absolute(),need);license,proof=compiler_check(data,root,node,need)
    # Recheck original adapter identity and destination state after temporary
    # compiler verification; publish only absent files without replacement.
    need(v.is_dir()and not v.is_symlink()and v.resolve().is_relative_to(root)and source_status(root)==source and existing(dst,SIZE,SHA256)==archive and existing(lic,9197,LICENSE_SHA)==license_state,'E_STALE','optional source or destination changed during verification')
    writes=[]
    if archive=='missing':writes.append((dst,data))
    if license_state=='missing':writes.append((lic,license))
    if writes:publish_files(writes)
    need(existing(dst,SIZE,SHA256)==existing(lic,9197,LICENSE_SHA)=='exact','E_PIN','published optional dependency differs')
    status.update(archive_status='exact',license_status='exact',installed_dependency_ready=True,actual_compiler_verified_now=True,compiler=proof,already_installed=not writes,
                  installed_files=[{'path':str(p),'sha256':h(b)}for p,b in writes],existing_release_files_modified=False)
    return status,0
