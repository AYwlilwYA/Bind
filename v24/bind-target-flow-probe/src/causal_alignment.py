"""Read-only G06 consumer of frozen G07 actual causal DAG evidence.

No new causal inference, runtime, target authoring or use of arbitrary log
order. Target strict causal-before requirements must already be approved on
specific occurrences; indexed correspondence can be corroborated but is not
silently redefined as happens-before.
"""
from pathlib import Path
import importlib.util,hashlib
from alignment import digest
ROOT=Path(__file__).resolve().parents[2]
COMPONENT=ROOT/'bind-causal-evidence/src/causal.py'
def filesha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def compare(target,case_id,dynamic,*,approved_target_sha256,occurrence_mapping_sha256,causal_evidence_path,causal_evidence_sha256,
            corroborate=()):
    """Use real mapped target occurrence -> actual activation/return context.

    The current mapping adapter is the existing checked direct-call matching
    evidence. An external event/transaction/resource role without an exact
    trusted occurrence binding stays unknown, not a hand-entered seq guess.
    """
    def unknown(why):return {'schema':'bind.target-causal-alignment-v1','status':'unknown','reason':why}
    if digest(target)!=approved_target_sha256 or digest(dynamic)!=occurrence_mapping_sha256 or dynamic.get('target_sha256')!=approved_target_sha256 or dynamic.get('target_case_id')!=case_id:
        return unknown('independent target or case pin differs')
    cases=[c for c in target.get('cases',[]) if c['id']==case_id]
    if len(cases)!=1:return unknown('no approved concrete occurrence case; role-level correlation not supplied')
    case=cases[0];program=dynamic.get('program');checked=dynamic.get('checked_ir_sha256');binding=dynamic.get('trace_binding') or {}
    if binding.get('program')!=program or binding.get('checked_ir_sha256')!=checked:return unknown('actual occurrence mapping Program/IR pin missing')
    component_sha=filesha(COMPONENT)
    spec=importlib.util.spec_from_file_location('bind_shared_frozen_causal',COMPONENT)
    shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
    graph=shared.read_checked(causal_evidence_path,causal_evidence_sha256)
    if graph.get('schema')!='bind.actual-causal-evidence-v1' or graph.get('scope')!='observed_happens_before_only_no_total_order_or_independence_inference':
        return unknown('unsupported actual causal evidence')
    lock=graph.get('source_lock') or {}
    if graph.get('run_id')!=binding.get('journal_sha256') or lock.get('core_sha256')!=binding.get('actual_core_sha256') or lock.get('kind')!='checked-ir' or lock.get('expected_canonical_sha256')!=checked or (lock.get('authority') or {}).get('program_pin')!=program:
        return unknown('causal graph belongs to another actual journal, Program, checked IR or engine')
    if type(program.get('revision')) is int and lock.get('revision')!=program['revision']:
        return unknown('causal graph execution revision differs')
    actual={n['seq']:n for n in graph['occurrences']}
    mapped={};ambiguous=set()
    expected={o['id'] for obs in case['observations'].values() for o in obs}
    for m in dynamic.get('matches',[]):
        i=m.get('implementation') or {}
        for field,seqfield,kind in [('target_input_occurrence','activation_seq','activation'),('target_output_occurrence','return_seq','return')]:
            target_occ=m.get(field);seq=i.get(seqfield);a=actual.get(seq) if type(seq)is int else None
            if target_occ not in expected or not a or a.get('kind')!=kind or a.get('context')!=i.get('activation_context') or a.get('definition')!=i.get('stable_def_id') or a.get('program_revision')!=lock.get('revision'):
                continue
            if target_occ in mapped and mapped[target_occ]!=seq:ambiguous.add(target_occ)
            else:mapped[target_occ]=seq
    for k in ambiguous:mapped.pop(k,None)
    # Requirement relation must actually appear in the independent case. Do
    # not turn ordinary ordered/indexed graph edges into causal requirements.
    required=[e for e in case['edges'] if e['kind']=='causal_before']
    requested=set(tuple(p) for p in corroborate)
    support=[e for e in case['edges'] if e['kind']!='causal_before' and (e['from'],e['to']) in requested]
    def one(edge,required):
        a=mapped.get(edge['from']);b=mapped.get(edge['to'])
        r={'target_relation':edge,'is_explicit_causal_requirement':required}
        if a is None or b is None:
            return {**r,'status':'unknown','reason':'one or both role occurrences lack exact actual mapping'}
        q=shared.reach(graph,a,b)
        if not required:
            status='observed_causal_witness' if q['status']=='observed_happens_before' else 'unknown'
            return {**r,'status':status,'causal_query':q,
                    'reason':'additional actual correspondence evidence only; independent target relation is not a causal requirement'}
        status={'observed_happens_before':'observed_match','observed_reverse':'conflict','same_occurrence':'conflict'}.get(q['status'],'unknown')
        return {**r,'status':status,'causal_query':q,'reason':
                'strict required order has observed causal witness' if status=='observed_match' else
                'observed reverse/same occurrence contradicts independently required strict order' if status=='conflict' else
                'no justified causal path; no inference from timestamps or global seq'}
    required_rows=[one(e,True) for e in required];support_rows=[one(e,False) for e in support]
    if filesha(COMPONENT)!=component_sha or filesha(causal_evidence_path)!=causal_evidence_sha256:
        return unknown('causal component/evidence changed during read')
    status='not_specified' if not required_rows else 'conflict' if any(x['status']=='conflict' for x in required_rows) else 'unknown' if any(x['status']=='unknown' for x in required_rows) else 'observed_match'
    return {'schema':'bind.target-causal-alignment-v1','status':status,'target_sha256':approved_target_sha256,'case_id':case_id,
            'program':program,'checked_ir_sha256':checked,'trace_binding':binding,'run_id':graph['run_id'],'occurrence_mapping_sha256':occurrence_mapping_sha256,
            'causal_graph_raw_sha256':causal_evidence_sha256,'causal_component_sha256':component_sha,
            'required_relations':required_rows,'corroborations':support_rows,
            'trace_event_stream_complete':graph['trace_event_stream_complete'],'trace_omitted_events':graph['omitted_events'],
            'scope':'strict independently specified occurrence edges only; unconnected roles are not forced into total order; absent causal path is not proof of independence or missing behavior'}
