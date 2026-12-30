"""Read-only UI projection of the actual finite interaction collection.
All journals are pinned by the existing Workbench's manifest/member checks.
Recompute the original four-control evidence; derive actual causal links
only via the existing evidence engine. No new execution or goal authority.
"""
from experiments.object_view import Error as ComponentError
import copy
import flow_evidence,guided_interactions,flow_trace

def project(w,directory,m,table,files,pin,grade,target_pin):
    u=w.u;need=w.need
    summary=files['exploration.json'];search=files['interaction-search.json'];graph=files['flow.json'];checked=summary['checked_ir_sha256']
    need(summary==m['summary'] and summary.get('schema')=='bind.actual-finite-exploration-v1'
         and search.get('schema')=='bind.bounded-interaction-search-v1'
         and summary.get('interaction_search',{}).get('sha256')==u.digest(search)
         and graph['program']==search['program']==pin
         and graph['checked']['checked_ir_sha256']==search['checked_ir_sha256']==checked
         and search.get('global_completeness') is False,'interaction summary, independent checked source or ProgramPin differs','E_PIN')
    need(len(summary['cases'])<=16 and len(search['groups'])<=6,'bounded interaction view','E_RESOURCE')
    nodes={n['id']:n for n in graph['nodes']}
    edges={(e['guard']['def_id'],e['guard']['pc'],e['guard']['path'],e['guard']['condition']):nodes[e['to']]['pc']
      for e in graph['edges'] if e.get('kind')=='control' and e.get('role') in ('branch_true','branch_false')}
    def loc(v):return(v['definition'],v['pc'],v['path'],v['condition'])
    def actual_case(name):
        r=table[name];return w.exact(directory/name,r['sha256'])
    alignment,report,_,causal,sim,pins=flow_evidence.components()
    need(summary.get('components')==pins,'actual exploration evidence engine identities differ','E_ENGINE')
    # Original actual workspace journals retain the exact checked IR. For
    # file views the existing journal retains source + actual checked digest;
    # its already-verified branch locators must still agree with the graph.
    ir=None
    if pin.get('store_id') is not None:
        ir=actual_case('run-input.json');need(u.digest(ir)==checked,'actual retained checked IR differs','E_PIN')
    reports={};journals={};qs=copy.deepcopy(summary['cases']);target_cases={}
    from studio_evidence import exact_frame_case
    for c in qs:
        n=c.get('file')
        if c.get('status')!='actual_traced' or n not in table:
            continue
        j=actual_case(n);journals[n]=j
        need(j['case']==c['case'] and j['entry']==summary['entry'] and j['journal_sha256']==c['journal_sha256'] and j['args_sha256']==c['args_sha256'] and j['lock']['core_sha256']==summary['engine_sha256'],'actual case identity differs','E_PIN')
        ev,_=flow_evidence.load_journal(j,u.digest(j),pin,graph['checked'],causal)
        need(ev is not None,'retained actual case journal required','E_PIN')
        a=j['result']['actual'];t=a['trace']
        need(a.get('checked_ir_sha256')==checked and t['program'].get('checked_ir_sha256')==checked and t['coverage_complete']==c['coverage_complete'] and t['event_stream_complete']==c['event_stream_complete'],'actual checked trace completeness differs','E_PIN')
        if ir is not None:
            ov=flow_trace.overlay(graph,ir,j)
            need(ov['coverage_complete']==c['coverage_complete'] and ov['event_stream_complete']==c['event_stream_complete'],'actual checked overlay differs','E_PIN')
        else:
            for b in t['branches']:
                k=(b['definition'],b['pc'],b['path'])
                need(edges.get((*k,'true'))==b['true_successor_pc'] and edges.get((*k,'false'))==b['false_successor_pc'],'retained actual branch locator differs from checked graph','E_PIN')
        # A saved target summary is never itself a new approval. Use only an
        # exact currently approved frame-case receipt, otherwise target unknown.
        tn=c.get('target_file')
        if target_pin is not None and tn in table:
            x=actual_case(tn)
            if x.get('approved_goal_pin')==target_pin and exact_frame_case(x,c,pin,checked,target_pin):
                target_cases[c['case']]=x
        # Derive causal evidence in this exact journal, not from comparing
        # timestamps or sequence numbers between independent cases.
        cr=ev.report();by={x['id']:x for x in cr['occurrences']}
        relevant={'message_origin','cancel_origin','wait_timeout_origin','event_handler_disposition','event_resume','cancel_terminal','response_disposition','buffered_message_consumed','pause_response','synchronous_call','synchronous_return','transaction_read_from','transaction_write_successor','transaction_retry','attempt_verdict_before_resolution','attempt_resolution_disposition'}
        causal_edges=[{'kind':e['kind'],'from':{k:by[e['from']][k]for k in ('id','seq','kind','context','task_context','definition','virtual_time')if k in by[e['from']]},'to':{k:by[e['to']][k]for k in ('id','seq','kind','context','task_context','definition','virtual_time')if k in by[e['to']]},'evidence':e['evidence']}for e in cr['edges'] if e['kind']in relevant]
        # Event/cancel edges before generic call order in the small UI page.
        causal_edges.sort(key=lambda e:(e['kind']in ('synchronous_call','synchronous_return','pause_response'),e['from']['seq'],e['to']['seq'],e['kind']))
        reports[c['case']]={'journal_sha256':j['journal_sha256'],'causal_report_sha256':u.digest(cr),
             'edges':causal_edges[:12],'omitted_edges':max(0,len(causal_edges)-12),'unknown_links':len(cr['unknown_links'])+cr['unlisted_unknown_links'],
             'event_stream_complete':cr['trace_event_stream_complete'],'scope':'actual happens-before observations within this journal only; absent link unknown'}
    # Recompute from raw cases to ensure that the four-control input identity,
    # actual terminal outcomes, branch differences and schedule evidence are
    # not merely unchecked counts or text claims from the summary.
    observations=guided_interactions.observations(search,journals,qs)
    need(observations==search['actual_observations'],'four actual control observation evidence differs','E_PIN')
    for c in qs:
        if c['case'] not in target_cases and c.get('target',{}).get('status')!='not_requested':
            c['target']={'status':'unknown','reason':'not attached to same exact currently approved GoalPin'}
    # Recompute goal-specific grades after the gate above; can only become
    # unknown, never claim a conflict under another approved target.
    observations=guided_interactions.observations(search,journals,qs)
    groups=[]
    for g in observations:
        need(all(loc(e)in edges for e in g.get('combination_only_actual_edges',[])),'combination edge outside checked flow','E_PIN')
        roles=[]
        for label in ('seed','a_only','b_only','combined'):
            name=g['cases'][label];r=next((x for x in qs if x['case']==name),None)
            if r is None:r={'case':name,'status':'unknown'}
            roles.append({'role':label,'case':name,'status':r.get('status'),'outcome':r.get('outcome','unknown'),'code':r.get('code'),
                          'steps':r.get('steps'),'journal_sha256':r.get('journal_sha256'),'coverage_complete':r.get('coverage_complete'),
                          'target':r.get('target',{'status':'unknown'}),'causal':reports.get(name,{'scope':'unknown, no retained causal evidence','edges':[]}),
                          'virtual_dispositions':next((x for x in g.get('actual_virtual_dispositions',[])if x['case']==name),None)})
        groups.append({'changes':g['changes'],'status':g['status'],'reason':g.get('reason'),'roles':roles,
            'actual_edges':g.get('combination_only_actual_edges',[])[:24],'actual_edges_omitted':max(0,len(g.get('combination_only_actual_edges',[]))-24),
            'combined_result_or_terminal_differs_from_all_three':g.get('combined_result_or_terminal_differs_from_all_three'),
            'combination_only_independent_target_conflict':g.get('combination_only_independent_target_conflict'),'scope':g.get('scope','unknown')})
    branches=summary['branches'];need(all(loc(r['locator'])in edges for r in branches),'branch locator outside checked flow','E_PIN')
    arranged=sorted(branches,key=lambda e:(0 if e['actual_count'] else 1,u.canonical(e['locator'])))
    brows=[{k:e.get(k)for k in ('locator','static','actual_count','finite_status','unknown_cases','observed_cases','known_zero_cases','witness')}for e in arranged[:48]]
    return {'schema':'bind.studio-interaction-view-v1','program':pin,'checked_ir_sha256':checked,'manifest_sha256':u.rawsha(directory/'manifest.json'),
        'source_grade':grade,'entry':summary['entry'],'profile':search['profile'],'status':summary['status'],
        'configured_cases':summary['configured_cases'],'executed_cases':summary['executed_cases'],'definite_complete_cases':summary['definite_complete_cases'],
        'unknown_or_unexecuted_cases':summary['unknown_or_unexecuted_cases'],'global_completeness':False,'scope':summary['scope'],
        'groups':groups,'combination_specific_groups':sum(x['status']=='observed_combination_specific'for x in groups),
        'combination_only_target_conflict_groups':sum(x['combination_only_independent_target_conflict']is True for x in groups),
        'branches':brows,'branches_omitted':max(0,len(branches)-48),'approved_goal_pin':target_pin if target_cases else None,
        'target_status':'exact_matching_case_evidence'if target_cases else'not_attached_or_unknown',
        'independent_target_counterexamples':[{**x,'first_issue_json':u.safe_text(x.get('first_issue'))}for x in summary['independent_target_counterexamples']if x.get('case')in target_cases][:16],
        'faults':summary['actual_fault_witnesses'][:16]}
