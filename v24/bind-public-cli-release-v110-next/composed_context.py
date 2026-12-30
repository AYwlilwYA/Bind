"""Read-only context adapter for the existing composed Source/Project.

Uses the existing exact source walker, TypeID alias expansion, old approved
role registry and actual checked projection. Never invents machine layout,
persistent operation IDs, package ownership, dynamic callees or approval.
"""
from collections import deque
from query_object_view import Error,need,canon,sha,at,locate
import change_view

def approval_cases(ws,snapshot,program,profile):
    g=snapshot['gate'];inner=g['actual_derived_gate'];p=g['projection'];policy=ws.impl.policy
    # Verify the existing Project snapshot/engine/role registry has already
    # been admitted by ws.read, then retain both independent policy pins and
    # the exact historical case's DERIVED runtime evidence. Never use the
    # projected source digest as the authority ProgramPin.
    need(g['program_sha']==program['source_sha256']==p['source_sha256'] and
         g['spec_sha']==policy.hash==snapshot['approved_spec_sha'] and
         inner['spec_sha']==policy.ordinary.hash and
         inner['program_sha']==p['projected_source_sha256'] and
         g['role_manifest']==profile['manifest'] and
         p==profile['projection'],'E_PIN','stored composed source/projection/policy identity differs')
    cases=[]
    for c in policy.ordinary.doc['cases']:
        found=[r for r in inner['cases']if r['id']==c['id']]
        expected=sha(c['expected']);args=sha(c['args'])
        need(len(found)==1 and found[0]['entry']==c['entry'] and
             found[0]['expected_sha256']==found[0]['actual_sha256']==sha(found[0]['actual']['value'])==expected and
             found[0]['args_sha256']==args,'E_PIN','stored independently approved composed case mismatch')
        r=found[0];actual=r['actual']
        need(actual.get('ok') is True and actual.get('entry')==c['entry'] and actual.get('revision')==program['revision'] and
             actual.get('source_sha256')==p['projected_source_sha256'],'E_PIN','stored derived execution provenance differs')
        cases.append({'kind':'approved_case','case_id':c['id'],'root':c['entry'],
            'policy_sha256':policy.hash,'ordinary_policy_sha256':policy.ordinary.hash,
            'case_sha256':sha(c),'args_sha256':args,'expected_sha256':expected,
            'args_preview':change_view.value_preview(c['args']),'expected_preview':change_view.value_preview(c['expected']),
            'results':[{'program_revision':program['revision'],'stored_gate_sha256':sha(g),
            'actual_derived_gate_sha256':sha(inner),'actual_sha256':r['actual_sha256'],'stored_actual_receipt_sha256':sha(actual),
            'observed_guards':sorted({v['id']for v in actual.get('constraint_receipts',{}).get('rows',[])if v.get('status')=='passed'}),
            'projected_source_sha256':p['projected_source_sha256'],
            'status':'stored_composed_case_matched_expected_not_rerun'}]})
    return cases

def type_index(source,composed,profile):
    ds=source.get('type_defs',{});origins=locate(source)
    direct={k:set(composed.type_refs(t))for k,t in ds.items()}
    need(all(all(i in ds for i in v)for v in direct.values()),'E_PIN','actual alias declaration dependency missing')
    cache={}
    def closure(k):
        if k in cache:return cache[k]
        need(k in ds,'E_PIN','actual type lookup missing')
        seen=set();queue=[k]
        while queue:
            t=queue.pop()
            if t in seen:continue
            seen.add(t);queue.extend(sorted(direct[t]-seen,reverse=True))
        cache[k]=seen;return seen
    # Exact known role case identity from the actual projector, not a guess
    # from '@role/' prefix or a constant that has identical text.
    witness=profile['projection']['role_witnesses']
    cases={case:rid for rid,v in witness.items()for case in v['sum']}
    need(set(witness)==set(profile['manifest']),'E_PIN','actual role manifest and witnesses differ')
    for rid,rec in profile['manifest'].items():
        need(rec['declaration_sha256']==sha(ds[rid]) and rec['witness_sha256']==sha(witness[rid]) and
             rec['type_dependencies']==[{'type_id':k,'declaration_sha256':sha(ds[k])}for k in sorted(closure(rid))],'E_PIN','independently pinned role closure differs from authority')
    uses=[]
    def use(owner,o,path,n,kind,tid,role_case=None):
        use_ids=closure(tid)
        uses.append({'owner':owner,'kind':kind,'type_id':tid,
                     'type_dependencies':sorted(use_ids),'locator':o['path']+list(path),
                     'node_fingerprint':sha(n),**({'role_case':role_case}if role_case is not None else {})})
    for owner,o in sorted(origins.items()):
        for path,kind,n in composed.semantic_nodes(at(source,o['path'])):
            if kind=='type' and isinstance(n,dict) and set(n)=={'alias'}:
                use(owner,o,path,n,'declared_type_alias',n['alias'])
            if kind=='expr' and n.get('op')=='variant'and n.get('case')in cases:
                use(owner,o,path,n,'explicit_role_variant_case',cases[n['case']],n['case'])
            if kind=='stmt' and n.get('op')=='match':
                for c in sorted(n.get('cases',{})):
                    if c in cases:use(owner,o,path,n,'explicit_role_match_case',cases[c],c)
    return {'declarations':ds,'origins':origins,'alias_edges':direct,'closure':closure,'uses':uses,'role_case_count':len(cases)}

def select_types(index,type_ids):
    # Include actual direct and transitive users of selected stable TypeID,
    # not inferred physical package boundaries or textual name matching.
    return {u['owner']for u in index['uses']if set(type_ids).intersection(u['type_dependencies'])}

def forward_paths(refs,seeds,origins,*,adjacency=None):
    if adjacency is None:
        adjacency={}
        for e in refs:
            if e['target_status']=='present_source':adjacency.setdefault(e['owner'],[]).append(e)
    pred={q:None for q in sorted(set(seeds)&set(origins))};q=deque(pred)
    while q:
        owner=q.popleft()
        for r in sorted(adjacency.get(owner,[]),key=canon):
            t=r['target']
            if t not in pred:pred[t]=(owner,r);q.append(t)
    def path(t):
        v=t;edges=[]
        while pred[v]is not None:
            v,r=pred[v];edges.append({k:r[k]for k in ('owner','target','locator','node_fingerprint','relation')})
        edges.reverse()
        return {'distance':len(edges),'seed':v,'edges':edges[:16],'omitted_edges':max(0,len(edges)-16),
                'scope':'explicit_source_dependency_not_runtime_reachability'}
    return {k:path(k)for k in pred}

def profile_meta(program,profile):
    check=profile['check'];p=profile['projection']
    need(check.get('ok') is True and check.get('source_sha256')==p['projected_source_sha256'] and
         p['source_sha256']==program['source_sha256'] and check.get('revision')==program['revision'],'E_PIN','actual composed checker identity differs')
    return {'profile':'composed-v1','authority_source_sha256':program['source_sha256'],
            'projected_source_sha256':p['projected_source_sha256'],'projection_sha256':sha(p),
            'role_registry_sha256':sha(profile['manifest']),'approved_policy_sha256':profile['approved_policy_sha256'],
            'ordinary_policy_sha256':profile['ordinary_policy_sha256'],'core_sha256':profile['core_sha256'],
            'role_representation_scope':'actual logical Sum witness, no physical layout/ABI claim',
            'physical_layout':'not_admitted_by_composed_profile',
            'package_scope':'flat authority DefIDs may have qualified spelling, no physical package ownership inferred',
            'effect_scope':'actual checked entry only; other entries not inferred',
            'checked_root_effect':{'definition_id':check['entry'],'effect_mask':check['effect_mask'],'requires_atomic':check['requires_atomic'],'may_pause':check['may_pause'],'check_sha256':sha(check)},
            'source_authority_not_projected_source':True}

def rows(index,seeds,type_ids,affected,forward,profile,preview_info,emit,bounded,source_anchor,program,cap):
    selected=set(type_ids)
    source_nodes=index['declarations'];roles=profile['manifest'];witness=profile['projection']['role_witnesses']
    scope=set(seeds)|set(affected)|set(forward)
    relevant=[u for u in index['uses']if u['owner']in scope or selected.intersection(u['type_dependencies'])]
    actual_types=(selected&set(source_nodes))|{t for u in relevant for t in u['type_dependencies']}
    # Type-level aliases that depend on a selected TypeID are relevant even
    # if a function does not currently name the alias.
    actual_types|={k for k in source_nodes if selected.intersection(index['closure'](k))}
    actual_types|={t for k in list(actual_types)for t in index['closure'](k)}
    # Important approval conflicts precede verbose source/type-use rows.
    for v in sorted(preview_info.get('role_impact',{}).get('rows',[]),key=lambda r:(r['status']=='unchanged_role',r['role_id'])):
        if v['role_id']in actual_types or v['role_id']in selected or v['status']!='unchanged_role':
            emit('candidate_role_approval',role_id=v['role_id'],status=v['status'],impact=bounded(v,max(512,cap)),scope='actual planner approval comparison, not approval')
    for tid in sorted(actual_types):
        loc=['type_defs',tid];n=source_nodes[tid]
        emit('type_declaration',type_id=tid,locator=loc,fingerprint=sha(n),source_object=bounded(n,cap),
             type_dependencies=sorted(index['closure'](tid)),
             read={'relation':'context','select':{'kind':'type','id':tid},'expected_source_sha256':program['source_sha256']},
             scope='exact_authority_type_definition')
        if tid in roles:
            a=next(r for r in profile['role_impact']['rows']if r['role_id']==tid)
            emit('approved_role',type_id=tid,role_manifest=roles[tid],witness=bounded(witness[tid],max(512,cap)),
                 approved_role_sha256=a['approved_role_sha256'],approval_status=a['status'],
                 scope='actual separately pinned logical role witness; not business proof or byte layout')
    for u in relevant:
        emit('type_use',type_use=u,read=source_anchor(u['owner'],u['locator'],u['node_fingerprint'],program))
    for q,path in sorted(forward.items(),key=lambda row:(row[1]['distance'],row[0])):
        if q not in seeds:emit('potential_forward_dependency',definition_id=q,witness=path)
    # One actual root receipt from the already performed common-core check;
    # optional selected source root has its own independently checked receipt.
    for c in profile['effect_checks']:
        if c.get('unknown'):
            emit('checked_effect',definition_id=c['definition_id'],status='unknown',reason=c['reason'],scope='no effect inferred from source')
        else:
            emit('checked_effect',definition_id=c['entry'],effect_mask=c['effect_mask'],requires_atomic=c['requires_atomic'],
                 may_pause=c['may_pause'],check_sha256=sha(c),core_sha256=profile['core_sha256'],
                 projected_source_sha256=c['source_sha256'],program_revision=c['revision'],
                 declared_ports=bounded(c['ports'],max(512,cap)),returns=bounded(c['returns'],max(512,cap)),
                 scope='actual checked derived entry; not all functions or physical layout')
    for tid in sorted(selected-set(source_nodes)):
        emit('candidate_only_type',type_id=tid,scope='not_in_pinned_base_source')
