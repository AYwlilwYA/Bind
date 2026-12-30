"""Transport/overlay for the existing independent abstract-branch analyzer.
No duplicate abstract interpreter or type normalizer. Never prune flow edges.
"""
from pathlib import Path
import hashlib,importlib.util,json,sys,copy
from experiments.object_view import need,canon,sha
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STATIC=ROOT/'bind-composition-probe/src'
SEMANTIC=ROOT/'bind-selfhost-v2/compiler/semantic-connection-v1'
RUN=ROOT/'bind-selfhost-v2/stage2-evidence/checker-temp/checker-seed-runner'
PINS={
 'abstract_analysis_sha256':(STATIC/'abstract_branches.py','0ac9697a93b48176293c3efafb823d12d3f759025a8b56427890ec72f85d9b58'),
 'composition_domain_sha256':(STATIC/'composition.py','ada135cd52d2bbbbdbd925167f603952b65cf4754479ed38ae11235a712cc6ab'),
 'semantic_type_graph_sha256':(SEMANTIC/'semantic-connection.json','3345f96652e2a6f42952ee019f62a21f55b2578f327097a23a52ade22865e409'),
 'semantic_type_runner_sha256':(RUN,'bf93ccbee7affcd162c4c92281407e33559b486c0d1165628a4237fefdf0ceb8'),
 'semantic_type_transport_sha256':(SEMANTIC/'query_receipts.py','d92bd417f266cbbd732ba1743f4404fda1163901654a781df8f7eb5a4636ce2b'),
 'domain_checker_import_sha256':(ROOT/'bind-vr/runtime/checker.py','707269d5fe470f5b2a19d1aaea7acbe34293cbb066ee27e11a6a236c64d90359')}
STATUS={'proven','impossible','possible','unknown'}

def verify_pins():
    for k,(p,fp) in PINS.items():
        need(p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==fp,'E_ENGINE','actual branch-analysis component changed: '+k)
    return {k:fp for k,(p,fp) in PINS.items()}

def declared_analysis(ir,graph,admission,core_sha):
    """Actually invoke the static group's bounded Analyzer and actual Bind
    SemanticType normalization on the same admitted checked IR.
    """
    need(ir.get('schema') in (1,2),'E_FLOW_UNSUPPORTED','schema5 static predicate analysis not verified; use actual run evidence')
    pins=verify_pins()
    need(graph['scope']['detail']=='full','E_QUERY','declared branch analysis needs a selected definition or full detail')
    need(sha(ir)==graph['checked']['checked_ir_sha256'],'E_PIN','branch analysis IR differs')
    sys.path.insert(0,str(STATIC));sys.path.insert(0,str(SEMANTIC))
    import abstract_branches as ab
    from query_receipts import run_requests
    types={}
    for f in ir['functions']:
        for t in [f['returns'],*[p['type']for p in f['ports']],
                  *[r['literal']['type']for r in f['code']if r['op']=='const_int'],
                  *[r['to']for r in f['code']if r['op']=='cast_int']]:
            types.setdefault(json.dumps(t,sort_keys=True,separators=(',',':')),t)
    need(len(types)<=512,'E_RESOURCE','branch analysis normalization scope too large')
    normalized=run_requests({'type-'+str(i):{'type':v,'context':{}} for i,v in enumerate(types.values())},'semantic.normalize_type')
    need(len(normalized)==len(types),'E_ENGINE','type normalization receipt coverage')
    tm={k:r['result']['type'] if r['result'].get('ok') else {'kind':'any'} for k,r in zip(types,normalized.values())}
    A=ab.Analyzer(ir,tm);rows=[];traps=[];defs=[]
    sel=graph['scope']['definition_id']
    for i,f in enumerate(ir['functions']):
        if sel and f['id']!=sel:continue
        res=A.analyze(i,A.param_domains(f))
        for row in ab.branch_rows(f,res.facts,'declared_parameter_domain'):
            row['scope_entry_def_id']=f['id'];rows.append(row)
        traps.extend(ab.trap_rows(f,res.facts))
        defs.append({'def_id':f['id'],'abstract_work':res.facts.steps,'analysis_complete':res.facts.complete,
                     'normal_result_domain':None if res.value is None else ab.fmt(res.value)})
    verify_pins()
    return {'schema':'bind.branch-evidence-v1','program':graph['program'],
            'checked_ir_sha256':graph['checked']['checked_ir_sha256'],'checked_evidence_sha256':sha(graph['checked']),
            'analysis_engine_sha256':pins['abstract_analysis_sha256'],
            'engine':{**pins,'checked_runtime_sha256':core_sha},
            'scope':'declared_parameter_domain','assumptions':{'mode':'independent_definition_entry_declared_types',
            'actual_admission_sha256':sha(admission),'canonical_type_projection':list(tm.values())},
            'branches':rows,'traps':traps,'definitions':defs,'work':A.total,
            'limitations':['conditional on reaching a decision under stated scope; possible is not a witness',
                           'unsupported effects, dynamic calls, budgets and widening conservatively unknown',
                           'select is eager data alternative, not a control-flow jump',
                           'not a runtime trace, full totality, or business approval']}

def overlay(graph,receipt,grade):
    need(receipt.get('schema')=='bind.branch-evidence-v1' and receipt.get('program')==graph['program'] and
         receipt.get('checked_ir_sha256')==graph['checked']['checked_ir_sha256'],'E_PIN','branch receipt ProgramPin/checked IR mismatch')
    need(receipt.get('scope') in ('declared_parameter_domain','explicit_input_assumptions'),'E_PIN','branch scope missing')
    nodes={(x['def_id'],x['pc'],x['path']):x for x in graph['nodes'] if x['kind']=='operation'}
    byid={n['id']:n for n in graph['nodes']}
    branches={}
    for e in graph['edges']:
        if e['kind']=='control' and e['role'] in ('branch_true','branch_false'):
            g=e['guard'];k=(g['def_id'],g['pc'],g['path'],g['condition'])
            need(k not in branches,'E_PIN','duplicate checked branch edge')
            branches[k]=byid[e['to']]['pc']
    labels={};selects=[];scope=receipt['scope'];seen=set();expanded={k[0] for k in nodes}
    for r in receipt['branches']:
        need(r['scope']==scope,'E_PIN','mixed analysis scopes in one receipt')
        k=(r['def_id'],r['pc'],r['path'])
        if r['def_id'] not in expanded:continue  # receipt can cover other definitions
        need(k in nodes,'E_PIN','branch receipt checked locator differs')
        need(k not in seen,'E_PIN','duplicate branch decision');seen.add(k)
        n=nodes[k]
        if r['kind']=='select':
            need(n.get('primitive')=='select' and all(r[q]['target_pc'] is None and r[q]['status'] in STATUS for q in ('true_edge','false_edge')),'E_PIN','eager select evidence differs from checked data op')
            selects.append({'locator':list(k),'status_true':r['true_edge']['status'],'status_false':r['false_edge']['status'],
                            'scope_entry_def_id':r.get('scope_entry_def_id'),'meaning':'eager data alternative, not a CFG edge'})
            continue
        need(r['kind']=='branch' and n['op']=='jump_false','E_PIN','branch receipt references wrong checked operation')
        for condition in ('true','false'):
            edge=r[condition+'_edge'];ek=(*k,condition)
            need(ek in branches and edge['target_pc']==branches[ek] and edge['status'] in STATUS,'E_PIN','branch edge target/status differs')
            labels[ek]={'analysis_status':edge['status'],'scope':scope,'scope_entry_def_id':r.get('scope_entry_def_id'),
                        'condition_quality':r['condition']['quality'],'abstract_reachable':r['condition']['reachable_in_abstract_domain']}
    return {'grade':grade,'receipt_sha256':sha(receipt),'scope':scope,'assumptions':receipt['assumptions'],
            'analysis_engine_sha256':receipt['analysis_engine_sha256'],'edge_annotations':labels,'eager_selects':selects}

def apply_page(page,graph,ov,cap):
    """Return copied page with a separate analysis status; structural graph
    and exports remain immutable, no edge deletion."""
    result=copy.deepcopy(page);labels=ov['edge_annotations']
    counts={k:sum(v['analysis_status']==k for v in labels.values()) for k in sorted(STATUS)}
    result['branch_analysis']={'grade':ov['grade'],'scope':ov['scope'],'receipt_sha256':ov['receipt_sha256'],
        'analysis_engine_sha256':ov['analysis_engine_sha256'],'assumptions_sha256':sha(ov['assumptions']),
        'assumptions_entry':ov['assumptions'].get('entry'),'assumptions_case':ov['assumptions'].get('case'),
        'counts':counts,'eager_selects':len(ov['eager_selects']),
        'unannotated_edges':graph['summary']['branch_edges']-len(labels),
        'meaning':'conditional under analysis scope only; no actual branch witness or pruning'}
    def annot(edge):
        g=edge.get('guard')
        if g and edge.get('role') in ('branch_true','branch_false'):
            a=labels.get((g['def_id'],g['pc'],g['path'],g['condition']))
            if a:edge['branch_analysis']=a
    for e in result.get('rows',[]):
        if isinstance(e,dict):annot(e)
    for b in result.get('outline',{}).get('rows',[]):
        for e in b['normal_paths']:annot(e)
    need(len(canon(result))+1<=cap,'E_RESOURCE','flow page plus branch analysis exceeds max_bytes; smaller page or increase max_bytes')
    return result
