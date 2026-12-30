"""Narrow actual BlockID projection and static preview under original authority."""
import re
def invoke(w,p,b):
    s=w.s;u=w.u;a=b['action']
    if a=='statement-block':
        w.exact(b,('block_id',));return w.q(p,'standard-block',block_id=b['block_id'])
    u.need(s.historical_pin is None and not s.navigation_only,'历史或纯只读导航不能检查候选','E_READONLY')
    cfg=u.read_json(s.args.workspace,16384);u.need(cfg.get('writable')is True and not cfg.get('frozen_head_sha256'),'冻结工作区不能检查候选','E_READONLY')
    ins=a=='statement-insert-preview'
    graph=s.workspace_edit_profile=='standard-0.1-workbench-direct-graph-move'
    keys=('block_id','old_block_sha','previous_statement_id','next_statement_id','target',('value'if graph else'value_text'))if ins else('block_id','old_block_sha','statement_node_id','old_statement_sha')
    w.exact(b,keys)
    x=w.q(p,'standard-block',block_id=b['block_id'])
    u.need(x['block_sha256']==b['old_block_sha'],'真实块内容已变，重新查看','E_STALE')
    rows=x['statements'];ids=[v['statement_id']for v in rows]
    req={'op':'standard_statement_insert_v1'if ins else'standard_statement_delete_v1','block_id':b['block_id'],'old_block_sha':b['old_block_sha']}
    if ins:
        prev,nxt=b['previous_statement_id'],b['next_statement_id']
        u.need(any((ids[i-1]if i else None)==prev and(ids[i]if i<len(ids)else None)==nxt for i in range(len(ids)+1)),'必须选择真实相邻语句间隙','E_STALE')
        if graph:
            from standard_graph_variable_studio import new_name,value,block_choices
            t=b['target'];new_name(w,p,x['definition_id'],t);v=value(w,p,x['definition_id'],b['value'],block_choices(w,p,x))
            req.update(previous_statement_id=prev,next_statement_id=nxt,statement={'op':'bind','target':t,'value':v})
        else:
            t,v=b['target'],b['value_text']
            u.need(isinstance(t,str)and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,127}',t)and isinstance(v,str)and re.fullmatch(r'-?(0|[1-9][0-9]{0,18})',v),'本表单仅明确新局部名称和整数值','E_INPUT')
            val=int(v);u.need(-(1<<63)<=val<(1<<63),'有符号64位整数超界','E_TYPE')
            req.update(previous_statement_id=prev,next_statement_id=nxt,statement={'op':'bind','target':t,'value':{'op':'const','value':val}})
    else:
        row=next((r for r in rows if r['statement_id']==b['statement_node_id']),None)
        u.need(row and row['statement_sha256']==b['old_statement_sha'],'真实现存语句或指纹已变化','E_STALE')
        req.update(statement_node_id=b['statement_node_id'],old_statement_sha=b['old_statement_sha'])
    direct=graph and s.graph_commit.enabled()
    out=s.graph_commit.direct_preview(p,req) if direct else s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview']
    u.need(out['program']==p and out['status']=='checked_candidate_execution_pending'and out['runtime_cases']=='not_run_in_preview','真实静态检查回执不符','E_PIN')
    import hashlib
    c=dict(out['change'])
    # Preserve exact counts/hashes, not a giant identity array in the browser.
    for k in ('allocated_node_ids','retired_node_ids','shifted_node_ids'):
        if direct:continue  # original compact planner already emits exact list counts/hashes
        v=c[k];c[k]=v[:64];c[k+'_count']=len(v);c[k+'_omitted']=max(0,len(v)-64);c[k+'_sha256']=hashlib.sha256(u.canonical(v)).hexdigest()
    result={'ok':True,'program':p,'status':out['status'],'candidate_source_sha256':out['candidate_source_sha256'],
            'candidate_revision':out['candidate_revision'],'change':c,'runtime_cases':'not_run_in_preview',
            'publication':'NOT_PUBLISHED','commit_available':False}
    u.need(len(u.canonical(result))+1<=65536,'有界静态候选回执超限','E_BUDGET')
    return s.graph_commit.offer(p,req,out,result,direct=direct) if graph else result
