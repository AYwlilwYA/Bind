"""Destination-owned authenticated cross-Store copy audit, not source authority.

Foreign identities are always qualified by the exact authored historical Pin.
No source workspace access, code lookup, inferred identity or copied approval.
"""
from query_object_view import need,canon,sha,at
from copy_provenance_index import state
PROFILE='standard-0.1-workbench-direct-project-clipboard'
SCOPE='exact_destination_accepted_cross_store_clipboard_audit_foreign_history_recorded_not_current_source_authority'
RELATIONS=('cross-copy-target-origin','cross-copy-source-history','cross-copy-audit-history')
RECORDS={RELATIONS[0]:'cross_target_records',RELATIONS[1]:'cross_source_records',RELATIONS[2]:'cross_audits'}
def coordinate(pin,id):
    return pin['store_id']+':'+pin['snapshot_sha256']+':'+id
def project(snapshot,registry,evidence,local):
    from standard_project_clipboard import cross_history,AUDIT
    from standard_direct_large import canonical_defs
    h=cross_history(snapshot);need(h['schema']==AUDIT,'E_PIN','exact cross clipboard schema')
    audits={};targets={};sources={};accepted=set(registry['live'])|set(registry['retired'])
    defs=canonical_defs(snapshot)
    for a in h['items']:
        k=sha(a);need(k not in audits,'E_PIN','unique accepted cross audit');audits[k]=a
        sp=a['source_program'];dp=a['destination_predecessor'];new=set(a['allocated_node_ids'])
        need(sp['store_id']!=snapshot['store_id'] and dp['store_id']==snapshot['store_id'] and a['destination_store_id']==snapshot['store_id'] and a['approval_copied'] is False,'E_PIN','exact distinct source and target authority')
        by_source={z['source_node_id']:z for z in a['node_mapping']};by_target={z['new_node_id']:z for z in a['node_mapping']};result=a['expression_result_binding'];extra={result['new_binding_node_id']}if result else set()
        need(len(by_source)==len(by_target)==len(a['node_mapping']) and set(by_target)|extra==new and not(set(by_target)&extra) and new<=accepted and not(new&set(local)) and not(new&set(targets)),'E_PIN','exact fresh destination allocation and disjoint local copy audit')
        for z in a['node_mapping']:
            n=z['new_node_id'];src=z['source_node_id'];q=coordinate(sp,src)
            need(z['kind'] in ('stmt','expr','block','case','binder','exit'),'E_PIN','exact accepted cross mapped kind')
            if a['paste_revision']==snapshot['revision']:
                v=registry['live'][n];need(v['definition_id']==a['destination_definition_id'] and canon(v['path'])==canon(z['new_path']) and v['kind']==z['kind'] and sha(at(defs[v['definition_id']],v['path']))==z['new_node_sha256'],'E_PIN','exact current accepted paste destination mapping differs')
            targets[n]={'audit_sha256':k,'mapping':z,'origin_kind':'foreign_mapped_source_node'}
            sources.setdefault(q,[]).append({'audit_sha256':k,'source_program':sp,'source_node_id':src,'mapping':z,'destination_store_id':snapshot['store_id'],'destination_definition_id':a['destination_definition_id'],'paste_revision':a['paste_revision']})
        if result:targets[result['new_binding_node_id']]={'audit_sha256':k,'mapping':None,'origin_kind':'generated_expression_result_binding_no_source_counterpart'}
        def mapped(z):
            m=by_source.get(z['source_node_id']);need(m is not None and z['new_node_id']==m['new_node_id'] and z['new_node_sha256']==m['new_node_sha256'],'E_PIN','exact cross mapping reference/hash differs')
        for e in a['external_bindings']:
            need(sha(e['destination_value'])==e['destination_value_sha256'] and set(e['source_reference_node_ids'])=={z['source_node_id']for z in e['target_references']},'E_PIN','exact explicit cross external binding')
            for z in e['target_references']:mapped(z);need(z['new_node_sha256']==e['destination_value_sha256'],'E_PIN','exact external destination hash')
        for e in a['local_bindings']:
            need(e['source_binding_node_id']in by_source and by_source[e['source_binding_node_id']]['new_node_id']==e['new_binding_node_id'],'E_PIN','exact cross local binder')
            for z in e['references']+e['assignments']:mapped(z)
        for t in a['static_targets']:
            for z in t['calls']:
                mapped(z);need([t['port_mapping'][p]for p in z['source_ordered_port_ids']]==z['destination_ordered_port_ids'],'E_PIN','exact original explicit PortID mapping order')
                if a['paste_revision']==snapshot['revision']:
                    m=by_source[z['source_node_id']];v=at(defs[a['destination_definition_id']],m['new_path'])
                    need(v['target']==t['destination_definition_id'] and [p['port_id']for p in v['args']]==z['destination_ordered_port_ids'],'E_PIN','exact actual target source ordered edges')
    for rr in sources.values():rr.sort(key=lambda z:(z['paste_revision'],z['mapping']['new_node_id']))
    proof={'profile':PROFILE,'cross_history_sha256':sha(h),'cross_history_schema':h['schema'],'paste_count':len(audits),'allocated_target_count':len(targets),'qualified_source_count':len(sources),'scope':SCOPE}
    evidence['cross_clipboard_provenance']=proof
    return {'cross_projection':proof,'cross_audits':audits,'cross_target_records':targets,'cross_source_records':sources}
def proof(rd):
    p=rd.m.get('cross_projection')
    need(rd.m.get('admission')=='exact_accepted_snapshot_original_authority_read' and (rd.m.get('node_registry')or{}).get('profile')==PROFILE and isinstance(p,dict) and p['profile']==PROFILE,'E_SCOPE','exact accepted project clipboard destination index required')
    return p
def audit(rd,k):
    proof(rd);need(rd.has(RELATIONS[2],k),'E_NOT_FOUND','exact cross-project paste audit absent')
    a=rd.get(RELATIONS[2],k);need(sha(a)==k and a['destination_store_id']==rd.pin['store_id'] and a['source_program']['store_id']!=rd.pin['store_id'] and a['approval_copied'] is False,'E_CACHE','exact cross-project accepted audit fingerprint differs')
    return a
def summary(a,k):
    return {'audit_sha256':k,'source_program':a['source_program'],'source_definition_id':a['source_definition_id'],'source_selection':a['source_selection'],'destination_store_id':a['destination_store_id'],'destination_predecessor':a['destination_predecessor'],'destination_definition_id':a['destination_definition_id'],'paste_revision':a['paste_revision'],'template_sha256':a['template_sha256'],'approval_copied':False,'foreign_current_source_state':'unknown_not_read','source_authority_scope':'recorded_exact_historical_source_verified_by_original_paste_not_independently_reread','scope':SCOPE}
def mapped(rd,id,serial,allow_absent=False):
    proof(rd);need(serial(id) is not None,'E_QUERY','exact destination stable NodeID')
    if not rd.has(RELATIONS[0],id):
        need(allow_absent,'E_NOT_FOUND','no original cross-project target identity');return None,None
    rec=rd.get(RELATIONS[0],id);a=audit(rd,rec['audit_sha256']);m=rec['mapping'];card=summary(a,rec['audit_sha256']);card.update(origin_kind=rec['origin_kind'],target_node_id=id,current_target_state=state(rd,id,serial))
    if m:
        need(m in a['node_mapping'] and m['new_node_id']==id,'E_CACHE','exact accepted cross target mapping differs');src=m['source_node_id'];v=card['current_target_state']
        card.update(mapping=m,foreign_source_coordinate=coordinate(a['source_program'],src),current_target_matches_recorded_hash=v.get('node_sha256')==m['new_node_sha256']if v['status']=='live'else None,current_target_matches_recorded_path=v.get('path')==m['new_path']if v['status']=='live'else None,external_binding_facts=[z for z in a['external_bindings']if src in z['source_reference_node_ids']],local_binding_facts=[z for z in a['local_bindings']if src==z['source_binding_node_id']or any(x['source_node_id']==src for x in z['references']+z['assignments'])],static_target_facts=[z for z in a['static_targets']if any(x['source_node_id']==src for x in z['calls'])])
    else:
        need(a['expression_result_binding']['new_binding_node_id']==id,'E_CACHE','exact generated target result differs');card['expression_result_binding']=a['expression_result_binding']
    return card,a
def read(rd,rel,q,serial):
    proof(rd)
    if rel==RELATIONS[0]:v,_=mapped(rd,q,serial);return v,[]
    if rel==RELATIONS[2]:
        a=audit(rd,q);v=summary(a,q);v.update(external_bindings=a['external_bindings'],local_bindings=a['local_bindings'],static_targets=a['static_targets'],expression_result_binding=a['expression_result_binding'],allocated_node_ids=a['allocated_node_ids']);return v,a['node_mapping']
    need(rd.has(RELATIONS[1],q),'E_NOT_FOUND','no accepted exact qualified foreign source coordinate')
    rr=rd.get(RELATIONS[1],q)
    for z in rr:
        need(coordinate(z['source_program'],z['source_node_id'])==q and z['source_program']['store_id']!=rd.pin['store_id'],'E_CACHE','exact qualified foreign reverse posting differs')
    return {'foreign_source_coordinate':q,'foreign_current_source_state':'unknown_not_read','actual_recorded_copy_count':len(rr),'scope':SCOPE},rr
def compare_readers(readers,base,current,id,cap,metrics,serial):
    states=[];events=[];prior=None
    for j,r in enumerate(readers):
        card,a=mapped(r,id,serial,True);row={'program':r.pin,'target_state':state(r,id,serial),'origin':card}
        if prior is not None and prior['origin'] is not None:need(card is not None and card['audit_sha256']==prior['origin']['audit_sha256'],'E_PIN','cross clipboard provenance disappeared or rebound')
        if j and card and prior['origin'] is None:
            b=readers[j-1];need(a['paste_revision']==r.pin['revision'] and canon(a['destination_predecessor'])==canon(b.pin) and prior['target_state']['status']=='absent_from_exact_registry_not_retirement' and row['target_state']['status']=='live','E_PIN','exact adjacent destination predecessor and fresh identity required')
            m=card.get('mapping');v=row['target_state']
            if m:need(v['node_sha256']==m['new_node_sha256'] and canon(v['path'])==canon(m['new_path']) and v['kind']==m['kind'] and v['definition_id']==a['destination_definition_id'],'E_PIN','actual adjacent destination identity/hash differs')
            events.append({'verified_destination_predecessor':b.pin,'accepted_paste_program':r.pin,'source_program':a['source_program'],'foreign_current_source_state':'unknown_not_read','audit_sha256':card['audit_sha256'],'target_node_id':id,'target_before':prior['target_state'],'target_after':v,'origin_kind':card['origin_kind'],'mapping':m,'scope':SCOPE})
        states.append(row);prior=row
    need(any(z['origin']is not None for z in states),'E_NOT_FOUND','exact cross copied target absent')
    res={'ok':True,'schema':'bind-authenticated-copy-history-v1','base_program':base,'current_program':current,'selected_node_id':id,'history_checks':states,'observed_adjacent_paste_events':events,'metrics':metrics,'complete_source_canonical_bytes_if_read_all_selected_revisions':sum(r.m['source_canonical_bytes']for r in readers),'scope':SCOPE,'freshness':'exact_explicit_cached_pins_only_current_head_not_checked','authorization_granted':False,'committed':False}
    need(len(canon(res))+1<=cap,'E_BUDGET','bounded exact cross copy history receipt');return res
