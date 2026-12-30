"""Public C forward target. The existing verified backend emits exact bytes.
Ordinary source remains authoritative; target code plus pinned local helper
and portable identity manifest are only derived artifacts.
"""
import hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path

CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
BACKEND_SHA='e63bd67649e4c7da70dd75081fbcde07680aa735acf84529c4126afdabc3eae7'
HEADER_SHA='2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc'

def sha(b):return hashlib.sha256(b).hexdigest()

def invoke(args,*,read_json,canon,file_pin,pin_validate,core_identity,publish_files,need):
    root=Path(__file__).resolve().parent.parent
    backend=root/'bind-c-execution-target/compile_c.py'
    header=root/'bind-c-width-bidir-next/bind_checked_width.h'
    def verify_components():
        need(backend.is_file() and sha(backend.read_bytes())==BACKEND_SHA and
             header.is_file() and sha(header.read_bytes())==HEADER_SHA,
             'E_ENGINE','C target backend/helper differs from verified release')
    verify_components()
    # No bundle projection is performed: current C backend only admits the
    # whole ordinary closed schema1 graph. Refuse rather than lose authority.
    need(not args.package and not any((args.package_entry,args.library_lock,args.library_dir)),
         'E_TARGET_UNSUPPORTED','C execution target supports ordinary closed schema1; package/bundle not yet admitted')
    source=read_json(args.source)
    need(isinstance(source,dict),'E_SCHEMA','source not object')
    program=file_pin(source)
    if args.pin:pin_validate(read_json(args.pin),program)
    core,engine=core_identity(args)
    need(engine==CORE_SHA,'E_TARGET_UNSUPPORTED','C requires exact supported stable checked core')
    out=args.output.absolute()
    helper=out.parent/'bind_checked_width.h'
    manifest=(args.manifest or Path(str(out)+'.manifest.json')).absolute()
    need(manifest.parent.resolve()==out.parent.resolve(),'E_OUTPUT','C portable manifest must be beside its source/helper')
    outputs=(out,helper,manifest)
    need(len({p.resolve() for p in outputs})==3,'E_OUTPUT','C artifact, helper, manifest must be distinct')
    need(all(p.parent.is_dir() and not os.path.lexists(p) for p in outputs),
         'E_OUTPUT','C requires new artifact, helper, and manifest paths; use a fresh directory')
    with tempfile.TemporaryDirectory(prefix='bind-public-c-target-') as tmp:
        p=Path(tmp);snapshot=p/'source.json';snapshot.write_bytes(canon(source))
        derived=p/'c'
        cmd=[sys.executable,str(backend),'--source',str(snapshot),'--expect-source-sha',program['source_sha256'],'--output',str(derived)]
        try:r=subprocess.run(cmd,capture_output=True,timeout=120)
        except subprocess.TimeoutExpired:return {'ok':False,'code':'E_TIMEOUT','error':'C target generation timed out','program':program},1
        try:m=json.loads(r.stdout)
        except (ValueError,UnicodeError):return {'ok':False,'code':'E_ENGINE','error':'C target backend returned invalid receipt','program':program},1
        need(isinstance(m,dict) and type(m.get('ok')) is bool,'E_ENGINE','C target backend receipt missing status')
        if r.returncode or not m['ok']:
            # Backend semantics remain exact, but unsupported target profile
            # uses the common public error category.
            code=m.get('code','E_ENGINE')
            return {'ok':False,'code':'E_TARGET_UNSUPPORTED' if code=='E_UNSUPPORTED' else code,
                    'error':m.get('error','C target backend rejected'),'program':program},1
        members={'program.c','bind_checked_width.h','map.json','check.json'}
        need(set(m.get('outputs',{}))==members and {x.name for x in derived.iterdir()}==members,
             'E_PIN','C derived artifact set differs')
        data={}
        for n in sorted(members):
            f=derived/n;need(f.is_file() and not f.is_symlink(),'E_PIN','expected regular generated member')
            data[n]=f.read_bytes();need(sha(data[n])==m['outputs'][n],'E_PIN','C backend member digest differs: '+n)
        check=read_json(derived/'check.json');mapping=read_json(derived/'map.json')
        need(m['source_sha256']==check['source_sha256']==mapping['source_sha256']==program['source_sha256']
             and m['core_sha256']==engine and m['checked_ir_sha256']==check['checked_ir_sha256']
             and m['independent_transport_verified'] is True and check['independent_transport_verified'] is True
             and check.get('ok') is True and check.get('checked_ir_serializable') is True and check.get('effect_mask')==0
             and not check.get('may_pause') and not check.get('requires_atomic') and mapping['entry']==source['entry'],
             'E_PIN','C generated manifest and actual checked source differ')
        need(sha(data['bind_checked_width.h'])==HEADER_SHA,'E_PIN','C generated helper differs')
        verify_components()
        need(sha(core.read_bytes())==engine,'E_ENGINE','core changed during C target build')
        # Relative basenames and exact hashes suffice to move this output set.
        receipt={'schema':'bind-c-target-public-manifest-v1','target':'c','program':program,
                'source_sha256':program['source_sha256'],'checked_ir_sha256':m['checked_ir_sha256'],
                'entry_def_id':mapping['entry'],'argument_order':mapping['argument_order'],
                'artifact_sha256':sha(data['program.c']),'artifact_basename':out.name,
                'helper_basename':helper.name,'helper_sha256':HEADER_SHA,
                'compiler_components_sha256':{'bind-c-execution-target/compile_c.py':BACKEND_SHA,
                                              'bind-c-width-bidir-next/bind_checked_width.h':HEADER_SHA},
                'core_sha256':engine,'backend_member_sha256':m['outputs'],
                'source_map':mapping,'actual_check':check,'abi':'GNU C11 LP64 (__int128 supported)',
                'authority_scope':'derived executable C source only, not second authority',
                'resource_scope':'supported finite terminating computation with sufficient resources; VM instruction budget, stack and timing not reproduced',
                'execution':'external C compilation and execution not performed by compile-target'}
        mb=canon(receipt)+b'\n'
        publish_files([(out,data['program.c']),(helper,data['bind_checked_width.h']),(manifest,mb)])
        need(all(sha(x.read_bytes())==h for x,h in [(out,receipt['artifact_sha256']),(helper,HEADER_SHA),(manifest,sha(mb))]),
             'E_OUTPUT','published C derived artifact identity differs')
    return {'ok':True,'status':'compiled','target':'c','artifact':str(out),'artifact_sha256':receipt['artifact_sha256'],
            'helper':str(helper),'helper_sha256':HEADER_SHA,'manifest':str(manifest),'manifest_sha256':sha(mb),
            'program':program,'checked_ir_sha256':m['checked_ir_sha256'],'entry':mapping['entry'],
            'engine':{'sha256':engine},'execution':'c_direct_generated_source','publication':'derived_artifact_only'},0
