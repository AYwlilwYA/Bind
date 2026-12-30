"""Exact accepted V73 graph relocation and display permutation metadata.

No current source mutation, lexical planner, runtime equivalence or new
authority. Historical path changes are original audit facts, not inferred
from equal hashes or later coordinates.
"""
from query_object_view import need,canon,sha,at
PROFILE='standard-0.1-workbench-direct-graph-move'
from multi_entry_history_index import PROFILE as MULTI_EDIT, transition as root_transition
PROFILES=(PROFILE,MULTI_EDIT)
SCOPE='exact_original_accepted_graph_relocation_or_display_permutation_not_behavior_equivalence_or_authorization'
RELATIONS=('graph-edit-event','graph-node-move-history','graph-port-display-history')
RECORDS={RELATIONS[0]:'graph_edit_records',RELATIONS[1]:'graph_move_node_records',RELATIONS[2]:'graph_display_port_records'}

def project(snapshot,registry,defs,info,evidence,profile=PROFILE):
    need(profile in PROFILES,'E_SCOPE','exact original graph or V75 authority')
    import standard_graph_move as original
    from standard_direct_large import wire_from_direct
    h=original.history(snapshot);need(h['schema']==original.HISTORY,'E_PIN','exact original graph-edit history schema')
    live=registry['live'];known=set(live)|set(registry['retired']);blocks=info['statement_block_records'];events={};nodes={};ports={}
    wire=sha(wire_from_direct(snapshot['source'])[0])
    for z in h['items']:
        rev=z['revision'];k=str(rev);a=z['action'];f=a['definition_id'];eh=sha(z);need(k not in events,'E_PIN','unique accepted graph edit revision')
        card={'revision':rev,'predecessor':z['predecessor'],'original_event_sha256':eh,'action':{k0:v for k0,v in a.items()if k0!='changed_paths'},'scope':SCOPE}
        rows=[]
        if a['operation']=='move_statement_range':
            if profile==MULTI_EDIT:need(not snapshot['source']['role_scope'],'E_SCOPE','V75 role scope display-only graph history')
            moved=set(a['moved_node_ids']);mp={x['node_id']:x for x in a['changed_paths']}
            need(len(moved)==len(a['moved_node_ids'])and len(mp)==len(a['changed_paths'])and moved|set(mp)<=known and set(a['selected_statement_ids'])<=moved and not a['allocated_node_ids']and not a['retired_node_ids']and a['unchanged_binding_and_transfer_targets']is True,'E_PIN','exact original graph move path and identity audit')
            for x in a['changed_paths']:
                i=x['node_id'];need(canon(x['old_path'])!=canon(x['new_path']),'E_PIN','original changed path must differ')
                row={'kind':'moved_selected_subtree'if i in moved else'shifted_path_not_selected_subtree','mapping':x}
                if rev==snapshot['revision']:
                    v=live[i];need(v['definition_id']==f and v['kind']==x['kind']and canon(v['path'])==canon(x['new_path']),'E_PIN','exact actual accepted new graph locator differs')
                    row['accepted_new_node_sha256']=sha(at(defs[f],v['path']))
                rows.append(row)
                nodes.setdefault(i,[]).append({'revision':rev,'original_event_sha256':eh,'definition_id':f,'source_block_id':a['source_block_id'],'destination_block_id':a['destination_block_id'],**row})
            for i in a['moved_node_ids']:
                if i not in mp:
                    row={'kind':'moved_selected_subtree_without_original_changed_path','node_id':i,'path_status':'not_listed_as_changed_by_original_audit'}
                    nodes.setdefault(i,[]).append({'revision':rev,'original_event_sha256':eh,'definition_id':f,'source_block_id':a['source_block_id'],'destination_block_id':a['destination_block_id'],**row})
            card.update(moved_node_count=len(moved),changed_path_count=len(mp),accepted_new_locator_scope='actual_selected_event_snapshot'if rev==snapshot['revision']else'unavailable_at_later_pin_select_exact_event_snapshot')
            if rev==snapshot['revision']:
                dst=blocks[a['destination_block_id']];i=a['destination_index'];need(dst['card']['definition_id']==f and [r['statement_id']for r in dst['rows']][i:i+len(a['selected_statement_ids'])]==a['selected_statement_ids'],'E_PIN','actual accepted destination ordered moved statement range')
        elif a['operation']=='reorder_port_display':
            bo=a['old_display_order'];ao=a['new_display_order'];need(len(bo)==len(set(bo))==len(ao)==len(set(ao))and set(bo)==set(ao)and bo!=ao and all(a[k]is True for k in ('machine_wire_unchanged','all_node_ids_preserved','ordered_call_edges_unchanged','checked_ir_unchanged')),'E_PIN','exact original presentation-only permutation audit')
            if rev==snapshot['revision']:need(defs[f]['port_display_order']==ao and wire==a['wire_sha256'],'E_PIN','actual accepted display order/derived ordinary wire differs')
            for pid in bo:
                row={'kind':'original_port_display_permutation','port_id':pid,'old_display_index':bo.index(pid),'new_display_index':ao.index(pid)};rows.append(row)
                ports.setdefault(pid,[]).append({'revision':rev,'original_event_sha256':eh,'definition_id':f,'old_display_order':bo,'new_display_order':ao,**row})
        else:need(False,'E_SCOPE','unknown original graph-edit operation')
        events[k]={'card':card,'rows':rows}
    proof={'profile':profile,'original_history_sha256':sha(h),'event_count':len(events),'wire_sha256':wire,'transport_source_sha256':snapshot['gate']['transport_source_sha256'],'live_identity_partition_sha256':sha({i:{'definition_id':v['definition_id'],'kind':v['kind']}for i,v in sorted(live.items())}),'retired_identity_sha256':sha(registry['retired']),'next_node_id':registry['next_id'],'scope':SCOPE}
    evidence['graph_edit_history']=proof
    return {'graph_move_projection':proof,'graph_edit_records':events,'graph_move_node_records':nodes,'graph_display_port_records':ports}

def proof(rd):
    p=rd.m.get('graph_move_projection');need(rd.m.get('admission')=='exact_accepted_snapshot_original_authority_read'and (rd.m.get('node_registry')or{}).get('profile')in PROFILES and isinstance(p,dict) and p['profile']==rd.m['node_registry']['profile'],'E_SCOPE','exact accepted graph move editor required');return p

def node(rd,i):
    st=rd.node_state(i)
    if st!='live':return {'node_id':i,'status':'retired'if st=='retired'else'absent_from_exact_registry_not_retirement'}
    z=rd.get('node-meta',i)['node'];return {'node_id':i,'status':'live','definition_id':z['definition_id'],'kind':z['kind'],'path':z['path'],'node_sha256':z['node_sha']}

def event(rd,rev):
    proof(rd);k=str(rev);need(rd.has(RELATIONS[0],k),'E_NOT_FOUND','no original accepted graph edit at selected exact revision')
    rec=rd.get(RELATIONS[0],k);c=rec['card'];a=dict(c['action']);need(str(c['revision'])==k,'E_CACHE','exact original event revision differs')
    if a['operation']=='move_statement_range':a['changed_paths']=[r['mapping']for r in rec['rows']]
    need(sha({'revision':c['revision'],'predecessor':c['predecessor'],'action':a})==c['original_event_sha256'],'E_CACHE','exact original accepted graph edit digest differs')
    return c,rec['rows'],a

def read(rd,rel,q,serial):
    proof(rd)
    if rel==RELATIONS[0]:
        need(isinstance(q,str)and q.isascii()and q.isdigit()and str(int(q))==q,'E_QUERY','exact accepted graph edit revision');c,rows,_=event(rd,q);return c,rows
    need(rd.has(rel,q),'E_NOT_FOUND','exact original graph edit history for selected identity absent')
    rows=rd.get(rel,q)
    if rel==RELATIONS[1]:
        need(serial(q)is not None and all(z.get('mapping',{}).get('node_id',z.get('node_id'))==q for z in rows),'E_CACHE','exact original graph relocated identity differs')
        return {'node_id':q,'current_target_state':node(rd,q),'original_event_count':len(rows),'scope':SCOPE},rows
    need(all(z['port_id']==q for z in rows),'E_CACHE','exact original display PortID posting differs')
    state=rd.get('port-history-card',q)['card']if rd.has('port-history-card',q)else{'port_id':q,'status':'absent_from_exact_registry_not_retirement'}
    return {'port_id':q,'current_port_state':state,'original_event_count':len(rows),'scope':SCOPE},rows

def block(rd,id):
    need(rd.has('statement-block-card',id),'E_PIN','exact accepted selected block absent')
    z=rd.get('statement-block-card',id);n=node(rd,id);need(n['status']=='live'and z['card']['block_sha256']==n['node_sha256'],'E_CACHE','actual stable block identity/hash differs')
    return {'block_id':id,'path':n['path'],'definition_id':n['definition_id'],'block_sha256':n['node_sha256'],'ordered_statement_ids':[r['statement_id']for r in z['rows']]}

def compare_readers(readers,base,current,rev,cap,metrics):
    need(len(readers)==2 and str(current['revision'])==rev,'E_SCOPE','one exact adjacent selected graph edit revision required')
    b,a=readers;bp=proof(b);ap=proof(a);card,rows,act=event(a,rev);f=act['definition_id']
    need(canon(card['predecessor'])==canon(base),'E_PIN','exact actual adjacent graph edit predecessor differs')
    need(all(canon(bp[k])==canon(ap[k])for k in ('live_identity_partition_sha256','retired_identity_sha256','next_node_id')),'E_PIN','actual stable node allocation/retirement partition differs')
    result={'ok':True,'schema':'bind-authenticated-graph-edit-history-v1','base_program':base,'current_program':current,'selected_graph_edit_revision':rev,'original_event':card,'scope':SCOPE,'metrics':metrics,'authorization_granted':False,'committed':False,'freshness':'exact_adjacent_cached_pins_only_current_head_not_checked','original_lexical_or_behavior_checks':'recorded_original_gate_not_reexecuted'}
    if act['operation']=='move_statement_range':
        moved=set(act['moved_node_ids']);changed={z['node_id']:z for z in act['changed_paths']};w=[]
        for i in sorted(moved|set(changed)):
            u=node(b,i);v=node(a,i);need(u['status']==v['status']=='live'and u['definition_id']==v['definition_id']==f and u['kind']==v['kind'],'E_PIN','exact same moved/shifted stable identity')
            if i in changed:
                z=changed[i];need(canon(u['path'])==canon(z['old_path'])and canon(v['path'])==canon(z['new_path'])and u['kind']==z['kind'],'E_PIN','actual adjacent original changed path witness differs')
            else:need(canon(u['path'])==canon(v['path']),'E_PIN','original audit omits a changed moved path')
            if i in moved:need(u['node_sha256']==v['node_sha256'],'E_PIN','actual selected moved subtree content differs')
            w.append({'node_id':i,'original_membership':'selected_moved_subtree'if i in moved else'shifted_path_not_selected_subtree','before':u,'after':v,'content_hash_preserved':u['node_sha256']==v['node_sha256']})
        sb=block(b,act['source_block_id']);sa=block(a,act['source_block_id']);db=block(b,act['destination_block_id']);da=block(a,act['destination_block_id'])
        lo,hi=act['source_range'];j=act['destination_index'];ids=act['selected_statement_ids']
        need(all(z['definition_id']==f for z in (sb,sa,db,da))and sb['ordered_statement_ids'][lo:hi]==ids and da['ordered_statement_ids'][j:j+len(ids)]==ids,'E_PIN','actual source/destination ordered range witness differs')
        result.update(node_witnesses=w,source_block_before=sb,source_block_after=sa,destination_block_before=db,destination_block_after=da,checked_ir_sha256_before=b.m['standard_projection']['checked_ir_sha256'],checked_ir_sha256_after=a.m['standard_projection']['checked_ir_sha256'],behavior_status='unknown_requires_original_independent_gate_no_behavior_equivalence_claim')
    else:
        bo=act['old_display_order'];ao=act['new_display_order'];bd=b.get('definition-history-card',f);ad=a.get('definition-history-card',f)
        need(bd['status']==ad['status']=='live'and bd['live_port_ids']==bo and ad['live_port_ids']==ao and bp['wire_sha256']==ap['wire_sha256']==act['wire_sha256']and bp['transport_source_sha256']==ap['transport_source_sha256']and b.m['standard_projection']['checked_ir_sha256']==a.m['standard_projection']['checked_ir_sha256']and b.m['stable_node_registry_sha256']==a.m['stable_node_registry_sha256']and b.m['canonical_port_declarations_sha256']==a.m['canonical_port_declarations_sha256'],'E_PIN','actual adjacent display-only wire/IR/identity proof differs')
        u=b.get('in',f);v=a.get('in',f);need(canon(u)==canon(v),'E_PIN','explicit incoming source call postings changed by display permutation')
        ports=[];calls=[]
        for pid in bo:
            x=b.get('port-history-card',pid)['card'];y=a.get('port-history-card',pid)['card'];need(x['status']==y['status']=='live'and x['definition_id']==y['definition_id']==f and x['display_index']==bo.index(pid)and y['display_index']==ao.index(pid)and x['canonical_object_sha256']==y['canonical_object_sha256'],'E_PIN','actual selected PortID declaration/display position differs')
            ports.append({'port_id':pid,'old_display_index':x['display_index'],'new_display_index':y['display_index'],'unchanged_declaration_sha256':x['canonical_object_sha256']})
        for z in u:
            if z['relation']!='call':continue
            st=z['stable_call'];calls.append({'call_node_id':z['reference_node_id'],'owner':z['owner'],'target':z['target'],'ordered_port_ids':z['port_order'],'evaluation_edges':st['evaluation_edges']})
        result.update(display_port_witnesses=ports,explicit_static_call_witnesses=calls,explicit_incoming_reference_sha256=sha(u),stored_independent_checked_ir_sha256=a.m['standard_projection']['checked_ir_sha256'],stored_transport_sha256=ap['transport_source_sha256'],ordinary_wire_sha256=ap['wire_sha256'],scope_detail='presentation_permutation_only_actual_unchanged_checked_wire_and_explicit_source_order_not_trace')
    if b.m['node_registry']['profile']==MULTI_EDIT:result['multi_root_gate_transition']=root_transition(b,a,display=act['operation']=='reorder_port_display',ordinary=act['operation']=='move_statement_range')
    need(len(canon(result))+1<=cap,'E_BUDGET','bounded exact graph edit receipt; use paginated original audit query');return result
