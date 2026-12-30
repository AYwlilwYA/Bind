"""Explicit accepted standard multi-entry single native image adapter."""
from pathlib import Path
import json,hashlib,os,stat,subprocess,sys,tempfile,time,concurrent.futures
from workspace_native import raw,proc_json
from experiments.object_view import Error,canon,sha,need
HERE=Path(__file__).resolve().parent
LINKER_SHA='fdedd0a1208af3092ecbde4d392176c39b94f8d762f2a1a5351cfd94c17f0f58'
WIRE1_LINKER_SHA='06c4bf963b2e3d7d8100bd389fc580006f15849aa4c3fb75f391627188854204'
WIRE4_LINKER_SHA='9ce93c3971d1fa6e4919f09568ad7dba982229d7d997aaae00cf3b087b8a522c'
WIRE1_NATIVE_CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
PROFILES=('standard-0.1-workbench-direct-multi-entry','standard-0.1-workbench-direct-multi-entry-exported','standard-0.1-workbench-direct-multi-entry-edit')
def prepare_roots_once(eng,source,revision,policy,profile,*,concrete_data_version=None):
    """Only reuse the second identical translation call of the exact fresh
    multi-entry prepare. Each root still performs one real check + translate,
    original Gate source/independent IR, and the separate linker performs
    its own independent original-root source proofs and union check.
    """
    from standard_multi_entry_exported import Engine as ExactEngine
    if concrete_data_version is not None:
        from standard_multi_data_project import Engine as ConcreteDataEngine
        need(profile==PROFILES[1] and type(eng)is ConcreteDataEngine and concrete_data_version=='a2d4fcb8298351304d8ca9f6b4e02fdf9fba285368551c8c3b3f30163709a995'==eng.pins.get('multi_data_root_editor'),'E_ENGINE','exact concrete multi-data engine for fresh independent union')
        eng.verify_pins()
    else:need(profile==PROFILES[1] and type(eng)is ExactEngine,'E_ENGINE','exact exported multi-entry engine for fresh transport observer')
    marker=object();prior=eng.__dict__.get('call',marker);actual=eng.call;seen={}
    def observe(src,rev,command,*a,**kw):
        need(rev==revision and command in ('check','translate')and not a and not kw,'E_PIN','exact fresh per-root prepare operation')
        h=sha(src)
        if command=='check':
            need(h not in seen,'E_PIN','exact one fresh check per root transport')
            ck=actual(src,rev,command)
            need(sha(src)==h==ck['source_sha256']and ck['revision']==revision and ck['ok']is True and ck['independent_transport_verified']is True,'E_PIN','actual fresh root check differs')
            seen[h]={'source':src,'check':ck,'translate':None,'duplicate':0};return ck
        z=seen.get(h);need(z is not None and src is z['source'] and sha(src)==h,'E_PIN','same actual checked in-memory root transport only')
        if z['translate']is None:
            tr=actual(src,rev,command);ck=z['check']
            need(sha(src)==h==tr['source_sha256']and tr['revision']==revision and tr['ok']is True and tr['independent_transport_verified']is True and tr['checked_ir_serializable']is True and tr['entry']==ck['entry'] and sha(tr['ir'])==ck['checked_ir_sha256']==tr['checked_ir_sha256']and tr['resolved_graph_sha256']==ck['resolved_graph_sha256'],'E_PIN','actual fresh per-root checked translation differs')
            z['translate']=tr;return tr
        need(z['duplicate']==0,'E_PIN','exact second same-root retrieval only')
        z['duplicate']=1;return z['translate']
    eng.call=observe
    try:prepared=eng.prepare(source,revision)
    finally:
        if prior is marker:del eng.call
        else:eng.call=prior
    primary=source['entry']['package']+'@'+source['entry']['version']+'::'+source['entry']['def'];common=prepared['projection']['entry_graph_sha256'];entries=prepared['entries'];approved={c['entry']for c in policy.doc['cases']}
    need(prepared['source_sha256']==sha(source)and prepared['primary']==primary and primary in approved and set(entries)==approved and len(seen)==len(entries),'E_PIN','exact fresh declared/approved multi-entry set')
    tt={}
    for f,e in entries.items():
        t=e['transport'];h=sha(t);z=seen.get(h);ck=e['check']
        need(z is not None and z['source']is t and z['duplicate']==1 and z['translate']is not None and ck==z['check'] and ck['entry']==f and ck['source_sha256']==h==e['source_sha256']and ck['revision']==revision and sha(z['translate'])==e['projection']['actual_translate_receipt_sha256']and sha(e['ir'])==sha(z['translate']['ir'])==ck['checked_ir_sha256'],'E_PIN','actual fresh prepare receipt differs from per-root compiler proof')
        q=t['entry'];need(q['package']+'@'+q['version']+'::'+q['def']==f and sha({k:v for k,v in t.items()if k!='entry'})==common,'E_DIFF','only exact derived entry may vary from common graph')
        tt[f]=t
    need(prepared['projection']['entry_receipt_sha256']==sha({f:e['check']for f,e in entries.items()})and prepared['projection']['transport_source_sha256']==sha(tt[primary]),'E_PIN','exact fresh prepare root index/primary')
    return prepared,primary,common,tt,{'actual_fresh_root_checks':len(seen),'actual_fresh_root_translates':len(seen),'duplicate_same_fresh_root_retrievals':len(seen)}

def invoke(args,*,Workspace,exact_config,read_json,cli,publish_files):
    if args.command!='compile' or not getattr(args,'single_image',False):return None
    need(getattr(args,'workspace',None) is not None and getattr(args,'standard',None)=='bind-0.1','E_SCOPE','single image requires explicit accepted standard multi-entry workspace')
    c=exact_config(args.workspace)
    need(c.get('edit_profile')in PROFILES and args.pin is not None and not args.core_explicit and not any(getattr(args,k,None)for k in ('language_profile','core_sha256','root','checked_evidence','executable_fuel','native_max_frames','native_resource_report'))and args.target in (None,'x86_64','amd64')and args.emit in (None,'shared-native-executable'),'E_TARGET_UNSUPPORTED','exact Linux AMD64 standard multi-root single image, no override or alternate grants')
    o=args.output.absolute();mf=(args.manifest or Path(str(o)+'.manifest.json')).absolute();need(o.resolve()!=mf.resolve() and not os.path.lexists(o)and not os.path.lexists(mf)and o.parent.is_dir()and mf.parent.is_dir(),'E_OUTPUT','new distinct executable and receipt required')
    w=Workspace(c,write=False);p=read_json(args.pin);clih=raw(cli)
    try:
        timers={};t=time.perf_counter();s=w.read(p,args.historical);eng=w.impl.engine;g=s['gate'];source=s['source'];eng.verify_pins();timers['snapshot_and_pins_seconds']=time.perf_counter()-t
        t=time.perf_counter();reuse=c['edit_profile']==PROFILES[1]
        concrete_data_version=c.get('multi_data_root_sha256')
        if reuse:prepared,primary,common,tt,proof_counts=prepare_roots_once(eng,source,p['revision'],w.impl.policy,c['edit_profile'],concrete_data_version=concrete_data_version)
        else:
            # Keep original scope-specific transport selection. The existing
            # edit profile inherits exported transport semantics, but is not
            # the exact exported Engine admitted to the fresh reuse observer.
            # Both non-optimized profiles retain full preparation/Gate.
            if c['edit_profile']==PROFILES[0]:from standard_multi_entry import transports
            else:from standard_multi_entry_exported import transports
            _,primary,common,tt=transports(source,w.impl.policy);prepared=eng.prepare(source,p['revision'])
        timers['prepare_transport_seconds']=time.perf_counter()-t
        schemas={e['ir']['schema']for e in prepared['entries'].values()}
        if concrete_data_version is not None:need(schemas=={5},'E_TARGET_UNSUPPORTED','concrete data multi-root native requires actual homogeneous independently checked schema5')
        need(schemas in ({1},{4},{5}) and (schemas!= {5}or all(e['ir'].get('source_schema')==1 for e in prepared['entries'].values())),'E_TARGET_UNSUPPORTED','single verified image supports homogeneous exact pure wire1, fixed scalar wire4 or typed schema5; mixed root schemas require separate native directory')
        wire1=schemas=={1};wire4=schemas=={4};linker=HERE/('standard_multi_image_wire1_linker.py' if wire1 else 'standard_multi_image_wire4_linker.py' if wire4 else 'standard_multi_image_linker.py');linker_sha=WIRE1_LINKER_SHA if wire1 else WIRE4_LINKER_SHA if wire4 else LINKER_SHA
        need(raw(linker)==linker_sha,'E_ENGINE','exact selected single image linker component differs')
        native_profile='bounded-pure-two-bank-v1' if wire1 else 'bounded-typed-project-four-bank-v1'
        native_abi_core=HERE.parent/'bind-native-v19-gc-resource-runtime-kit/shared/bind-core' if wire1 else None
        if wire1:need(raw(native_abi_core)==WIRE1_NATIVE_CORE_SHA,'E_ENGINE','exact additional original native ABI checker required')
        t=time.perf_counter();fresh=eng.verify(source,prepared);timers['original_gate_seconds']=time.perf_counter()-t;need(sha(fresh)==sha(g),'E_GATE','fresh entire original independently approved multi-entry Gate differs')
        if reuse:need(fresh['multi_entry']['primary']==primary and fresh['multi_entry']['entry_graph_sha256']==common and set(fresh['multi_entry']['entries'])==set(tt)and all(fresh['multi_entry']['entries'][f]['transport_source_sha256']==sha(tt[f])for f in tt),'E_PIN','fresh original gate independently rederived all exact root transports')
        req={'schema':'bind-fresh-multi-entry-image-request-v1','source':tt[primary],'source_sha256':sha(tt[primary]),'revision':p['revision'],'primary':primary,'entries':{f:{'transport_source_sha256':sha(tt[f]),'checked_ir_sha256':e['check']['checked_ir_sha256'],'resolved_graph_sha256':e['check']['resolved_graph_sha256']}for f,e in prepared['entries'].items()}}
        with tempfile.TemporaryDirectory(prefix='bind-single-entry-image-')as td:
            tmp=Path(td);q=tmp/'request.json';q.write_bytes(canon(req));r=tmp/'result'
            t=time.perf_counter();build=proc_json([sys.executable,'-B','-E','-s',linker,'--root',HERE.parent,'--request',q,'--output',r],timeout=300)
            timers['independent_linker_seconds']=time.perf_counter()-t;b=read_json(r/'receipt.json');ip=r/'union-ir.json';exe=r/'program.elf';union=read_json(ip);ih=sha(union);eh=raw(exe);roots=sorted(tt);rh=sha(roots)
            need(build==b and b.get('schema')=='bind-single-verified-multi-entry-image-build-v1'and b['core_sha256']==eng.core_sha and b['primary_transport_sha256']==sha(tt[primary]) and b['primary']==primary and b['roots']==roots and b['roots_sha256']==rh and b['single_linked_image']is True and b['no_interpreted_native_fallback']is True and b['union_ir_sha256']==ih==raw(ip)and b['native_image_sha256']==eh and b['function_count']==len(union['functions']) and set(b['original_root_source_proofs'])==set(roots)==set(b['union_check_receipts']),'E_PIN','actual independent verified single native link result differs')
            if wire1:
                need(b.get('wire_schema')==1 and b.get('native_abi_core_sha256')==WIRE1_NATIVE_CORE_SHA and set(b.get('native_abi_union_check_receipts',{}))==set(roots),'E_PIN','actual independent native ABI checked union receipt missing')
                for f,r in b['native_abi_union_check_receipts'].items():need(r['checked_ir_sha256']==ih and r['entry']==f and r['independent_transport_verified']is True,'E_PIN','actual independent wire1 native ABI root differs')
            if wire4:need(b.get('wire_schema')==4 and b.get('step_equality_available') is False and set(b.get('native_scalar_abi_by_root',{}))==set(roots)and b.get('native_scalar_fuel')==1000000,'E_PIN','actual native fixed scalar root ABI/carrier proof differs')
            for f in roots:
                v=b['original_root_source_proofs'][f];ck=b['union_check_receipts'][f];old=prepared['entries'][f]['check']
                need(v['transport_source_sha256']==sha(tt[f])and v['source_checked_ir_sha256']==old['checked_ir_sha256'] and ck['entry']==f and ck['checked_ir_sha256']==ih and ck['independent_transport_verified'] is True,'E_PIN','actual single image source-root proof differs')
            old={x['id']:x for x in fresh['cases']};jobs=list(enumerate(w.impl.policy.doc['cases']));t=time.perf_counter()
            def run_case(job):
                j,case=job
                a=tmp/f'args-{j}.json';a.write_bytes(canon(case['args']));f=case['entry']
                y=proc_json([eng.core,'run-ir',ip,'--entry',f,'--args-file',a,'--expect-ir-sha',ih,'--revision',p['revision'],'--budget','15000000'],timeout=120)
                prev=old[case['id']]
                need(raw(a)==sha(case['args']) and raw(ip)==ih and raw(exe)==eh and y['ok'] and y['checked_ir_sha256']==ih and y['entry']==f and y['revision']==p['revision'] and y['independent_transport_verified']is True and canon(y['value'])==canon(case['expected']) and sha(y['value'])==prev['actual_sha256'] and y['steps']==prev['actual']['steps'],'E_GATE','actual linked union independent IR differs from original per-root Gate')
                if wire4:
                    from standard_native_legacy import decode,encode
                    e=b['native_scalar_abi_by_root'][f];need(e['id']==f and e['schema']==4 and set(case['args'])=={pt['id']for pt in e['ports']},'E_TYPE','exact original fixed root scalar ABI args')
                    argv=[decode(case['args'][pt['id']],pt['type'])for pt in e['ports']]
                    z=subprocess.run([str(exe),'--entry',f,*argv],capture_output=True,timeout=60)
                    need(z.returncode==0 and not z.stderr and raw(exe)==eh,'E_GATE','actual single-image fixed scalar process failed: '+str(z.returncode))
                    value=encode(z.stdout,e['returns']);need(canon(value)==canon(y['value'])==canon(case['expected']),'E_VALIDATOR','actual fixed scalar native value differs from independent original case: '+case['id'])
                    n={'mode':'direct_scalar_elf_executable','entry':f,'actual_stdout':z.stdout.decode(),'actual_process_exit':z.returncode,'argv':argv,'checked_ir_sha256':ih,'value':value,'steps':None,'step_equality_available':False,'fuel_limit_u32':b['native_scalar_fuel'],'native_image_sha256':eh}
                else:
                    n=proc_json([exe,'--entry',f,'--args-file',a,'--revision',p['revision'],'--budget','15000000'],timeout=120);prev=old[case['id']]
                    need(raw(a)==sha(case['args'])and raw(ip)==ih and raw(exe)==eh and y['ok']and y['checked_ir_sha256']==ih and y['entry']==f and y['revision']==p['revision']and y['independent_transport_verified'] is True and n['mode']=='native_direct_shared_activation'and n['requested_mode']=='native-required'and n['native_plan_profile']==native_profile and n['native_regions']>0 and n['checked_ir_sha256']==ih==n['checked_ir_raw_sha256']and n['entry']==f and n['revision']==p['revision']and n['status']=='returned'and n['independent_transport_verified']is True and n['effect_mask']==0 and n['requires_atomic']is False and n['host_admission']['profiles']==[] and n['linked_approved_root_sha256']==rh and n['linked_approved_root_count']==len(roots),'E_GATE','actual union IR/native checked/trusted root case differs')
                    need(canon(n['value'])==canon(y['value'])==canon(case['expected'])and sha(n['value'])==prev['actual_sha256'] and n['steps']==y['steps']==prev['actual']['steps'],'E_VALIDATOR','actual single image case differs from original policy or original per-root VM/IR: '+case['id'])
                abi={}
                if wire1:
                    z=proc_json([native_abi_core,'run-ir',ip,'--entry',f,'--args-file',a,'--expect-ir-sha',ih,'--revision',p['revision'],'--budget','15000000'],timeout=120)
                    need(z['checked_ir_sha256']==ih and z['entry']==f and z['revision']==p['revision'] and z['independent_transport_verified']is True and canon(z['value'])==canon(y['value'])and z['steps']==y['steps'],'E_VALIDATOR','native ABI independent checked IR differs from current actual VM/IR')
                    abi={'independent_native_abi_union_ir':z}
                return {'id':case['id'],'entry':f,'args_sha256':sha(case['args']),'expected_sha256':sha(case['expected']),'actual_sha256':sha(n['value']),'independent_union_ir':y,'actual_native':n,**abi}
            # All jobs are isolated pure process invocations reading the same
            # just-linked image/IR. Keep original case order and all exact
            # per-case proof checks; legacy scalar/wire1 path remains serial.
            workers=min(4,len(jobs),len(os.sched_getaffinity(0))) if reuse and schemas=={5} else 1
            if workers>1:
                pool=concurrent.futures.ThreadPoolExecutor(max_workers=workers)
                try:cases=list(pool.map(run_case,jobs))
                finally:pool.shutdown(wait=True,cancel_futures=True)
            else:cases=[run_case(job)for job in jobs]
            timers['union_ir_native_cases_seconds']=time.perf_counter()-t
            t=time.perf_counter()
            # The new ELF must reject even a linked non-exported helper on
            # its public process ABI before argument binding. Internal calls
            # remain directly compiled and are included in the real case runs.
            ids=[f['id']for f in union['functions']];nonroot=next((x for x in ids if x not in roots),None);bad=[nonroot]if nonroot else [];unknown='__bind_unknown_export__';need(unknown not in ids,'E_PIN','unknown negative control collision');bad.append(unknown);neg=[]
            for f in bad:
                if wire4:
                    z=subprocess.run([str(exe),'--entry',f],capture_output=True,timeout=20)
                    need(z.returncode==8 and not z.stdout and z.stderr==b'E_SCOPE\n','E_GATE','actual fixed scalar root selector accepted non-root')
                    neg.append({'entry':f,'actual':{'code':'E_SCOPE','stdout':z.stdout.decode(),'stderr':z.stderr.decode()},'exit':z.returncode})
                else:
                    z=subprocess.run([str(exe),'--entry',f,'--args','{}'],capture_output=True,timeout=20);x=json.loads(z.stdout)
                    need(z.returncode!=0 and not x.get('ok')and x.get('code')=='E_SCOPE'and x.get('native_regions')==0,'E_GATE','single image approved-root ABI accepted non-root');neg.append({'entry':f,'actual':x,'exit':z.returncode})
            need(len(cases)==len(old) and sha(w.read(p,args.historical))==sha(s)and raw(cli)==clih and raw(linker)==linker_sha and raw(exe)==eh,'E_STALE','exact authority/tool/artifact changed before publication');eng.verify_pins()
            timers['negative_and_final_read_seconds']=time.perf_counter()-t
            receipt={'schema':'bind-standard-multi-entry-single-native-v1','program':p,'source_sha256':p['source_sha256'],'approved_spec_sha256':w.impl.policy.hash,'stored_gate_sha256':sha(g),'fresh_gate_sha256':sha(fresh),'entry_graph_sha256':common,'native_image_sha256':eh,'single_linked_image':True,'roots':roots,'roots_sha256':rh,'union_ir_sha256':ih,'build':b,'native_case_receipts':cases,'actual_root_refusals':neg,'gate_cache_used':False,'not_all_inputs_proved':True}
            if reuse:receipt['execution_timing']={'schema':'bind-single-image-fresh-execution-timing-v1','timings':timers,'native_case_workers':workers,'actual_original_gate_and_independent_linker_retained':True,'actual_union_ir_native_cases':len(cases),**proof_counts}
            md=canon(receipt)+b'\n';publish_files([(o,exe.read_bytes(),0o755),(mf,md)]);need(raw(o)==eh and stat.S_IMODE(o.stat().st_mode)==0o755 and raw(mf)==hashlib.sha256(md).hexdigest(),'E_OUTPUT','published exact single image or manifest differs')
            return {'ok':True,'status':'compiled_standard_single_multi_entry_image','program':p,'artifact':str(o),'artifact_sha256':eh,'manifest':str(mf),'manifest_sha256':raw(mf),'union_ir_sha256':ih,'native_entry_count':len(roots),'native_case_count':len(cases),'native_function_count':len(union['functions']),'single_linked_image':True,'gate_cache_used':False},0
    finally:w.close()
