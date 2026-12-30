"""Explicit large ordinary bundle native build, never ordinary default or authority edits."""
from __future__ import annotations
import hashlib,json,os,platform,shutil,subprocess,sys,tempfile,struct
from pathlib import Path
PROFILE_DIR={'pure':'bind-v35-bounded-large-native','typed':'bind-v37-restored-large-typed-native','typed-project':'bind-v41-typed-project-native'}
COMPONENT_PINS={'pure': {'component/stable_encoder.py': 'b2d82d67968245721852043e5c2bfd893720bea8dc93e7151668051997699f49', 'component/stable_module_build.py': '42c68590048a4825495215fa41c6bd541935a6403b88e70f1a67699f57d4f332', 'component/build_large_driver.py': 'b81b2244a46139469c52297f7a20c554817a0212d2804b9a8da00423924e55fe', 'component/large_module_build.py': 'd72b59834693d4203c93f8a18306267fee3a98a5409151972dc461c8d65b944d', 'component/region_cache.py': 'd3b52c11066bd61cfcc1779a632e8c7dc9fc5288985e712ebc0589096d3c8599', 'component/module_build.py': '829138bf3502602dce1796b0ac3b041a2c7758d79a8054ddf07e07d4298bd5e5', 'component/shared_link.py': '02910d40ee5646b56a7f4620dafb1d2f3e938541cf5b640d1d7ae58761ee4d4c', 'driver-build-lock.json': 'db7a9674263bfc2aebf1e8a1ce3fe0b10067ca8076679c23784d32cfc25305c3'}, 'typed': {'component/stable_encoder.py': 'b2d82d67968245721852043e5c2bfd893720bea8dc93e7151668051997699f49', 'component/direct_host.py': '294087944828383e43177b5ac0eab8dfe3e00d1eba1bc16b2ad370cf94b12819', 'component/stable_module_build.py': '42c68590048a4825495215fa41c6bd541935a6403b88e70f1a67699f57d4f332', 'component/large_module_build.py': 'd72b59834693d4203c93f8a18306267fee3a98a5409151972dc461c8d65b944d', 'component/region_cache.py': 'd3b52c11066bd61cfcc1779a632e8c7dc9fc5288985e712ebc0589096d3c8599', 'component/module_build.py': '829138bf3502602dce1796b0ac3b041a2c7758d79a8054ddf07e07d4298bd5e5', 'component/shared_link.py': '02910d40ee5646b56a7f4620dafb1d2f3e938541cf5b640d1d7ae58761ee4d4c', 'component/typed_large_build.py': '2d4ab5da0c6493eff408f6aae88b85716b0efea2d7bcfede34545c19d897912f', 'runtime-build-expected.json': 'd0421efa8e67f0e1c7f7c3c9937b487275f7d5e707b3aee1fdd613c77ff1ff8d', 'base-v33-source-lock.json': '28ffa0524d9b5921b84fb3fc46ceeec6452634972746824255217df91fe953ca'}}
COMPONENT_PINS['typed-project']={'component/stable_encoder.py': 'b2d82d67968245721852043e5c2bfd893720bea8dc93e7151668051997699f49', 'component/direct_host.py': '294087944828383e43177b5ac0eab8dfe3e00d1eba1bc16b2ad370cf94b12819', 'component/stable_module_build.py': '42c68590048a4825495215fa41c6bd541935a6403b88e70f1a67699f57d4f332', 'component/large_module_build.py': 'd72b59834693d4203c93f8a18306267fee3a98a5409151972dc461c8d65b944d', 'component/typed_project256_build.py': '2da506d9b293d76f89a69877b6d0df517bf6211de4755da412c92fd45b7b02bb', 'component/region_cache.py': 'd3b52c11066bd61cfcc1779a632e8c7dc9fc5288985e712ebc0589096d3c8599', 'component/module_build.py': '829138bf3502602dce1796b0ac3b041a2c7758d79a8054ddf07e07d4298bd5e5', 'component/shared_link.py': '02910d40ee5646b56a7f4620dafb1d2f3e938541cf5b640d1d7ae58761ee4d4c', 'runtime-build-expected.json': '1cbd924923d7da10482c580349f81c575dbb9803f652365e23fd5e42c1f54555', 'base-runtime-lock.json': 'd0421efa8e67f0e1c7f7c3c9937b487275f7d5e707b3aee1fdd613c77ff1ff8d', 'build_driver.py': 'd82cc6f98b3c266de4dc403f48237fd11f5fd6fd49fe63a43122cec4d15e6fad', 'driver-build-receipt.json': '5b22e6d1addc7576f44a836194ab39868594b9d44b8859e55c26fec87c93ab83'}
PURE_KIT='bind-native-v19-gc-resource-next/kit/manifest.json'
PURE_KIT_SHA='5bfaaf00858db55d6e2f63889d101929f3ee0ef33ab9ea4158626afe6b53fefa'
TYPED_KIT='bind-native-v37-flow-fix-next/kit/manifest.json'
TYPED_KIT_SHA='006d9265e158eac10e25f53b08e40972f52958bc3a86bde40cdca0756d9e9856'
TYPED_CURRENT_KIT='bind-native-v88-primitive-scratch-next/manifest.json'
TYPED_CURRENT_KIT_SHA='2a1447139544aee16ab36afef1a720455165fd801ebcbc76dabf2cc3ea28fa61'
TYPED_CURRENT_BUILD='bind-native-v88-primitive-scratch-next/typed_large_build_v88.py'
TYPED_CURRENT_BUILD_SHA='4e9891b418cb7de9ea71f6b4f4f246807c0bf14a73b17a153029f60d2db20ab5'
TYPED_CURRENT_IMPL='typed-v88-primitive-scratch-v1'
TYPED_CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
TYPED_DRIVER='b67debba3501a47966dba276e6d847b4f695f05d253af4d30a90d0535e19c129'
PROJECT_DRIVER='26e20682c1481033ee17a63e0f9e9f8a6ceb324b384be089db647076a8b6920b'
PURE_DRIVER='51de93d67a4137bae0dc6e575acc42369320f16d229fe037b89b4b1484d0a644'
CPP_NAMES={'digest','digest_bridge','emit_v5','event_bridge','ffi','frontend','heap','java_provider','json','linker','load_v5','scheduler','selfhost_ir','stdlib_cpp_provider','value_ops','vm'}
MAX_SOURCE=8*1024*1024;MAX_ELF=32*1024*1024
CACHE_RUNNER_SHA='47564744690395ac24e0faf15df322610060b3bea8080ce103593e2f5212d370'
CURRENT_TYPED_CACHE_RUNNER='bind-v88-native-cache-current/persistent_typed_runner_v88.py'
CURRENT_TYPED_CACHE_RUNNER_SHA='8b16a0396cc7bf8407deb8cc1361e1c0f265e5d8c7cc3d3c4261545374603548'
CURRENT_TYPED_CACHE_SCHEMA='bind-local-authenticated-native-cache-v88-current-v1'
def digest(data):return hashlib.sha256(data).hexdigest()
def register(subs):
    p=subs.add_parser('compile-large',help='大型普通 Bind bundle，显式 pure、typed 或 typed-project Linux AMD64 原生构建（不修改普通 compile）')
    p.add_argument('--source',type=Path,required=True,help='现有只读普通 bundle JSON')
    p.add_argument('--profile',choices=('pure','typed','typed-project'),required=True,help='pure / typed 原128定义范围；typed-project 明确四bank256定义有界纯值型项目')
    p.add_argument('--output','-o',type=Path,required=True,help='新 ELF 文件；不覆盖')
    p.add_argument('--manifest',type=Path,help='新构建证据；默认 OUTPUT.manifest.json')
    cache=p.add_mutually_exclusive_group()
    cache.add_argument('--cache',action='store_true',help='显式本机认证机器码缓存；typed 使用当前 V88 精确实现及独立 V88 缓存命名空间，每次完整 check+link+image audit')
    cache.add_argument('--legacy-cache',action='store_true',help='仅 typed：显式历史 V37 原运行时/原缓存兼容；不迁移或读取当前缓存')
def invoke(args,root,*,read_json,canon,publish_files,need):
    root=root.resolve()
    legacy_cache=bool(getattr(args,'legacy_cache',False));use_cache=args.cache or legacy_cache
    need(not(legacy_cache and args.profile!='typed'),'E_TARGET_UNSUPPORTED','legacy cache is explicit typed-only compatibility')
    need(not(args.profile=='typed-project' and use_cache),'E_TARGET_UNSUPPORTED','typed-project currently requires fresh checked module link; persistent cache not admitted for this profile')
    current_typed=args.profile=='typed' and not legacy_cache
    driver_pin=PROJECT_DRIVER if args.profile=='typed-project'else TYPED_DRIVER
    need(platform.system()=='Linux' and platform.machine() in ('x86_64','amd64'),'E_TARGET_UNSUPPORTED','compile-large only supports exact Linux AMD64 toolchain')
    out=args.output.absolute();receipt=(args.manifest or Path(str(out)+'.manifest.json')).absolute()
    need(out.resolve()!=receipt.resolve() and all(p.parent.is_dir() and not os.path.lexists(p)for p in (out,receipt)),'E_OUTPUT','new distinct output ELF and receipt required; no overwrite')
    source=read_json(args.source);raw=canon(source)
    need(isinstance(source,dict) and source.get('schema')=='bind-bundle-v1','E_SCOPE','compile-large admits an ordinary exact bundle, not workspace, checked IR or foreign source')
    need(len(raw)<=MAX_SOURCE,'E_RESOURCE','ordinary bundle source exceeds 8MiB')
    source_sha=digest(raw)
    comp=root/PROFILE_DIR[args.profile]
    def pinned(rel,h,base=root):
        p=base/rel
        need(not Path(rel).is_absolute()and p.is_file()and p.resolve().is_relative_to(base.resolve())and p.resolve().is_relative_to(root)and digest(p.read_bytes())==h,'E_ENGINE','exact release build input differs: '+str(rel))
        return p
    def verify():
        need(comp.resolve().is_relative_to(root),'E_ENGINE','exact installed large component required')
        for rel,h in COMPONENT_PINS[args.profile].items():pinned(rel,h,comp)
        kpath,ksha=(PURE_KIT,PURE_KIT_SHA)if args.profile=='pure'else(TYPED_KIT,TYPED_KIT_SHA)
        k=read_json(pinned(kpath,ksha))
        for rel,h in k['files'].items():pinned(rel,h)
        if args.profile in ('typed','typed-project'):
            for rel,h in read_json(comp/'runtime-build-expected.json')['all_sources_sha256'].items():pinned('source/'+rel,h,comp)
            pinned('release-build/host_driver.o',driver_pin,comp)
        if current_typed:
            original=k
            k=read_json(pinned(TYPED_CURRENT_KIT,TYPED_CURRENT_KIT_SHA))
            pinned(TYPED_CURRENT_BUILD,TYPED_CURRENT_BUILD_SHA)
            # Verify the unchanged V84 prior implementation before the separately versioned current VM selection.
            previous=read_json(pinned('bind-native-v84-diagnostic-alloc-next/manifest.json','a5a998406bde2bbc393c25295e775a0d91e8e85d7e36098819d62e4eab23c41f'))
            for rel,h in previous['files'].items():pinned(rel,h)
            expected=dict(original);expected['files']=dict(original['files'])
            oldvm='bind-native-v33-typed-exits-runtime-kit/shared/vm.o';prevvm='bind-native-v84-diagnostic-alloc-next/vm.o';newvm='bind-native-v88-primitive-scratch-next/vm.o'
            expected['runtime_objects']=[prevvm if n==oldvm else n for n in original['runtime_objects']]
            for rel in ('vm.o','vm.cpp','PATCH-vm-diagnostic-literal.diff'):
                n='bind-native-v84-diagnostic-alloc-next/'+rel;expected['files'][n]=previous['files'][n]
            expected['runtime_specialization']=previous['runtime_specialization']
            need(previous==expected and previous['runtime_specialization']['original_kit_sha256']==TYPED_KIT_SHA and previous['runtime_specialization']['original_vm_object_sha256']==original['files'][oldvm] and previous['runtime_specialization']['new_vm_object_sha256']==previous['files'][prevvm],'E_ENGINE','previous typed runtime specialization differs')
            expected=dict(previous);expected['files']=dict(previous['files'])
            expected['runtime_objects']=[newvm if n==prevvm else n for n in previous['runtime_objects']]
            for rel in ('vm.o','vm.cpp','PATCH-v87-primitive-argument-scratch.diff'):
                n='bind-native-v88-primitive-scratch-next/'+rel;expected['files'][n]=k['files'][n]
            expected['runtime_specialization']=k['runtime_specialization']
            need(k==expected and k['runtime_specialization']['original_kit_sha256']==TYPED_KIT_SHA and k['runtime_specialization']['original_vm_object_sha256']==original['files'][oldvm] and k['runtime_specialization']['previous_kit_sha256']=='a5a998406bde2bbc393c25295e775a0d91e8e85d7e36098819d62e4eab23c41f' and k['runtime_specialization']['previous_vm_object_sha256']==previous['files'][prevvm] and k['runtime_specialization']['new_vm_object_sha256']==k['files'][newvm],'E_ENGINE','current typed runtime specialization differs')
            for rel,h in k['files'].items():pinned(rel,h)
        return k
    kit=verify()
    with tempfile.TemporaryDirectory(prefix='bind-compile-large-')as td:
        work=Path(td);src=work/'source.json';src.write_bytes(raw);result=work/'result'
        common=['--release-root',str(root),'--source',str(src),'--output',str(result)]
        if args.profile=='pure':
            script=comp/'component/large_module_build.py'
        else:
            script=pinned(TYPED_CURRENT_BUILD,TYPED_CURRENT_BUILD_SHA) if current_typed else comp/('component/typed_project256_build.py'if args.profile=='typed-project'else'component/typed_large_build.py')
            # Exact release-owned, independently rebuilt runtime bytes. Never
            # consume user-selected objects or a mutable persistent cache.
            stage=work/'exact-runtime';stage.mkdir()
            core=pinned(kit['core'],TYPED_CORE)
            shutil.copyfile(core,stage/'bind-core-typed-exits');(stage/'bind-core-typed-exits').chmod(0o755)
            shutil.copyfile(pinned('release-build/host_driver.o',driver_pin,comp),stage/'host_driver.o')
            seen=set()
            for rel in kit['runtime_objects']:
                n=Path(rel).stem
                if n in CPP_NAMES:
                    need(n not in seen,'E_ENGINE','duplicate ABI runtime TU');seen.add(n)
                    shutil.copyfile(pinned(rel,kit['files'][rel]),stage/(n+'.o'))
            need(seen==CPP_NAMES,'E_ENGINE','exact runtime TU coverage differs')
            common+=['--typed-delta',str(root),'--fresh-runtime-build',str(stage)]
        # Isolated process uses the exact installed source/component paths.
        # No external PYTHONPATH, site configuration, build flags or tools.
        launch=[str(script),*common]
        child_env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','TZ':'UTC','TMPDIR':str(work)}
        if use_cache:
            runner_pin=CURRENT_TYPED_CACHE_RUNNER_SHA if current_typed else CACHE_RUNNER_SHA
            runner=pinned(CURRENT_TYPED_CACHE_RUNNER,runner_pin) if current_typed else Path(__file__).resolve().parent/'persistent_large_runner.py'
            need(runner.is_file()and digest(runner.read_bytes())==runner_pin,'E_ENGINE','exact authenticated local cache adapter differs')
            child_env['HOME']=str(Path.home())
            launch=[str(runner),args.profile,*launch]
        python_flags=['-B','-E','-s']+(['-X','pycache_prefix='+str(work/'empty-pycache')] if use_cache else [])
        try:
            proc=subprocess.run([sys.executable,*python_flags,*launch],cwd=work,env=child_env,capture_output=True,timeout=240)
        except subprocess.TimeoutExpired:
            need(False,'E_RESOURCE','bounded compile-large timed out; no publication')
        try:
            reply=read_json(result/'build-00.json')
        except (OSError,ValueError):
            try:reply=json.loads(proc.stdout)
            except (ValueError,TypeError):reply={}
            need(False,reply.get('code','E_ENGINE'),'large exact build failed: '+str(reply.get('error',proc.stderr.decode(errors='replace')[-700:])))
        if proc.returncode or not reply.get('ok'):
            need(not (result/'build-00.elf').exists(),'E_PIN','failed source produced unexpected ELF')
            return {'ok':False,'code':reply.get('code','E_ENGINE'),'error':reply.get('error','actual large build rejected'),'profile':args.profile,'source_sha256':source_sha,'published':False},1
        actual=reply['build'];binary=(result/'build-00.elf').read_bytes()
        expect_profile={'pure':'bounded-pure-two-bank-v1','typed':'bounded-typed-v33-two-bank-v1','typed-project':'bounded-typed-project-four-bank-v1'}[args.profile]
        need(actual['source_sha256']==source_sha and actual['profile']==expect_profile and actual['no_interpreted_native_fallback'] is True and actual['old_public_guard_unchanged'] is True and actual['independent_check']['independent_transport_verified'] is True,'E_PIN','actual independently checked source/profile differs')
        need(actual['executable_sha256']==digest(binary) and len(binary)<=MAX_ELF and binary[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',binary,16)==(3,62),'E_PIN','exact AMD64 image output differs')
        if args.profile=='pure':need(actual['original_kit_sha256']==PURE_KIT_SHA and actual['new_driver_sha256']==PURE_DRIVER,'E_PIN','actual pure driver/kit differs')
        else:need(actual['exact_compat_v37_kit_sha256']==TYPED_KIT_SHA and actual['fresh_new_driver_sha256']==driver_pin,'E_PIN','actual typed driver/kit differs')
        if current_typed:
            need(actual['effective_native_runtime_kit_sha256']==TYPED_CURRENT_KIT_SHA and actual['native_runtime_implementation']==TYPED_CURRENT_IMPL and actual['fresh_v33_abi_compatible_runtime_sha256']['vm.o']==kit['runtime_specialization']['new_vm_object_sha256'],'E_PIN','actual current typed runtime identity differs')
        need(verify()==kit,'E_PIN','installed release input changed during build')
        meta={'schema':'bind-public-large-native-manifest-v1','profile':args.profile,'actual_profile':expect_profile,'target':'linux-x86_64','source_sha256':source_sha,'core_sha256':kit['core_sha256'],'checked_ir_sha256':actual['checked_ir_sha256'],'artifact_sha256':digest(binary),'artifact_bytes':len(binary),'actual_build':actual,'runtime_provenance':'exact release-owned independently rebuilt ABI objects, verified each invocation'if args.profile in ('typed','typed-project')else'exact release ABI kit plus newly compiled pinned driver','scope':'ordinary bundle only; no workspace, stored constraints, host, state or scheduler authority','functions':actual['function_count'],'instructions':actual['instructions'],'partitions':actual['partition_count']}
        if args.profile=='typed':
            meta['native_runtime_implementation']=TYPED_CURRENT_IMPL if current_typed else 'typed-v37-original-cache-compatible'
            meta['effective_native_runtime_kit_sha256']=TYPED_CURRENT_KIT_SHA if current_typed else TYPED_KIT_SHA
        if use_cache:
            cache=read_json(result/'authenticated-cache.json')
            need(cache['successful_build'] is True and cache['full_check_and_link_image_audit_required'] is True and cache['profile']==args.profile and digest(runner.read_bytes())==runner_pin,'E_PIN','authenticated cache receipt differs')
            if current_typed:
                need(cache['schema']==CURRENT_TYPED_CACHE_SCHEMA and cache['cache_namespace']=='bind-large-native-v88-current' and cache['runtime']=={'kit_sha256':TYPED_CURRENT_KIT_SHA,'vm_object_sha256':kit['runtime_specialization']['new_vm_object_sha256'],'builder_sha256':TYPED_CURRENT_BUILD_SHA,'implementation':TYPED_CURRENT_IMPL} and cache['invalid_present_record_refuses'] is True,'E_PIN','current cache/runtime identity differs')
            meta['authenticated_cache']=cache
        publish_files([(out,binary,0o755),(receipt,canon(meta)+b'\n')])
        return {'ok':True,'status':'compiled_large_executable','artifact':str(out),'manifest':str(receipt),'profile':args.profile,'functions':meta['functions'],'partitions':meta['partitions'],'instructions':meta['instructions'],'source_sha256':source_sha,'artifact_sha256':meta['artifact_sha256'],'checked_ir_sha256':meta['checked_ir_sha256'],'published':True,**({'authenticated_cache':meta['authenticated_cache']} if use_cache else {})},0
