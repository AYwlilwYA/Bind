"""Exact original V73 graph relocation and display permutation preview."""
import hashlib
def invoke(w,p,b):
    s,u=w.s,w.u;a=b['action']
    if a=='graph-edit-history':
        w.exact(b,());return w.q(p,'standard-graph-edit-history')
    cfg=u.read_json(s.args.workspace,16384)
    u.need(s.historical_pin is None and not s.navigation_only and cfg.get('writable')is True and not cfg.get('frozen_head_sha256'),'历史/冻结工作区不可预览修改','E_READONLY')
    if a=='display-order-preview':
        fields=('definition_id','expected_definition_sha','port_display_order');w.exact(b,fields)
        req={'op':'standard_port_display_reorder_v1',**{k:b[k]for k in fields}}
    else:
        fields=('source_block_id','source_block_sha','first_statement_id','last_statement_id','destination_block_id','destination_block_sha','previous_statement_id','next_statement_id')
        w.exact(b,('design',)+(('draft_sha256',)if a=='graph-move-preview'else()))
        d=b['design'];u.need(isinstance(d,dict)and set(d)==set(fields),'明确原块与目标相邻身份','E_INPUT')
        x=w.q(p,'standard-statement-move-draft',design=d);u.need(x['program']==p and x['draft']['operation']=='move_statement_range','实际移动草案身份不符','E_PIN')
        h=hashlib.sha256(u.canonical(x['draft'])).hexdigest()
        if a=='graph-move-draft':return {**x,'draft_sha256':h}
        u.need(b['draft_sha256']==h,'原移动草案变化','E_STALE')
        req={'op':'standard_statement_move_v1',**d}
    v=s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview'];c=v['change']
    u.need(v['program']==p and v['status']=='checked_candidate_execution_pending'and v['runtime_cases']=='not_run_in_preview','真实静态检查回执不符','E_PIN')
    if a=='display-order-preview':
        u.need(c['operation']=='reorder_port_display'and c['new_display_order']==req['port_display_order']and all(c[k] is True for k in ('machine_wire_unchanged','checked_ir_unchanged','all_node_ids_preserved','ordered_call_edges_unchanged')),'真实显示排列不得改变机器语义','E_PIN')
    else:u.need(c==x['draft'] and c['allocated_node_ids']==c['retired_node_ids']==[] and c['unchanged_binding_and_transfer_targets']is True,'真实移动身份和原绑定证据不符','E_PIN')
    result={'ok':True,'program':p,'status':v['status'],'candidate_source_sha256':v['candidate_source_sha256'],'candidate_revision':v['candidate_revision'],'change':c,'runtime_cases':v['runtime_cases'],'publication':'NOT_PUBLISHED','commit_available':False}
    u.need(len(u.canonical(result))+1<=65536,'实际图编辑候选超出界面预算','E_BUDGET');return s.graph_commit.offer(p,req,v,result)
