"""Bounded human source-structure projection of existing authenticated nodes.
No evaluation, new source, or saved graph. Only current selected definition.
"""
import hashlib
def labels(w,p,f,x):
    u=w.u
    try:d=w.q(p,'standard-definition',definition_id=f)
    except Exception as e:
        if getattr(e,'code',None)=='E_BUDGET':return {**x,'human_structure_status':'definition_budget_exceeded'}
        raise
    src=d['source_object']
    u.need(d['program']==p==x['program'] and d['definition_id']==f and hashlib.sha256(u.canonical(src)).hexdigest()==d['definition_sha256'],'真实定义与局部稳定节点不一致','E_PIN')
    ports=src['ports']
    def concise(v):
        if not isinstance(v,dict):return ''
        op=v.get('op')
        if op=='call':return '调用 '+str(v.get('target',''))[:160]
        if op=='ref':return '读取 '+str(ports.get(v['id'],{}).get('name',v['id']))[:80]
        if op=='const':return '字面值 '+u.canonical(v['value']).decode()[:64]
        if op=='prim':return '运算 '+str(v.get('name',''))[:64]
        return str(op or '对象')[:80]
    def title(n,v):
        if n['kind']=='block':
            if n['path']==['body']:return '函数主体（语句块）'
            return ('否则分支' if n['path'][-1]=='else'else'内部语句块')+' · '+str(len(v))+' 条语句'
        if n['kind']=='stmt':
            op=v.get('op')
            if op=='bind':return '设置 '+str(v.get('target',''))[:64]+' ← '+concise(v.get('value'))
            if op=='end':return '返回 '+concise(v.get('value'))
            if op=='activate':return ('当条件成立时执行一次'if v.get('mode')=='once'else'条件循环')+' · '+concise(v.get('cond'))
            if op=='match':return '分支匹配 '+concise(v.get('value'))
            if op=='break':return '退出循环'
            if op=='continue':return '继续循环'
        return concise(v)
    rows=[]
    for n in x['nodes'][:64]:
        v=src
        for k in n['path']:v=v[k]
        u.need(n['definition_id']==f and hashlib.sha256(u.canonical(v)).hexdigest()==n['node_sha'],'稳定节点原内容SHA不符','E_PIN')
        rows.append({'node_id':n['node_id'],'kind':n['kind'],'path':n['path'],'label':title(n,v),'source_sha256':n['node_sha']})
    # Human source presentation in parent-first actual source order.
    rows.sort(key=lambda n:tuple((0,z)if type(z)is int else(1,z)for z in n['path']))
    out={**x,'human_structure':rows,'human_structure_status':'bounded_source_projection','human_structure_omitted':len(x['nodes'])-len(rows)}
    if len(u.canonical(out))>65536:return {**x,'human_structure_status':'response_budget_exceeded'}
    return out
