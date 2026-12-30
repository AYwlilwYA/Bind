"""Exact V75 root Gate facts from the original accepted authority.

Build is a full accepted snapshot read; warm compare reads authenticated
bounded root records only, never source, approvals or runtime.
"""
from query_object_view import need,canon,sha
from pathlib import Path
import hashlib
PROFILE='standard-0.1-workbench-direct-multi-entry-edit'
SCOPE='exact_all_original_approved_root_receipts_and_ABI_not_fresh_execution_or_authorization'
def verify_profile(s):
    import standard_multi_edit as me,standard_multi_entry_exported as ex,standard_multi_entry as old
    modules={'multi_entry_graph_editor':me,'multi_entry_exported_project':ex,'multi_entry_project':old,'static_signature_lifecycle':me.sig,'graph_relocation_editor':me.graph,'graph_control_clipboard_editor':me.clip,'original_definition_retirement_editor':me.defs,'definition_lifecycle_editor':me.life,'stable_statement_editor':me.st}
    pins=s['engine_pins']
    need(s['relation_report']['editor_profile']==PROFILE and s['gate']['pins']==pins and all(pins.get(k)==hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()for k,m in modules.items()),'E_PIN','exact V75 accepted root and editor component pins')
    need('multi_entry' in s['gate'] and 'static_port_retirements' in s['relation_report'] and 'graph_edits' in s['relation_report'],'E_PIN','exact V75 accepted histories and all-root gate')
    return PROFILE
def project(s,defs):
    # Original Workspace.read verified source/Gate/policy and every root
    # transport against source; do not regenerate checked IR or claim runtime.
    verify_profile(s);g=s['gate'];m=g['multi_entry'];roots=m['entries'];primary=m['primary']
    need(2<=len(roots)<=32 and primary in roots and set(roots)<=set(defs) and g['checked']==roots[primary]['checked'] and g['projection']['entry_receipt_sha256']==sha({f:e['checked']for f,e in roots.items()}),'E_PIN','exact all-root receipt directory')
    cases={f:[]for f in roots}
    for c in g['cases']:
        f=c['entry']; e=roots[f];need(c['actual_sha256']==c['expected_sha256']and c['actual']['checked_ir_sha256']==c['independent_ir']['checked_ir_sha256']==e['checked_ir_sha256'],'E_PIN','original independently approved root case evidence')
        cases[f].append({k:c[k]for k in ('id','args_sha256','expected_sha256')})
    entries={}
    for f,e in roots.items():
        n=defs[f];c=e['checked'];need(c['entry']==f and c['revision']==s['revision'] and c['source_sha256']==e['transport_source_sha256'] and c['checked_ir_sha256']==e['checked_ir_sha256'] and cases[f],'E_PIN','exact root transport and checked IR')
        abi={'ports':{i:{'abi_name':z['abi_name'],'type':z['type']}for i,z in n['ports'].items()},**{k:n[k]for k in ('returns','exits','type_params')if k in n}}
        entries[f]={'abi_sha256':sha(abi),'checked_ir_sha256':e['checked_ir_sha256'],'transport_source_sha256':e['transport_source_sha256'],'approved_case_count':len(cases[f]),'approved_cases_sha256':sha(cases[f])}
    return {'profile':PROFILE,'primary':primary,'entries':entries,'entry_graph_sha256':m['entry_graph_sha256'],'entry_receipt_sha256':g['projection']['entry_receipt_sha256'],'approved_spec_sha256':s['approved_spec_sha'],'engine_pins_sha256':sha(s['engine_pins']),'role_scoped_definition_count':len(s['source']['role_scope']),'scope':SCOPE}
def proof(rd):
    p=rd.m['standard_projection'].get('multi_root_gate')
    need(rd.m['node_registry']['profile']==PROFILE and isinstance(p,dict)and p['profile']==PROFILE and p['scope']==SCOPE and 2<=len(p['entries'])<=32,'E_SCOPE','exact V75 all-root authenticated metadata')
    return p
def transition(b,a,display=False,ordinary=False):
    u=proof(b);v=proof(a)
    for k in ('profile','primary','approved_spec_sha256','engine_pins_sha256','role_scoped_definition_count'):need(u[k]==v[k],'E_PIN','original all-root authority changed')
    need(set(u['entries'])==set(v['entries']),'E_PIN','approved root set changed')
    if ordinary:need(u['role_scoped_definition_count']==v['role_scoped_definition_count']==0,'E_SCOPE','role-scoped signature/move not admitted')
    if display:need(u['entry_graph_sha256']==v['entry_graph_sha256'],'E_PIN','presentation changed original all-root graph')
    rows=[]
    for f,x in sorted(u['entries'].items()):
        y=v['entries'][f]
        need(all(x[k]==y[k]for k in ('abi_sha256','approved_case_count','approved_cases_sha256')),'E_PIN','original approved root ABI or case scope changed')
        if display:need(x['checked_ir_sha256']==y['checked_ir_sha256'] and x['transport_source_sha256']==y['transport_source_sha256'],'E_PIN','presentation changed actual checked root IR or transport')
        rows.append({'root_definition_id':f,'before':x,'after':y})
    return {'scope':SCOPE,'primary':u['primary'],'approved_spec_sha256':u['approved_spec_sha256'],'all_original_roots_preserved':True,'all_root_abi_and_case_scope_unchanged':True,'all_root_ir_and_transport_unchanged':all(z['before']['checked_ir_sha256']==z['after']['checked_ir_sha256']and z['before']['transport_source_sha256']==z['after']['transport_source_sha256']for z in rows),'roots':rows}
