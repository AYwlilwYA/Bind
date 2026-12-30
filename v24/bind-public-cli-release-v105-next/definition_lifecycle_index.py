"""Read-only exact definition identity/display/retirement and direct references.
Source and original snapshot lifecycle registry stay the sole authorities."""
from query_object_view import need,canon,sha,at
PROFILE='standard-0.1-workbench-direct-definition'
MIGRATION='standard-0.1-workbench-direct-definition-migration'
CLIPBOARD='standard-0.1-workbench-direct-clipboard'
CONTROL='standard-0.1-workbench-direct-control-clipboard'
PROJECT='standard-0.1-workbench-direct-project-clipboard'
SIGNATURE='standard-0.1-workbench-direct-signature-lifecycle'
MOVE='standard-0.1-workbench-direct-graph-move'
MULTI_EDIT='standard-0.1-workbench-direct-multi-entry-edit'
PROFILES=(PROFILE,MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE)
SCOPE='exact_accepted_definition_and_static_port_declarations_original_lifecycle_metadata_and_explicit_source_refs_not_runtime_dispatch'

def project(source,snapshot,orig,defs,registry,inv,rows,cards,evidence,profile=PROFILE):
    # Use the actual original lifecycle verifier, not invented tombstones.
    import standard_definition_project as original
    multi=profile==MULTI_EDIT
    scope='exact_immutable_V75_declared_definition_and_static_port_source_records_not_definition_lifecycle_or_runtime' if multi else SCOPE
    # V75 permits no definition lifecycle. Internal immutable definition/port
    # cards are needed by graph/signature history, not a lifecycle authority.
    if multi:
        need('definition_lifecycle' not in snapshot['relation_report'] and 'original_definition_retirements' not in snapshot['relation_report'],'E_SCOPE','V75 immutable definition scope only')
    m={'retired':{},'created':{},'display':{}} if multi else original.metadata(snapshot);original_retired={};migration_history=None
    if profile in (MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE):
        import standard_existing_definition_project as migration
        migration_history=migration.history(snapshot);original_retired=migration_history['retired']
    need((profile in PROFILES or multi) and not(set(original_retired)&set(m['retired'])),'E_PIN','exact disjoint original and created-definition retirement registries')
    all_retired={**m['retired'],**original_retired}
    need(multi or not source['role_scope'],'E_SCOPE','exact ordinary definition lifecycle scope only')
    rec={};ports={};incoming={f:[]for f in defs};outgoing={f:[]for f in defs};live_count={f:0 for f in defs};retired_ports={}
    for i,v in registry['live'].items():live_count[v['definition_id']]+=1
    for f,n in defs.items():
        for i in n['port_display_order']:
            path=orig[f]['path']+['ports',i];z=n['ports'][i]
            need(i not in ports and at(source,path)==z,'E_PIN','exact unique static PortID source declaration')
            ports[i]={'card':{'port_id':i,'kind':'static_port','definition_id':f,'status':'live','canonical_source_path':path,'canonical_object_sha256':sha(z),'declaration_or_tombstone':z,'display_index':n['port_display_order'].index(i),'scope':scope},'rows':[]}
    for i,z in source['retired_ports'].items():
        f=z['definition_id'];need(i not in ports and (f in defs or f in all_retired) and type(z['retired_revision'])is int and 2<=z['retired_revision']<=snapshot['revision'],'E_PIN','exact original static PortID tombstone owner or retired DefID')
        if f in all_retired:need(z['retired_revision']<=all_retired[f]['retired_revision'],'E_PIN','port tombstone postdates retired owner')
        ports[i]={'card':{'port_id':i,'kind':'static_port','definition_id':f,'status':'retired','owner_status':'retired'if f in all_retired else'live','canonical_source_path':['retired_ports',i],'canonical_object_sha256':sha(z),'declaration_or_tombstone':z,'scope':scope},'rows':[]}
        retired_ports.setdefault(f,[]).append(i)
    for nid,v in registry['live'].items():
        if v['kind']!='expr':continue
        f=v['definition_id'];p=v['path'];n=at(defs[f],p)
        if n['op']=='ref' and n.get('id')in ports:
            pr=ports[n['id']];need(pr['card']['status']=='live'and pr['card']['definition_id']==f,'E_PIN','original explicit PortID reference owner differs')
            pr['rows'].append({'kind':'port_reference','definition_id':f,'path':p,'node_id':nid,'node_sha256':sha(n),'scope':scope})
    for z in rows:
        f=z['owner'];outgoing[f].append(z)
        if z['target_status']!='present_source':continue
        target=z['target'];incoming[target].append(z);key='stable_call'if z['relation']=='call'else'stable_capture'if z['relation']=='closure'else None
        if key is None:continue
        actual=at(source,z['locator']);path=registry['live'][z['reference_node_id']]['path'];argkey='args'if z['relation']=='call'else'captures'
        for edge in z[key]['evaluation_edges']:
            i=edge['port_identity'];r=ports.get(i);j=edge['evaluation_index'];a=edge['argument_node_id'];arg=actual[argkey][j]['value']
            need(r is not None and r['card']['status']=='live'and r['card']['definition_id']==target and inv.get((f,tuple(path)+(argkey,j,'value')))==a,'E_PIN','exact original explicit ordered argument and static PortID')
            r['rows'].append({'kind':'static_call_argument'if z['relation']=='call'else'closure_capture','definition_id':f,'consumer_node_id':z['reference_node_id'],'consumer_node_sha256':z['node_fingerprint'],'argument_node_id':a,'argument_node_sha256':sha(arg),'evaluation_index':j,'argument_path':path+[argkey,j,'value'],'scope':scope})
    for i,r in ports.items():
        if r['card']['status']=='retired':need(not r['rows'],'E_PIN','retired port has explicit live reference')
        r['rows'].sort(key=canon)
    def ref_meta(z):
        z=sorted(z,key=canon);ids=[x['reference_node_id']for x in z]
        return {'exact_explicit_reference_rows_sha256':sha(z),'count':len(z),'reference_node_ids':ids[:64],'omitted':max(0,len(ids)-64),'scope':'explicit_known_source_refs_only_no_runtime_or_dynamic_completeness'}
    for f,n in defs.items():
        label=original.display(snapshot,f,m);created=m['created'].get(f,{}).get('created_revision',1)
        d={'definition_id':f,'status':'live','display_name':label,'created_revision':created,'canonical_definition_sha256':sha(n),'canonical_source_path':orig[f]['path'],'live_port_ids':n['port_display_order'],'retired_port_ids':sorted(retired_ports.get(f,[])),'live_node_count':live_count[f],'incoming_explicit':ref_meta(incoming[f]),'outgoing_explicit':ref_meta(outgoing[f]),'scope':scope}
        rec[f]=d;cards[f]['definition_display_name']=label;cards[f]['definition_lifecycle_scope']='original_static_DefID_display_not_lifecycle'if multi else'original_snapshot_display_metadata_not_identifier_or_abi'
    for f,z in m['retired'].items():
        need(f not in rec,'E_PIN','retired DefID reused')
        rec[f]={'definition_id':f,'status':'retired',**z,'live_port_ids':[],'retired_port_ids':sorted(retired_ports.get(f,[])),'live_node_count':0,'incoming_explicit':ref_meta([]),'outgoing_explicit':ref_meta([]),'scope':scope}
    for f,z in original_retired.items():
        need(f not in rec,'E_PIN','original retired stable DefID reused')
        rec[f]={'definition_id':f,'status':'retired','created_revision':z['first_revision'],**z,'retirement_audit':z,'live_port_ids':[],'retired_port_ids':sorted(retired_ports.get(f,[])),'live_node_count':0,'incoming_explicit':ref_meta([]),'outgoing_explicit':ref_meta([]),'scope':scope}
    proof={'profile':profile,'lifecycle_metadata_sha256':sha(m),'declared_live_count':len(defs),'explicit_retired_count':len(all_retired),'scope':scope}
    if migration_history is not None:proof.update(original_retirements_sha256=sha(migration_history),retired_original_definition_count=len(original_retired))

    if multi:proof={'profile':profile,'declared_live_count':len(defs),'scope':'immutable_V75_declared_definition_and_port_cards_not_definition_lifecycle'}
    evidence['immutable_definition_cards'if multi else'definition_lifecycle']=proof
    evidence['port_history']={'exact_card_directory_sha256':sha({i:r['card']for i,r in ports.items()}),'live_count':sum(r['card']['status']=='live'for r in ports.values()),'retired_count':sum(r['card']['status']=='retired'for r in ports.values()),'scope':scope}
    return {'definition_history_records':rec,'definition_history_projection':proof,'port_history_records':ports,'port_history_directory':sorted(ports)}

def state(rd,f,allow_absent=False):
    p=rd.m.get('definition_history_projection')
    need(rd.m.get('admission')=='exact_accepted_snapshot_original_authority_read'and (rd.m.get('node_registry')or{}).get('profile')in PROFILES and isinstance(p,dict)and p['profile']==rd.m['node_registry']['profile'],'E_SCOPE','exact original definition lifecycle index required')
    need(isinstance(f,str)and '::'in f,'E_QUERY','exact qualified stable DefID required')
    if not rd.has('definition-history-card',f):
        need(allow_absent,'E_NOT_FOUND','exact original live or retired DefID absent')
        return {'definition_id':f,'status':'absent_from_exact_registry_not_retirement'}
    v=rd.get('definition-history-card',f);need(v['definition_id']==f and v['status']in ('live','retired') and (v['status']=='live')==(f in rd.ids),'E_CACHE','authenticated exact definition status differs')
    return v

def selected(rd,f):
    c=state(rd,f);rows=rd.get('in',f)if c['status']=='live'else[]
    need(len(rows)==c['incoming_explicit']['count']and sha(rows)==c['incoming_explicit']['exact_explicit_reference_rows_sha256'],'E_CACHE','original exact incoming reference posting differs')
    return c,[{'kind':'explicit_source_reference',**z}for z in rows]

def compare_readers(readers,pv,base,current,f,cap,metrics):
    states=[state(r,f,True)for r in readers]
    need(any(v['status']!='absent_from_exact_registry_not_retirement'for v in states),'E_NOT_FOUND','stable definition absent throughout selected exact history')
    h=[];migrations=[]
    for j,(r,v)in enumerate(zip(readers,states)):
        why=[];b=states[j-1]if j else None
        if b:
            # Original accepted history may not recycle a DefID or erase a
            # retirement. Check explicit lifecycle metadata, not equal names.
            if b['status']=='retired':need(v['status']=='retired'and v['created_revision']==b['created_revision']and v['retired_revision']==b['retired_revision']and v['last_display_name']==b['last_display_name']and canon(v.get('retirement_audit'))==canon(b.get('retirement_audit')),'E_PIN','retired original definition identity/audit changed or reused')
            if b['status']=='live':
                need(v['status']in ('live','retired')and v['created_revision']==b['created_revision'],'E_PIN','accepted live definition identity disappeared or recreated')
                if v['status']=='retired':
                    need(v['retired_revision']==r.pin['revision']and v['last_display_name']==b['display_name'],'E_PIN','exact adjacent definition retirement metadata differs')
                    if v.get('retirement_audit') is not None:
                        migrations.append(audit_transition(readers[j-1],r,b,v))
            if b['status']=='absent_from_exact_registry_not_retirement'and v['status']=='live':need(v['created_revision']==r.pin['revision'],'E_PIN','new adjacent stable definition creation revision differs')
            if v['status']!=b['status']:why.append({'live':'became_live_in_exact_adjacent_registry','retired':'explicitly_retired','absent_from_exact_registry_not_retirement':'absent_from_exact_registry_not_retirement'}[v['status']])
            if v['status']==b['status']=='live':
                if v['display_name']!=b['display_name']:why.append('original_display_name_changed')
                if v.get('canonical_definition_sha256')!=b.get('canonical_definition_sha256'):why.append('canonical_definition_changed')
                if v.get('live_port_ids')!=b.get('live_port_ids'):why.append('explicit_live_port_directory_changed')
            if canon(v.get('incoming_explicit'))!=canon(b.get('incoming_explicit')):why.append('explicit_incoming_reference_posting_changed')
            if canon(v.get('outgoing_explicit'))!=canon(b.get('outgoing_explicit')):why.append('explicit_outgoing_reference_posting_changed')
        h.append({'program':r.pin,'identity':v,'changes_from_previous':why,'original_policy_pin_unchanged':pv[j]['approved_spec_sha256']==pv[0]['approved_spec_sha256'],'original_engine_pins_unchanged':pv[j]['original_engine_pins_sha256']==pv[0]['original_engine_pins_sha256']})
    res={'ok':True,'schema':'bind-authenticated-definition-history-v1','base_program':base,'current_program':current,'selected_definition_id':f,'history_checks':h,'metrics':metrics,'complete_source_canonical_bytes_if_read_all_selected_revisions':sum(r.m['source_canonical_bytes']for r in readers),'freshness':'exact_explicit_cached_pins_only_current_head_not_checked','scope':SCOPE,'behavior_status':'unknown_requires_original_complete_planner_independent_gate_and_CAS','authorization_granted':False,'committed':False}
    if pv[0]['profile']in (MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE):
        res['observed_original_retirement_transitions']=migrations
        # If comparison starts after retirement, no prior incoming edges are
        # available within selected exact history. Do not reconstruct them.
        res['original_retirement_witness_scope']='exact_adjacent_selected_history_only_not_reconstructed_from_equal_source_or_runtime'
    need(len(canon(res))+1<=cap,'E_BUDGET','bounded definition history receipt')
    return res

def audit_transition(before,after,old,retired):
    """Show actual accepted edge identity at the unique original retirement.
    Never infer a replacement or match against equal values/paths.
    """
    a=retired['retirement_audit'];f=old['definition_id']
    need(before.m['definition_history_projection']['profile']==after.m['definition_history_projection']['profile'] and after.m['definition_history_projection']['profile']in (MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE) and a['old_definition_sha256']==old['canonical_definition_sha256'] and a['retired_revision']==after.pin['revision'],'E_PIN','exact original adjacent retirement source audit differs')
    old_card,old_rows=selected(before,f)
    need(canon(old)==canon(old_card)and retired['incoming_explicit']['count']==0 and retired['live_port_ids']==[],'E_PIN','exact old explicit refs/new retired identity differ')
    def port(rd,id,status,owner):
        need(rd.has('port-history-card',id),'E_CACHE','original exact port posting missing')
        x=rd.get('port-history-card',id)['card'];need(x['port_id']==id and x['status']==status and x['definition_id']==owner,'E_CACHE','original exact port identity/status differs')
        return x['declaration_or_tombstone']
    old_ports={}
    for id in old['live_port_ids']:
        oldp=port(before,id,'live',f);newp=port(after,id,'retired',f)
        need(newp['retired_revision']==after.pin['revision'] and newp['definition_id']==f and newp['name']==oldp['abi_name'] and canon(newp['type'])==canon(oldp['type']),'E_PIN','exact original retired port declaration differs')
        old_ports[id]=oldp
    target=a['replacement_definition_id'];mapping={};witness=[]
    if target is None:
        need(a['replacement_definition_sha256'] is None and a['port_mapping']==[] and old_rows==[],'E_PIN','exact original unreferenced retirement audit differs')
    else:
        tc=state(after,target);need(tc['status']=='live'and tc['canonical_definition_sha256']==a['replacement_definition_sha256'],'E_PIN','original replacement fingerprint differs at retirement')
        for x in a['port_mapping']:
            need(isinstance(x,dict)and set(x)=={'old_port_id','new_port_id'},'E_PIN','exact original explicit port mapping')
            p,q=x['old_port_id'],x['new_port_id'];need(p in old_ports and q in tc['live_port_ids']and p not in mapping and q not in mapping.values(),'E_PIN','exact original bijective port mapping')
            newp=port(after,q,'live',target);need(canon(old_ports[p]['type'])==canon(newp['type']),'E_PIN','explicit mapped original port types differ');mapping[p]=q
        need(set(mapping)==set(old_ports)and set(mapping.values())==set(tc['live_port_ids']) and bool(old_rows),'E_PIN','exact complete original migration mapping or old callers')
        for row in old_rows:
            need(row['relation']=='call'and row['target']==f,'E_PIN','original retirement has non-static explicit source reference')
            nid=row['reference_node_id'];need(before.node_state(nid)==after.node_state(nid)=='live','E_PIN','stable original call identity not preserved')
            b=before.get('node-meta',nid);z=after.get('node-meta',nid);bn=b['node'];zn=z['node'];bf=b['call_facts'];zf=z['call_facts']
            need(bn['definition_id']==zn['definition_id']==row['owner']and bn['path']==zn['path']and bn['node_sha']==row['node_fingerprint']and bf is not None and zf is not None and bf['relation']==zf['relation']=='call'and bf['target_definition_id']==f and zf['target_definition_id']==target,'E_PIN','exact original call anchor/target migration differs')
            be=bf['stable_call']['evaluation_edges'];ze=zf['stable_call']['evaluation_edges'];need(be==row['stable_call']['evaluation_edges'] and len(be)==len(ze)==len(mapping),'E_PIN','exact original ordered argument edge count differs')
            edges=[]
            for j,(x,y)in enumerate(zip(be,ze)):
                p,q=x['port_identity'],y['port_identity'];arg=x['argument_node_id']
                need(mapping.get(p)==q and x['evaluation_index']==y['evaluation_index']==j and arg==y['argument_node_id'] and before.node_state(arg)==after.node_state(arg)=='live','E_PIN','original argument identity/order/explicit mapped PortID differs')
                u=before.get('node-meta',arg)['node'];v=after.get('node-meta',arg)['node'];need(u['definition_id']==v['definition_id']==row['owner']and u['path']==v['path']and u['node_sha']==v['node_sha'],'E_PIN','original argument location or canonical value differed')
                edges.append({'old_port_id':p,'new_port_id':q,'argument_node_id':arg,'evaluation_index':j,'value_sha256':u['node_sha']})
            witness.append({'call_node_id':nid,'owner':row['owner'],'path':bn['path'],'old_target':f,'new_target':target,'old_call_sha256':bn['node_sha'],'new_call_sha256':zn['node_sha'],'ordered_edges':edges})
    return {'before_program':before.pin,'retirement_program':after.pin,'original_definition_id':f,'replacement_definition_id':target,'original_retirement_audit':a,'retired_port_ids':old['live_port_ids'],'explicit_migrated_call_count':len(witness),'explicit_migrated_calls':witness,'scope':'exact_original_adjacent_source_NodeID_PortID_evaluation_order_not_runtime_observation_or_behavior_proof'}
