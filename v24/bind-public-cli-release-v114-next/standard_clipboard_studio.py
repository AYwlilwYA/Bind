"""Existing graph clipboard query/static-preview adapter. No second semantics."""
import hashlib
from standard_definition_studio import literal

def invoke(w,p,b):
    s,u=w.s,w.u;a=b['action'];control=s.workspace_edit_profile in ('standard-0.1-workbench-direct-control-clipboard','standard-0.1-workbench-direct-project-clipboard','standard-0.1-workbench-direct-signature-lifecycle','standard-0.1-workbench-direct-graph-move')
    template_schema='bind-graph-control-clipboard-template-v2'if control else'bind-graph-clipboard-template-v1'
    draft_schema='bind-graph-control-clipboard-paste-draft-v2'if control else'bind-graph-clipboard-paste-draft-v1'
    cfg=u.read_json(s.args.workspace,16384)
    u.need(s.historical_pin is None and not s.navigation_only and cfg.get('writable')is True and not cfg.get('frozen_head_sha256'),'图形复制粘贴仅明确当前可写工作区静态草案；冻结历史只读','E_READONLY')
    if a=='clipboard-copy':
        w.exact(b,('selection',));sel=b['selection']
        u.need(isinstance(sel,dict)and ((sel.get('kind')=='statements'and set(sel)=={'kind','block_id','first_statement_id','last_statement_id'})or(sel.get('kind')=='expression'and set(sel)=={'kind','node_id'})),'明确实际连续语句或表达式身份','E_INPUT')
        x=w.q(p,'standard-copy-graph',selection=sel);t=x['template']
        u.need(x['program']==p and t['source_program']==p and t['selection']==sel and t['schema']==template_schema and hashlib.sha256(u.canonical(t)).hexdigest()==x['template_sha256'],'真实复制模板身份不符','E_PIN')
        return x
    keys=('template','template_sha256','destination','external_values')+(('draft_sha256',)if a=='clipboard-paste-preview'else())
    w.exact(b,keys)
    t=b['template'];u.need(isinstance(t,dict)and t.get('source_program')==p and t.get('schema')==template_schema and hashlib.sha256(u.canonical(t)).hexdigest()==b['template_sha256'],'本次图形剪贴板必须匹配确切当前ProgramPin和原模板；重新复制','E_STALE')
    dest=b['destination'];u.need(isinstance(dest,dict)and set(dest)=={'block_id','old_block_sha','previous_statement_id','next_statement_id'},'明确目标块及真实相邻语句','E_INPUT')
    # The original core revalidates the full current copied slice, target and
    # original digest. Front end supplies explicit destination refs or values.
    v=b['external_values'];u.need(isinstance(v,list),'明确外部连接','E_PENDING');bindings=[]
    for z in v:
        u.need(isinstance(z,dict)and 'source_port_id'in z and 'mode'in z,'明确外部原PortID','E_INPUT')
        if z['mode']=='port':
            u.need(set(z)=={'source_port_id','mode','destination_port_id'},'明确目标PortID','E_INPUT')
            if not z['destination_port_id']:continue
            x={'op':'ref','id':z['destination_port_id']}
        elif z['mode']=='literal':
            u.need(set(z)=={'source_port_id','mode','value'},'明确字面值','E_INPUT')
            u.need(isinstance(z['value'],dict),'明确标量字面值','E_INPUT')
            if not z['value'].get('kind'):continue
            x=literal(u,z['value'])
        elif z['mode']=='':continue
        else:raise u.error('E_SCOPE','仅目标原输入PortID或明确标量字面值')
        bindings.append({'source_port_id':z['source_port_id'],'value':x})
    design={'template':t,'template_sha256':b['template_sha256'],'destination':dest,'external_bindings':bindings}
    x=w.q(p,'standard-paste-graph-draft',design=design);d=x['draft']
    u.need(x['program']==p and d['program']==p and d['schema']==draft_schema and d['design']==design and hashlib.sha256(u.canonical(d)).hexdigest()==x['draft_sha256'],'实际粘贴草案身份不符','E_PIN')
    if a=='clipboard-paste-draft':return x
    u.need(x['draft_sha256']==b['draft_sha256'],'原草案变化，重新检查','E_STALE')
    req={'op':'standard_paste_graph_v1','design':design,'draft_sha256':x['draft_sha256']}
    v=s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview'];c=v['change'];audit=c['audit']
    u.need(v['program']==p and v['status']=='checked_candidate_execution_pending'and v['runtime_cases']=='not_run_in_preview'and c['operation']=='paste_graph'and audit['approval_copied']is False and audit['template_sha256']==b['template_sha256']and audit['destination']==dest,'真实粘贴静态候选身份不符','E_PIN')
    # Bounded projection of original actual audit; no internal preview token.
    result={'ok':True,'program':p,'status':v['status'],'candidate_source_sha256':v['candidate_source_sha256'],'candidate_revision':v['candidate_revision'],'audit':dict(audit),'runtime_cases':v['runtime_cases'],'publication':'NOT_PUBLISHED','commit_available':False}
    a=result['audit']
    for k in ('node_mapping','allocated_node_ids','shifted_node_ids','external_bindings','local_bindings','static_targets'):
        raw=a[k];a[k]=raw[:64];a[k+'_count']=len(raw);a[k+'_omitted']=len(raw)-len(a[k]);a[k+'_sha256']=hashlib.sha256(u.canonical(raw)).hexdigest()
    u.need(len(u.canonical(result))+1<=65536,'真实粘贴回执超出图形预算','E_BUDGET');return s.graph_commit.offer(p,req,v,result)
