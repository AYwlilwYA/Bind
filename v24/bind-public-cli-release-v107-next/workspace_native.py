"""Native compilation of an exact accepted ordinary flat workspace.
No implicit approval or core migration. Exact snapshot source/checked IR and
revalidated old independent policy; actual native execution of every case
before any public artifact. The existing pinned source native compiler is
only a transport adapter, never given alternative source or authority.
"""
from __future__ import annotations
import hashlib,json,os,subprocess,shutil,stat
from pathlib import Path
from experiments.object_view import Error,need,canon,sha
V19='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
V37='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
MAX_RESULT=32*1024*1024
def raw(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def proc_json(cmd,timeout=180):
    try:p=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=timeout)
    except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','bounded actual workspace native compile/run timed out')from e
    need(len(p.stdout)<=MAX_RESULT,'E_RESOURCE','native receipt exceeds bounded size')
    try:x=json.loads(p.stdout)
    except (ValueError,UnicodeError)as e:raise Error('E_ENGINE','actual native compiler/runtime returned invalid receipt')from e
    need(isinstance(x,dict)and type(x.get('ok'))is bool and (p.returncode==0)==x['ok'],'E_ENGINE','actual native status mismatch')
    if not x['ok']:
        e=Error(x.get('code','E_NATIVE'),x.get('message',x.get('error','actual native operation refused')));e.evidence=x;raise e
    return x

def compile_flat(args,program,source,ws,work,cli,publish_files):
    need(args.pin is not None,'E_PIN','workspace native build requires explicit exact accepted ProgramPin')
    need(args.target in ('x86_64','amd64')and args.emit=='shared-native-executable','E_TARGET_UNSUPPORTED','flat workspace native only explicit Linux AMD64 shared executable; old scalar/object ABI remains unsupported')
    need(not args.language_profile and not args.checked_evidence and args.root in (None,source['entry']) and args.executable_fuel is None and args.native_max_frames is None and not args.native_resource_report,'E_TARGET_UNSUPPORTED','workspace native uses stored exact core, source root and old policy; unrelated runtime/profile override denied')
    eng=ws.impl.profile.engine;eng.verify_pins();core=Path(eng.core).resolve();ch=eng.core_sha
    need(ch in (V19,V37),'E_TARGET_UNSUPPORTED','accepted authority core has no exact admitted native runtime kit; no implicit migration')
    if args.core_explicit:need(Path(args.core).resolve()==core,'E_ENGINE','explicit core must match accepted workspace engine')
    need(args.core_sha256 in (None,ch),'E_ENGINE','explicit core hash must match accepted workspace engine')
    need(source.get('schema')==1 and not (set(source)-{'schema','entry','defs','constraints'}),'E_SCOPE','exact ordinary flat source only')
    rules=source.get('constraints',{});need(isinstance(rules,dict)and all(r['boundary']in ('enter','return')for r in rules.values()),'E_TARGET_UNSUPPORTED','ordinary pure entry/return guards only; no state/atomic/host')
    if rules:need(ch==V19,'E_TARGET_UNSUPPORTED','exact V37 typed native kit does not admit declared source guards')
    out=args.output.absolute();manifest=(args.manifest or Path(str(out)+'.manifest.json')).absolute()
    need(out.resolve()!=manifest.resolve()and not os.path.lexists(out)and not os.path.lexists(manifest)and out.parent.is_dir()and manifest.parent.is_dir(),'E_OUTPUT','new executable/manifest paths with existing parent directories required')
    snap=ws.read(program,args.historical);need(snap['source']==source and sha(source)==program['source_sha256'],'E_PIN','accepted source changed')
    stored=snap['gate'];need(stored['status']=='tested'and stored['spec_sha']==ws.impl.policy.hash and stored['program_sha']==sha(source)and stored['pins']==eng.pins,'E_GATE','accepted original gate differs')
    # Actual original checker and independent policy verification again, with
    # the same exact source and accepted revision. No source-only gate bypass.
    prepared=eng.prepare(source,program['revision']);fresh=eng.verify(source,prepared)
    need(sha(fresh)==sha(stored),'E_GATE','fresh original Gate differs from stored accepted receipt')
    checked=fresh['checked'];irsha=checked.get('checked_ir_sha256')
    need(checked.get('checked_ir_serializable')is True and checked.get('independent_transport_verified')is True and isinstance(irsha,str)and len(irsha)==64,'E_TARGET_UNSUPPORTED','accepted actual checked IR is not losslessly serializable')
    cli=Path(cli).resolve();clih=raw(cli);src=work/'workspace-native-source.json';src.write_bytes(canon(source))
    stage=work/'workspace-native.elf';sm=work/'workspace-native.manifest.json'
    x=proc_json([cli,'compile','--source',src,'--core',core,'--core-sha256',ch,'--target','x86_64','--emit','shared-native-executable','--output',stage,'--manifest',sm],timeout=240)
    need(raw(cli)==clih and raw(src)==program['source_sha256'] and stage.is_file()and sm.is_file(),'E_PIN','exact source transport or compiler bytes changed')
    m=json.loads(sm.read_bytes());eh=raw(stage);need(m.get('schema')=='bind-public-shared-native-executable-v1' and m.get('mode')=='native_direct_shared_activation' and m['program']['source_sha256']==program['source_sha256']and m['program']['store_id'] is None and m['core_sha256']==ch and m['target_file_sha256']==eh and x['executable_sha256']==eh and m['checked_ir_sha256']==irsha and m['checked_ir_raw_sha256']==irsha and m['core_receipt']['checked_ir_sha256']==irsha and m['core_receipt']['independent_transport_verified'] is True,'E_PIN','actual native artifact not bound to same independently verified checked IR')
    if rules:
        guard=m.get('source_constraint_admission',{});proof=guard.get('evidence',{});rs=guard.get('rows',[]);need(proof.get('checked_ir_sha256')==irsha and proof.get('source_sha256')==program['source_sha256']and proof.get('core_sha256')==ch and {r['id']for r in rs}==set(rules),'E_GATE','native guard projection is incomplete')
    oldcases={c['id']:c for c in fresh['cases']};actual=[];observed=set()
    # Every independently configured old case, including non-root DefIDs,
    # must actually execute generated native code, not interpreter fallback.
    for j,case in enumerate(ws.impl.policy.doc['cases']):
        a=work/f'native-args-{j}.json';a.write_bytes(canon(case['args']))
        n=proc_json([stage,'--entry',case['entry'],'--args-file',a,'--budget','15000000','--revision',program['revision']],timeout=30)
        need(raw(stage)==eh and raw(a)==sha(case['args']) and n.get('mode')=='native_direct_shared_activation'and n.get('requested_mode')=='native-required'and type(n.get('native_regions'))is int and n['native_regions']>0 and n.get('entry')==case['entry']and n.get('revision')==program['revision']and n.get('checked_ir_sha256')==irsha and n.get('checked_ir_raw_sha256')==irsha and n.get('independent_transport_verified')is True and n.get('status')=='returned'and n.get('effect_mask')==0 and n.get('requires_atomic')is False and n.get('host_admission',{}).get('profiles')==[],'E_GATE','actual native case did not execute exact admitted native Program')
        old=oldcases[case['id']];need(canon(n['value'])==canon(case['expected'])and sha(n['value'])==old['actual_sha256']and old['expected_sha256']==sha(case['expected']),'E_VALIDATOR','actual native case differs from independent old business oracle: '+case['id'])
        if rules:
            def guards(q):
                z=q.get('constraint_receipts',{});rows=z.get('rows',[])
                need(z.get('active')is False and z.get('omitted')==0 and z.get('completed')==len(rows)and all(v.get('status')=='passed' and v.get('program_revision')==program['revision']and v['id']in rules for v in rows),'E_GATE','native/VM guard evidence partial or failed')
                # Match exact repeated relation occurrences, not only counts.
                return [(v['id'],v['revision'],v['target'],v['predicate'],v['boundary'])for v in rows]
            ng=guards(n);vg=guards(old['actual']);need(ng==vg,'E_GATE','actual native and VM runtime guard occurrences differ')
            observed.update(q[0]for q in ng)
        actual.append({'id':case['id'],'entry':case['entry'],'args_sha256':sha(case['args']),'expected_sha256':sha(case['expected']),'actual_sha256':sha(n['value']),'actual':n})
    need(len(actual)==len(oldcases) and observed==set(fresh['observed_guards'])==set(rules),'E_GATE','native did not execute all independently approved guard obligations')
    # Re-read exact accepted current/historical authority AFTER native tests.
    final=ws.read(program,args.historical);eng.verify_pins();need(sha(final)==sha(snap)and raw(core)==ch and raw(cli)==clih and raw(stage)==eh,'E_STALE','authority/core/artifact changed before publication')
    data=stage.read_bytes();receipt={'schema':'bind-workspace-native-executable-v1','program':program,'source_sha256':sha(source),'checked_ir_sha256':irsha,'core_sha256':ch,'target':'linux-x86_64','artifact_kind':'ELF64_ET_DYN_PIE','executable_sha256':eh,'independent_approved_spec_sha256':ws.impl.policy.hash,'stored_gate_sha256':sha(stored),'revalidated_gate_sha256':sha(fresh),'native_transport_manifest':m,'native_case_receipts':actual,'native_guard_ids':sorted(observed),'source_transport_not_authority':True,'not_all_inputs_proved':True,'scope':'exact accepted snapshot, actual original Gate revalidation, native direct execution of every independently configured case, no host grants'}
    mb=canon(receipt)+b'\n';need(min(shutil.disk_usage(out.parent).free,shutil.disk_usage(manifest.parent).free)>=15*1024**2+len(data)+len(mb),'E_RESOURCE','insufficient native publication reserve')
    publish_files([(out,data,0o755),(manifest,mb)]);need(raw(out)==eh and raw(manifest)==hashlib.sha256(mb).hexdigest() and stat.S_IMODE(out.stat().st_mode)==0o755,'E_OUTPUT','published native identity differs')
    return {'ok':True,'status':'compiled_workspace_native','program':program,'executable':str(out),'executable_sha256':eh,'manifest':str(manifest),'manifest_sha256':raw(manifest),'checked_ir_sha256':irsha,'core_sha256':ch,'independent_approved_spec_sha256':ws.impl.policy.hash,'native_case_count':len(actual),'native_guard_ids':sorted(observed)},0
