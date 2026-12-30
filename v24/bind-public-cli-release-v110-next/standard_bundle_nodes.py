"""Bounded latest standard stable node allocator and existing pure source walk."""
import typed_bundle_node_profile as legacy
from typed_bundle_node_profile import exact,source_views,port_view,node,tn,tp,Q,CORE,CORE_SHA,VM,VM_SHA,VM_BUILD,VM_BUILD_SHA,need
from standard_semantic_nodes import semantic_nodes
NODE_LIMIT=65536
def allocate(r,f,p,k):
    n=r['next_id'];need(type(n)is int and 1<=n<=NODE_LIMIT,'E_RESOURCE','standard stable identity allocation limit reached');r['next_id']+=1
    i=tn.PREFIX[k]+str(n);r['live'][i]={'definition_id':f,'path':list(p),'kind':k};return i
def walk(fn):
    # Exact frozen semantic walker in strict mode over each original child.
    # Definition envelope admits typed exit maps as well as old returns,
    # then type, block, edge, match-arm and expression fields all fail closed.
    exact(fn,('params','body'),('returns','exits','type_params'))
    need('returns'in fn or isinstance(fn.get('exits'),dict),'E_SCOPE','exact return/typed exits declaration')
    if 'type_params'in fn:need(isinstance(fn['type_params'],list)and all(isinstance(x,str)and x for x in fn['type_params']),'E_SCOPE','exact generic parameter declarations')
    yield from semantic_nodes(fn['params'],('params',),'type_map',strict=True)
    yield from semantic_nodes(fn['body'],('body',),'block',strict=True)
    if 'returns'in fn:yield from semantic_nodes(fn['returns'],('returns',),'type',strict=True)
    if isinstance(fn.get('exits'),dict):
        for tag,t in sorted(fn['exits'].items()):yield from semantic_nodes(t,('exits',tag),'type',strict=True)
    elif 'exits'in fn:need(isinstance(fn['exits'],list)and all(isinstance(x,str)for x in fn['exits']),'E_SCOPE','exact legacy named exits')
def locations(defs):
    out={}
    def put(f,p,k):
        need((f,p)not in out,'E_DIFF','duplicate semantic node position');out[f,p]=k;need(len(out)<=NODE_LIMIT,'E_RESOURCE','typed bundle node budget exceeded')
    for f,fn in sorted(defs.items()):
        need(isinstance(fn.get('params'),dict)and isinstance(fn.get('body'),list),'E_SCOPE','exact declared bundle definition shape')
        put(f,('body',),'block')
        if isinstance(fn.get('exits'),dict):
            for tag in sorted(fn['exits']):put(f,('exits',tag),'exit')
        for path,k,x in walk(fn):
            if k=='expr':
                put(f,path,'expr')
                if x['op']in ('call','closure','invoke'):
                    ek='captures'if x['op']=='closure'else'args'
                    exact(x,('op','value'if x['op']=='invoke'else'target',ek))
                    need(isinstance(x[ek],list)and all(isinstance(e,dict)and set(e)=={'port','value'}and isinstance(e['port'],str)for e in x[ek]),'E_SCOPE','exact ordered named argument edges')
            elif k=='stmt':
                need(x['op']not in ('spawn','emit','wait','join','atomic'),'E_SCOPE','state/host/scheduler source is outside stable typed bundle profile')
                put(f,path,'stmt')
                if x['op']=='activate':
                    for b in ('body','else'):
                        if b in x:need(isinstance(x[b],list),'E_SCOPE','exact typed block');put(f,path+(b,),'block')
            elif k=='match_arm':
                put(f,path,'case');need(isinstance(x['body'],list),'E_SCOPE','exact match body');put(f,path+('body',),'block')
                if 'bind'in x:need(isinstance(x['bind'],str),'E_SCOPE','payload binder name');put(f,path+('bind',),'binder')
    return out
