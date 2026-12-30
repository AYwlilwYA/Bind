"""Read-only file source projection of actual pinned schema5 constraint evidence.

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
    need(ir['schema']==5 and ir['source_schema']==1 and ir['imports']==[] and ir['atomic_regions']==[],
         'E_UNSUPPORTED','ordinary pure enter/return schema5 constraints only')
    pin=checked.get('checked_ir_sha256')
    need(_digest(pin) and translated.get('checked_ir_sha256')==pin and sha(ir)==pin,
         'E_PIN','actual source check/translation/canonical IR pin mismatch')
    declared=source['constraints'];defs=source['defs']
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
        _fields(decl,('revision','target','predicate','boundary','bindings'),'source relation')
        _fields(check,(*common,'admission'),'checked relation')
        _fields(trans,common,'wire relation')
        need(check['admission']==ADMISSION and decl['boundary'] in ('enter','return') and type(decl['revision']) is int
             and decl['revision']>0 and decl['target'] in defs and decl['predicate'] in defs,
             'E_PIN','invalid exact concrete ordinary relation endpoint/admission')
        for key in ('revision','target','predicate','boundary'):
            need(canon(decl[key])==canon(check[key])==canon(trans[key]),'E_PIN','relation identity mismatch: '+cid)
        arrays=(decl['bindings'],check['bindings'],trans['bindings'])
        need(all(isinstance(x,list) for x in arrays) and len({len(x) for x in arrays})==1,
             'E_PIN','complete ordered relation binding coverage mismatch: '+cid)
        ports=defs[decl['predicate']]['params'];target_ports=defs[decl['target']]['params']
        seen=set();bindings=[]
        for index,(s,c,w) in enumerate(zip(*arrays)):
            _fields(s,('port','observe'),'source binding')
            _fields(w,('port','observe','dynamic_type_check'),'wire binding')
            ob=s['observe'];kind=ob.get('kind') if isinstance(ob,dict) else None
            need(kind in ('input','result'),'E_UNSUPPORTED','ordinary input/result observation required')
            _fields(ob,('kind','port' if kind=='input' else 'exit'),'observation')
            _fields(c,('predicate_port','observation','dynamic_type_check',*(['input_port'] if kind=='input' else [])),'checked binding')
            need(s['port'] in ports and s['port'] not in seen and
                 s['port']==c['predicate_port']==w['port'] and c['observation']==kind and canon(ob)==canon(w['observe']) and
                 type(c['dynamic_type_check']) is bool and type(w['dynamic_type_check']) is bool and
                 c['dynamic_type_check']==w['dynamic_type_check'],'E_PIN','checked binding/obligation differs: '+cid)
            seen.add(s['port'])
            if kind=='input':need(ob['port'] in target_ports and c['input_port']==ob['port'],'E_PIN','input PortID differs')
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
            'admission':ADMISSION,'approved_spec':'not_workspace_approved'})
    proof={'grade':'actual_checked_source_runtime_obligations','source_sha256':source_sha,
        'core_sha256':trusted_core_sha,'checked_ir_sha256':pin,'checked_receipt_sha256':sha(checked),
        'translate_receipt_sha256':sha(translated),'admission_profile':PROFILE,
        'checked_ir_serializable':True,'independent_transport_verified':True,
        'not_static_proof':True,'not_business_approval':True}
    return rows,proof
