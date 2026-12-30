"""One generic, exact source-editor algorithm with explicit source adapters.

Legacy pinned workspace editors stay byte-unchanged. This successor does not
flatten/persist source or infer a new target by spelling. Adapters return views
of actual definitions and exact source nodes; the private candidate alone is
mutated. Language admission remains the real existing compiler and Project.
"""
from __future__ import annotations
import copy
from flat_profile import Error,need,sha,at,semantic_nodes,replace_expr,source_profile
from semantic_edit import registry,named,expression,conflict

class FlatSource:
    def definitions(self,s):return s['defs']
    def entry(self,s):return s['entry']
    def signature_references(self,s):
        from semantic_edit import reference_index
        _,known,unknown=reference_index(s)
        return known,unknown
    def target(self,s,f,n):return n.get('target')
    def set_target(self,s,f,n,t):n['target']=t
    def insert(self,s,f,v,placement):need(placement is None,'E_EDIT','flat definition has no package placement');s['defs'][f]=copy.deepcopy(v)
    def remove(self,s,f):del s['defs'][f]
    def guard_refs(self,s,f):return [i for i,r in s.get('constraints',{}).items()if r.get('target')==f or r.get('predicate')==f]
    semantic_nodes=staticmethod(semantic_nodes)
    source_profile=staticmethod(source_profile)
    def replace_expr(self,s,q,p,v):parent=at(self.definitions(s)[q],p[:-1]);parent[p[-1]]=copy.deepcopy(v)

SCHEMAS={
 'replace_expr':{'op','definition_id','relative_path','old_node_sha','value'},
 'add_definition':{'op','definition_id','definition'},
 'remove_definition':{'op','definition_id','expected_definition_sha'},
 'add_port':{'op','definition_id','expected_definition_sha','port','type','default_literal'},
 'remove_port':{'op','definition_id','expected_definition_sha','port'},
 'retype_port':{'op','definition_id','expected_definition_sha','port','type'},
 'bind_call_port':{'op','definition_id','relative_path','old_node_sha','port','value'},
 'redirect_call':{'op','definition_id','relative_path','old_node_sha','target'}}

def ensure_ids(s,ident,context):
    d=context.definitions(s);r=registry(ident)
    need(not(set(r['retired_definitions'])&set(d)),'E_ID_RETIRED','retired definition reused')
    for f,p in r['retired_ports']:need(f not in d or p not in d[f]['params'],'E_ID_RETIRED','retired port reused')
    return r

def anchored(s,f,req,context):
    path=req['relative_path'];need(isinstance(path,list)and 0<len(path)<=192 and all(type(k)in(int,str)and(type(k)is str or k>=0)for k in path),'E_EDIT','invalid revision-relative semantic position')
    n=next((n for p,k,n in context.semantic_nodes(context.definitions(s)[f])if list(p)==path and k=='expr'),None)
    need(n is not None and sha(n)==req['old_node_sha'],'E_STALE','exact semantic position/fingerprint changed');return n

def apply_one(source,req,ident,ctx):
    need(isinstance(req,dict),'E_EDIT','semantic edit must be an object');op=req.get('op');fid=req.get('definition_id')
    need(named(fid),'E_EDIT','stable DefID required')
    fields=SCHEMAS.get(op)
    need(fields is not None and (set(req)==fields or (op=='add_definition' and set(req)==fields|{'placement'})),'E_EDIT','unknown operation or extra fields')
    b=copy.deepcopy(source);defs=ctx.definitions(b);olddefs=ctx.definitions(source);calls=[];touch={fid};change={'op':op,'definition_id':fid}
    if op=='add_definition':
        need(fid not in defs,'E_ID','stable DefID already exists');need(fid not in ident['retired_definitions'],'E_ID_RETIRED','retired definition ID cannot be reused')
        v=req['definition'];need(isinstance(v,dict)and {'params','returns','body'}<=set(v),'E_EDIT','explicit ordinary definition needed')
        ctx.insert(b,fid,v,req.get('placement'));change['new_definition_sha']=sha(v);change['placement']=req.get('placement')
    else:
        need(fid in defs,'E_REFERENCE','unknown stable definition')
        if op in ('replace_expr','bind_call_port','redirect_call'):
            old=anchored(source,fid,req,ctx);path=req['relative_path'];n=at(defs[fid],path)
            if op=='replace_expr':
                need(expression(req['value']),'E_EDIT','explicit ordinary expression required')
                ctx.replace_expr(b,fid,path,req['value']);n=at(ctx.definitions(b)[fid],path)
            else:
                need(old.get('op')=='call','E_SCOPE','actual ordinary static call required');target=ctx.target(source,fid,old);before=[a['port']for a in n['args']]
                need(target in olddefs,'E_SCOPE','actual resolved ordinary definition required')
                if op=='bind_call_port':
                    port=req['port'];need(named(port)and port in defs[target]['params'] and before.count(port)==1 and expression(req['value']),'E_PORT','exact destination port and explicit expression required')
                    next(a for a in n['args']if a['port']==port)['value']=copy.deepcopy(req['value']);change['port']=port
                else:
                    t=req['target'];need(named(t)and t in defs,'E_REFERENCE','new stable target not found')
                    if set(before)!=set(defs[t]['params'])or len(before)!=len(defs[t]['params']):conflict('E_PORT','new target ports differ; no guessed remapping',{'old_target':target,'new_target':t,'current_order':before,'required_ports':sorted(defs[t]['params'])})
                    ctx.set_target(b,fid,n,t);change.update(old_target=target,new_target=t)
                change['preserved_port_order']=before
                calls.append({'from':fid,'to':ctx.target(b,fid,n),'relative_path':path,'before':before,'after':[a['port']for a in n['args']],'action':op,'old_node_sha':sha(old),'new_node_sha':sha(n)})
            change.update(relative_path=path,old_node_sha=sha(old),new_node_sha=sha(n))
        else:
            need(sha(olddefs[fid])==req['expected_definition_sha'],'E_STALE','exact definition fingerprint changed')
            fn=defs[fid];known,unknown=ctx.signature_references(source)
            if unknown:conflict('E_UNKNOWN','unknown/dynamic references prevent safe automatic interface migration',unknown)
            linked=[c for c in known if c['target']==fid and(op!='remove_definition'or c['definition_id']!=fid)]
            if op=='remove_definition':
                if ctx.entry(source)==fid:conflict('E_REFERENCE','entry definition cannot be removed',{'entry':fid})
                if linked:conflict('E_REFERENCE','definition still has inbound references',linked)
                guarded=ctx.guard_refs(source,fid)
                if guarded:conflict('E_RECONFIRM','definition referenced by guard/approval',guarded)
                ctx.remove(b,fid);ident['retired_definitions']=sorted({*ident['retired_definitions'],fid});change['retired_definition_id']=fid
            else:
                port=req['port'];need(named(port),'E_PORT','stable PortID required')
                special=[c for c in linked if c['op']!='call']
                if special:conflict('E_UNKNOWN','closure/spawn migration not admitted',special)
                if op=='add_port':
                    need(port not in fn['params'],'E_PORT','port exists');need([fid,port]not in ident['retired_ports'],'E_ID_RETIRED','retired port ID cannot be reused');fn['params'][port]=copy.deepcopy(req['type'])
                elif op=='remove_port':
                    need(port in fn['params'],'E_PORT','port not found')
                    refs=[list(p)for p,k,n in ctx.semantic_nodes(fn)if k=='expr'and n.get('op')=='ref'and n.get('id')==port]
                    if refs:conflict('E_PORT_IN_USE','body references removed port; explicit source edit needed',{'def_id':fid,'port':port,'refs':refs})
                    del fn['params'][port];ident['retired_ports']=[list(a)for a in sorted({tuple(a)for a in ident['retired_ports']}|{(fid,port)})]
                else:
                    need(port in fn['params'],'E_PORT','port not found');fn['params'][port]=copy.deepcopy(req['type'])
                for c in linked:
                    n=at(defs[c['definition_id']],c['relative_path']);need(sha(n)==c['old_node_sha'],'E_STALE','actual call changed during migration');before=[e['port']for e in n['args']]
                    if op=='add_port':
                        need(port not in before,'E_PORT','port already linked');n['args'].append({'port':port,'value':{'op':'const','value':copy.deepcopy(req['default_literal'])}});action='append_explicit_literal'
                    elif op=='remove_port':
                        es=[e for e in n['args']if e['port']==port]
                        if len(es)!=1 or es[0]['value'].get('op')!='const':conflict('E_EFFECT','refuse dropping nonliteral argument evaluation',c)
                        n['args']=[e for e in n['args']if e['port']!=port];action='remove_unused_literal'
                    else:action='recheck_type_no_guessed_conversion'
                    touch.add(c['definition_id']);calls.append({'from':c['definition_id'],'to':fid,'relative_path':c['relative_path'],'before':before,'after':[e['port']for e in n['args']],'old_node_sha':c['old_node_sha'],'new_node_sha':sha(n),'action':action})
                change.update(port=port,old_definition_sha=req['expected_definition_sha'],new_definition_sha=sha(fn))
    need(sha(source)!=sha(b),'E_EDIT','semantic edit is a no-op');ctx.source_profile(b);ensure_ids(b,ident,ctx)
    return b,{'change':change,'touched':sorted(touch),'direct_call_migrations':calls}

def apply(source,req,old_registry,*,context=None):
    ctx=context or FlatSource();ident=ensure_ids(source,old_registry,ctx);b=copy.deepcopy(source)
    if isinstance(req,dict)and req.get('op')=='semantic_batch':
        need(set(req)=={'op','edits'}and isinstance(req['edits'],list)and 1<=len(req['edits'])<=16,'E_EDIT','explicit bounded semantic edit batch required');edits=req['edits']
    else:edits=[req]
    reports=[];touch=set();calls=[]
    for edit in edits:
        b,r=apply_one(b,edit,ident,ctx);reports.append(r['change']);touch.update(r['touched']);calls.extend(r['direct_call_migrations'])
    need(sha(b)!=sha(source),'E_EDIT','semantic batch final source unchanged')
    return b,{'changes':reports,'changed_definitions':sorted(touch),'direct_call_migrations':calls,'identity_registry':ident,'scope':'one private source candidate; actual compiler and independent publication gate required'}
