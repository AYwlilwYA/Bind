"""Read-only caller labels for the existing stable-node signature workflow.

No candidate planning, source authority, or mutation. Actual signature
draft/preview/commit remain the public CLI and original Gate/CAS.
"""
import json

def expression_label(x,depth=0):
    if depth>5:return '…（显示省略）'
    if not isinstance(x,dict):return '未知表达式'
    op=x.get('op')
    if op=='ref':return str(x.get('id','?'))
    if op=='const':
        t=json.dumps(x.get('value'),ensure_ascii=False,separators=(',',':'));return t if len(t)<=160 else t[:152]+'…（显示省略）'
    if op=='prim':
        args=[expression_label(z,depth+1)for z in x.get('args',[])[:8]]
        sym={'add':'+','sub':'−','mul':'×','div':'÷','mod':'%','eq':'=','ne':'≠','lt':'<','le':'≤','gt':'>','ge':'≥'}.get(x.get('name'))
        if sym and len(args)==2:return '('+args[0]+' '+sym+' '+args[1]+')'
        return str(x.get('name','?'))+'('+', '.join(args)+')'
    if op in ('call','closure','invoke'):
        target=x.get('target');label=target if isinstance(target,str)else ('动态调用'if target is None else '跨包调用')
        es=x.get('captures'if op=='closure'else'args',[])
        return label+'('+', '.join(str(e.get('port'))+'='+expression_label(e.get('value'),depth+1)for e in es[:8])+('…'if len(es)>8 else '')+')'
    return str(op or '未知')+'（复杂表达式，显示省略）'

def edge_view(edge):
    x=edge['value'];return {'port_id':edge['port_id'],'type':edge.get('declared_type'),'label':expression_label(x),'ref_id':x.get('id')if isinstance(x,dict)and x.get('op')=='ref'and isinstance(x.get('id'),str)else None}
