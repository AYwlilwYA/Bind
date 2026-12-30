"""Finite single data-edge repair, using actual checked program runs only.

Every alternative is caller-authorized and anchored to an exact current leaf.
Never changes authority, commits, or extrapolates unseen inputs.
"""
import copy, os, tempfile
from pathlib import Path
from experiments.object_view import need, canon, sha, locate, at, semantic_nodes
from comparison_repair import CORE_SHA, core_json, finite_domain, exact_goal, file_pin, raw
import flow_evidence, flow_view, flow_trace
from goal_alignment_view import pinned_file
from finite_exploration import target_case

def candidates(source, sites):
    need(type(sites)is list and 1<=len(sites)<=8,'E_SCOPE','one to eight explicitly anchored repair sites required')
    origins=locate(source); seen=set()
    yield 'original',source,None
    count=0
    for site in sites:
        need(type(site)is dict and set(site)=={'definition_id','relative_path','node_sha256','alternatives'},'E_SCOPE','exact leaf site and explicit choices required')
        rel=site['relative_path'];oid=site['definition_id']
        need(type(rel)is list and 1<=len(rel)<=32 and all(type(x) in (str,int) for x in rel) and type(oid)is str,'E_SCOPE','bad leaf locator')
        o=origins.get(oid);need(o and o['section']=='defs','E_SCOPE','unknown definition')
        path=o['path']+rel;key=tuple(path)
        need(key not in seen,'E_SCOPE','duplicate site');seen.add(key)
        found=[n for p,k,n in semantic_nodes(at(source,o['path']),strict=True) if p==tuple(rel) and k=='expr']
        need(len(found)==1 and sha(found[0])==site['node_sha256'],'E_STALE','exact leaf changed')
        node=found[0]
        need(node.get('op')=='ref' and set(node)=={'op','id'} or node.get('op')=='const' and set(node)=={'op','value'} and type(node['value']) is int,'E_SCOPE','only local ref or integer constant leaf')
        field='id' if node['op']=='ref' else 'value'
        choices=site['alternatives']
        need(type(choices)is list and 1<=len(choices)<=4 and all(type(x)is type(node[field]) and (field=='id' and 1<=len(x)<=128 or field=='value' and -(1<<63)<=x<(1<<63)) for x in choices),'E_SCOPE','bounded same-kind leaf alternatives required')
        need(len(set(choices))==len(choices) and node[field] not in choices,'E_SCOPE','duplicate or unchanged alternative')
        for x in choices:
            count+=1;need(count<=8,'E_RESOURCE','eight single edits maximum')
            s=copy.deepcopy(source);at(s,path)[field]=x
            yield 'edit-'+str(count),s,{'site':site,'replacement':{**node,field:x}}

def invoke(a,program,source,req,read_json):
    need(a.source is not None and a.phase=='diagnose' and not any((a.historical,a.repair_roles,a.connection_gate,a.candidate_output,a.observed_flow,a.prior_recovery_proof)),'E_SCOPE','immutable file diagnosis only')
    need(set(req)=={'op','sites','domain'},'E_SCOPE','explicit leaf repair and finite domain required')
    need(a.preview_core and a.preview_core_sha256==CORE_SHA and raw(a.preview_core)==CORE_SHA and a.preview_evidence_output and not os.path.lexists(a.preview_evidence_output),'E_PIN','exact core and NEW evidence directory required')
    need(len(canon(source))<=256*1024,'E_RESOURCE','bounded source')
    d=req['domain'];need(type(d)is dict and set(d)=={'path','sha256'},'E_SCOPE','exact domain required')
    doc=pinned_file(Path(d['path']),d['sha256'],read_json,max_bytes=256*1024)
    alignment,_,_,causal,sim,pins=flow_evidence.components()
    entry,cases,_=finite_domain(doc,sim)
    goal,tp=flow_evidence.target_object(a,read_json);need(goal is not None and tp is not None,'E_PIN','independent approved goal view required')
    exact_goal(goal,entry,cases)
    edits=list(candidates(source,req['sites']))
    need(len(edits)*len(cases)<=96,'E_RESOURCE','96 complete actual runs maximum')
    files={'request.json':req,'independent-target.json':goal,'exact-domain.json':doc};rows=[]
    for name,s,edit in edits:
        sp=file_pin(s);row={'id':name,'edit':edit,'program':sp,'status':'unknown','cases':[]}
        files[name+'-source.json']=s
        with tempfile.TemporaryDirectory(prefix='bind-value-repair-') as td:
            p=Path(td)/'source.json';p.write_bytes(canon(s))
            tr=core_json(a.preview_core,['translate',str(p),'--expect-source-sha',sha(s)])
            files[name+'-translate.json']=tr
            if tr['exit'] or not tr['actual'].get('ok'):
                # A resource or transport failure is not a proof of an invalid leaf.
                failure=tr['actual']
                row['status']='compile_rejected' if tr['exit'] and failure.get('ok') is False and failure.get('source_sha256')==sha(s) and failure.get('code') in ('E_REF','E_TYPE') else 'unknown'
                rows.append(row);continue
            t=tr['actual'];ir=t['ir'];need(t['source_sha256']==sha(s) and sha(ir)==t['checked_ir_sha256'],'E_PIN','actual compiler identity mismatch')
            ip=Path(td)/'ir.json';ip.write_bytes(canon(ir));c=core_json(a.preview_core,['check-ir',str(ip),'--expect-ir-sha',sha(ir),'--revision','1'])
            files[name+'-check-ir.json']=c;files[name+'-ir.json']=ir
            if c['exit'] or not c['actual'].get('ok'):
                row['status']='unknown';rows.append(row);continue
            need(c['actual']['checked_ir_sha256']==sha(ir)==c['actual']['checked_ir_raw_sha256'],'E_PIN','checked IR identity mismatch')
            chk={'program':sp,'checked_ir_sha256':sha(ir),'checked_ir_raw_sha256':sha(ir),'resolved_graph_sha256':t.get('resolved_graph_sha256'),'scope_root_def_id':ir['functions'][ir['entry']]['id'],'compiler_sha256':CORE_SHA,'checker_sha256':CORE_SHA}
            graph=flow_view.derive(s,ir,sp,chk,None,'full');files[name+'-flow.json']=graph
            lock={'core_sha256':CORE_SHA,'raw_program_sha256':raw(p),'kind':'source','expected_canonical_sha256':sha(s),'revision':1,'authority':None}
            for i,(cid,case) in enumerate(cases):
                rr=sim.run_case(a.preview_core,p,lock,entry,case);j=sim.journal_for(lock,entry,cid,case,rr)
                prefix=name+'-case-'+str(i);files[prefix+'-journal.json']=j
                actual=rr.get('actual') or {};status='unknown'
                if rr.get('trace_available') and actual.get('status')=='returned':
                    need(actual['checked_ir_sha256']==sha(ir),'E_PIN','actual run identity mismatch')
                    ov=flow_trace.overlay(graph,ir,j)
                    if ov['coverage_complete'] and ov['event_stream_complete']:
                        target,detail=target_case(goal,entry,j,alignment,graph,causal,tp);status=target['status'];files[prefix+'-target.json']=detail
                row['cases'].append({'id':cid,'status':status,'journal_sha256':j['journal_sha256']})
            statuses=[x['status'] for x in row['cases']]
            if all(x=='observed_match' for x in statuses):row['status']='all_match'
            elif all(x in ('observed_match','conflict') for x in statuses) and 'conflict' in statuses:row['status']='conflict'
        rows.append(row)
    wins=[r for r in rows[1:] if r['status']=='all_match']
    ok=rows[0]['status']=='conflict' and len(wins)==1 and all(r['status'] in ('all_match','conflict','compile_rejected') for r in rows)
    result={'schema':'bind.finite-leaf-repair-v1','status':'unique_actual_finite_leaf_candidate_not_committable' if ok else 'E_PENDING','program':program,'approved_goal_pin':tp,'approved_target_sha256':sha(goal),'candidates':rows,'case_count':len(cases),'proposal':wins[0] if ok else None,'publication':'not_published','global_completeness':False,'scope':'single authorized literal or ref leaf replacements; complete actual finite independent value cases only, not semantic intent or arbitrary repairs'}
    need(raw(a.preview_core)==CORE_SHA and raw(Path(d['path']))==d['sha256'] and flow_evidence.verify_components()==pins,'E_PIN','engine/domain changed')
    g2,tp2=flow_evidence.target_object(a,read_json);need(g2==goal and tp2==tp,'E_PIN','goal changed during diagnosis')
    scope=flow_evidence.emit_dir(a.preview_evidence_output,files,[],result)
    return {'ok':ok,'program':program,'diagnosis':result,'manifest_sha256':scope['manifest_sha256'],'publication':'not_published',**({'code':'E_PENDING'} if not ok else {})},0 if ok else 1
