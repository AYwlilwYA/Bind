"""Generic approved runtime leaf -> exact recorded activation/return/branch
mapping. Uses existing typed outline decoder, alignment and actual causal DAG.
No naming/position guess across different streams, no new evaluator.
"""
from __future__ import annotations
import copy,hashlib
from pathlib import Path
from experiments.object_view import need,canon,sha
from goal_leaf_profile import has_profile,selector,validate_common,identity_profile,IDENTITY_PROFILE,IDENTITY_RELATIONS,ENV_KEYS
ABSENT=object() # known absent leaf of an explicitly recorded complete shape
def component_pins(extended=False):
    here=Path(__file__).resolve().parent
    names=("goal_trace_alignment.py","goal_leaf_profile.py")+(("goal_causal_leaf.py","schema5_trace_view.py") if extended else ())
    return {name:hashlib.sha256((here/name).read_bytes()).hexdigest()for name in names}

def leaf(outline,path,alignment):
    """An explicitly retained complete subtree can be read from an incomplete
    ancestor. Omitted siblings are never reconstructed."""
    v=outline
    for key in path:
        if not isinstance(v,dict) or v.get('omitted') or v.get('inspection_only'):return alignment.MISSING
        if v.get('kind')=='record' and type(key)is str:
            fields=v.get('fields',{})
            if key not in fields and v.get('complete') is True and v.get('field_count')==len(fields):return ABSENT
            v=fields.get(key,alignment.MISSING)
        elif v.get('kind')=='list' and type(key)is int and key>=0:
            if type(v.get('length'))is int and key>=v['length']:return ABSENT
            if key>=len(v.get('prefix',[])):return alignment.MISSING
            v=v['prefix'][key]
        else:return alignment.MISSING
        if v is alignment.MISSING:return v
    return alignment.decoded_outline(v)

def checked_selector(ch,graph):
    s=selector(ch);d=s['def_id'];k=s['kind']
    if k=='branch_condition':
        match=[n for n in graph['nodes']if n.get('kind')=='operation' and n.get('def_id')==d and n.get('op')=='jump_false' and n.get('path')==s['source_path']]
        if len(match)!=1:return None
        n=match[0];nodes={x['id']:x for x in graph['nodes']};successors={}
        for e in graph['edges']:
            if e.get('from')==n['id'] and e.get('role') in ('branch_true','branch_false'):
                successors[e['role']=='branch_true']=nodes[e['to']]['pc']
        return {'node':n,'successors':successors}if len(successors)==2 else None
    e=ch['endpoint'];matches=[n for n in graph['nodes']if n.get('def_id')==d and n.get('kind')==e['kind']]
    if k=='activation_input':matches=[n for n in matches if n.get('port_id',n.get('role'))==s['port_id']]
    else:matches=[n for n in matches if n.get('exit',n.get('role','value'))==s['exit']]
    return {'node':matches[0]}if len(matches)==1 else None

def align_runtime_case(target,graph,journal,actual_evidence,causal_graph,alignment,causal,*,checked_ir=None):
    extended=identity_profile(target);pins=component_pins(extended);validate_common(target);pin=graph['program'];checked=graph['checked']['checked_ir_sha256']
    actual=journal['result'].get('actual')
    base={'schema':'bind.runtime-leaf-alignment-v1','target_sha256':sha(target),'program':pin,
          'checked_ir_sha256':checked,'journal_sha256':journal['journal_sha256'],'components':pins,
          'scope':'explicit independently specified leaf selectors and actual retained events only; branch path revision-relative, not stable OpID'}
    provenance={'kind':'actual interpreted journal','program':pin,'checked_ir_sha256':checked,
                'journal_sha256':journal['journal_sha256'],'actual_core_sha256':journal['lock']['core_sha256'],'result_sha256':sha(actual.get('value'))if actual else None}
    def unknown(reason):
        observed={'status':'unknown','target_sha256':sha(target),'case_id':None,'provenance':provenance,'reason':reason}
        return observed,{**base,'status':'unknown','reason':reason,'mapped_occurrences':[],'channels':[],
                          'causal':{'status':'unknown','reason':reason,'required_relations':[]}}
    if not actual or actual.get('entry')!=target['root_def_id'] or journal['entry']!=target['root_def_id']:return unknown('actual entry is not independently specified root')
    # Old runtime leaf goals still have no virtual schedule authorization.
    if journal['input']['scheduler'] and not extended:return unknown('runtime leaf goal has no independently approved virtual environment lock')
    if extended:
        if not journal['input']['scheduler'] or checked_ir is None:return unknown('actual identity goal requires explicit virtual scheduler and checked IR')
        env={k:journal['input'][k] for k in ENV_KEYS if k in journal['input']}
        matched=[c for c in target['cases']if c['input_sha256']==journal['args_sha256'] and c.get('virtual_environment')==env]
        if len(matched)!=1:return unknown('no unique independently approved exact virtual environment/input case')
    else:matched=[c for c in target['cases']if c['input_sha256']==journal['args_sha256']]
    if len(matched)!=1:return unknown('no unique independently specified concrete input case')
    case=matched[0];events=actual_evidence.events
    need(causal_graph['run_id']==journal['journal_sha256'] and causal_graph['source_lock']==journal['lock'],'E_PIN','actual causal graph differs from journal')
    roots=[e for e in events if e['kind']=='activation' and e.get('origin')=='root' and e.get('definition')==target['root_def_id'] and e.get('parent_context') is None]
    if len(roots)!=1:return unknown('actual root activation omitted or ambiguous')
    root=roots[0]['context'];doc={'args':journal['input']['args'],'runtime':{}}
    bindings=None;metadata={}
    if extended:
        from goal_causal_leaf import Bindings
        bindings=Bindings(graph,checked_ir,journal,actual_evidence,causal_graph,root)
    if actual.get('ok') is True and actual.get('status')=='returned' and 'value'in actual:doc['result']=actual['value']
    completed=[];per_channel={};observations=[];leaf_rows={};retained_values=0
    stream_complete=actual_evidence.t['event_stream_complete'] and not actual_evidence.t.get('projection_failures',0)
    prefix=actual_evidence.prefix
    for ch in target['channels']:
        s=selector(ch);cid=ch['id']
        if s is None:
            if ch['path']and ch['path'][0] in doc:completed.append(cid)
            per_channel[cid]={'status':'ordinary_value_channel','causal_mapping':'unknown_without_explicit_runtime_leaf'}
            continue
        if s['schema']==IDENTITY_PROFILE:
            candidates,lost,node=bindings.extract(s)
            if node is None:
                per_channel[cid]={'status':'unknown','reason':'checked identity selector or actual task membership missing/ambiguous'}
                continue
            if len(candidates)>1024 or retained_values+len(candidates)>4096:
                candidates=candidates[:max(0,min(1024,4096-retained_values))];lost=True
            retained_values+=len(candidates)
            for e,x,m in candidates:metadata[cid,e['seq']]=m
            candidates=[(e,x)for e,x,_ in candidates]
            all_complete=stream_complete and not lost
            if ch['cardinality']=='one':
                if len(candidates)==1 and all_complete:doc['runtime'][cid]=candidates[0][1];completed.append(cid);leaf_rows[cid]=candidates
                elif not candidates and all_complete:completed.append(cid)
                else:per_channel[cid]={'status':'unknown','reason':'one identity leaf lacks complete unique observed occurrence','observed_prefix_count':len(candidates)};continue
            else:
                doc['runtime'][cid]=[v for _,v in candidates];leaf_rows[cid]=candidates
                if all_complete:completed.append(cid)
            per_channel[cid]={'status':'observed_complete_channel'if all_complete else 'observed_prefix_unknown_suffix',
                              'checked_node':node,'selector':s,'observed_prefix_count':len(candidates),
                              'value_projection_loss':lost,'event_stream_complete':stream_complete}
            continue
        bound=checked_selector(ch,graph)
        if not bound:
            per_channel[cid]={'status':'unknown','reason':'checked endpoint or unique revision-relative branch missing/ambiguous'}
            continue
        candidates=[];lost=False
        for e in events:
            if e.get('root_context')!=root or e.get('definition')!=s['def_id'] or e.get('program_revision')!=journal['lock']['revision']:continue
            kind=s['kind']
            if kind=='activation_input' and e['kind']=='activation':
                x=leaf(e.get('inputs',{}).get(s['port_id']),s['value_path'],alignment)
            elif kind=='return_value' and e['kind']=='return' and e.get('exit')==s['exit']:
                x=leaf(e.get('value'),s['value_path'],alignment)
            elif kind=='branch_condition' and e['kind']=='branch' and e.get('path')==s['source_path']:
                n=bound['node'];need(e['pc']==n['pc'] and type(e['condition'])is bool and e['successor_pc']==bound['successors'][e['condition']],'E_PIN','branch event does not verify against checked exact operation')
                x=e['condition']
            else:continue
            # Only contiguous observed prefix can justify positional matching.
            if e['seq']>prefix or x is alignment.MISSING:
                lost=True;break
            if x is ABSENT:continue
            if len(candidates)>=1024 or retained_values>=4096:
                lost=True;break
            candidates.append((e,x));retained_values+=1
        all_complete=stream_complete and not lost
        if ch['cardinality']=='one':
            if len(candidates)==1 and all_complete:doc['runtime'][cid]=candidates[0][1];completed.append(cid);leaf_rows[cid]=candidates
            elif len(candidates)==0 and all_complete:completed.append(cid)
            else:per_channel[cid]={'status':'unknown','reason':'one-value leaf lacks complete unique retained occurrence','observed_prefix_count':len(candidates)};continue
        else:
            doc['runtime'][cid]=[v for _,v in candidates];leaf_rows[cid]=candidates
            if all_complete:completed.append(cid)
        per_channel[cid]={'status':'observed_complete_channel'if all_complete else 'observed_prefix_unknown_suffix',
                          'checked_node':bound['node']['id'],'selector':s,'observed_prefix_count':len(candidates),
                          'value_projection_loss':lost,'event_stream_complete':stream_complete}
    observed=alignment.align_case(target,case['id'],doc,approved_target_sha256=sha(target),provenance=provenance,complete_channels=completed)
    statuses={x.get('occurrence'):x['status']for x in observed['items']if x.get('occurrence')}
    mapped={};observed_witnesses=[]
    for ch,rows in leaf_rows.items():
        expected=case['observations'][ch]
        for ex,(e,value) in zip(expected,rows):
            status=statuses.get(ex['id'],'unknown')
            meta=metadata.get((ch,e['seq']),{});anchor=meta.get('checked_anchor',{})
            witness={'target_occurrence':ex['id'],'channel':ch,'value_sha256':sha(value),'value_status':status,
                     'actual_occurrence':actual_evidence.occurrence(e),'seq':e['seq'],'context':e.get('context'),
                     'definition':anchor.get('definition',e.get('definition')),'path':anchor.get('path',e.get('path')),
                     'pc':anchor.get('pc',e.get('pc')),'kind':e['kind'],**meta}
            if 'callsite'in e:witness['callsite']=e['callsite']
            if 'exit'in e:witness['exit']=e['exit']
            if e.get('kind')=='branch':witness.update(condition=e['condition'],successor_pc=e['successor_pc'])
            observed_witnesses.append(witness)
            if status!='observed_match' or sha(value)!=ex['value_sha256']:continue
            # Existing actual finite positional observation matched. No role
            # or identity guessed from name or across different channels.
            mapped[ex['id']]=e['seq']
            observations.append(witness)
    required=[];queries=0;witness_edges=0
    identity_witness={w['target_occurrence']:w for w in observations if w.get('identity_kind')}
    for row in observed['edges']:
        kind=row['kind']
        if kind!='causal_before' and kind not in IDENTITY_RELATIONS:continue
        x=mapped.get(row['from']);y=mapped.get(row['to']);q=None
        identity_details={}
        if kind in IDENTITY_RELATIONS:
            first=identity_witness.get(row['from']);second=identity_witness.get(row['to'])
            key='event_id' if kind=='same_event' else 'attempt_key'
            if first and second:identity_details={'identity_kind':kind,'from_identity':first.get(key),'to_identity':second.get(key),'from_actual':first['actual_occurrence'],'to_actual':second['actual_occurrence']}
        if statuses.get(row['from'])=='conflict' or statuses.get(row['to'])=='conflict':status='conflict';reason='endpoint value contradicts independent target; no causal relabel'
        elif x is None or y is None:status='unknown';reason='one or both exact target occurrences unobserved, ambiguous, or incomplete'
        elif kind in IDENTITY_RELATIONS and not identity_details:status='unknown';reason='actual identity witnesses not retained'
        elif kind in IDENTITY_RELATIONS and (identity_details['from_identity'] is None or identity_details['to_identity'] is None):status='unknown';reason='actual identity omitted'
        elif kind in IDENTITY_RELATIONS and identity_details['from_identity']!=identity_details['to_identity']:
            status='conflict';reason='actual observed queue event or transaction attempt identity differs; equal observation values do not repair it'
        elif queries>=128:status='unknown';reason='causal query count bound; no unverified order conclusion'
        else:
            queries+=1;q=causal.reach(causal_graph,x,y)
            witness_size=len(q.get('witness',[]))
            if witness_edges+witness_size>4096:
                q={'status':'unknown','reason':'retained causal witness bound; query can be repeated against saved DAG'}
                status='unknown';reason='causal witness omitted by explicit resource bound'
            else:
                witness_edges+=witness_size
                status={'observed_happens_before':'observed_match','observed_reverse':'conflict','same_occurrence':'conflict'}.get(q['status'],'unknown')
                reason='actual DAG proves required strict-before'if status=='observed_match'else 'actual reverse or same event contradicts required strict-before'if status=='conflict'else 'no observed causal path; not inferred from timestamp or global sequence'
        row.update(status=status,reason=reason)
        required.append({'from':row['from'],'to':row['to'],'kind':kind,'status':status,'reason':reason,'causal_query':q,**identity_details})
    cstatus='not_specified'if not required else 'conflict'if any(x['status']=='conflict'for x in required)else 'unknown'if any(x['status']=='unknown'for x in required)else 'observed_match'
    bad=any(x['status']in ('conflict','missing','extra')for x in observed['items']) or any(x['status']in ('conflict','missing')for x in observed['edges'])
    unknown_any=any(x['status']=='unknown'for x in observed['items'])or any(x['status']=='unknown'for x in observed['edges'])
    observed['status']='conflict'if bad else 'unknown'if unknown_any else 'observed_match'
    by_occ={x['target_occurrence']:x for x in observed_witnesses}
    issue=next((x for x in observed['items']if x.get('status')in ('conflict','missing','extra')),None)
    causal_issue=next((r for r in required if r['status']=='conflict'),None)
    if issue or causal_issue:
        anchor=[by_occ[x]for x in ([issue.get('occurrence')]if issue else [causal_issue['from'],causal_issue['to']])if x in by_occ]
        suggestion={'status':'replayable_counterexample_not_unique_repair','observation_issue':issue,'causal_issue':causal_issue,
                    'actual_checked_trace_anchors':anchor,'replay_requirements':{'program':pin,'checked_ir_sha256':checked,
                       'source_lock':journal['lock'],'journal_sha256':journal['journal_sha256'],'args_sha256':journal['args_sha256'],
                       'approved_target_sha256':sha(target),'target_case_id':case['id'],**({'virtual_environment':case['virtual_environment']} if extended else {})},
                    'next_check':'inspect exact observed port/return/branch and actual caller source path; after an explicitly chosen source delta, recheck the unchanged independent target and actual causal evidence on the same concrete inputs',
                    'automatic_delta':None,'reason':'one counterexample or causal reversal does not determine a unique law or source patch; do not rewrite approved target'}
        if extended and issue and issue.get('status')=='missing':
            ch=issue.get('channel');bound=per_channel.get(ch,{})
            suggestion['expected_checked_selector']={'channel':ch,'checked_node':bound.get('checked_node'),'selector':bound.get('selector'),'scope':'checked structural expected site; no actual occurrence retained because complete channel absent'}
    else:
        suggestion={'status':'no_observed_conflict'if observed['status']=='observed_match'else 'unknown_needs_evidence',
                    'automatic_delta':None,'reason':'unobserved leaf or cause is not a failed business requirement'}
    need(component_pins(extended)==pins,'E_ENGINE','runtime leaf comparison component changed during derivation')
    leaf_expected={e['id']for ch in target['channels']if selector(ch) for e in case['observations'][ch['id']]}
    return observed,{**base,'case_id':case['id'],'status':observed['status'],'channels':per_channel,'mapped_occurrences':observations,
        'observed_value_witnesses':observed_witnesses,'repair_diagnostic':suggestion,
        'unknown_expected_occurrence_count':(sum(s=='unknown' for o,s in statuses.items() if o in leaf_expected) if extended else sum(len(case['observations'][ch['id']])for ch in target['channels']if selector(ch))-len(observations)),
        **({'missing_expected_occurrence_count':sum(s=='missing' for o,s in statuses.items() if o in leaf_expected),
            'conflicting_expected_occurrence_count':sum(s=='conflict' for o,s in statuses.items() if o in leaf_expected)} if extended else {}),
        'event_stream_complete':stream_complete,'omitted_events':actual_evidence.t['omitted_events'],
        'causal':{'status':cstatus,'required_relations':required,'queries_executed':queries,'retained_witness_edges':witness_edges,'trace_event_stream_complete':stream_complete,
                  'trace_omitted_events':actual_evidence.t['omitted_events'],'run_id':journal['journal_sha256'],'causal_graph_sha256':sha(causal_graph),
                  'occurrence_mapping_sha256':sha(observations),'scope':'explicit strict occurrence order using actual causal DAG only'},
        'scope':'approved runtime leaf locators + exact retained branch/typed values, finite input only; no inferred role equivalence or business repair'}
