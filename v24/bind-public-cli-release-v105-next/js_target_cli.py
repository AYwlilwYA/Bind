"""Public forward target CLI, immutable ordinary source, no authority mutation."""
import hashlib,os,tempfile
from pathlib import Path
import constraint_view
import library_lock

def register(subs,default_core):
    q=subs.add_parser('compile-target',help='ordinary Bind source to independent executable target; source remains authoritative')
    loc=q.add_mutually_exclusive_group(required=True)
    loc.add_argument('--source',type=Path)
    loc.add_argument('--package',type=Path,help='ordinary package resolved using exact local lock')
    q.add_argument('--package-entry')
    q.add_argument('--library-lock',type=Path)
    q.add_argument('--library-dir',type=Path)
    q.add_argument('--pin',type=Path,help='optional exact immutable source ProgramPin')
    q.add_argument('--core',type=Path,default=default_core)
    q.add_argument('--core-sha256')
    q.add_argument('--target',choices=('js','c','java','c-abi','c-abi-native','c-abi-native-product','c-abi-native-source'),required=True)
    q.add_argument('--standard',choices=('bind-0.1',),help='Java/C ABI target canonical source preflight; not business approval')
    q.add_argument('--java-package',help='explicit Java package')
    q.add_argument('--java-class',help='explicit Java public class')
    q.add_argument('--java-export',action='append',default=[],help='repeat alias=exact exported DefID')
    q.add_argument('--cabi-export',action='append',default=[],help='repeat bind_symbol=exact exported DefID')
    q.add_argument('--cabi-fuel',type=int,help='native C ABI per-call instruction fuel 1..10000000 (default10000000)')
    q.set_defaults(target_default_core=default_core)
    q.add_argument('--output','-o',type=Path,required=True)
    q.add_argument('--manifest',type=Path,help='new derived artifact and source identity map (default OUTPUT.manifest.json)')

def invoke(args,*,read_json,canon,file_pin,pin_validate,core_identity,publish_files,need):
    if args.target=='c-abi-native-source':
        need(not args.java_package and not args.java_class and not args.java_export,'E_INPUT','Java target options require explicit --target java')
        need(hashlib.sha256((Path(__file__).resolve().parent/'source_native_cabi_target_cli.py').read_bytes()).hexdigest()=='d3902538d33dd72c679cf892adf7bccedb170ff0ae30e464097824545432b74c','E_ENGINE','exact source-built verifier native target CLI differs')
        import source_native_cabi_target_cli
        return source_native_cabi_target_cli.invoke(args,read_json=read_json,canon=canon,file_pin=file_pin,pin_validate=pin_validate,core_identity=core_identity,publish_files=publish_files,need=need)
    if args.target=='c-abi-native-product':
        need(not args.java_package and not args.java_class and not args.java_export,'E_INPUT','Java target options require explicit --target java')
        need(hashlib.sha256((Path(__file__).resolve().parent/'product_cabi_target_cli.py').read_bytes()).hexdigest()=='672afb4ce8224dd12a98b3536cfa87b461ee856bea60ac4c285aaf4be76a5d65','E_ENGINE','exact direct fixed product C ABI target CLI differs')
        import product_cabi_target_cli
        return product_cabi_target_cli.invoke(args,read_json=read_json,canon=canon,file_pin=file_pin,pin_validate=pin_validate,core_identity=core_identity,publish_files=publish_files,need=need)
    if args.target=='c-abi-native':
        need(not args.java_package and not args.java_class and not args.java_export,'E_INPUT','Java target options require explicit --target java')
        need(hashlib.sha256((Path(__file__).resolve().parent/'native_cabi_target_cli.py').read_bytes()).hexdigest()=='a0b1ec98e838081c99b30183c782bc81cabbd2306e2feba9841accbb06413f50','E_ENGINE','exact direct native C ABI target CLI differs')
        import native_cabi_target_cli
        return native_cabi_target_cli.invoke(args,read_json=read_json,canon=canon,file_pin=file_pin,pin_validate=pin_validate,core_identity=core_identity,publish_files=publish_files,need=need)
    need(args.cabi_fuel is None,'E_INPUT','native C ABI fuel only applies to native C ABI targets')
    if args.target=='c-abi':
        need(not args.java_package and not args.java_class and not args.java_export,'E_INPUT','Java target options require explicit --target java')
        need(hashlib.sha256((Path(__file__).resolve().parent/'cabi_target_cli.py').read_bytes()).hexdigest()=='2f810dbfd9627292db52818d4ba7be28dd9608cec0e31480b6a232931b181828','E_ENGINE','exact C ABI target CLI differs')
        import cabi_target_cli
        return cabi_target_cli.invoke(args,read_json=read_json,canon=canon,file_pin=file_pin,pin_validate=pin_validate,core_identity=core_identity,publish_files=publish_files,need=need)
    need(not args.cabi_export,'E_INPUT','C ABI export options require explicit C ABI target')
    if args.target=='java':
        need(hashlib.sha256((Path(__file__).resolve().parent/'java_target_cli.py').read_bytes()).hexdigest()=='6eda53df158ec4a9e48423a5cd7cd01b1cc9c51c11c061149cce2fd0eae50082','E_ENGINE','exact Java target CLI differs')
        import java_target_cli
        return java_target_cli.invoke(args,read_json=read_json,canon=canon,file_pin=file_pin,pin_validate=pin_validate,core_identity=core_identity,publish_files=publish_files,need=need)
    need(not args.standard and not args.java_package and not args.java_class and not args.java_export,'E_INPUT','Java target options require explicit --target java')
    if args.target=='c':
        import c_target_cli
        return c_target_cli.invoke(args,read_json=read_json,canon=canon,file_pin=file_pin,pin_validate=pin_validate,core_identity=core_identity,publish_files=publish_files,need=need)
    component=Path(__file__).resolve().parent/'js_target_backend'
    pins={'compile_target.py':'cc7ccc16776511de0e3b996976869d53e1b37fff40cb01767bf9bd020d694ff4',
          'runtime.mjs':'824ab84f570d7891e0471caa22d4be0220a558f2417f0fa715878c686b60ac35'}
    def verify_components():
        need(all((component/n).is_file() and hashlib.sha256((component/n).read_bytes()).hexdigest()==h for n,h in pins.items()),
             'E_ENGINE','JavaScript target component differs from verified release')
    verify_components()
    from js_target_backend import compile_target as js
    # Existing common source/lock resolution and ProgramPin: no secondary
    # language object store or authority substitution.
    if args.package:
        need(args.package_entry and args.library_lock and args.library_dir,'E_INPUT','--package requires --package-entry, --library-lock, --library-dir')
        source,lib=library_lock.assemble(read_json(args.package),args.package_entry,read_json(args.library_lock),args.library_dir)
    else:
        need(not any((args.package_entry,args.library_lock,args.library_dir)),'E_INPUT','library options require --package')
        source=read_json(args.source);lib=None
    need(isinstance(source,dict),'E_SCHEMA','source not object')
    constraint_view.ensure_supported_locations(source)
    program=file_pin(source)
    if args.pin:pin_validate(read_json(args.pin),program)
    core,engine=core_identity(args)
    need(engine==js.CORE_SHA,'E_TARGET_UNSUPPORTED','JavaScript requires exact supported stable checked core')
    out=args.output.absolute()
    manifest=(args.manifest or Path(str(out)+'.manifest.json')).absolute()
    need(out.resolve()!=manifest.resolve(),'E_OUTPUT','artifact and manifest must differ')
    need(not os.path.lexists(out) and not os.path.lexists(manifest),'E_OUTPUT','refuse existing target artifact/manifest')
    need(out.parent.is_dir() and manifest.parent.is_dir(),'E_OUTPUT','output directory does not exist')
    with tempfile.TemporaryDirectory(prefix='bind-js-target-') as tmp:
        p=Path(tmp);snapshot=p/'source.json';snapshot.write_bytes(canon(source))
        generated=p/'program.mjs';receipt=p/'program.manifest.json'
        # Compile and independently check in private scratch before common
        # two-artifact no-overwrite publication.
        try:m=js.compile(snapshot,core,generated,receipt)
        except js.Refusal as exc:return {'ok':False,'code':'E_TARGET_UNSUPPORTED','error':str(exc),'program':program},1
        need(m['source_sha256']==program['source_sha256'],'E_PIN','target source differs from immutable ProgramPin')
        data=generated.read_bytes()
        need(hashlib.sha256(data).hexdigest()==m['artifact_sha256'],'E_PIN','target artifact digest differs')
        verify_components()
        need(hashlib.sha256(core.read_bytes()).hexdigest()==engine,'E_ENGINE','core changed during target build')
        m['program']=program
        m['compiler_components_sha256']=pins
        if lib:m['library_input']=lib
        mb=canon(m)+b'\n'
        publish_files([(out,data),(manifest,mb)])
        need(hashlib.sha256(out.read_bytes()).hexdigest()==m['artifact_sha256'] and hashlib.sha256(manifest.read_bytes()).hexdigest()==hashlib.sha256(mb).hexdigest(),
             'E_OUTPUT','published derived artifact or manifest identity differs')
    result={'ok':True,'status':'compiled','target':'js','artifact':str(out),'artifact_sha256':m['artifact_sha256'],
            'manifest':str(manifest),'manifest_sha256':hashlib.sha256(mb).hexdigest(),'program':program,
            'checked_ir_sha256':m['checked_ir_sha256'],'entry':m['entry_def_id'],'engine':{'sha256':engine},
            'execution':'javascript_direct_generated','publication':'derived_artifact_only'}
    if lib:result['library_input']=lib
    return result,0
