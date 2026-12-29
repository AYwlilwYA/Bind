"""Public runtime/output for explicitly accepted multi-entry project."""
from pathlib import Path
import os,tempfile,hashlib,stat
from workspace_native import proc_json,raw
from experiments.object_view import canon,sha,need
PROFILE='standard-0.1-workbench-direct-multi-entry'
EXPANDED='standard-0.1-workbench-direct-multi-entry-exported'
EDITED='standard-0.1-workbench-direct-multi-entry-edit'

def invoke(args,*,Workspace,exact_config,read_json,parse,cli,publish_files):
    if args.command not in ('check','run','compile')or not getattr(args,'workspace',None):return None
    c=exact_config(args.workspace)
    if c.get('edit_profile')not in (EXPANDED,EDITED):return None
    need(args.pin is not None and not args.core_explicit and not any(getattr(args,k,None)for k in ('language_profile','core_sha256','root','checked_evidence')),'E_PIN','exact accepted multi-entry ProgramPin, no alternate core/root/evidence')
    w=Workspace(c,write=False);p=read_json(args.pin);cli=Path(cli).resolve()
    try:
        from standard_multi_entry_exported import transports
        s=w.read(p,args.historical);eng=w.impl.engine;g=s['gate'];_,primary,common,tt=transports(s['source'],w.impl.policy)
        if args.command=='run':
            need(args.mode=='interpreted' and not args.scheduler and not args.allow_host and not any(getattr(args,k,None)is not None for k in ('stdlib_input','stdlib_output','sqlite_input','sqlite_output','budget','heap_objects','max_frames','quantum','until','max_turns','trace_limit','cells','post','cancel','evidence_dir','approved_target','target_case','causal_evidence')),'E_TARGET_UNSUPPORTED','pure interpreted root only with fixed budget; no host/scheduler/tracing grants')
            f=args.entry or primary;need(f in tt,'E_SCOPE','only explicitly admitted application entrypoints')
            a=read_json(args.args_file)if args.args_file else parse(args.args)if args.args else {}
            x=eng.call(tt[f],p['revision'],'run',args=a,require_ok=False);ck=g['multi_entry']['entries'][f]['checked']
            if x.get('ok'):need(x['checked_ir_sha256']==ck['checked_ir_sha256'] and x['resolved_graph_sha256']==ck['resolved_graph_sha256'],'E_PIN','actual admitted root checked graph differs')
            return {'ok':x['ok'],'program':p,'engine':{'mode':'actual_bind_core','sha256':eng.core_sha},'core':x,'entry':f,'source_profile':c['edit_profile'],'transport_source_sha256':sha(tt[f]),'not_all_inputs_proved':True},0 if x['ok']else 1
        prepared=eng.prepare(s['source'],p['revision'])
        need(prepared['projection']==g['projection'],'E_PIN','fresh multi-entry checked graph differs from admitted source')
        if args.command=='check':
            f=args.entry;need(f is None or f in tt,'E_SCOPE','only admitted application entrypoints')
            r={k:v['check']for k,v in prepared['entries'].items()};return {'ok':True,'program':p,'entries':{f:r[f]}if f else r,'entry':f,'core':r[f or primary],'not_all_inputs_proved':True,'fresh_per_entry_check':True},0
        need(args.target in (None,'x86_64','amd64') and args.emit in (None,'shared-native-executable')and not any(getattr(args,k,None)for k in ('manifest','executable_fuel','native_max_frames','native_resource_report')),'E_TARGET_UNSUPPORTED','multi-entry native output is new directory containing separate Linux AMD64 ELF per admitted root, no alternate native flags')
        need(all(e['ir']['schema'] in (1,4,5)for e in prepared['entries'].values()),'E_TARGET_UNSUPPORTED','exact per-entry existing native wire schema required')
        fresh=eng.verify(s['source'],prepared);need(sha(fresh)==sha(g),'E_GATE','fresh all-root original Gate differs')
        out=args.output.absolute();need(not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','new output directory required')
        clih=raw(cli);old={r['id']:r for r in fresh['cases']};entries={};files=[]
        with tempfile.TemporaryDirectory(prefix='bind-multi-native-')as d:
            wd=Path(d)
            for f,e in prepared['entries'].items():
                # Separate derived source; exact same non-entry graph.
                label='root-'+hashlib.sha256(f.encode()).hexdigest()[:24];rw=wd/label;rw.mkdir()
                src=rw/'bundle.json';src.write_bytes(canon(tt[f]));elf=rw/'native.elf';mf=rw/'manifest.json'
                schema=e['ir']['schema'];ir=e['check']['checked_ir_sha256']
                if schema in (1,4):
                    from standard_native_legacy import build
                    args.cache=False
                    elf,m,rr=build(args,w,p,fresh,tt[f],{'ir':e['ir']},cli,rw,read_json,selected_entry=f);eh=raw(elf)
                else:
                    x=proc_json([cli,'compile-large','--source',src,'--profile','typed','--output',elf,'--manifest',mf],timeout=300)
                    m=read_json(mf);b=m['actual_build'];ic=b['independent_check'];eh=raw(elf);ir=e['check']['checked_ir_sha256']
                    need(raw(cli)==clih and raw(src)==sha(tt[f]) and m['schema']=='bind-public-large-native-manifest-v1'and m['profile']=='typed'and m['actual_profile']=='bounded-typed-v33-two-bank-v1'and m['source_sha256']==sha(tt[f]) and m['checked_ir_sha256']==ir and m['artifact_sha256']==eh==x['artifact_sha256']and m['core_sha256']==eng.core_sha and b['no_interpreted_native_fallback'] is True and b['old_public_guard_unchanged'] is True and ic['independent_transport_verified'] is True and ic['checked_ir_sha256']==ir==ic['checked_ir_raw_sha256']and isinstance(b.get('linked_image_audit'),dict)and b['actual_link_input_trace'],'E_PIN','actual native complete independent per-entry source/IR/link audit differs')
                    rr=[]
                    for j,case in enumerate(w.impl.policy.doc['cases']):
                        if case['entry']!=f:continue
                        a=rw/f'args-{j}.json';a.write_bytes(canon(case['args']));n=proc_json([elf,'--entry',f,'--args-file',a,'--budget','15000000','--revision',p['revision']],timeout=60);v=old[case['id']]
                        need(raw(elf)==eh and raw(a)==sha(case['args']) and n.get('mode')=='native_direct_shared_activation'and n.get('requested_mode')=='native-required'and n.get('native_plan_profile')=='bounded-typed-v33-two-bank-v1' and type(n.get('native_regions'))is int and n['native_regions']>0 and n.get('checked_ir_sha256')==ir==n.get('checked_ir_raw_sha256') and n.get('revision')==p['revision'] and n.get('entry')==f and n.get('status')=='returned' and n.get('independent_transport_verified')is True and n.get('effect_mask')==0 and n.get('requires_atomic')is False and n.get('host_admission',{}).get('profiles')==[],'E_GATE','actual native per-entry case did not run exact plan')
                        need(canon(n['value'])==canon(case['expected'])and sha(n['value'])==v['actual_sha256']and v['expected_sha256']==sha(case['expected'])and n['steps']==v['actual']['steps'],'E_VALIDATOR','actual independent per-entry native divergence: '+case['id'])
                        rr.append({'id':case['id'],'entry':f,'expected_sha256':sha(case['expected']),'actual_sha256':sha(n['value']),'actual':n})
                filename=label+'.elf';manifest=label+'.manifest.json';md=canon(m)+b'\n';files.extend([(out/filename,elf.read_bytes(),0o755),(out/manifest,md)])
                entries[f]={'artifact':filename,'artifact_sha256':eh,'manifest':manifest,'manifest_sha256':hashlib.sha256(md).hexdigest(),'transport_source_sha256':sha(tt[f]),'checked_ir_sha256':ir,'actual_wire_schema':schema,'native_case_receipts':rr}
            need(sum(len(e['native_case_receipts'])for e in entries.values())==len(old),'E_GATE','all original independent cases must execute natively')
            latest=w.read(p,args.historical);eng.verify_pins();need(sha(latest)==sha(s)and raw(cli)==clih,'E_STALE','exact canonical authority/tool changed before publication')
            receipt={'schema':'bind-multi-entry-native-directory-v1','program':p,'source_sha256':p['source_sha256'],'approved_spec_sha256':w.impl.policy.hash,'stored_gate_sha256':sha(g),'fresh_gate_sha256':sha(fresh),'entry_graph_sha256':common,'entries':entries,'single_linked_image':False,'gate_cache_used':False,'not_all_inputs_proved':True}
            md=canon(receipt)+b'\n';files.append((out/'manifest.json',md))
            out.mkdir()
            try:publish_files(files)
            except Exception:
                try:out.rmdir()
                except OSError:pass
                raise
            for f,e in entries.items():need(raw(out/e['artifact'])==e['artifact_sha256']and raw(out/e['manifest'])==e['manifest_sha256']and stat.S_IMODE((out/e['artifact']).stat().st_mode)==0o755,'E_OUTPUT','published per-entry native artifact differs')
            need(raw(out/'manifest.json')==hashlib.sha256(md).hexdigest(),'E_OUTPUT','published aggregate manifest differs')
            return {'ok':True,'program':p,'status':'compiled_multi_entry_native_directory','output':str(out),'manifest':str(out/'manifest.json'),'manifest_sha256':raw(out/'manifest.json'),'native_entry_count':len(entries),'native_case_count':len(old),'single_linked_image':False,'gate_cache_used':False},0
    finally:w.close()
