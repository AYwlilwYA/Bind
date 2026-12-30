"""Additive public standard file scope. No implicit endpoint/grant;
case Gate never sees a user's live paths. Old standard profiles unchanged."""
import os,stat,tempfile,copy
from pathlib import Path
from flat_profile import need,Error,sha,canon,file_sha,pin,at
import standard_file_project as f
import standard_file_source as fs
def metadata():
    return {'id':'bind-0.1','normative_sha256':'a89f4c878f649afe7d8a2b0b69dcefcc20fb57cb742d03e8f2c5e71884244bd3','status':'partial_implementation_of_frozen_standard','port_encoding':'direct-static-v1','actual_checked_ir_schemas':[5],'implementation_scope':'exact locked synchronous file-only imported ordinary graph, independent finite file cases, per-invocation explicit grant and endpoints','not_yet_conforming':['arbitrary new unapproved file inputs and cases, combined roles/callables/virtual/state/atomic/other host effects','lock upgrade/complete edit/query/Studio scope']}
def selected(args,read_json):
    if args.command!='init' or not getattr(args,'standard',None):return False
    d=read_json(args.policy)
    return isinstance(d,dict)and isinstance(d.get('execution'),dict)and d['execution'].get('schema')==f.SCOPE
def configure_init(args,root,rawsha,need,read_json,get_flat_project):
    fields=(args.package,args.package_entry,args.library_dir,args.library_lock)
    need(args.standard=='bind-0.1'and args.source is None and all(v is not None for v in fields) and args.core is None and args.core_sha256 is None and args.source_profile=='ordinary-v1' and args.edit_profile=='expression-v1' and not args.editable_package and args.from_workspace is None and args.from_pin is None,'E_INPUT','file scope requires explicit standard locked package, no alternate core/source or migration')
    policy=read_json(args.policy);f.Policy(policy,args.approved_spec_sha256)
    core=Path(root)/f.CORE_REL;need(core.is_file()and rawsha(core)==f.CORE_SHA,'E_ENGINE','exact existing V44 file provider core')
    a0=rawsha(args.package);l0=rawsha(args.library_lock);app=read_json(args.package);lock=read_json(args.library_lock)
    args.locked_source,args.locked_provenance=fs.formation(app,args.package_entry,lock,args.library_dir)
    need(rawsha(args.package)==a0 and rawsha(args.library_lock)==l0,'E_STALE','package/lock changed during exact formation')
    args.edit_profile=f.PROFILE;args.core=core;args.core_sha256=f.CORE_SHA
def query(s,req):
    rel=req.get('relation');base={'ok':True,'program':pin(s)}
    if rel=='standard-project':
        w,pr,oo,ds=fs.definitions(s['source']);return {**base,'transport_source_sha256':sha(fs.bundle(w)),'definition_count':len(ds),'import_count':sum(o['section']=='imports'for o in oo.values()),'port_count':len(pr['live']),'stable_node_count':len(s['relation_report']['identity_registry']['live']),'library_lock_provenance':copy.deepcopy(s['relation_report']['library_lock_provenance']),'file_execution_scope_sha256':s['gate']['file_execution_scope_sha256']}
    if rel in ('standard-definition','standard-ports'):
        d=fs.all_raw(s['source']);fid=req['definition_id'];need(fid in d,'E_REFERENCE','exact declared definition/import')
        if rel=='standard-definition':return {**base,'definition_id':fid,'definition_sha256':sha(d[fid]),'source_object':d[fid]}
        return {**base,'ports':[{'port_identity':i,**d[fid]['ports'][i]}for i in d[fid]['port_display_order']]}
    reg=s['relation_report']['identity_registry']
    if rel=='node-list':
        fid=req['definition_id'];defs=fs.all_raw(s['source']);need(fid in defs,'E_REFERENCE','exact declared definition');nodes=[{'node_id':i,**v,'node_sha':sha(at(defs[fid],v['path']))}for i,v in reg['live'].items()if v['definition_id']==fid]
        out={**base,'nodes':nodes};need(len(canon(out))<=req.get('max_bytes',65536),'E_BUDGET','bounded node list');return out
    if rel=='node':
        i=req['node_id'];v=fs.direct.tn.resolve(reg,i);x=at(fs.all_raw(s['source'])[v['definition_id']],v['path']);return {**base,'node':{'node_id':i,**v,'node_sha':sha(x),'value':x}}
    raise Error('E_TARGET_UNSUPPORTED','file-scope indexed/Studio/flow/test root query not independently implemented')
def input_bytes(path):
    fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and st.st_size<=f.LIMIT,'E_RESOURCE','bounded authorized regular input (no final symlink)')
        with os.fdopen(fd,'rb',closefd=False)as h:b=h.read(f.LIMIT+1)
        st2=os.fstat(fd);need(len(b)<=f.LIMIT and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(st2.st_dev,st2.st_ino,st2.st_size,st2.st_mtime_ns,st2.st_ctime_ns),'E_STALE','authorized input changed during snapshot')
        return b
    finally:os.close(fd)
def run_live(engine,s,args,data):
    scope=engine.policy.execution;grant=scope['grant'];read=fs.INPUT in fs.MODES[grant];write=fs.OUTPUT in fs.MODES[grant]
    need(args.allow_host==[grant] and (args.stdlib_input is not None)==read and (args.stdlib_output is not None)==write,'E_FFI_DENIED','explicit exact separate file grant and endpoint required per run')
    need(args.mode=='interpreted'and not args.scheduler and not getattr(args,'refine_roles',False) and not any(getattr(args,k,None)is not None for k in ('root','checked_evidence','evidence_dir','trace_limit','heap_objects','max_frames','quantum','until','max_turns','cells','post','cancel','sqlite_input','sqlite_output','approved_target','branch_evidence','causal_evidence','target_case','target_occurrence','approved_target_sha256','branch_evidence_sha256','trace_evidence','trace_evidence_sha256','repair_roles','repair_roles_sha256','context_goal_store','connection_gate')),'E_SCOPE','exact synchronous file scope only')
    # Input is independently authorized by explicit caller path. Do not read
    # until grant and argument case match. Snapshot bounded exact bytes once.
    candidates=[c for c in engine.policy.doc['cases']if c['args']==data and args.entry in (None,c['entry'])]
    need(candidates,'E_POLICY','invocation args/entry not in independent finite file scope')
    try:inp=input_bytes(args.stdlib_input)if read else None
    except OSError as e:raise Error('E_IO','explicit input endpoint failed: '+str(e))from e
    cs=[c for c in candidates if f.bytes_field(scope['cases'][c['id']]['input_hex'])==inp]
    need(len(cs)==1,'E_POLICY','authorized live input bytes do not identify one exact independent case')
    c=cs[0];row=scope['cases'][c['id']];need(args.budget in (None,row['budget']),'E_POLICY','explicit budget must equal independently approved bound')
    # Re-run fresh full business/file gate on private fixtures before actual
    # authorized live provider invocation; no user path is passed to Gate.
    p=engine.prepare(s['source'],s['revision']);g=engine.verify(s['source'],p);need(p['check']['checked_ir_sha256']==s['gate']['checked']['checked_ir_sha256'],'E_PIN','accepted source/Gate differs')
    with tempfile.TemporaryDirectory(prefix='standard-file-run-')as td:
        d=Path(td);arg=d/'args.json';arg.write_bytes(canon(data));opt=['--args-file',arg,'--budget',row['budget'],'--allow-host',grant]
        if read:
            q=d/'input';q.write_bytes(inp);opt+=['--stdlib-input',q]
        if write:opt+=['--stdlib-output',args.stdlib_output]
        x=engine.command(engine.lower(s['source']),s['revision'],'run',*opt)
    observed=x.get('atomic_output',x.get('readonly_input'));expected=next(z for z in g['cases']if z['id']==c['id'])['actual'];need(x['value']==c['expected']and x['checked_ir_sha256']==p['check']['checked_ir_sha256']and x['steps']==expected['steps']and observed==expected.get('atomic_output',expected.get('readonly_input')),'E_VALIDATOR','live deterministic exact-case receipt differs; no general external rollback promised')
    verified_output=None
    if write and row['output_hex'] is not None:
        # Verify the caller's actually published file. Do not remove a path
        # possibly replaced by another process if verification fails.
        try:published=input_bytes(args.stdlib_output)
        except OSError as e:raise Error('E_IO','already published output could not be rechecked: '+str(e))from e
        need(published==f.bytes_field(row['output_hex']),'E_VALIDATOR','already published output differs or was concurrently changed; not automatically removed')
        verified_output=f.h(published)
    return {'ok':True,'program':pin(s),'standard':metadata(),'engine':{'mode':'actual_bind_file_scope','sha256':engine.core_sha},'core':x,'live_output_sha256':verified_output,'file_case':c['id'],'file_execution_scope_sha256':sha(scope),'fresh_gate_case_count':len(g['cases']),'source_projection':{'authority_source_sha256':sha(s['source']),'transport_source_sha256':p['transport_source_sha256']},'live_grant_source':'explicit invocation only','input_snapshot_sha256':None if inp is None else f.h(inp),'expected_output_sha256':None if row['output_hex']is None else f.h(bytes.fromhex(row['output_hex']))},0
def dispatch(args,*,Workspace,exact_config,read_json,parse,publish_files):
    workspace=getattr(args,'workspace',None)
    if workspace is None:return None
    c=exact_config(workspace)
    if c.get('edit_profile')!=f.PROFILE:return None
    need(c.get('core_sha256')==f.CORE_SHA and getattr(args,'pin',None)is not None,'E_PIN','exact accepted file standard core and ProgramPin')
    is_project=args.command=='project'and getattr(args,'project_action',None)=='standard'
    if args.command=='project' and not is_project:
        from standard_capabilities import is_discovery
        if is_discovery(args):return None # same original project standard read-only alias below
    need(is_project or getattr(args,'standard',None)=='bind-0.1','E_SCOPE','explicit bind-0.1 file scope workspace required')
    need(not getattr(args,'core_explicit',False)and not getattr(args,'core_sha256',None)and not getattr(args,'language_profile',None),'E_INPUT','no core/profile override')
    if args.command in ('preview','commit','read'):return None # same existing Project/CAS path
    need(args.command in ('check','run','compile','query')or is_project,'E_TARGET_UNSUPPORTED','file scope supports standard read/check/run/compile/query/leaf edits; separate effects or roots unsupported')
    w=Workspace(c,write=False) if is_project else Workspace(c)
    try:
        p=read_json(args.pin);s=w.read(p,getattr(args,'historical',False));eng=w.impl.engine
        if is_project:
            from standard_capabilities import current,pack
            q=query(s,{'relation':'standard-project'});cap=current(args,w,s,p,q,query,sha,need)
            return pack(args,{'ok':True,'program':p,'standard':metadata(),'project':q,'capabilities':cap,'implementation':{'internal_adapter':f.PROFILE,'core_sha256':eng.core_sha,'approved_spec_sha256':eng.policy.hash,'checked_ir_sha256':s['gate']['checked']['checked_ir_sha256'],'finite_case_count':len(s['gate']['cases']),'fresh_execution':False}}),0
        if args.command=='query':
            need(not any(getattr(args,k,None)for k in ('root','checked_evidence','flow_output','diagram_output','analysis_output','branch_evidence','trace_evidence','evidence_dir','approved_target','causal_evidence','core','core_sha256','connection_gate','context_goal_store')),'E_QUERY','exact file standard query only');req=parse(args.request)if args.request else {}
            out=query(s,req);need(len(canon(out))<=req.get('max_bytes',65536),'E_BUDGET','bounded query response');return out,0
        if args.command=='run':
            data=read_json(args.args_file)if args.args_file else parse(args.args)if args.args else {}
            return run_live(eng,s,args,data)
        if args.command=='check':
            need(not any(getattr(args,k,None)for k in ('entry','root','checked_evidence')),'E_SCOPE','exact accepted root check only')
            q=eng.prepare(s['source'],s['revision']);need(q['check']['checked_ir_sha256']==s['gate']['checked']['checked_ir_sha256'],'E_PIN','accepted checked source differs')
            return {'ok':True,'program':p,'standard':metadata(),'core':q['check'],'source_projection':q['projection'],'live_grant_source':'none'},0
        need(args.target in (None,'x86_64','amd64')and args.emit in (None,'shared-native-executable')and not args.native_resource_report and all(getattr(args,k,None)is None for k in ('root','checked_evidence','executable_fuel','native_max_frames')),'E_TARGET_UNSUPPORTED','existing exact Linux AMD64 file executable only')
        q=eng.prepare(s['source'],s['revision'])
        with tempfile.TemporaryDirectory(prefix='standard-file-native-')as td:
            elf=Path(td)/'app.elf';g=eng.verify(s['source'],q,artifact=elf);eh=file_sha(elf);need(eh==g['file_gate_evidence']['elf_sha256']and q['check']['checked_ir_sha256']==s['gate']['checked']['checked_ir_sha256']and w.read(p,getattr(args,'historical',False))==s,'E_PIN','exact freshly verified native artifact or source changed')
            out=args.output.absolute();manifest=args.manifest.absolute()if args.manifest else Path(str(out)+'.manifest.json')
            receipt={'schema':'bind-standard-file-native-v1','program':p,'artifact_sha256':eh,'checked_ir_sha256':q['check']['checked_ir_sha256'],'transport_source_sha256':q['transport_source_sha256'],'approved_spec_sha256':eng.policy.hash,'file_execution_scope_sha256':sha(eng.policy.execution),'native_case_receipts':g['cases'],'file_gate_evidence':g['file_gate_evidence'],'scope':'finite independent case evidence, standalone ELF still needs explicit runtime host grant; standalone arbitrary inputs are not independently approved','build_time_grants':[]}
            publish_files([(out,elf.read_bytes(),0o755),(manifest,canon(receipt)+b'\n')]);return {'ok':True,'program':p,'standard':metadata(),'artifact':str(out),'artifact_sha256':eh,'manifest':str(manifest),'manifest_sha256':file_sha(manifest),'checked_ir_sha256':q['check']['checked_ir_sha256'],'native_case_count':len(g['cases']),'approved_spec_sha256':eng.policy.hash},0
    finally:w.close()
