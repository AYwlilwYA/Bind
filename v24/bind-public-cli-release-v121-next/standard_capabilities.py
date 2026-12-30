"""Unified read-only capability discovery for the one frozen Bind 0.1 standard.

Availability is an exact accepted-engine route and (where possible) an
actual read-only relation probe, NEVER a permission, target proof, migration,
new program, or blanket statement about arbitrary source.
"""
from pathlib import Path
import argparse,hashlib,sys,importlib,json,ast,os,platform,subprocess
import standard_entry as se
SCHEMA='bind-standard-accepted-capabilities-v1'
READ='available_read_only'
GATE='requires_explicit_request_and_original_gate'
INPUT='requires_explicit_independent_inputs_or_cache'
GRANT='requires_explicit_per_invocation_authorization'
ABSENT='not_admitted_for_selected_engine_scope'
MISSING='not_available_required_installation_components'
HIST='not_verified_for_exact_historical_engine'
SCOPE='exact_accepted_engine_routes_and_read_only_probes_not_permissions_or_all_input_proof'

def raw(module):
    return hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()

def routes(parser):
    return tuple(sorted({k for a in parser._actions if isinstance(a,argparse._SubParsersAction) for k in a.choices}))

def is_discovery(a):
    if getattr(a,'command','project')!='project':return False
    return a.project_action=='standard' or a.project_action=='doctor' and (getattr(a,'workspace',None) is not None or getattr(a,'pin',None) is not None or getattr(a,'historical',False)) or a.project_action=='inspect' and getattr(a,'capabilities',False)

def validate_discovery(a,need):
    need(getattr(a,'workspace',None) is not None and getattr(a,'pin',None)is not None,'E_INPUT','Capability discovery needs the explicit accepted workspace and exact ProgramPin')
    if a.project_action=='doctor':
        need(not getattr(a,'test_native',None),'E_INPUT','Workspace capability discovery is read-only; use standalone doctor --test-native separately')
    if a.project_action=='inspect':
        names=('definition','index_relation','references','nodes','role_id','field_id','owner_port_id','owner_return_def_id','package_coordinate','lock_revision','port_id','block_id','node_id','cross_source_coordinate','copy_audit_sha','constraint_id','index_context_sha256','graph_edit_revision','library_lock','library_dir','package_entry','offset')
        need(not any(getattr(a,k,None)for k in names)and a.max_bytes==8192 and a.limit==4,'E_INPUT','Capability card uses its fixed bounded schema; no other inspection selectors/pagination')
def original_standard_argv(a,need):
    validate_discovery(a,need)
    return ['project','standard','--workspace',str(a.workspace),'--pin',str(a.pin),*(['--historical']if getattr(a,'historical',False)else[])]
def only(a):return a.project_action!='standard' or bool(getattr(a,'capabilities_only',False))
def pack(a,x):
    if not only(a):return x
    return {k:v for k,v in x.items()if k in ('ok','program','standard','implementation','capabilities','historical_engine_dispatch','engine_locator_relocation')}

def historical(a,result,need):
    x,rc=result
    if rc or not x.get('ok'):return x,rc
    if 'capabilities'in x:return pack(a,x),rc # same current Engine locator-only relocation
    h=x.get('historical_engine_dispatch',{});impl=x.get('implementation',{});std=x.get('standard',{})
    need(h.get('full_historical_project_head_verified')is True and h.get('workspace_migrated')is False and std.get('id')==se.STANDARD and std.get('normative_sha256')==se.NORMATIVE_SHA256 and x.get('program')is not None,'E_HISTORY_ENGINE','Exact original historical standard receipt required; no modern scope inference')
    rows=[{'id':'accepted_source_metadata','label_zh':'原工程信息','status':READ,'evidence':{'original_historical_release':h['release'],'verified_engine_pins_sha256':h['complete_engine_pins_sha256']},'note_zh':'原引擎已验证读取；标准仍是 Bind 0.1。'}]
    for k,label in FEATURE_LABELS.items():
        if k=='accepted_source_metadata':continue
        rows.append({'id':k,'label_zh':label,'status':HIST,'note_zh':'本次仅验证原历史工程读取；其他工具必须由该原引擎独立验证，绝不套用新版能力。'})
    x['capabilities']={'schema':SCHEMA,'standard_id':se.STANDARD,'normative_sha256':se.NORMATIVE_SHA256,'standard_note_zh':'只有 Bind 0.1；历史引擎编号及内部工程范围不是语言版本。','selected_program':x['program'],'engineering_scope':impl.get('internal_adapter'),'compatibility_route':'exact_historical_engine_verified_no_migration','historical_engine_release':h['release'],'selected_pin_read_only':True if getattr(a,'historical',False)else None,'capability_query_read_only':True,'engine_pins_sha256':h['complete_engine_pins_sha256'],'finite_case_count':impl.get('finite_case_count'),'authorization_granted':False,'automatic_migration':False,'scope':SCOPE,'features':rows}
    return pack(a,x),rc

FEATURE_LABELS={
'accepted_source_metadata':'原工程信息','stable_identity_navigation':'对象/函数/参数查找','fresh_check':'重新静态检查','interpreted_execution':'解释执行','native_compile':'原生编译','direct_scalar_native':'限定标量原生编译','leaf_edit':'局部修改','typed_integer_literal_edit':'同一固定宽度整数常量修改','signature_add':'新增函数参数','signature_delete':'删除函数参数','statement_edit':'插入/删除语句','private_definition_lifecycle':'新增/退役私有定义','original_definition_migration':'原有私有定义迁移','independent_definition_clone':'独立复制私有函数并选择调用点','private_definition_move':'保留身份移动私有函数至另一模块','local_graph_clipboard':'同工程复制粘贴','complete_control_clipboard':'完整控制结构复制','cross_project_clipboard':'跨工程复制粘贴','graph_move':'稳定节点移动','port_display_reorder':'参数展示顺序调整','graph_edit_index':'图移动/展示历史索引','static_signature_index':'静态参数历史索引','copy_provenance_index':'复制来源索引','cross_copy_index':'跨工程复制来源索引','authenticated_context_index':'局部代码认证索引','graphical_preview':'图形编辑静态预览','multi_root_execution':'多批准入口运行','locked_dependency_upgrade':'锁定依赖版本显式升级','closed_callable_lifecycle':'封闭可调用接口演化','goal_workflow':'独立目标流程核对','goal_draft_wizard':'独立目标草案向导','finite_branch_coverage':'有限实际分支覆盖','multi_root_goal_draft':'多入口独立目标草案','multi_root_goal_analysis':'多入口目标核对与修复草案','connection_goal_repair':'独立目标连接修复候选','connection_goal_context':'独立目标局部发生上下文','general_external_host':'任意外部库/宿主访问','universal_business_proof':'所有输入业务正确性证明'}
# The direct emitter's original owner stays compile_direct. Parse only
# literal original pin dictionaries (no evaluation of CLI Python).
SCALAR_NATIVE_COMPONENTS=(
 'bind-freestanding-i386-probe/src/i386.py',
 'bind-freestanding-i386-probe/src/x86_64.py',
 'bind-machine-core-probe/src/typed32.py',
 'bind-machine-core-probe/src/x86_operands.py',
 'bind-native-mixed-next/src/direct_mixed.py',
 'bind-native-mixed-next/src/mixed_admission.py',
 'bind-native-mixed-next/src/mixed_numeric.py',
 'bind-native-mixed-next/src/link_executable.py',
 'bind-native-scalar-next/src/abi64.py',
 'bind-native-scalar-next/src/direct_typed.py',
 'bind-native-scalar-next/src/typed_admission.py',
)
SCALAR_LOOP_COMPONENT='bind-native-mixed-loop-v82/src/direct_mixed_loop.py'
def scalar_native_pins(entry,include_loop=False):
    source_bytes=entry.read_bytes();tree=ast.parse(source_bytes.decode('utf-8'));f=[x for x in tree.body if isinstance(x,ast.FunctionDef)and x.name=='compile_direct']
    if len(f)!=1:raise ValueError('exact original compile_direct absent')
    pins={}
    for x in f[0].body:
        if isinstance(x,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='admitted_native'for t in x.targets):
            if pins:raise ValueError('duplicate original admitted-native map')
            pins.update(ast.literal_eval(x.value))
        elif isinstance(x,ast.Expr)and isinstance(x.value,ast.Call)and isinstance(x.value.func,ast.Attribute)and isinstance(x.value.func.value,ast.Name)and x.value.func.value.id=='admitted_native'and x.value.func.attr=='update':
            if len(x.value.args)!=1 or x.value.keywords:raise ValueError('unexpected original pin update')
            z=ast.literal_eval(x.value.args[0])
            if set(z)&set(pins):raise ValueError('duplicate original component pins')
            pins.update(z)
    selected={k:pins[k]for k in SCALAR_NATIVE_COMPONENTS+((SCALAR_LOOP_COMPONENT,)if include_loop else ())}
    if not all(isinstance(v,str)and len(v)==64 and all(c in '0123456789abcdef'for c in v)for v in selected.values()):raise ValueError('invalid original component pin')
    return selected,hashlib.sha256(source_bytes).hexdigest()

def scalar_native_probe(w,s,root,entry,asset,sha,need):
    g=s['gate'];ck=g['checked'];profile=w.c['edit_profile'];eng=w.impl.engine
    # This explicitly narrow route is the actual tested direct-large
    # starter example. Other profiles retain original compilation tools.
    original=sys.modules.get('standard_direct_large')
    exact_direct=original is not None and type(w.impl.profile)is original.DirectProfile
    if w.c.get('typed_literal_editor_sha256') is not None:
        from standard_typed_literal_project import exact_current
        exact_direct=exact_current(w.impl.profile,w.c)
    if profile!=se.DIRECT_LARGE or not exact_direct or type(eng)is not original.Engine or s['source']['role_scope'] or s['source']['types'] or getattr(eng.policy,'execution',None)is not None or ck.get('admission_profile')!='source_checked_then_independently_verified_mixed_scalar_ir':
        return ABSENT,{'scope':'exact_role_free_direct_large_mixed_scalar_admission_only','stored_admission_profile':ck.get('admission_profile'),'fresh_translation_check':False}
    if platform.system()!='Linux'or platform.machine()!='x86_64':
        return MISSING,{'scope':'exact_linux_amd64_target_only','fresh_translation_check':False}
    try:pins,entry_sha=scalar_native_pins(entry)
    except (OSError,ValueError,KeyError,SyntaxError,TypeError):
        return MISSING,{'scope':'exact_original_compiler_component_pins_unavailable','fresh_translation_check':False}
    missing=[k for k,v in pins.items()if not asset(k,v)]
    tools=all((Path('/usr/bin')/n).is_file()and os.access(Path('/usr/bin')/n,os.X_OK)for n in ('as','ld'))
    evidence={'scope':'exact_fixed_entry_linux_amd64_mixed_scalar_source_components_static_preflight_not_native_execution','original_component_pins_sha256':sha(pins),'original_cli_sha256':entry_sha,'missing_or_changed_component_paths':missing,'gnu_as_ld_available':tools,'fresh_translation_check':False}
    if missing or not tools:return MISSING,evidence
    # Fresh translation only, never program run or native artifact. Bind
    # exact checked wire to the original accepted Gate before verifier use.
    transport=eng.lower(s['source']);rev=s['revision'];sh=sha(transport);tr=eng.call(transport,rev,'translate');ir=tr.get('ir')
    need(tr.get('ok')is True and tr.get('independent_transport_verified')is True and tr.get('checked_ir_serializable')is True and isinstance(ir,dict)and tr.get('revision')==rev and tr.get('source_sha256')==sh==g['transport_source_sha256']==ck['source_sha256'] and sha(ir)==tr.get('checked_ir_sha256')==ck['checked_ir_sha256']and tr.get('resolved_graph_sha256')==ck['resolved_graph_sha256']and tr.get('entry')==ck['entry']and sha(tr)==g['projection']['actual_translate_receipt_sha256'],'E_PIN','exact original accepted scalar translation evidence differs')
    evidence.update(fresh_translation_check=True,actual_checked_wire_schema=ir.get('schema'),checked_ir_sha256=ck['checked_ir_sha256'],transport_source_sha256=sh,translation_receipt_sha256=sha(tr))
    if ir.get('schema')!=4:return ABSENT,evidence
    from flat_profile import canon
    raw_ir=canon(ir)
    if len(raw_ir)>4*1024*1024:return ABSENT,{**evidence,'original_static_verifier_status':'bounded_IR_refused'}
    # Isolate exact original static verifier imports. No emitter/linker
    # execution and no program/source evaluation.
    script="""import sys,json
from pathlib import Path
r=Path(sys.argv[1]);sys.path.insert(0,str(r/'bind-native-scalar-next/src'));sys.path.insert(0,str(r/'bind-native-mixed-next/src'))
from mixed_admission import decode_checked_ir,Reject
try:
 p,(_,peaks,bound)=decode_checked_ir(sys.stdin.buffer.read(4*1024*1024+1),'amd64')
 print(json.dumps({'ok':True,'schema':p['schema'],'function_count':len(p['functions']),'static_stack_bytes':bound}))
except (Reject,ValueError,KeyError,TypeError):
 print(json.dumps({'ok':False,'code':'E_TYPED_IR'}))
"""
    try:
        q=subprocess.run([sys.executable,'-I','-B','-c',script,str(root)],input=raw_ir,capture_output=True,timeout=15)
        z=json.loads(q.stdout)
    except (OSError,ValueError,subprocess.TimeoutExpired):return MISSING,{**evidence,'original_static_verifier_status':'unavailable_or_timeout'}
    if q.returncode or z.get('ok')is not True:return ABSENT,{**evidence,'original_static_verifier_status':'refused'}
    # Same original V82 selection for the nonrecursive verified schema4
    # fixed-entry scalar route. The old scalar verifier already refused
    # recursion; this adds no alternate admission or execution.
    loop_selected=any(i['op']in ('jump','jump_false')and i['a']<=i['pc']for f in ir['functions']for i in f['code'])
    evidence['loop_coalesced_emitter_required']=loop_selected
    if loop_selected:
        try:
            selected,actual_entry_sha=scalar_native_pins(entry,include_loop=True)
        except (OSError,ValueError,KeyError,SyntaxError,TypeError):
            return MISSING,{**evidence,'missing_or_changed_component_paths':[SCALAR_LOOP_COMPONENT],'original_static_verifier_status':'passed','loop_component_pin_available':False}
        need(actual_entry_sha==entry_sha,'E_PIN','exact original direct scalar CLI changed')
        pins=selected;missing=[k for k,v in pins.items()if not asset(k,v)]
        evidence.update(original_component_pins_sha256=sha(pins),missing_or_changed_component_paths=missing,loop_component_pin_available=True)
        if missing:return MISSING,{**evidence,'original_static_verifier_status':'passed'}
    need(z['schema']==4 and z['function_count']==len(ir['functions'])and hashlib.sha256(entry.read_bytes()).hexdigest()==entry_sha and all(hashlib.sha256((root/k).read_bytes()).hexdigest()==v for k,v in pins.items()),'E_PIN','exact original direct scalar verifier/component evidence differs')
    evidence.update(original_static_verifier_status='passed',static_stack_bytes=z['static_stack_bytes'],function_count=z['function_count'])
    return GATE,evidence

def current(a,w,s,pin,q,query,sha,need):
    profile=w.c['edit_profile'];g=s['gate'];eng=w.impl.engine;eng.verify_pins()
    # All pin maps, accepted ProgramPin and original independent Gate checked
    # by Workspace.read + original standard-project route; no claim on
    # arbitrary future edits or live endpoints.
    need(s['engine_pins']==eng.pins==g['pins'] and g['spec_sha']==eng.policy.hash and q['program']==pin and g['program_sha']==pin['source_sha256'] and g['status']=='tested' and q['transport_source_sha256']==g['transport_source_sha256']==g['checked']['source_sha256'],'E_PIN','Exact original accepted engine, source and independent Gate evidence required')
    mro={k.__module__ for k in type(w.impl.profile).__mro__};registered=set(getattr(a,'_capability_routes',()))
    proof={}
    # Project inspection is read-only. These are exact installed asset checks,
    # not a claim that a user's selected program compiles, no path disclosure.
    root=Path(se.__file__).resolve().parent.parent; entry=Path(se.__file__).resolve().parent/'bind'
    asset_cache={}
    def asset(relative,expected):
        k=(relative,expected)
        if k not in asset_cache:
            f=root/relative
            try:asset_cache[k]=f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest()==expected
            except OSError:asset_cache[k]=False
        return asset_cache[k]
    def index_install():
        base=entry.parent;mf=base/'PACK-MANIFEST.json';helper=base/'graph_index_v34.py'
        try:
            if mf.is_symlink()or mf.stat().st_size>64*1024*1024 or helper.is_symlink():return False
            rec=json.loads(mf.read_bytes())['files'][str(helper.relative_to(root))]
            return helper.stat().st_size==rec['bytes']and hashlib.sha256(helper.read_bytes()).hexdigest()==rec['sha256']
        except (OSError,ValueError,KeyError,TypeError):return False
    install_index=None
    def index_present():
        nonlocal install_index
        if install_index is None:install_index=index_install()
        return install_index
    def variant_observer_present():
        import typed_match_evidence as trace_meta
        return asset('bind-v60-variant-observer/bind-core-typed-match-flow',trace_meta.CORE_VARIANT)
    def component(name):
        if name in proof:return proof[name]
        if name not in mro:return None
        mod=sys.modules.get(name)
        if mod is None:return None
        h=raw(mod);ks=sorted(k for k,v in eng.pins.items()if v==h)
        if not ks:return None
        z={'verified_engine_component':name,'module_sha256':h,'accepted_engine_pin_keys':ks};proof[name]=z;return z
    source=s['source'];ordinary=not source.get('role_scope')and not source.get('types')and getattr(eng.policy,'execution',None)is None
    hist=bool(getattr(a,'historical',False)); writable=bool(w.c.get('writable'));head_edit=not hist and writable
    rows={}
    def add(id,status,note,why=None,original_route=None,inputs=()):
        z={'id':id,'label_zh':FEATURE_LABELS[id],'status':status,'note_zh':note}
        if why is not None:z['evidence']=why
        if original_route:z['original_route']=original_route
        if inputs:z['required_explicit_inputs']=list(inputs)
        rows[id]=z
    def route(cmd):return cmd in registered
    def probe(rel):
        try:
            x=query(s,{'relation':rel,'max_bytes':262144 if rel in ('standard-graph-edit-history','standard-signature-retirement-history','standard-cross-clipboard-history') else 65536})
            need(x.get('ok')is True and x.get('program')==pin,'E_PIN','exact original read relation result differs')
            return {'relation':rel,'status':'actual_read_probe_pass','receipt_sha256':sha(x)}
        except Exception as exc:
            cd=getattr(exc,'code',None)
            if cd is None:raise
            return {'relation':rel,'status':'response_bound_requires_narrower_query'if cd=='E_BUDGET'else'original_read_probe_refused','code':cd}
    def engine_feature(id,module,note,route_text,inputs=(),rel=None,allowed=True):
        e=component(module)
        if not e or not allowed:
            add(id,ABSENT,'此工程当前原引擎没有此精确操作入口；不得自动切换范围。',original_route=route_text);return
        if rel:
            z=probe(rel);e={**e,'original_read_probe':z}
            if z['status']=='original_read_probe_refused':
                add(id,ABSENT,'原只读查询未通过，不推断操作可用。',e,route_text);return
        add(id,GATE,note+(' 当前选择为历史或只读，不能提交；需明确当前可写版本。'if not head_edit else''),e,route_text,inputs)
    add('accepted_source_metadata',READ,'已读取并验证同一权威工程与原独立批准。',{'actual_read_probe':'standard-project','receipt_sha256':sha(q)},'bind project standard')
    add('stable_identity_navigation',READ,'查询精确 DefID/PortID/NodeID；不要用同名或同值猜身份。',{'verified_program_pin':pin,'original_standard_project_receipt_sha256':sha(q)},'bind query --standard bind-0.1',('exact identity/relation',))
    add('fresh_check',GATE if route('check')else ABSENT,'只读重新检查原工程；能力发现不运行程序或原完整业务Gate，限定标量的静态翻译探针另列。',{'registered_command':route('check')},'bind check --standard bind-0.1',('exact ProgramPin',))
    file=profile==se.FILE; virtual=profile in (se.VIRTUAL,se.ATOMIC);closed=profile in (se.CLOSED,se.RESULT_CLOSED,se.RESULT_LIFECYCLE,se.RESULT_PORT_LIFECYCLE)
    multi_edit=profile==getattr(se,'MULTI_EDIT',None) and component('standard_multi_edit')
    multi=profile in (se.MULTI,se.MULTI_EXPORTED) or bool(multi_edit)
    if file:
        add('interpreted_execution',GRANT,'每次运行必须显式授权限定文件端点及已批准匹配案例；当前未读取任何文件端点。',component('standard_file_project'),'bind run --standard bind-0.1',('exact case args','allow_host grant','explicit endpoints'))
    elif virtual or closed:
        add('interpreted_execution',INPUT,'仅原批准的有限执行范围；无外部或本机状态授权。',{'registered_command':route('run'),'stored_execution_scope_sha256':g.get('virtual_execution_scope_sha256',g.get('closed_callable_scope_sha256'))},'bind run --standard bind-0.1',('exact original scope and args',))
    else:add('interpreted_execution',GATE,'原工程解释运行；批准有限案例不等于所有输入正确。',{'registered_command':route('run')},'bind run --standard bind-0.1',('exact ProgramPin','args','explicit entry if multi-root'))
    import large_native_cli as native_meta
    native_kits={'exact_pure_link_kit_manifest':asset(native_meta.PURE_KIT,native_meta.PURE_KIT_SHA),'exact_typed_link_kit_manifest':asset(native_meta.TYPED_KIT,native_meta.TYPED_KIT_SHA)}
    scalar_status,scalar_proof=scalar_native_probe(w,s,root,entry,asset,sha,need)if route('compile')and route('compile-large-workspace')else(ABSENT,{'scope':'exact_original_scalar_route_not_registered'})
    add('direct_scalar_native',scalar_status,'限定原 schema4 固定入口标量，实际原编译器翻译及独立静态 verifier 核对通过；仍须原全部 Gate 和实际编译/链接、原生案例。'if scalar_status==GATE else'当前精确标量通路未通过安装或原工程范围核对；不能把 schema1/5、其他入口或未验子集当作标量原生。',scalar_proof,'bind compile-large-workspace',('new output path','exact ProgramPin','original fresh Gate','no --cache')if scalar_status==GATE else())
    if w.c.get('multi_data_root_sha256') is not None:
        # Static installed-route discovery only. Actual native still requires
        # complete fresh Gate, original linker checks, and real native cases.
        cli_dir=entry.parent.relative_to(root)
        data_native_assets={'exact_current_single_image_adapter':asset(str(cli_dir/'standard_multi_image.py'),'8e6fe3f2be9ee513fea4e6dee247760ce4b90ff700069d72ae100957ed41ca29'),'exact_schema5_union_linker':asset(str(cli_dir/'standard_multi_image_linker.py'),'fdedd0a1208af3092ecbde4d392176c39b94f8d762f2a1a5351cfd94c17f0f58'),'exact_multi_approved_root_driver':asset(str(cli_dir/'standard_multi_image_driver.cpp'),'7e55d41aa89ddc6f2f709d0c149e82a0a1d73e62e6deb88c35331b65c1dd99a1'),'exact_typed_project_compiler':asset('bind-v41-typed-project-native/component/typed_project256_build.py','2da506d9b293d76f89a69877b6d0df517bf6211de4755da412c92fd45b7b02bb')}
        root_checks=g['multi_entry']['entries'];homogeneous=bool(root_checks)and all(e['checked'].get('admission_profile')=='source_checked_then_independently_verified_v5' for e in root_checks.values())
        supported=route('compile')and native_kits['exact_typed_link_kit_manifest'] and all(data_native_assets.values()) and homogeneous and platform.system()=='Linux'and platform.machine()=='x86_64'
        add('native_compile',GATE if supported else ABSENT,'仅明确 --single-image，现有Linux AMD64原schema5路线；必须重新通过全部独立Gate、实际联合IR、原生、入口验证。默认原生目录和large仍拒绝。'if supported else'当前具体数据多入口的原单镜像安装或schema5条件不符，不能降级。',{'actual_stored_all_schema5_check_receipts':homogeneous,**native_kits,**data_native_assets},'bind compile --standard bind-0.1 --single-image',('exact ProgramPin','new executable path','original fresh all-root Gate')if supported else())
    elif virtual or closed:add('native_compile',ABSENT,'原入口明确拒绝该虚拟/封闭动态执行范围的原生编译，无降级或换引擎。',original_route='bind compile --standard bind-0.1')
    elif route('compile') and not any(native_kits.values()) and scalar_status==GATE:
        add('native_compile',GATE,'当前仅经核对的 schema4 固定标量入口可申请原 native 编译；完整链接原生 kit 未安装，不支持其他 schema 或通用原生。实际原 Gate 及链接仍必须通过。',{**native_kits,**scalar_proof},'bind compile-large-workspace',('exact ProgramPin','new output/manifest path','original fresh Gate','no --cache'))
    elif route('compile') and not any(native_kits.values()) and scalar_proof.get('original_static_verifier_status')=='refused':
        add('native_compile',ABSENT,'原固定标量 verifier 已拒绝此实际 schema4 工程；不是缺少标量组件。本安装没有核证其他原生路径，不推断递归或其他目标。',{**native_kits,**scalar_proof},'bind compile-large-workspace')
    elif route('compile') and not any(native_kits.values()):
        add('native_compile',MISSING,'当前安装没有完整链接原生工具包，此工程也未通过限定 schema4 标量通路核对。需要相应精确安装组件；不修改原哈希。',{**native_kits,'direct_scalar_status':scalar_status},'bind compile / compile-large-workspace',('exact verified native kit','corresponding original Gate'))
    elif route('compile'):
        add('native_compile',GATE,'仅实际现有 Linux AMD64 目标，须重新通过原独立 Gate、目标 ABI/工具链验证；不保证任意代码或混合单镜像。',{'stored_checked_ir_sha256':g['checked']['checked_ir_sha256'],'registered_command':True,**native_kits},'bind compile --standard bind-0.1',('new output path','exact ProgramPin','exact selected root if multi-root'))
    else:add('native_compile',ABSENT,'当前公开原生入口未注册。')
    direct=component('standard_direct_large') or component('direct_port_project')
    regular_base=profile in (se.DIRECT,se.DIRECT_LARGE,se.STATEMENT,se.DEFINITION,se.DEFINITION_MIGRATION,se.CLIPBOARD,se.CONTROL_CLIPBOARD,se.SIGNATURE_LIFECYCLE,se.GRAPH_MOVE,se.PROJECT_CLIPBOARD)
    if profile==getattr(se,'ROLE_CONTROL',None) and component('role_control_profile'):
        add('leaf_edit',GATE,'明确同一 nominal role-control 权威的稳定表达式叶替换；原预览、静态检查、独立 Gate 与 CAS，结构/签名/角色声明生命周期未开放。'+(' 历史或只读选择不能提交。'if not head_edit else''),component('role_control_profile'),'standard_replace_leaf_v1',('NodeID','old node sha','explicit leaf replacement','preview token'))
    elif direct and (regular_base or multi or profile in (se.LOCKED_DIRECT,se.LOCK_REVISION)) or file:
        add('leaf_edit',GATE,'现有精确节点及原指纹；编辑必须由原预览、检查、独立 Gate 和 CAS 接受。'+(' 历史或只读选择不能提交。'if not head_edit else''),direct or component('standard_file_project'),'standard_replace_leaf_v1',('NodeID','old node sha','explicit replacement','preview token'))
    else:add('leaf_edit',ABSENT,'此范围未独立确认一般叶改写入口；不得猜权限。')
    engine_feature('typed_integer_literal_edit','standard_typed_literal_project','相同原NodeID、位宽、signedness与明确位字符串；不猜类型，不截断，不改变原Gate/CAS。','standard_replace_leaf_v1',('exact NodeID and old literal sha','same canonical integer type','explicit exact-width lower-case hex bits','original preview token'),allowed=ordinary)
    if direct and regular_base:
        add('signature_add',GATE,'保留原参数和有序实参；必须显式绑定所有新增参数调用点。'+(' 当前选择不能提交。'if not head_edit else''),direct,'standard_signature_add_v1',('DefID','old definition sha','all explicit new bindings','original preview token'))
    elif multi_edit and ordinary:
        add('signature_add',GATE,'仅普通无角色私有定义；明确所有调用绑定，全部原批准入口的ABI和真实Gate保持。'+(' 当前选择不能提交。'if not head_edit else''),multi_edit,'standard_signature_add_v1',('private non-exported DefID','old definition sha','all explicit new bindings','original preview token','all original roots'))
    else:add('signature_add',ABSENT,'此范围没有独立确认普通静态签名新增（旧多入口与角色工程明确限制）；勿套用普通单根操作。')
    engine_feature('statement_edit','standard_statement_project','精确 BlockID、邻接、内容；原 Gate 判定。','standard_statement_insert_v1 / standard_statement_delete_v1',('BlockID','old block hash','exact adjacency/content'))
    engine_feature('private_definition_lifecycle','standard_definition_project','仅原允许私有定义，须显式调用连接或替代。','standard-definition-add-draft / standard-definition-delete-draft',('DefID or explicit new definition','all caller mappings'),allowed=ordinary)
    engine_feature('original_definition_migration','standard_existing_definition_project','原有私有定义退役或显式迁移，不能猜调用或原业务意图。','standard-existing-definition-retirement-draft',('old DefID','explicit replacement and all mappings'),allowed=ordinary)
    engine_feature('independent_definition_clone','standard_locked_definition_clone_project'if profile==se.LOCKED_DIRECT else 'standard_definition_clone_project','保持原函数和未选调用，完整复制独立函数，明确选中原调用并保留实参次序及身份；仍须原 Gate。','standard-definition-clone-draft',('exact source DefID','explicit fresh private member','selected exact existing caller NodeIDs'),allowed=ordinary)
    clipboard=component('standard_control_clipboard_project') or component('standard_clipboard_project')
    if clipboard and ordinary:
        z=probe('standard-clipboard-history')
        add('local_graph_clipboard',GATE if z['status']!='original_read_probe_refused'else ABSENT,'同 Store 精确来源、外部绑定与新 NodeID；不复制批准。',{**clipboard,'original_read_probe':z},'standard-copy-graph / standard_paste_graph_v1',('source selection','destination BlockID','explicit bindings'))
    else:add('local_graph_clipboard',ABSENT,'此原工程范围未接入精确同工程剪贴板。')
    engine_feature('private_definition_move','standard_locked_definition_move_project','只在应用的两个已有普通模块移动私有函数；所有Def/Port/Node、调用及独立IR不变，原Gate才提交。','standard-definition-move-draft / standard_definition_move_v1',('exact original DefID and hash','source and destination module fingerprints'),rel='standard-definition-move-history',allowed=ordinary)
    engine_feature('complete_control_clipboard','standard_control_clipboard_project','完整显式控制范围，词法/循环目标须由原检查器认可。','standard-copy-graph / standard_paste_graph_v1',('complete selected control graph','explicit external bindings'),allowed=ordinary)
    engine_feature('cross_project_clipboard','standard_project_clipboard','必须另一个真实来源 StoreID、精确历史 Pin 与明确 DefID/PortID 映射；不复制授权。','standard-cross-copy-graph / standard_cross_paste_graph_v1',('foreign source workspace and ProgramPin','exact graph selection','explicit source-to-target DefID/PortID mappings','explicit external bindings'),rel='standard-cross-clipboard-history',allowed=ordinary)
    engine_feature('signature_delete','standard_multi_edit'if multi_edit else'standard_signature_lifecycle','仅原允许无副作用实参；所有调用点和剩余引用须明确替换，退役 ID 不重用。','standard-signature-delete-draft / standard_signature_delete_v1',('PortID','all explicit removed argument identities','all body replacements',*(['private non-exported DefID','all original roots']if multi_edit else[])),rel='standard-signature-retirement-history',allowed=ordinary)
    engine_feature('graph_move','standard_multi_edit'if multi_edit else'standard_graph_move','同一所有者完整连续范围移动；保留稳定 ID；词法正确不代表业务等价。','standard-statement-move-draft / standard_statement_move_v1',('source/destination BlockID and hashes','selection','exact destination adjacency',*(['all original roots']if multi_edit else[])),rel='standard-graph-edit-history',allowed=ordinary)
    engine_feature('port_display_reorder','standard_multi_edit'if multi_edit else'standard_graph_move','仅参数展示排列；不能改变 ABI 或实参求值顺序。','standard_port_display_reorder_v1',('DefID','old definition hash','full PortID permutation',*(['all original entry transport/IR unchanged']if multi_edit else[])),allowed=ordinary or bool(multi_edit))
    # Index availability comes from installed exact adapter, not the newest
    # UI's existence or original plan inheritance. Actual index build is
    # separately required and may refuse bounded source shape.
    adapter=None;index_profile=None
    try:
        import standard_context_adapter as adapter
        ip=adapter.profile_of(s)
        if adapter.is_standard(ip):index_profile=ip
    except Exception as exc:
        if getattr(exc,'code',None) is None:raise
    def index_feature(id,enabled,note,cmd='bind project inspect --index-cache'):
        if enabled and not index_present():
            add(id,MISSING,'当前安装缺少原公共认证索引入口所需的精确安装清单/帮助器；不自动改写清单或绕过。',{'actual_index_adapter_profile':index_profile,'exact_index_manifest_helper_verified':False},cmd,('exact verified installation','explicit private index cache'));return
        add(id,INPUT if enabled else ABSENT,note if enabled else'当前安装没有验证此选定工程范围的派生索引；保留原权威查询，不自动迁移。',{'actual_index_adapter_profile':index_profile,'adapter_module_sha256':raw(adapter),'exact_index_manifest_helper_verified':True}if enabled else None,cmd,('explicit private index cache','exact ProgramPin','selected identity')if enabled else())
    index_feature('authenticated_context_index',index_profile is not None,'需显式构建认证本地索引；暖查询只认精确缓存版本，当前头和业务不重检。')
    def index_module(name,allowed):
        if not allowed or index_profile is None:return False
        try:m=importlib.import_module(name)
        except ModuleNotFoundError as exc:
            if exc.name==name:return False
            raise
        return index_profile in getattr(m,'PROFILES',(getattr(m,'PROFILE',None),))
    index_feature('copy_provenance_index',index_module('copy_provenance_index',bool(clipboard)),'同 Store 原接受复制履历与真实新/旧身份，不猜来源。')
    index_feature('cross_copy_index',index_module('cross_copy_provenance_index',bool(component('standard_project_clipboard'))),'明确外部 StoreID+历史 Pin+NodeID；不声称外部当前状态。')
    index_feature('static_signature_index',index_module('static_signature_index',bool(component('standard_signature_lifecycle')) or bool(multi_edit and ordinary)),'原签名变更履历、稳定 PortID/NodeID、真实有序边；只读。')
    # V68 static_signature_index uses inherited MOVE separately from PROFILE;
    # explicitly admit only if the actual installed adapter knows this scope.
    if index_profile==se.GRAPH_MOVE and component('standard_signature_lifecycle') and adapter and hasattr(adapter,'MOVE'):
        im=importlib.import_module('static_signature_index')
        if getattr(im,'MOVE',None)==index_profile:index_feature('static_signature_index',True,'继承原静态签名履历；需实际认证索引。')
    index_feature('graph_edit_index',index_module('graph_move_history_index',bool(component('standard_graph_move')) or bool(multi_edit)),'原图移动与展示排列履历，仅精确历史，不按相同值推断移动。V75角色工程仅展示排列；多入口比较保留全部原根证据。'if multi_edit else'原图移动与展示排列履历，仅精确历史，不按相同值推断移动。')
    studio=False
    if profile in (se.GRAPH_MOVE,se.SIGNATURE_LIFECYCLE,se.CONTROL_CLIPBOARD,se.PROJECT_CLIPBOARD,se.CLIPBOARD,se.STATEMENT,se.DEFINITION):
        import standard_studio as st
        studio=profile in st.DIRECTS
    add('graphical_preview',INPUT if studio else ABSENT,'图形导航和明确原静态预览；原 CLI 才能独立审核/提交，当前不启动、不授权。'if studio else'此范围未确认通用图形编辑入口。',{'actual_studio_scope':profile}if studio else None,'python3 studio.py: original static preview; bind preview/commit separately',('exact workspace/Pin','explicit preview design')if studio else())
    if w.c.get('multi_data_root_sha256') is not None:add('multi_root_execution',INPUT,'明确选择已独立批准的具体数据入口；实际解释与独立IR；原生仅明确已核证schema5 --single-image，需完整验证。',component('standard_multi_data_project'),'standard-entry-points / bind run / compile --single-image',('explicit original approved entry',))
    else:add('multi_root_execution',INPUT if multi else ABSENT,'需选择已批准独立入口，各根验证与目标映像保持明确；不暗中合并。'if multi else'该工程非明确多入口权威。',multi_edit or component('standard_multi_entry_exported')or component('standard_multi_entry'),'standard-entry-points / bind run/compile',('explicit original approved entry',)if multi else())
    engine_feature('locked_dependency_upgrade','standard_upgrade_project','仅锁定精确同 API 版本迁移；独立 Gate 和原授权。','standard lock upgrade',('explicit version coordinates','immutable lock','all exact approved cases'))
    callable_engine=component('standard_callable_port_lifecycle')or component('standard_callable_lifecycle')
    add('closed_callable_lifecycle',GATE if callable_engine else ABSENT,'仅原批准的有限封闭接口、实际目标集合及明确参数变更；不猜动态目标。'if callable_engine else'此次工程没有该明确封闭可调用接口演化范围。',callable_engine,'standard-callable-signature-draft / port change',('explicit target set and typed mappings',)if callable_engine else())
    # Exact V83/V67 are tool-scope checks, not all descendants of control clipboard.
    goal=False;conn=False;ctx=False;goalproof=None;connproof=None
    if route('standard-goal-workflow')or route('standard-connection-goal-repair')or route('standard-connection-goal-context'):
        import standard_goal_workflow as gf
        goal=route('standard-goal-workflow')and profile in (se.INTERNAL,se.DIRECT_LARGE)and getattr(eng.policy,'execution',None)is None and ((profile==se.DIRECT_LARGE and type(w.impl.profile).__module__=='standard_direct_large'and eng.pins.get('direct_port_project')==gf.DIRECT_ADAPTER and eng.pins.get('unified_project_profile')==gf.DIRECT_BASE_ADAPTER)or(profile==se.INTERNAL and type(w.impl.profile).__module__=='unified_project_profile'and eng.pins.get('unified_project_profile')==gf.STANDARD_ADAPTER))
        if goal:goalproof={'exact_goal_workflow_module_sha256':raw(gf),'selected_engine_profile':profile}
        if route('standard-connection-goal-repair')or route('standard-connection-goal-context'):
            import standard_connection_goal_repair as cg
            conn=profile==cg.PROFILE and ordinary and type(w.impl.profile).__module__=='standard_control_clipboard_project'and eng.pins.get('graph_control_clipboard_editor')==cg.CONTROL and eng.pins.get('direct_port_project')==gf.DIRECT_ADAPTER and eng.pins.get('unified_project_profile')==gf.DIRECT_BASE_ADAPTER and raw(gf)==cg.FLOW
            if conn:connproof={'exact_connection_workflow_module_sha256':raw(cg),'selected_engine_profile':profile}
            ctx=conn and route('standard-connection-goal-context')
    observer_present=variant_observer_present() if goal or conn else None
    add('goal_workflow',(INPUT if observer_present else MISSING)if goal else ABSENT,('须独立已批准目标、完整输入案例和原实际观察；不自动推导业务意图。'if observer_present else'当前安装不含精确目标观察核心；不替换原运行时。')if goal else'此精确工程范围没有验证旧目标流程入口。',goalproof,'standard-goal-workflow',('approved GoalStore Pin and explicit complete cases','new evidence directory')if goal else())
    # Current V86 ordinary observation/draft scope is exact, not an
    # extension of the old connection repair or general Goal workflow.
    observation=None
    if ordinary and (route('standard-goal-wizard') or route('standard-branch-coverage')):
        try:
            import standard_ordinary_goal_scope as observation_scope
        except ModuleNotFoundError as exc:
            if exc.name!='standard_ordinary_goal_scope':raise
        else:
            if profile in (observation_scope.CONTROL,observation_scope.GRAPH):
                try:
                    observation=observation_scope.verify(w,s)
                except Exception as exc:
                    if getattr(exc,'code',None) is None:raise
                else:
                    observation={**observation,'exact_observation_scope_sha256':raw(observation_scope)}
    if observation:observation={**observation,'exact_variant_observer_installed':variant_observer_present()}
    def observation_status(cmd):return (INPUT if observation['exact_variant_observer_installed']else MISSING)if observation and route(cmd)else ABSENT
    add('goal_draft_wizard',observation_status('standard-goal-wizard'),('以明确选择和输入生成独立目标草案；保存须明确本机请求，不替用户批准。'if observation['exact_variant_observer_installed']else'缺少精确目标观察核心；取得验证安装后才可请求草案。')if observation else'此工程未通过原普通目标草案范围核验。',observation,'standard-goal-wizard',('exact current ProgramPin','independent GoalStore','explicit authoring form and save permission')if observation else())
    add('finite_branch_coverage',observation_status('standard-branch-coverage'),('限定实际控制覆盖和候选输入；未观察的路径 UNKNOWN，不批准、不自动修复。'if observation['exact_variant_observer_installed']else'缺少精确目标观察核心；不模拟观察。')if observation else'此工程未通过原普通控制观察范围核验。',observation,'standard-branch-coverage',('exact ProgramPin','explicit bounded input domain and request hash','new evidence directory','origin preview receipt if GRAPH and approved GoalPin supplied')if observation else())
    add('connection_goal_repair',(INPUT if observer_present else MISSING)if conn and route('standard-connection-goal-repair') else ABSENT,('独立批准目标、精确消费端与显式候选；歧义 UNKNOWN，不提交。'if observer_present else'当前安装缺精确目标观察核心，不推断连接修复。')if conn else'连接目标修复仅原精确 control-clipboard 角色无关纯工程；继承剪贴板不等于此目标范围。',connproof,'standard-connection-goal-repair',('independently approved GoalStore','exact consumer NodeID and bindings')if conn else())
    add('connection_goal_context',(INPUT if observer_present else MISSING)if ctx else ABSENT,('需原实际观察构建私有认证索引；旧/新精确 ProgramPin 与独立 GoalPin 局部查询，不重跑或授权。'if observer_present else'当前安装缺精确目标观察核心，不能建立此原独立目标上下文。')if ctx else'此选定范围无独立目标连接上下文构建能力；不能套用别的范围缓存。',connproof,'standard-connection-goal-context',('exact GoalPin/input and consumer PortID','explicit local cache')if ctx else())
    multi_goal=None;multi_goal_error=None
    if multi_edit and ordinary and route('standard-multi-goal-workflow'):
        import standard_multi_goal_workflow as mg
        if profile==mg.PROFILE:
            try:
                core=mg.scope(w,s,entry)
                multi_goal={'exact_workflow_module_sha256':raw(mg),'exact_observer_sha256':mg.raw(core),'original_root_count':len(g['multi_entry']['entries']),'original_case_count':len(g['cases']),'scope':'original_accepted_role_free_root_scope_verified_fresh_scalar_schema1_required_by_tool'}
            except OSError:multi_goal_error='missing_exact_observer_asset'
            except Exception as exc:
                if getattr(exc,'code',None) is None:raise
                multi_goal_error=exc.code
    can_analyze=multi_goal and 2<=multi_goal['original_root_count']<=8 and multi_goal['original_case_count']<=48
    missing_multi=multi_goal_error in ('missing_exact_observer_asset','E_ENGINE')
    add('multi_root_goal_draft',INPUT if multi_goal else MISSING if missing_multi else ABSENT,'选择原批准具体入口，独立目标草案仍需显式保存请求，不批准。'if multi_goal else'此安装或原工程范围未验证多入口独立目标草案。',multi_goal or ({'original_scope_refusal':multi_goal_error}if multi_goal_error else None),'standard-multi-goal-workflow catalog / preview / draft',('exact ProgramPin','explicit original exported root','independent GoalStore','fresh exact role-free scalar schema1 check','explicit authoring form/save permission')if multi_goal else())
    add('multi_root_goal_analysis',INPUT if can_analyze else MISSING if missing_multi else ABSENT,'全部2–8原批准根分别给独立目标与完整输入；原Gate和独立目标的案例各≤48，有限候选草案不自动发布；未知保留。'if can_analyze else'无已验证的全根目标核对范围（角色/旧多入口或超过当前根数/案例限额不能套用）。',multi_goal or ({'original_scope_refusal':multi_goal_error}if multi_goal_error else None),'standard-multi-goal-workflow analyze',('all original approved roots','distinct exact current approved GoalStore per root','explicit original authoring preview hashes and all concrete inputs','bounded input domain','explicit finite leaf candidates','at most 48 original Gate cases and at most 48 total independent goal cases','fresh exact role-free scalar schema1 check','new evidence directory')if can_analyze else())
    add('general_external_host',ABSENT,'无任意宿主/指针/动态库权限；独立兼容工具或明确专用授权另论，不能从此项目推断。')
    add('universal_business_proof',ABSENT,'有限批准案例和实际编译不等于所有输入业务证明。')
    need(set(rows)==set(FEATURE_LABELS),'E_ENGINE','complete discovery labels expected')
    ex=getattr(eng.policy,'execution',None)
    return {'schema':SCHEMA,'standard_id':se.STANDARD,'normative_sha256':se.NORMATIVE_SHA256,'standard_note_zh':'只有 Bind 0.1。工程实现范围不是不同语言版本，也不是授权；本查询不自动迁移或组合不同范围。','selected_program':pin,'engineering_scope':profile,'compatibility_route':'exact_current_accepted_engine_no_migration','verified_engine_class':type(w.impl.profile).__module__+'.'+type(w.impl.profile).__name__,'engine_pins_sha256':sha(eng.pins),'stored_gate_sha256':sha(g),'approved_policy_sha256':eng.policy.hash,'finite_case_count':len(g['cases']),'execution_scope_schema':ex.get('schema')if isinstance(ex,dict)else None,'selected_pin_read_only':hist or not writable,'capability_query_read_only':True,'host_config_writable':writable,'commit_requires_exact_current_pin_and_original_gate':True,'authorization_granted':False,'automatic_migration':False,'fresh_execution':False,'scope':SCOPE,'features':[rows[k]for k in FEATURE_LABELS]}
