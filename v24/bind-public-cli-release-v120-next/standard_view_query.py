"""Bounded standard workbench presentation from one actual accepted snapshot.
No additional executable source, registry, evaluator or persisted index.
Current query uses exact source scan; this is not an authenticated sparse index.
"""
from flat_profile import pin,sha,canon,need
from unified_project_profile import views,query as authoritative_query

def query(s,req):
    # The original authority validates identity registries and transport first.
    src=s['source']
    implementation=s['relation_report']['editor_profile']
    # LockedDirectProfile deliberately retains its exact base relation_report
    # editor_profile for unchanged base verification. The verified locked
    # snapshot adds original lock provenance + exact locked engine pin.
    if 'library_lock_provenance'in s['relation_report']:
        import standard_locked_project as locked_profile
        from pathlib import Path
        from flat_profile import file_sha
        need(implementation=='standard-0.1-workbench-direct-large' and s['engine_pins'].get('locked_direct_project')==file_sha(Path(locked_profile.__file__).resolve()),
             'E_PIN','exact locked authority metadata/component differs')
        implementation='standard-0.1-workbench-direct-large-locked'
    locked_clone=False;locked_move=False
    if implementation=='standard-0.1-workbench-direct-callable':
        from standard_direct_callable import query as direct_query,wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
    elif implementation=='standard-0.1-workbench-direct-large-locked':
        from standard_locked_project import query as direct_query,wire_from_direct
        from standard_direct_large import defs_raw
        from standard_large_project import views as matching_views
        if 'locked_definition_clone_editor'in s['engine_pins']:
            import standard_locked_definition_clone_project as clone
            import standard_definition_project as definition
            from pathlib import Path
            from flat_profile import file_sha
            need(s['engine_pins'].get('locked_definition_clone_editor')=='17baf2471b94b8d99580b567d6e35ea14773ad22374bc24b7fb21e0f3d98da16'==file_sha(Path(clone.__file__).resolve()) and s['engine_pins'].get('definition_clone_editor')==clone.CLONE_SHA and not src['role_scope'] and not src['types'],'E_PIN','exact existing V117 locked ordinary clone authority')
            direct_query=clone.query
            if 'locked_definition_move_editor'in s['engine_pins']:
                import standard_locked_definition_move_project as relocation
                need(s['engine_pins'].get('locked_definition_move_editor')=='96d61e15ab4ffe75acc8453c3ebfe7280895e20d4ac6f90906980e187677cd29'==file_sha(Path(relocation.__file__).resolve()) and relocation.PREVIOUS_SHA=='17baf2471b94b8d99580b567d6e35ea14773ad22374bc24b7fb21e0f3d98da16','E_PIN','exact V118 locked clone and module-relocation component')
                direct_query=relocation.query
                locked_move=True
            locked_clone=True

    elif implementation=='standard-0.1-workbench-direct-virtual':
        from standard_direct_virtual import query as direct_query,wire_from_direct,defs_raw
        from standard_virtual_project import views as matching_views
    elif implementation=='standard-0.1-workbench-direct-graph-move':
        import standard_graph_move as move
        from standard_direct_large import wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
        from pathlib import Path
        from flat_profile import file_sha
        need(s['engine_pins'].get('graph_relocation_editor')==file_sha(Path(move.__file__).resolve()),'E_PIN','exact accepted graph relocation editor differs')
        import standard_definition_project as definition
        import standard_existing_definition_project as existing_definition
        need(s['engine_pins'].get('definition_lifecycle_editor')==file_sha(Path(definition.__file__).resolve()) and s['engine_pins'].get('existing_definition_migration_editor')==file_sha(Path(existing_definition.__file__).resolve()),'E_PIN','exact inherited definition lifecycle and retirement editor differ')
        direct_query=move.query
    elif implementation=='standard-0.1-workbench-direct-signature-lifecycle':
        import standard_signature_lifecycle as signature
        from standard_direct_large import wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
        from pathlib import Path
        from flat_profile import file_sha
        need(s['engine_pins'].get('static_signature_lifecycle')==file_sha(Path(signature.__file__).resolve()),'E_PIN','exact static signature lifecycle editor differs')
        direct_query=signature.query
    elif implementation=='standard-0.1-workbench-direct-project-clipboard':
        import standard_project_clipboard as clipboard
        from standard_direct_large import wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
        from pathlib import Path
        from flat_profile import file_sha
        need(s['engine_pins'].get('project_clipboard_editor')==file_sha(Path(clipboard.__file__).resolve()),'E_PIN','exact accepted cross-project clipboard editor differs')
        direct_query=clipboard.query
    elif implementation=='standard-0.1-workbench-direct-control-clipboard':
        import standard_control_clipboard_project as clipboard
        from standard_direct_large import wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
        from pathlib import Path
        from flat_profile import file_sha
        need(s['engine_pins'].get('graph_control_clipboard_editor')==file_sha(Path(clipboard.__file__).resolve()),'E_PIN','exact accepted control clipboard editor differs')
        direct_query=clipboard.query
    elif implementation=='standard-0.1-workbench-direct-clipboard':
        import standard_clipboard_project as clipboard
        from standard_direct_large import wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
        from pathlib import Path
        from flat_profile import file_sha
        need(s['engine_pins'].get('graph_clipboard_editor')==file_sha(Path(clipboard.__file__).resolve()),'E_PIN','exact accepted graph clipboard editor differs')
        direct_query=clipboard.query
    elif implementation=='standard-0.1-workbench-direct-definition-migration':
        import standard_definition_clone_project as clone
        import standard_definition_project as definition
        from standard_direct_large import wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
        from pathlib import Path
        from flat_profile import file_sha
        need(s['engine_pins'].get('definition_clone_editor')=='ba4530668518443552b5c6a1bd6bdf0a4100e43774dd45be8456d350b8aaf878'==file_sha(Path(clone.__file__).resolve()) and not src['role_scope'],'E_PIN','exact current V116 definition clone authority required')
        direct_query=clone.query
    elif implementation=='standard-0.1-workbench-direct-definition':
        import standard_definition_project as definition
        from standard_direct_large import wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
        from pathlib import Path
        from flat_profile import file_sha
        need(s['engine_pins'].get('definition_lifecycle_editor')==file_sha(Path(definition.__file__).resolve()),'E_PIN','exact accepted definition editor component differs')
        direct_query=definition.query
    elif implementation=='standard-0.1-workbench-direct-statement':
        from standard_statement_project import query as direct_query
        from standard_direct_large import wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
        from pathlib import Path
        from flat_profile import file_sha
        import standard_statement_project as statement
        need(s['engine_pins'].get('stable_statement_editor')==file_sha(Path(statement.__file__).resolve()),'E_PIN','exact accepted statement editor component differs')
    elif implementation=='standard-0.1-workbench-direct-multi-entry-edit':
        import standard_multi_edit as multi
        from standard_direct_large import wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
        from pathlib import Path
        from flat_profile import file_sha
        need(s['engine_pins'].get('multi_entry_graph_editor')==file_sha(Path(multi.__file__).resolve()) and src['role_scope']==[] and src['types']=={},'E_SCOPE','exact ordinary role-free multi-entry read-only source view required')
        direct_query=multi.query
    elif implementation=='standard-0.1-workbench-direct-multi-entry-exported':
        import standard_multi_entry_exported as multi
        from standard_direct_large import wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
        from pathlib import Path
        from flat_profile import file_sha
        need(s['engine_pins'].get('multi_entry_exported_project')==file_sha(Path(multi.__file__).resolve()),'E_PIN','exact accepted multi-entry exported component differs')
        direct_query=multi.query
    elif implementation=='standard-0.1-workbench-direct-multi-entry':
        import standard_multi_entry as multi
        from standard_direct_large import wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
        from pathlib import Path
        from flat_profile import file_sha
        need(s['engine_pins'].get('multi_entry_project')==file_sha(Path(multi.__file__).resolve()),'E_PIN','exact accepted multi-entry component differs')
        direct_query=multi.query
    elif implementation=='standard-0.1-workbench-direct-large':
        from standard_direct_large import query as direct_query,wire_from_direct,defs_raw
        from standard_large_project import views as matching_views
    elif implementation=='standard-0.1-workbench-direct':
        from direct_port_project import query as direct_query,wire_from_direct,defs_raw
        matching_views=views
    else:need(implementation=='standard-0.1-workbench','E_SCOPE','exact known standard workbench authority required')
    if implementation!='standard-0.1-workbench':
        wire,_,_=wire_from_direct(src);orig,_=matching_views(wire);defs=defs_raw(src);adapter=direct_query
    else:orig,defs=views(src);adapter=authoritative_query
    meta=adapter(s,{'relation':'standard-project','max_bytes':65536});rel=req.get('relation')
    locked=set()
    if implementation=='standard-0.1-workbench-direct-large-locked':
        proof=s['relation_report']['library_lock_provenance']
        locked={(p['id'],p['version'])for p in proof['locked_dependencies']}
    def is_locked(f):return (orig[f]['package'],orig[f]['version'])in locked
    cap=req.get('max_bytes',16384);need(type(cap)is int and 1024<=cap<=65536,'E_QUERY','exact view byte cap')
    out={'ok':True,'program':pin(s),'relation':rel,'scope':'actual canonical source metadata; full accepted source validation, no sparse read claim'}
    if rel=='standard-workbench-session':
        need(implementation=='standard-0.1-workbench-direct-multi-entry-edit' and set(req)<={'relation','max_bytes'},'E_SCOPE','one exact ordinary current multi-entry authority read')
        g=s['gate'];need(g['status']=='tested'and g['program_sha']==sha(src)and g['transport_source_sha256']==meta['transport_source_sha256'],'E_PIN','exact original accepted Gate and source')
        m=g['multi_entry'];roots={f:e['checked_ir_sha256']for f,e in m['entries'].items()};need(m['primary'] in roots and m['entries'][m['primary']]['checked_ir_sha256']==g['checked']['checked_ir_sha256'],'E_PIN','original root Gate directory')
        ev={'ok':True,'program':pin(s),'approved_policy_sha256':g['spec_sha'],'checked_ir_sha256':g['checked']['checked_ir_sha256'],'transport_source_sha256':g['transport_source_sha256'],'cases':[{'id':c['id'],'entry':c['entry'],'steps':c['actual'].get('steps'),'same_value':c['actual_sha256']==c['expected_sha256']}for c in g['cases']],'evidence_kind':'stored_actual_independent_case_executions_not_branch_trace_or_all_input_proof'}
        out.update(project=meta,gate_evidence=ev,entry=m['primary'],roots=roots,stored_gate_sha256=sha(g),engine_pins_sha256=sha(s['engine_pins']))
    elif rel=='standard-ordinary-workbench-session':
        need(implementation=='standard-0.1-workbench-direct-graph-move' and not src['types'] and not src['role_scope'] and set(req)<={'relation','max_bytes'},'E_SCOPE','exact current role-free ordinary GraphMove authority only')
        g=s['gate'];need(g['status']=='tested'and g['program_sha']==sha(src)and g['transport_source_sha256']==meta['transport_source_sha256'],'E_PIN','exact original accepted Gate and source')
        entry=src['entry']['package']+'@'+src['entry']['version']+'::'+src['entry']['def']
        ev={'ok':True,'program':pin(s),'approved_policy_sha256':g['spec_sha'],'checked_ir_sha256':g['checked']['checked_ir_sha256'],'transport_source_sha256':g['transport_source_sha256'],'cases':[{'id':c['id'],'entry':c['entry'],'steps':c['actual'].get('steps'),'same_value':c['actual_sha256']==c['expected_sha256']}for c in g['cases']],'evidence_kind':'stored_actual_independent_case_executions_not_branch_trace_or_all_input_proof'}
        out.update(project=meta,gate_evidence=ev,entry=entry,stored_gate_sha256=sha(g),engine_pins_sha256=sha(s['engine_pins']),canonical_port_declarations_sha256=sha({f:n['ports']for f,n in sorted(defs.items())}))
    elif rel=='standard-workbench-navigation':
        filtered='locked_exports' in req or 'search' in req
        need(set(req)<={'relation','max_bytes','offset','limit','locked_exports','search'}and type(req.get('offset',0))is int and type(req.get('limit',48))is int,'E_QUERY','exact navigation page')
        if filtered:
            needle=req.get('search','')
            need(implementation=='standard-0.1-workbench-direct-large-locked' and not locked_clone and req.get('locked_exports') is True and type(needle)is str and len(needle)<=96 and not src['types'] and not src['role_scope'],'E_SCOPE','exact ordinary locked exported library directory only')
        rows=[{'kind':'definition','id':f,'package':orig[f]['package'],'version':orig[f]['version'],'module':orig[f]['module'],'role_scoped':f in src['role_scope'],'locked_dependency':is_locked(f)}for f in sorted(defs)]
        if filtered:
            public={(p['id']+'@'+p['version']+'::'+e) for p in src['packages'] if (p['id'],p['version']) in locked for e in p.get('exports',[])}
            rows=[r for r in rows if r['id'] in public and r['locked_dependency'] and not r['role_scoped'] and needle.casefold() in r['id'].casefold() and not defs[r['id']].get('type_params') and defs[r['id']].get('returns') in ('i64','bool','text') and len(defs[r['id']]['ports'])<=32 and all(z['type'] in ('i64','bool','text') for z in defs[r['id']]['ports'].values())]
            for r in rows:r['exported']=True;r['returns']=defs[r['id']]['returns'];r['parameter_count']=len(defs[r['id']]['ports'])
        if implementation in ('standard-0.1-workbench-direct-definition','standard-0.1-workbench-direct-graph-move','standard-0.1-workbench-direct-definition-migration'):
            m=definition.metadata(s)
            for r in rows:r['display_name']=definition.display(s,r['id'],m)
        if locked_clone:
            m=definition.metadata(s)
            for r in rows:
                if not r['locked_dependency']:r['display_name']=definition.display(s,r['id'],m)
        off=req.get('offset',0);limit=req.get('limit',48);need(0<=off<=len(rows)and 1<=limit<=128,'E_QUERY','bounded navigation page')
        if implementation in ('standard-0.1-workbench-direct-definition','standard-0.1-workbench-direct-graph-move','standard-0.1-workbench-direct-definition-migration'):
            ids=sorted(set(m['retired'])|(set(existing_definition.history(s)['retired'])if implementation=='standard-0.1-workbench-direct-graph-move'else set()));out['retired_definitions']={'count':len(ids),'ids':ids[:64],'omitted':max(0,len(ids)-64),'sha256':sha(ids)}
        out.update(total=len(rows),offset=off,rows=[],next_offset=off if off<len(rows)else None,
                   entry=src['entry']['package']+'@'+src['entry']['version']+'::'+src['entry']['def'])
        for i,r in enumerate(rows[off:off+limit],off):
            out['rows'].append(r);out['next_offset']=i+1 if i+1<len(rows)else None
            if len(canon(out))+1>cap:out['rows'].pop();out['next_offset']=i;break
        need(out['rows'] or off==len(rows),'E_BUDGET','single definition metadata exceeds budget')
    elif rel=='standard-workbench-definition':
        need(set(req)<={'relation','definition_id','max_bytes'}and isinstance(req.get('definition_id'),str),'E_QUERY','one exact DefID')
        f=req['definition_id'];need(f in defs,'E_REFERENCE','unknown exact original definition')
        v=defs[f];p=adapter(s,{'relation':'standard-ports','definition_id':f,'max_bytes':65536})
        out.update(definition_id=f,definition_sha256=sha(v),ports=p['ports'],returns=v.get('returns'),exits=v.get('exits'),
                   type_params=v.get('type_params',[]),role_scoped=f in src['role_scope'],locked_dependency=is_locked(f),node_registry_sha256=meta['identity_registry_sha256'],
                   port_registry_sha256=meta['port_registry_sha256'])
        if (locked_clone and not is_locked(f)) or implementation in ('standard-0.1-workbench-direct-definition','standard-0.1-workbench-direct-graph-move','standard-0.1-workbench-direct-definition-migration'):
            m=definition.metadata(s);out.update(display_name=definition.display(s,f,m),created_revision=m['created'].get(f,{}).get('created_revision',1),placement={k:orig[f][k]for k in ('package','version','module')})
        if locked_move and not is_locked(f):
            owner=orig[f];pkg=next(z for z in src['packages']if z['id']==owner['package']and z['version']==owner['version'])
            modules=pkg.get('modules',{});sm=owner['module'];member=f.split('::',1)[1]
            entry=src['entry'];root=entry['package']+'@'+entry['version']+'::'+entry['def']
            eligible=sm in modules and set(modules[sm])=={'defs'} and f!=root and member not in pkg.get('exports',[]) and not v.get('type_params') and f not in src['role_scope']
            if eligible:
                out['definition_move_source']={'module':sm,'module_sha256':sha(modules[sm]),'targets':[{'module':n,'module_sha256':sha(m)}for n,m in sorted(modules.items())if n!=sm and set(m)=={'defs'} and member not in m['defs']]}

    elif rel=='standard-workbench-roles':
        need(set(req)<={'relation','max_bytes'},'E_QUERY','exact role navigation')
        out.update(roles=[{'role_id':i,'name':v['name'],'field_count':len(v['fields'])}for i,v in sorted(src['types'].items())])
    elif rel=='standard-workbench-evidence':
        need(set(req)<={'relation','max_bytes'},'E_QUERY','exact accepted Gate evidence')
        g=s['gate'];need(g['status']=='tested'and g['program_sha']==sha(src)and g['transport_source_sha256']==meta['transport_source_sha256'],'E_PIN','exact gate and source')
        out.update(approved_policy_sha256=g['spec_sha'],checked_ir_sha256=g['checked']['checked_ir_sha256'],transport_source_sha256=g['transport_source_sha256'],
                   cases=[{'id':c['id'],'entry':c['entry'],'steps':c['actual'].get('steps'),'same_value':c['actual_sha256']==c['expected_sha256']}for c in g['cases']],
                   evidence_kind='stored_actual_independent_case_executions_not_branch_trace_or_all_input_proof')
        if implementation=='standard-0.1-workbench-direct-virtual':
            out['virtual_scope']={'sha256':g['virtual_execution_scope_sha256'],'state_publish_scope':g['state_publish_scope']}
            out['virtual_cases']=[{'id':c['id'],'status':c['virtual_observation']['status'],'source_ir_actual_agreement':c['virtual_observation']['source_ir_actual_agreement'],'actual_revision':c['virtual_observation']['actual_revision'],'actual_trace_event_count':len(c['virtual_observation']['source']['trace']['events'])}for c in g['cases']]
    else:raise RuntimeError('Internal standard workbench relation not routed')
    need(len(canon(out))+1<=cap,'E_BUDGET','exact workbench metadata exceeds budget')
    return out
