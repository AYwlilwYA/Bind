"""Read-only actual pinned schema5 guarded state-only source/region projection.

This adapter never grants project/business approval and never modifies a
legacy constraint_view or an authority snapshot. It consumes a real check
and real translate from the same separately pinned common core invocation.
"""
from experiments.object_view import Error, need, canon, sha

PROFILE='source_checked_then_independently_verified_v5'
ADMISSION='checked_runtime_obligation_not_static_proof'
def _digest(x):
    return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)

def _fields(row, expected, what):
    need(isinstance(row,dict) and set(row)==set(expected),'E_PIN',what+' fields differ')

def _atomic_source_sites(defs):
    """Locate only statement containers, never JSON data with op=atomic."""
    sites={};todo=[(fid,fn['body'],['defs',fid,'body']) for fid,fn in defs.items()]
    seen_count=0
    while todo:
        fid,body,loc=todo.pop()
        need(isinstance(body,list),'E_PIN','actual admitted source body is not a statement list')
        for index,node in enumerate(body):
            seen_count+=1;need(seen_count<=1000000,'E_RESOURCE','source projection work bound')
            need(isinstance(node,dict),'E_PIN','source statement must be object')
            at=[*loc,index];op=node.get('op')
            if op=='atomic':
                aid=node.get('id')
                need(isinstance(aid,str) and bool(aid) and (fid,aid) not in sites,'E_PIN','missing or duplicate stable AtomicID')
                sites[fid,aid]={'locator':at,'fingerprint':sha(node)}
                todo.append((fid,node['body'],[*at,'body']))
            elif op=='activate':
                todo.append((fid,node['body'],[*at,'body']))
                if 'else' in node:todo.append((fid,node['else'],[*at,'else']))
            elif op=='match':
                for case,arm in node['cases'].items():
                    todo.append((fid,arm['body'],[*at,'cases',case,'body']))
    return sites

def _region_projection(source, checked, ir):
    declared=_atomic_source_sites(source['defs'])
    actual=checked.get('atomic_regions');wire=ir['atomic_regions']
    need(isinstance(actual,list) and isinstance(wire,list) and bool(wire) and canon(actual)==canon(wire),
         'E_PIN','exact actual checked/serialized guarded region table differs')
    fs={f['id']:f for f in ir['functions']}
    need(len(fs)==len(ir['functions']) and set(fs)==set(source['defs']),'E_PIN','checked definition coverage differs')
    regions={}
    for r in wire:
        _fields(r,('target','id','begin_pc','end_pc','reads','writes','footprint_complete'),'atomic region')
        key=(r['target'],r['id'])
        need(key in declared and key not in regions and r['footprint_complete'] is True and r['target'] in fs,
             'E_PIN','stable guarded region coverage differs')
        a,b=r['begin_pc'],r['end_pc'];code=fs[r['target']]['code']
        need(type(a) is int and type(b) is int and 0<=a<b<len(code),'E_PIN','region checked PC bounds')
        lo,hi=code[a],code[b]
        loc=declared[key]['locator'];path='$'+'/'.join(['',*[str(x).replace('~','~0').replace('/','~1') for x in loc]])
        # A truncated diagnostic locator is not exact source identity.
        need(len(path.encode('utf-8'))<=1024,'E_UNSUPPORTED','guarded region source locator too long for exact checked identity')
        need(lo.get('op')=='atomic_begin' and hi.get('op')=='atomic_end' and
             lo.get('pc')==a and hi.get('pc')==b and lo.get('a')==b and hi.get('a')==a and
             lo.get('path')==hi.get('path')==path,'E_PIN','region source/checked reciprocal PC identity differs')
        for k in ('reads','writes'):
            v=r[k];need(isinstance(v,list) and all(isinstance(x,str) and bool(x) for x in v)
                       and v==sorted(set(v)),'E_PIN','noncanonical actual atomic footprint')
        regions[key]={**r,**declared[key],'dependency_evidence':'actual independent checked lexical region and CellID scope'}
    need(set(regions)==set(declared),'E_PIN','complete atomic source/checked/wire identity coverage differs')
    # Only the existing state-only checked transport scope is admitted.
    need(all(type(f.get('effect_mask'))is int and not f['effect_mask']&~(2|4|8|16|32|256)
             and f.get('exits')==['value'] for f in ir['functions']),
         'E_UNSUPPORTED','only independently admitted ordinary scheduler/state effects in guarded source projection')
    return regions

def project_file(source, checked, translated, source_sha, trusted_core_sha):
    """Return existing public constraint relation rows and independent proof.

    trusted_core_sha comes from the caller's actual core binary pin check,
    not from source or a receipt supplied by the user. Both actual CLI
    receipts are passed unchanged and independently correlated below.
    """
    need(source.get('schema')==1 and isinstance(source.get('defs'),dict) and
         isinstance(source.get('constraints'),dict),'E_SCHEMA','requires flat schema1 source constraints')
    need(_digest(source_sha) and sha(source)==source_sha and _digest(trusted_core_sha),
         'E_PIN','source or actual core pin invalid')
    for receipt,status in ((checked,'checked'),(translated,'translated')):
        need(isinstance(receipt,dict) and receipt.get('ok') is True and receipt.get('status')==status
             and receipt.get('source_kind')=='source_graph' and receipt.get('source_schema')==1
             and receipt.get('source_sha256')==source_sha and receipt.get('resolved_graph_sha256')==source_sha,
             'E_PIN','actual source check/translation does not match exact flat source')
        need(receipt.get('admission_profile')==PROFILE and receipt.get('checked_ir_serializable') is True
             and receipt.get('independent_transport_verified') is True,
             'E_ENGINE','actual independently verified schema5 source admission required')
    ir=translated.get('ir')
    _fields(ir,('schema','source_schema','entry','functions','imports','constraints','atomic_regions'),'checked IR')
    need(ir['schema']==5 and ir['source_schema']==1 and ir['imports']==[] and
         isinstance(ir['atomic_regions'],list) and bool(ir['atomic_regions']),
         'E_UNSUPPORTED','independently checked guarded schema5 required')
    pin=checked.get('checked_ir_sha256')
    need(_digest(pin) and translated.get('checked_ir_sha256')==pin and sha(ir)==pin,
         'E_PIN','actual source check/translation/canonical IR pin mismatch')
    declared=source['constraints'];defs=source['defs'];regions=_region_projection(source,checked,ir);guarded=set()
    actual=checked.get('constraints',[]);wire=ir['constraints']
    need(isinstance(actual,list) and isinstance(wire,list) and
         all(isinstance(x,dict) and isinstance(x.get('id'),str) for x in actual+wire),
         'E_ENGINE','missing actual relation rows')
    aa={x['id']:x for x in actual};ww={x['id']:x for x in wire}
    need(len(aa)==len(actual)==len(ww)==len(wire)==len(declared) and set(aa)==set(ww)==set(declared)
         and [x['id'] for x in wire]==sorted(declared),
         'E_PIN','complete checked and serialized relation identity coverage differs')
    rows=[]
    for cid,decl in sorted(declared.items()):
        check=aa[cid];trans=ww[cid]
        common=('id','revision','target','predicate','boundary','bindings','predicate_dependencies','target_dependencies')
        commit=decl.get('boundary')=='commit'
        _fields(decl,('revision','target','predicate','boundary','bindings',*(['atomic'] if commit else [])),'source relation')
        common=(*common,*(['atomic'] if commit else []))
        _fields(check,(*common,'admission'),'checked relation')
        _fields(trans,common,'wire relation')
        need(check['admission']==ADMISSION and decl['boundary'] in ('enter','return','commit') and type(decl['revision']) is int
             and decl['revision']>0 and decl['target'] in defs and decl['predicate'] in defs,
             'E_PIN','invalid exact concrete ordinary relation endpoint/admission')
        for key in ('revision','target','predicate','boundary',*(['atomic'] if commit else [])):
            need(canon(decl[key])==canon(check[key])==canon(trans[key]),'E_PIN','relation identity mismatch: '+cid)
        if commit:
            region_key=(decl['target'],decl['atomic']);need(region_key in regions,'E_PIN','commit target stable AtomicID missing');guarded.add(region_key)
        arrays=(decl['bindings'],check['bindings'],trans['bindings'])
        need(all(isinstance(x,list) for x in arrays) and len({len(x) for x in arrays})==1,
             'E_PIN','complete ordered relation binding coverage mismatch: '+cid)
        ports=defs[decl['predicate']]['params'];target_ports=defs[decl['target']]['params']
        seen=set();bindings=[]
        for index,(s,c,w) in enumerate(zip(*arrays)):
            _fields(s,('port','observe'),'source binding')
            _fields(w,('port','observe','dynamic_type_check'),'wire binding')
            ob=s['observe'];kind=ob.get('kind') if isinstance(ob,dict) else None
            need(kind in (('before','tentative') if commit else ('input','result')),'E_UNSUPPORTED','constraint observation boundary differs')
            _fields(ob,('kind','cell' if commit else 'port' if kind=='input' else 'exit'),'observation')
            _fields(c,('predicate_port','observation','dynamic_type_check',*(['cell'] if commit else ['input_port'] if kind=='input' else [])),'checked binding')
            need(s['port'] in ports and s['port'] not in seen and
                 s['port']==c['predicate_port']==w['port'] and c['observation']==kind and canon(ob)==canon(w['observe']) and
                 type(c['dynamic_type_check']) is bool and type(w['dynamic_type_check']) is bool and
                 c['dynamic_type_check']==w['dynamic_type_check'],'E_PIN','checked binding/obligation differs: '+cid)
            seen.add(s['port'])
            if commit:
                need(c['cell']==ob['cell'] and ob['cell'] in regions[region_key]['reads'] and c['dynamic_type_check'] is True,
                     'E_PIN','actual CellID observation/dynamic obligation differs')
            elif kind=='input':need(ob['port'] in target_ports and c['input_port']==ob['port'],'E_PIN','input PortID differs')
            else:need(decl['boundary']=='return' and ob['exit']=='value','E_PIN','normal return observation required')
            bindings.append({'predicate_port':s['port'],'observation':ob,'binding_index':index,
                             'dynamic_type_check':c['dynamic_type_check']})
        need(seen==set(ports),'E_PIN','all predicate ports must be covered')
        for key,root in (('predicate_dependencies',decl['predicate']),('target_dependencies',decl['target'])):
            v=check[key]
            need(isinstance(v,list) and all(isinstance(x,str) and x in defs for x in v)
                 and v==sorted(set(v)) and root in v and canon(v)==canon(trans[key]),
                 'E_PIN','complete independently verified dependency closure differs: '+cid)
        rows.append({'kind':'constraint','id':cid,'constraint_revision':decl['revision'],'target':decl['target'],
            'boundary':decl['boundary'],'predicate':decl['predicate'],'bindings':bindings,
            'locator':['constraints',cid],'fingerprint':sha(decl),'predicate_dependencies':check['predicate_dependencies'],
            'target_dependencies':check['target_dependencies'],
            'dependency_evidence':'actual_common_core_independently_verified_schema5_closure',
            'admission':ADMISSION,'approved_spec':'not_workspace_approved',
            **({'atomic':decl['atomic'],'atomic_region':regions[region_key]} if commit else {})})
    need(guarded==set(regions),'E_PIN','not every actual region has a declared commit constraint')
    proof={'grade':'actual_checked_source_runtime_obligations','source_sha256':source_sha,
        'core_sha256':trusted_core_sha,'checked_ir_sha256':pin,'checked_receipt_sha256':sha(checked),
        'translate_receipt_sha256':sha(translated),'admission_profile':PROFILE,
        'checked_ir_serializable':True,'independent_transport_verified':True,
        'not_static_proof':True,'not_business_approval':True,
        'atomic_regions_sha256':sha(ir['atomic_regions']),'region_scope':'actual independently loaded guarded lexical state transition and ordinary scheduler outside proved replay boundary; source locator correlated, no business approval',
        'atomic_region_count':len(regions)}
    return rows,proof
