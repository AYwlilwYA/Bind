"""One accepted standard workspace, one additional *derived execution root*.

No source/policy/Gate writes. This adapter makes no new language semantics
or approval decision, and never treats test results as business Gate.
"""
from pathlib import Path
import copy,hashlib,json,subprocess,sys,tempfile

def invoke(a,*,Workspace,exact_config,read_json,sha,canon,need,cli,expected,lib_sha):
    import standard_entry
    from library_lock import digest
    need(a.pin is not None and a.entry and a.standard in (None,standard_entry.STANDARD)
         and a.package is None and a.library_dir is None and a.library_lock is None
         and a.package_entry is None and a.core is None and a.core_sha256 is None,
         'E_INPUT','standard workspace tests require exact --workspace --pin --entry, no package/core override')
    # Current accepted engine explicitly uses its exact 15M budget; never
    # ignore another caller-supplied budget (package mode remains adjustable).
    need(a.budget in (None,15000000),'E_TARGET_UNSUPPORTED','current accepted standard test route uses exact existing 15000000 budget')
    config=exact_config(a.workspace)
    need(config.get('kind')=='flat'and config.get('edit_profile') in (standard_entry.INTERNAL,standard_entry.DIRECT,standard_entry.DIRECT_LARGE,standard_entry.LOCKED_DIRECT,standard_entry.LOCK_REVISION)
         and config.get('core_sha256')==standard_entry.CORE_SHA,'E_SCOPE','accepted exact Bind 0.1 workspace required; no migration')
    ws=Workspace(config);cli=Path(cli).resolve()
    implementation=config['edit_profile']
    if implementation in (standard_entry.DIRECT_LARGE,getattr(standard_entry,'LOCKED_DIRECT',None),standard_entry.LOCK_REVISION):
        import standard_direct_large as direct
    elif implementation==standard_entry.DIRECT:
        import direct_port_project as direct
    else:direct=None
    from unified_project_profile import views as compat_views

    raw=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    clih=raw(cli)
    def proc(cmd):
        try:r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=180)
        except subprocess.TimeoutExpired:need(False,'E_RESOURCE','test execution deadline');raise
        need(len(r.stdout)<=64*1024*1024,'E_RESOURCE','bounded test receipt size')
        try:x=json.loads(r.stdout)
        except ValueError:need(False,'E_ENGINE','actual test route returned no receipt');raise
        need(isinstance(x,dict),'E_ENGINE','invalid actual test receipt')
        return x,r.returncode
    try:
        pin=read_json(a.pin);snap=ws.read(pin,False);source=snap['source']
        eng=ws.impl.profile.engine;eng.verify_pins()
        need(source.get('schema')==standard_entry.SOURCE_SCHEMA and sha(source)==pin['source_sha256']
             and eng.core_sha==standard_entry.CORE_SHA,'E_PIN','exact accepted source/core differs')
        old=snap['gate']
        need(old['status']=='tested'and old['program_sha']==sha(source)and old['spec_sha']==ws.impl.policy.hash
             and old['pins']==eng.pins,'E_GATE','stored independent business Gate differs')
        # Same existing engine as actual standard native driver, reexecute the
        # original independent business case Gate separately, not this test.
        prepared=eng.prepare(source,pin['revision']);fresh=eng.verify(source,prepared)
        need(sha(fresh)==sha(old),'E_GATE','fresh original independent business Gate differs')
        ordinary_source=direct.wire_from_direct(source)[0]if direct is not None else source
        o,definitions=(direct.up.views(ordinary_source)if direct is not None else compat_views(ordinary_source))
        f=a.entry
        need(f in definitions and f not in ordinary_source['role_scope'] and o[f]['section']=='defs','E_TEST_CONTRACT','exact ordinary declared test DefID required')
        origin=o[f];owner=next((p for p in ordinary_source['packages']if p['id']==origin['package']and p['version']==origin['version']),None)
        need(owner is not None and origin['definition'] in owner.get('exports',[]),'E_TEST_CONTRACT','test entry must be explicitly exported')
        fn=definitions[f]
        need(fn.get('params')=={}and fn.get('type_params',[])==[] and fn.get('returns')==expected,
             'E_TEST_CONTRACT','test entry must declare exact ordinary Bind.Test suite result and no parameters')
        lib=next((p for p in ordinary_source['packages']if p['id']=='Bind.Test'and p['version']=='1'),None)
        need(lib is not None and digest(lib)==lib_sha,'E_TEST_CONTRACT','accepted source lacks exact ordinary Bind.Test@1 package')
        need(f not in {row['entry']for row in ws.impl.policy.doc['cases']},'E_TEST_CONTRACT','test root is not an independent business policy entry')
        original=eng.lower(source);transport_sha=sha(original)
        need(transport_sha==old['transport_source_sha256']==old['checked']['source_sha256'],'E_PIN','original canonical transport differs')
        selector={k:origin[k]for k in ('package','version')};selector['def']=origin['definition']
        selected=copy.deepcopy(original);selected['entry']=selector
        need(original['entry']!=selector and canon({**selected,'entry':original['entry']})==canon(original),
             'E_PIN','only a distinct derived root selection may differ')
        selected_sha=sha(selected)
        # Existing same accepted BundleEngine.call independently checks the
        # derived entry graph. No edits to original source or stored Gate.
        ck=eng.call(selected,pin['revision'],'check')
        tr=eng.call(selected,pin['revision'],'translate')
        ir=tr['ir'];ih=ck['checked_ir_sha256']
        need(ck['entry']==f and ck.get('returns')==expected and ck.get('ports')==[]and ck.get('type_params')==[]
             and sha(ir)==ih==tr['checked_ir_sha256'] and ir.get('schema')==5
             and ir.get('imports')==[]and ir.get('constraints')==[]and ir.get('atomic_regions')==[]
             and all(q['effect_mask']==0 and not q['requires_atomic']and not q['may_pause']for q in ir['functions']),
             'E_TEST_CONTRACT','actual checked independent ordinary pure suite root differs')
        vm=eng.call(selected,pin['revision'],'run',args={},require_ok=False)
        gate={'status':'tested','approval_source':'unchanged_independent_business_policy','approved_spec_sha256':ws.impl.policy.hash,
              'stored_gate_sha256':sha(old),'fresh_gate_sha256':sha(fresh),'finite_business_case_count':len(old['cases']),
              'test_result_is_business_approval':False,'gate_reexecuted':True}
        projection={'authority_source_sha256':sha(source),'original_transport_sha256':transport_sha,
                    'derived_test_transport_sha256':selected_sha,'test_root':selector,'test_def_id':f,
                    'original_root':original['entry'],'unchanged_package_bodies_sha256':sha(original['packages']),
                    'only_derived_root_selector_changed':True,'persisted_authority_changed':False}
        compile_receipt=None;core=vm
        if vm['ok']:
            need(vm['checked_ir_sha256']==ih and vm['returns']==expected and vm['entry']==f,'E_PIN','actual VM independent test root differs')
        # Execute the independently checked transport explicitly too; it is
        # read-only derived evidence for this same selected authority root.
        with tempfile.TemporaryDirectory(prefix='bind-standard-suite-ir-')as td:
            work=Path(td);wire=work/'checked.json';wire.write_bytes(canon(ir));argv=work/'args.json';argv.write_bytes(canon({}))
            iv,irc=proc([eng.core,'run-ir',wire,'--expect-ir-sha',ih,'--args-file',argv,'--revision',str(pin['revision']),'--budget','15000000'])
            need(raw(wire)==ih and iv.get('checked_ir_sha256')==ih and iv.get('checked_ir_raw_sha256')==ih
                 and iv.get('entry')==f and iv.get('revision')==pin['revision']and (irc==0)==iv.get('ok')
                 and iv.get('ok')==vm.get('ok')and (iv.get('value'),iv.get('code'),iv.get('steps'))==(vm.get('value'),vm.get('code'),vm.get('steps')),
                 'E_TEST_DIVERGENCE','independent checked test IR versus actual source execution differs')
        if a.native:
            with tempfile.TemporaryDirectory(prefix='bind-standard-suite-')as td:
                work=Path(td);src=work/'derived-test-transport.json';src.write_bytes(canon(selected));exe=work/'suite.elf'
                build,rc=proc([sys.executable,cli,'compile','--source',src,'--core',str(eng.core),'--core-sha256',eng.core_sha,
                               '--target','x86_64','--emit','shared-native-executable','--output',exe])
                need(not rc and build.get('ok') and build.get('checked_ir_sha256')==ih,'E_ENGINE','actual native test-root compile refused: '+str(build.get('error',build.get('code','unknown'))))
                mf=Path(build['manifest']);need(raw(src)==selected_sha and exe.is_file()and mf.is_file()and raw(exe)==build['executable_sha256']and raw(mf)==build['manifest_sha256'],'E_PIN','exact compiled derived test artifact differs')
                native,nrc=proc([exe,'--args','{}','--budget','15000000','--revision',str(pin['revision'])])
                need(native.get('ok')==vm.get('ok') and (nrc==0)==native.get('ok')
                     and native.get('checked_ir_sha256')==ih and native.get('entry')==f and native.get('revision')==pin['revision']
                     and native.get('independent_transport_verified')is True and native.get('mode')=='native_direct_shared_activation',
                     'E_PIN','actual native test execution differs from selected checked root')
                need((native.get('value'),native.get('code'),native.get('steps'))==(vm.get('value'),vm.get('code'),vm.get('steps')),
                     'E_TEST_DIVERGENCE','actual native versus interpreted test differs')
                if native['ok']:need(native.get('native_regions',0)>0 and native.get('returns')==expected,'E_ENGINE','test did not execute native regions')
                need(raw(exe)==build['executable_sha256'] and raw(mf)==build['manifest_sha256'],'E_PIN','native test artifact changed during execution')
                core=native;compile_receipt=build
        # Read same exact current pin after the run. A concurrent commit must
        # not be represented as a test of the new revision.
        latest=ws.read(pin,False);eng.verify_pins()
        need(sha(latest)==sha(snap) and raw(cli)==clih,'E_STALE','accepted authority changed during independent test')
        result={'ok':False,'program':pin,'standard':standard_entry.standard_meta(implementation),'test_root':f,
                'source_projection':projection,'independent_business_gate':gate,'check':ck,'core':core,'independent_ir_comparison':iv,
                'execution':'native'if a.native else'interpreted'}
        if a.native:result.update(compile=compile_receipt,interpreted_comparison=vm)
        if not core['ok']:result['code']=core.get('code','E_EXECUTE');return result,1
        tag=core['value']['case'];need(tag in ('Passed','Failed','Invalid'),'E_TEST_CONTRACT','invalid actual ordinary suite result')
        result['test']=core['value'];result['ok']=tag=='Passed'
        if tag!='Passed':result['code']='E_TEST_FAILED'if tag=='Failed'else'E_TEST_INVALID'
        return result,0 if tag=='Passed'else 1
    finally:ws.close()
