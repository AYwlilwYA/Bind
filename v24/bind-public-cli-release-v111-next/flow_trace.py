"""Overlay actual dispatch/branch-count evidence on the admitted static flow.
No execution, prediction, or reconstruction from trace. Counts are conditional
on one observed run. A transport-pinned receipt is not independently rerun.
"""
from collections import Counter
import copy,re
from experiments.object_view import need,canon,sha


def overlay(graph,ir,receipt):
    need(isinstance(receipt,dict),'E_PIN','trace receipt object required')
    native_meta=None
    if receipt.get('schema')=='bind.native-artifact-observation-v1':
        import native_observation
        pin,actual,args_sha,engine,native_meta=native_observation.unpack(receipt,graph,ir)
    elif 'program_pin' in receipt and 'actual' in receipt:
        pin=receipt['program_pin'];actual=receipt['actual'];args_sha=receipt.get('args_sha256');engine=None
    elif 'program' in receipt and 'core' in receipt:
        pin=receipt['program'];actual=receipt['core'];args_sha=receipt.get('args_sha256');engine=receipt.get('engine',{}).get('sha256')
    else:
        lock=receipt.get('lock',{});pin=(lock.get('authority')or{}).get('program_pin');actual=receipt.get('result',{}).get('actual');args_sha=receipt.get('args_sha256');engine=lock.get('core_sha256')
        if pin is None and graph['program']['store_id'] is None and lock.get('kind')=='source' and lock.get('expected_canonical_sha256')==graph['program']['source_sha256'] and isinstance(actual,dict) and actual.get('source_sha256')==graph['program']['source_sha256']:
            pin=graph['program'] # exact immutable file-view identity, not store authority
    need(canon(pin)==canon(graph['program']),'E_PIN','trace receipt ProgramPin mismatch')
    need(isinstance(args_sha,str) and re.fullmatch(r'[0-9a-f]{64}',args_sha),'E_PIN','trace input digest missing')
    for value in (receipt.get('input'),receipt.get('args')):
        if value is not None:
            # Sim journals store the complete scenario input (args + other
            # scheduling inputs); validate named args when present.
            if isinstance(value,dict) and 'args' in value:need(sha(value['args'])==args_sha,'E_PIN','trace argument digest differs')
    need(isinstance(actual,dict),'E_PIN','actual core receipt missing')
    t=actual.get('trace')
    need(isinstance(t,dict) and t.get('schema')=='bind.actual-flow-trace-v1','E_PIN','actual trace schema missing')
    identity=t.get('program',{});checked=graph['checked'];program=graph['program']
    need(identity.get('checked_ir_sha256')==actual.get('checked_ir_sha256')==checked['checked_ir_sha256'],'E_PIN','trace checked canonical IR digest mismatch')
    raw=identity.get('checked_ir_raw_sha256')
    need(raw==actual.get('checked_ir_raw_sha256'),'E_PIN','trace raw checked transport identity differs')
    # Direct source run has no persisted IR input bytes: compare its actual
    # canonical lowered digest and source identity, not an invented raw hash.
    if program['store_id'] is not None or raw is not None:
        need(raw==checked['checked_ir_raw_sha256'],'E_PIN','trace checked raw IR digest mismatch')
    need(identity.get('entry')==actual.get('entry') and identity.get('revision')==actual.get('revision')==t.get('program_revision'), 'E_PIN','trace run metadata mismatch')
    if native_meta is not None:
        # Native input is the exact checked artifact rather than source bytes.
        # Source identity was independently checked against the build manifest;
        # do not manufacture a source hash inside the actual execution receipt.
        need(t.get('scope')=='native_actual_shared_gate_dispatch','E_PIN','native observation scope differs')
    else:
        need(t.get('scope')!='native_actual_shared_gate_dispatch','E_PIN','native trace requires exact artifact/manifest observation envelope')
        if program['store_id'] is not None:
            need(type(actual['revision']) is int and actual['revision']==program['revision'],'E_PIN','trace runtime revision differs from authority')
        else:
            need(identity.get('source_sha256')==actual.get('source_sha256')==program['source_sha256'],'E_PIN','trace source identity differs')
    def count(v):
        need(type(v) is int and v>=0,'E_PIN','invalid trace count');return v
    need(count(t.get('program_identity_mismatches'))==0,'E_PIN','trace contains different Program identity')
    dropped=count(t.get('coverage_dropped'));projection=count(t.get('projection_failures'))
    total=count(t.get('total_events'));omitted=count(t.get('omitted_events'));sites=count(t.get('branch_sites'));skipped=count(t.get('branch_sites_omitted'))
    complete=t.get('coverage_complete');stream_complete=t.get('event_stream_complete')
    need(type(complete) is bool and type(stream_complete) is bool and (not complete or not(dropped or skipped)),'E_PIN','trace completeness inconsistent')
    rows=t.get('branches');events=t.get('events')
    need(isinstance(rows,list) and isinstance(events,list) and len(rows)+skipped==sites and total==len(events)+omitted and stream_complete==(omitted==0),'E_PIN','trace count/stream length mismatch')
    # Verify every branch summary and the stored branch event prefix against
    # the exact independently admitted IR, including unexpanded definitions.
    branches={(f['id'],i['pc'],i['path']):(i['pc']+1,i['a']) for f in ir['functions'] for i in f['code'] if i['op']=='jump_false'}
    need(sites==len(branches),'E_PIN','trace branch scope differs from checked IR')
    need(actual['entry'] in {f['id']for f in ir['functions']},'E_PIN','trace entry outside checked root')
    seen={};observed=Counter()
    for row in rows:
        k=(row['definition'],row['pc'],row['path']);need(k in branches and k not in seen,'E_PIN','trace branch locator differs')
        need((row['true_successor_pc'],row['false_successor_pc'])==branches[k],'E_PIN','trace branch successor differs')
        a,b=count(row['true_count']),count(row['false_count'])
        expected='observed_both' if a and b else 'observed_true_only' if a else 'observed_false_only' if b else 'not_observed'
        need(row['status']==expected,'E_PIN','trace branch status/count mismatch')
        seen[k]=(a,b)
    last=0
    for event in events:
        seq=count(event['seq']);need(seq>last,'E_PIN','trace event sequence non-increasing');last=seq
        if 'program_revision' in event:need(event['program_revision']==t['program_revision'],'E_PIN','event revision differs')
        if event['kind']!='branch':continue
        need(event.get('program_revision')==t['program_revision'],'E_PIN','actual branch revision missing or differs')
        k=(event['definition'],event['pc'],event['path']);v=event['condition']
        need(type(v) is bool and k in branches and event['successor_pc']==branches[k][0 if v else 1],'E_PIN','trace event disagrees with actual CFG edge')
        observed[(k,v)]+=1
    for k,(a,b) in seen.items():
        if complete:
            need(observed[k,True]<=a and observed[k,False]<=b,'E_PIN','stored events disagree with coverage summary')
            if stream_complete:need(observed[k,True]==a and observed[k,False]==b,'E_PIN','complete trace disagrees with coverage summary')
    for field,seen_sites in (('observed_sites',sum(1 for a,b in seen.values() if a or b)),('both_outcomes_sites',sum(1 for a,b in seen.values() if a and b))):
        need(seen_sites<=count(t.get(field))<=seen_sites+skipped,'E_PIN','trace site totals mismatch')
    labels={}
    for e in graph['edges']:
        if e['kind']!='control' or e['role'] not in ('branch_true','branch_false'):continue
        g=e['guard'];k=(g['def_id'],g['pc'],g['path']);cond=g['condition']=='true'
        if k in seen:
            n=seen[k][0 if cond else 1]
            quality='complete_run_coverage_summary' if complete else 'partial_run_coverage_summary'
        else:
            n=observed[k,cond];quality='stored_events_only'
        labels[(*k,g['condition'])]={'actual_status':'observed' if n else 'unobserved_in_this_run' if complete and k in seen else 'unknown_in_partial_trace',
            'count':n,'count_quality':quality}
    typed={}
    if ir['schema']==5:
        from schema5_trace_view import observe
        typed,match_labels=observe(ir,t);labels.update(match_labels)
    return {**typed,**({'native_artifact':native_meta}if native_meta is not None else {}),
        'grade':'pinned_external_native_artifact_trace_not_rerun'if native_meta is not None else'pinned_external_actual_trace_receipt_not_rerun','receipt_sha256':sha(receipt),
        'trace_sha256':sha(t),'run_entry':actual['entry'],'args_sha256':args_sha,'runtime_revision':actual['revision'],
        'runtime_core_sha256':engine,'coverage_complete':complete,'event_stream_complete':stream_complete,
        'total_events':total,'stored_events':len(events),'omitted_events':omitted,'coverage_dropped':dropped,
        'projection_failures':projection,'edge_annotations':labels}


def apply_page(page,graph,ov,cap,branch=None):
    out=copy.deepcopy(page);labels=ov['edge_annotations']
    out['actual_trace']={k:v for k,v in ov.items() if k!='edge_annotations'}
    out['actual_trace']['scope_matching_branch_analysis']=bool(branch and branch['scope']=='explicit_input_assumptions' and branch['assumptions'].get('args_sha256')==ov['args_sha256'] and branch['assumptions'].get('entry')==ov['run_entry'])
    out['actual_trace']['meaning']='one actual recorded run; unobserved is not impossible; no static path pruning'
    out['actual_trace']['observed_edges']=sum(x['actual_status']=='observed'for x in labels.values())
    out['actual_trace']['unobserved_edges']=sum(x['actual_status']=='unobserved_in_this_run'for x in labels.values())
    def annot(e):
        g=e.get('guard')
        if g and e.get('role') in ('branch_true','branch_false','match_case'):
            a=labels.get((g['def_id'],g['pc'],g['path'],g['condition']))
            if a:e['actual_trace']=a
    for e in out.get('rows',[]):
        if isinstance(e,dict):annot(e)
    for b in out.get('outline',{}).get('rows',[]):
        for e in b['normal_paths']:annot(e)
    need(len(canon(out))+1<=cap,'E_RESOURCE','flow page plus trace annotations exceeds max_bytes; smaller page or increase max_bytes')
    return out
