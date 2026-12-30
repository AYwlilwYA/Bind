"""Retained actual typed decisions and ordinary guard links; never execute or infer."""
from collections import Counter
from experiments.object_view import need

def attempt_key(e,verdict=False):
    values=(e.get('program_revision'),e.get('root_context'),
            e.get('target_context') if verdict else e.get('context'),
            e.get('atomic_begin_step'),e.get('attempt'))
    need(all(type(v)is int and v>0 for v in values),'E_PIN','invalid actual transaction attempt identity')
    return values

def commit_index(ir,t,sites):
    regions={(r['target'],r['id']):r for r in ir.get('atomic_regions',[])}
    terminals={};dispositions={};expected={'atomic_commit':'committed','atomic_conflict':'conflict','atomic_reject':'rejected'}
    for e in t['events']:
        kind=e['kind']
        if kind=='constraint_attempt_disposition':
            key=attempt_key(e)
            region=regions.get((e.get('definition'),e.get('atomic')))
            loc=(e.get('definition'),e.get('pc'),e.get('path'))
            site=sites.get(loc)
            need(region is not None and region['end_pc']==e.get('pc') and site is not None and site['op']=='atomic_end','E_PIN','actual attempt disposition differs from checked atomic region')
            need(e.get('disposition') in ('committed','conflict','rejected','aborted'),'E_PIN','invalid actual attempt disposition')
            need(key not in dispositions,'E_PIN','duplicate actual attempt disposition')
            dispositions[key]=e
        elif kind in expected:
            key=attempt_key(e)
            need(key not in terminals,'E_PIN','multiple scheduler resolutions for same actual atomic attempt')
            if kind=='atomic_commit':
                receipt=e.get('receipt',{})
                need(receipt.get('committed') is True and receipt.get('attempts')==key[-1],'E_PIN','actual commit receipt/attempt mismatch')
            terminals[key]=e
    for key,d in dispositions.items():
        term=terminals.get(key)
        if term is not None:
            need(d['seq']>term['seq'] and d['disposition']==expected[term['kind']],'E_PIN','VM attempt disposition contradicts actual scheduler resolution')
    return regions,terminals,dispositions

def observe(ir,t):
    profile=t.get('typed_decision_profile')=='retained_match_attempt_events_v1'
    complete=profile and t['event_stream_complete'] and not t['projection_failures']
    fby={f['id']:f for f in ir['functions']}
    sites={(f['id'],i['pc'],i['path']):i for f in ir['functions'] for i in f['code']}
    expected={}
    for k,i in sites.items():
        if i['op']=='match':
            expected[k]=('match',{a['case']:a['target_pc'] for a in i['arms']})
        elif i['op']=='prim' and 'attempt' in i:
            expected[k]=('attempt',{c:i['pc']+1 for c in i['attempt']['result']['sum']})
    counts=Counter();acts={};guards=[]
    constraints={c['id']:c for c in ir.get('constraints',[])}
    regions,terminals,dispositions=commit_index(ir,t,sites)
    for e in t['events']:
        kind=e['kind']
        if kind not in ('activation','match','attempt','constraint_verdict'):continue
        need(e.get('program_revision')==t['program_revision'],'E_PIN','typed event revision differs')
        k=(e['definition'],e.get('pc'),e.get('path'));ctx=(e['root_context'],e['context'])
        if kind=='activation':
            need(e['definition'] in fby and ctx not in acts,'E_PIN','activation definition/context differs')
            acts[ctx]=e
            cs=e.get('callsite')
            if cs:
                site=sites.get((cs['definition'],cs['pc'],cs['path']))
                need(site is not None and site['op']==cs['kind'],'E_PIN','activation callsite differs')
                if site['op'] in ('call','spawn'):
                    need(ir['functions'][site['a']]['id']==e['definition'],'E_PIN','activation target differs')
            continue
        if kind in ('match','attempt'):
            need(k in expected and expected[k][0]==kind and e.get('case') in expected[k][1] and expected[k][1][e['case']]==e.get('successor_pc'),'E_PIN','typed decision differs from checked case/site')
            a=acts.get(ctx)
            if a is not None:need(a['definition']==e['definition'],'E_PIN','typed decision context differs')
            else:need(not t['event_stream_complete'] or t['projection_failures'],'E_PIN','complete trace missing typed decision activation')
            counts[k,e['case']]+=1
            continue
        c=constraints.get(e.get('constraint'))
        need(c is not None and c['revision']==e.get('constraint_revision') and c['boundary']==e.get('boundary') and c['predicate']==e['definition'],'E_PIN','constraint verdict differs from checked relation')
        a=acts.get(ctx);target=acts.get((e['root_context'],e['target_context']))
        if a is None or target is None:status='unknown_activation_not_retained'
        else:
            need(a.get('origin')=='constraint' and a.get('constraint')==c['id'] and a.get('parent_context')==e['target_context'] and a['definition']==c['predicate'] and target['definition']==c['target'],'E_PIN','constraint activation/subject relation differs')
            status='observed_checked_relation'
        publication={}
        if c['boundary']=='commit':
            key=attempt_key(e,True)
            need(e.get('publication')=='pending','E_PIN','commit predicate trace must be provisional')
            region=regions.get((c['target'],c.get('atomic')))
            need(region is not None,'E_PIN','checked commit relation has no stable atomic region')
            term=terminals.get(key);d=dispositions.get(key)
            publication={'atomic':region['id'],'atomic_begin_step':key[-2],'attempt':key[-1],
                'predicate_publication_scope':'provisional_attempt_verdict','publication_status':'unknown_attempt_resolution_not_retained'}
            if d is not None:
                need(d['seq']>e['seq'] and d['definition']==c['target'] and d['atomic']==region['id'] and d['pc']==region['end_pc'],'E_PIN','actual disposition does not resolve this observed checked guard')
                publication.update(disposition=d['disposition'],disposition_seq=d['seq'],disposition_pc=d['pc'],disposition_path=d['path'])
            if term is not None:
                need(term['seq']>e['seq'],'E_PIN','scheduler resolved attempt before observed guard verdict')
                if term['kind']=='atomic_commit':
                    need(e['status']=='passed','E_PIN','actual commit conflicts with observed nonpassing predicate')
                    receipt=term['receipt']
                    # Bounded version outline; do not infer unlisted cells.
                    for name,allowed in (('reads',set(region['reads'])|set(region['writes'])),('writes',set(region['writes']))):
                        v=receipt[name];need(set(v['versions'])<=allowed and len(v['versions'])<=v['count'] and v['complete']==(len(v['versions'])==v['count']),'E_PIN','actual commit version outline exceeds checked footprint or count')
                publication.update(resolution_kind=term['kind'],resolution_seq=term['seq'])
            if d is not None and term is not None and status=='observed_checked_relation':
                publication['publication_status']={'committed':'observed_committed','conflict':'observed_conflict_not_publication','rejected':'observed_validated_rejection'}[d['disposition']]
            elif d is not None and d['disposition']=='aborted' and term is None:
                publication['publication_status']='observed_attempt_aborted_not_publication'
            # Missing disposition/terminal or activation is deliberately
            # unknown; predicate true alone never publishes the state.
        guards.append({'constraint_id':c['id'],'constraint_revision':c['revision'],'boundary':c['boundary'],'target':c['target'],'predicate':c['predicate'],'actual_status':status,'verdict':e['status'],'code':e.get('code'),'root_context':e['root_context'],'target_context':e['target_context'],'predicate_context':e['context'],'seq':e['seq'],'step':e['step'],'path':e.get('path'),'pc':e.get('pc'),**publication})
    labels={};rows=[]
    for k,(kind,cases) in sorted(expected.items()):
        for case,successor in sorted(cases.items()):
            n=counts[k,case]
            row={'definition':k[0],'pc':k[1],'path':k[2],'case':case,'kind':kind,'successor_pc':successor,'count':n,'count_quality':'complete_retained_decisions' if complete else 'retained_events_lower_bound','actual_status':'observed' if n else 'unobserved_in_this_run' if complete else 'unknown_in_partial_trace'}
            rows.append(row)
            if kind=='match':labels[(*k,case)]={x:row[x] for x in ('count','count_quality','actual_status')}
    return {'decision_profile':'runtime_reported' if profile else 'not_in_runtime_profile','typed_decision_coverage_complete':bool(not expected or complete),'typed_decisions':rows,'constraint_observations':guards,'constraint_scope':('retained checked activation links; commit verdict provisional until exact actual attempt resolution and disposition; missing evidence remains unknown' if any(c['boundary']=='commit' for c in constraints.values()) else 'retained checked activation links only; absence is not a passed rule, predicate verdict is not atomic commit')},labels
