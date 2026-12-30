"""Explicit CLI boundary for exact private closed-capture signature candidate."""
import os,stat
from flat_profile import need,sha,file_sha
import standard_closed_capture_retirement_project as project
from standard_closed_capture_retirement_project import Engine,Profile,query
from standard_local_closed_project import MAX_RESULT
def invoke_core(args,program,source,ws,*,read_json,parse,core_default):
    eng=ws.impl.engine
    need(type(eng)is Engine and args.command in ('check','run'),'E_SCOPE','ordinary local data check/run only')
    need((args.core==core_default and args.core_sha256 is None)or(args.core.resolve()==eng.core and args.core_sha256==eng.core_sha),'E_ENGINE','exact accepted local closed core')
    need(not args.root and not args.checked_evidence and not getattr(args,'evidence_dir',None),'E_SCOPE','no alternate checked or evidence input')
    snap=ws.read(program,args.historical);p=eng.prepare(source,program['revision'])
    need(sha(source)==program['source_sha256'] and p['proof']==snap['gate']['local_closed_data_proof'] and p['check']==snap['gate']['checked'] and args.entry in (None,p['proof']['root']),'E_PIN','same accepted root and exact checked proof')
    if args.command=='run':
        need(args.mode=='interpreted' and not args.scheduler and not args.allow_host and not any(getattr(args,k,None)is not None for k in ('directory_path','directory_max_entries','stdlib_input','stdlib_output','stdlib_first','stdlib_second','file_case','listen_max_requests','listen_port','listen_timeout_ms','listen_max_request','listen_max_response','loopback_port','loopback_timeout_ms','loopback_max_response','sqlite_input','sqlite_output','budget','heap_objects','max_frames','quantum','until','max_turns','trace_limit','cells','post','cancel','approved_target','approved_target_sha256','target_case','target_occurrence','branch_evidence','branch_evidence_sha256','causal_evidence','causal_evidence_sha256')) and not getattr(args,'refine_roles',False),'E_SCOPE','fixed bounded local data interpreted run only, no other execution options')
        if args.args_file:
            try:handle=os.open(args.args_file,os.O_PATH|os.O_CLOEXEC|os.O_NOFOLLOW)
            except OSError as exc:raise Error('E_SCOPE','exact bounded regular argument file required')from exc
            try:
                first=os.fstat(handle);need(stat.S_ISREG(first.st_mode) and 0<=first.st_size<=MAX_RESULT,'E_SCOPE','exact bounded regular argument file required')
                fd=os.open('/proc/self/fd/'+str(handle),os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
                try:
                    a=os.fstat(fd)
                    key=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
                    need(key(a)==key(first),'E_SCOPE','argument file identity changed')
                    with os.fdopen(fd,'rb',closefd=False)as f:raw=f.read(MAX_RESULT+1)
                    need(key(os.fstat(fd))==key(a) and len(raw)==a.st_size and b'\0'not in raw,'E_SCOPE','argument file changed or exceeded bounds')
                finally:os.close(fd)
            finally:os.close(handle)
        else:raw=(args.args if args.args is not None else '{}').encode('utf8')
        need(len(raw)<=MAX_RESULT,'E_TYPE','bounded raw closed data arguments')
        data=parse(raw)
        x,independent=eng.observe(source,p,data)
    else:x=p['check'];independent=p['independent']
    return {'ok':True,'program':program,'engine':{'mode':'actual_local_closed_data_vm' if args.command=='run' else 'actual_local_closed_data_check','sha256':eng.core_sha},'core':x,'actual_independent_ir':independent,'local_closed_data_proof':p['proof'],'source_profile':ws.c['edit_profile'],'source_projection':{'authority_source_sha256':sha(source),'transport_source_sha256':sha(p['transport']),'mode':'exact_direct_ordinary_local_closed_data_lowering'}},0

def capabilities(args,w,s,pin,q):
    import standard_capabilities as c
    import standard_entry as se
    need(type(w.impl.profile)is Profile and w.c['local_closed_data_engine_sha256']==file_sha(project.__file__) and s['gate']['local_closed_data_proof']['source_sha256']==pin['source_sha256'],'E_PIN','exact local closed editor scope')
    supported={'accepted_source_metadata':(c.READ,'原权威与独立门禁验证读取'),
               'stable_identity_navigation':(c.READ,'稳定对象和参数定位；不改变已锁依赖'),
               'fresh_check':(c.GATE,'实际重新核验有限封闭可调用目标、捕获与原独立案例'),
               'interpreted_execution':(c.GATE,'单根具体数据，原解释与独立IR一致，无宿主权限'),
               'leaf_edit':(c.GATE,'仅自有静态标量叶或明确浅层i64 add/sub；原封闭证明和独立Gate/CAS，非通用编辑'),
               'signature_delete':(c.GATE,'仅实际闭包按值i64显式退役；原有别名、接口及顺序不变，原Gate/CAS'),
               'signature_add':(c.GATE,'已有私有函数明确新增i64参数，每个实际闭包构造逐一明确按值捕获；不改变对外可调用接口，原独立Gate/CAS'),
               'native_compile':(c.GATE,'仅已核验闭集原生，固定实际当前revision，原独立Gate和原生案例全通过才发布')}
    rows=[]
    for k,label in c.FEATURE_LABELS.items():
        status,note=supported.get(k,(c.ABSENT,'当前精确闭集编辑工程未核验该工具范围；未核验的编辑及依赖升级不支持，不自动迁移。'))
        row={'id':k,'label_zh':label,'status':status,'note_zh':note}
        if k=='native_compile':row.update(original_route='bind compile --standard bind-0.1',required_explicit_inputs=['exact current ProgramPin','new executable path','original fresh Gate'])
        if k=='signature_delete':row.update(original_route='standard-signature-delete-draft / standard_signature_delete_v1',required_explicit_inputs=['exact live PortID and definition sha','explicit existing direct/capture removals','all surviving body reference replacements','original preview token'])
        if k=='signature_add':row.update(original_route='standard-signature-draft / standard_signature_add_v1',required_explicit_inputs=['exact DefID and definition sha','explicit new PortID display position','explicit binding at every closure/call site','original preview token'])
        if k=='leaf_edit':row.update(original_route='standard_replace_leaf_v1 / standard_replace_node_v1',required_explicit_inputs=['exact NodeID','old node sha','explicit scalar replacement','original preview token'])
        rows.append(row)
    return {'schema':c.SCHEMA,'standard_id':se.STANDARD,'normative_sha256':se.NORMATIVE_SHA256,'standard_note_zh':'仅Bind 0.1，内部工程实现不是新语言版本。','selected_program':pin,'engineering_scope':w.c['edit_profile'],'compatibility_route':'exact_ordinary_local_closed_capture_retirement_no_migration','capability_query_read_only':True,'engine_pins_sha256':sha(w.impl.engine.pins),'finite_case_count':len(s['gate']['cases']),'authorization_granted':False,'automatic_migration':False,'scope':c.SCOPE,'features':rows}
