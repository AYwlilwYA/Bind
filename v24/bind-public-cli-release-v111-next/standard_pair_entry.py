"""Explicit two-file provider via the ordinary Bind 0.1 Project/ProgramPin.
Does not infer grants, recompute a caller's approval, or change the V86 kit.
"""
import copy,sys,tempfile,os
from pathlib import Path
PAIR='standard-0.1-workbench-direct-file-pair-locked'
PARTITION='standard-0.1-workbench-direct-file-pair-partition-candidate'
PROFILES=(PAIR,PARTITION)
PARTITION_REL='bind-v113-pair-file-partition'
PARTITION_PINS={'partition_pair.py':'ea607686fbb3dda7c758c020ea26a498cc353a6baea42b731cec05acc239282a','standard_pair_partition_project.py':'ddd51f709aad35648404e8d668b232f31f0aea801c28c55f190f7f1b0e7bc817'}
SCOPE='bind-standard-file-pair-scope-v1'
CORE_SHA='3613a6cd6b88ce791d1b04a6b6975bd069ddc428feba208f9e73e70abedb8de9'
REL='bind-v112-pair-file-provider'
PINS={'source/standard_pair_project.py':'04da1d2c8c055adc31da303f4a51fc7edec4053889a2131aa08d7c94d6ba0909','source/standard_pair_source.py':'2f991ecc1984ba3ec6e7a44d46b01b8ca0f6514d26d5d3ace1f9c588a4285a29','kit-lock.json':'671495dc6adb2c9075fb18bf02d6148872056ff86192b5847dcc453552a739d5','compile_pair.py':'fcad249603124e578e894f9525c8f445e018b2a34eaf02e2627597283884ccdf','build/bind-core-pair':CORE_SHA}
def load(root,rawsha,need,profile=PAIR):
    d=(Path(root)/REL).resolve()
    need(all((d/k).is_file()and rawsha(d/k)==v for k,v in PINS.items()),'E_ENGINE','exact installed V86 pair implementation')
    if str(d/'source')not in sys.path:sys.path.insert(0,str(d/'source'))
    import standard_pair_project as f
    import standard_pair_source as fs
    need(Path(f.__file__).resolve()==d/'source/standard_pair_project.py'and Path(fs.__file__).resolve()==d/'source/standard_pair_source.py','E_ENGINE','exact provider adapter loaded')
    need(profile in PROFILES,'E_SCOPE','exact pair implementation identity')
    if profile==PARTITION:
        q=(Path(root)/PARTITION_REL).resolve()
        need(q.parent==d.parent and all((q/k).is_file() and rawsha(q/k)==v for k,v in PARTITION_PINS.items()),'E_ENGINE','exact installed existing pair partition implementation')
        # The immutable provider roots resolve to the same installation. Never
        # allow a caller environment variable to select another runtime.
        resolved=str(d.parent);configured=os.environ.get('BIND_RELEASE_ROOT')
        need(configured is None or str(Path(configured).resolve())==resolved,'E_ENGINE','ambient release root differs from exact selected provider installation')
        os.environ['BIND_RELEASE_ROOT']=resolved
        if str(q) not in sys.path:sys.path.insert(0,str(q))
        import standard_pair_partition_project as part
        need(Path(part.__file__).resolve()==q/'standard_pair_partition_project.py'and part.PROFILE==PARTITION and part.CORE_SHA==CORE_SHA,'E_ENGINE','exact original partition authority adapter loaded')
        f=part
    return f,fs
def metadata(profile=PAIR):
    if profile==PARTITION:
        return {**metadata(PAIR),'implementation_scope':'same independently approved locked pair file source, two separate sealed role inputs and original exclusive atomic output, exact native partition implementation','not_yet_conforming':['arbitrary unapproved input/case or combined other grants/roles/callables/state/scheduler','larger than exact 64 function/8192 total op/4096 per function/1MiB checked IR partition native plan','edit/migration/Studio/dependency upgrade and general proof']}
    return {'id':'bind-0.1','normative_sha256':'a89f4c878f649afe7d8a2b0b69dcefcc20fb57cb742d03e8f2c5e71884244bd3','status':'partial_implementation_of_frozen_standard','port_encoding':'direct-static-v1','actual_checked_ir_schemas':[5],'implementation_scope':'explicit independently approved locked pair file provider; two separately sealed role inputs and one exclusive atomic output, original finite source/IR/native Gate','not_yet_conforming':['arbitrary unapproved input/case, other grants or combined roles/callables/state/scheduler','larger than existing 64 function/4096 op/1MiB pair native plan','edit/migration/Studio/dependency upgrade and general proof']}
def configure_init(args,root,rawsha,need,read_json,get_flat_project):
    get_flat_project('standard-0.1-workbench-direct-large')
    f,fs=load(root,rawsha,need)
    policy=f.Policy(read_json(args.policy),args.approved_spec_sha256)
    a0=rawsha(args.package);l0=rawsha(args.library_lock)
    args.locked_source,args.locked_provenance=fs.formation(read_json(args.package),args.package_entry,read_json(args.library_lock),args.library_dir)
    need(rawsha(args.package)==a0 and rawsha(args.library_lock)==l0,'E_STALE','package or lock changed during formation')
    args.core=Path(root)/REL/'build/bind-core-pair';args.core_sha256=CORE_SHA
    # New authority only: inspect the real checked source without host grants.
    # Old stores retain their exact engine selection/pins and do not re-route.
    prep=f.Engine(policy,args.core,CORE_SHA).prepare(args.locked_source,1)
    from flat_profile import canon
    ir=prep['ir'];functions=ir['functions'];size=len(canon(ir));counts=[len(x['code'])for x in functions];total=sum(counts)
    need(0<len(functions)<=64 and 0<total<=8192 and all(0<n<=4096 for n in counts)and size<=1024*1024,'E_RESOURCE','actual pair native checked plan exceeds 64 functions / 8192 total operations / 4096 per function / 1MiB checked IR')
    args.edit_profile=PAIR if total<=4096 else PARTITION
    if args.edit_profile==PARTITION:load(root,rawsha,need,PARTITION)
def requested(a):
    return a.command=='run' and ('stdlib-pair-stream'in a.allow_host or any(getattr(a,k,None)is not None for k in ('stdlib_first','stdlib_second','file_case')))
def query(s,req,fs,sha,pin,need,at):
    rel=req.get('relation');base={'ok':True,'program':pin(s)}
    if rel=='standard-project':
        w,pr,oo,ds=fs.definitions(s['source'])
        return {**base,'transport_source_sha256':sha(fs.bundle(w)),'definition_count':len(ds),'import_count':sum(o['section']=='imports'for o in oo.values()),'port_count':len(pr['live']),'stable_node_count':len(s['relation_report']['identity_registry']['live']),'library_lock_provenance':copy.deepcopy(s['relation_report']['library_lock_provenance']),'file_execution_scope_sha256':s['gate']['file_execution_scope_sha256']}
    if rel in ('standard-definition','standard-ports'):
        d=fs.all_raw(s['source']);fid=req['definition_id'];need(fid in d,'E_REFERENCE','exact declared definition/import')
        if rel=='standard-definition':return {**base,'definition_id':fid,'definition_sha256':sha(d[fid]),'source_object':d[fid]}
        return {**base,'ports':[{'port_identity':i,**d[fid]['ports'][i]}for i in d[fid]['port_display_order']]}
    need(False,'E_TARGET_UNSUPPORTED','exact pair standard project/definition/ports only')
def dispatch(a,*,root,rawsha,need,read_json,parse,Workspace,exact_config,publish_files,get_flat_project):
    wh=getattr(a,'workspace',None);c=exact_config(wh)if wh is not None and Path(wh).is_file()else {}
    if c.get('edit_profile')not in PROFILES:
        need(not requested(a),'E_FFI_DENIED','pair case and endpoints require exact independently approved pair workspace')
        return None
    get_flat_project('standard-0.1-workbench-direct-large')
    profile=c['edit_profile'];f,fs=load(root,rawsha,need,profile)
    from flat_profile import sha,canon,pin,at,file_sha
    need(a.command in ('check','run','compile','query','read') or (a.command=='project' and getattr(a,'project_action',None)=='standard'),'E_TARGET_UNSUPPORTED','pair authority editing, migration and general operations not verified')
    need(getattr(a,'standard',None)=='bind-0.1' or a.command=='project','E_SCOPE','explicit Bind 0.1 pair workspace required')
    need(c.get('core_sha256')==CORE_SHA and getattr(a,'pin',None)is not None,'E_PIN','exact pair core and ProgramPin')
    need(not getattr(a,'core_explicit',False) and getattr(a,'core_sha256',None)is None and getattr(a,'language_profile',None)is None and not getattr(a,'historical',False),'E_SCOPE','no core override or historical pair operation')
    need(not any(getattr(a,k,False) for k in ('scheduler','single_image','native_resource_report','refine_roles','role_control','capabilities_only')) and not any(getattr(a,k,None)is not None for k in ('root','checked_evidence','package_entry','library_lock','library_dir','directory_path','directory_max_entries','stdlib_input','sqlite_input','sqlite_output','listen_max_requests','listen_port','listen_timeout_ms','listen_max_request','listen_max_response','loopback_port','loopback_timeout_ms','loopback_max_response','heap_objects','max_frames','quantum','until','max_turns','trace_limit','cells','post','cancel','evidence_dir','approved_target','approved_target_sha256','branch_evidence','branch_evidence_sha256','causal_evidence','target_case','target_occurrence','trace_evidence','trace_evidence_sha256','flow_output','diagram_output','analysis_output','connection_gate','context_goal_store','repair_roles','repair_roles_sha256','executable_fuel','native_max_frames')),'E_SCOPE','exact synchronous pair file scope only')
    if a.command=='query':need(getattr(a,'core',None)is None,'E_SCOPE','no alternate query core')
    w=Workspace(c,write=False)
    try:
        p=read_json(a.pin);s=w.read(p);eng=w.impl.engine
        if a.command in ('query','read','project'):
            req=({'relation':'standard-definition','definition_id':a.id,'max_bytes':a.max_bytes}if a.command=='read' else (read_json(a.request_file)if a.request_file else parse(a.request))if a.command=='query'else {'relation':'standard-project'})
            q=query(s,req,fs,sha,pin,need,at);need(len(canon(q))<=req.get('max_bytes',4*1024**2),'E_BUDGET','bounded pair relation query')
            return ({'ok':True,'program':p,'standard':metadata(profile),'project':q,'implementation':{'internal_adapter':profile,'core_sha256':CORE_SHA,'approved_spec_sha256':eng.policy.hash,'checked_ir_sha256':s['gate']['checked']['checked_ir_sha256'],'fresh_execution':False,'finite_case_count':len(s['gate']['cases'])}}if a.command=='project'else q),0
        if a.command=='run':
            need(a.allow_host==['stdlib-pair-stream']and all(getattr(a,k,None)is not None for k in ('file_case','stdlib_first','stdlib_second','stdlib_output')) and a.mode=='interpreted','E_FFI_DENIED','explicit pair grant, approved case and two role paths plus new output')
            for flag in ('--file-case','--stdlib-first','--stdlib-second','--stdlib-output','--allow-host'):
                forms=[x.split('=',1)[0]for x in sys.argv[1:]if x.startswith('--')and flag.startswith(x.split('=',1)[0])]
                need(forms==[flag],'E_INPUT','pair authority option must appear once in full: '+flag)
            ms=[x for x in eng.policy.doc['cases']if x['id']==a.file_case];need(len(ms)==1,'E_POLICY','explicit approved case identity')
            case=ms[0];row=eng.policy.execution['cases'][a.file_case];data=read_json(a.args_file)if a.args_file else parse(a.args)if a.args else {}
            need(data==case['args']and a.entry in (None,case['entry'])and a.budget in (None,row['budget']),'E_POLICY','exact approved case arguments, entry and budget')
            # No live path opened by authority: trusted provider verifies both
            # role-bound approved digests and stable descriptor snapshots.
            q=eng.prepare(s['source'],s['revision']);g=eng.verify(s['source'],q)
            need(q['check']['checked_ir_sha256']==s['gate']['checked']['checked_ir_sha256']and w.read(p)==s,'E_PIN','fresh original Gate differs')
            with tempfile.TemporaryDirectory(prefix='pair-public-live-')as td:
                arg=Path(td)/'args.json';arg.write_bytes(canon(data));opt=eng.opts(row,[a.stdlib_first,a.stdlib_second],a.stdlib_output,arg,s['revision'])
                need(opt[6]=='--revision','E_PIN','provider revision option')
                x=eng.command(eng.lower(s['source']),s['revision'],'run',*(opt[:6]+opt[8:]))
            ex=next(z for z in g['cases']if z['id']==a.file_case)['actual']
            need(all(x[k]==ex[k]for k in ('value','checked_ir_sha256','steps','pair_inputs','atomic_output'))and w.read(p)==s,'E_VALIDATOR','actual approved live pair differs; do not retry publication')
            return {'ok':True,'program':p,'standard':metadata(profile),'core':x,'file_case':a.file_case,'fresh_gate_case_count':len(g['cases']),'file_execution_scope_sha256':sha(eng.policy.execution),'live_grant_source':'explicit invocation only'},0
        q=eng.prepare(s['source'],s['revision']);need(q['check']['checked_ir_sha256']==s['gate']['checked']['checked_ir_sha256'],'E_PIN','accepted checked source differs')
        if a.command=='check':
            need(a.entry is None,'E_SCOPE','exact accepted root check')
            return {'ok':True,'program':p,'standard':metadata(profile),'core':q['check'],'source_projection':q['projection'],'live_grant_source':'none'},0
        need(a.target in (None,'x86_64','amd64')and a.emit in (None,'shared-native-executable'),'E_TARGET_UNSUPPORTED','exact AMD64 pair executable only')
        with tempfile.TemporaryDirectory(prefix='pair-public-native-')as td:
            elf=Path(td)/'app.elf';g=eng.verify(s['source'],q,artifact=elf);eh=file_sha(elf);need(eh==g['file_gate_evidence']['elf_sha256']and w.read(p)==s,'E_PIN','fresh native artifact and authority')
            out=a.output.absolute();manifest=a.manifest.absolute()if a.manifest else Path(str(out)+'.manifest.json')
            receipt={'schema':'bind-standard-pair-file-native-v1','program':p,'artifact_sha256':eh,'checked_ir_sha256':q['check']['checked_ir_sha256'],'approved_spec_sha256':eng.policy.hash,'file_execution_scope_sha256':sha(eng.policy.execution),'native_case_receipts':g['cases'],'file_gate_evidence':g['file_gate_evidence'],'scope':'standalone needs explicit caller role-specific grant and digest; not independent workspace approval','build_time_grants':[]}
            publish_files([(out,elf.read_bytes(),0o755),(manifest,canon(receipt)+b'\n')])
            return {'ok':True,'program':p,'standard':metadata(profile),'artifact':str(out),'artifact_sha256':eh,'manifest':str(manifest),'manifest_sha256':file_sha(manifest),'checked_ir_sha256':q['check']['checked_ir_sha256'],'native_case_count':len(g['cases'])},0
    finally:w.close()
