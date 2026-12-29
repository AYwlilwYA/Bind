"""Read the single accepted direct-static Bind 0.1 authority, not lowered wire.

The original verifier owns semantics/NodeIDs; this module projects read-only
canonical reference records and delegates path computation to actual Bind.
"""
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
import context_graph_runtime as graph
import standard_special_metadata as special
import standard_lock_metadata as lockmeta
import statement_history_index as statementmeta
import definition_lifecycle_index as defmeta
import copy_provenance_index as copymeta
import cross_copy_provenance_index as crossmeta
import static_signature_index as signaturemeta
import graph_move_history_index as movemeta
import multi_entry_history_index as multi_history
import query_object_view as view
from query_object_view import Error,need,canon,sha,at
PROFILE='standard-0.1-workbench-direct'
LARGE='standard-0.1-workbench-direct-large'
MULTI='standard-0.1-workbench-direct-multi-entry'
MULTI_EXPORTED='standard-0.1-workbench-direct-multi-entry-exported'
MULTI_EDIT=multi_history.PROFILE
VIRTUAL='standard-0.1-workbench-direct-virtual'
LOCKED='standard-0.1-workbench-direct-large-locked'
LOCK_REVISION=lockmeta.PROFILE
STATEMENT=statementmeta.PROFILE
DEFINITION=defmeta.PROFILE
MIGRATION=defmeta.MIGRATION
CLIPBOARD=copymeta.PROFILE
CONTROL=copymeta.CONTROL
PROJECT=crossmeta.PROFILE
SIGNATURE=signaturemeta.PROFILE
MOVE=movemeta.PROFILE
SCHEMA='bind-standard-bundle-v0.1'
def is_standard(profile):return profile in (PROFILE,LARGE,MULTI,MULTI_EXPORTED,MULTI_EDIT,VIRTUAL,LOCKED,LOCK_REVISION,STATEMENT,DEFINITION,MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE,*special.CALLABLE_PROFILES,special.ATOMIC)
def profile_for(profile):
    need(is_standard(profile),'E_SCOPE','exact accepted direct standard implementation required')
    if profile==special.ATOMIC:
        import standard_atomic_direct as dp
    elif profile==special.PORT_LIFECYCLE:
        import standard_direct_lifecycle_wire as dp
    elif profile in special.RESULT_PROFILES:
        import standard_direct_result as dp
    elif profile in (special.CALLABLE,special.CLOSED):
        import standard_direct_callable as dp
    elif profile==VIRTUAL:
        import standard_direct_virtual as dp
    elif profile in (LOCKED,LOCK_REVISION):
        from standard_locked_project import base as dp
    elif profile in (LARGE,MULTI,MULTI_EXPORTED,MULTI_EDIT,STATEMENT,DEFINITION,MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE):
        import standard_direct_large as dp
    else:
        import direct_port_project as dp
    return dp
def file_source(source):return isinstance(source,dict)and source.get('schema')==SCHEMA
def profile_of(snapshot):
    # LockedDirectProfile deliberately inherits the base direct-large
    # relation_report label. Its actual authority is selected by the host,
    # proven by all three engine pins and the exact lock provenance guard.
    rep=snapshot['relation_report'];profile=rep['editor_profile'];pins=snapshot['engine_pins']
    if profile==MULTI_EDIT or 'multi_entry_graph_editor' in pins:return multi_history.verify_profile(snapshot)
    keys=('locked_direct_project','locked_ordinary_import','locked_library_loader')
    if 'library_lock_provenance'in rep or any(k in pins for k in keys):
        import hashlib,standard_locked_project,standard_locked_import,library_lock
        modules=(standard_locked_project,standard_locked_import,library_lock)
        need(profile==LARGE and 'library_lock_provenance'in rep and all(pins.get(k)==hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()for k,m in zip(keys,modules))and snapshot['gate']['pins']==pins,'E_PIN','exact locked standard authority engine/provenance differs')
        ukeys=('standard_upgrade_project','standard_lock_upgrade','upgrade_native_helper','upgrade_native_kit')
        if any(k in pins for k in ukeys)or 'lock_revisions'in rep or 'lock_revision_origin_sha256'in rep:
            import standard_upgrade_project,standard_lock_upgrade
            root=Path(__file__).resolve().parent.parent
            files=(Path(standard_upgrade_project.__file__),Path(standard_lock_upgrade.__file__),root/'bind-native-v37-flow-fix-next/shared_native_compile.py',root/'bind-native-v37-flow-fix-next/kit/manifest.json')
            need('lock_revisions'in rep and 'lock_revision_origin_sha256'in rep and all(pins.get(k)==hashlib.sha256(v.read_bytes()).hexdigest()for k,v in zip(ukeys,files)),'E_PIN','exact original lock revision authority engine/lineage differs')
            return LOCK_REVISION
        return LOCKED
    if profile in (STATEMENT,DEFINITION,MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE) or 'stable_statement_editor'in pins:
        import hashlib,standard_statement_project
        need(profile in (STATEMENT,DEFINITION,MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE) and pins.get('stable_statement_editor')==hashlib.sha256(Path(standard_statement_project.__file__).read_bytes()).hexdigest() and snapshot['gate']['pins']==pins,'E_PIN','exact original stable statement editor authority differs')
    if profile in (DEFINITION,MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE) or 'definition_lifecycle_editor'in pins:
        import hashlib,standard_definition_project
        need(profile in (DEFINITION,MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE) and pins.get('definition_lifecycle_editor')==hashlib.sha256(Path(standard_definition_project.__file__).read_bytes()).hexdigest() and snapshot['gate']['pins']==pins,'E_PIN','exact original definition lifecycle authority differs')
    if profile in (MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE) or 'existing_definition_migration_editor'in pins:
        import hashlib,standard_existing_definition_project
        need(profile in (MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE) and pins.get('existing_definition_migration_editor')==hashlib.sha256(Path(standard_existing_definition_project.__file__).read_bytes()).hexdigest() and snapshot['gate']['pins']==pins,'E_PIN','exact original existing-definition migration authority differs')
    if profile==CLIPBOARD or 'graph_clipboard_editor'in pins:
        import hashlib,standard_clipboard_project
        need(profile==CLIPBOARD and pins.get('graph_clipboard_editor')==hashlib.sha256(Path(standard_clipboard_project.__file__).read_bytes()).hexdigest() and snapshot['gate']['pins']==pins,'E_PIN','exact original graph clipboard authority differs')
    if profile in (CONTROL,PROJECT,SIGNATURE,MOVE) or 'graph_control_clipboard_editor'in pins:
        import hashlib,standard_control_clipboard_project
        need(profile in (CONTROL,PROJECT,SIGNATURE,MOVE) and pins.get('graph_control_clipboard_editor')==hashlib.sha256(Path(standard_control_clipboard_project.__file__).read_bytes()).hexdigest() and snapshot['gate']['pins']==pins,'E_PIN','exact original graph control clipboard authority differs')
    if profile in (SIGNATURE,MOVE) or 'static_signature_lifecycle'in pins:
        import hashlib,standard_signature_lifecycle
        need(profile in (SIGNATURE,MOVE) and pins.get('static_signature_lifecycle')==hashlib.sha256(Path(standard_signature_lifecycle.__file__).read_bytes()).hexdigest() and snapshot['gate']['pins']==pins,'E_PIN','exact original static signature lifecycle authority differs')
    if profile==MOVE or 'graph_relocation_editor'in pins:
        import hashlib,standard_graph_move
        need(profile==MOVE and pins.get('graph_relocation_editor')==hashlib.sha256(Path(standard_graph_move.__file__).read_bytes()).hexdigest() and snapshot['gate']['pins']==pins,'E_PIN','exact original graph relocation authority differs')
    if profile==PROJECT or 'project_clipboard_editor'in pins:
        import hashlib,standard_project_clipboard
        need(profile==PROJECT and pins.get('project_clipboard_editor')==hashlib.sha256(Path(standard_project_clipboard.__file__).read_bytes()).hexdigest() and snapshot['gate']['pins']==pins,'E_PIN','exact original project clipboard authority differs')
    if profile==MULTI_EXPORTED or 'multi_entry_exported_project' in pins:
        import hashlib,standard_multi_entry_exported,standard_multi_entry
        need(profile==MULTI_EXPORTED and pins.get('multi_entry_exported_project')==hashlib.sha256(Path(standard_multi_entry_exported.__file__).read_bytes()).hexdigest() and pins.get('multi_entry_project')==hashlib.sha256(Path(standard_multi_entry.__file__).read_bytes()).hexdigest() and snapshot['gate']['pins']==pins,'E_PIN','exact original multi-entry exported authority differs')
    elif profile==MULTI or 'multi_entry_project' in pins:
        import hashlib,standard_multi_entry
        need(profile==MULTI and pins.get('multi_entry_project')==hashlib.sha256(Path(standard_multi_entry.__file__).read_bytes()).hexdigest() and snapshot['gate']['pins']==pins,'E_PIN','exact original multi-entry authority differs')
    return profile
def observe(source,snapshot,expected_profile=None):
    rep=snapshot['relation_report'];g=snapshot['gate'];profile=profile_of(snapshot);need(expected_profile is None or expected_profile==profile,'E_PIN','actual verified workspace profile differs from accepted snapshot authority');dp=profile_for(profile);up=None if profile==special.ATOMIC else dp.up
    need(is_standard(profile) and source.get('port_encoding')==dp.ENC and source==snapshot['source'] and g['status']=='tested'and g['program_sha']==sha(source),'E_PIN','exact accepted direct-static standard authority required')
    # Actual compatibility inverse and source registry verifier; the wire is
    # only used to prove semantic paths, never as a returned source object.
    if profile==special.ATOMIC:
        wire,ports,labels=dp.wire_from_direct(source);orig,old_defs=dp.views(wire);registry=dp.verify_registry(wire,rep['identity_registry']);defs=dp.defs_raw(source)
        need(sha(dp.lower(wire))==g['transport_source_sha256'],'E_PIN','exact canonical atomic transport differs')
    else:
        old,labels=dp.compat(snapshot);wire,orig,old_defs,registry,ports=up.state(old);defs=dp.canonical_defs(snapshot)
        need(g['compat_source_sha256']==sha(wire),'E_PIN','exact canonical compatibility transport differs')
    need(set(defs)==set(orig)==set(old_defs),'E_PIN','exact direct canonical definition directory differs')
    need(g['checked']['source_sha256']==g['transport_source_sha256'] and g['checked']['revision']==snapshot['revision'] and g['spec_sha']==snapshot['approved_spec_sha'],'E_PIN','stored original approved Gate differs')
    inv={(v['definition_id'],tuple(v['path'])):i for i,v in registry['live'].items()};cards={};rows=[];facts={};dynamic=0
    lock_cards={};lock_metadata=None;effect_sites={};virtual_metadata=None
    co=special.callable_projection(source,snapshot,dp,orig,defs,registry,profile)
    if profile in (LOCKED,LOCK_REVISION):
        # Only the original accepted snapshot contains this provenance. The
        # existing lock validator checks both ordinary and direct canonical
        # package bytes using the same source. It never opens external files.
        import standard_locked_import as locked
        proof=rep.get('library_lock_provenance');locked.validate(source,proof,dp,initial=snapshot['revision']==1)
        app=proof['app'];appkey=(app['id'],app['version']);pinned={(x['id'],x['version']):x for x in proof['locked_dependencies']}
        lock_metadata={'stored_lock_provenance_sha256':sha(proof),'ordinary_lock_sha256':sha(proof['ordinary_lock']),'app_coordinate':app['id']+'@'+app['version'],'locked_dependency_count':len(pinned),'grant_source':proof['grant_source'],'scope':'exact_accepted_fixed_dependency_provenance_not_external_library_read_or_upgrade_or_permission'}
        for f,o in orig.items():
            key=(o['package'],o['version']);p=pinned.get(key)
            if p:
                lock_cards[f]={'kind':'locked_dependency','package':p['id'],'version':p['version'],'ordinary_package_sha256':p['sha256'],'canonical_direct_package_sha256':p['canonical_direct_sha256'],'write_scope':'fixed_dependency_no_edit_or_upgrade'}
            else:
                need(key==appkey,'E_PIN','canonical locked project package ownership differs')
                lock_cards[f]={'kind':'owned_app','package':app['id'],'version':app['version'],'write_scope':'existing_original_authority_and_gate_required'}
    if profile in (VIRTUAL,special.ATOMIC):
        scope=g.get('virtual_execution_scope_sha256')
        if scope is not None:
            need(g.get('state_publish_scope')=='source_revision_only; no live virtual state publication','E_PIN','stored virtual publication scope differs')
            cases=[]
            for c in g['cases']:
                v=c['virtual_observation'];need(v['status']=='observed_match' and v['source_ir_actual_agreement']is True,'E_PIN','stored virtual observation differs')
                cases.append({'case_id':c['id'],'approved_target_sha256':v['approved_target_sha256'],'virtual_environment_sha256':v['virtual_environment_sha256'],'stored_observation_sha256':sha(v)})
            virtual_metadata={'approved_virtual_execution_scope_sha256':scope,'state_publish_scope':g['state_publish_scope'],'stored_cases':cases,'scope':'stored_accepted_virtual_gate_identity_not_rerun_or_runtime_order_inferred'}
        else:virtual_metadata={'approved_virtual_execution_scope_sha256':None,'scope':'pure_accepted_source_no_virtual_execution_scope'}
        for nid,v in registry['live'].items():
            if v['kind']!='stmt':continue
            f=v['definition_id'];path=v['path'];n=at(defs[f],path);op=n.get('op')
            if op not in (('emit','wait','atomic','spawn','join')if profile==special.ATOMIC else ('emit','wait')):continue
            need(scope is not None,'E_PIN','virtual activation site without accepted virtual execution scope')
            loc=orig[f]['path']+path
            effect_sites[tuple(loc)]={'node_id':nid,'definition_id':f,'locator':loc,'node_fingerprint':sha(n),'operation':op,'scope':'explicit_canonical_effect_statement_not_event_matching_or_runtime_causality'}
    for f,n in sorted(defs.items()):
        o=orig[f];need(at(source,o['path'])==n,'E_PIN','canonical definition origin differs');c=view._object(f,o,n)
        c['ports']=[{'id':i,'type':n['ports'][i]['type']}for i in sorted(n['ports'])]
        c['stable_ports']=[{'port_identity':i,**n['ports'][i],'display_index':j}for j,i in enumerate(n['port_display_order'])]
        c['stable_port_scope']='canonical_direct_PortID_display_not_evaluation_order'
        if lock_metadata:c['package_lock']=lock_cards[f]
        if virtual_metadata:
            c['explicit_virtual_effect_sites']=[e for e in effect_sites.values()if e['definition_id']==f]
            c['virtual_effect_scope']='source_sites_only_no_event_matching_no_inferred_causal_edges'
        cards[f]=c
    for nid,v in registry['live'].items():
        if v['kind'] not in ('expr','stmt'):continue
        owner=v['definition_id'];p=tuple(v['path']);n=at(defs[owner],p);op=n['op']
        if not (v['kind']=='expr' and op in ('call','closure','invoke') or profile==special.ATOMIC and v['kind']=='stmt' and op=='spawn'):continue
        key='captures'if op=='closure'else'args'
        dst=None if op=='invoke'else n['target'];edges=n[key];route=orig[owner]['path']+list(p)
        row={'owner':owner,'relation':op,'target':dst,'target_status':'dynamic_unknown'if dst is None else'present_source','locator':route,'node_fingerprint':sha(n),'reference_node_id':nid}
        fact={'relation':op,'target_definition_id':dst,'target_status':row['target_status'],'order_scope':'explicit_source_evaluation_order_not_runtime_execution'}
        if dst is None:
            dynamic+=1
            if not special.invoke_metadata(co,owner,p,n,nid,inv,row,fact):
                order=[e['port']for e in edges];row['port_order']=order;row['invoke_scope']='abstract_named_callable_interface_no_guessed_DefID';fact['ordered_argument_names']=order
        else:
            need(dst in defs,'E_PIN','direct canonical target absent');order=[e['port_id']for e in edges]
            need(len(order)==len(set(order))and set(order)<=set(defs[dst]['ports'])and(op not in ('call','spawn')or set(order)==set(defs[dst]['ports'])),'E_PIN','actual canonical ordered target PortIDs differ')
            e=[]
            for j,arg in enumerate(edges):
                i=inv.get((owner,p+(key,j,'value')));pid=arg['port_id'];need(i is not None,'E_PIN','actual argument NodeID absent')
                e.append({'name':defs[dst]['ports'][pid]['name'],'port_identity':pid,'argument_node_id':i,'evaluation_index':j})
            row['port_order']=order;row['port_encoding']='direct-static-v1';k='stable_call'if op=='call'else 'stable_spawn'if op=='spawn'else'stable_capture'
            row[k]={'call_node_id':nid,'evaluation_edges':e,'evaluation_scope':'actual_ordered_canonical_source_edges_not_runtime_trace'}
            fact[k]=row[k];fact['ordered_port_ids']=order
        if lock_metadata:
            row['owner_package_lock']=fact['owner_package_lock']=lock_cards[owner]
            if dst is not None:row['target_package_lock']=fact['target_package_lock']=lock_cards[dst]
        rows.append(row);facts[tuple(route)]=fact
    rows.sort(key=canon)
    cov={'status':'complete_explicit_accepted_standard_direct_static_source_scan_only','unresolved_dynamic_invokes':dynamic,'unresolved_static_targets':0,'can_rule_out_indirect_callers':False,'stable_call_edge_scope':'canonical_direct_PortID_and_NodeID','dynamic_invoke_scope':'abstract_named_callable_interface_target_unknown'}
    evidence={'profile':profile,'canonical_source_sha256':sha(source),'stored_gate_sha256':sha(g),'approved_spec_sha256':snapshot['approved_spec_sha'],'checked_ir_sha256':g['checked']['checked_ir_sha256'],'canonical_port_declarations_sha256':sha({f:n['ports']for f,n in sorted(defs.items())}),'identity_registry_sha256':sha(registry),'scope':'exact_accepted_snapshot_Gate_read_not_reexecuted'}
    if profile==MULTI_EDIT:evidence['multi_root_gate']=multi_history.project(snapshot,defs)
    if lock_metadata:evidence['library_lock']=lock_metadata
    if virtual_metadata:
        evidence['virtual_activation']=virtual_metadata
        cov['virtual_effect_scope']='explicit_atomic_and_scheduler_source_sites_not_causal_order'if profile==special.ATOMIC else'emit_wait_statements_are_not_call_or_causal_edges'
        cov['explicit_virtual_effect_site_count']=len(effect_sites)
    # No parallel live port registry in canonical source. This derived
    # digest binds original direct declarations, not ABI label aliases.
    info={'standard_scope':True,'profile':profile,'registry':registry,'origins':orig,'defs':defs,'cards':cards,'rows':rows,'coverage':cov,'facts':facts,'evidence':evidence,'ports_sha256':evidence['canonical_port_declarations_sha256'],'retired_fields':source['retired_fields'],'effect_sites':effect_sites}
    si=special.finish_callable(co,evidence);ai=special.atomic_projection(source,snapshot,orig,defs,registry,profile,evidence)
    if si:info.update(si);cov['dynamic_invoke_scope']='declared_abstract_callable_interface_not_concrete_dispatch'
    sig=special.signature_impact_projection(co,rows,defs,registry,evidence,profile,source=source)
    if sig:info.update(sig)
    ph=special.port_history_projection(source,dp,orig,defs,registry,inv,profile,evidence,snapshot['revision'])
    if ph:info.update(ph)
    if profile==LOCK_REVISION:info.update(lockmeta.project(source,snapshot,dp,orig,defs,registry,inv,rows,evidence))
    if profile in (STATEMENT,DEFINITION,MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE,MULTI_EDIT):info.update(statementmeta.projection(snapshot,defs,registry,profile=profile))
    if profile in (DEFINITION,MIGRATION,CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE,MULTI_EDIT):info.update(defmeta.project(source,snapshot,orig,defs,registry,inv,rows,cards,evidence,profile=profile))
    if profile in (CLIPBOARD,CONTROL,PROJECT,SIGNATURE,MOVE):info.update(copymeta.project(snapshot,registry,evidence,profile=profile))
    if profile in (SIGNATURE,MOVE) or profile==MULTI_EDIT and not source['role_scope']:info.update(signaturemeta.project(snapshot,registry,defs,info,evidence,profile=profile))
    if profile in (MOVE,MULTI_EDIT):info.update(movemeta.project(snapshot,registry,defs,info,evidence,profile=profile))
    if profile==PROJECT:info.update(crossmeta.project(snapshot,registry,evidence,info['copy_target_records']))
    if profile==LARGE:
        # Same declaration envelope as the existing whole-owner re-proposal
        # algorithm: exact all non-body canonical facts, no new authority.
        t=deepcopy(source)
        for n in dp.defs_raw(t).values():n.pop('body',None)
        info['owner_impact_projection']={'profile':LARGE,'accepted_parent_snapshot_sha256':snapshot['parent'],'declared_project_envelope_sha256':sha(t),'approved_spec_sha256':snapshot['approved_spec_sha'],'original_engine_pins_sha256':sha(snapshot['engine_pins']),'definition_fingerprints':{f:sha(n)for f,n in sorted(defs.items())},'scope':'derived_exact_accepted_source_declarations_and_whole_definitions_not_planner_or_gate'}

    if ai:info.update(ai);cov['guard_scope']='source_declared_commit_guard_relations_separate_from_static_path_BFS'
    if source['role_scope']:
        # Reuse actual existing role Lower and unique role/field observation.
        # Scoped compatibility paths/hashes must be remapped to canonical
        # source, never expose derived generated helpers as authorities.
        import role_index_adapter as ra
        role_src,_=up.role_view(wire,orig,old_defs);ri=ra.observe(role_src,'composed-role-bundle-v1');r_orig=ri['origins']
        def remap(f,path):
            path=list(path);prefix=r_orig[f]['path'];need(path[:len(prefix)]==prefix,'E_PIN','role scope origin differs')
            p=path[len(prefix):]
            if p and p[0]=='params':
                need(len(p)>=2,'E_PIN','exact role parameter name absent');pid=(dp.old_direct.slots if profile in special.CALLABLE_PROFILES else dp.slots)(ports,f).get(p[1]);need(pid is not None,'E_PIN','original canonical role PortID absent');p=['ports',pid,'type']+p[2:]
            return orig[f]['path']+p,p
        def site(x):
            y=deepcopy(x);f=x.get('definition_id')
            if f is None:return y
            path,p=remap(f,x['source_path']);y['source_path']=path
            if 'path'in x:y['path']=p
            if 'source_fingerprint'in x:y['source_fingerprint']=sha(at(source,path))
            if 'old_node_sha'in x:y['old_node_sha']=sha(at(source,path))
            if 'constructor_path'in x:
                cp,rel=remap(f,x['constructor_path']);y['constructor_path']=cp;y['constructor_sha256']=sha(at(source,cp))
            nid=inv.get((f,tuple(p)))
            if nid:y['node_id']=nid
            return y
        info.update(role_scope=True,role_cards=ri['role_cards'],field_cards=ri['field_cards'],field_owner=ri['field_owner'],role_sites={k:[site(x)for x in v]for k,v in ri['role_sites'].items()},field_sites={k:[site(x)for x in v]for k,v in ri['field_sites'].items()},role_evidence={'scope':'actual_scoped_role_Lower_original_canonical_sites_remapped_not_generated_source','canonical_source_sha256':evidence['canonical_source_sha256'],'stored_gate_sha256':evidence['stored_gate_sha256'],'original_role_declaration_sha256':sha(source['types']),'role_identity_rule':'canonical RoleID/FieldID only'})
    return info
def adjacency(info):
    inc=defaultdict(list);out=defaultdict(list)
    for e in info['rows']:
        out[e['owner']].append(e)
        if e['target_status']=='present_source':inc[e['target']].append(e)
    return inc,out
def render_rows(select,relation,card,incoming,outgoing,paths=None,graph_rows=None):
    rows=[]
    if relation in ('self','context'):
        rows.append({'kind':'definition','card':card,'read_authority':{'request':{'relation':'standard-definition','definition_id':select},'requires_exact_program_pin':True}})
    if relation!='self':
        refs=incoming if relation=='incoming'else outgoing if relation=='outgoing'else incoming+outgoing
        by={canon(e):e for e in refs}
        for e in sorted(by.values(),key=lambda e:(0 if e['target']==select else 1,e['owner'],canon(e['locator']))):
            rows.append({'kind':'explicit_reference','reference':e,'read_authority':{'request':{'relation':'node','node_id':e['reference_node_id']},'requires_exact_program_pin':True}})
    if relation=='context':
        reverse,forward=paths
        keys=('owner','target','locator','node_fingerprint','relation')
        by={canon({k:e[k]for k in keys}):e for e in graph_rows};need(len(by)==len(graph_rows),'E_PIN','canonical exact graph reference locator ambiguity')
        for values,kind in ((forward,'potential_forward_dependency'),(reverse,'potential_reverse_impact')):
            for f,p in sorted(values.items(),key=lambda a:(a[1]['distance'],a[0])):
                if f==select:continue
                witness=[]
                for z in p['edges']:
                    e=by.get(canon(z));need(e is not None,'E_PIN','actual Bind witnessed canonical source edge absent')
                    witness.append({**z,'reference_node_id':e['reference_node_id'],**({'ordered_port_ids':e['port_order']}if e.get('port_encoding')=='direct-static-v1'else{})})
                rows.append({'kind':kind,'definition_id':f,'distance':p['distance'],'witness':witness,'omitted_edges':p['omitted_edges'],'scope':'explicit_source_path_not_execution'})
    return rows
def request(req,extra_relations=()):
    need(isinstance(req,dict)and set(req)<={'relation','select','offset','limit','max_bytes','expected_context_sha256','expected_index_context_sha256','expected_source_sha256','code_bytes'}and req.get('relation')in ('self','incoming','outgoing','context',*special.RELATIONS,*extra_relations)and isinstance(req.get('select'),str),'E_QUERY','exact canonical standard source relation and DefID')
    need(req.get('code_bytes',0)==0,'E_SCOPE','canonical standard dependency pages omit code; use stable node or standard-definition');cap=req.get('max_bytes',8192);limit=req.get('limit',40);off=req.get('offset',0)
    need(type(cap)is int and 4096<=cap<=65536 and type(limit)is int and 1<=limit<=200 and type(off)is int and off>=0,'E_QUERY','bounded canonical reference page');return cap,limit,off
def page(output,rows,cap,limit,off):
    q=output['query'];need(off<=len(rows),'E_QUERY','offset beyond canonical reference page')
    q.update(total=len(rows),offset=off,next_offset=None,rows=[],oversized_rows=0)
    for i,row in enumerate(rows[off:off+limit],off):
        q['rows'].append(row);q['next_offset']=i+1 if i+1<len(rows)else None
        if len(canon(output))+1<=cap:continue
        q['rows'].pop()
        if q['rows']:q['next_offset']=i;break
        q['rows'].append({'kind':'oversized_row_digest','row_sha256':sha(row),'row_bytes':len(canon(row)),'original_kind':row['kind'],'offset':i});q['oversized_rows']+=1
        need(len(canon(output))+1<=cap,'E_BUDGET','exact canonical source reference page exceeds requested cap');break
    need(len(canon(output))+1<=cap,'E_BUDGET','canonical reference metadata exceeds requested cap');return output
def display_impact(receipt,profile):
    # The exact full native proof remains in page identity; only these
    # new metadata-rich scopes need a bounded public receipt projection.
    # Prior V49 profiles retain their existing full receipt bytes.
    if profile not in (VIRTUAL,LOCKED,LOCK_REVISION,*special.CALLABLE_PROFILES,special.ATOMIC):return receipt
    return {**{k:receipt[k]for k in ('engine','component_source_sha256','actual_steps','actual_native_regions','local_certificate_verified')},'receipt_sha256':sha(receipt)}
def authority_query(snapshot,req,expected_profile=None):
    from flat_profile import pin as actual_pin
    need(expected_profile!=MULTI_EDIT and snapshot['relation_report'].get('editor_profile')!=MULTI_EDIT,'E_SCOPE','V75 local context requires explicit authenticated index; use project inspect --index-cache; original Gate/history queries remain separate')
    cap,limit,off=request(req);rel=req['relation'];select=req['select'];need('expected_index_context_sha256'not in req,'E_QUERY','use correct authority context pin')
    info=observe(snapshot['source'],snapshot,expected_profile);program=actual_pin(snapshot);need(req.get('expected_source_sha256',program['source_sha256'])==program['source_sha256'],'E_STALE','exact canonical authority source differs')
    if rel in special.RELATIONS:
        card,rows=special.select(info,rel,select);ctx=sha([program,rel,select,card,rows,info['evidence']]);need((off==0 or req.get('expected_context_sha256')==ctx)and req.get('expected_context_sha256',ctx)==ctx,'E_STALE','exact special source metadata page differs')
        return page({'ok':True,'program':program,'standard':'bind-0.1','query':{'relation':rel,'selection':select,'context_sha256':ctx,'scope':'original_accepted_source_or_stored_proof_metadata_not_runtime_dispatch_or_causal_order','card':card,'evidence':info['evidence']}},rows,cap,limit,off)
    need(select in info['origins'],'E_REFERENCE','exact canonical DefID absent');inc,out=adjacency(info);receipt=None;paths=None
    if rel=='context':
        a,b,receipt=graph.run_paths(info['rows'],{select},info['origins'],program,info['coverage']);paths=(a,b)
    rows=render_rows(select,rel,info['cards'][select],inc[select],out[select],paths,info['rows'])
    ctx=sha([program,rel,select,rows,info['coverage'],receipt]);need((off==0 or req.get('expected_context_sha256')==ctx)and req.get('expected_context_sha256',ctx)==ctx,'E_STALE','exact canonical authority context differs')
    q={'relation':rel,'selection':select,'context_sha256':ctx,'coverage':info['coverage'],'scope':'single_accepted_direct_standard_source_explicit_references_only','evidence':info['evidence']}
    if receipt:q['impact_computation']=display_impact(receipt,info['profile'])
    return page({'ok':True,'program':program,'standard':'bind-0.1','query':q},rows,cap,limit,off)
