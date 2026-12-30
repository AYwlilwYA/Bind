"""Existing ordinary multi-root check/run; concrete data native not admitted."""
from experiments.object_view import need,sha
PROFILE="standard-0.1-workbench-direct-multi-entry-exported"

def invoke(args,*,Workspace,exact_config,read_json,parse):
    c=exact_config(args.workspace)
    need(c.get('edit_profile')==PROFILE and c.get('multi_data_root_sha256') is not None and args.pin is not None,'E_PIN','explicit accepted concrete data-root authority and Pin')
    w=Workspace(c,write=False)
    try:
        import standard_multi_data_project as data
        p=read_json(args.pin);s=w.read(p,getattr(args,'historical',False));eng=w.impl.engine;g=s['gate']
        need(type(w.impl.profile)is data.Profile and type(eng)is data.Engine and eng.pins.get('multi_data_root_editor')==c['multi_data_root_sha256'],'E_ENGINE','exact accepted concrete multi-data editor')
        if args.command in ('compile','compile-large-workspace'):
            need(False,'E_TARGET_UNSUPPORTED','concrete multi-data root native ABI/link route not independently admitted; no fallback or output')
        need(args.command in ('check','run')and not args.core_explicit and not any(getattr(args,k,None)for k in ('language_profile','core_sha256','root','checked_evidence','package_entry','library_lock','library_dir')),'E_PIN','exact accepted multi-entry ProgramPin, no alternate core/root/evidence')
        _,primary,common,tt=data.transports(s['source'],w.impl.policy)
        if args.command=='run':
            need(args.mode=='interpreted' and not args.scheduler and not args.allow_host and not getattr(args,'refine_roles',False) and not any(getattr(args,k,None)is not None for k in ('stdlib_input','stdlib_output','sqlite_input','sqlite_output','budget','heap_objects','max_frames','quantum','until','max_turns','trace_limit','cells','post','cancel','evidence_dir','approved_target','approved_target_sha256','target_case','target_occurrence','causal_evidence','causal_evidence_sha256','branch_evidence','branch_evidence_sha256','directory_path','directory_max_entries','file_case','stdlib_first','stdlib_second','listen_port','listen_timeout_ms','listen_max_request','listen_max_response','listen_max_requests','loopback_port','loopback_timeout_ms','loopback_max_response')),'E_TARGET_UNSUPPORTED','pure interpreted concrete root with fixed budget; no host/scheduler/tracing grants')
            f=args.entry or primary;need(f in tt,'E_SCOPE','only explicitly admitted application entrypoints')
            a=read_json(args.args_file)if args.args_file else parse(args.args)if args.args else {}
            x=eng.call(tt[f],p['revision'],'run',args=a,require_ok=False);ck=g['multi_entry']['entries'][f]['checked']
            if x.get('ok'):need(x['checked_ir_sha256']==ck['checked_ir_sha256'] and x['resolved_graph_sha256']==ck['resolved_graph_sha256'],'E_PIN','actual admitted data root checked graph differs')
            return {'ok':x['ok'],'program':p,'engine':{'mode':'actual_bind_core','sha256':eng.core_sha},'core':x,'entry':f,'source_profile':c['edit_profile'],'transport_source_sha256':sha(tt[f]),'not_all_inputs_proved':True},0 if x['ok']else 1
        prepared=eng.prepare(s['source'],p['revision'])
        need(prepared['projection']==g['projection'],'E_PIN','fresh multi-entry checked graph differs from admitted source')
        f=args.entry;need(f is None or f in tt,'E_SCOPE','only admitted application entrypoints')
        r={k:v['check']for k,v in prepared['entries'].items()}
        return {'ok':True,'program':p,'entries':{f:r[f]}if f else r,'entry':f,'core':r[f or primary],'not_all_inputs_proved':True,'fresh_per_entry_check':True},0
    finally:w.close()
