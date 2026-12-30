"""Novice view over the original V110 static-call guided preview; no new authority."""
import hashlib
SCALARS=('i64','bool','text')

def digest(w,x):return hashlib.sha256(w.u.canonical(x)).hexdigest()

def source(w,p,f,locked=False):
    d=w.q(p,'standard-definition',definition_id=f)
    m=w.q(p,'standard-workbench-definition',definition_id=f)
    s=d['source_object'];u=w.u
    u.need(d['program']==p and m['program']==p and d['definition_id']==m['definition_id']==f and digest(w,s)==d['definition_sha256']==m['definition_sha256'],'原函数身份不符','E_PIN')
    u.need(m.get('locked_dependency')is locked and m.get('role_scoped')is False,'新手入口只适用于同一普通自有定义','E_SCOPE')
    return s,m

def at(x,path):
    for k in path:x=x[k]
    return x

def ports(s):
    return [{'port_id':k,'name':s['ports'][k]['name'],'abi_name':s['ports'][k]['abi_name'],'type':s['ports'][k]['type']}for k in s['port_display_order']]

def leaf(w,p,identifier):
    u=w.u;n=w.q(p,'node',node_id=identifier)['node'];s,_=source(w,p,n['definition_id']);v=n['value']
    u.need(n['node_id']==identifier and n['kind']=='expr' and digest(w,at(s,n['path']))==n['node_sha'] and digest(w,v)==n['node_sha'],'精确现存表达式','E_STALE')
    if v.get('op')=='const' and set(v)=={'op','value'}:
        kind={int:'i64',bool:'bool',str:'text'}.get(type(v['value']))
    elif v.get('op')=='ref' and set(v)=={'op','id'}:
        kind=s['ports'].get(v['id'],{}).get('type')
    else:kind=None
    u.need(kind in SCALARS,'只选择普通整数/布尔/文字常量或已知类型正式输入；未知局部变量不猜测','E_SCOPE')
    return n,s,kind

def locked_mode(w):
    s=w.s
    if s.workspace_edit_profile!='standard-0.1-workbench-direct-large-locked' or s.historical_pin is not None or s.navigation_only:return False
    c=w.u.read_json(s.args.workspace,16384)
    return c.get('writable') is True and not c.get('frozen_head_sha256') and c.get('definition_clone_editor_sha256') is None

def targets(w,p,n,search=''):
    if locked_mode(w):
        w.u.need(type(search)is str and len(search)<=96,'明确有界库函数名称检索','E_INPUT')
        nav=w.q(p,'standard-workbench-navigation',offset=0,limit=48,locked_exports=True,search=search)
        return [{'definition_id':r['id'],'display_name':r['id'].split('::',1)[1],'locked_export':True,'returns':r['returns'],'parameter_count':r['parameter_count']}for r in nav['rows'] if r.get('exported') is True],nav['next_offset'] is not None
    nav=w.q(p,'standard-workbench-navigation',offset=0,limit=48)
    owner=n['definition_id'];pkg=owner.split('::',1)[0]
    return [{'definition_id':r['id'],'display_name':r.get('display_name')or r['id']}for r in nav['rows']if r['id']!=owner and r['id'].split('::',1)[0]==pkg and r.get('locked_dependency')is False and r.get('role_scoped')is False],nav['next_offset']is not None

def choices(w,p,n,caller,kind,target):
    locked=locked_mode(w);rows,_=targets(w,p,n,target if locked else '');u=w.u
    u.need(type(target)is str and any(r['definition_id']==target for r in rows),'明确选择当前可见同包共享函数，不猜测或导入目标','E_SCOPE')
    s,m=source(w,p,target,locked);ps=ports(s)
    u.need(s['returns']==kind and len(ps)<=32 and all(z['type'] in SCALARS for z in ps),'新手入口只支持同返回类型的明确标量参数函数','E_TYPE')
    return {'ok':True,'program':p,'node_id':n['node_id'],'node_sha':n['node_sha'],'old_value':n['value'],'old_type':kind,'caller_definition_id':n['definition_id'],'caller_ports':[z for z in ports(caller)if z['type'] in SCALARS],'target_definition_id':target,'target_display_name':m.get('display_name')or target,'target_returns':s['returns'],'target_ports':ps,'locked_export':locked,'scope':'bounded existing same-package static scalar call; display order separate from explicit evaluation order'}

def invoke(w,p,b):
    u,s=w.u,w.s;a=b['action']
    u.need(s.historical_pin is None and not s.navigation_only,'历史或只读导航不可检查修改候选','E_READONLY')
    cfg=u.read_json(s.args.workspace,16384);u.need(cfg.get('writable')is True and not cfg.get('frozen_head_sha256'),'冻结权威只读','E_READONLY')
    fields=('node_id',) if a=='guided-call-targets' else ('node_id','target_definition_id') if a=='guided-call-bindings' else ('node_id','old_node_sha','target_definition_id','bindings')
    locked=locked_mode(w)
    if a=='guided-call-targets' and locked and 'search' in b:fields=(*fields,'search')
    w.exact(b,fields)
    u.need(type(b['node_id'])is str and 0<len(b['node_id'])<=64,'明确原稳定节点','E_INPUT')
    n,caller,kind=leaf(w,p,b['node_id'])
    if a=='guided-call-targets':
        rows,more=targets(w,p,n,b.get('search',''))
        return {'ok':True,'program':p,'node_id':n['node_id'],'node_sha':n['node_sha'],'old_type':kind,'targets':rows,'more_not_shown':more,'locked_exports':locked,'scope':'exact accepted fixed-lock exported scalar functions; no library modification' if locked else 'first bounded directory page, same-package existing sibling functions; types verified on selection'}
    c=choices(w,p,n,caller,kind,b['target_definition_id'])
    if a=='guided-call-bindings':return c
    u.need(b['old_node_sha']==n['node_sha'],'原选中叶指纹已变化','E_STALE')
    ps={x['port_id']:x['type']for x in c['target_ports']};src={x['port_id']:x['type']for x in c['caller_ports']}
    bs=b['bindings'];u.need(type(bs)is list and len(bs)<=32,'明确有序绑定列表','E_INPUT')
    seen=set();extra=['--node-id',n['node_id'],'--expected-node-sha',n['node_sha'],'--call-target',c['target_definition_id']]
    for row in bs:
        u.need(type(row)is dict and set(row)=={'target_port','kind','value'} and all(type(x)is str for x in row.values()),'有界明确参数值','E_INPUT')
        port,k,value=row['target_port'],row['kind'],row['value'];u.need(port in ps and port not in seen,'每个目标正式端口只连接一次','E_BIND');seen.add(port)
        if k=='old':u.need(value=='-' and kind==ps[port],'原值与目标类型须匹配','E_TYPE')
        elif k=='port':u.need(value in src,'仅选择当前调用者正式输入','E_BIND');u.need(src[value]==ps[port],'调用者参数类型不同','E_TYPE')
        else:
            u.need(k in SCALARS and k==ps[port],'明确常量类型须和目标端口一致','E_TYPE')
            u.need(len(value.encode('utf8'))<=4096 and '\x00'not in value,'常量长度或字符超限','E_RESOURCE')
        extra+=['--bind',port,k,value]
    u.need(seen==set(ps),'所有目标正式端口均须明确连接，不猜默认值','E_BIND')
    guided=s.cli('guided-call-preview',p,extra=extra)
    req=guided['request'];u.need(guided['program']==p and guided['node_id']==n['node_id'] and guided['old_node_sha256']==n['node_sha'] and guided['status']=='checked_candidate_execution_pending' and guided['runtime_cases']=='not_run_in_preview' and guided['publication']=='not_published' and req.get('op')=='standard_replace_node_v1' and req.get('value',{}).get('op')=='call' and req['value']['target']==c['target_definition_id'] and guided['call_plan']['evaluation_order']==[x['target_port']for x in bs],'原V110实际候选不符','E_PIN')
    v=s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview']
    if locked:
        m=w.q(p,'standard-project')
        u.need(m['role_count']==0 and not m['role_scope'] and v.get('library_lock_provenance')==m.get('library_lock_provenance') and v['library_lock_provenance']['grant_source']=='none_from_library_lock','原固定锁依赖与批准边界不同','E_PIN')
    u.need(v['preview_token']==guided['preview_token'] and v['candidate_source_sha256']==guided['candidate_source_sha256'] and v['request']==req and v['program']==p and v['status']=='checked_candidate_execution_pending' and v['runtime_cases']=='not_run_in_preview','原V110预览与实际完整原候选不同','E_PIN')
    out={'ok':True,'program':p,'candidate_revision':v['candidate_revision'],'candidate_source_sha256':v['candidate_source_sha256'],'status':v['status'],'runtime_cases':'not_run_in_preview','publication':'NOT_PUBLISHED','call_plan':guided['call_plan'],'commit_available':False,'scope':'original V110 checked proposal; original Gate/CAS only after separate human confirmation'}
    if locked and not s.graph_commit.library_call_optin:return out
    return s.graph_commit.offer(p,req,v,out,guided_call=True)
