"""Derived signature: evaluate old actual values once, then derive new port.
Only ordinary effect-free value call subtrees in root bind/end statements.
All source identities and original Project authority retained.
"""
import copy
from experiments.object_view import Error,need,canon,sha,at

def kids(v):
    o=v['op']
    if o in ('const','const_int','ref'):return []
    if o=='cast_int':return [(['value'],v['value'])]
    if o=='list':return [(['items',i],x)for i,x in enumerate(v['items'])]
    if o=='record':return [(['fields',k],x)for k,x in sorted(v['fields'].items())]
    if o=='call':return [(['args',i,'value'],x['value'])for i,x in enumerate(v['args'])]
    if 'args'in v:return [(['args',i],x)for i,x in enumerate(v['args'])]
    raise Error('E_SCOPE','unsupported derived expression '+o)

def substitute(v,ports):
    if v['op']=='ref':
        need(v['id'] in ports,'E_REFERENCE','derivation must refer to an existing stable PortID')
        return {'op':'ref','id':ports[v['id']]}
    out=copy.deepcopy(v)
    for path,child in kids(v):at(out,path[:-1])[path[-1]]=substitute(child,ports)
    return out

def validate(source,request,sites,blockers):
    from signature_draft import checked_expression
    template=checked_expression(request['derivation'])
    old=source['defs'][request['definition_id']]['params']
    substitute(template,{k:k for k in old})
    if blockers:return
    # Restrict selected statements and their transitive callees to pure
    # ordinary value operations. Scope is conservative; no heap/event/host
    # actions moved or delayed. Trap semantics of ordered primitives remain.
    visited=set();active=set()
    def pure_definition(fid):
        if fid in visited:return
        need(fid not in active,'E_SCOPE','recursive selected call subtree not admitted for derived lowering')
        need(fid in source['defs'],'E_SCOPE','only existing ordinary local call admitted')
        active.add(fid)
        def block(body):
            for s in body:
                op=s['op']
                need(op in ('bind','end','activate'),'E_EFFECT','selected transitive body has unadmitted activation '+op)
                if op in ('bind','end'):
                    if s['value']is not None:pure_expression(s['value'])
                else:
                    pure_expression(s['cond']);block(s['body']);block(s.get('else',[]))
        block(source['defs'][fid]['body'])
        active.remove(fid);visited.add(fid)
    def pure_expression(v):
        need(isinstance(v,dict)and isinstance(v.get('op'),str),'E_SCOPE','ordinary source expression required')
        if v['op']=='call':
            need(set(v)=={'op','target','args'}and isinstance(v['args'],list),'E_SCOPE','exact local call required')
            for a in v['args']:need(set(a)=={'port','value'},'E_SCOPE','exact ordered edge required');pure_expression(a['value'])
            pure_definition(v['target'])
        else:
            z=copy.deepcopy(v)
            for path,c in kids(v):
                pure_expression(c);at(z,path[:-1])[path[-1]]={'op':'const','value':0}
            checked_expression(z)
    roots=set();prefixes={(x['owner'],tuple(x['relative_path'][:i])) for x in sites for i in range(len(x['relative_path'])+1)}
    for s in sites:
        path=s['relative_path'];owner=s['owner']
        need(owner!=request['definition_id'],'E_SCOPE','recursive migrated direct site requires separate plan')
        need(len(path)>=3 and path[0]=='body' and type(path[1])is int and path[2]=='value','E_SCOPE','derived migration currently supports root bind/end values, not conditional/loop tests or branch-local statements')
        root=source['defs'][owner]['body'][path[1]]
        need(root['op'] in ('bind','end'),'E_SCOPE','derived migration only root ordinary bind/end')
        roots.add((owner,path[1]))
    for owner,i in roots:
        pure_expression(source['defs'][owner]['body'][i]['value'])
        # The new caller expressions remain inside the original activation;
        # only root value contexts are lowered. No speculative lazy branch.
        def eager(v,path):
            # A standalone list/record literal may receive the parent port's
            # contextual type witness (e.g. a Map vs a structural record).
            # Moving it to an untyped temporary could erase that evidence.
            # Existing typed references are fine; literal hoisting is not
            # claimed until a typed capture rule exists.
            need(v['op'] not in ('list','record'),'E_SCOPE','context-sensitive aggregate literal cannot be captured without a typed witness')
            if (owner,tuple(path))not in prefixes:return
            if v['op']=='prim' and v.get('name') in ('and','or','select'):
                raise Error('E_SCOPE','lazy/conditional value context requires separate order-preserving lowering')
            for parts,x in kids(v):eager(x,path+parts)
        eager(source['defs'][owner]['body'][i]['value'],['body',i,'value'])

def lower(source,ident,draft,sem,identity_trace=None):
    from signature_draft import family,route_key
    req=draft['request'];fid=req['definition_id'];port=req['port_id']
    validate(source,req,draft['sites'],draft['blockers'])
    need(not draft['blockers'],'E_PENDING','unknown/dynamic references prevent derived migration')
    out=copy.deepcopy(source);out['defs'][fid]['params'][port]=copy.deepcopy(req['type'])
    sites={(s['owner'],tuple(s['relative_path'])):s for s in draft['sites']}
    roots={}
    for owner,path in sites:roots.setdefault(owner,set()).add(path[1])
    prefixes={(owner,path[:i])for owner,path in sites for i in range(len(path)+1)}
    migrations=[];restore=[]
    # Optional identity transport evidence emitted at the SAME construction
    # points as the old lowering. Nothing inferred from equal content.
    def witness(owner,old,new,mode):
        if identity_trace is not None:identity_trace.append({'owner':owner,'old_path':list(old),'new_path':list(new),'mode':mode})
    def every_string(x):
        if isinstance(x,str):yield x
        elif isinstance(x,dict):
            for k,v in x.items():yield k;yield from every_string(v)
        elif isinstance(x,list):
            for v in x:yield from every_string(v)
    for owner,indices in sorted(roots.items()):
        fn=out['defs'][owner];body=[]
        reserved=set(every_string(source['defs'][owner]))|{port}
        counter=0
        for index,stmt in enumerate(source['defs'][owner]['body']):
            if index not in indices:
                witness(owner,['body',index],['body',len(body)],'whole_subtree');body.append(copy.deepcopy(stmt));continue
            start=len(body);prefix=[];temps=[];oldroot=['body',index,'value']
            stem='_bind_derived_'+sha([draft['program'],owner,index])[:20]+'_'
            def bind_expr(v):
                nonlocal counter
                while True:
                    counter+=1;name=stem+str(counter)
                    if name not in reserved:break
                need(counter<=4096,'E_RESOURCE','derived temporary budget')
                reserved.add(name);temps.append(name)
                path=['body',start+len(prefix),'value'];prefix.append({'op':'bind','target':name,'value':v})
                return {'op':'ref','id':name},path
            def walk(v,path):
                # Ordinary expression AST only. Each old subtree occurrence
                # is evaluated in its original eager child order once.
                # Do not expand a subtree without a migrated call: capture
                # its original expression as a whole, once.
                if (owner,tuple(path))not in prefixes:
                    ref,newpath=bind_expr(copy.deepcopy(v));witness(owner,path,newpath,'whole_subtree');return ref
                outv=copy.deepcopy(v)
                for cp,ch in kids(v):
                    ref=walk(ch,path+cp)
                    at(outv,cp[:-1])[cp[-1]]=ref
                site=sites.get((owner,tuple(path)))
                if site:
                    need(sha(v)==site['old_node_sha']and v['op']=='call'and v['target']==fid,'E_STALE','derived old site differs')
                    order=[e['port']for e in outv['args']];need(order==site['old_evaluation_order'],'E_GATE','derived old edge order changed')
                    ports={e['port']:e['value']['id']for e in outv['args']}
                    val=substitute(req['derivation'],ports)
                    outv['args'].append({'port':port,'value':val})
                    result,newpath=bind_expr(outv)
                    witness(owner,path,newpath,'expression_root')
                    migrations.append({'from':owner,'to':fid,'path':path,'new_path':newpath,'before':order,'after':order+[port],'old_node_sha':site['old_node_sha'],'new_node_sha':sha(outv),'action':'derive_from_once_evaluated_old_edges','site_id':site['site_id'],'captured_ports':ports,'new_value_sha256':sha(val)})
                    return result
                result,newpath=bind_expr(outv);witness(owner,path,newpath,'expression_root');return result
            value=walk(stmt['value'],oldroot)
            endstmt=copy.deepcopy(stmt);endstmt['value']=value
            body.extend(prefix);witness(owner,['body',index],['body',len(body)],'statement_root');body.append(endstmt)
            if stmt['op']!='end':
                body.extend({'op':'bind','target':k,'value':None} for k in reversed(temps))
            restore.append((owner,start,len(body),copy.deepcopy(stmt)))
        fn['body']=body
    # Reverse exactly the explicitly recorded replacement statement ranges,
    # then remove the new declared port. This is a lossless old-source check,
    # not a claim that budgets or lifetime of arbitrary effects are unchanged.
    restored=copy.deepcopy(out)
    for owner,start,stop,old in reversed(restore):
        restored['defs'][owner]['body'][start:stop]=[old]
    del restored['defs'][fid]['params'][port]
    need(canon(restored)==canon(source),'E_GATE','derived lowering lost an old source field')
    need(len(migrations)==len(sites) and len({r['site_id']for r in migrations})==len(sites),'E_GATE','incomplete derived site lowering')
    body_detail=None
    if req['body_edit']is not None:
        out,body_detail=sem.replace_expr(out,{'op':'replace_expr','definition_id':fid,**req['body_edit']})
    sem.source_profile(out);sem.ensure_registry(out,ident)
    direct,blockers=family(out,sem,fid)
    need(not blockers and {route_key(x['definition_id'],x['relative_path'])for x in direct}=={route_key(x['from'],x['new_path'])for x in migrations},'E_REFERENCE','new direct caller coverage differs')
    for row in migrations:
        node=at(out['defs'][row['from']],row['new_path'])
        need(sha(node)==row['new_node_sha'] and [x['port']for x in node['args']]==row['after'],'E_GATE','derived actual caller mismatch')
    changed=sorted(k for k in source['defs']if sha(source['defs'][k])!=sha(out['defs'][k]))
    change={'changes':[{'op':'signature_add_derived_v1','definition_id':fid,'port_id':port,'old_definition_sha':req['expected_definition_sha'],'new_definition_sha':sha(out['defs'][fid]),'requested_display_order':draft['new_display_order'],'display_order_not_evaluation_order':True,'body_edit':body_detail,'scope':'exact authorized old-port derivation'}],
      'changed_definitions':changed,'direct_call_migrations':migrations,'identity_registry':ident,'scope':'one complete private source; ordinary ordered pure value lowering; original Project checker and approval/CAS required','signature_draft_sha256':sha(draft),'adapter_components':draft['components']}
    return out,change
