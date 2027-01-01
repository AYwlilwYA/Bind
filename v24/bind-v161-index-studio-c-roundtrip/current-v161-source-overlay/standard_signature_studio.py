"""Exact V72 static signature draft and checked preview; no commit token."""
import hashlib
def invoke(w,p,b):
    s,u=w.s,w.u;a=b['action']
    if a=='signature-retirement-history':
        w.exact(b,());return w.q(p,'standard-signature-retirement-history')
    cfg=u.read_json(s.args.workspace,16384)
    u.need(s.historical_pin is None and not s.navigation_only and cfg.get('writable')is True and not cfg.get('frozen_head_sha256'),'此操作仅当前工作区静态预览','E_READONLY')
    if a=='signature-recipe-preview':
        u.need(s.workspace_edit_profile=='standard-0.1-workbench-direct-graph-move','仅当前普通图工程的统一签名连接','E_SCOPE')
        w.exact(b,('design','draft_sha256','recipe'))
        r=b['recipe']
        u.need(type(r)is dict,'明确统一的新输入来源','E_INPUT')
        if r.get('kind')=='literal':
            u.need(set(r)=={'kind','value_text'},'明确原始标量文字','E_INPUT')
            value=w.scalar(r['value_text'])
            u.need(value['op']=='const','统一字面量不能是引用','E_TYPE')
            recipe={'kind':'literal','value':value['value']}
        else:
            u.need(set(r)=={'kind','source_port_id'} and r.get('kind')=='copy_argument' and type(r['source_port_id'])is str,'明确原被调用端口身份','E_INPUT')
            recipe=dict(r)
        d=w.q(p,'standard-signature-draft',design=b['design'])
        u.need(d['program']==p and d['draft']['program']==p and d['draft']['design']==b['design'] and hashlib.sha256(u.canonical(d['draft'])).hexdigest()==d['draft_sha256']==b['draft_sha256'],'真实完整调用草案已变化','E_STALE')
        q=w.q(p,'standard-signature-recipe',design=b['design'],recipe=recipe)
        req={'op':'standard_signature_add_recipe_v1','design':b['design'],'draft_sha256':d['draft_sha256'],'recipe':recipe}
        ids=[z['call_node_id']for z in d['draft']['sites']]
        u.need(q['program']==p and q['status']=='RECIPE_READY_FOR_ORIGINAL_PREVIEW' and q['request_template']==req and len(ids)==len(set(ids))==q['static_call_count'] and len(ids)>0,'原完整统一连接不同','E_PIN')
        v=s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview']
        c=v['change']
        u.need(v['program']==p and v['request']==req and v['status']=='checked_candidate_execution_pending' and v['runtime_cases']=='not_run_in_preview' and q['expanded_request_sha256']==v['expanded_signature_request_sha256'] and v['recipe_static_call_count']==len(ids) and c['operation']=='signature_add' and len(c['affected_calls'])==len(ids) and set(c['affected_calls'])==set(ids) and c['inverse_source_exact']is True,'原实际统一签名候选不同','E_PIN')
        result={'ok':True,'program':p,'status':v['status'],'candidate_source_sha256':v['candidate_source_sha256'],'candidate_revision':v['candidate_revision'],'change':c,'runtime_cases':v['runtime_cases'],'recipe_static_call_count':len(ids),'expanded_request_sha256':q['expanded_request_sha256'],'publication':'NOT_PUBLISHED','commit_available':False}
        u.need(len(u.canonical(result))+1<=65536,'预览回执超限','E_BUDGET')
        return s.graph_commit.offer(p,req,v,result)
    add=a in ('signature-draft','signature-preview')
    draft_only=a.endswith('-draft')
    keys=('design',)if draft_only else ('design','draft_sha256','bindings')if add else ('design','draft_sha256','removals','body_replacements')
    w.exact(b,keys)
    d=w.q(p,'standard-signature-draft'if add else'standard-signature-delete-draft',design=b['design'])
    u.need(d['program']==p and d['draft']['program']==p and hashlib.sha256(u.canonical(d['draft'])).hexdigest()==d['draft_sha256'],'真实草案身份不符','E_PIN')
    if draft_only:return d
    u.need(d['draft_sha256']==b['draft_sha256'],'草案已变化','E_STALE')
    def rows(xs,fields,value=False):
        u.need(isinstance(xs,list) and len(xs)<=256,'明确所有调用及体引用','E_PENDING')
        out=[]
        for x in xs:
            u.need(isinstance(x,dict)and set(x)==set(fields)|({'value_text'}if value else set()),'明确原节点和输入','E_INPUT')
            z={k:x[k] for k in fields}
            if value:
                u.need(isinstance(x['value_text'],str)and bool(x['value_text'].strip()),'请明确填入新值','E_PENDING')
                z['value']=w.scalar(x['value_text'])
            out.append(z)
        return out
    req={'op':'standard_signature_add_v1'if add else'standard_signature_delete_v1','design':b['design'],'draft_sha256':d['draft_sha256']}
    if add:req['bindings']=rows(b['bindings'],('call_node_id','old_node_sha'),True)
    else:
        req['removals']=rows(b['removals'],('call_node_id','old_node_sha','argument_node_id','old_argument_sha'))
        req['body_replacements']=rows(b['body_replacements'],('node_id','old_node_sha'),True)
    v=s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview']
    u.need(v['program']==p and v['status']=='checked_candidate_execution_pending' and v['runtime_cases']=='not_run_in_preview','真实静态检查回执不符','E_PIN')
    result={'ok':True,'program':p,'status':v['status'],'candidate_source_sha256':v['candidate_source_sha256'],'candidate_revision':v['candidate_revision'],'change':v['change'],'runtime_cases':v['runtime_cases'],'publication':'NOT_PUBLISHED','commit_available':False}
    u.need(len(u.canonical(result))+1<=65536,'预览回执超限','E_BUDGET');return s.graph_commit.offer(p,req,v,result)
