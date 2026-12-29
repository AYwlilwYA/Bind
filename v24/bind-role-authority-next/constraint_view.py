"""Read-only source-constraint projection from an actual common-core Check.

The source already owns the ConstraintID, target, predicate and binding vector.
This module matches the actual checked receipt back to that source. It does not
infer predicate dependencies, type compatibility, business intent or approval.
"""
from experiments.object_view import Error, need, canon, sha

def ensure_supported_locations(source):
    # Only the new flat schema1 top-level relation exists. Look only at
    # actual source declaration containers, never literal data or body
    # records that happen to contain the same spelling.
    def defs(block):
        fs=block.get('defs',{})
        if isinstance(fs,dict):
            need(not any(isinstance(f,dict) and 'constraints' in f for f in fs.values()),
                 'E_UNSUPPORTED','constraint declarations belong to the flat schema1 top-level map')
    defs(source)
    if source.get('schema')=='bind-bundle-v1':
        packs=source.get('packages',[])
        if isinstance(packs,list):
            for p in packs:
                if not isinstance(p,dict):continue
                need('constraints' not in p,'E_UNSUPPORTED','package constraints are not admitted in this authority revision')
                defs(p)
                modules=p.get('modules',{})
                if isinstance(modules,dict):
                    for m in modules.values():
                        if isinstance(m,dict):
                            need('constraints' not in m,'E_UNSUPPORTED','module constraints are not admitted in this authority revision')
                            defs(m)

def rows_from_checked(source, checked, source_sha):
    need(source.get('schema')==1 and isinstance(source.get('constraints'),dict),'E_SCHEMA','constraints supported here only in flat schema1 source')
    need(checked.get('ok') is True and checked.get('source_sha256')==source_sha,'E_PIN','constraint check does not belong to this source')
    declared=source['constraints'];actual=checked.get('constraints',[])
    need(isinstance(actual,list) and all(isinstance(x,dict) and isinstance(x.get('id'),str) for x in actual),'E_ENGINE','missing checked constraint metadata')
    by_id={x['id']:x for x in actual}
    need(len(by_id)==len(actual) and set(by_id)==set(declared),'E_PIN','checked constraint coverage differs from source')
    if declared:
        # Sum and pure guards coexist in the actual checked Program. The current
        # core reports checked_sum_in_memory as the outer profile; require the
        # same exact real constraint rows/bindings below, never rewrite the
        # receipt or infer runtime enforcement from this label.
        need(checked.get('admission_profile') in ('checked_constrained_in_memory','checked_sum_in_memory') and checked.get('checked_ir_serializable') is False,'E_ENGINE','constrained Program admission profile mismatch')
    defs=source['defs'];rows=[]
    for cid,rel in sorted(declared.items()):
        x=by_id[cid]
        need(isinstance(rel,dict) and all(canon(x.get(k))==canon(rel.get(k)) for k in ('revision','target','predicate','boundary')),'E_PIN','constraint declaration and checked identity differ: '+cid)
        need(x.get('admission')=='checked_runtime_obligation_not_static_proof','E_ENGINE','invalid actual constraint admission evidence')
        need(rel['target'] in defs and rel['predicate'] in defs,'E_PIN','checked constraint endpoint missing')
        ds=rel['bindings'];bs=x.get('bindings')
        need(isinstance(ds,list) and isinstance(bs,list) and len(ds)==len(bs),'E_PIN','constraint binding coverage differs')
        bindings=[]
        for i,(a,b) in enumerate(zip(ds,bs)):
            ob=a['observe'];kind=ob['kind']
            need(b.get('predicate_port')==a['port'] and b.get('observation')==kind and type(b.get('dynamic_type_check')) is bool,'E_PIN','checked constraint binding differs')
            if kind=='input':
                need(b.get('input_port')==ob.get('port'),'E_PIN','checked input observation differs')
            elif kind=='result':
                need(ob.get('exit')=='value' and 'input_port' not in b,'E_PIN','checked result observation differs')
            else:raise Error('E_PIN','unknown checked observation')
            bindings.append({'predicate_port':a['port'],'observation':ob,'binding_index':i,
                             'dynamic_type_check':b['dynamic_type_check']})
        pd=x.get('predicate_dependencies');td=x.get('target_dependencies')
        need(all(isinstance(v,list) and all(isinstance(k,str) and k in defs for k in v) and len(set(v))==len(v) for v in (pd,td))
             and rel['predicate'] in pd and rel['target'] in td,
             'E_PIN','checked constraint dependency coverage invalid')
        rows.append({'kind':'constraint','id':cid,'constraint_revision':rel['revision'],
                  'target':rel['target'],'boundary':rel['boundary'],'predicate':rel['predicate'],
                  'bindings':bindings,'locator':['constraints',cid],'fingerprint':sha(rel),
                  'predicate_dependencies':pd,'target_dependencies':td,
                  'dependency_evidence':'actual_common_core_checked_closure','admission':x['admission'],
                  'approved_spec':'not_workspace_approved'})
    return rows

def relevant(rows,select,other=None):
    if select is None:return rows
    if isinstance(select,dict):
        need(set(select)=={'kind','id'} and select['kind']=='constraint' and isinstance(select['id'],str),'E_QUERY','select constraint by exact kind/id')
        result=[r for r in rows if r['id']==select['id']]
        need(bool(result),'E_NOT_FOUND','exact ConstraintID not found')
        return result
    need(isinstance(select,str),'E_QUERY','select exact DefID')
    ids={select}
    if isinstance(other,dict) and isinstance(other.get('id'),str):ids.add(other['id'])
    return [r for r in rows if ids.intersection([r['target'],r['predicate'],*r['predicate_dependencies'],*r['target_dependencies']])]

def evidence(checked,core_sha):
    return {'grade':'actual_checked_source_runtime_obligations' if checked.get('constraints') else 'actual_checked_source_no_constraints',
            'source_sha256':checked['source_sha256'],'core_sha256':core_sha,
            'checked_receipt_sha256':sha(checked),
            'admission_profile':checked.get('admission_profile'),
            'checked_ir_serializable':checked.get('checked_ir_serializable'),
            'independent_transport_verified':checked.get('independent_transport_verified'),
            'not_static_proof':True,'not_business_approval':True}

def relation_query(source,request,rows,proof):
    """Same selector/pagination vocabulary for constraint relation objects."""
    allowed={'select','relation','offset','limit','max_bytes','expected_source_sha256'}
    need(isinstance(request,dict) and set(request)<=allowed,'E_QUERY','invalid constraint relation selector')
    source_sha=sha(source);select=request.get('select')
    if isinstance(select,str):need(select in source['defs'],'E_NOT_FOUND','exact definition not found')
    want=relevant(rows,select);off=request.get('offset',0);limit=request.get('limit',20);cap=request.get('max_bytes',8192)
    expected=request.get('expected_source_sha256')
    need(type(off)is int and 0<=off<=len(want) and type(limit)is int and 1<=limit<=100 and type(cap)is int and 2048<=cap<=65536,'E_QUERY','invalid pagination bounds')
    need(off==0 or expected is not None,'E_QUERY','paging requires expected_source_sha256')
    need(expected is None or expected==source_sha,'E_STALE','source revision changed')
    out={'ok':True,'mode':'source_object_query','source_sha256':source_sha,'schema':1,
         'select':select,'relation':'constraints','offset':off,'total':len(want),'next_offset':None,'rows':[],
         'coverage':{'authority':'source_projection_only','checked_semantics':'actual_checked_source_runtime_obligations',
                     'persistent_nested_ids':False,'approval':'not_workspace_approved'},
         'constraint_evidence':proof}
    for row in want[off:off+limit]:
        out['rows'].append(row);n=off+len(out['rows']);out['next_offset']=n if n<len(want) else None
        if len(canon(out))+1>cap:
            out['rows'].pop()
            need(bool(out['rows']),'E_RESOURCE','one constraint relation exceeds max_bytes; increase max_bytes')
            break
    nxt=off+len(out['rows']);out['next_offset']=nxt if nxt<len(want) else None
    need(len(canon(out))+1<=cap,'E_RESOURCE','constraint relation response exceeds max_bytes')
    return out

def attach(result,request,rows,proof):
    """Keep existing relation rows; attach relevant checked constraints.

    Truncation is explicit and independently pageable via relation=constraints.
    Never silently remove existing source rows or present a partial relation
    as complete. For a very large original page, require smaller base page.
    """
    want=relevant(rows,request.get('select'),request.get('to'))
    cap=request.get('max_bytes',8192)
    block={'evidence':proof,'total':len(want),'rows':[],'complete':False,
           'query_hint':{'relation':'constraints','select':request.get('select'),'expected_source_sha256':result['source_sha256']}}
    result['constraint_relations']=block
    for row in want:
        block['rows'].append(row);block['complete']=len(block['rows'])==len(want)
        if len(canon(result))+1>cap:
            block['rows'].pop();block['complete']=False;break
    block['complete']=len(block['rows'])==len(want)
    block['omitted']=len(want)-len(block['rows'])
    need(len(canon(result))+1<=cap,'E_RESOURCE','source page plus constraint index exceeds max_bytes; smaller source page or relation=constraints')
    return result
