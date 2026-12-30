"""Bounded original V118 definition module move. No second authority or new language operation."""
def invoke(w,p,b):
    s,u=w.s,w.u;a=b['action'];s.graph_commit.clear()
    cfg=u.read_json(s.args.workspace,16384)
    u.need(w.move_enabled() and not s.navigation_only and s.historical_pin is None and cfg.get('writable')is True and not cfg.get('frozen_head_sha256'),'仅当前明确可写原V118固定锁应用；历史/冻结只读','E_READONLY')
    if a=='definition-move-source':
        w.exact(b,('definition_id',))
        d=w.q(p,'standard-workbench-definition',definition_id=b['definition_id'])
        u.need(not d.get('locked_dependency'),'固定库不能移动为自有函数','E_READONLY')
        u.need(d.get('definition_move_source'),'仅实际自有非入口私有函数的原模块','E_SCOPE')
        return {'ok':True,'program':p,'definition':d,'publication':'NOT_PUBLISHED'}
    w.exact(b,('design',) if a=='definition-move-draft' else ('design','draft_sha256'))
    d=b['design'];u.need(isinstance(d,dict),'明确实际模块移动计划','E_INPUT')
    x=w.q(p,'standard-definition-move-draft',design=d)
    if a=='definition-move-draft':return x
    u.need(x['draft_sha256']==b['draft_sha256'],'原实际模块移动草案已变化','E_STALE')
    req={'op':'standard_definition_move_v1','design':d,'draft_sha256':x['draft_sha256']}
    v=s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview']
    u.need(v['program']==p and v['status']=='checked_candidate_execution_pending' and v['runtime_cases']=='not_run_in_preview' and v['change']==x['draft']['change'],'原模块移动静态回执不符','E_PIN')
    result={'ok':True,'program':p,'status':v['status'],'candidate_source_sha256':v['candidate_source_sha256'],'candidate_revision':v['candidate_revision'],'change':v['change'],'runtime_cases':'not_run_in_preview','publication':'NOT_PUBLISHED','commit_available':False}
    u.need(len(u.canonical(result))+1<=65536,'有界完整模块移动回执超限','E_BUDGET')
    return s.graph_commit.offer(p,req,v,result)
