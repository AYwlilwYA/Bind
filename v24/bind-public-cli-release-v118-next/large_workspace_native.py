"""Compile an exact accepted pure typed bundle using existing large cache.
Caches machine objects, never approval, source, checked IR or a Gate result.
Every build, including warm hits, revalidates the original approved cases
on actual VM and native executable and runs independent whole IR/link audit.
"""
from __future__ import annotations
import json,os,hashlib,subprocess,tempfile,shutil,stat,time
from pathlib import Path
from experiments.object_view import Error,need,canon,sha
from workspace_native import proc_json,raw
PROFILE='typed-bundle-edit-v1'
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
def register(subs):
    p=subs.add_parser('compile-large-workspace',help='exact accepted ordinary typed bundle, native all old policy cases, optional existing cache')
    p.add_argument('--workspace',type=Path,required=True);p.add_argument('--pin',type=Path,required=True);p.add_argument('--historical',action='store_true')
    p.add_argument('--output','-o',type=Path,required=True);p.add_argument('--manifest',type=Path)
    p.add_argument('--cache',action='store_true',help='existing authenticated machine object cache; never caches Gate results')
def prepare_fresh_transport_once(eng,source,revision):
    """Retain only this invocation's actual independently checked translation.
    The exact frozen engine still performs its normal whole check/translate.
    This observer neither supplies a receipt nor replaces the Gate, and is
    removed before the normal fresh policy verification.
    """
    marker=object();prior=eng.__dict__.get('call',marker);actual=eng.call;captured=[]
    def observe(src,rev,command,*a,**kw):
        if command!='translate':return actual(src,rev,command,*a,**kw)
        need(not captured and rev==revision and not a and not kw,'E_PIN','exact one fresh prepare translation')
        raw_source=canon(src);tr=actual(src,rev,command,*a,**kw)
        need(canon(src)==raw_source and isinstance(tr,dict)and tr.get('ok')is True and tr.get('independent_transport_verified')is True and tr.get('checked_ir_serializable')is True and tr.get('revision')==revision and tr.get('source_sha256')==hashlib.sha256(raw_source).hexdigest(),'E_PIN','actual fresh prepare translation source or receipt differs')
        captured.append((raw_source,tr));return tr
    eng.call=observe
    try:p=eng.prepare(source,revision)
    finally:
        if prior is marker:del eng.call
        else:eng.call=prior
    need(len(captured)==1,'E_PIN','actual fresh prepare translation not observed')
    raw_source,tr=captured[0];transport=json.loads(raw_source)
    need(canon(transport)==raw_source and sha(transport)==p.get('transport_source_sha256')==p['check']['source_sha256']and sha(tr)==p['projection']['actual_translate_receipt_sha256']and sha(tr['ir'])==tr['checked_ir_sha256']==p['check']['checked_ir_sha256']and tr['resolved_graph_sha256']==p['check']['resolved_graph_sha256'],'E_PIN','fresh prepare transport/translation differs from actual checker evidence')
    return p,transport,tr
def invoke(args,Workspace,exact_config,read_json,cli,publish_files):
    config=exact_config(args.workspace);need(config.get('kind')=='flat'and config.get('edit_profile')in (PROFILE,'typed-bundle-node-edit-v1','typed-bundle-port-edit-v1','typed-bundle-record-edit-v1','typed-bundle-record-lifecycle-v1','nominal-role-bundle-v1','composed-role-bundle-v1','shared-role-lifecycle-v1','role-workbench-v1','standard-0.1-workbench','standard-0.1-workbench-direct','standard-0.1-workbench-direct-large','standard-0.1-workbench-direct-role-control','standard-0.1-workbench-direct-statement','standard-0.1-workbench-direct-definition','standard-0.1-workbench-direct-definition-migration','standard-0.1-workbench-direct-clipboard','standard-0.1-workbench-direct-control-clipboard','standard-0.1-workbench-direct-signature-lifecycle','standard-0.1-workbench-direct-graph-move','standard-0.1-workbench-direct-project-clipboard','standard-0.1-workbench-direct-callable','standard-0.1-workbench-direct-large-locked'),'E_SCOPE','explicit pure typed bundle workspace required; declared guards not admitted by large native driver')
    out=args.output.absolute();manifest=(args.manifest or Path(str(out)+'.manifest.json')).absolute()
    need(out.resolve()!=manifest.resolve()and not os.path.lexists(out)and not os.path.lexists(manifest)and out.parent.is_dir()and manifest.parent.is_dir(),'E_OUTPUT','new ELF and manifest with existing distinct parent directories required')
    ws=Workspace(config);cli=Path(cli).resolve();clih=raw(cli)
    try:
        from typed_bundle_profile import BundleProfile
        if config['edit_profile']=='standard-0.1-workbench-direct-callable':
            from standard_direct_callable import DirectProfile
            need(type(ws.impl.profile)is DirectProfile,'E_ENGINE','same exact declared callable standard Project required')
        elif config['edit_profile']=='standard-0.1-workbench-direct-large-locked':
            if config.get('definition_clone_editor_sha256')=='96d61e15ab4ffe75acc8453c3ebfe7280895e20d4ac6f90906980e187677cd29':from standard_locked_definition_move_project import Profile as LockedDirectProfile
            elif config.get('definition_clone_editor_sha256') is not None:from standard_locked_definition_clone_project import Profile as LockedDirectProfile
            else:from standard_locked_project import LockedDirectProfile
            need(type(ws.impl.profile)is LockedDirectProfile,'E_ENGINE','same exact locked standard Project authoring version required')
        elif config['edit_profile']=='standard-0.1-workbench-direct-clipboard':
            from standard_clipboard_project import Profile
            need(type(ws.impl.profile)is Profile,'E_ENGINE','same exact graph clipboard standard Project required')
        elif config['edit_profile']=='standard-0.1-workbench-direct-control-clipboard':
            from standard_control_clipboard_project import Profile
            need(type(ws.impl.profile)is Profile,'E_ENGINE','same exact graph clipboard standard Project required')
        elif config['edit_profile']=='standard-0.1-workbench-direct-signature-lifecycle':
            from standard_signature_lifecycle import Profile
            need(type(ws.impl.profile)is Profile,'E_ENGINE','same exact graph clipboard standard Project required')
        elif config['edit_profile']=='standard-0.1-workbench-direct-graph-move':
            from standard_graph_move import Profile
            need(type(ws.impl.profile)is Profile,'E_ENGINE','same exact graph clipboard standard Project required')
        elif config['edit_profile']=='standard-0.1-workbench-direct-project-clipboard':
            from standard_project_clipboard import Profile
            need(type(ws.impl.profile)is Profile,'E_ENGINE','same exact graph clipboard standard Project required')
        elif config['edit_profile']=='standard-0.1-workbench-direct-definition-migration':
            if config.get('definition_clone_editor_sha256') is not None:from standard_definition_clone_project import Profile
            else:from standard_existing_definition_project import Profile
            need(type(ws.impl.profile)is Profile,'E_ENGINE','same exact original definition migration authoring version required')
        elif config['edit_profile']=='standard-0.1-workbench-direct-definition':
            from standard_definition_project import Profile
            need(type(ws.impl.profile)is Profile,'E_ENGINE','same exact definition lifecycle standard Project required')
        elif config['edit_profile']=='standard-0.1-workbench-direct-statement':
            from standard_statement_project import Profile
            need(type(ws.impl.profile)is Profile,'E_ENGINE','same exact stable statement standard Project required')
        elif config['edit_profile']=='standard-0.1-workbench-direct-role-control':
            from role_control_profile import RoleControlProfile
            need(type(ws.impl.profile)is RoleControlProfile and not args.cache,'E_ENGINE','exact role-control authority; first scoped native has no cache')
        elif config['edit_profile']=='standard-0.1-workbench-direct-large':
            from standard_direct_large import DirectProfile
            if config.get('typed_literal_editor_sha256') is not None:
                from standard_typed_literal_project import exact_current
                need(exact_current(ws.impl.profile,config),'E_ENGINE','same exact typed literal authoring project')
            elif config.get('typed_signature_editor_sha256') is not None:
                from standard_typed_signature_project import exact_current
                need(exact_current(ws.impl.profile,config),'E_ENGINE','same exact typed signature authoring project')
            else:need(type(ws.impl.profile)is DirectProfile,'E_ENGINE','same exact bounded direct PortID standard project required')
        elif config['edit_profile']=='standard-0.1-workbench-direct':
            from direct_port_project import DirectProfile
            need(type(ws.impl.profile)is DirectProfile,'E_ENGINE','same original direct PortID standard Project required')
        elif config['edit_profile']=='standard-0.1-workbench':
            from unified_project_profile import StandardProfile
            need(type(ws.impl.profile)is StandardProfile,'E_ENGINE','same original Bind 0.1 candidate Project required')
        elif config['edit_profile']=='role-workbench-v1':
            from role_workbench_profile import WorkbenchProfile
            need(type(ws.impl.profile)is WorkbenchProfile,'E_ENGINE','same original role workbench Project profile required')
        elif config['edit_profile']=='shared-role-lifecycle-v1':
            from shared_role_lifecycle import SharedRoleProfile
            need(type(ws.impl.profile)is SharedRoleProfile,'E_ENGINE','same original shared role lifecycle Project profile required')
        elif config['edit_profile']=='composed-role-bundle-v1':
            from composed_role_profile import ComposedRoleProfile
            need(type(ws.impl.profile)is ComposedRoleProfile,'E_ENGINE','same original composed role Project profile required')
        elif config['edit_profile']=='nominal-role-bundle-v1':
            from nominal_role_profile import RoleProfile
            need(type(ws.impl.profile)is RoleProfile,'E_ENGINE','same original role Project profile required')
        elif config['edit_profile']=='typed-bundle-record-lifecycle-v1':
            from typed_bundle_record_lifecycle import BundleRecordLifecycle
            need(type(ws.impl.profile)is BundleRecordLifecycle,'E_ENGINE','same original typed bundle record lifecycle Project profile required')
        elif config['edit_profile']=='typed-bundle-record-edit-v1':
            from typed_bundle_record_profile import BundleRecordProfile
            need(type(ws.impl.profile)is BundleRecordProfile,'E_ENGINE','same original typed bundle record Project profile required')
        elif config['edit_profile']=='typed-bundle-port-edit-v1':
            from typed_bundle_port_profile import BundlePortProfile
            need(type(ws.impl.profile)is BundlePortProfile,'E_ENGINE','same original typed bundle port Project profile required')
        elif config['edit_profile']=='typed-bundle-node-edit-v1':
            from typed_bundle_node_profile import BundleNodeProfile
            need(type(ws.impl.profile)is BundleNodeProfile,'E_ENGINE','same original typed bundle node Project profile required')
        else:need(type(ws.impl.profile)is BundleProfile,'E_ENGINE','same original typed bundle Project profile required')
        pin=read_json(args.pin);snap=ws.read(pin,args.historical);source=snap['source'];eng=ws.impl.profile.engine;eng.verify_pins()
        need(eng.core_sha==CORE and sha(source)==pin['source_sha256'],'E_PIN','exact accepted bundle/core differs')
        oldgate=snap['gate'];need(oldgate['status']=='tested'and oldgate['spec_sha']==ws.impl.policy.hash and oldgate['program_sha']==sha(source)and oldgate['pins']==eng.pins,'E_GATE','accepted bundle Gate differs')
        # Always fresh exact full source check+translate and old business VM
        # executions, before calling any machine cache.
        reuse_transport=config['edit_profile']=='standard-0.1-workbench-direct-large'
        prep_time=time.perf_counter()
        if reuse_transport:
            from standard_direct_large import Engine as DirectLargeEngine
            need(type(eng)is DirectLargeEngine,'E_ENGINE','exact direct-large engine for same-invocation fresh receipt retention')
            p,fresh_transport,fresh_translation=prepare_fresh_transport_once(eng,source,pin['revision'])
        else:p=eng.prepare(source,pin['revision'])
        source_prepare_seconds=time.perf_counter()-prep_time;gate_time=time.perf_counter()
        gate=eng.verify(source,p);need(sha(gate)==sha(oldgate),'E_GATE','fresh original bundle Gate differs from exact stored evidence')
        fresh_gate_seconds=time.perf_counter()-gate_time;transport_time=time.perf_counter()
        transport=fresh_transport if reuse_transport else eng.lower(source)if config['edit_profile']in ('nominal-role-bundle-v1','composed-role-bundle-v1','shared-role-lifecycle-v1','role-workbench-v1','standard-0.1-workbench','standard-0.1-workbench-direct','standard-0.1-workbench-direct-large','standard-0.1-workbench-direct-role-control','standard-0.1-workbench-direct-statement','standard-0.1-workbench-direct-definition','standard-0.1-workbench-direct-definition-migration','standard-0.1-workbench-direct-clipboard','standard-0.1-workbench-direct-control-clipboard','standard-0.1-workbench-direct-signature-lifecycle','standard-0.1-workbench-direct-graph-move','standard-0.1-workbench-direct-project-clipboard','standard-0.1-workbench-direct-callable','standard-0.1-workbench-direct-large-locked')else source;transport_sha=sha(transport)
        need(gate['checked']['source_sha256']==transport_sha,'E_PIN','actual checked transport differs')
        ir=gate['checked']['checked_ir_sha256'];resolved=gate['checked']['resolved_graph_sha256']
        with tempfile.TemporaryDirectory(prefix='bind-large-workspace-')as d:
            w=Path(d);src=w/'bundle.json';src.write_bytes(canon(transport));elf=w/'native.elf';mf=w/'native.manifest.json'
            schema=5;tr=None
            if config['edit_profile']in ('standard-0.1-workbench-direct-large','standard-0.1-workbench-direct-role-control','standard-0.1-workbench-direct-statement','standard-0.1-workbench-direct-definition','standard-0.1-workbench-direct-definition-migration','standard-0.1-workbench-direct-clipboard','standard-0.1-workbench-direct-control-clipboard','standard-0.1-workbench-direct-signature-lifecycle','standard-0.1-workbench-direct-graph-move','standard-0.1-workbench-direct-project-clipboard','standard-0.1-workbench-direct-callable','standard-0.1-workbench-direct-large-locked'):
                tr=fresh_translation if reuse_transport else eng.call(transport,pin['revision'],'translate');need(sha(tr['ir'])==ir==tr['checked_ir_sha256'] and tr['resolved_graph_sha256']==resolved,'E_PIN','actual exact standard native wire schema')
                schema=tr['ir']['schema']
            if reuse_transport:
                need(sha(tr)==gate['projection']['actual_translate_receipt_sha256']and sha(transport)==gate['checked']['source_sha256']==gate['projection']['transport_source_sha256']and tr['source_sha256']==transport_sha and tr['revision']==pin['revision'],'E_PIN','same-invocation fresh transport does not match entire actual Gate')
            transport_seconds=time.perf_counter()-transport_time
            if schema in (1,4):
                from standard_native_legacy import build
                elf,m,cases=build(args,ws,pin,gate,transport,tr,cli,w,read_json);eh=raw(elf);cache=None;old={r['id']:r for r in gate['cases']}
            else:
                # Select only an existing pinned machine backend using the
                # actual whole schema5 translation already bound to the fresh
                # original Gate, never an asserted source/definition count.
                native_profile='typed';expected_native_profile='bounded-typed-v33-two-bank-v1'
                if tr is not None:
                    actual_ir=tr['ir']
                    need(actual_ir.get('schema')==5 and isinstance(actual_ir.get('functions'),list)
                         and sha(actual_ir)==ir==tr['checked_ir_sha256'],'E_PIN','exact actual checked function table for native capacity')
                    actual_count=len(actual_ir['functions'])
                    if actual_count>128:
                        need(actual_count<=256,'E_RESOURCE','existing checked four-bank native definition bound')
                        need(not args.cache,'E_TARGET_UNSUPPORTED','existing four-bank typed-project requires fresh checked link without persistent cache')
                        native_profile='typed-project';expected_native_profile='bounded-typed-project-four-bank-v1'
                cmd=[cli,'compile-large','--source',src,'--profile',native_profile,'--output',elf,'--manifest',mf]
                if args.cache:cmd+=['--cache']
                x=proc_json(cmd,timeout=300)
                need(raw(cli)==clih and raw(src)==transport_sha and elf.is_file()and mf.is_file(),'E_PIN','exact bundle transport/compiler changed')
                m=read_json(mf);eh=raw(elf);b=m['actual_build'];ic=b['independent_check']
                need(m['schema']=='bind-public-large-native-manifest-v1'and m['profile']==native_profile and m['actual_profile']==expected_native_profile and m['source_sha256']==transport_sha and m['checked_ir_sha256']==ir and m['artifact_sha256']==eh==x['artifact_sha256']and m['core_sha256']==CORE and b['no_interpreted_native_fallback'] is True and b['old_public_guard_unchanged'] is True and ic['independent_transport_verified'] is True and ic['checked_ir_sha256']==ir and ic['checked_ir_raw_sha256']==ir and isinstance(b.get('linked_image_audit'),dict)and b['actual_link_input_trace'],'E_PIN','actual cache/native full independent source/IR/link audit differs')
                if native_profile=='typed-project':
                    need(tr is not None and m.get('functions')==b.get('function_count')==len(tr['ir']['functions'])
                         and m.get('instructions')==b.get('instructions')==sum(len(f['code'])for f in tr['ir']['functions'])
                         and b.get('profile')==expected_native_profile
                         and b.get('fresh_new_driver_sha256')=='26e20682c1481033ee17a63e0f9e9f8a6ceb324b384be089db647076a8b6920b',
                         'E_PIN','exact existing four-bank whole checked image/driver')
                cache=m.get('authenticated_cache')
                if args.cache:need(isinstance(cache,dict)and cache['successful_build'] is True and cache['full_check_and_link_image_audit_required'] is True and cache['profile']=='typed','E_PIN','existing authenticated cache full-check receipt missing')
                else:need(cache is None,'E_PIN','unexpected persistent cache use')
                old={r['id']:r for r in gate['cases']};cases=[]
                for j,c in enumerate(ws.impl.policy.doc['cases']):
                    a=w/f'args-{j}.json';a.write_bytes(canon(c['args']))
                    n=proc_json([elf,'--entry',c['entry'],'--args-file',a,'--budget','15000000','--revision',pin['revision']],timeout=60)
                    need(raw(elf)==eh and raw(a)==sha(c['args']) and n.get('mode')=='native_direct_shared_activation'and n.get('requested_mode')=='native-required'and n.get('native_plan_profile')==expected_native_profile and type(n.get('native_regions'))is int and n['native_regions']>0 and n.get('checked_ir_sha256')==ir and n.get('checked_ir_raw_sha256')==ir and n.get('revision')==pin['revision']and n.get('entry')==c['entry'] and n.get('status')=='returned'and n.get('independent_transport_verified')is True and n.get('effect_mask')==0 and n.get('requires_atomic')is False and n.get('host_admission',{}).get('profiles')==[],'E_GATE','actual native case did not run exact typed plan')
                    v=old[c['id']]
                    need(canon(n['value'])==canon(c['expected'])and sha(n['value'])==v['actual_sha256']and v['expected_sha256']==sha(c['expected'])and n['steps']==v['actual']['steps'],'E_VALIDATOR','actual native typed case diverges from independent old policy/VM: '+c['id'])
                    cases.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(n['value']),'actual':n})
            need(len(cases)==len(old),'E_GATE','not all independent old cases actually ran')
            latest=ws.read(pin,args.historical);eng.verify_pins();need(sha(latest)==sha(snap)and raw(cli)==clih and raw(elf)==eh,'E_STALE','exact authority/native changed before publication')
            payload=elf.read_bytes();receipt={'schema':'bind-large-workspace-native-v1','program':pin,'source_sha256':sha(source),**({'transport_source_sha256':transport_sha}if config['edit_profile']in ('nominal-role-bundle-v1','composed-role-bundle-v1','shared-role-lifecycle-v1','role-workbench-v1','standard-0.1-workbench','standard-0.1-workbench-direct','standard-0.1-workbench-direct-large','standard-0.1-workbench-direct-role-control','standard-0.1-workbench-direct-statement','standard-0.1-workbench-direct-definition','standard-0.1-workbench-direct-definition-migration','standard-0.1-workbench-direct-clipboard','standard-0.1-workbench-direct-control-clipboard','standard-0.1-workbench-direct-signature-lifecycle','standard-0.1-workbench-direct-graph-move','standard-0.1-workbench-direct-project-clipboard','standard-0.1-workbench-direct-callable','standard-0.1-workbench-direct-large-locked')else{}),'resolved_graph_sha256':resolved,'checked_ir_sha256':ir,'core_sha256':CORE,'approved_spec_sha256':ws.impl.policy.hash,'stored_gate_sha256':sha(oldgate),'fresh_gate_sha256':sha(gate),'artifact_sha256':eh,'native_case_receipts':cases,'native_transport_manifest':m,'actual_wire_schema':schema,'machine_cache_only':True,'gate_cache_used':False,'not_all_inputs_proved':True,'scope':'exact pure typed bundle authority with fresh actual original Gate and native old-case execution; declared guards not supported; schema4 fixed-entry scalar carrier has no step counter'}
            if reuse_transport:
                receipt['fresh_preparation_reuse']={'schema':'bind-native-same-invocation-transport-v1','actual_fresh_prepare_translate_receipt_sha256':sha(tr),'actual_fresh_transport_source_sha256':transport_sha,'whole_source_check_translate_retained':True,'fresh_gate_and_native_relink_retained':True,'duplicate_post_gate_translate_invoked':False,'source_prepare_seconds':source_prepare_seconds,'fresh_gate_seconds':fresh_gate_seconds,'transport_after_gate_seconds':transport_seconds}
            data=canon(receipt)+b'\n';need(min(shutil.disk_usage(out.parent).free,shutil.disk_usage(manifest.parent).free)>=15*1024**2+len(payload)+len(data),'E_RESOURCE','insufficient publication reserve')
            publish_files([(out,payload,0o755),(manifest,data)]);need(raw(out)==eh and raw(manifest)==hashlib.sha256(data).hexdigest()and stat.S_IMODE(out.stat().st_mode)==0o755,'E_OUTPUT','published exact artifact differs')
            return {'ok':True,'status':'compiled_large_workspace_native','program':pin,'artifact':str(out),'artifact_sha256':eh,'manifest':str(manifest),'manifest_sha256':raw(manifest),'checked_ir_sha256':ir,**({'transport_source_sha256':transport_sha}if config['edit_profile']in ('nominal-role-bundle-v1','composed-role-bundle-v1','shared-role-lifecycle-v1','role-workbench-v1','standard-0.1-workbench','standard-0.1-workbench-direct','standard-0.1-workbench-direct-large','standard-0.1-workbench-direct-role-control','standard-0.1-workbench-direct-statement','standard-0.1-workbench-direct-definition','standard-0.1-workbench-direct-definition-migration','standard-0.1-workbench-direct-clipboard','standard-0.1-workbench-direct-control-clipboard','standard-0.1-workbench-direct-signature-lifecycle','standard-0.1-workbench-direct-graph-move','standard-0.1-workbench-direct-project-clipboard','standard-0.1-workbench-direct-callable','standard-0.1-workbench-direct-large-locked')else{}),'native_case_count':len(cases),'actual_wire_schema':schema,'approved_spec_sha256':ws.impl.policy.hash,'gate_cache_used':False,**({'authenticated_cache':cache}if cache else{})},0
    finally:ws.close()
