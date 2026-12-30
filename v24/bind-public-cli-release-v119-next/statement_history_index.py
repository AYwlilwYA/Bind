"""Authenticated read-only stable statement/block projection. No edit/planner."""
from query_object_view import need,canon,sha,at
import definition_lifecycle_index as defmeta
import copy_provenance_index as copymeta
import static_signature_index as signaturemeta
import graph_move_history_index as movemeta
PROFILE='standard-0.1-workbench-direct-statement'
MAX_HISTORY=16
SCOPE='exact_accepted_registry_block_and_statement_history_not_runtime_or_edit_authorization'

def projection(snapshot,defs,registry,profile=PROFILE):
    # Registry was verified by the original authority. Group exact immediate
    # statement paths once; never match equal contents or infer retired IDs.
    blocks={}; children={};owner_nodes={f:{}for f in defs}
    for i,v in registry['live'].items():
        f=v['definition_id'];p=tuple(v['path']);need(f in owner_nodes,'E_PIN','exact node owning definition absent');owner_nodes[f][i]=v
        if v['kind']=='block' and f not in snapshot['source']['role_scope']:
            blocks[i]=(f,p);children[(f,p)]=[]
    for i,v in registry['live'].items():
        if v['kind']=='stmt':
            f=v['definition_id'];p=tuple(v['path']);k=(f,p[:-1])
            if k in children:
                x=at(defs[f],p);children[k].append({'statement_id':i,'index':p[-1],'statement_sha256':sha(x),'op':x['op']})
    out={}
    for i,(f,p) in blocks.items():
        rows=sorted(children[f,p],key=lambda z:z['index']);x=at(defs[f],p)
        need(isinstance(x,list) and [r['index']for r in rows]==list(range(len(x))),'E_PIN','exact accepted immediate statement order differs')
        out[i]={'card':{'block_id':i,'definition_id':f,'path':list(p),'block_sha256':sha(x),'statement_count':len(rows),'scope':SCOPE},'rows':rows}
    # Same whole-owner and declaration read set as V65 original planner.
    # Computed from original verified source/registry; never runs planner.
    from copy import deepcopy
    from standard_direct_large import defs_raw
    envelope=deepcopy(snapshot['source'])
    for v in defs_raw(envelope).values():v.pop('body',None)
    impact={'declared_project_envelope_sha256':sha(envelope),'definition_fingerprints':{f:sha(n)for f,n in sorted(defs.items())}}
    owners={f:{'owner_identity_registry_sha256':sha(v)}for f,v in owner_nodes.items()}
    return {'statement_block_records':out,'statement_owner_records':owners,'statement_history_projection':{'profile':profile,'accepted_parent_snapshot_sha256':snapshot['parent'],'original_engine_pins_sha256':sha(snapshot['engine_pins']),'approved_spec_sha256':snapshot['approved_spec_sha'],'scope':SCOPE,**impact}}

def proof(rd):
    m=rd.m;p=m.get('statement_history_projection')
    need(m.get('admission')=='exact_accepted_snapshot_original_authority_read' and (m.get('node_registry')or {}).get('profile')in (PROFILE,*defmeta.PROFILES,defmeta.MULTI_EDIT) and isinstance(p,dict) and p['profile']==m['node_registry']['profile'],'E_SCOPE','exact accepted statement editor index required')
    return p

def node(rd,id,serial):
    proof(rd);need(serial(id) is not None and id[0]in 'NB','E_QUERY','exact stable NodeID or BlockID required')
    s=rd.node_state(id)
    if s!='live':return {'node_id':id,'status':'retired'if s=='retired' else 'absent_from_exact_registry_not_retirement'}
    meta=rd.get('node-meta',id);z=meta['node']
    out={'status':'live',**{k:z[k]for k in ('node_id','definition_id','path','kind','node_sha')}}
    for k in ('block_id','previous_node_id','next_node_id'):
        if k in z:out[k]=z[k]
    if rd.m['node_registry']['profile']in defmeta.PROFILES and z['kind']=='expr':out['explicit_call_facts']=meta['call_facts']
    if z['kind']=='block' and rd.has('statement-block-card',id):
        b=rd.get('statement-block-card',id);need(b['card']['block_sha256']==z['node_sha'],'E_CACHE','block source hash differs')
        out['block']={'sha256':b['card']['block_sha256'],'statement_count':len(b['rows']),'ordered_statement_ids_sha256':sha([r['statement_id']for r in b['rows']])}
        # Only a small block can be shown inline; full order remains available
        # through the paginated statement-block relation.
        out['block']['ordered_statement_ids']=[r['statement_id']for r in b['rows'][:64]]
        out['block']['omitted']=max(0,len(b['rows'])-64)
    return out

def compare(root,key,base,current,extra,id,cap,IndexReader,pincheck,serial,request=None,definition_id=None,copy_history=False,signature_port_id=None,graph_edit_revision=None,dependency_definition_id=None):
    base=pincheck(base);current=pincheck(current)
    need(base['store_id'] is not None and base['store_id']==current['store_id'] and base['source_schema']==current['source_schema'],'E_PIN','exact same accepted StoreID/source schema required')
    need(type(base['revision'])is int and type(current['revision'])is int and 0<current['revision']-base['revision']<=MAX_HISTORY,'E_STALE','bounded strictly newer accepted revision required')
    need(type(cap)is int and 4096<=cap<=65536 and len(extra)<=MAX_HISTORY-1,'E_RESOURCE','bounded exact history inputs/output')
    extra=[pincheck(x)for x in extra]
    need(all(x['store_id']==base['store_id']and x['source_schema']==base['source_schema']and base['revision']<x['revision']<current['revision']for x in extra)and len({x['revision']for x in extra})==len(extra),'E_PIN','unique exact same-store intervening ProgramPins only')
    metrics={'authenticated_records':0,'authenticated_payload_bytes':0,'source_bytes_read':0,'semantic_full_scans':0,'cache_files_opened':0,'chain_depth':0,'direct_record_reads':0,'inherited_record_reads':0}
    opened=[];by_rev={}
    def get(p):
        r=by_rev.get(p['revision'])
        if r is not None:
            need(r.pin==p,'E_STALE','exact supplied pin differs from authenticated lineage');return
        r=IndexReader(root,key,p,metrics);opened.append(r)
        while r:
            v=r.pin['revision'];prior=by_rev.get(v)
            need(prior is None or prior.pin==r.pin,'E_STALE','different accepted pin for one revision')
            if prior is None:by_rev[v]=r
            r=r.base
    try:
        get(current);get(base)
        for p in extra:get(p)
        rs=list(range(base['revision'],current['revision']+1));need(all(r in by_rev for r in rs),'E_CACHE_MISS','complete adjacent accepted history required')
        readers=[by_rev[r]for r in rs];pv=[proof(r)for r in readers]
        for b,a in zip(readers,readers[1:]):need(a.m['statement_history_projection']['accepted_parent_snapshot_sha256']==b.pin['snapshot_sha256'],'E_STALE','exact accepted parent snapshot differs')
        need(len({p['profile']for p in pv})==1,'E_SCOPE','no implicit profile transition in selected accepted history')
        if dependency_definition_id is not None:return dependency_impact(readers,pv,base,current,dependency_definition_id,cap,metrics)
        if graph_edit_revision is not None:return movemeta.compare_readers(readers,base,current,graph_edit_revision,cap,metrics)
        if signature_port_id is not None:return signaturemeta.compare_readers(readers,base,current,signature_port_id,cap,metrics,serial)
        if copy_history:return copymeta.compare_readers(readers,base,current,id,cap,metrics,serial)
        if definition_id is not None:return defmeta.compare_readers(readers,pv,base,current,definition_id,cap,metrics)
        if request is not None:
            need(all(p['profile']==PROFILE for p in pv),'E_SCOPE','original V65 statement request advisory scope only; no implicit definition editor migration')
            return compare_anchor(readers,pv,base,current,request,cap,metrics,serial)
        states=[node(r,id,serial)for r in readers]
        need(any(x['status'] in ('live','retired')for x in states),'E_NOT_FOUND','selected identity absent from entire supplied exact history')
        rows=[]
        for j,(rd,x) in enumerate(zip(readers,states)):
            before=states[j-1] if j else None;changes=[]
            if before is not None:
                if x['status']!=before['status']:changes.append({'live':'became_live_in_exact_adjacent_registry','retired':'explicitly_retired','absent_from_exact_registry_not_retirement':'absent_from_exact_registry_not_retirement'}[x['status']])
                if x['status']==before['status']=='live':
                    if x['definition_id']!=before['definition_id'] or x['path']!=before['path']:changes.append('stable_locator_changed')
                    if x['node_sha']!=before['node_sha']:changes.append('canonical_subtree_changed')
                    if any(x.get(k)!=before.get(k)for k in ('block_id','previous_node_id','next_node_id')):changes.append('immediate_statement_adjacency_changed')
                    if x.get('block',{}).get('ordered_statement_ids_sha256')!=before.get('block',{}).get('ordered_statement_ids_sha256'):changes.append('ordered_statements_changed')
            rows.append({'program':rd.pin,'identity':x,'changes_from_previous':changes,'original_engine_pins_unchanged':pv[j]['original_engine_pins_sha256']==pv[0]['original_engine_pins_sha256'],'approved_spec_unchanged':pv[j]['approved_spec_sha256']==pv[0]['approved_spec_sha256']})
        result={'ok':True,'schema':'bind-authenticated-statement-history-v1','base_program':base,'current_program':current,'selected_node_id':id,'history_checks':rows,'metrics':metrics,'complete_source_canonical_bytes_if_read_all_selected_revisions':sum(x.m['source_canonical_bytes']for x in readers),'scope':SCOPE,'freshness':'exact_explicit_cached_pins_only_current_head_not_checked','behavior_status':'unknown_requires_original_complete_independent_gate_and_CAS','authorization_granted':False,'committed':False}
        need(len(canon(result))+1<=cap,'E_BUDGET','bounded exact statement history receipt')
        return result
    finally:
        for r in opened:r.close()

IMPACT_SCOPE='exact_accepted_whole_owner_registry_block_and_request_anchor_read_set_only_not_preview_reproposal_gate_or_behavior'
INSERT='standard_statement_insert_v1'
DELETE='standard_statement_delete_v1'

def request_anchor(req,serial):
    need(isinstance(req,dict) and req.get('op')in (INSERT,DELETE),'E_QUERY','exact original statement insert/delete request only')
    old={'op','block_id','old_block_sha'};extra={'previous_statement_id','next_statement_id','statement'}if req['op']==INSERT else{'statement_node_id','old_statement_sha'}
    need(set(req)==old|extra,'E_QUERY','exact fields of original statement request')
    def stable(n,kind):return serial(n) is not None and n[0]==kind
    def hash64(x):return isinstance(x,str)and len(x)==64 and all(c in '0123456789abcdef'for c in x)
    need(stable(req['block_id'],'B')and hash64(req['old_block_sha']),'E_QUERY','exact BlockID and old block hash required')
    if req['op']==INSERT:
        need(all(req[k]is None or stable(req[k],'N')for k in ('previous_statement_id','next_statement_id')) and isinstance(req['statement'],dict) and isinstance(req['statement'].get('op'),str) and len(canon(req['statement']))<=32768,'E_QUERY','bounded original statement and exact explicit neighbor IDs')
    else:need(stable(req['statement_node_id'],'N')and hash64(req['old_statement_sha']),'E_QUERY','exact original statement ID and hash')
    # No candidate source or policy is derived; statement value is simply
    # included in request hash so two different proposals cannot alias.
    return req

def anchor(rd,req):
    q=req['block_id'];state=rd.node_state(q);reasons=[]
    if not rd.has('statement-block-card',q):
        return None,{'status':'retired'if state=='retired'else'absent_or_unsupported_at_exact_pin_not_retirement'},['selected_block_retired'if state=='retired'else'selected_block_not_available']
    z=rd.get('statement-block-card',q);c=z['card'];rows=z['rows'];f=c['definition_id'];p=rd.m['statement_history_projection']
    need(set(p.get('definition_fingerprints',{}))==rd.ids and rd.has('statement-owner',f),'E_CACHE','exact whole-owner read set missing')
    owner=rd.get('statement-owner',f);ids=[r['statement_id']for r in rows]
    need(c['block_id']==q and c['statement_count']==len(rows)and [r['index']for r in rows]==list(range(len(rows))),'E_CACHE','authenticated exact immediate statement order differs')
    # Original anchor semantics: no alternative source position is guessed.
    ix=None;selected=None;prev=None;nxt=None
    if c['block_sha256']!=req['old_block_sha']:reasons.append('selected_block_contents_changed')
    if req['op']==INSERT:
        slots=[i for i in range(len(ids)+1)if (ids[i-1]if i else None)==req['previous_statement_id']and (ids[i]if i<len(ids)else None)==req['next_statement_id']]
        if len(slots)==1:
            ix=slots[0];prev=ids[ix-1]if ix else None;nxt=ids[ix]if ix<len(ids)else None
        else:reasons.append('selected_original_neighbors_not_adjacent')
    elif req['statement_node_id']in ids:
        ix=ids.index(req['statement_node_id']);selected=rows[ix];prev=ids[ix-1]if ix else None;nxt=ids[ix+1]if ix+1<len(ids)else None
        if selected['statement_sha256']!=req['old_statement_sha']:reasons.append('selected_statement_fingerprint_changed')
    else:reasons.append('selected_statement_absent_from_original_block')
    fcts={'definition_id':f,'definition_sha256':p['definition_fingerprints'][f],'owner_identity_registry_sha256':owner['owner_identity_registry_sha256'],'block_id':q,'block_path':c['path'],'block_sha256':c['block_sha256'],'ordered_statements':rows,'index':ix,'previous_statement_id':prev,'next_statement_id':nxt,'selected_statement':selected}
    brief={**{k:v for k,v in fcts.items()if k!='ordered_statements'},'ordered_statements_sha256':sha(rows),'statement_count':len(rows),'status':'exact_live_block'}
    return fcts,brief,reasons

def compare_anchor(readers,pv,base,current,req,cap,metrics,serial):
    req=request_anchor(req,serial)
    old,brief,reasons=anchor(readers[0],req)
    need(old is not None and not reasons,'E_STALE','request does not identify exact selected old block/statement anchors')
    need(all(set(p.get('definition_fingerprints',{}))==r.ids and isinstance(p.get('declared_project_envelope_sha256'),str)for r,p in zip(readers,pv)),'E_CACHE','authenticated exact owner read-set projection missing')
    baseline_env=pv[0]['declared_project_envelope_sha256'];rows=[];conflicts=[]
    for j,(r,p) in enumerate(zip(readers,pv)):
        if j==0:continue
        a,compact,why=anchor(r,req)
        if p['approved_spec_sha256']!=pv[0]['approved_spec_sha256'] or p['original_engine_pins_sha256']!=pv[0]['original_engine_pins_sha256']:why.append('original_policy_or_engine_pins_changed')
        env_same=p['declared_project_envelope_sha256']==baseline_env
        if not env_same:why.append('project_declaration_envelope_changed')
        if a is None or a['definition_id']!=old['definition_id'] or a['definition_sha256']!=old['definition_sha256']:why.append('selected_whole_owner_source_changed_or_absent')
        if a is None or a['owner_identity_registry_sha256']!=old['owner_identity_registry_sha256']:why.append('selected_owner_stable_registry_changed_or_absent')
        same=canon(a)==canon(old)
        if not same and not why:why.append('selected_stable_owner_block_or_neighbor_facts_changed')
        changed=sorted(f for f in set(p['definition_fingerprints'])|set(pv[j-1]['definition_fingerprints']) if p['definition_fingerprints'].get(f)!=pv[j-1]['definition_fingerprints'].get(f))
        rows.append({'program':r.pin,'anchor':compact,'whole_original_anchor_unchanged':same,'declared_project_envelope_unchanged':env_same,'changed_definitions':changed[:128],'changed_definitions_omitted':max(0,len(changed)-128),'changed_definitions_sha256':sha(changed),'conflict_reasons':why})
        if why:conflicts.append({'program':r.pin,'reasons':why})
    result={'ok':True,'schema':'bind-authenticated-statement-impact-v1','base_program':base,'current_program':current,'selected_block_id':req['block_id'],'request_sha256':sha(req),'operation':req['op'],'original_anchor':old,'status':'observed_statement_source_conflict'if conflicts else'no_observed_statement_source_conflict_in_exact_cached_history','first_conflict_program':conflicts[0]['program']if conflicts else None,'history_checks':rows,'conflicts':conflicts,'metrics':metrics,'complete_source_canonical_bytes_if_read_all_selected_revisions':sum(r.m['source_canonical_bytes']for r in readers),'scope':IMPACT_SCOPE,'freshness':'exact_explicit_cached_pins_only_current_head_not_checked','behavior_status':'unknown_requires_original_preview_token_complete_planner_independent_gate_and_CAS','authorization_granted':False,'committed':False}
    need(len(canon(result))+1<=cap,'E_BUDGET','bounded exact statement source impact receipt')
    return result


DEPENDENCY_SCOPE='exact_accepted_history_explicit_static_call_paths_only_not_runtime_or_reproposal_or_equivalence'

def dependency_impact(readers,pv,base,current,selected,cap,metrics):
    """Bounded reverse source-call witnesses to each actually changed DefID.
    The existing compare() owns accepted ancestry; all rows use its verified
    per-record HMAC lookup, no second source or permission decision.
    """
    from collections import deque
    need(isinstance(selected,str) and selected in readers[0].ids,'E_NOT_FOUND','exact initial selected DefID required')
    need(all(set(p['definition_fingerprints'])==r.ids for p,r in zip(pv,readers)),'E_PIN','exact definition fingerprint directory differs')
    budget={'incoming_records_read':0,'incoming_reference_rows_examined':0,'max_incoming_records':256,'max_incoming_reference_rows':10000}
    seen={}
    def incoming(rd,f):
        k=(rd.pin['snapshot_sha256'],f)
        if k in seen:return seen[k]
        if budget['incoming_records_read']>=budget['max_incoming_records']:return None
        rows=rd.get('in',f);budget['incoming_records_read']+=1
        if budget['incoming_reference_rows_examined']+len(rows)>budget['max_incoming_reference_rows']:return None
        budget['incoming_reference_rows_examined']+=len(rows)
        need(all(x['target']==f and x['target_status']=='present_source' and x['owner']in rd.ids for x in rows),'E_CACHE','exact incoming reference directory mismatch')
        seen[k]=rows;return rows
    def path(rd,changed):
        if selected not in rd.ids or changed not in rd.ids:return {'status':'definition_absent_at_exact_pin','path':[]}
        if selected==changed:return {'status':'selected_definition_itself','path':[]}
        q=deque([changed]);visited={changed};paths={changed:[]};excluded=0
        while q:
            f=q.popleft();rows=incoming(rd,f)
            if rows is None:return {'status':'UNKNOWN_bounded_read_limit','path':[],'visited_definitions':len(visited)}
            for x in rows:
                if x['relation']!='call':excluded+=1;continue
                owner=x['owner']
                if owner in visited:continue
                witness={'caller':owner,'callee':f,'reference_node_id':x['reference_node_id'],'node_fingerprint':x['node_fingerprint'],'original_reference_sha256':sha(x)}
                steps=[witness]+paths[f]
                if owner==selected:return {'status':'observed_explicit_static_call_path','path':steps,'visited_definitions':len(visited)}
                visited.add(owner);paths[owner]=steps;q.append(owner)
        return {'status':'no_path_in_complete_explicit_static_call_reverse_scan_not_runtime_absence','path':[],'visited_definitions':len(visited),'excluded_noncall_reference_count':excluded}
    rows=[]
    for j in range(1,len(readers)):
        a,b=readers[j-1],readers[j];pa,pb=pv[j-1],pv[j];before,after=pa['definition_fingerprints'],pb['definition_fingerprints']
        changed=sorted(f for f in before.keys()|after.keys() if before.get(f)!=after.get(f))
        need(len(changed)<=32,'E_RESOURCE','too many changed definitions for bounded dependency advisory; select nearer accepted history')
        facts=[]
        for f in changed:
            facts.append({'definition_id':f,'before_sha256':before.get(f),'after_sha256':after.get(f),'before_path':path(a,f),'after_path':path(b,f)})
        rows.append({'base_program':a.pin,'current_program':b.pin,'selected_owner_unchanged':selected in before and before.get(selected)==after.get(selected),
                     'approved_spec_unchanged':pa['approved_spec_sha256']==pb['approved_spec_sha256'],'original_engine_pins_unchanged':pa['original_engine_pins_sha256']==pb['original_engine_pins_sha256'],
                     'declared_project_envelope_unchanged':pa['declared_project_envelope_sha256']==pb['declared_project_envelope_sha256'],
                     'checked_ir_sha256_before':a.m['standard_projection']['checked_ir_sha256'],'checked_ir_sha256_after':b.m['standard_projection']['checked_ir_sha256'],
                     'changed_definitions':facts})
    result={'ok':True,'schema':'bind-authenticated-dependency-impact-v1','base_program':base,'current_program':current,'selected_definition_id':selected,
            'history_checks':rows,'metrics':metrics,'read_budget':budget,'scope':DEPENDENCY_SCOPE,'freshness':'exact_explicit_cached_pins_only_current_head_not_checked',
            'behavior_status':'UNKNOWN_requires_original_independent_gate_and_full_planner_CAS','authorization_granted':False,'committed':False}
    need(len(canon(result))+1<=cap,'E_BUDGET','bounded dependency history receipt; select nearer revisions or larger output budget')
    return result
