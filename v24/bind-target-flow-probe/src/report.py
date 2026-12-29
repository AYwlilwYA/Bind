"""Compact read-only target-flow view, for G05/G06/G07/G08 consumers.

Consumes pinned target/actual alignment receipts only; never regenerates a
target, mutates a Program, runs a predicate or claims missing observations
are proof. Different Program/checked pins never attach each other's PC.
"""
from pathlib import Path
import argparse,json
from alignment import canonical,digest

def small(v):
    data=canonical(v)
    if len(data)<=512:return v
    return {'value_sha256':digest(v),'canonical_bytes':len(data),'preview_omitted':True,
            'keys':list(v)[:8] if isinstance(v,dict) else None,
            'length':len(v) if isinstance(v,(list,str,dict)) else None}

def build_report(target,observed,*,approved_target_sha256,structure=None,dynamic=None,branch=None,causal=None,causal_sha256=None,max_conflicts=8,select_occurrence=None):
    if digest(target)!=approved_target_sha256 or observed.get('target_sha256')!=approved_target_sha256:
        return {'schema':'bind.target-flow-report-v1','ok':False,'status':'unknown',
                'reason':'independent target exact revision/hash or observed alignment pin differs'}
    if type(max_conflicts)is not int or not 1<=max_conflicts<=64:raise ValueError('max_conflicts 1..64 required')
    provenance=observed.get('provenance',{});program=provenance.get('program');checked=provenance.get('checked_ir_sha256')
    same_scope=(isinstance(program,dict) and isinstance(checked,str))
    def matching(r):
        return (same_scope and isinstance(r,dict) and r.get('program')==program and r.get('checked_ir_sha256')==checked)
    structure_ok=matching(structure) and structure.get('target_sha256')==approved_target_sha256
    case=next((c for c in target['cases'] if c['id']==observed.get('case_id')),None)
    has_case=case is not None
    if not has_case:
        if observed.get('status')!='unknown':return {'schema':'bind.target-flow-report-v1','ok':False,'status':'unknown','reason':'no independently approved concrete case for supplied observation'}
        case={'id':None,'input_sha256':None,'observations':{},'edges':[]}
    dt=(dynamic or {}).get('trace_binding') or {}
    dynamic_ok=(has_case and matching(dynamic) and dynamic.get('target_sha256')==approved_target_sha256
                and dt.get('input_sha256')==case['input_sha256']
                and isinstance(provenance.get('result_sha256'),str)
                and dt.get('result_sha256')==provenance['result_sha256'])
    # Explicit-input proof and trace receipts from a separate invocation are
    # not presented as this scenario's observed execution.
    branch_ok=bool(dynamic_ok and matching(branch) and (branch.get('trace_binding') or {})==dt)
    causal_ok=bool(dynamic_ok and matching(causal) and causal.get('target_sha256')==approved_target_sha256
                   and causal.get('case_id')==case['id'] and causal.get('trace_binding')==dt
                   and causal.get('run_id')==dt.get('journal_sha256') and causal.get('occurrence_mapping_sha256')==digest(dynamic) and isinstance(causal_sha256,str)
                   and digest(causal)==causal_sha256)
    desired={x['id']:x for c in case['observations'].values() for x in c}
    byrole={n['id']:n for n in target['nodes']}
    relations=case['edges']
    def explain(row):
        e={'occurrence':row.get('occurrence'),'channel':row.get('channel'),'status':row.get('status'),'reason':row.get('reason'),
           'endpoint':row.get('endpoint'),'expected_role':row.get('expected_role'),'actual_roles':row.get('actual_roles',[])}
        if 'expected' in row:e['expected']=small(row['expected'])
        if 'actual' in row:e['actual']=small(row['actual'])
        for rel in relations:
            if rel['to']==e['occurrence'] and rel['kind']=='indexed_correspondence':
                e['target_relation']=rel;e['corresponding_input']=small(desired[rel['from']]['value']);break
        return e
    unresolved=[x for x in observed.get('items',[]) if x.get('status') in ('conflict','missing','extra','unknown')]
    first=unresolved[:max_conflicts]
    selected=None
    if select_occurrence is not None:
        chosen=[x for x in observed.get('items',[]) if x.get('occurrence')==select_occurrence]
        if len(chosen)==1:
            selected=explain(chosen[0])
            if dynamic_ok:
                mapped=[x for x in dynamic.get('matches',[]) if select_occurrence in (x['target_input_occurrence'],x['target_output_occurrence'])]
                selected['actual_activation']=mapped[0]['implementation'] if len(mapped)==1 else {'status':'unknown','reason':'no unique retained exact activation match'}
        else:selected={'status':'unknown','reason':'no unique observed occurrence'}
    role_views=[]
    for node in target['nodes']:
        role=byrole[node['id']]
        item={'id':node['id'],'kind':node.get('kind'),'role':node['role'],'signature':node.get('role_signature',[]),'endpoint':node.get('endpoint')}
        if node.get('obligation'):item['ordinary_constraint_reference']=node['obligation']
        if structure_ok:
            item['actual_endpoint']=structure['endpoint_bindings'].get(node.get('channel'),{'status':'unknown','reason':'no checked observation anchor for logical/obligation role'})
        else:item['actual_endpoint']={'status':'unknown','reason':'no same exact checked Program/IR structure receipt'}
        role_views.append(item)
    relation_issues=[]
    resolved_causal={}
    if causal_ok:
        resolved_causal={(e['target_relation']['from'],e['target_relation']['to'],e['target_relation']['kind']):e for e in causal.get('required_relations',[]) if e.get('is_explicit_causal_requirement') is True}
    for e in observed.get('edges',[]):
        # Never override an actual observed value conflict/missing with path
        # evidence, nor reinterpret an indexed/ordered target relationship.
        mapped=resolved_causal.get((e['from'],e['to'],e['kind'])) if e['kind']=='causal_before' and e['status']=='unknown' else None
        if mapped:
            if mapped['status']!='observed_match':relation_issues.append({**e,'status':mapped['status'],'reason':mapped['reason'],'causal_query':mapped.get('causal_query')})
        elif e['status']!='observed_match':relation_issues.append(e)

    if not has_case:
        relation_issues=[{**e,'status':'unknown','reason':'independent target relationship has no approved concrete observation or discharged ordinary-constraint evidence'} for e in target['edges']]
    summary={'schema':'bind.target-flow-report-v1','ok':True,'goal':'G06','status':observed['status'],
        'target':{'id':target['id'],'revision':target['revision'],'sha256':approved_target_sha256,'authority':target['authority']},
        'overall_alignment_status':'conflict' if observed['status']=='conflict' or any(e['status']=='conflict' for e in relation_issues) else 'partial' if observed['status']=='observed_match' or (has_case and observed.get('items') and not unresolved and not relation_issues) else 'unknown',
        'actual_provenance':provenance,'program':program,'checked_ir_sha256':checked,
        'case_id':case['id'],'observation_counts':observed.get('counts',{}),'observation_scope':observed.get('reason','independent finite case'),
        'roles':role_views,'target_role_edges':target['edges'],'first_observation_issues':[explain(x) for x in first],
        'observation_issue_count':len(unresolved),'observation_issues_omitted':len(unresolved)-len(first),
        'first_relation_issues':relation_issues[:max_conflicts],'relation_issue_count':len(relation_issues),
        'relation_issues_omitted':max(0,len(relation_issues)-max_conflicts),
        'structure_status':structure['status'] if structure_ok else 'unknown',
        'actual_trace_mapping':({'status':dynamic['status'],'mapped_occurrences':dynamic['mapped_occurrences'],
             'unknown_occurrences':dynamic['unknown_occurrences'],'actual_callsite':dynamic['matched_callsite'],
             'event_stream_complete':dynamic['trace_event_stream_complete'],'omitted_events':dynamic['trace_omitted_events'],
             'scope':dynamic['scope'],'trace_receipt_binding':dt,
             'relation_to_observations':'corroborating exact same scenario input/result and Program pin; trace run provenance separate'} if dynamic_ok else {'status':'unknown','reason':'no same-Pin actual activation receipt; different source/IR PCs never merged'}),
        'actual_branch_overlay':({'status':branch['status'],'scope':branch['scope'],'observed':branch['actual_observations_aligned'],
             'prediction_conflicts':branch['prediction_conflicts']} if branch_ok else {'status':'unknown','reason':'no same-Pin and same-input actual branch overlay'}),
        'actual_causal_alignment':({'status':causal['status'],'required_relations':causal['required_relations'],
             'corroborations':causal['corroborations'],'trace_event_stream_complete':causal['trace_event_stream_complete'],
             'trace_omitted_events':causal['trace_omitted_events'],'scope':causal['scope']} if causal_ok else
            {'status':'unknown','reason':'no independently pinned same-journal causal evidence and exact occurrence map'}),
        'selected_occurrence':selected,'scope':'finite independently specified observations + checked endpoint and retained actual execution mapping; not universal semantic proof'}
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--target',type=Path,required=True);p.add_argument('--approved-target-sha256',required=True);p.add_argument('--observed',type=Path,required=True)
    for name in ('structure','dynamic','branch','causal'):p.add_argument('--'+name,type=Path)
    p.add_argument('--causal-sha256',help='trusted canonical digest of derived causal alignment receipt')
    p.add_argument('--select-occurrence');p.add_argument('--max-conflicts',type=int,default=8);a=p.parse_args()
    def load(path):return json.loads(path.read_text()) if path else None
    r=build_report(load(a.target),load(a.observed),approved_target_sha256=a.approved_target_sha256,
                    structure=load(a.structure),dynamic=load(a.dynamic),branch=load(a.branch),causal=load(a.causal),causal_sha256=a.causal_sha256,
                    select_occurrence=a.select_occurrence,max_conflicts=a.max_conflicts)
    print(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
