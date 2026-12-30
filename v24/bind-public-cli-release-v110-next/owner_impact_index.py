"""Read-only small-submit impact over exact authenticated accepted history.

The original Project planner/Gate/CAS still owns proposal validation and
execution. This index cannot re-propose a request, supply an argument,
authorize a write, or prove unchanged behavior.
"""
from query_object_view import need,canon,sha
PROFILE='standard-0.1-workbench-direct-large'
MAX_HISTORY=16
SCOPE='exact_adjacent_accepted_cached_source_anchors_and_explicit_direct_neighbors_not_planner_or_behavior_proof'

def compact_neighbors(in_rows,out_rows,origins):
    targets=sorted({r['target']for r in out_rows if r['target_status']=='present_source'})
    owners=sorted({r['owner']for r in in_rows if r['target_status']=='present_source'})
    need(all(x in origins for x in targets+owners),'E_PIN','exact current direct source neighbors')
    return {'direct_targets':targets,'direct_callers':owners,'explicit_outgoing_sites':len(out_rows),'explicit_incoming_sites':len(in_rows),'unresolved_dynamic_outgoing_sites':sum(r['target_status']=='dynamic_unknown'for r in out_rows),'unresolved_static_outgoing_sites':sum(r['target_status']=='unresolved_source'for r in out_rows),'original_outgoing_rows_sha256':sha(out_rows),'original_incoming_rows_sha256':sha(in_rows),'scope':'original_explicit_source_neighbors_only_no_transitive_or_runtime_completeness'}

def read_history(root,key,base,current,extra,node_id,cap,IndexReader,pincheck,node_serial):
    base=pincheck(base);current=pincheck(current)
    need(base['store_id'] is not None and base['store_id']==current['store_id'] and base['source_schema']==current['source_schema'],'E_PIN','exact same accepted StoreID/source schema required')
    need(type(base['revision'])is int and type(current['revision'])is int and 0<current['revision']-base['revision']<=MAX_HISTORY,'E_STALE','bounded strictly newer accepted revision required')
    need(node_serial(node_id) is not None and node_id.startswith('N'),'E_QUERY','exact direct-standard stable NodeID')
    need(type(cap)is int and 4096<=cap<=65536 and len(extra)<=MAX_HISTORY-1,'E_RESOURCE','bounded output and explicit history inputs')
    extra=[pincheck(x)for x in extra]
    need(all(x['store_id']==base['store_id']and x['source_schema']==base['source_schema']and base['revision']<x['revision']<current['revision']for x in extra)and len({x['revision']for x in extra})==len(extra),'E_PIN','unique exact same-store intervening ProgramPins only')
    metrics={'authenticated_records':0,'authenticated_payload_bytes':0,'source_bytes_read':0,'semantic_full_scans':0,'cache_files_opened':0,'chain_depth':0,'direct_record_reads':0,'inherited_record_reads':0}
    roots=[];by_rev={}
    def register(reader):
        while reader:
            p=reader.pin;r=p['revision']
            if r in by_rev:need(by_rev[r].pin==p,'E_STALE','authenticated cache contains different snapshot for one revision')
            else:by_rev[r]=reader
            reader=reader.base
    def get_reader(p):
        if p['revision']in by_rev:
            v=by_rev[p['revision']];need(v.pin==p,'E_STALE','exact supplied pin differs from authenticated lineage');return v
        v=IndexReader(root,key,p,metrics);roots.append(v);register(v);return v
    def bounded(values,n=64):
        vals=sorted(set(values));return {'ids':vals[:n],'count':len(vals),'omitted':max(0,len(vals)-n),'exact_directory_sha256':sha(vals)}
    def state(rd):
        st=rd.node_state(node_id)
        if st!='live':return {'status':st or'not_allocated_at_this_pin'}
        z=rd.get('node-meta',node_id)['node'];return {'status':'live',**{k:z[k]for k in ('node_id','definition_id','path','kind','node_sha')}}
    def proof(rd):
        m=rd.m;p=m.get('owner_impact_projection')
        need(m.get('admission')=='exact_accepted_snapshot_original_authority_read'and m.get('node_registry',{}).get('profile')==PROFILE and isinstance(p,dict)and p['profile']==PROFILE and set(p['definition_fingerprints'])==rd.ids,'E_SCOPE','exact accepted direct-large advisory index required')
        return p
    try:
        get_reader(current);get_reader(base)
        for p in extra:get_reader(p)
        rs=list(range(base['revision'],current['revision']+1));need(all(r in by_rev for r in rs),'E_CACHE_MISS','complete accepted intervening index pins unavailable; build exact adjacent caches or supply explicit historical pins')
        readers=[by_rev[r]for r in rs];pv=[proof(r)for r in readers]
        for prev,cur in zip(readers,readers[1:]):
            need(cur.m['owner_impact_projection']['accepted_parent_snapshot_sha256']==prev.pin['snapshot_sha256'],'E_STALE','exact original adjacent accepted parent snapshot differs')
        a=state(readers[0]);need(a['status']=='live','E_ID_RETIRED'if a['status']=='retired'else'E_NOT_FOUND','exact original selected live node missing')
        owner=a['definition_id'];old_hash=pv[0]['definition_fingerprints'][owner];baseline=readers[0].get('node-meta',node_id)
        literal=False
        if a['kind']=='expr'and baseline['inline']:
            v=readers[0].get('node-value',node_id)
            need(sha(v)==a['node_sha'] and len(canon(v))==baseline['value_bytes'],'E_CACHE','exact original selected leaf payload mismatch')
            literal=isinstance(v,dict)and set(v)=={'op','value'}and v.get('op')=='const'and type(v['value'])in (str,int,bool,type(None))
        def neighbor(rd):
            return rd.get('owner-neighbors',owner)if owner in rd.ids else None
        prior_n=neighbor(readers[0]);checks=[];conflicts=[]
        for j,rd in enumerate(readers[1:],1):
            p=pv[j];prev=pv[j-1]
            before=prev['definition_fingerprints'];after=p['definition_fingerprints']
            changed={q for q in set(before)|set(after)if before.get(q)!=after.get(q)}
            policy_same=p['approved_spec_sha256']==pv[0]['approved_spec_sha256'];engine_same=p['original_engine_pins_sha256']==pv[0]['original_engine_pins_sha256']
            env_same=p['declared_project_envelope_sha256']==pv[0]['declared_project_envelope_sha256']
            st=state(rd);owner_same=after.get(owner)==old_hash;anchor_same=canon(st)==canon(a);new_n=neighbor(rd)
            local=[]
            if not policy_same or not engine_same:local.append('original_policy_or_engine_pin_changed')
            if not env_same:local.append('declared_project_envelope_changed')
            if not owner_same:local.append('whole_selected_owner_changed_or_absent')
            if not anchor_same:local.append('selected_stable_anchor_changed_or_retired')
            if local:conflicts.append({'program':rd.pin,'reasons':local})
            direct_targets=set((prior_n or {}).get('direct_targets',()))|set((new_n or {}).get('direct_targets',()))
            direct_callers=set((prior_n or {}).get('direct_callers',()))|set((new_n or {}).get('direct_callers',()))
            checks.append({'program':rd.pin,'selected_node':st,'whole_owner_sha256':after.get(owner),'whole_owner_unchanged':owner_same,'selected_anchor_unchanged':anchor_same,'declared_envelope_unchanged':env_same,'original_policy_pin_unchanged':policy_same,'original_engine_pins_unchanged':engine_same,'changed_definitions':bounded(changed),'changed_direct_targets':bounded(changed&direct_targets),'changed_direct_callers':bounded(changed&direct_callers),'direct_neighbor_directory_changed':canon(prior_n)!=canon(new_n),'explicit_direct_neighbors_before':prior_n,'explicit_direct_neighbors_current':new_n,'scope':'explicit_direct_source_neighbors_only_body_change_can_have_transitive_effects'})
            prior_n=new_n
        status='observed_local_source_conflict'if conflicts else'outside_closed_literal_advisory_scope'if not literal else'no_observed_local_source_conflict_in_exact_cached_history'
        res={'ok':True,'schema':'bind-authenticated-owner-impact-v1','base_program':base,'current_program':current,'selected_node_id':node_id,'status':status,'original_anchor':a,'original_whole_owner_sha256':old_hash,'base_literal_shape_admitted_for_advisory':literal,'history_checks':checks,'conflicts':conflicts,'metrics':metrics,'complete_source_canonical_bytes_if_read_all_selected_revisions':sum(rd.m['source_canonical_bytes']for rd in readers),'scope':SCOPE,'freshness':'exact_explicit_cached_pins_only_current_head_not_checked','behavior_status':'unknown_requires_original_complete_planner_independent_gate_and_CAS','authorization_granted':False,'committed':False}
        need(len(canon(res))+1<=cap,'E_BUDGET','bounded exact history impact receipt exceeds requested bytes; narrow history/raise cap')
        return res
    finally:
        for r in roots:r.close()
