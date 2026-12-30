"""Exact original definition lifecycle query and narrow scalar preview.
No new source representation, approval, execution, commit or preview token.
"""
import hashlib,re

def literal(u,v):
    u.need(isinstance(v,dict)and set(v)=={'kind','text'},'明确每个值类型和内容','E_PENDING')
    k,t=v['kind'],v['text'];u.need(k in ('i64','bool','text','unit')and isinstance(t,str)and len(t.encode())<=4096,'明确填写标量值','E_PENDING')
    if k=='i64':
        u.need(bool(t),'整数未填写','E_PENDING');u.need(re.fullmatch(r'-?(0|[1-9][0-9]{0,18})',t)is not None,'明确整数值','E_TYPE')
        v=int(t);u.need(-(1<<63)<=v<(1<<63),'有符号64位整数超界','E_TYPE')
    elif k=='bool':
        u.need(bool(t),'布尔值未填','E_PENDING');u.need(t in ('true','false'),'明确 true 或 false','E_TYPE');v=t=='true'
    elif k=='unit':
        u.need(t=='','unit不带数据','E_TYPE');v=None
    else:v=t
    return {'op':'const','value':v}

def invoke(w,p,b):
    s,u=w.s,w.u;a=b['action'];graph=s.workspace_edit_profile=='standard-0.1-workbench-direct-graph-move'
    if a=='definition-identity':
        w.exact(b,('definition_id',));return w.q(p,'standard-definition-identity',definition_id=b['definition_id'])
    cfg=u.read_json(s.args.workspace,16384)
    u.need(s.historical_pin is None and not s.navigation_only and cfg.get('writable')is True and not cfg.get('frozen_head_sha256'),'历史/冻结定义只读导航','E_READONLY')
    if a in ('definition-add-draft','definition-delete-draft'):
        w.exact(b,('design',));return w.q(p,'standard-definition-add-draft'if a=='definition-add-draft'else'standard-definition-delete-draft',design=b['design'])
    if a=='definition-add-preview':
        w.exact(b,('design','draft_sha256','body_design','connections'))
        x=w.q(p,'standard-definition-add-draft',design=b['design']);d=x['draft']
        u.need(x['draft_sha256']==b['draft_sha256'],'实际定义草案已变化','E_STALE')
        z=b['body_design'];u.need(isinstance(z,dict)and isinstance(z.get('mode'),str),'明确函数返回表达式','E_PENDING')
        mode=z['mode'];u.need(bool(mode),'明确选择返回积木','E_PENDING')
        if mode=='literal':
            u.need(set(z)=={'mode','value'},'明确返回值','E_INPUT');value=literal(u,z['value'])
        elif mode=='port':
            u.need(set(z)=={'mode','port_id'}and z['port_id']in d['ports'],'明确返回哪个真实新PortID','E_PENDING');value={'op':'ref','id':z['port_id']}
        elif mode=='select':
            u.need(set(z)=={'mode','port_id','true_value','false_value'}and z['port_id']in d['ports']and d['ports'][z['port_id']]['type']=='bool','明确实际bool端口','E_TYPE')
            value={'op':'prim','name':'select','args':[{'op':'ref','id':z['port_id']},literal(u,z['true_value']),literal(u,z['false_value'])]}
        elif mode=='arithmetic':
            u.need(graph,'仅当前普通 Graph 工程的双整数输入积木','E_SCOPE')
            u.need(set(z)=={'mode','operator','left_port_id','right_port_id'},'明确运算及左右两个真实新端口','E_INPUT')
            u.need(z['operator'] in ('add','sub','mul'),'明确选择加/减/乘，不解析任意表达式','E_INPUT')
            ids=(z['left_port_id'],z['right_port_id'])
            u.need(all(isinstance(i,str) and i in d['ports'] for i in ids),'左右输入须明确选择真实新PortID','E_PENDING')
            u.need(d['design']['returns']=='i64' and all(d['ports'][i]['type']=='i64' for i in ids),'整数运算两个输入和返回都须为整数 i64','E_TYPE')
            value={'op':'prim','name':z['operator'],'args':[{'op':'ref','id':i} for i in ids]}
        else:raise u.error('E_SCOPE','本表单仅显式标量字面值、端口、条件选值或受支持的普通整数积木')
        cs=b['connections'];u.need(isinstance(cs,list)and 1<=len(cs)<=128,'明确至少一个实际旧叶调用连接','E_PENDING')
        rows=[];seen=set()
        for c in cs:
            u.need(isinstance(c,dict)and set(c)=={'node_id','old_node_sha','values'}and c['node_id'] not in seen,'明确唯一原稳定叶','E_INPUT')
            y=w.q(p,'node',node_id=c['node_id'])['node'];u.need(y['node_sha']==c['old_node_sha']and y['kind']=='expr'and isinstance(y['value'],dict)and y['value'].get('op')in ('const','ref'),'真实原叶内容已改变','E_STALE')
            seen.add(c['node_id']);vs=c['values'];u.need(isinstance(vs,list),'明确新端口值','E_PENDING');ids=set();bindings=[]
            if graph:
                from standard_graph_variable_studio import leaf_choices,value as graph_value
                choices=leaf_choices(w,p,y)
            for v in vs:
                u.need(isinstance(v,dict)and v.get('port_id')in d['ports']and v['port_id']not in ids,'准确新PortID且不重复','E_BIND')
                ids.add(v['port_id']);payload={k:x for k,x in v.items()if k!='port_id'}
                binding=graph_value(w,p,y['definition_id'],payload,choices)if graph else literal(u,payload)
                bindings.append({'port_id':v['port_id'],'value':binding})
            u.need(ids==set(d['ports']),'所有新端口都须明确连接，不默认猜值','E_PENDING')
            rows.append({'node_id':c['node_id'],'old_node_sha':c['old_node_sha'],'bindings':bindings})
        req={'op':'standard_definition_add_v1','design':b['design'],'draft_sha256':x['draft_sha256'],'body':[{'op':'end','value':value}],'connections':rows}
    elif a=='definition-delete-preview':
        w.exact(b,('design','draft_sha256','replacements'))
        x=w.q(p,'standard-definition-delete-draft',design=b['design']);d=x['draft'];u.need(x['draft_sha256']==b['draft_sha256'],'实际退休草案已变化','E_STALE')
        sites={v['node_id']:v for v in d['sites']};rr=b['replacements'];u.need(isinstance(rr,list),'所有真正调用明确替换值','E_PENDING')
        seen=set();rows=[]
        for v in rr:
            u.need(isinstance(v,dict)and set(v)=={'node_id','old_node_sha','value'}and v['node_id']in sites and v['node_id']not in seen and v['old_node_sha']==sites[v['node_id']]['old_node_sha'],'实际调用旧身份或指纹不符','E_STALE')
            seen.add(v['node_id']);rows.append({'node_id':v['node_id'],'old_node_sha':v['old_node_sha'],'value':literal(u,v['value'])})
        u.need(seen==set(sites),'所有真实调用须明确替换，不能猜结果','E_PENDING')
        req={'op':'standard_definition_delete_v1','design':b['design'],'draft_sha256':x['draft_sha256'],'replacements':rows}
    else:
        w.exact(b,('definition_id','expected_definition_sha','old_display_name','new_display_name'))
        req={'op':'standard_definition_display_rename_v1',**{k:b[k]for k in ('definition_id','expected_definition_sha','old_display_name','new_display_name')}}
    out=s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview']
    u.need(out['program']==p and out['status']=='checked_candidate_execution_pending'and out['runtime_cases']=='not_run_in_preview','实际静态检查回执不符','E_PIN')
    c=dict(out['change'])
    for k in ('allocated_node_ids','retired_node_ids','allocated_port_ids','retired_port_ids','connected_calls','replaced_calls'):
        if k in c:
            v=c[k];c[k]=v[:32] if k in ('connected_calls','replaced_calls')else v[:64];c[k+'_count']=len(v);c[k+'_omitted']=len(v)-len(c[k]);c[k+'_sha256']=hashlib.sha256(u.canonical(v)).hexdigest()
    result={'ok':True,'program':p,'status':out['status'],'candidate_source_sha256':out['candidate_source_sha256'],'candidate_revision':out['candidate_revision'],'change':c,'runtime_cases':'not_run_in_preview','publication':'NOT_PUBLISHED','commit_available':False}
    u.need(len(u.canonical(result))+1<=65536,'有界静态候选回执超限','E_BUDGET');return s.graph_commit.offer(p,req,out,result) if graph else result
