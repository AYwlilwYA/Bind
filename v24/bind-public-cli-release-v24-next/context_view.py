"""Budgeted source-context projection, never a source/approval/edit authority.

Only existing ProgramPin, source relation traversal, planner preview, stored
gate cases and separately approved GoalStore data. Executes only pinned ordinary
Bind analysis, never the selected program.
A page is an exact byte-bound read view, not a complete specification or proof.
"""
from pathlib import Path
from types import SimpleNamespace
import hashlib,inspect
import change_view
import reference_index
import context_graph_runtime
import role_index_adapter as role_adapter
import composed_context
import goal_operations
import query_object_view as view
from query_object_view import Error,need,canon,sha,locate,at

def identity(fn):
    return hashlib.sha256(Path(inspect.getsourcefile(fn)).read_bytes()).hexdigest()

def bounded(value, cap):
    raw=canon(value)
    if len(raw)<=cap:return {'exact':value,'sha256':sha(value),'bytes':len(raw)}
    return {'omitted':True,'sha256':sha(value),'bytes':len(raw)}

def source_anchor(owner,locator,fingerprint,program):
    return {'relation':'self','select':owner,'expand':True,
            'anchor':{'locator':locator,'node_fingerprint':fingerprint},
            'expected_source_sha256':program['source_sha256']}

def read_goal(path,pin,read_json):
    keys={'store_id','target_id','approved_revision','approved_sha256'}
    need(isinstance(pin,dict)and set(pin)==keys and type(pin['approved_revision'])is int and pin['approved_revision']>0,'E_PIN','exact independently approved GoalPin required')
    args=SimpleNamespace(goal_op='view',store=path,approved=True,revision=pin['approved_revision'],draft=None,head=False,format='json',observed_evidence=None,observed_manifest_sha256=None,alignment_output=None)
    result,rc=goal_operations.invoke(args,read_json)
    v=result.get('value')
    need(not rc and result.get('ok') is True and canon(v['pin'])==canon(pin) and sha(v['object'])==pin['approved_sha256'],'E_STALE','GoalStore approved revision or identity differs')
    return v,result['component_sha256']

def preview_projection(ws,program,delta,historical):
    need(ws is not None,'E_SCOPE','candidate delta needs existing workspace; file source is read-only')
    need(not historical or ws.kind=='compact','E_SCOPE','this authority previews only current head')
    # Reuse actual authority planner, no check/run/commit. Compact preview may
    # relink its exact historical base; no business cases are run here.
    p=ws.preview(program,delta)
    info=p.get('impact',{})
    if p.get('schema')=='bind-compact-preview-v1':
        ids=sorted(p['guard']['definitions'])
        changes=[{'kind':'guarded_definition','definition_id':q,'base_fingerprint':h}for q,h in sorted(p['guard']['definitions'].items())]
        migrations=p['guard']['direct_sites'];scope='compact_guard_touched_set_not_checked_candidate'
    elif p.get('schema')=='bind-composed-preview-v1':
        change=p['change'];ids=change['changed_definitions'];changes=change['changes'];migrations=change['direct_call_migrations']
        type_changes=sorted({r['type_id']for r in changes if 'type_id'in r})
        info={**change,'type_changes':type_changes,'role_impact':p['role_impact'],
              'approval_impact':p['ordinary_approval_impact']}
        scope='actual_composed_planner_checked_derived_candidate_runtime_cases_not_run'
    elif p.get('schema')=='bind-flat-preview-v1':
        change=p['change'];ids=change.get('changed_definitions') or [change.get('definition_id')]
        changes=change.get('changes') or [change];migrations=change.get('direct_call_migrations',[])
        info={**change,'constraints':p.get('affected_constraints',[]),'approval_impact':p.get('approval_impact',{})}
        scope='actual_flat_planner_checked_candidate_runtime_cases_not_run'
    else:
        ids=info.get('changed_definitions',[])
        if isinstance(ids,dict):ids=list(ids)
        need(isinstance(ids,list) and all(isinstance(q,str)for q in ids),'E_ENGINE','planner does not expose exact touched definitions')
        # Existing flat preview schemas may use different field vocabulary;
        # reject an unidentified touch set instead of pretending no effect.
        need(bool(ids),'E_PENDING','planner supplied no supported affected-definition set')
        changes=info.get('changes',[])
        migrations=info.get('direct_call_migrations',[])
        scope='actual_planner_touched_set_unvalidated'
    need((bool(ids)or bool(info.get('type_changes')))and len(ids)<=4096 and all(isinstance(q,str)for q in ids),'E_RESOURCE','unsupported or oversized touched definition set')
    h=p.get('candidate_source_sha256')
    need(isinstance(h,str)and len(h)==64,'E_ENGINE','planner candidate lacks source digest')
    return ids,info,changes,migrations,{'status':p['status'],'scope':scope,'candidate_source_sha256':h,
            'preview_sha256':sha(p),'delta_sha256':sha(delta),'publication_permission':False,
            'requires_original_preview_and_commit_gate':True,
            'pending_reapproval':bool(info.get('pending_approval') or info.get('approval_impact',{}).get('pending_approval') or info.get('role_impact',{}).get('pending_approval')),
            **({'candidate_projected_source_sha256':p['candidate_projected_source_sha256'],'checked_receipt_sha256':p['checked_receipt_sha256'],'type_change_count':len(info['type_changes']),'runtime_cases':p['runtime_cases']}if p.get('schema')=='bind-composed-preview-v1'else {}),
            'unresolved_count':len(info.get('unresolved',[])), 'unknown_count':len(info.get('unknown',[]))}

def query(ws,program,source,request,*,historical=False,goal_store=None,read_json=None,constraint_rows=(),constraint_proof=None,library_input=None,composed_profile=None):
    allowed={'relation','select','delta','max_bytes','limit','offset','expected_source_sha256','expected_context_sha256','approved_goal_pin','code_bytes'}
    need(isinstance(request,dict)and set(request)<=allowed and request.get('relation')=='context' and (('select'in request)^('delta'in request)),'E_QUERY','context needs exactly one stable select or candidate delta')
    cap=request.get('max_bytes',8192);limit=request.get('limit',40);off=request.get('offset',0);code_cap=request.get('code_bytes',1536)
    need(type(cap)is int and 4096<=cap<=65536 and type(limit)is int and 1<=limit<=200 and type(off)is int and off>=0 and type(code_cap)is int and 0<=code_cap<=8192,'E_QUERY','context byte/page bounds')
    expected=request.get('expected_source_sha256')
    need(expected is None or expected==program['source_sha256'],'E_STALE','context source pin differs')
    need((off==0 or ('expected_context_sha256'in request and expected is not None)),'E_PIN','page requires exact context digest and source pin')
    need(sha(source)==program['source_sha256'],'E_PIN','context source identity differs')
    need(len(canon(source))<=32*1024*1024,'E_RESOURCE','context source exceeds admitted scan size')
    role_view=None;role_snap=None;role_selection=None
    role_profile=role_adapter.source_profile(source)
    if role_profile:
        need('select'in request,'E_SCOPE','role context requires original identity selection; candidate edits use existing explicit preview authority')
        if ws:
            need(ws.kind=='flat' and ws.c.get('edit_profile')==role_profile,'E_SCOPE','exact original role context authority profile required')
            role_snap=change_view.checked_snapshot(ws,program,program,current=True,historical=historical)
        role_view=role_adapter.observe(source,role_profile,role_snap)
    origins=role_view['origins']if role_view else locate(source)
    need(0<len(origins)<=4096,'E_RESOURCE','context supports at most 4096 known definition/import origins')
    profile=None;index=None;type_ids=[]
    if composed_profile is not None:
        component,profile=composed_profile
        index=composed_context.type_index(source,component,profile)
    if 'select'in request:
        q=request['select']
        if isinstance(q,dict) and role_view:
            need(set(q)=={'kind','id'}and q['kind'] in ('role','field')and isinstance(q['id'],str),'E_QUERY','select one exact RoleID or FieldID')
            r=q['id']if q['kind']=='role'else role_view['field_owner'].get(q['id'])
            need(r is not None,'E_NOT_FOUND','exact original FieldID absent')
            ids=role_adapter.role_seeds(role_view,r,q['id']if q['kind']=='field'else None);role_selection=q
        elif isinstance(q,dict):
            need(index is not None and set(q)=={'kind','id'} and q['kind']=='type' and isinstance(q['id'],str) and q['id']in index['declarations'],'E_NOT_FOUND','exact existing composed TypeID required')
            type_ids=[q['id']];ids=sorted(composed_context.select_types(index,type_ids))
        else:
            need(isinstance(q,str)and q in origins,'E_NOT_FOUND','exact DefID required')
            ids=[q]
        info={};changes=[];migrations=[];preview=None
    else:
        need(isinstance(request['delta'],dict),'E_QUERY','candidate delta must be object')
        ids,info,changes,migrations,preview=preview_projection(ws,program,request['delta'],historical)
        if index is not None:
            type_ids=info.get('type_changes',[])
            ids=sorted(set(ids)|composed_context.select_types(index,type_ids))
    seeds=set(ids)
    rr,coverage,by_owner,by_target,reverse_adjacency,forward_adjacency,dangling_by_owner=role_adapter.adjacency(role_view['rows'],role_view['coverage'])if role_view else reference_index.refs(source,program,origins)
    need(rr is None or len(rr)<=100000,'E_RESOURCE','context explicit relation scan exceeds 100000 rows')
    unknown=rr is None or bool(coverage.get('unresolved_dynamic_invokes') or coverage.get('unresolved_static_targets'))
    # Existing read-only shortest reverse paths are source evidence only,
    # with bounded paths (not runtime reachability).
    if rr is not None:
        paths,forward,impact_computation=context_graph_runtime.run_paths(rr,seeds,origins,program,coverage)
    else:
        paths,forward,impact_computation={},{},{'engine':'not_executed_unknown_source_relation','can_rule_out_indirect_callers':False}
    affected=set(paths)|seeds
    if isinstance(info.get('reverse_dependency_closure'),list):
        affected.update(info['reverse_dependency_closure'])
    # Context pages retain rule/goal rows FIRST. Code never displaces their
    # identities silently; oversized rows are digest-bound explicit omissions.
    rows=[]
    def emit(kind,**x):rows.append({'kind':kind,**x})
    snap=None;stable_nodes={};stable_registry_sha=None;policy_scope='no_workspace_independent_policy_supplied'
    if ws:
        snap=role_snap if role_snap is not None else change_view.checked_snapshot(ws,program,program,current=True,historical=historical)
        # Only the real accepted registry supplied by NodeEditProfile, not
        # the read-only query walk, can identify persistent nodes.
        if ws.kind=='flat' and ws.c.get('edit_profile')=='node-edit-v1':
            from node_edit_profile import verify as verify_registry
            report=snap['relation_report'];need(report.get('editor_profile')=='node-edit-v1','E_PIN','node registry profile differs')
            registry=report['identity_registry'];verify_registry(source,registry)
            stable_registry_sha=sha(registry)
            stable_nodes={(v['definition_id'],tuple(v['path'])):key for key,v in registry['live'].items() if v['kind'] in ('expr','stmt')}
        if profile is not None:
            cases=composed_context.approval_cases(ws,snap,program,profile)
            policy_scope='stored_exact_composed_nested_host_policy_cases_not_rerun'
        else:
            cases,pids=change_view.conditions(ws,[program],[snap])
            policy_scope='stored_exact_host_policy_cases_not_rerun'
        by_id={r['constraint_id']:r for r in info.get('constraints',[])if isinstance(r,dict)and 'constraint_id'in r and r.get('status')!='unchanged_dependency'}
        if profile is not None:
            related_rule_ids={r['id']for r in constraint_rows if seeds.intersection([r['target'],r['predicate'],*r['predicate_dependencies'],*r['target_dependencies']])}
            for r in info.get('approval_impact',{}).get('rows',[]):
                if r['constraint_id']in related_rule_ids or r['status']=='needs_reapproval':
                    by_id[r['constraint_id']]=r
        for key,v in sorted(by_id.items()):
            base_target=next((r['target']for r in constraint_rows if r['id']==key),None)
            emit('candidate_rule_impact',constraint_id=key,root=v.get('root',base_target),status=v.get('status','affected_checked_constraint'),impact=bounded(v,max(512,code_cap)))
        for v in info.get('approval_impact',{}).get('rows',[]):
            if v.get('constraint_id') in by_id or v.get('status') in ('needs_reapproval','needs_reconfirmation'):
                emit('candidate_rule_approval',constraint_id=v.get('constraint_id'),status=v.get('status'),impact=bounded(v,max(512,code_cap)))
        for row in cases:
            root=row.get('root');related=root in affected or row.get('constraint_id') in by_id
            if not related and not unknown and root is not None:continue
            emit('independent_policy',relevance='known_source_dependency_or_planner'if related else'unknown_dependency',
                 case=row,planner_status=by_id.get(row.get('constraint_id'),{}).get('status'),gate_use='unchanged_independent_expected_values; candidate not tested')
    # Actual source-constraint projection already verified by current common
    # core query pipeline. Do not confuse these relations with independent
    # approved goals/policy, and do not infer undischargeable obligations.
    for row in constraint_rows:
        deps={row.get('target'),row.get('predicate'),*row.get('predicate_dependencies',[]),*row.get('target_dependencies',[])}
        matches=sorted(seeds&deps)
        if matches or unknown:
            emit('source_constraint',relevance='checked_dependency'if matches else'unknown_dependency',matched_definitions=matches,constraint=row)
    # Only explicit exact approved GoalPin is accepted. A target may be from
    # another project or lack a current anchor: report unknown, not matched.
    gpin=request.get('approved_goal_pin');need((gpin is None)==(goal_store is None),'E_SCOPE','goal context needs both explicit --context-goal-store and approved_goal_pin')
    goal_scope='not_supplied_not_proof_of_absence';goal_info=None
    if gpin is not None:
        v,engine=read_goal(goal_store,gpin,read_json);doc=v['object'];root=doc['root_def_id']
        rel='known_source_dependency'if root in affected else 'unknown_dependency_or_project'if root not in origins or unknown else 'not_in_known_reverse_dependency'
        # Preserve independent requirements as they are. Not an actual-flow
        # match even when declared root names coincide.
        goal_scope=rel;goal_info={'pin':v['pin'],'root':root,'authority_component_sha256':engine,'approval_receipt_sha256':sha(v['receipt']),'alignment':'not_checked','scope':doc.get('scope')}
        if profile is not None and root not in origins:
            emit('approved_goal_unknown_root',goal_pin=gpin,root=root,relevance=rel,
                 omitted_independent_goal_rows={k:len(doc[k])for k in ('nodes','channels','edges','cases')},
                 reason='exact independently approved goal has no original DefID anchor in this authority; read pinned GoalStore separately')
        elif rel!='not_in_known_reverse_dependency':
            for k in ('nodes','channels','edges','cases'):
                for item in doc[k]:
                    emit('approved_goal_'+k[:-1],relevance=rel,goal_pin=gpin,object_id=item.get('id'),object=bounded(item,max(512,code_cap)))
            emit('approved_goal_interface',relevance=rel,goal_pin=gpin,object=bounded(doc['interface'],max(512,code_cap)))
    if index is not None and type_ids:
        composed_context.rows(index,seeds,type_ids,affected,forward,profile,info,emit,bounded,source_anchor,program,code_cap)
    if role_selection:
        selected=role_selection['id'];isrole=role_selection['kind']=='role'
        card=role_view['role_cards'if isrole else'field_cards'][selected]
        emit('original_role_declaration' if isrole else'original_role_field_declaration',card=card,read={'scope':'authenticated_index_exact_pin','request':{'relation':'role-record'if isrole else'role-field','role_id'if isrole else'field_id':selected}})
        for site in role_view['role_sites'if isrole else'field_sites'].get(selected,[]):emit('original_role_reference',reference=site,scope='actual_original_role_source_not_runtime_trace')
    # Small exact declaration cards and a bounded body where helpful. No
    # code body for unrelated definitions, no fabricated candidate source.
    for q in sorted(seeds):
        if q not in origins:
            emit('candidate_only_definition',definition_id=q,scope='not_in_pinned_base_source',source_object=None);continue
        o=origins[q];n=at(source,o['path']);card=role_view['cards'][q]if role_view else view._object(q,o,n)
        emit('definition',card=card,read={'scope':'authenticated_index_exact_pin','request':{'relation':'definition','select':q,'expand':True}}if role_view else{'relation':'self','select':q,'expand':True,'expected_source_sha256':program['source_sha256']},source_object=bounded(n,code_cap))
    for item in changes:
        emit('candidate_change',change=bounded(item,max(512,code_cap)),scope='actual_preview_not_validated')
    for item in migrations:
        emit('candidate_migration',migration=bounded(item,max(512,code_cap)),scope='actual_preview_not_published')
    # Direct relation edges include exact port evaluation order and source
    # anchors; source object is only an individual call/reference node.
    if rr is not None:
        direct_indexes={i for q in seeds for by in (by_owner,by_target) for i in by.get(q,())}
        direct=[rr[i] for i in sorted(direct_indexes)]
        for r in sorted(direct,key=lambda r:(0 if r['target']in seeds else 1,r['owner'],canon(r['locator']))):
            extra={}
            relpath=change_view.rel_route(r,origins)
            ident=stable_nodes.get((r['owner'],tuple(relpath)))
            if ident is not None:
                need(sha(at(source,r['locator']))==r['node_fingerprint'],'E_PIN','stable node anchor fingerprint differs')
                extra={'stable_node_read':{'request':{'relation':'node','node_id':ident},'requires_exact_program_pin':True,
                                           'node_sha256':r['node_fingerprint'],'registry_sha256':stable_registry_sha}}
            emit('explicit_reference',reference=r,read={'scope':'authenticated_index_exact_pin','request':{'relation':'anchor','select':r['owner'],'anchor':{'locator':r['locator'],'node_fingerprint':r['node_fingerprint']},'expand':True}}if role_view else source_anchor(r['owner'],r['locator'],r['node_fingerprint'],program),source_object=bounded(at(source,r['locator']),code_cap),**extra)
        if index is not None and not type_ids:
            composed_context.rows(index,seeds,type_ids,affected,forward,profile,info,emit,bounded,source_anchor,program,code_cap)
        # Ordinary profiles also expose transitive explicit dependencies;
        # do not duplicate the composed profile's richer type-use view.
        if index is None:
            for q in sorted(set(forward)-seeds,key=lambda q:(forward[q]['distance'],q)):
                origin=origins[q];node=at(source,origin['path'])
                emit('potential_forward_dependency',definition_id=q,witness=forward[q],
                     card=role_view['cards'][q]if role_view else view._object(q,origin,node),source_object=bounded(node,code_cap),
                     read={'scope':'authenticated_index_exact_pin','request':{'relation':'definition','select':q,'expand':True}}if role_view else{'relation':'self','select':q,'expand':True,'expected_source_sha256':program['source_sha256']},
                     scope='possible_source_dependency_not_execution')
        for q in sorted(set(paths)-seeds,key=lambda q:(paths[q]['distance'],q)):
            emit('potential_reverse_impact',definition_id=q,witness=paths[q],scope='possible_source_dependency_not_execution')
        for q in sorted(affected-set(paths)-seeds):
            emit('candidate_impact',definition_id=q,scope='planner_reported_not_checked_source_path')
        # Dynamic/unresolved edges are never folded into a negative result.
        # Keep extra rows only when related to the known affected source.
        for i in sorted({i for q in affected for i in dangling_by_owner.get(q,())}-direct_indexes):
            emit('unresolved_reference',reference=rr[i],scope='unknown_runtime_target')
    if rr is None and index is not None and not type_ids:
        composed_context.rows(index,seeds,type_ids,affected,forward,profile,info,emit,bounded,source_anchor,program,code_cap)
    # Stable page identity includes full exact logical row projection and
    # separate policy/goal identity, not cap/offset. No page may continue if
    # source, preview, approved goal or relevant evidence changed.
    counts={}
    for row in rows:counts[row['kind']]=counts.get(row['kind'],0)+1
    extra_identity={'stable_node_registry_sha256':stable_registry_sha} if stable_registry_sha is not None else {}
    if profile is not None:
        extra_identity={**extra_identity,'composed_projection':composed_context.profile_meta(program,profile),'selected_type_ids':sorted(type_ids),
                        'composed_context_engine_sha256':identity(composed_context.rows),
                        'type_declaration_count':len(index['declarations']),
                        'type_use_count':len(index['uses']),
                        'known_forward_dependency_count':len(forward)}
    if role_view:extra_identity.update(role_projection=role_view['evidence'],selected_role_or_field=role_selection,role_context_adapter_sha256=identity(role_adapter.observe))
    projection_identity={'context_engine_sha256':identity(query),'relation_engine_sha256':identity(view._ref_rows),'impact_engine_sha256':impact_computation.get('component_source_sha256'), 'impact_certificate_engine_sha256':identity(context_graph_runtime.verify_paths), 'impact_computation_sha256':sha(impact_computation),'index_engine_sha256':identity(reference_index.refs)}
    identity_fields={'projection_profile':'bind-read-query-v30','projection_identity':projection_identity,'program':program,'selection':sorted(seeds),'preview':preview,'policy_scope':policy_scope,'goal':goal_info,'constraint_proof':constraint_proof,
                     'coverage':coverage,'rows_sha256':sha(rows),'code_bytes':code_cap,**extra_identity}
    context_sha=sha(identity_fields)
    need(request.get('expected_context_sha256',context_sha)==context_sha,'E_STALE','context page evidence or selection changed')
    need(off<=len(rows),'E_QUERY','offset beyond context rows')
    q={'relation':'context','mode':'budgeted_read_only_source_context','context_sha256':context_sha,
       'scope':'explicit source relations, not all runtime dependencies or business proof',
       'seed_count':len(seeds),'seeds':bounded(sorted(seeds),512),'preview':preview,
       'coverage':{**coverage,'definition_origins':len(origins),'explicit_relation_count':len(rr)if rr is not None else None,
                   'known_reverse_impact_count':len(affected),'known_forward_dependency_count':len(forward),'packages':len({(o['package'],o['version'])for o in origins.values()if o['package'] is not None}),'dynamic_or_unresolved_unknown':unknown,
                   'source_body_omission_is_not_absence':True},
       'policy':{'scope':policy_scope,'approved_spec_sha256':change_view.policy_id(snap)if snap else None},
       'goal':goal_info,'goal_relevance':goal_scope,'source_constraints':constraint_proof,
       'identity':projection_identity,'projection_profile':'bind-read-query-v30','impact_computation':{k:impact_computation[k]for k in ('engine','actual_steps','actual_native_regions','local_certificate_verified')if k in impact_computation}|{'receipt_sha256':sha(impact_computation)},
       **extra_identity,'total_by_kind':counts,'total':len(rows),'offset':off,'rows':[],'next_offset':None,'oversized_rows':0,'omitted_before':off,'omitted_after':len(rows)-off}
    result={'ok':True,'program':program,'query':q,**({'library_input':library_input}if library_input else {})}
    def update():
        n=off+len(q['rows']);q['next_offset']=n if n<len(rows)else None;q['omitted_after']=len(rows)-n
    def fits():return len(canon(result))+1<=cap
    update();need(fits(),'E_RESOURCE','mandatory pin/coverage/policy metadata exceeds context max_bytes; raise budget')
    for row in rows[off:off+limit]:
        q['rows'].append(row);update()
        if fits():continue
        q['rows'].pop();update()
        if q['rows']:break
        # One indivisible row larger than the page. Emit an explicit locator/
        # digest stub, so later pagination can still reach other obligations.
        stub={'kind':row['kind'],'omitted_row':True,'row_sha256':sha(row),'row_bytes':len(canon(row)),
              'recovery':'requery same offset with larger max_bytes or read exact source/approved policy/goal separately'}
        for k in ('definition_id','read','goal_pin','object_id','constraint_id','type_id','role_id'):
            if k in row:stub[k]=row[k]
        if row['kind']=='independent_policy':stub['policy_case']={k:row['case'].get(k)for k in ('constraint_id','case_id','root','case_sha256','expected_sha256')}
        if row['kind']=='source_constraint':stub['constraint_id']=row['constraint'].get('id')
        q['rows'].append(stub);q['oversized_rows']+=1;update()
        need(fits(),'E_RESOURCE','even indivisible row omission exceeds max_bytes; raise budget')
        break
    need(fits(),'E_RESOURCE','context final UTF-8 response exceeds cap')
    return result
