"""One read-only source relation view + shared exact source traversal.

This module does NOT resolve reachability, typecheck, lower, infer indirect
targets, edit source, or manufacture persistent node IDs. The checked linker,
compiler, and authoritative transaction remain authorities. Every result is
bound to an exact canonical input source, and nested paths are locators only.
"""
from __future__ import annotations
import hashlib,json

from experiments.object_view import Error
def need(c,code,msg):
    if not c:raise Error(code,msg)
def canon(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def at(x,path):
    for k in path:x=x[k]
    return x

def locate(b):
    """Exact source routes for bundles AND flat graph schema1/schema2.

    Bundles retain the already-existing qualified DefID (not a path or
    display name lookup). Flat graphs keep their actual local DefID. Module
    moves are physical routing changes; they do not pick a new DefID.
    These IDs are not UUIDs and cannot make arbitrary renames safe.
    """
    need(isinstance(b,dict),'E_SCHEMA','source is not an object')
    schema=b.get('schema')
    out={}
    def sections(block,prefix,package=None,version=None,module=None):
        need(isinstance(block,dict),'E_ORIGIN','source layer is not an object')
        for sect in ('defs','imports'):
            defs=block.get(sect,{})
            need(isinstance(defs,dict),'E_ORIGIN','definition section not a map')
            for d,node in sorted(defs.items()):
                need(isinstance(d,str) and bool(d) and isinstance(node,dict),'E_ORIGIN','invalid source definition')
                q=d if package is None else package+'@'+version+'::'+d
                need(q not in out,'E_ORIGIN','duplicate source origin '+q)
                out[q]=dict(package=package,version=version,module=module,section=sect,definition=d,path=prefix+[sect,d])
    if schema=='bind-bundle-v1':
        packages=b.get('packages')
        need(isinstance(packages,list),'E_SCHEMA','bundle packages not a list')
        coords=set()
        for i,p in enumerate(packages):
            need(isinstance(p,dict),'E_ORIGIN','package not an object')
            package,version=p.get('id'),p.get('version')
            need(isinstance(package,str) and bool(package) and isinstance(version,str) and bool(version),'E_ORIGIN','invalid package coordinate')
            coord=(package,version)
            need(coord not in coords,'E_ORIGIN','duplicate package coordinate')
            coords.add(coord)
            prefix=['packages',i]
            sections(p,prefix,package,version)
            mods=p.get('modules',{})
            need(isinstance(mods,dict),'E_ORIGIN','package modules not a map')
            for m,v in sorted(mods.items()):
                sections(v,prefix+['modules',m],package,version,m)
    else:
        need(type(schema) is int and schema in (1,2),'E_SCHEMA','unsupported source schema')
        need('defs' in b,'E_SCHEMA','flat source lacks defs')
        sections(b,[])
    return out

def target_q(owner,target):
    if isinstance(target,str):
        return target if owner['package'] is None else owner['package']+'@'+owner['version']+'::'+target
    if isinstance(target,dict) and set(target)=={'package','version','def'} and all(isinstance(v,str) and v for v in target.values()):
        return target['package']+'@'+target['version']+'::'+target['def']
    raise Error('E_SCOPE','invalid or dynamic semantic target')

# The exact semantic-position walker formerly in bundle_store. Extend its
# vocabulary to typed numeric source v2; constants are still opaque values.
RULES={
    'definition':{'params':'type_map','returns':'type','body':'block'},
    'type':{'list':'type','cell':'type','map':'type','record':'type_map','sum':'type_map','closure':'closure_type'},
    'match_arm':{'body':'block'},
    'closure_type':{'params':'type_map','returns':'type'},
    'edge':{'value':'expr'},
}
EXPR={
    'const':{},'ref':{},'call':{'args':'edges'},'closure':{'captures':'edges'},
    'invoke':{'value':'expr','args':'edges'},'record':{'fields':'expr_map','type':'type'},
    'variant':{'type':'type','value':'expr'},'attempt':{'value':'expr'},
    'list':{'items':'expr_list'},'prim':{'args':'expr_list'},
    'const_int':{'type':'type'},
    'int_binary':{'args':'expr_list'},'bit_binary':{'args':'expr_list'},
    'bit_unary':{'args':'expr_list'},'shift':{'args':'expr_list'},
    'int_compare':{'args':'expr_list'},'cast_int':{'value':'expr','to':'type'},
    'const_float':{'type':'type'},'float_binary':{'args':'expr_list'},
    'float_unary':{'args':'expr_list'},'float_compare':{'args':'expr_list'},'cast_numeric':{'value':'expr','to':'type'},
}
STMT={
    'bind':{'value':'expr'},'end':{'value':'expr'},'emit':{'value':'expr','target':'expr'},
    'activate':{'cond':'expr','body':'block','else':'block'},'atomic':{'body':'block'},
    'match':{'value':'expr','cases':'match_arms'},
    'wait':{'timeout':'expr'},'join':{'group':'expr'},'spawn':{'group':'expr','args':'edges'},
}
# Exact ordinary grammar metadata. This is a source projection, not type checking.
# In strict reads, unknown semantic fields fail closed instead of reporting a
# complete scan while skipping a future operation-bearing field.
EXPR_META={
    'const':({'value'},set()),'ref':({'id'},set()),'call':({'target','args'},set()),
    'closure':({'target','captures'},set()),'invoke':({'value','args'},set()),
    'record':({'fields'},{'type'}),'list':({'items'},set()),'prim':({'name','args'},set()),
    'variant':({'type','case','value'},set()),'attempt':({'value'},set()),
    'const_int':({'type','bits_hex'},set()),'const_float':({'type','bits_hex'},set()),
    'int_binary':({'operator','overflow','args'},set()),'bit_binary':({'operator','args'},set()),
    'bit_unary':({'operator','args'},set()),'shift':({'operator','count_policy','args'},set()),
    'int_compare':({'operator','args'},set()),'cast_int':({'value','to','mode'},set()),
    'float_binary':({'operator','args'},set()),'float_unary':({'operator','args'},set()),
    'float_compare':({'operator','args'},set()),'cast_numeric':({'value','to','mode'},set()),
}
STMT_META={
    'bind':({'target','value'},set()),'end':({'value'},{'reason','target'}),
    'emit':({'event','value'},{'target'}),'activate':({'mode','cond','body'},{'else'}),
    'atomic':({'body'},{'id'}),'match':({'value','cases'},set()),
    'wait':({'event','target'},{'timeout'}),'join':({'group','target'},set()),
    'spawn':({'group','target','args'},{'bind'}),
}
def exact_fields(node,required,optional,path):
    need(required<=set(node)<=required|optional,'E_SCOPE','unsupported/missing semantic fields at '+str(path))

def semantic_nodes(node,path=(),kind='definition',*,strict=False):
    if kind in ('block','expr_list','edges'):
        if strict:need(isinstance(node,list),'E_SCHEMA','expected ordered '+kind+' at '+str(path))
        if isinstance(node,list):
            for i,v in enumerate(node):yield from semantic_nodes(v,path+(i,),{'block':'stmt','expr_list':'expr','edges':'edge'}[kind],strict=strict)
        return
    if kind in ('expr_map','type_map','match_arms'):
        if strict:need(isinstance(node,dict),'E_SCHEMA','expected map '+kind+' at '+str(path))
        if isinstance(node,dict):
            for k,v in sorted(node.items()):yield from semantic_nodes(v,path+(k,),{'expr_map':'expr','type_map':'type','match_arms':'match_arm'}[kind],strict=strict)
        return
    if not isinstance(node,dict):
        if strict:need(kind=='type' and isinstance(node,str),'E_SCHEMA','expected semantic '+kind+' object at '+str(path))
        return
    yield path,kind,node
    if kind in ('stmt','expr'):
        table=EXPR if kind=='expr' else STMT;op=node.get('op')
        need(isinstance(op,str) and op in table,'E_SCOPE','unsupported semantic op for exact source traversal: '+str(op))
        rule=table[op]
        if strict:
            required,optional=(EXPR_META if kind=='expr' else STMT_META)[op]
            exact_fields(node,required|{'op'},optional,path)
    else:
        rule=RULES[kind]
        if strict:
            if kind=='definition' and 'body'in node:exact_fields(node,{'params','returns','body'},{'exits','type_params'},path)
            elif kind=='edge':exact_fields(node,{'port','value'},set(),path)
            elif kind=='match_arm':exact_fields(node,{'body'},{'bind'},path)
            elif kind=='closure_type':exact_fields(node,{'params','returns'},{'target','type_params'},path)
            elif kind=='type':
                keys=set(node)
                structural=(len(keys)==1 and keys<=set(rule))
                atom=((keys in ({'kind','bits','signed'},{'kind','bits'},{'kind'}) and isinstance(node['kind'],str)) or (keys in ({'resource'},{'alias'}) and isinstance(next(iter(node.values())),str)))
                need(structural or atom,'E_SCOPE','unsupported type projection at '+str(path))

    for k,t in rule.items():
        if k in node:
            if strict and kind=='stmt' and node.get('op')=='bind' and k=='value' and node[k] is None:continue
            yield from semantic_nodes(node[k],path+(k,),t,strict=strict)

def _object(oid,origin,node,include_body=False):
    p=node.get('params',{})
    need(isinstance(p,dict),'E_SCHEMA','params not a map')
    # Do not invent ABI order from a map: actual ordered call edges remain
    # separate; ports here are the stable map identity.
    row={'id':oid,'kind':'definition' if origin['section']=='defs' else 'import',
        'origin':origin,'fingerprint':sha(node),
        'ports':[{'id':k,'type':v} for k,v in sorted(p.items())],
        'returns':node.get('returns'),'exits':node.get('exits',['value']),
        'type_params':node.get('type_params',[])}
    if include_body:row['source_object']=node
    return row

def _ref_rows(source,origins,owners):
    """Explicit references, not a callgraph inference. Include all source
    defs in a reverse search, not only a linked entry's reachable subset."""
    dynamic=0
    rows=[]
    for oid in owners:
        o=origins[oid]
        if o['section']!='defs':continue
        obj=at(source,o['path']);need(isinstance(obj,dict)and 'body'in obj,'E_SCOPE','definition has no traversable body')
        for rel,kind,n in semantic_nodes(obj,strict=True):
            op=n.get('op')
            if kind=='expr' and op=='invoke':
                dynamic+=1
                ref_kind='invoke';target=None;edge_key='args'
            elif kind=='expr' and op in ('call','closure'):
                ref_kind=op;target=target_q(o,n.get('target'));edge_key='args' if op=='call' else 'captures'
            elif kind=='stmt' and op=='spawn':
                ref_kind=op;target=target_q(o,n.get('target'));edge_key='args'
            elif kind=='closure_type' and 'target' in n:
                ref_kind='closure_type';target=target_q(o,n['target']);edge_key=None
            else:continue
            edges=n.get(edge_key,[]) if edge_key else []
            need(isinstance(edges,list) and all(isinstance(v,dict) and isinstance(v.get('port'),str) for v in edges),'E_SCHEMA','malformed ordered relation edges')
            rows.append({'owner':oid,'relation':ref_kind,'target':target,
                         'target_status':'dynamic_unknown' if target is None else ('present_source' if target in origins else 'unresolved_source'),
                         'locator':o['path']+list(rel),'node_fingerprint':sha(n),
                         'port_order':[v['port'] for v in edges]})
    return rows,dynamic

def query(source,request,*,authority=None,connection_gate=None):
    """One selector protocol: select exact object, follow a relation, page.
    Full response JSON is byte-bounded. Source-only; never a validation gate.
    """
    need(isinstance(request,dict),'E_QUERY','query request must be object')
    allowed={'select','relation','expand','anchor','offset','limit','max_bytes','expected_source_sha256','port','to'}
    need(set(request)<=allowed,'E_QUERY','unknown selector field')
    oid=request.get('select')
    relation=request.get('relation','contains' if oid is None else 'self')
    expand=request.get('expand',False)
    anchor=request.get('anchor')
    off=request.get('offset',0);limit=request.get('limit',20);cap=request.get('max_bytes',8192)
    need((oid is None or isinstance(oid,str)) and relation in ('self','contains','incoming','outgoing','connect') and type(expand) is bool,'E_QUERY','invalid relation selector')
    need(type(off)is int and off>=0 and type(limit)is int and 1<=limit<=100 and type(cap)is int and 2048<=cap<=65536,'E_QUERY','invalid pagination bounds')
    need(not expand or (relation=='self' and oid is not None),'E_QUERY','expand requires one selected object')
    need(relation=='connect' or not ({'port','to'}&request.keys()),'E_QUERY','connection endpoints require connect relation')
    need(anchor is None or (relation=='self' and oid is not None and isinstance(anchor,dict) and set(anchor)=={'locator','node_fingerprint'}),'E_QUERY','anchor requires selected semantic object and self relation')
    source_sha=sha(source)
    expected=request.get('expected_source_sha256')
    need((off==0 and anchor is None) or expected is not None,'E_QUERY','paging/anchored expansion requires expected_source_sha256')
    need(expected is None or expected==source_sha,'E_STALE','source revision changed')
    origins=locate(source)
    need(oid is None or oid in origins,'E_NOT_FOUND','exact definition/import ID not found')
    need(oid is not None or relation=='contains','E_QUERY','relation requires a selected object')
    rowset=[]
    coverage={'authority':'source_projection_only','link_reachability':'not_evaluated',
              'checked_semantics':'not_evaluated','persistent_nested_ids':False,
              'projection_profile':'bind-read-query-v30'}
    if relation=='connect':
        need(connection_gate is not None,'E_GATE','explicit trusted semantic.connect gate required')
        dst=request.get('to');port=request.get('port')
        need(isinstance(port,str) and bool(port) and isinstance(dst,dict) and set(dst)=={'id','port'} and all(isinstance(x,str) and x for x in dst.values()),'E_QUERY','connection requires exact source port and target id/port')
        need(dst['id'] in origins,'E_NOT_FOUND','connection target not found')
        need(not source.get('type_defs'),'E_SCOPE','alias context projection not yet supported')
        adef=at(source,origins[oid]['path']);fdef=at(source,origins[dst['id']]['path'])
        need(not adef.get('type_params') and not fdef.get('type_params'),'E_SCOPE','generic binding context projection not yet supported')
        def declared(d,p,actual=False):
            ports=d.get('params',{});need(isinstance(ports,dict),'E_SCHEMA','declared ports not a map')
            if p=='$return' and actual:
                need(p not in ports and d.get('exits',['value'])==['value'] and 'returns' in d,'E_SCOPE','ambiguous or multiple-exit return projection')
                return d['returns']
            need(p in ports,'E_NOT_FOUND','declared port not found')
            return ports[p]
        actual=declared(adef,port,True);formal=declared(fdef,dst['port'])
        rev=('workspace:'+authority['store_id']+':'+str(authority['revision'])) if authority is not None else ('sha256:'+source_sha)
        req={'program_hash':source_sha,'actual':actual,'formal':formal,
             'actual_endpoint':{'def_id':oid,'port_id':port,'revision':rev},
             'formal_endpoint':{'def_id':dst['id'],'port_id':dst['port'],'revision':rev},'context':{}}
        # Only declared type endpoints from exactly this source are supplied.
        # No user-provided effects or types are admitted as checker evidence.
        # No claim of value-flow or granted memory/foreign authority.
        result=connection_gate(req)
        coverage.update(connection='declared_port_types_only',effect_evidence='not_supplied',permissions='not_inferred')
        rowset=[result]
    elif relation=='self':
        o=origins[oid];node=at(source,o['path'])
        if anchor is None:rowset=[_object(oid,o,node,expand)]
        else:
            loc=anchor['locator']
            need(isinstance(loc,list) and len(loc)<=256 and all(type(k) in (str,int) for k in loc) and loc[:len(o['path'])]==o['path'],'E_QUERY','invalid anchor route')
            wanted=tuple(loc[len(o['path']):])
            matches=[(kind,n) for rel,kind,n in semantic_nodes(node,strict=True) if rel==wanted]
            need(len(matches)==1,'E_NOT_FOUND','anchor is not a semantic node in this owner')
            kind,n=matches[0];fp=sha(n)
            need(anchor.get('node_fingerprint')==fp,'E_STALE','semantic node fingerprint mismatch')
            row={'owner':oid,'kind':kind,'locator':loc,'node_fingerprint':fp}
            if expand:row['source_object']=n
            rowset=[row]
    elif relation=='contains':
        if oid is None:
            rowset=[_object(k,origins[k],at(source,origins[k]['path'])) for k in sorted(origins)]
        else:
            o=origins[oid]
            for rel,kind,n in semantic_nodes(at(source,o['path']),strict=True):
                if not rel:continue
                row={'owner':oid,'kind':kind,'locator':o['path']+list(rel),'node_fingerprint':sha(n)}
                if kind in ('stmt','expr'):
                    row['op']=n['op']
                    # Only compact semantic attributes, no duplicating whole
                    # nested bodies or huge literal records.
                    for k in ('operator','overflow','mode','count_policy','name','id'):
                        if k in n:row[k]=n[k]
                    if n['op'] in ('call','closure','spawn'):row['target']=target_q(o,n.get('target'))
                    if n['op']=='invoke':row['target_status']='dynamic_unknown'
                elif kind=='edge':row['port']=n.get('port')
                rowset.append(row)
    else:
        all_rows,dyn=_ref_rows(source,origins,sorted(origins) if relation=='incoming' else [oid])
        coverage.update(explicit_reference_scan='all_source_definitions' if relation=='incoming' else 'selected_definition',
                        unresolved_dynamic_invokes=dyn,
                        unresolved_static_targets=sum(r['target_status']=='unresolved_source' for r in all_rows),
                        can_rule_out_indirect_callers=False)
        if relation=='incoming':
            # No guessing potential dynamic targets by spelling; they may
            # call this object. Record count across entire scanned scope.
            rowset=[r for r in all_rows if r['target']==oid]
        else:rowset=all_rows
    total=len(rowset)
    need(off<=total,'E_QUERY','offset beyond result')
    out={'ok':True,'mode':'source_object_query','source_sha256':source_sha,'schema':source.get('schema'),
         'select':oid,'relation':relation,'coverage':coverage,
         'total':total,'offset':off,'next_offset':None,'rows':[]}
    if authority is not None:out['authority']=authority
    # Bound the complete canonical JSON payload, with conservative next
    # offset check. A single oversize row requires smaller granularity.
    for row in rowset[off:off+limit]:
        out['rows'].append(row)
        nxt=off+len(out['rows'])
        out['next_offset']=nxt if nxt<total else None
        if len(canon(out))+1>cap:
            out['rows'].pop()
            need(bool(out['rows']),'E_RESOURCE','one relation row exceeds max_bytes; query a smaller projection')
            break
    nxt=off+len(out['rows']);out['next_offset']=nxt if nxt<total else None
    need(len(canon(out))+1<=cap,'E_RESOURCE','query result exceeds max_bytes')
    return out
