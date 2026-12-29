"""Read-only cross-version source and stored-gate evidence.
Use existing Workspace reads, origin/semantic relation machinery and compact
guard policy; never execute the target program, preview, link, lower, commit or make
a new authority. Explicit optional impact engines execute only the pinned
ordinary Bind analysis component over exact historical edge projection.
"""
from collections import deque
from pathlib import Path
import hashlib,inspect,importlib.util
from query_object_view import Error,need,canon,sha,locate,at,target_q,_ref_rows
PIN_KEYS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
SECTIONS={'definitions','references','migrations','impact','conditions','conflicts'}
MAX_HISTORY_BYTES=32*1024*1024

def prop(s):
    return s['source'] if 'source'in s else s['bundle']

def checked_snapshot(ws,p,program,current=False,historical=False):
    need(isinstance(p,dict)and set(p)==PIN_KEYS and p['store_id']==program['store_id'] and type(p['revision'])is int and p['revision']>0,'E_PIN','same existing authority and exact ProgramPin required')
    s=ws.read(p,historical=historical if current else True)
    need(sha(s)==p['snapshot_sha256'] and sha(prop(s))==p['source_sha256'] and prop(s)['schema']==p['source_schema'] and s['store_id']==p['store_id'] and s['revision']==p['revision'],'E_PIN','stored snapshot/source pin differs')
    return s

def compact_sig(n):
    return {'params':n.get('params',{}),'returns':n.get('returns'),'exits':n.get('exits',['value']),'type_params':n.get('type_params',[])}

def definitions(s):
    o=locate(s);return o,{q:{'fingerprint':sha(n),'signature':compact_sig(n),'body_sha256':sha(n['body'])if 'body'in n else None,'origin':o[q]}for q in o for n in [at(s,o[q]['path'])]}

def diff_defs(a,b):
    out=[]
    for q in sorted(set(a)|set(b)):
        x=a.get(q);y=b.get(q)
        if x==y:continue
        before=x['signature']['params']if x else {};after=y['signature']['params']if y else {}
        ports=[{'port_id':p,'kind':'added' if p not in before else 'removed'if p not in after else 'type_changed','before':before.get(p),'after':after.get(p)}for p in sorted(set(before)|set(after))if p not in before or p not in after or before[p]!=after[p]]
        out.append({'definition_id':q,'kind':'added'if x is None else 'removed'if y is None else 'changed',
            'before':x,'after':y,'port_changes':ports,'signature_changed':not(x and y and x['signature']==y['signature']),
            'body_changed':not(x and y and x['body_sha256']==y['body_sha256']),'origin_changed':bool(x and y and x['origin']!=y['origin'])})
    return out

def refs(s,o):
    try:r,d=_ref_rows(s,o,sorted(o))
    except Error as e:return None,{'status':'unknown_unsupported_source_relation','code':e.code,'reason':str(e)[:512],'can_rule_out_indirect_callers':False}
    return r,{'status':'complete_explicit_source_scan_only','unresolved_dynamic_invokes':d,
        'unresolved_static_targets':sum(x['target_status']=='unresolved_source'for x in r),'can_rule_out_indirect_callers':False}

def rel_route(row,o):
    pref=o[row['owner']]['path'];loc=row['locator'];need(loc[:len(pref)]==pref,'E_PIN','reference origin mismatch')
    return loc[len(pref):]

def ref_key(row,o):return canon([row['owner'],rel_route(row,o),row['relation']])

def diff_refs(a,b,ao,bo):
    a={ref_key(r,ao):r for r in a};b={ref_key(r,bo):r for r in b};rows=[]
    for k in sorted(set(a)|set(b)):
        x=a.get(k);y=b.get(k)
        if x==y:continue
        rows.append({'kind':'added'if x is None else 'removed'if y is None else 'changed',
            'owner':(x or y)['owner'],'before':x,'after':y,
            'port_order_changed':bool(x and y and x['port_order']!=y['port_order']),
            'target_changed':bool(x and y and x['target']!=y['target']),
            'correspondence':'same_DefID_relative_source_path_not_persistent_OpID' if x and y else 'only_one_side'})
    return rows

def shortest_paths(rs,seeds,defs,*,reverse=None):
    """One deterministic shortest explicit reverse-source witness per owner.
    Cycles stop by visited DefID; no inference about runtime reachability."""
    if reverse is None:
        reverse={}
        for r in rs:
            if r['target_status']=='present_source':reverse.setdefault(r['target'],[]).append(r)
    pred={q:None for q in sorted(seeds)if q in defs};queue=deque(pred)
    while queue:
        q=queue.popleft()
        for r in sorted(reverse.get(q,[]),key=canon):
            owner=r['owner']
            if owner not in pred:pred[owner]=(q,r);queue.append(owner)
    def evidence(q):
        edges=[];p=q
        while pred[p] is not None:
            p,r=pred[p];edges.append({'owner':r['owner'],'target':r['target'],'locator':r['locator'],'node_fingerprint':r['node_fingerprint'],'relation':r['relation']})
        # Long paths may exceed a page. Preserve depth and endpoint; explicit
        # partial witnesses are not asserted as complete paths.
        return {'distance':len(edges),'changed_seed':p,'edges':edges[:16],'omitted_edges':max(0,len(edges)-16),'status':'explicit_source_path_witness_not_execution'}
    return {q:evidence(q)for q in pred}

def source_migrations(old,new,op,np,ad,bd):
    e=new['gate'].get('edit');adj=new.get('parent')==op['snapshot_sha256'] and np['revision']==op['revision']+1
    if not adj or not isinstance(e,dict) or not {'target','direct_sites','changed_definitions','base_bundle_sha','candidate_bundle_sha'}<=set(e):
        return [],{'status':'not_recorded_or_nonadjacent','from_revision':op['revision'],'to_revision':np['revision']}
    # Existing compact transaction really recorded these direct call edge
    # migrations; cross-check against immutable old and new authoritative bytes.
    sa,sb=prop(old),prop(new);target=e['target']
    need(e['base_bundle_sha']==op['source_sha256'] and e['candidate_bundle_sha']==np['source_sha256'],'E_PIN','stored edit gate not bound to transition')
    changed={q for q in set(ad)|set(bd)if ad.get(q,{}).get('fingerprint')!=bd.get(q,{}).get('fingerprint')}
    need(set(e['changed_definitions'])==changed,'E_PIN','stored edit touched definitions differ from exact source change')
    rows=[]
    for r in e['direct_sites']:
        owner=r['owner_def'];path=r['source_path'];need(owner in ad and owner in bd and path[:len(ad[owner]['origin']['path'])]==ad[owner]['origin']['path'],'E_PIN','stored migration owner route differs')
        rel=path[len(ad[owner]['origin']['path']):];newpath=bd[owner]['origin']['path']+rel
        x,y=at(sa,path),at(sb,newpath)
        need(x.get('op')==y.get('op')=='call'and target_q(ad[owner]['origin'],x['target'])==target_q(bd[owner]['origin'],y['target'])==target and sha(x)==r['source_node_hash'] and sha(y)==r['new_source_node_hash'] and [a['port']for a in x['args']]==r['eval_order'] and [a['port']for a in y['args']]==r['new_eval_order'],'E_PIN','stored direct migration differs from actual source positions')
        rows.append({'from_revision':op['revision'],'to_revision':np['revision'],'owner':owner,'target':target,
            'before':{'locator':path,'node_fingerprint':sha(x),'port_order':r['eval_order']},
            'after':{'locator':newpath,'node_fingerprint':sha(y),'port_order':r['new_eval_order']},
            'stored_gate_sha256':sha(new['gate']),'evidence':'stored_adjacent_gate_direct_site_verified_against_source_bytes_not_rerun'})
    t={'status':'stored_edit_verified_against_adjacent_source','target':target,'from_revision':op['revision'],'to_revision':np['revision'],
        'direct_sites':len(rows),'changed_definition_count':len(changed),'changed_definitions':sorted(changed)[:20],'changed_definitions_omitted':max(0,len(changed)-20),'changed_definition_ids_sha256':sha(sorted(changed)),'gate_sha256':sha(new['gate'])}
    rebase=new['gate'].get('compact_delta')
    if rebase:
        # Compare the stored preservation list against both immutable sources.
        # The compact commit itself already checked whole authoritative values;
        # here verify fingerprints instead of rerunning its compilation gate.
        untouched=sorted(set(ad)-changed)
        need(set(ad)==set(bd)and rebase['unchanged_latest_definitions']==untouched and all(ad[q]['fingerprint']==bd[q]['fingerprint']for q in untouched),'E_PIN','stored disjoint preservation list differs')
        t['compact_rebase']={'recorded_rebased_disjoint':rebase['rebased_disjoint'],'original_base_revision':rebase['base_revision'],'applied_revision':rebase['applied_revision'],
            'preserved_latest_definition_count':len(untouched),'preserved_ids_sha256':sha(untouched),'status':'stored_preservation_list_matches_actual_source_fingerprints'}
    return rows,t

def policy_id(s):
    return s.get('approved_spec_sha')or s.get('gate',{}).get('pins',{}).get('policy')

def value_preview(value):
    raw=canon(value)
    if len(raw)<=512:return {'scope':'exact_bounded_value','value':value}
    out={'scope':'partial_value_preview_digest_bound','sha256':sha(value),'bytes':len(raw)}
    if isinstance(value,dict):
        fields={}
        for k,v in sorted(value.items())[:12]:
            b=canon(v);fields[k]=v if len(b)<=160 else {'omitted':True,'sha256':sha(v),'bytes':len(b)}
        out.update(fields=fields,other_fields_omitted=max(0,len(value)-12))
    elif isinstance(value,list):out['list_length']=len(value)
    return out

def conditions(ws,pins,snaps):
    ids=[policy_id(s)for s in snaps];out=[]
    # Only the already trusted policy selected by existing authority is
    # consulted. No contract construction from program implementation.
    if ws.kind=='compact':
        cases=ws.impl.gates.cases;need(all(h==sha(cases)for h in ids),'E_POLICY','stored compact case policy identity differs')
        for c in cases:
            expected=sha(c['expected']);results=[]
            for p,s in zip(pins,snaps):
                found=[r for r in s['gate'].get('cases',[])if r['id']==c['id']];need(len(found)==1,'E_PIN','stored approved case coverage differs')
                r=found[0];need(r['output_sha']==expected,'E_PIN','stored approved case output digest differs')
                results.append({'program_revision':p['revision'],'stored_gate_sha256':sha(s['gate']),'actual_sha256':r['output_sha'],'steps':r['steps'],'status':'stored_case_matched_expected_not_rerun'})
            out.append({'kind':'approved_case','case_id':c['id'],'root':c['entry'],'policy_sha256':ids[-1],'case_sha256':sha(c),'args_sha256':sha(c['args']),'expected_sha256':expected,'args_preview':value_preview(c['args']),'expected_preview':value_preview(c['expected']),'results':results})
    elif ws.kind=='relationship':
        for c in ws.impl.policy.objects:
            for case in c['cases']:
                expected=sha(case['expected']);rs=[]
                for p,s in zip(pins,snaps):
                    found=[r for r in s['gate']['observed']if r['constraint_id']==c['id']and r['case']==case['id']]
                    need(len(found)==1 and found[0]['expected_sha']==found[0]['actual_sha']==expected and found[0]['passed']is True,'E_PIN','stored relationship case differs')
                    rs.append({'program_revision':p['revision'],'stored_gate_sha256':sha(s['gate']),'actual_sha256':found[0]['actual_sha'],'status':'stored_case_matched_expected_not_rerun'})
                out.append({'kind':'approved_case','constraint_id':c['id'],'case_id':case['id'],'root':c['root'],'policy_sha256':ids[-1],'case_sha256':sha(case),'expected_sha256':expected,'args_preview':value_preview(case.get('args')),'expected_preview':value_preview(case['expected']),'results':rs})
    elif ws.kind=='flat':
        for c in ws.impl.policy.doc['cases']:
            expected=sha(c['expected']);rs=[]
            for p,s in zip(pins,snaps):
                found=[r for r in s['gate']['cases']if r['id']==c['id']]
                need(len(found)==1 and found[0]['expected_sha256']==found[0]['actual_sha256']==expected,'E_PIN','stored flat case differs')
                rs.append({'program_revision':p['revision'],'stored_gate_sha256':sha(s['gate']),'actual_sha256':found[0]['actual_sha256'],'status':'stored_case_matched_expected_not_rerun'})
            out.append({'kind':'approved_case','case_id':c['id'],'root':c['entry'],'policy_sha256':ids[-1],'case_sha256':sha(c),'expected_sha256':expected,'args_preview':value_preview(c['args']),'expected_preview':value_preview(c['expected']),'results':rs})
        # Preserve the separately approved ordinary rule evidence, not treating
        # finite cases as proof of arbitrary inputs. Keep only identity/status.
        by_rule={}
        for p,s in zip(pins,snaps):
            for row in s['gate'].get('approval_impact',{}).get('rows',[]):
                by_rule.setdefault(row['constraint_id'],[]).append({'program_revision':p['revision'],'status':row['status'],'original_rule_sha256':row.get('original_rule_sha256'),'candidate_rule_sha256':row.get('candidate_rule_sha256')})
        for key,rows in sorted(by_rule.items()):out.append({'kind':'ordinary_rule_approval','constraint_id':key,'policy_sha256':ids[-1],'results':rows})
    return out,ids

def guard_comparison(guard,target,source,defs,origins,rr,coverage):
    changed=[]
    for q,h in sorted(guard['definitions'].items()):
        actual=defs.get(q,{}).get('fingerprint')
        if actual!=h:changed.append({'definition_id':q,'expected_before_sha256':h,'actual_sha256':actual})
    sites=None
    if rr is not None:
        sites=sorted([{'owner':r['owner'],'route':rel_route(r,origins),'node_sha':r['node_fingerprint'],'port_order':r['port_order']}for r in rr if r['relation']=='call'and r['target']==target],key=canon)
    missing=None if sites is None else [x for x in guard['direct_sites']if x not in sites]
    added=None if sites is None else [x for x in sites if x not in guard['direct_sites']]
    unknown=rr is None or bool(coverage.get('unresolved_dynamic_invokes')or coverage.get('unresolved_static_targets'))or (rr is not None and any(r['target']==target and r['relation']!='call'for r in rr))
    status='would_block_touched_definition_changed'if changed else 'would_block_known_call_route_changed'if sites is not None and sites!=guard['direct_sites'] else 'unknown_unresolved_reference_guard'if unknown else 'known_source_guard_matches_not_commit_permission'
    return {'status':status,'changed_touched_definitions':changed,'expected_direct_site_count':len(guard['direct_sites']),
        'actual_direct_site_count':len(sites)if sites is not None else None,'missing_or_changed_site_count':len(missing)if missing is not None else None,
        'added_or_changed_site_count':len(added)if added is not None else None,'unknown_references':unknown}

def conflict_rows(ws,pins,snaps,ds,os,rs,cov,transitions,compact_guard,*,compare_guard=None):
    rows=[]
    if compare_guard is None:
        def compare_guard(g,target,source,defs,origins,refs,coverage,pin):
            return guard_comparison(g,target,source,defs,origins,refs,coverage)
    if ws.kind!='compact':return rows,'no_compact_guard_in_this_authority_profile'
    for i,t in enumerate(transitions,1):
        if t['status']!='stored_edit_verified_against_adjacent_source':continue
        e=snaps[i]['gate']['edit'];g=compact_guard(prop(snaps[i-1]),e);rebase=snaps[i]['gate'].get('compact_delta')
        if rebase:need(rebase['guard']==g and rebase['applied_revision']==pins[i-1]['revision'] and rebase['latest_source_sha256']==pins[i-1]['source_sha256'],'E_PIN','recorded compact guard differs from actual applied-base source')
        base_rev=rebase['base_revision']if rebase else pins[i-1]['revision']
        if rebase and any(p['revision']==base_rev for p in pins):
            base_index=next(j for j,p in enumerate(pins)if p['revision']==base_rev)
            need(rebase['base_source_sha256']==pins[base_index]['source_sha256'],'E_PIN','original compact proposal source pin differs')
            proof=compare_guard(g,e['target'],prop(snaps[base_index]),ds[base_index],os[base_index],rs[base_index],cov[base_index],pins[base_index])
            need(proof['status']=='known_source_guard_matches_not_commit_permission','E_PIN','recorded original guard no longer matches stored original source')
        for j,p in enumerate(pins):
            if p['revision']<base_rev:continue
            proof=compare_guard(g,e['target'],prop(snaps[j]),ds[j],os[j],rs[j],cov[j],p)
            rows.append({'target':e['target'],'original_base_revision':base_rev,'applied_revision':pins[i-1]['revision'],'published_revision':pins[i]['revision'],'against_revision':p['revision'],
                'recorded_rebased_disjoint':rebase['rebased_disjoint']if rebase else False,'stored_preview_token':rebase.get('preview_token')if rebase else None,
                'guard_sha256':sha(g),'touched_definition_count':len(g['definitions']),'historical_publication':'stored_success_not_rerun',
                'guard_check':proof,'scope':'read_only_precondition_explanation_not_new_preview_or_commit'})
    return rows,'stored_compact_guard_comparison_only_not_full_candidate_validation'

def query(ws,program,source,req,*,historical=False,compact_guard=None):
    need(ws is not None,'E_SCOPE','version changes require one existing workspace authority')
    need(isinstance(req,dict)and set(req)<={'relation','base','via','select','section','offset','limit','max_bytes','expected_source_sha256','impact_engine','guard_engine'} and {'relation','base'}<=set(req),'E_QUERY','invalid change query fields')
    section=req.get('section','definitions');off=req.get('offset',0);limit=req.get('limit',20);cap=req.get('max_bytes',32768);select=req.get('select')
    need(section in SECTIONS and type(off)is int and off>=0 and type(limit)is int and 1<=limit<=100 and type(cap)is int and 4096<=cap<=65536 and (select is None or isinstance(select,str)and 0<len(select)<=512),'E_QUERY','invalid change query page')
    impact_engine=req.get('impact_engine','python');need(isinstance(impact_engine,str)and impact_engine in ('python','bind','bind-typed','bind-map') and ('impact_engine' not in req or section=='impact'),'E_QUERY','impact_engine requires impact section and exact known engine')
    guard_engine=req.get('guard_engine','python');need(isinstance(guard_engine,str)and guard_engine in ('python','bind-typed') and ('guard_engine' not in req or section=='conflicts'),'E_QUERY','guard_engine requires conflicts section and exact known engine')
    expected=req.get('expected_source_sha256');need((off==0 or expected is not None)and(expected is None or expected==program['source_sha256']),'E_STALE','change page needs exact target source pin')
    via=req.get('via',[]);need(isinstance(via,list)and len(via)<=6,'E_RESOURCE','bounded compare chain (max six intermediate pins)')
    pins=[req['base'],*via,program]
    need(all(isinstance(p,dict)and type(p.get('revision'))is int for p in pins)and all(a['revision']<b['revision']for a,b in zip(pins,pins[1:])),'E_PIN','comparison pins must be strictly chronological within one authority')
    snaps=[];size=0
    for i,p in enumerate(pins):
        s=checked_snapshot(ws,p,program,current=i==len(pins)-1,historical=historical);size+=len(canon(s));need(size<=MAX_HISTORY_BYTES,'E_RESOURCE','history projection input exceeds byte bound; compare adjacent versions');snaps.append(s)
    need(sha(source)==program['source_sha256'],'E_PIN','selected source pin differs')
    ds=[];os=[];rs=[];cov=[]
    for s in snaps:
        o,d=definitions(prop(s));os.append(o);ds.append(d)
        r,c=refs(prop(s),o);rs.append(r);cov.append(c)
    dd=diff_defs(ds[0],ds[-1]);changed={x['definition_id']for x in dd};need(select is None or any(select in d for d in ds),'E_NOT_FOUND','definition absent from all compared revisions')
    migrations=[];trans=[]
    for i in range(1,len(snaps)):
        m,t=source_migrations(snaps[i-1],snaps[i],pins[i-1],pins[i],ds[i-1],ds[i])
        pair=diff_defs(ds[i-1],ds[i])
        t.update(source_difference_definitions=len(pair),source_signature_changes=sum(r['signature_changed']for r in pair),source_changed_def_ids=[r['definition_id']for r in pair[:20]],source_changed_def_ids_omitted=max(0,len(pair)-20))
        if t.get('compact_rebase',{}).get('recorded_rebased_disjoint'):
            rb=t['compact_rebase'];prior=next((j for j,p in enumerate(pins[:i])if p['revision']==rb['original_base_revision']),None)
            if prior is not None:
                earlier=diff_defs(ds[prior],ds[i-1]);untouched_prior=sorted(r['definition_id']for r in earlier if r['definition_id'] in ds[i-1] and r['definition_id'] in ds[i] and ds[i-1][r['definition_id']]['fingerprint']==ds[i][r['definition_id']]['fingerprint'])
                rb.update(earlier_changed_count=len(earlier),earlier_preserved_count=len(untouched_prior),earlier_preserved_definitions=untouched_prior[:20],earlier_preserved_definitions_omitted=max(0,len(untouched_prior)-20))
        migrations+=m;trans.append(t)
    policy=[policy_id(s)for s in snaps]
    summary={'definition_scope':'net_base_to_target; intermediate changes listed separately','changed_definitions':len(dd),'signature_changes':sum(x['signature_changed']for x in dd),'recorded_direct_migrations':len(migrations),
        'adjacent_chain_complete':all(s.get('parent')==p['snapshot_sha256']and n['revision']==p['revision']+1 for s,p,n in zip(snaps[1:],pins,pins[1:])),
        'transitions':trans,'policy_sha256_by_revision':policy,'same_independent_policy_identity':bool(policy[0])and len(set(policy))==1,
        'approval_grade':'historical_stored_finite_gates_not_rerun_not_all_inputs_proved_not_user_approval'}
    supplemental={}
    if section=='definitions':
        rows=[r for r in dd if select is None or r['definition_id']==select]
    elif section=='migrations':
        rows=[r for r in migrations if select is None or r['owner']==select or r['target']==select]
    elif section in ('references','impact'):
        need(rs[0]is not None and rs[-1]is not None,'E_PENDING','source relation scan unsupported; impact not inferred')
        if section=='references':
            rows=[r for r in diff_refs(rs[0],rs[-1],os[0],os[-1])if select is None or r['owner']==select or any(x and x['target']==select for x in (r['before'],r['after']))]
        else:
            seeds={select}if select in changed else changed
            computation=None
            if impact_engine=='python':a=shortest_paths(rs[0],seeds,ds[0]);b=shortest_paths(rs[-1],seeds,ds[-1])
            else:
                # Ordinary Bind analysis engines are explicit; Map uses the
                # same actual read-only authority and pinned shared VM.
                comp={'bind':('bind-impact-language-next','dce17bb403fc300e9b3e1547349d140dbc3b497dd3e285f0689254ff53cb3815'),'bind-typed':('bind-impact-typed-next','1640f08258b1a8b59a45ce7c0bc4fcf744fac725a41465dffbb140478b402b21'),'bind-map':('bind-impact-map-next','7ac7e96a0d5ab764981db41f806145ceaee4048a33d5dfdab204a6f64e9a5e97')}[impact_engine]
                path=Path(__file__).resolve().parent.parent/comp[0]/'impact_runtime.py'
                need(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==comp[1],'E_ENGINE','selected exact Bind impact analysis adapter differs')
                spec=importlib.util.spec_from_file_location('bind_impact_'+impact_engine.replace('-','_'),path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
                a,ba=module.run_paths(rs[0],seeds,ds[0],pins[0],cov[0]);b,bb=module.run_paths(rs[-1],seeds,ds[-1],pins[-1],cov[-1])
                need(hashlib.sha256(path.read_bytes()).hexdigest()==comp[1]and not ba['depth_cut']and not bb['depth_cut'],'E_PENDING','bounded impact incomplete or tool changed; no inferred negative coverage')
                computation={'mode':'actual_ordinary_bind_component_no_fallback','engine':impact_engine,'before':ba,'after':bb,'adapter_sha256':comp[1]}
            rows=[{'definition_id':q,'is_changed':q in changed,'before':a.get(q),'after':b.get(q),'unobserved_is_not_unreachable':True}for q in sorted(set(a)|set(b))if select is None or select in changed or q==select]
            supplemental={'impact_scope':'one shortest explicit reverse witness per owner; not all paths/actual execution; dynamic targets not ruled out','selection_role':'changed_seed'if select in changed else 'affected_definition_filter'if select else 'all_net_changed_seeds'}
            if computation:supplemental['impact_computation']=computation
    elif section=='conditions':
        rows,_=conditions(ws,pins,snaps)
        if select:rows=[r for r in rows if r.get('root')==select or r.get('constraint_id')==select]
    else:
        guard_receipts=[];compare_guard=None;guard_component=None
        if guard_engine=='bind-typed':
            need(ws.kind=='compact','E_PENDING','typed guard comparison is admitted only for the existing compact authority profile')
            root=Path(__file__).resolve().parent.parent;path=root/'v16-large-maintenance/src/guard_runtime.py'
            expected_guard='ee5ad02a28721935b979e66e7d48fbab44170eac5c7759994d664cd23cfc6faa'
            need(path.is_file()and hashlib.sha256(path.read_bytes()).hexdigest()==expected_guard,'E_ENGINE','typed Bind guard adapter hash differs')
            spec=importlib.util.spec_from_file_location('bind_version_guard_actual',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            def compare_guard(g,target,source,defs,origins,refs,coverage,pin):
                proof,receipt=module.run_guard(g,target,source,defs,origins,refs,coverage,pin,root=root)
                guard_receipts.append(receipt);return proof
            guard_component=expected_guard
        rows,status=conflict_rows(ws,pins,snaps,ds,os,rs,cov,trans,compact_guard,compare_guard=compare_guard)
        if guard_component:
            need(hashlib.sha256(path.read_bytes()).hexdigest()==guard_component,'E_PIN','typed Bind guard adapter changed during compare')
        if select:rows=[r for r in rows if r['target']==select or any(x['definition_id']==select for x in r['guard_check']['changed_touched_definitions'])]
        for r in rows:
            g=r['guard_check'];all_changed=g['changed_touched_definitions'];shown=([x for x in all_changed if x['definition_id']==select]if select and select!=r['target'] else all_changed[:32])
            g.update(changed_touched_definition_count=len(all_changed),changed_touched_definitions=shown,changed_touched_definitions_omitted=len(all_changed)-len(shown))
        supplemental={'conflict_scope':status}
        if guard_component:
            supplemental['guard_computation']={'mode':'actual_ordinary_bind_component_no_fallback','engine':guard_engine,
               'adapter_sha256':guard_component,'receipts':guard_receipts,
               'scope':'existing actual source fingerprints/reference coverage; read-only explanation, not publication or approval'}
    out={'ok':True,'relation':'changes','mode':'read_only_version_comparison_not_new_gate','section':section,'select':select,'base':pins[0],'via':pins[1:-1],
        'target':program,'summary':summary,'analysis_identity':{'profile':'bind-read-only-version-change-v1','change_engine_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'source_relation_engine_sha256':hashlib.sha256(Path(inspect.getsourcefile(_ref_rows)).read_bytes()).hexdigest(),'compact_guard_engine_sha256':hashlib.sha256(Path(inspect.getsourcefile(compact_guard)).read_bytes()).hexdigest()if compact_guard else None},'coverage':[{'revision':p['revision'],**c}for p,c in zip(pins,cov)],**supplemental,'total':len(rows),'offset':off,'rows':[],'next_offset':None}
    need(off<=len(rows),'E_QUERY','offset beyond comparison page')
    for row in rows[off:off+limit]:
        out['rows'].append(row);n=off+len(out['rows']);out['next_offset']=n if n<len(rows)else None
        if len(canon({'ok':True,'program':program,'query':out}))+1>cap:
            out['rows'].pop();need(out['rows'],'E_RESOURCE','one comparison row exceeds max_bytes; narrow section/select')
            break
    n=off+len(out['rows']);out['next_offset']=n if n<len(rows)else None
    result={'ok':True,'program':program,'query':out};need(len(canon(result))+1<=cap,'E_RESOURCE','comparison envelope too large; narrow chain')
    return result
