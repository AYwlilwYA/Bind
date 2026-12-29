"""Build the new explicit bounded driver from exact bundled source and system pins.
Never accept external object input; original driver and entire old kit immutable.
"""
import os,pathlib,shlex,shutil,subprocess,time
import shared_link as link
P=pathlib.Path
LOCK_SHA='db7a9674263bfc2aebf1e8a1ce3fe0b10067ca8076679c23784d32cfc25305c3'
def build_driver(root,kit,work):
    bundled=P(__file__).resolve().parent.parent
    mpath=bundled/'driver-build-lock.json';link.need(link.file_sha(mpath)==LOCK_SHA,'E_ENGINE','exact new driver source lock differs')
    m=link.parse(mpath.read_bytes());link.need(m['schema']=='bind-v35-driver-source-build-lock-v1' and link.verify_kit(root)==kit,'E_ENGINE','exact original native kit required')
    origin=link.parse((root/'bind-native-v19-gc-resource-runtime-kit/source-lock.json').read_bytes())['all_sources']
    for v in m['original_exact_source_dependencies'].values():link.need(origin[v['dest']]==v['sha256'],'E_ENGINE','exact original driver source provenance differs')
    source=bundled/'driver-source';(work/'include').mkdir();(work/'src').mkdir();(work/'build').mkdir()
    for name,h in m['source_sha256'].items():
        path=source/name;link.need(not path.is_symlink()and path.is_file()and path.resolve().is_relative_to(source)and link.file_sha(path)==h,'E_ENGINE','new bounded source differs '+name)
        (work/name).write_bytes(path.read_bytes())
    def verify_system():
        cc=P(m['compiler']);cc1=P(m['cc1plus']['path'])
        link.need(m['compiler']==kit['compiler']and link.file_sha(cc)==m['compiler_sha256']and str(cc1.resolve())==m['cc1plus']['resolved']and link.file_sha(cc1)==m['cc1plus']['sha256'],'E_ENGINE','actual new driver compiler pins differ')
        for path,x in m['system_headers'].items():
            p=P(path);link.need(p.is_file()and str(p.resolve())==x['resolved']and link.file_sha(p)==x['sha256'],'E_ENGINE','actual compiled driver system header differs '+path)
    verify_system()
    actual_cc1=subprocess.check_output([m['compiler'],'-print-prog-name=cc1plus'],text=True).strip()
    link.need(actual_cc1==m['cc1plus']['path'],'E_ENGINE','driver frontend path differs')
    t=time.perf_counter()
    result=subprocess.run([m['compiler'],*m['flags']],cwd=work,capture_output=True,timeout=150,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','TZ':'UTC','TMPDIR':str(work)})
    dt=time.perf_counter()-t
    link.need(result.returncode==0 and not result.stdout and not result.stderr,'E_ENGINE','new driver compilation failed '+result.stderr.decode(errors='replace')[-1000:])
    dep=(work/'build/large-driver.d').read_text().replace('\\\n',' ');tokens=shlex.split(dep.split(':',1)[1]);local={p for p in tokens if not P(p).is_absolute()};system={p for p in tokens if P(p).is_absolute()}
    link.need(local==set(m['source_sha256'])and system==set(m['system_headers']),'E_ENGINE','actual compiled header dependency set differs')
    verify_system();link.need(all(link.file_sha(work/p)==h for p,h in m['source_sha256'].items())and link.verify_kit(root)==kit,'E_ENGINE','new driver source/original runtime changed')
    obj=work/'build/large-driver-verified.o';data=obj.read_bytes();link.elf_header(data,1);h=link.digest(data)
    link.need(h==m['expected_driver_sha256'],'E_ENGINE','new explicit compiled driver differs from frozen candidate')
    return obj,{'schema':'bind-v35-driver-build-result-v1','driver_sha256':h,'driver_bytes':len(data),'compile_seconds':dt,'source_sha256':m['source_sha256'],'actual_system_header_count':len(system),'actual_local_header_and_source_count':len(local),'toolchain_lock_sha256':LOCK_SHA,'actual_compile_flags':m['flags'],'original_runtime_kit_sha256':link.KIT_SHA,'original_public_driver_unchanged':True}
