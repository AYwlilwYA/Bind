"""Bounded UI projection of the original V116 clone draft and exact Gate/CAS."""
def invoke(w,p,b):
    s,u=w.s,w.u;a=b['action'];s.graph_commit.clear()
    cfg=u.read_json(s.args.workspace,16384)
    u.need(w.clone_enabled() and not s.navigation_only and s.historical_pin is None and cfg.get('writable')is True and not cfg.get('frozen_head_sha256'),'仅当前明确可写整函数复制工程','E_READONLY')
    if a=='clone-source':
        w.exact(b,('definition_id',));f=b['definition_id']
        d=w.q(p,'standard-workbench-definition',definition_id=f);r=w.q(p,'standard-refs',definition_id=f)
        u.need(not d.get('locked_dependency'),'固定锁依赖不可复制为自有函数','E_READONLY')
        u.need(d.get('placement') and not d['role_scoped'] and not d.get('type_params') and not d.get('locked_dependency'),'仅普通同包定义','E_SCOPE')
        calls=r['calls'];placement=d['placement'];modules=[placement['module']]
        if s.workspace_edit_profile=='standard-0.1-workbench-direct-large-locked':
            # Existing same-app caller modules are actual original navigation metadata, not guessed names.
            calls=[c for c in calls if c['owner'].split('::',1)[0]==placement['package']+'@'+placement['version']]
            for c in calls:
                if c['module'] not in modules:modules.append(c['module'])
        return {'ok':True,'program':p,'definition':d,'calls':calls,'target_modules':modules,'unknown_dynamic_or_closure':bool(r['dynamic'] or r['closures']),'publication':'NOT_PUBLISHED'}
    w.exact(b,('design',) if a=='clone-draft' else ('design','draft_sha256'))
    d=b['design'];u.need(isinstance(d,dict),'明确原复制计划','E_INPUT')
    x=w.q(p,'standard-definition-clone-draft',design=d)
    if a=='clone-draft':return x
    u.need(x['draft_sha256']==b['draft_sha256'],'同一原复制草案已变化','E_STALE')
    req={'op':'standard_definition_clone_v1','design':d,'draft_sha256':x['draft_sha256']}
    v=s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview']
    u.need(v['program']==p and v['status']=='checked_candidate_execution_pending' and v['runtime_cases']=='not_run_in_preview','实际原静态候选不符','E_PIN')
    result={'ok':True,'program':p,'status':v['status'],'candidate_source_sha256':v['candidate_source_sha256'],'candidate_revision':v['candidate_revision'],'change':v['change'],'runtime_cases':'not_run_in_preview','publication':'NOT_PUBLISHED','commit_available':False}
    u.need(len(u.canonical(result))+1<=65536,'有界完整复制回执超限','E_BUDGET')
    return s.graph_commit.offer(p,req,v,result)
