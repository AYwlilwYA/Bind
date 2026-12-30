"""Authenticated original clipboard provenance only.
Equal content is never evidence of a copy; no runtime or edit authority."""
from query_object_view import need,canon,sha
PROFILE='standard-0.1-workbench-direct-clipboard'
CONTROL='standard-0.1-workbench-direct-control-clipboard'
PROJECT='standard-0.1-workbench-direct-project-clipboard'
SIGNATURE='standard-0.1-workbench-direct-signature-lifecycle'
MOVE='standard-0.1-workbench-direct-graph-move'
PROFILES=(PROFILE,CONTROL,PROJECT,SIGNATURE,MOVE)
CONTROL_SCOPE='derived_actual_accepted_paste_control_tree_lexical_edges_not_runtime_execution_or_historical_guess'
SCOPE='original_accepted_clipboard_audit_recorded_source_pin_fresh_NodeID_mapping_and_explicit_bindings_not_execution_or_approval'

def project(snapshot,registry,evidence,profile=PROFILE):
    if profile in (CONTROL,PROJECT,SIGNATURE,MOVE):
        import standard_control_clipboard_project as original
    else:
        need(profile==PROFILE,'E_SCOPE','exact original clipboard profile required')
        import standard_clipboard_project as original
    h=original.history(snapshot);need(h['schema']==original.AUDIT,'E_PIN','exact scope-specific clipboard history schema')
    audits={};targets={};sources={};template_origins={};control_records={}
    accepted=set(registry['live'])|set(registry['retired'])
    def status(n):return 'live'if n in registry['live']else'retired'if n in registry['retired']else'absent_from_exact_registry_not_retirement'
    for a in h['items']:
        k=sha(a);need(k not in audits,'E_PIN','duplicate exact original paste audit');audits[k]=a
        if a['paste_revision']==snapshot['revision']:
            # The original accepted request at the actual paste snapshot has
            # the input template. Derive only its recorded Pin/hash, never
            # index or copy the template graph. This original input Pin is
            # not independently verified as historical authority by paste.
            req=snapshot['relation_report'].get('request');need(isinstance(req,dict)and req.get('op')==original.OP,'E_PIN','actual accepted paste request audit absent')
            design=req['design'];t=design['template'];tp=t['source_program']
            need(design['template_sha256']==a['template_sha256']==sha(t)and t['source_definition_id']==a['source_definition_id']and canon(t['selection'])==canon(a['source_selection'])and tp['store_id']==a['source_program']['store_id']and type(tp['revision'])is int and tp['revision']<=a['source_program']['revision'],'E_PIN','exact original recorded input template audit differs')
            template_origins[k]={'recorded_template_source_program':tp,'template_sha256':a['template_sha256'],'exact_accepted_request_sha256':sha(req),'matches_verified_source_program':tp==a['source_program'],'scope':'recorded_original_input_Pin_not_independently_historical_authority_verified'}

        new=set(a['allocated_node_ids']);mp=a['node_mapping'];by_source={z['source_node_id']:z for z in mp};by_target={z['new_node_id']:z for z in mp};result=a['expression_result_binding'];extra={result['new_binding_node_id']}if result else set()
        need(len(mp)==len(by_source)==len(by_target)and set(by_target)|extra==new and not(set(by_target)&extra)and new<=accepted and not(set(by_source)&new),'E_PIN','exact original fresh mapped identities and result binder coverage')
        for z in mp:
            need(z['source_node_id']in accepted and z['new_node_id']in accepted and z['kind']in ('stmt','expr','block','case','binder','exit'),'E_PIN','exact original clipboard stable source/target mapping')
            n=z['new_node_id'];need(n not in targets,'E_PIN','copy new NodeID reused across original audits')
            targets[n]={'audit_sha256':k,'mapping':z,'origin_kind':'mapped_original_source_node'}
            sources.setdefault(z['source_node_id'],[]).append({'kind':'actual_recorded_copy','audit_sha256':k,'source_program':a['source_program'],'paste_revision':a['paste_revision'],'source_node_id':z['source_node_id'],'source_definition_id':a['source_definition_id'],'source_node_sha256_at_verified_paste_predecessor':z['source_node_sha256'],'new_node_id':n,'destination_definition_id':a['destination_definition_id'],'new_node_sha256_at_paste':z['new_node_sha256'],'target_status_at_exact_selected_pin':status(n),'scope':SCOPE})
        if result:
            n=result['new_binding_node_id'];need(n not in targets,'E_PIN','expression result binding identity reused across audits')
            targets[n]={'audit_sha256':k,'mapping':None,'origin_kind':'generated_expression_result_binding_no_source_counterpart','expression_result_binding':result}
        for e in a['external_bindings']:
            need(sha(e['destination_value'])==e['destination_value_sha256'] and set(e['source_reference_node_ids'])=={z['source_node_id']for z in e['target_references']},'E_PIN','exact original explicit external binding provenance')
            for z in e['target_references']:
                m=by_source.get(z['source_node_id']);need(m is not None and m['new_node_id']==z['new_node_id']and m['new_node_sha256']==z['new_node_sha256']==e['destination_value_sha256'],'E_PIN','original external copied reference mapping/hash differs')
        for e in a['local_bindings']:
            m=by_source.get(e['source_binding_node_id']);need(m is not None and m['new_node_id']==e['new_binding_node_id'],'E_PIN','original copied local binding mapping differs')
            if profile in (CONTROL,PROJECT,SIGNATURE,MOVE):
                need(isinstance(e.get('assignments'),list),'E_PIN','original v2 explicit assignment mapping required')
            else:need('assignments'not in e,'E_PIN','original v1 clipboard does not declare v2 assignment edges')
            for z in e['references']+e.get('assignments',[]):
                m=by_source.get(z['source_node_id']);need(m is not None and m['new_node_id']==z['new_node_id']and m['new_node_sha256']==z['new_node_sha256'],'E_PIN','original internal reference/assignment mapping/hash differs')
            if profile in (CONTROL,PROJECT,SIGNATURE,MOVE):
                for z in e['assignments']:need(by_source[z['source_node_id']]['kind']=='stmt','E_PIN','exact original v2 writable bind statement mapping required')
        for t in a['static_targets']:
            for z in t['calls']:
                m=by_source.get(z['source_node_id']);need(m is not None and m['new_node_id']==z['new_node_id']and m['new_node_sha256']==z['new_node_sha256'],'E_PIN','original copied static target call mapping/hash differs')
        if profile in (CONTROL,PROJECT,SIGNATURE,MOVE) and a['paste_revision']==snapshot['revision']:
            control_records[k]=control_projection(snapshot,registry,a,k)
    for v in sources.values():v.sort(key=lambda r:(r['paste_revision'],r['new_node_id']))
    proof={'profile':profile,'original_clipboard_history_sha256':sha(h),'paste_count':len(audits),'allocated_copy_node_count':len(targets),'original_source_identity_count':len(sources),'scope':SCOPE}
    if profile in (CONTROL,PROJECT,SIGNATURE,MOVE):proof['clipboard_history_schema']=h['schema']
    evidence['clipboard_provenance']=proof
    result={'copy_projection':proof,'copy_audits':audits,'copy_target_records':targets,'copy_source_records':sources,'copy_template_origins':template_origins}
    if profile in (CONTROL,PROJECT,SIGNATURE,MOVE):result['copy_control_records']=control_records
    return result

def proof(rd):
    p=rd.m.get('copy_projection')
    need(rd.m.get('admission')=='exact_accepted_snapshot_original_authority_read'and (rd.m.get('node_registry')or{}).get('profile')in PROFILES and isinstance(p,dict)and p['profile']==rd.m['node_registry']['profile'],'E_SCOPE','exact original accepted clipboard index required')
    if p['profile'] in (CONTROL,PROJECT,SIGNATURE,MOVE):need(p.get('clipboard_history_schema')=='bind-graph-control-clipboard-history-v2','E_SCOPE','exact original control clipboard v2 schema required')
    return p

def audit(rd,k):
    proof(rd);need(rd.has('copy-audit',k),'E_NOT_FOUND','exact original clipboard paste audit absent')
    a=rd.get('copy-audit',k);need(sha(a)==k and a['approval_copied']is False,'E_CACHE','original clipboard audit fingerprint/scope differs')
    return a

def state(rd,id,serial):
    proof(rd);need(serial(id)is not None,'E_QUERY','exact stable source/target NodeID required')
    st=rd.node_state(id)
    if st!='live':return {'node_id':id,'status':'retired'if st=='retired'else'absent_from_exact_registry_not_retirement'}
    x=rd.get('node-meta',id);z=x['node'];return {'node_id':id,'status':'live','definition_id':z['definition_id'],'path':z['path'],'kind':z['kind'],'node_sha256':z['node_sha']}

def summary(a,k,rd):
    # Do not label the template's original digest as a verified historical
    # Pin; original source_program is the actually verified predecessor.
    out={'audit_sha256':k,'paste_revision':a['paste_revision'],'template_sha256':a['template_sha256'],'verified_source_program':a['source_program'],'source_definition_id':a['source_definition_id'],'source_selection':a['source_selection'],'destination_definition_id':a['destination_definition_id'],'destination':a['destination'],'approval_copied':False,'allocated_node_count':len(a['allocated_node_ids']),'mapped_source_node_count':len(a['node_mapping']),'scope':SCOPE}
    if rd.m['copy_projection']['profile'] in (CONTROL,PROJECT,SIGNATURE,MOVE):out['clipboard_history_schema']=rd.m['copy_projection']['clipboard_history_schema']
    if rd.has('copy-template-origin',k):
        z=rd.get('copy-template-origin',k);need(z['template_sha256']==a['template_sha256'],'E_CACHE','recorded original template input digest differs');out['recorded_template_input']=z
    else:out['recorded_template_input']={'status':'unavailable_at_this_exact_pin_select_actual_paste_snapshot','scope':'recorded_not_independently_historical_authority_verified'}
    return out

def mapped(rd,id,serial,allow_absent=False):
    proof(rd)
    if not rd.has('copy-target-origin',id):
        need(allow_absent,'E_NOT_FOUND','exact original copied or generated NodeID absent from accepted paste audit')
        return None,None
    p=rd.get('copy-target-origin',id);a=audit(rd,p['audit_sha256']);m=p['mapping'];card=summary(a,p['audit_sha256'],rd)
    card.update(origin_kind=p['origin_kind'],target_node_id=id,current_target_state=state(rd,id,serial))
    if m is not None:
        need(m in a['node_mapping'] and m['new_node_id']==id,'E_CACHE','exact clipboard target mapping differs')
        card['mapping']=m;card['current_source_state']=state(rd,m['source_node_id'],serial)
        for k,rec,pathkey,hashkey in (('source',m['source_node_id'],'source_path','source_node_sha256'),('target',id,'new_path','new_node_sha256')):
            z=card['current_'+k+'_state'];card['current_'+k+'_matches_recorded_hash']=z.get('node_sha256')==m[hashkey]if z['status']=='live'else None
            card['current_'+k+'_matches_recorded_path']=z.get('path')==m[pathkey]if z['status']=='live'else None
        src=m['source_node_id'];card['external_binding_facts']=[z for z in a['external_bindings']if src in z['source_reference_node_ids']]
        card['local_binding_facts']=[z for z in a['local_bindings']if src==z['source_binding_node_id']or any(x['source_node_id']==src for x in z['references']+z.get('assignments',[]))]
        card['static_target_facts']=[z for z in a['static_targets']if any(x['source_node_id']==src for x in z['calls'])]
    else:
        need(p['origin_kind']=='generated_expression_result_binding_no_source_counterpart'and p['expression_result_binding']==a['expression_result_binding']and id==a['expression_result_binding']['new_binding_node_id'],'E_CACHE','exact original generated result binding differs')
        card['expression_result_binding']=p['expression_result_binding']
    if rd.m['copy_projection']['profile'] in (CONTROL,PROJECT,SIGNATURE,MOVE):
        c=control_record(rd,p['audit_sha256'])
        if c is None:card['historical_control_facts']={'status':'unavailable_at_this_exact_pin_select_actual_paste_snapshot','scope':CONTROL_SCOPE}
        else:
            # Select every exact lexical edge incident on the mapped new node
            # (including declaration/assignment or enclosing loop/control).
            card['historical_control_facts']={'scope':CONTROL_SCOPE,'edges':[x for x in c['edges']if id in (x.get('new_parent_node_id'),x.get('new_child_node_id'))]}
    return card,a

def target(rd,id,serial):
    card,a=mapped(rd,id,serial);return card,[]

def source(rd,id,serial):
    proof(rd);need(rd.has('copy-source-history',id),'E_NOT_FOUND','no original accepted copy-source audit for exact NodeID')
    rows=rd.get('copy-source-history',id);need(all(z['source_node_id']==id for z in rows),'E_CACHE','exact copied-source reverse posting differs')
    return {'source_node_id':id,'current_source_state':state(rd,id,serial),'actual_recorded_copy_count':len(rows),'scope':SCOPE},rows

def full(rd,k):
    a=audit(rd,k);card=summary(a,k,rd);card.update(external_bindings=a['external_bindings'],local_bindings=a['local_bindings'],static_targets=a['static_targets'],expression_result_binding=a['expression_result_binding'],shifted_node_ids=a['shifted_node_ids'],allocated_node_ids=a['allocated_node_ids'])
    if rd.m['copy_projection']['profile'] in (CONTROL,PROJECT,SIGNATURE,MOVE):
        c=control_record(rd,k);card['historical_control_facts']=c if c is not None else{'status':'unavailable_at_this_exact_pin_select_actual_paste_snapshot','scope':CONTROL_SCOPE}
    return card,a['node_mapping']

def compare_readers(readers,base,current,id,cap,metrics,serial):
    if rd_profile(readers[0])==PROJECT and any(r.has('cross-copy-target-origin',id)for r in readers):
        import cross_copy_provenance_index as cross
        return cross.compare_readers(readers,base,current,id,cap,metrics,serial)
    states=[];events=[];prior=None
    for j,r in enumerate(readers):
        proof(r);card,a=mapped(r,id,serial,True);row={'program':r.pin,'target_state':state(r,id,serial),'origin':card}
        if prior is not None and prior['origin']is not None:
            need(card is not None and card['audit_sha256']==prior['origin']['audit_sha256'],'E_PIN','original accepted clipboard provenance disappeared or was rebound')
        if j and card is not None and prior['origin']is None:
            b=readers[j-1];need(a['paste_revision']==r.pin['revision']and a['source_program']==b.pin and prior['target_state']['status']=='absent_from_exact_registry_not_retirement'and row['target_state']['status']=='live','E_PIN','exact adjacent original fresh paste provenance differs')
            m=card.get('mapping');event={'verified_source_program':b.pin,'accepted_paste_program':r.pin,'audit_sha256':card['audit_sha256'],'target_node_id':id,'target_before':prior['target_state'],'target_after':row['target_state'],'origin_kind':card['origin_kind'],'recorded_template_input':card['recorded_template_input'],'scope':'actual exact adjacent source and paste registry witness; no runtime or approval'}
            if m:
                old=state(b,m['source_node_id'],serial);new=row['target_state']
                need(old['status']=='live'and old['node_sha256']==m['source_node_sha256']and old['path']==m['source_path']and old['definition_id']==a['source_definition_id']and old['kind']==m['kind'] and new['node_sha256']==m['new_node_sha256']and new['path']==m['new_path']and new['definition_id']==a['destination_definition_id']and new['kind']==m['kind'],'E_PIN','original mapped actual adjacent source/target content or identity differs')
                event['source_node_at_verified_predecessor']=old;event['mapping']=m
            else:event['expression_result_binding']=card['expression_result_binding']
            if rd_profile(r) in (CONTROL,PROJECT,SIGNATURE,MOVE):
                c=card['historical_control_facts'];need('edges'in c,'E_PIN','exact adjacent control clipboard lexical witness absent')
                event['historical_control_facts']=c
                for edge in c['edges']:
                    for role in ('parent','child'):
                        sid=edge['source_'+role+'_node_id'];nid=edge['new_'+role+'_node_id'];before_node=state(b,sid,serial);after_node=state(r,nid,serial)
                        need(before_node['status']=='live'and after_node['status']=='live'and before_node['node_sha256']==edge['source_'+role+'_sha256']and after_node['node_sha256']==edge['new_'+role+'_sha256']and before_node['path']==edge['source_'+role+'_path']and after_node['path']==edge['new_'+role+'_path'],'E_PIN','exact adjacent lexical edge node hash witness differs')
            events.append(event)
        states.append(row);prior=row
    need(any(z['origin']is not None for z in states),'E_NOT_FOUND','no original accepted copied identity across exact selected history')
    res={'ok':True,'schema':'bind-authenticated-copy-history-v1','base_program':base,'current_program':current,'selected_node_id':id,'history_checks':states,'observed_adjacent_paste_events':events,'metrics':metrics,'complete_source_canonical_bytes_if_read_all_selected_revisions':sum(r.m['source_canonical_bytes']for r in readers),'scope':SCOPE,'freshness':'exact_explicit_cached_pins_only_current_head_not_checked','authorization_granted':False,'committed':False}
    need(len(canon(res))+1<=cap,'E_BUDGET','bounded exact copy history receipt')
    return res

def rd_profile(rd):return rd.m['copy_projection']['profile']

def control_record(rd,k):
    proof(rd)
    if not rd.has('copy-control-facts',k):return None
    v=rd.get('copy-control-facts',k);need(v['audit_sha256']==k and v['paste_revision']==rd.pin['revision'],'E_CACHE','exact historical control lexical witness pin differs')
    return v

def control_projection(snapshot,registry,a,k):
    """Derive only original actual lexical control structure at paste snapshot.

    V70 does not store loop targets as separate canonical authority. Verify
    the nearest enclosing keep BODY ancestor using actual accepted registry
    and source, then prove the source/target loop identities are one explicit
    original copy-map pair. Never guess dynamic path execution or reconstruct
    from a later graph.
    """
    from standard_direct_large import canonical_defs
    from query_object_view import at
    ds=canonical_defs(snapshot);live=registry['live'];inv={(z['definition_id'],tuple(z['path'])):i for i,z in live.items()};mp={z['source_node_id']:z for z in a['node_mapping']};f=a['source_definition_id'];g=a['destination_definition_id'];edges=[]
    def actual(i,owner,expected_hash):
        z=live.get(i);need(isinstance(z,dict)and z['definition_id']==owner,'E_PIN','exact copied control node not live at paste')
        n=at(ds[owner],z['path']);need(sha(n)==expected_hash,'E_PIN','exact original control node hash differs at paste');return z,n
    def pair(i):
        m=mp.get(i);need(m is not None,'E_PIN','exact original selected control relation endpoint absent from mapping')
        s0,sx=actual(i,f,m['source_node_sha256']);t0,tx=actual(m['new_node_id'],g,m['new_node_sha256'])
        need(s0['kind']==t0['kind']==m['kind'],'E_PIN','exact mapped control node kind differs')
        return m,s0,sx,t0,tx
    def edge(kind,parent,child,label=None):
        p,_,_,_,_=pair(parent);c,_,_,_,_=pair(child)
        z={'kind':kind,'source_parent_node_id':parent,'new_parent_node_id':p['new_node_id'],'source_parent_sha256':p['source_node_sha256'],'new_parent_sha256':p['new_node_sha256'],'source_parent_path':p['source_path'],'new_parent_path':p['new_path'],'source_child_node_id':child,'new_child_node_id':c['new_node_id'],'source_child_sha256':c['source_node_sha256'],'new_child_sha256':c['new_node_sha256'],'source_child_path':c['source_path'],'new_child_path':c['new_path'],'scope':CONTROL_SCOPE}
        if label is not None:z['label']=label
        edges.append(z)
    def child(parent,sp,tp,suffix,kind,label=None):
        a0=inv.get((f,tuple(sp)+suffix));b0=inv.get((g,tuple(tp)+suffix));need(a0 is not None and b0 is not None and a0 in mp and mp[a0]['new_node_id']==b0,'E_PIN','exact control child identity mapping differs')
        edge(kind,parent,a0,label)
    def nearest(owner,path):
        # Only the body of keep establishes its lexical break/continue target,
        # not else; once and match do not introduce an enclosing loop.
        for j in range(len(path)-1,-1,-1):
            if path[j]!='body':continue
            parent=tuple(path[:j]);nid=inv.get((owner,parent))
            if nid is None or live[nid]['kind']!='stmt':continue
            n=at(ds[owner],parent)
            if n.get('op')=='activate'and n.get('mode')=='keep':return nid
        return None
    for i,m in mp.items():
        _,s0,sx,t0,tx=pair(i);sp=s0['path'];tp=t0['path']
        if m['kind']=='stmt':
            op=sx['op'];need(tx['op']==op,'E_PIN','copied control statement operation changed')
            if op=='activate':
                need(sx['mode']==tx['mode']and ('else'in sx)==('else'in tx),'E_PIN','exact copied activate mode/branch shape differs')
                child(i,sp,tp,('cond',),'explicit_control_condition',sx['mode'])
                child(i,sp,tp,('body',),'explicit_control_child_block','body')
                if 'else'in sx:child(i,sp,tp,('else',),'explicit_control_child_block','else')
            elif op=='match':
                need(set(sx['cases'])==set(tx['cases']),'E_PIN','exact copied match cases differ')
                child(i,sp,tp,('value',),'explicit_match_value')
                for tag in sorted(sx['cases']):child(i,sp,tp,('cases',tag),'explicit_match_case',tag)
            elif op in ('break','continue'):
                old_loop=nearest(f,sp);new_loop=nearest(g,tp)
                need(old_loop is not None and old_loop in mp and mp[old_loop]['new_node_id']==new_loop,'E_PIN','exact copied lexical transfer enclosing loop identity differs')
                edge('lexical_control_transfer_enclosing_keep',old_loop,i,op)
        elif m['kind']=='case':
            need(('bind'in sx)==('bind'in tx),'E_PIN','exact copied payload binding shape differs')
            child(i,sp,tp,('body',),'explicit_match_arm_body')
            if 'bind'in sx:child(i,sp,tp,('bind',),'explicit_match_payload_binder')
    for b in a['local_bindings']:
        source=b['source_binding_node_id'];p,_,_,_,_=pair(source)
        need(p['new_node_id']==b['new_binding_node_id'],'E_PIN','exact original binding scope mapping differs')
        for z in b['references']:edge('original_explicit_internal_read',source,z['source_node_id'])
        for z in b['assignments']:edge('original_explicit_internal_assignment',source,z['source_node_id'])
    # Every relation comes from the original map and actual graph at this pin.
    # No reconstruction from a current graph on subsequent accepted revisions.
    return {'audit_sha256':k,'paste_revision':a['paste_revision'],'edges':sorted(edges,key=canon),'scope':CONTROL_SCOPE}
