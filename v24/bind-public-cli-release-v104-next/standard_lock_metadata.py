"""Derived exact lock-revision metadata over an already verified accepted pin.

The original upgrade Project owns lineage, source, native/business Gate and
CAS. Nothing in this projection authorizes edits, resolves external packages,
creates a successor version or manufactures historical snapshot pins.
"""
from collections import defaultdict
from query_object_view import need,canon,sha,at
PROFILE='standard-0.1-workbench-direct-large-lock-revision'
RELATIONS=('lock-package','lock-revision','lock-port-history')
RECORDS={'lock-package':'lock-package-card','lock-revision':'lock-revision-card','lock-port-history':'lock-port-history-card'}
SCOPE='exact_accepted_lock_revision_metadata_and_explicit_source_sites_not_upgrade_permission_or_runtime'
def coord(p):return p['id']+'@'+p['version']
def target(t):return t['package']+'@'+t['version']+'::'+t['def']
def project(source,snapshot,dp,orig,defs,registry,inv,source_rows,evidence):
    from flat_profile import pin as exact_pin
    r=snapshot['relation_report'];g=snapshot['gate'];proof=r['library_lock_provenance'];history=r['lock_revisions'];here=exact_pin(snapshot)
    need(here['source_sha256']==sha(source) and g['spec_sha']==snapshot['approved_spec_sha'],'E_PIN','original lock accepted source/approval differs')
    # Actual original profile verify_snapshot already checks lineage and native
    # evidence. Rebind this projection to those exact stored immutable values.
    current=sha(proof);prev=r['lock_revision_origin_sha256'];last=0
    packages={};ports={};revisions={};observed=defaultdict(set);package_rows=defaultdict(list);port_rows=defaultdict(list)
    after_pins={x['base_program']['revision']:x['base_program']for x in history};after_pins[here['revision']]=here
    def rec(card,rows):return {'card':card,'rows':rows}
    def package_observation(p):
        c=coord(p);observed[c].add(p['sha256']);return c
    for row in history:
        d=row['draft'];before=row['base_program'];rev=before['revision']+1
        need(last<rev<=here['revision'] and before['store_id']==here['store_id'] and d['base_program']==before and row['before_provenance_sha256']==prev and row['draft_sha256']==sha(d)and row['after_provenance_sha256']==d['candidate_lock_provenance_sha256']and row['approved_spec_sha256']==snapshot['approved_spec_sha'],'E_PIN','exact stored original lock audit chain differs')
        prev=row['after_provenance_sha256'];last=rev
        after=after_pins.get(rev)
        if after is not None:
            need(after['store_id']==here['store_id']and after['source_sha256']==d['candidate_source_sha256'],'E_PIN','exact stored accepted successor source differs')
        # Exact post ProgramPin only if actually supplied by current accepted
        # snapshot or a later immutable lineage base pin. No computed snapshot.
        card={'accepted_revision':rev,'base_program':before,'exact_after_program':after,'candidate_source_sha256':d['candidate_source_sha256'],'candidate_ordinary_source_sha256':d['candidate_ordinary_source_sha256'],'draft_sha256':row['draft_sha256'],'old_lock_sha256':d['old_lock_sha256'],'new_lock_sha256':d['new_lock_sha256'],'before_provenance_sha256':row['before_provenance_sha256'],'after_provenance_sha256':row['after_provenance_sha256'],'approved_spec_sha256':row['approved_spec_sha256'],'original_grant_source':d['grant_source'],'scope':'stored_original_successful_lock_transaction_audit_not_new_draft_or_reexecution'}
        rows=[]
        for x in d['changed_packages']:
            a=package_observation(x['old']);b=package_observation(x['new']);need(a!=b,'E_PIN','exact explicit version replacement')
            z={'kind':'package_transition','accepted_revision':rev,'old_coordinate':a,'new_coordinate':b,**x,'draft_sha256':row['draft_sha256']}
            rows.append(z);package_rows[a].append(z);package_rows[b].append(z)
        for old,new in d['definition_mapping'].items():rows.append({'kind':'definition_mapping','old_definition_id':old,'new_definition_id':new,'body_nodes_changed':old in d['changed_definition_nodes']})
        for v in d['retained_port_mapping']:
            z={'kind':'retained_port_mapping','accepted_revision':rev,**v};rows.append(z);port_rows[v['port_identity']].append(z)
        for x in d['app_call_retargets']:
            z={'kind':'app_call_retarget',**x,'scope':'original_stored_definition_path_old_new_target_and_ordered_ABI_names'}
            if after==here:
                f=x['definition_id'];p=tuple(x['path']);n=at(defs[f],p);nid=inv.get((f,p));dst=target(x['new_target'])
                need(nid is not None and n.get('op')=='call'and n['target']==dst and [defs[dst]['ports'][a['port_id']]['abi_name']for a in n['args']]==x['ordered_named_ports'],'E_PIN','exact accepted successor call site differs from original audit')
                z['exact_current_after_call']={'node_id':nid,'node_sha256':sha(n),'ordered_port_ids':[a['port_id']for a in n['args']]}
            rows.append(z)
        for k,kind in (('retired_node_ids','retired_node_ids'),('allocated_node_ids','allocated_node_ids')):
            ids=d[k]
            need(len(ids)==len(set(ids)),'E_PIN','exact original unique node allocation/retirement audit')
            for j in range(0,len(ids),128):rows.append({'kind':kind,'offset':j,'node_ids':ids[j:j+128],'scope':'original_stored_transaction_audit_not_current_node_status'})
        card['counts']={'changed_packages':len(d['changed_packages']),'definition_mappings':len(d['definition_mapping']),'retained_ports':len(d['retained_port_mapping']),'app_call_retargets':len(d['app_call_retargets']),'retired_nodes':len(d['retired_node_ids']),'allocated_nodes':len(d['allocated_node_ids'])}
        revisions[str(rev)]=rec(card,rows)
    need(prev==current,'E_PIN','exact current lock provenance chain terminus differs')
    app=proof['app'];appkey=coord(app);pinned={coord(p):p for p in proof['locked_dependencies']}
    # Original validator has already checked both ordinary and direct package
    # bytes. For history absent from this pin we only have audited old hashes.
    from standard_locked_import import members
    pkgs={a+'@'+b:v for (a,b),v in members(source).items()}
    need(set(pkgs)==set(pinned)|{appkey},'E_PIN','exact canonical package membership differs')
    for c,p in pinned.items():
        package_observation(p);need(sha(pkgs[c])==p['canonical_direct_sha256'],'E_PIN','exact current canonical dependency bytes differ')
        packages[c]=rec({'package_coordinate':c,'status':'active_locked_dependency','ordinary_package_sha256':p['sha256'],'current_canonical_direct_sha256':p['canonical_direct_sha256'],'write_scope':'fixed_dependency_no_direct_edit_explicit_original_lock_upgrade_required','grant_source':'none_from_library_lock','scope':SCOPE},package_rows[c])
    packages[appkey]=rec({'package_coordinate':appkey,'status':'active_application','formation_app_ordinary_sha256':app['initial_sha256'],'current_canonical_direct_sha256':sha(pkgs[appkey]),'write_scope':'existing_original_owned_source_authority_and_gate_required','grant_source':'none_from_library_lock','scope':SCOPE},package_rows[appkey])
    for c,hashes in observed.items():
        if c not in packages:packages[c]=rec({'package_coordinate':c,'status':'historical_coordinate_not_current','current_dependency':False,'write_scope':'no_current_source_or_external_package_access','grant_source':'none_from_library_lock','scope':'original_stored_lineage_only_use_exact_historical_pin_for_old_source'},package_rows[c])
        packages[c]['card']['observed_ordinary_content_sha256s']=sorted(hashes)
    owners={f:o['package']+'@'+o['version']for f,o in orig.items()}
    for f,n in defs.items():
        pkg=owners[f];packages[pkg]['rows'].append({'kind':'current_definition','definition_id':f,'canonical_definition_sha256':sha(n),'package_coordinate':pkg})
        for display,i in enumerate(n['port_display_order']):
            v=n['ports'][i];need(i not in ports,'E_PIN','exact canonical unique current static PortID')
            card={'port_identity':i,'status':'live','definition_id':f,'package_coordinate':pkg,'declaration':v,'canonical_source_path':orig[f]['path']+['ports',i],'canonical_declaration_sha256':sha(v),'display_index':display,'scope':SCOPE}
            ports[i]=rec(card,port_rows[i])
    for i,v in source['retired_ports'].items():
        need(i not in ports,'E_PIN','exact canonical static tombstone not reused')
        ports[i]=rec({'port_identity':i,'status':'retired','definition_id':v['definition_id'],'explicit_tombstone':v,'canonical_source_path':['retired_ports',i],'canonical_declaration_sha256':sha(v),'scope':SCOPE},port_rows[i])
    for i,rows in port_rows.items():need(not rows or i in ports,'E_PIN','retained PortID audit no current declaration or exact tombstone')
    for row in source_rows:
        # This original lock authority is ordinary pure and explicitly
        # refuses owned callable upgrades. No runtime targets inferred.
        if row['relation']!='call':continue
        dst=row['target'];a=owners[row['owner']];b=owners[dst];edges=row['stable_call']['evaluation_edges']
        if a!=b:
            packages[b]['rows'].append({'kind':'current_explicit_incoming_call','owner_definition_id':row['owner'],'owner_package_coordinate':a,'target_definition_id':dst,'call_node_id':row['reference_node_id'],'call_node_sha256':row['node_fingerprint'],'evaluation_edges':edges,'scope':'canonical_source_ordered_edges_not_runtime_execution'})
        for edge in edges:
            i=edge['port_identity'];p=ports.get(i)
            need(p is not None and p['card']['status']=='live'and p['card']['definition_id']==dst,'E_PIN','exact current retained target PortID owner differs')
            p['rows'].append({'kind':'current_ordered_call_edge','owner_definition_id':row['owner'],'target_definition_id':dst,'call_node_id':row['reference_node_id'],'call_node_sha256':row['node_fingerprint'],**edge,'scope':'canonical_source_ordered_edges_not_runtime_execution'})
    for m in (packages,ports,revisions):
        for x in m.values():x['rows'].sort(key=canon)
    evidence['lock_revision_lineage']={'origin_sha256':r['lock_revision_origin_sha256'],'current_provenance_sha256':current,'revision_count':len(history),'exact_lineage_sha256':sha(history),'stored_native_gate_sha256':sha(g['native_upgrade_gate']),'scope':SCOPE}
    records={'lock-package':packages,'lock-revision':revisions,'lock-port-history':ports}
    return {'lock_metadata_directory':{k:sorted(v)for k,v in records.items()},'lock_metadata_records':records}
