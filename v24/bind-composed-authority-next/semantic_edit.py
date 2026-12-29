"""General exact deltas on ordinary flat Bind source. No checker/authority.
All candidates must pass existing FlatEngine+approved policy+Project CAS.
Operations work on stable DefID/PortID and actual semantic node paths, not
arbitrary JSON paths. Retired IDs are recorded by the profile, not inferred.
"""
from __future__ import annotations
import copy
from flat_profile import Error,need,sha,at,semantic_nodes,replace_expr,source_profile
MAX_IDS=16384

def named(x):return isinstance(x,str) and 0<len(x.encode('utf8'))<=512 and '\x00' not in x

def registry(value=None):
    x=copy.deepcopy(value) if value is not None else {'retired_definitions':[],'retired_ports':[]}
    need(isinstance(x,dict) and set(x)=={'retired_definitions','retired_ports'},'E_STORE','invalid editor identity registry')
    d=x['retired_definitions'];p=x['retired_ports']
    need(isinstance(d,list)and isinstance(p,list)and len(d)+len(p)<=MAX_IDS and all(named(i)for i in d)and all(isinstance(a,list)and len(a)==2 and all(named(i)for i in a)for a in p),'E_RESOURCE','retired identity registry bound')
    need(sorted(set(d))==d and sorted({tuple(a)for a in p})==[tuple(a)for a in p],'E_STORE','invalid/lost retired identity')
    return x

def ensure_registry(source,r):
    r=registry(r);need(not(set(r['retired_definitions'])&set(source['defs'])),'E_ID_RETIRED','retired definition reused')
    for fid,p in r['retired_ports']:need(fid not in source['defs']or p not in source['defs'][fid]['params'],'E_ID_RETIRED','retired port reused')
    return r

def reference_index(source,ctx=None):
    walk=semantic_nodes if ctx is None else ctx.semantic_nodes
    calls=[];unknown=[];known=[]
    for owner,fn in sorted(source['defs'].items()):
        for path,kind,node in walk(fn):
            if kind not in ('expr','stmt'):continue
            op=node.get('op')
            if op in ('call','spawn','closure'):
                target=node.get('target');row={'definition_id':owner,'relative_path':list(path),'target':target,'op':op,'old_node_sha':sha(node),'port_order':[x['port']for x in node.get('captures'if op=='closure'else'args',[])]}
                if isinstance(target,str)and target in source['defs']:
                    known.append(row)
                    if op=='call':calls.append(row)
                else:unknown.append({**row,'reason':'unresolved_direct_reference'})
            elif op=='invoke':unknown.append({'definition_id':owner,'relative_path':list(path),'op':op,'old_node_sha':sha(node),'reason':'dynamic_invocation_unknown'})
    return calls,known,unknown

def conflict(code,message,details):
    e=Error(code,message);e.evidence={'conflict':details,'publication':'not_published'};raise e

def exact_node(source,fid,req,kind,ctx=None):
    walk=semantic_nodes if ctx is None else ctx.semantic_nodes
    path=req['relative_path'];need(isinstance(path,list)and 0<len(path)<=192 and all(type(k)in(int,str)and (type(k)is str or k>=0)for k in path),'E_EDIT','invalid revision-relative semantic position')
    n=next((n for p,k,n in walk(source['defs'][fid])if list(p)==path and k in kind),None)
    need(n is not None and sha(n)==req['old_node_sha'],'E_STALE','exact semantic position/fingerprint changed');return n

def body_fingerprint(source,fid,req):
    need(fid in source['defs'],'E_REFERENCE','unknown stable definition')
    need(sha(source['defs'][fid])==req['expected_definition_sha'],'E_STALE','exact definition fingerprint changed')

def expression(v):return isinstance(v,dict)and isinstance(v.get('op'),str)

def apply_one(source,req,ident,ctx=None):
    walk=semantic_nodes if ctx is None else ctx.semantic_nodes
    check_profile=source_profile if ctx is None else ctx.source_profile
    replace=replace_expr if ctx is None else ctx.replace_expr
    if ctx is not None and isinstance(req,dict) and req.get('op') in ('add_type_def','replace_type_def'):
        b,detail=ctx.edit_type(source,req);check_profile(b);ensure_registry(b,ident)
        return b,{'change':detail,'touched':[],'direct_call_migrations':[]}
    need(isinstance(req,dict),'E_EDIT','semantic edit must be an object');op=req.get('op');fid=req.get('definition_id')
    need(named(fid),'E_EDIT','stable DefID required')
    schemas={
      'replace_expr':{'op','definition_id','relative_path','old_node_sha','value'},
      'add_definition':{'op','definition_id','definition'},
      'remove_definition':{'op','definition_id','expected_definition_sha'},
      'add_port':{'op','definition_id','expected_definition_sha','port','type','default_literal'},
      'remove_port':{'op','definition_id','expected_definition_sha','port'},
      'retype_port':{'op','definition_id','expected_definition_sha','port','type'},
      'bind_call_port':{'op','definition_id','relative_path','old_node_sha','port','value'},
      'redirect_call':{'op','definition_id','relative_path','old_node_sha','target'}}
    need(op in schemas and set(req)==schemas[op],'E_EDIT','unknown semantic edit or extra fields; policy/entry not editable here')
    b=copy.deepcopy(source);defs=b['defs'];calls=[];touched={fid};change={'op':op,'definition_id':fid};known=[];unknown=[]
    if op=='add_definition':
        need(fid not in defs,'E_ID','stable DefID already exists');need(fid not in ident['retired_definitions'],'E_ID_RETIRED','retired definition ID cannot be reused')
        v=req['definition'];need(isinstance(v,dict)and {'params','returns','body'}<=set(v),'E_EDIT','explicit ordinary definition needed');defs[fid]=copy.deepcopy(v)
        change['new_definition_sha']=sha(v);change['business_observation']='new definition checked by actual compiler; separate configured cases may not invoke it'
    elif op=='replace_expr':
        b,detail=replace(source,req);change.update(detail)
    elif op in ('bind_call_port','redirect_call'):
        need(fid in defs,'E_REFERENCE','unknown source definition');old=exact_node(source,fid,req,('expr',),ctx);need(old.get('op')=='call'and isinstance(old.get('target'),str)and old['target']in defs,'E_SCOPE','only actual static ordinary call connection admitted')
        n=at(defs[fid],req['relative_path']);before=[a['port']for a in n['args']];target=n['target']
        if op=='bind_call_port':
            p=req['port'];need(named(p)and p in defs[target]['params']and before.count(p)==1 and expression(req['value']),'E_PORT','exact existing destination port and explicit expression required')
            edge=next(a for a in n['args']if a['port']==p);edge['value']=copy.deepcopy(req['value']);change['port']=p
        else:
            t=req['target'];need(named(t)and t in defs,'E_REFERENCE','new stable target not found')
            if set(before)!=set(defs[t]['params'])or len(before)!=len(defs[t]['params']):conflict('E_PORT','new target ports differ; no guessed remapping',{'old_target':target,'new_target':t,'current_order':before,'required_ports':sorted(defs[t]['params'])})
            n['target']=t;change.update(old_target=target,new_target=t)
        change.update(relative_path=req['relative_path'],old_node_sha=sha(old),new_node_sha=sha(n),preserved_port_order=before)
        calls.append({'from':fid,'to':n['target'],'path':req['relative_path'],'before':before,'after':[a['port']for a in n['args']],'action':op})
    else:
        body_fingerprint(source,fid,req);fn=defs[fid];direct,known,unknown=reference_index(source,ctx)
        linked=[c for c in known if c['target']==fid and c['definition_id']!=fid] if op=='remove_definition'else [c for c in known if c['target']==fid]
        # Unknown dynamic references are deliberately a conflict, not assumed
        # absent. Adding a definition doesn't invalidate any existing edge.
        if unknown:conflict('E_UNKNOWN','unknown dynamic or unresolved reference prevents automatic signature/deletion migration',unknown)
        if op=='remove_definition':
            if source['entry']==fid:conflict('E_REFERENCE','entry definition cannot be removed',{'entry':fid})
            if linked:conflict('E_REFERENCE','definition still has inbound references; reconnect or remove callers first',linked)
            guarded=[i for i,r in source.get('constraints',{}).items()if r.get('target')==fid or r.get('predicate')==fid]
            if guarded:conflict('E_RECONFIRM','definition is referenced by source/approved guard; independent rule migration required',guarded)
            del defs[fid];ident['retired_definitions']=sorted({*ident['retired_definitions'],fid});change['retired_definition_id']=fid
        else:
            port=req['port'];need(named(port),'E_PORT','stable PortID required')
            special=[c for c in linked if c['op']!='call']
            if special:conflict('E_UNKNOWN','closure/spawn binding migration not yet admitted',special)
            if op=='add_port':
                need(port not in fn['params'],'E_PORT','port already exists');need([fid,port]not in ident['retired_ports'],'E_ID_RETIRED','retired port ID cannot be reused');fn['params'][port]=copy.deepcopy(req['type'])
            elif op=='remove_port':
                need(port in fn['params'],'E_PORT','port not found')
                refs=[list(p)for p,k,n in walk(fn)if k=='expr'and n.get('op')=='ref'and n.get('id')==port]
                if refs:conflict('E_PORT_IN_USE','body references removed port; explicit source edit needed',{'def_id':fid,'port':port,'refs':refs})
                del fn['params'][port];ident['retired_ports']=[list(a)for a in sorted({tuple(a)for a in ident['retired_ports']}|{(fid,port)})]
            else:
                need(port in fn['params'],'E_PORT','port not found');fn['params'][port]=copy.deepcopy(req['type'])
            for c in linked:
                n=at(defs[c['definition_id']],c['relative_path']);need(sha(n)==c['old_node_sha'],'E_STALE','actual call changed during migration');before=[x['port']for x in n['args']]
                if op=='add_port':
                    need(port not in before,'E_PORT','new port already connected');n['args'].append({'port':port,'value':{'op':'const','value':copy.deepcopy(req['default_literal'])}});action='append_explicit_literal'
                elif op=='remove_port':
                    es=[x for x in n['args']if x['port']==port]
                    if len(es)!=1 or es[0]['value'].get('op')!='const':conflict('E_EFFECT','refuse dropping nonliteral argument evaluation',c)
                    n['args']=[x for x in n['args']if x['port']!=port];action='remove_unused_literal'
                else:action='recheck_type_no_guessed_conversion'
                touched.add(c['definition_id']);calls.append({'from':c['definition_id'],'to':fid,'path':c['relative_path'],'before':before,'after':[a['port']for a in n['args']],'old_node_sha':c['old_node_sha'],'new_node_sha':sha(n),'action':action})
            change.update(port=port,old_definition_sha=req['expected_definition_sha'],new_definition_sha=sha(fn))
    need(sha(source)!=sha(b),'E_EDIT','semantic edit is a no-op');check_profile(b);ensure_registry(b,ident)
    return b,{'change':change,'touched':sorted(touched),'direct_call_migrations':calls}

def apply(source,req,old_registry,*,context=None):
    ident=ensure_registry(source,old_registry);base=copy.deepcopy(source)
    if isinstance(req,dict)and req.get('op')=='semantic_batch':
        need(set(req)=={'op','edits'}and isinstance(req['edits'],list)and 1<=len(req['edits'])<=16,'E_EDIT','explicit bounded semantic edit batch required');edits=req['edits']
    else:edits=[req]
    reports=[];touched=set();calls=[]
    for op in edits:
        base,r=apply_one(base,op,ident,context);reports.append(r['change']);touched.update(r['touched']);calls.extend(r['direct_call_migrations'])
    need(sha(base)!=sha(source),'E_EDIT','semantic batch final source is unchanged')
    return base,{'changes':reports,'changed_definitions':sorted(touched),'direct_call_migrations':calls,'identity_registry':ident,'scope':'one private source candidate; actual checker and independent publication gate required'}
