"""Public glue for existing Python/C AST bridges, no new translator semantics.
Use their actual checked graph entry with the selected common core, then pin
same source at the public check boundary before publishing new outputs.
"""
from pathlib import Path
import hashlib,importlib.util,os,stat,sys,tempfile,subprocess,fcntl
from experiments.object_view import Error,need,canon,sha
H=Path(__file__).resolve().parent;R=H.parent
COMP={
 'python-map':('python-bidir-map','7272ebd68519dcfd081148cc399e6eed3ab8f8e8afac38a507904d11445e0960','bind_checked_map_py.py','b5b514458454916a12e18f76f18a286beea48dd9a1ccfa609fa910317c0c0db0','import_py','export_py'),
 'python-range':('python-bidir-range','41cde8d29f1a64461c27b4408eb9b69ca1e6fa7d15d87117ab8c21fa1fad0d42','bind_checked_py.py','474758e2ca7b8927ae4b80857da00a4b860ee5e64949a99f946f7007e49c1d2b','import_py','export_py'),
 'python-value-collections':('python-bidir-value-collections','e1f0eb35307cf97280bd21785aa2ba9fd490a554bb3442c8034aafc8b428ce7f','bind_checked_py.py','474758e2ca7b8927ae4b80857da00a4b860ee5e64949a99f946f7007e49c1d2b','import_py','export_py'),
 'python-collections':('python-bidir-collections','23450ccd0a66142b60386f715040816459eb88c5c4b39e48c2cd75d3106a4a15','bind_checked_py.py','474758e2ca7b8927ae4b80857da00a4b860ee5e64949a99f946f7007e49c1d2b','import_py','export_py'),
 'c-i64':('c-bidir','9e95d8192e807fac3a721426c2249bdc735a06b1fb1073e3c6ac690ca12d19bd','bind_checked.h','26fd576b37f906544c67513a789c54c98d6a7eeec74ba0cee6d7c0c2c082aa79','import_c','export_c'),
 'c-fixed32':('c-bidir-typed32','f292800ea7f819ff93ec35f51f637d3472c3295afa184d213a9f9fd5450787ee','bind_checked32.h','55d0aec794ae864c14f50724a52f962e3024739a4f99354940b4e0f41a3d16ad','import_c','export_c')}
MAP_PROFILE={'bind-python-map-projection-v5':'python-map','bind-python-range-projection-v4':'python-range','bind-python-value-projection-v3':'python-value-collections','bind-python-projection-v2':'python-collections','bind-c-projection-v1':'c-i64','bind-c-fixed32-projection-v1':'c-fixed32'}
PROFILE_LANG={'python-map':'python','python-range':'python','python-value-collections':'python','python-collections':'python','c-i64':'c','c-fixed32':'c'}
PROFILE_RECEIPT={'python-map':'bounded_python_readonly_typed_text_keyed_maps','python-range':'bounded_i64_python_range_unit_steps_value_collections','python-value-collections':'explicit_bounded_i64_python_list_enumerate_unique_local_builder','python-collections':'pure_typed_i64_bool_homogeneous_list_python','c-i64':'pure_typed_i64_bool_C11_scalar','c-fixed32':'c11-fixed32-int-unsigned-twos-complement-v1'}
MAX_INPUT=4*1024*1024

def rawsha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def bounded(p):
    fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_size<=MAX_INPUT,'E_RESOURCE','translation requires a bounded regular input file (4 MiB)')
        with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(MAX_INPUT+1)
        need(len(b)<=MAX_INPUT,'E_RESOURCE','translation input exceeds 4 MiB');return b
    finally:os.close(fd)

def register(sub,core):
    p=sub.add_parser('translate-language',help='explicit checked Python/C subset ↔ Bind, official AST TypeScript subset → Bind')
    p.add_argument('--from',dest='from_language',required=True,choices=('bind','python','c','typescript','cpp','java'))
    p.add_argument('--to',dest='to_language',required=True,choices=('bind','python','c','cpp','java','typescript'))
    p.add_argument('--source',required=True,type=Path,help='existing source or exact Bind source file, not a workspace edit')
    dest=p.add_mutually_exclusive_group(required=True)
    dest.add_argument('--output','-o',type=Path,help='new output file; never overwrite')
    dest.add_argument('--apply-to',type=Path,help='explicit ordinary Bind file CAS (requires exact file pin and map SHA; never workspace commit)')
    p.add_argument('--profile',choices=(*COMP,'c-fixed32-multi','c-fixed32-const-data-multi','c-fixed32-mutable-data-multi','c-fixed-width','c-fixed-width-multi','typescript-checked-i64-sdk','typescript-number-f64','typescript-readonly-package-v1','typescript-readonly-generic-project-v1','typescript-discriminated-project-v1','python-closed-result-project-v1','python-keyword-result-project-v1','cpp-gcc14-closed','cpp-gcc14-control','cpp-gcc14-width','cpp-libclang19-pod-value','cpp-libclang19-pod-project-v1','cpp-libclang19-template-project-v1','cpp-libclang19-role-template-project-v1','cpp-libclang19-enum-value','c-lp64-closed-callback','c-lp64-closed-callback-project-v1','c-lp64-structured-switch-project-v1','c-lp64-local-struct','c-lp64-embedded-array-project','c-gcc14-closed-ssa','c-gcc14-byte-memory','c-gcc14-reachable-ssa','java-javac21-static','java-javac21-record-value','java-javac21-record-project','java-javac21-sealed-record-project','java-javac21-role-sum-project','java-javac21-managed','java-javac21-ownership','java-javac21-object','java-javac21-composition','java-javac21-arrays','java-javac21-exceptions','java-javac21-sum-exceptions'),help='explicit source profile; Bind 0.1 C import: omit profile only for reviewed scalar/project auto selection; legacy C defaults to i64, fixed32 remains explicit; TypeScript requires checked-i64 SDK or number-f64 profile')
    p.add_argument('--c-abi',choices=('lp64-signed-char','lp64-unsigned-char'),help='exact ABI for explicit c-fixed-width only')
    p.add_argument('--identity-map',type=Path,help='exact multi-TU identity map on derived project export')
    p.add_argument('--expect-map-sha256',help='canonical projection-map hash, mandatory for apply-to')
    p.add_argument('--entry',help='explicit stable entry DefID (import direction only)')
    p.add_argument('--map',type=Path,help='input identity map on legacy import; output map on export or TypeScript AST import (default OUTPUT.map.json)')
    p.add_argument('--java-managed-selection',choices=('all','compact'),help='explicit reviewed managed JDK binding subset; no run grants')
    p.add_argument('--java-namespace',help='explicit stable identity namespace for Java static import')
    p.add_argument('--java-entry-name',help='actual Java static method entry name')
    p.add_argument('--java-entry-descriptor',help='actual JVM primitive method descriptor for exact overload selection')
    p.add_argument('--java-base-source',type=Path,help='exact earlier ordinary source identified by Java origin map when projecting an edited graph')
    p.add_argument('--c-struct-namespace',help='explicit stable namespace for closed C local struct import')
    p.add_argument('--c-struct-base-source',type=Path,help='exact earlier Bind graph for C struct projection')
    p.add_argument('--c-callback-namespace',help='explicit stable namespace for closed C callback import')
    p.add_argument('--c-callback-base-source',type=Path,help='earlier exact ordinary Bind authority of prior closed C callback mapping when edited')
    p.add_argument('--cpp-namespace',help='explicit stable namespace for closed GCC C++ import')
    p.add_argument('--cpp-entry-symbol',help='exact actual GCC mangled entry symbol for closed C++ import')
    p.add_argument('--cpp-base-source',type=Path,help='exact earlier ordinary Bind graph identified by prior C++ identity map; required when current graph changed')
    p.add_argument('--typescript-dir',type=Path,help='optional prepared official TypeScript 5.9.3 directory; otherwise exact bundled offline dependency')
    p.add_argument('--notes',type=Path,help='existing display notes on export')
    p.add_argument('--notes-out',type=Path,help='new source notes on import (default OUTPUT.notes.json)')
    p.add_argument('--runtime-out',type=Path,help='new adjacent checked runtime adapter on export (default standard filename)')
    p.add_argument('--expect-input-sha256',help='exact raw input file identity')
    p.add_argument('--pin',type=Path,help='exact detached Bind source ProgramPin on export or explicit file CAS')
    p.add_argument('--core',type=Path,default=core);p.add_argument('--core-sha256')
    import standard_language_translation as st
    st.register(p);p.set_defaults(standard_default_core=core)
    return p

class PublicationUncertain(Exception):
    def __init__(self,receipt):
        self.receipt=receipt
        super().__init__(receipt['error'])

def read_authority(path):
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC|os.O_NOFOLLOW)
    try:
        st=os.fstat(fd)
        need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=MAX_INPUT,'E_RESOURCE','file CAS requires a bounded single-link regular file')
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(MAX_INPUT+1)
        need(len(raw)<=MAX_INPUT,'E_RESOURCE','authority file exceeds 4MiB')
        return raw,st
    finally:os.close(fd)

def apply_file(a,candidate,mapping,mod,export_name,identity,file_pin,pin_validate,read_json,parse,verify_inputs):
    # Same ordinary file candidate model as the verified typed32 bridge:
    # checked graph, exact parent pin and exact re-derived projection map.
    # Cooperative process lock; no pretend connection to Project approval.
    path=a.apply_to.absolute()
    lock=path.with_name('.'+path.name+'.bind-file-cas.lock')
    fd=os.open(lock,os.O_RDWR|os.O_CREAT|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
    try:
        stlock=os.fstat(fd);need(stat.S_ISREG(stlock.st_mode) and stlock.st_nlink==1,'E_STALE','invalid file CAS lock')
        fcntl.flock(fd,fcntl.LOCK_EX)
        raw,oldstat=read_authority(path);old=parse(raw)
        need(isinstance(old,dict) and old.get('schema')==2,'E_PROFILE','only ordinary typed32 file authority admitted')
        base=file_pin(old);supplied=read_json(a.pin)
        need(isinstance(supplied,dict) and supplied.get('store_id') is None and supplied.get('snapshot_sha256') is None,'E_SCOPE','workspace ProgramPin cannot authorize file-level CAS')
        pin_validate(supplied,base)
        need(mapping.get('source_sha256')==base['source_sha256'],'E_STALE','projection parent differs from exact source')
        _,derived=getattr(mod,export_name)(old,mapping.get('notes'))
        need(canon(mapping)==canon(derived),'E_MAP','supplied identity map differs from rederived exact parent map')
        need(candidate.get('entry')==old.get('entry') and set(candidate['defs'])==set(old['defs']),'E_MAP','file CAS cannot change stable root/definition set')
        for id,fn in old['defs'].items():
            new=candidate['defs'][id]
            need(fn['params']==new['params'] and fn['returns']==new['returns'],'E_MAP','file CAS cannot change stable port/return signature')
        change=[{'definition_id':id,'old_sha256':sha(fn),'new_sha256':sha(candidate['defs'][id])}for id,fn in sorted(old['defs'].items())if canon(fn)!=canon(candidate['defs'][id])]
        need(bool(change),'E_EDIT','no semantic change to publish')
        data=canon(candidate)+b'\n';need(len(data)<=MAX_INPUT,'E_RESOURCE','candidate too large for file authority')
        verify_inputs()
        # Last full exact-byte and inode check before atomic replacement.
        # Cooperating peers serialize on the same persistent lock inode.
        def same():
            again,st=read_authority(path)
            need(again==raw and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(oldstat.st_dev,oldstat.st_ino,oldstat.st_size,oldstat.st_mtime_ns,oldstat.st_ctime_ns),'E_STALE','authority changed during validation')
            need((lock.lstat().st_dev,lock.lstat().st_ino)==(stlock.st_dev,stlock.st_ino),'E_STALE','file CAS lock inode changed')
        same()
        tmpfd,tmp=tempfile.mkstemp(prefix='.bind-cas-',dir=path.parent);tmp=Path(tmp)
        try:
            with os.fdopen(tmpfd,'wb') as f:
                os.fchmod(f.fileno(),stat.S_IMODE(oldstat.st_mode)&0o777)
                f.write(data);f.flush();os.fsync(f.fileno())
            verify_inputs();same()
            os.replace(tmp,path)
            # One file replacement is atomic; fsync parent makes durability
            # explicit. A sync error after replace is not a rollback claim.
            try:
                d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
                try:os.fsync(d)
                finally:os.close(d)
                actual,_=read_authority(path)
                need(actual==data,'E_STALE','replacement changed after publication')
            except (OSError,Error) as e:
                raise PublicationUncertain({'ok':False,'code':'E_PUBLICATION_UNKNOWN','error':'atomic replace occurred; durability/observed final bytes uncertain: '+str(e),'published':None,'previous_program':base,'candidate_program':identity,'authority_scope':'ordinary_file_cas_no_workspace'})from e
        finally:tmp.unlink(missing_ok=True)
        return base,change,{'path':str(path),'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
    finally:os.close(fd)


MULTI_PATH=R/'bind-c-multitu-next/src/multitu.py'
MULTI_SHA='a6bf4ab893a0deed30c040394f191c4f0242ac6e5de930aadef8f9c0f2e689bb'
CONST_DATA_PATH=R/'bind-c-const-data-next/src/const_data.py'
CONST_DATA_SHA='78b4d559a8513891a0c197d714728f04ad08dbfdfa87f7363a1458c868f921fa'
MUTABLE_DATA_PATH=R/'bind-c-mutable-array-next/src/mutable_array.py'
MUTABLE_DATA_SHA='e613551db0b272c4f99285496efec155e2774dbf564db3773963829873e17ee3'
def load_c_vendor(parse):
    # C is optional but portable: exact preinstalled BSD-3-Clause
    # pycparser 3.0 bytes, with its license, bundled rather than downloading.
    vendor=H/'vendor';vm=vendor/'PYCPARSER-MANIFEST.json'
    need(vm.is_file() and rawsha(vm)=='25feda4260eddaf4c3010a8fd5893637fb8203479a869522497e3dc54a9f85d4','E_ENGINE','vendored C AST parser manifest differs')
    lock=parse(vm.read_bytes())
    need(all((vendor/key).is_file() and rawsha(vendor/key)==fp for key,fp in lock['files'].items()),'E_ENGINE','vendored C AST parser bytes differ')
    need('pycparser' not in sys.modules,'E_ENGINE','C parser must load the pinned vendor, not a preloaded alternate')
    sys.path.insert(0,str(vendor))

def invoke_multitu(a,*,core_identity,core_call,file_pin,pin_validate,read_json,parse,publish_files):
    # Explicit new profile only. A manifest is never guessed from raw C
    # text; legacy fixed32/i64/Python remain their original profiles.
    inbound=a.from_language=='c' and a.to_language=='bind'
    outbound=a.from_language=='bind' and a.to_language=='c'
    need(inbound or outbound,'E_PROFILE','multi-TU profile is C ↔ Bind only')
    need(a.output and not a.apply_to and not any((a.entry,a.notes,a.runtime_out,a.notes_out)),'E_INPUT','multi-TU uses a manifest entry and new outputs only; Project/file apply not authorized')
    need(rawsha(MULTI_PATH)==MULTI_SHA,'E_ENGINE','multi-TU translator component differs')
    mutable_profile=a.profile=='c-fixed32-mutable-data-multi'
    data_profile=a.profile in ('c-fixed32-const-data-multi','c-fixed32-mutable-data-multi')
    component=MUTABLE_DATA_PATH if mutable_profile else CONST_DATA_PATH if data_profile else MULTI_PATH
    component_sha=MUTABLE_DATA_SHA if mutable_profile else CONST_DATA_SHA if data_profile else MULTI_SHA
    need(rawsha(component)==component_sha,'E_ENGINE','exact selected C data projection differs')
    load_c_vendor(parse)
    spec=importlib.util.spec_from_file_location('_bind_public_multitu',component)
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    core,core_sha=core_identity(a);mod.b.BIN=core
    source_raw=bounded(a.source);source_sha=hashlib.sha256(source_raw).hexdigest()
    need(a.expect_input_sha256 is None or a.expect_input_sha256==source_sha,'E_PIN','multi-TU raw input differs')
    mp=a.map if inbound else a.identity_map
    need((inbound and not a.identity_map and not a.pin)or(outbound and a.identity_map and not a.map),'E_INPUT','import --map prior identity or export --identity-map exact current map')
    identity=parse(bounded(mp)) if mp else None;map_sha=sha(identity)if identity is not None else None
    need(a.expect_map_sha256 is None or a.expect_map_sha256==map_sha,'E_MAP','multi-TU identity map digest differs')
    out=a.output.absolute();need(not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','new output file/directory required')
    try:
        with tempfile.TemporaryDirectory(prefix='multi-c-admission-',dir=H)as td:
            d=Path(td)
            if inbound:
                graph,newmap,notes=mod.import_project(a.source,identity);program=file_pin(graph)
            else:
                graph=parse(source_raw);program=file_pin(graph)
                if a.pin:pin_validate(read_json(a.pin),program)
                if mutable_profile:
                    # An old identity map may be explicitly rebound only
                    # to the exact present source pin and supplied map SHA.
                    # Reverse requires full structural proof and exact actual
                    # reimport; this does not publish a new authority version.
                    notes=mod.export_project(graph,identity,d/'projection',prior_identity_explicit=bool(a.pin and a.expect_map_sha256))
                else:notes=mod.export_project(graph,identity,d/'projection')
            p=d/'source.json';p.write_bytes(canon(graph))
            receipt,rc=core_call([str(core),'check',str(p),'--expect-source-sha',program['source_sha256']],core,core_sha)
            need(rc==0 and receipt['ok'] and receipt.get('source_sha256')==program['source_sha256'] and receipt.get('source_schema')==('bind-bundle-v1' if data_profile else 2),'E_CHECK','actual same source C projection check failed')
            need(rawsha(component)==component_sha and rawsha(MULTI_PATH)==MULTI_SHA and rawsha(core)==core_sha and hashlib.sha256(bounded(a.source)).hexdigest()==source_sha,'E_PIN','actual input/translator/core changed before publication')
            if mp:need(sha(parse(bounded(mp)))==map_sha,'E_PIN','input identity map changed')
            if inbound:
                current,raw,_=mod.read_project(a.source)
                need(sha(current)==notes['project_manifest_sha256'] and {k:hashlib.sha256(v).hexdigest()for k,v in raw.items()}==notes['source_files'],'E_PIN','translation unit/header changed before publication')
                files=[(out,canon(graph)+b'\n'),(Path(str(out)+'.map.json'),canon(newmap)+b'\n'),(Path(str(out)+'.notes.json'),canon(notes)+b'\n')]
                publish_files(files);new_map_sha=sha(newmap)
            else:
                out.mkdir(mode=0o700)
                try:
                    files=[(out/f.name,f.read_bytes())for f in sorted((d/'projection').iterdir())if f.is_file()]
                    publish_files(files)
                except BaseException:
                    try:out.rmdir()
                    except OSError:pass
                    raise
                new_map_sha=notes['identity_sha256']
        return {'ok':True,'program':program,'profile_selection':a.profile,'translator_sha256':component_sha,'checked_core_sha256':core_sha,'core':receipt,'published':True,'input_raw_sha256':source_sha,'input_map_sha256':map_sha,'output_map_sha256':new_map_sha,
                'artifacts':[{'path':str(p),'sha256':hashlib.sha256(v).hexdigest(),'bytes':len(v)}for p,v in files],
                'authority_scope':'new_checked_source_candidate_not_workspace_commit' if inbound else 'derived_multitu_text_projection_not_second_authority','translation_evidence':notes},0
    except mod.Error as e:return {**e.data(),'published':False,'profile_selection':a.profile},1
def invoke(a,*,core_identity,core_call,file_pin,pin_validate,read_json,parse,publish_files):
    if getattr(a,'standard',None) is not None:
        need(rawsha(H/'standard_language_translation.py')=='06d7cab73d376ce775a278e6638dbb9ef4f53693d8469dbff3ee4ea6e3fd9ae0' and rawsha(H/'normalize_translation_candidate.py')=='b3f3f75e4a2f5e8dbadacc9f0335735098c647c2abf20fc6efaa1ed014c28dd9','E_ENGINE','pinned standard translation bridge differs; no fallback')
        import standard_language_translation as st
        return st.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,legacy=invoke,core_identity=core_identity,file_pin=file_pin,pin_validate=pin_validate,read_json=read_json,core_call=core_call,publish_files=publish_files)
    need(a.profile not in ('python-closed-result-project-v1','python-keyword-result-project-v1'),'E_PROFILE','Python finite-result project translation requires explicit --standard bind-0.1; no legacy fallback')
    need(a.profile not in ('c-gcc14-reachable-ssa','c-gcc14-byte-memory'),'E_PROFILE','selected GCC14 source-set translation requires explicit --standard bind-0.1; no legacy fallback')
    need(a.profile!='c-lp64-embedded-array-project','E_PROFILE','C embedded array translation requires explicit --standard bind-0.1; no legacy fallback')
    need(a.profile not in ('typescript-readonly-package-v1','typescript-readonly-generic-project-v1','typescript-discriminated-project-v1') and a.to_language!='typescript','E_PROFILE','readonly TypeScript reverse/project translation requires explicit --standard bind-0.1; no legacy fallback')
    need(not any(getattr(a,k,None) for k in ('source_dialect','source_abi','target_package','target_version','standard_base_source','editable_projection')),'E_INPUT','standard translation options require explicit --standard bind-0.1')
    if a.profile=='c-lp64-local-struct':
        import c_struct_cli
        return c_struct_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,read_json=read_json,file_pin=file_pin,pin_validate=pin_validate,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    need(not any((a.c_struct_namespace,a.c_struct_base_source)),'E_INPUT','C struct options require explicit local struct profile')
    if a.profile=='c-gcc14-closed-ssa':
        import c_gcc_ssa_cli
        return c_gcc_ssa_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,core_identity=core_identity,core_call=core_call,publish_files=publish_files,file_pin=file_pin,pin_validate=pin_validate,read_json=read_json)
    if a.profile=='java-javac21-sum-exceptions':
        import java_sum_exceptions_cli
        return java_sum_exceptions_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    if a.profile=='java-javac21-exceptions':
        import java_exceptions_cli
        return java_exceptions_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    if a.profile=='java-javac21-arrays':
        import java_arrays_cli
        return java_arrays_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    if a.profile=='java-javac21-composition':
        import java_composition_cli
        return java_composition_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    if a.profile=='java-javac21-object':
        import java_object_cli
        return java_object_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    if a.profile=='java-javac21-ownership':
        import java_ownership_cli
        return java_ownership_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    if a.profile=='java-javac21-managed':
        import java_managed_cli
        return java_managed_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    need(a.java_managed_selection is None,'E_INPUT','managed selection applies only to explicit Java managed profile')
    if a.from_language=='java' or a.to_language=='java' or a.profile=='java-javac21-static':
        import java_static_cli
        return java_static_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,read_json=read_json,file_pin=file_pin,pin_validate=pin_validate,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    need(all(getattr(a,k,None) is None for k in ('java_namespace','java_entry_name','java_entry_descriptor','java_base_source')),'E_INPUT','Java options apply only to explicit Java static profile')
    if a.profile=='c-lp64-closed-callback':
        import c_callback_cli
        return c_callback_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,read_json=read_json,file_pin=file_pin,pin_validate=pin_validate,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    need(getattr(a,'c_callback_namespace',None) is None and getattr(a,'c_callback_base_source',None) is None,'E_INPUT','C callback options apply only to explicit closed callback profile')
    if a.to_language=='cpp':
        import cpp_projection_cli
        return cpp_projection_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,read_json=read_json,file_pin=file_pin,pin_validate=pin_validate,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    need(getattr(a,'cpp_base_source',None) is None,'E_INPUT','--cpp-base-source only applies to C++ projection')
    if a.from_language=='cpp' or a.profile in ('cpp-gcc14-closed','cpp-gcc14-control'):
        import cpp_executable_cli
        return cpp_executable_cli.invoke(a,root=R,bounded=bounded,need=need,canon=canon,parse=parse,file_pin=file_pin,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    need(getattr(a,'cpp_namespace',None) is None and getattr(a,'cpp_entry_symbol',None) is None,'E_INPUT','C++ options only apply to explicit C++ import')
    if a.from_language=='typescript' or a.profile in ('typescript-checked-i64-sdk','typescript-number-f64'):
        import ts_ast_translation
        return ts_ast_translation.invoke(a,bounded=bounded,need=need,canon=canon,parse=parse,read_json=read_json,file_pin=file_pin,core_identity=core_identity,core_call=core_call,publish_files=publish_files)
    need(getattr(a,'typescript_dir',None) is None,'E_INPUT','--typescript-dir applies only to TypeScript AST import')
    if a.profile=='c-fixed-width-multi':
        component=R/'bind-c-width-project-next/public_project.py'
        need(component.is_file() and rawsha(component)=='01ca4f122df61620558e1c659805c9d17d1d98cdbcfc2aa5be08459adb04d478','E_ENGINE','exact width multi-project projection differs')
        spec=importlib.util.spec_from_file_location('_bind_public_c_width_project',component)
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        return m.invoke(a,root=R,core_identity=core_identity,core_call=core_call,file_pin=file_pin,pin_validate=pin_validate,read_json=read_json,parse=parse,publish_files=publish_files,bounded=bounded,rawsha=rawsha,load_c_vendor=load_c_vendor)
    if a.profile=='c-fixed-width':
        component=R/'bind-c-width-bidir-next/public_width.py'
        need(component.is_file() and rawsha(component)=='1d2abed95eb86b37b4386aab66610ac8e5c3362836ba6215cebce6fe6c3bf651','E_ENGINE','exact width C projection differs')
        spec=importlib.util.spec_from_file_location('_bind_public_c_width',component)
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        return m.invoke(a,root=R,core_identity=core_identity,core_call=core_call,file_pin=file_pin,pin_validate=pin_validate,read_json=read_json,parse=parse,publish_files=publish_files,bounded=bounded,rawsha=rawsha,load_c_vendor=load_c_vendor)
    need(getattr(a,'c_abi',None) is None,'E_INPUT','--c-abi applies only to c-fixed-width')
    if a.profile in ('c-fixed32-multi','c-fixed32-const-data-multi','c-fixed32-mutable-data-multi'):
        return invoke_multitu(a,core_identity=core_identity,core_call=core_call,file_pin=file_pin,pin_validate=pin_validate,read_json=read_json,parse=parse,publish_files=publish_files)
    need(a.identity_map is None,'E_INPUT','identity-map only applies to explicit multi-TU profile')
    inbound=a.to_language=='bind' and a.from_language in ('c','python')
    outbound=a.from_language=='bind' and a.to_language in ('c','python')
    need(inbound or outbound,'E_UNSUPPORTED','only Python→Bind, C→Bind, Bind→Python and Bind→C are supported')
    lang=a.from_language if inbound else a.to_language
    src=bounded(a.source);src_sha=hashlib.sha256(src).hexdigest()
    need(a.expect_input_sha256 is None or src_sha==a.expect_input_sha256,'E_PIN','translation input raw SHA differs')
    mapping=parse(bounded(a.map)) if inbound and a.map else None
    graph=parse(src) if outbound else None
    if outbound:need(isinstance(graph,dict),'E_SCHEMA','expected Bind source object')
    inferred=None
    if mapping is not None:
        need(isinstance(mapping,dict) and mapping.get('schema') in MAP_PROFILE,'E_MAP','unknown projection map profile')
        inferred=MAP_PROFILE[mapping['schema']]
    elif outbound:
        inferred=(a.profile or 'python-collections') if lang=='python' else 'c-fixed32' if type(graph.get('schema')) is int and graph['schema']==2 else 'c-i64'
    profile=a.profile or inferred or ('python-collections' if lang=='python' else 'c-i64')
    need(PROFILE_LANG[profile]==lang,'E_PROFILE','language/profile conflict')
    need(inferred is None or inferred==profile,'E_PROFILE','explicit profile differs from source schema/projection map')
    # No guessing width from text tokens and no fallback on rejection.
    dirname,bridge_sha,adapter_name,adapter_sha,import_name,export_name=COMP[profile]
    d=R/'bind-selfhost-v2/experiments'/dirname;b=d/'bridge.py';helper=d/adapter_name
    need(b.is_file() and helper.is_file() and rawsha(b)==bridge_sha and rawsha(helper)==adapter_sha,'E_ENGINE','existing translator adapter differs from exact admitted component')
    base_c=d.parent/'c-bidir/bridge.py' if profile=='c-fixed32' else None
    base_c_sha=COMP['c-i64'][1] if base_c else None
    if base_c:need(base_c.is_file() and rawsha(base_c)==base_c_sha,'E_ENGINE','fixed32 translation requires exact original C identity helpers')
    core,core_sha=core_identity(a)
    # The already verified bridges have a common BIN hook used for actual
    # `check` calls. Select the same pinned common core as the rest of Bind;
    # don't use an old seed or a second language checker.
    if lang=='c':load_c_vendor(parse)
    spec=importlib.util.spec_from_file_location('_bind_public_language_'+profile.replace('-','_'),b)
    need(spec is not None and spec.loader is not None,'E_ENGINE','translation component import unavailable')
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod
    try:spec.loader.exec_module(mod)
    except ImportError as e:raise Error('E_ENGINE','required installed translation dependency unavailable: '+str(e))
    mod.BIN=core
    input_map_sha=sha(mapping) if mapping is not None else None;input_notes_sha=None
    need(a.expect_map_sha256 is None or (inbound and input_map_sha==a.expect_map_sha256),'E_MAP','projection map canonical SHA differs')
    if profile in ('python-value-collections','python-range','python-map') and mapping is not None:
        need(a.expect_map_sha256==input_map_sha,'E_MAP','explicit prior projection map SHA required for bounded Python profile')
    applying=a.apply_to is not None
    if applying:
        need(inbound and a.map and a.pin and a.expect_map_sha256 and not(a.notes or a.notes_out or a.runtime_out or a.entry),'E_INPUT','file CAS needs inbound translation, exact map/hash and source ProgramPin; no extra outputs or root changes')
        need(profile=='c-fixed32','E_UNSUPPORTED','file CAS currently admitted only for fixed32 C; other translations remain checked candidate/export operations')
        need(a.apply_to.resolve() not in {a.source.resolve(),a.map.resolve(),a.pin.resolve()},'E_INPUT','authority, text, map and pin paths must be separate')
    out=a.output.absolute() if a.output else None;files=[];reused=[]
    if out:need(not os.path.lexists(out) and out.parent.is_dir(),'E_OUTPUT','translation output exists or parent missing')
    try:
        if inbound:
            need(not(a.notes or a.runtime_out) and (applying or not a.pin),'E_INPUT','notes/runtime-out/pin apply to Bind export unless explicit file CAS')
            graph,notes=getattr(mod,import_name)(src.decode('utf-8'),mapping,a.entry)
            if not applying:
                note=(a.notes_out or Path(str(out)+'.notes.json')).absolute()
                files=[(out,canon(graph)+b'\n'),(note,canon(notes)+b'\n')]
            identity=file_pin(graph);projection=None
        else:
            need(not (a.notes_out or a.entry),'E_INPUT','notes-out/entry apply to import only; Bind source fixes its entry')
            identity=file_pin(graph)
            if a.pin:pin_validate(read_json(a.pin),identity)
            notes=parse(bounded(a.notes)) if a.notes else None
            if notes is not None:input_notes_sha=sha(notes)
            text,mapping=getattr(mod,export_name)(graph,notes)
            mp=(a.map or Path(str(out)+'.map.json')).absolute();rt=(a.runtime_out or out.parent/adapter_name).absolute()
            need(rt.name==adapter_name and rt.parent.resolve()==out.parent.resolve(),'E_OUTPUT','runtime adapter must use its real name adjacent to projection')
            files=[(out,text.encode('utf-8')),(mp,canon(mapping)+b'\n')];projection=sha(mapping)
            raw=helper.read_bytes();need(hashlib.sha256(raw).hexdigest()==adapter_sha,'E_PIN','translation runtime adapter changed')
            if os.path.lexists(rt):
                need(not rt.is_symlink() and rt.is_file() and rawsha(rt)==adapter_sha,'E_OUTPUT','existing checked adapter is not byte-identical')
                reused.append({'path':str(rt),'sha256':adapter_sha,'status':'byte_identical_existing_adapter_not_overwritten'})
            else:files.append((rt,raw))
    except mod.BridgeError as e:
        return {**e.data(),'translation':lang+'-to-bind' if inbound else 'bind-to-'+lang,'input_raw_sha256':src_sha,'published':False},1
    except subprocess.TimeoutExpired as e:
        return {'ok':False,'code':'E_TIMEOUT','error':'actual translation checker timed out','published':False},1
    except OSError as e:
        return {'ok':False,'code':'E_IO','error':str(e),'published':False},1
    except (AttributeError,KeyError,TypeError,ValueError,UnicodeError,RecursionError) as e:
        if isinstance(e,Error):raise
        return {'ok':False,'code':'E_SCHEMA','error':str(e),'published':False},1
    # A separate exact-source receipt from the *same* actual common core.
    # Reject before writing new artifacts if checked admission fails.
    with tempfile.TemporaryDirectory(prefix='language-check-',dir=H)as td:
        path=Path(td)/'source.json';path.write_bytes(canon(graph));receipt,rc=core_call([str(core),'check',str(path),'--expect-source-sha',identity['source_sha256']],core,core_sha)
    if rc or not receipt['ok']:
        return {'ok':False,'program':identity,'code':receipt.get('code','E_CHECK'),'error':receipt.get('message','actual common check rejected'),'core':receipt,'published':False},1
    need(receipt['source_sha256']==identity['source_sha256'],'E_PIN','common checker source identity differs')
    def verify_inputs():
        need(rawsha(b)==bridge_sha and rawsha(helper)==adapter_sha and rawsha(core)==core_sha and (not base_c or rawsha(base_c)==base_c_sha) and hashlib.sha256(bounded(a.source)).hexdigest()==src_sha,'E_PIN','translation input or verified component changed before publication')
        if input_map_sha is not None:need(sha(parse(bounded(a.map)))==input_map_sha,'E_PIN','import projection map changed before publication')
        if input_notes_sha is not None:need(sha(parse(bounded(a.notes)))==input_notes_sha,'E_PIN','export notes changed before publication')
    verify_inputs()
    if applying:
        try:
            previous,change,artifact=apply_file(a,graph,mapping,mod,export_name,identity,file_pin,pin_validate,read_json,parse,verify_inputs)
        except PublicationUncertain as e:return e.receipt,1
        except mod.BridgeError as e:
            return {**e.data(),'published':False,'authority_scope':'ordinary_file_cas_no_workspace'},1
        return {'ok':True,'program':identity,'previous_program':previous,'translation':'c-to-bind','profile':PROFILE_RECEIPT[profile],
                'profile_selection':profile,'translator_sha256':bridge_sha,'base_C_identity_helpers_sha256':base_c_sha,'runtime_adapter_sha256':adapter_sha,
                'input_raw_sha256':src_sha,'input_map_sha256':input_map_sha,'checked_core_sha256':core_sha,'core':receipt,
                'published':True,'artifacts':[artifact],'changed_definitions':change,'authority_scope':'ordinary_file_cas_no_workspace_no_independent_business_approval'},0
    if input_map_sha is not None:need(sha(parse(bounded(a.map)))==input_map_sha,'E_PIN','import projection map changed before publication')
    if input_notes_sha is not None:need(sha(parse(bounded(a.notes)))==input_notes_sha,'E_PIN','export notes changed before publication')
    need(len({p.resolve()for p,_ in files})==len(files),'E_OUTPUT','translation artifact paths must differ')
    need(all(len(data)<=MAX_INPUT*4 for _,data in files),'E_RESOURCE','translation output exceeds transport limit')
    need(all(not os.path.lexists(p) and p.parent.is_dir() for p,_ in files),'E_OUTPUT','translation output exists or parent missing')
    publish_files(files)
    artifacts=[{'path':str(p),'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}for p,data in files]
    need(all(rawsha(p)==hashlib.sha256(data).hexdigest() for p,data in files),'E_OUTPUT','published translation artifact differs')
    return {'ok':True,'program':identity,'translation':lang+'-to-bind'if inbound else 'bind-to-'+lang,
            'input_raw_sha256':src_sha,'input_map_sha256':input_map_sha,'input_notes_sha256':input_notes_sha,'checked_core_sha256':core_sha,'translator_sha256':bridge_sha,
            'runtime_adapter_sha256':adapter_sha,'projection_sha256':projection,'artifacts':artifacts,
            'reused_artifacts':reused,'core':receipt,'published':True,
            'authority_scope':'new_checked_source_file_candidate_not_workspace_commit' if inbound else 'derived_editable_text_projection_not_second_authority',
            'profile':PROFILE_RECEIPT[profile],'profile_selection':profile,
            **({'base_C_identity_helpers_sha256':base_c_sha} if base_c else {})},0
