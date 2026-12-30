"""UI adapter for exact typed-signature CLI, no alternative planner or store."""
def view(studio,pin,body,need,digest,safe_text):
    need(set(body)=={'pin','definition_id'} and isinstance(body['definition_id'],str),'明确目标函数')
    fid=body['definition_id'];x=studio.cli('read',pin,extra=['--id',fid,'--max-bytes','65536'])
    q=x['query']['rows'];need(len(q)==1 and q[0]['id']==fid and isinstance(q[0].get('source_object'),dict),'需要完整精确函数','E_SCOPE')
    fn=q[0]['source_object'];n=studio.query(pin,{'relation':'node-list','definition_id':fid,'max_bytes':65536})
    need(n['next_cursor'] is None,'签名面板局部叶节点超过预算','E_BUDGET')
    leaves=[]
    for r in n['nodes']:
        if r['kind']!='expr':continue
        v=fn
        for p in r['path']:v=v[p]
        if v['op'] not in ('ref','const'):continue
        need(digest(v)==r['node_sha'],'源叶节点身份不符','E_PIN')
        label=v['id'] if v['op']=='ref' else safe_text(v['value'])
        leaves.append({'node_id':r['node_id'],'node_sha':r['node_sha'],'label':label[:120],'path':r['path']})
    need(len(leaves)<=256,'叶节点显示超出预算','E_BUDGET')
    return {'ok':True,'program':pin,'definition_id':fid,'definition_sha':digest(fn),'ports':fn['params'],'exits':fn.get('exits'),'leaves':leaves}
