"""Opt-in actual checked-IR structural prediction using the existing
abstract Analyzer extended with general collection normal-return transfers.

No actual runtime journal is an input to predict(). Later compare() is a
separate, explicitly observational step; unknown is retained.
"""
from __future__ import annotations
from experiments.object_view import need,sha,canon
import collections_domain
MAX_WORK=270000
MAX_FACTS=12000
MAX_EXACT_BYTES=4096

def exact_normal(ab,v,depth=0):
    # exact singleton normal-return value only, not totality, termination,
    # resource guarantee or independent goal. An unknown dependency or
    # unmaterialized container prohibits this exact normal claim.
    if v is None or v.unknown or depth>12:return False,None
    if v.kind=='unit':return True,None
    if v.kind in ('bool','text') and ab.exact(v):return True,ab.only(v)
    if ab.signed_type(v)and ab.exact(v):return True,ab.only(v)
    if v.kind=='record':
        obj={}
        for k,x in v.data:
            ok,z=exact_normal(ab,x,depth+1)
            if not ok:return False,None
            obj[k]=z
        return True,obj
    if v.kind=='list':
        lo,hi,xs,_=v.data
        if xs is None or lo!=hi or lo!=len(xs):return False,None
        obj=[]
        for x in xs:
            ok,z=exact_normal(ab,x,depth+1)
            if not ok:return False,None
            obj.append(z)
        return True,obj
    return False,None

def unknown_call_contexts(A,ir):
    # An unsupported transfer or local work bound may hide later calls.
    # A callee reached elsewhere does NOT prove all actual activations were
    # analyzed; propagate uncertainty through the exact direct-call graph.
    roots=set(A.unknown_functions)
    for (i,_),res in A.cache.items():
        for pc in res.facts.unknown:
            if not 0<=pc<len(ir['functions'][i]['code']):continue
            row=ir['functions'][i]['code'][pc]
            if row['op']=='call':roots.add(row['a'])
            elif row['op'] in ('invoke','spawn','foreign_call'):
                # This profile is pure static schema1, but never guess an
                # unexamined dynamic destination from an unsupported row.
                roots.update(range(len(ir['functions'])))
    reached=set(roots);todo=list(roots)
    while todo:
        i=todo.pop()
        for row in ir['functions'][i]['code']:
            if row['op']=='call'and row['a'] not in reached:
                reached.add(row['a']);todo.append(row['a'])
    return reached

def aggregate(ab,A,ir):
    groups={};unexamined=unknown_call_contexts(A,ir)
    for (i,_),res in A.cache.items():
        f=ir['functions'][i]
        for row in ab.branch_rows(f,res.facts,'explicit_input_assumptions'):
            if row['kind']!='branch':continue
            k=(f['id'],row['pc'],row['path'])
            x=groups.setdefault(k,{'definition':k[0],'pc':k[1],'path':k[2],'contexts':0,'truth':set(),'unknown':False})
            x['contexts']+=1
            q=row['condition']['quality']
            if q not in ('unknown_value_dependency','unknown_transfer_or_bound'):
                x['truth'].update(row['condition']['truth'])
            x['unknown'] |= i in unexamined or any(row[d+'_edge']['status']=='unknown' for d in ('true','false'))
    rows=[]
    for k,x in sorted(groups.items()):
        truth=sorted(x['truth'])
        status='unknown'if x['unknown']else 'conditional_singleton'if len(truth)==1 else 'conditional_possible'if truth else 'not_reached_in_analyzed_context'
        if truth or x['unknown']:rows.append({**x,'truth':truth,'status':status})
    return rows

def predict(ir,graph,abstract,entry,cases,target):
    import flow_analysis,guided_search as gs
    report={'schema':'bind.shape-prediction-v1','engine':'collections-v1',
        'program':graph['program'],'checked_ir_sha256':graph['checked']['checked_ir_sha256'],
        'extension_sha256':collections_domain.rawsha(collections_domain.__file__),
        'prediction_projection_sha256':collections_domain.rawsha(__file__),
        'base_analyzer_sha256':collections_domain.BASE_SHA,'global_completeness':False,
        'scope':'pre-execution overapproximation in analyzed input/call contexts, conditional normal-return facts, not liveness/resource/goal proof',
        'work':0,'cases':[]}
    # Declaration canonical normalized types are the only old analysis data
    # consumed. No branch result from an actual run is used here.
    ab=None
    if abstract is not None and ir['schema']==1:
        flow_analysis.verify_pins()
        need(abstract['program']==graph['program'] and abstract['checked_ir_sha256']==graph['checked']['checked_ir_sha256'],'E_PIN','abstract input type table pin differs')
        tm=gs.type_map(ir,abstract)
        ab=collections_domain.load(flow_analysis.PINS['abstract_analysis_sha256'][0])
    idx=next(i for i,f in enumerate(ir['functions']) if f['id']==entry);f=ir['functions'][idx]
    goals={}
    if target and target.get('root_def_id')==entry:
        for t in target['cases']:goals.setdefault(t['input_sha256'],[]).append(t['id'])
    seed={};total_facts=0
    for name,case in cases:
        h=sha(case['args']);matches=goals.get(h,[])
        row={'case':name,'args_sha256':h,'independent_case':matches[0]if len(matches)==1 else None,
             'independent_applicability':'exact_case'if len(matches)==1 else 'unknown_no_unique_case',
             'status':'unknown','predicted_additional_edges':[],'conditional_facts':[],'exact_normal_result_available':False}
        if ab is not None and report['work']+ab.WORK<=MAX_WORK and set(case['args'])=={p['id']for p in f['ports']} and total_facts<MAX_FACTS:
            A=ab.Analyzer(ir,tm);result=A.analyze(idx,tuple(ab.const(case['args'][p['id']])for p in f['ports']))
            report['work']+=A.total
            all_rows=aggregate(ab,A,ir);remaining=MAX_FACTS-total_facts
            rows=all_rows[:remaining];total_facts+=len(rows)
            known={ (r['definition'],r['pc'],r['path']):{('true'if x else 'false')for x in r['truth']} for r in rows if r['status'] in ('conditional_singleton','conditional_possible')}
            if name=='seed':seed=known
            extras=[]
            for key,truth in known.items():
                if key not in seed:continue # no unsupported/unvisited seed baseline guess
                for val in sorted(truth-seed[key]):
                    extras.append({**gs.locator((*key,val)), 'conditional_status':'conditional_singleton'if len(truth)==1 else 'conditional_possible'})
            exact,value=exact_normal(ab,result.value)
            row.update(status='seed_conditional_facts'if name=='seed'else 'conditional_candidates'if extras else 'unknown_no_distinguishing_prediction',
                abstract_work=A.total,abstract_contexts=len(A.cache),unknown_functions=len(A.unknown_functions),
                root_frame_analysis_complete=result.facts.complete,conditional_facts=rows,conditional_facts_omitted=max(0,len(all_rows)-len(rows)),
                possibly_unexamined_call_definitions=len(unknown_call_contexts(A,ir)),
                predicted_additional_edges=extras[:128],additional_edges_omitted=max(0,len(extras)-128))
            if exact and len(canon(value))<=MAX_EXACT_BYTES:
                row['exact_normal_result_available']=True;row['exact_normal_result']=value
        else:row['reason']='unsupported checked schema or bounded work/contexts exhausted'
        report['cases'].append(row)
    if ab is not None:
        flow_analysis.verify_pins();report['transfers']=ab.collection_transfer_metrics
    return report

def compare(prediction,graph,files,summaries):
    import guided_search as gs
    need(prediction['program']==graph['program'] and prediction['checked_ir_sha256']==graph['checked']['checked_ir_sha256'],'E_PIN','collection prediction actual Program differs')
    table={r['case']:r for r in summaries};rows=[]
    for q in prediction['cases']:
        r=table.get(q['case']);o={'case':q['case'],'args_sha256':q['args_sha256'],'normal_result':'unknown','branch_status':'unknown','contradictions':[],'matched_observed_conditional_sites':0,'predicted_additional_observed':[]}
        if r and r.get('status')=='actual_traced' and r.get('coverage_complete') is True and r.get('outcome') in ('returned','observed_error_or_terminal_outcome'):
            j=files[r['file']];a=j['result']['actual']
            need(j['args_sha256']==q['args_sha256'] and r['journal_sha256']==j['journal_sha256'],'E_PIN','prediction actual input or journal differs')
            o['journal_sha256']=j['journal_sha256']
            if q.get('exact_normal_result_available')and a.get('status')=='returned':
                o['normal_result']='actual_match'if canon(a.get('value'))==canon(q['exact_normal_result'])else 'actual_conflict'
            actual=gs.actual_edges(a)
            for f in q.get('conditional_facts',[]):
                if f['status'] not in ('conditional_singleton','conditional_possible'):continue
                key=(f['definition'],f['pc'],f['path'])
                seen={d for d in ('true','false') if actual.get((*key,d),0)}
                if not seen:continue
                truth={('true'if x else 'false')for x in f['truth']}
                if seen<=truth:o['matched_observed_conditional_sites']+=1
                else:o['contradictions'].append({'locator':list(key),'observed':sorted(seen),'predicted_conditional':sorted(truth),
                    'scope':'actual observed outside analyzed conditional fact; inspect analysis scope/transfer, not an independent business violation'})
            o['branch_status']='conditional_contradiction'if o['contradictions']else 'observed_conditional_agreement'if o['matched_observed_conditional_sites']else 'unknown_no_comparable_fact'
            o['predicted_additional_observed']=[x for x in q['predicted_additional_edges']if actual.get((x['definition'],x['pc'],x['path'],x['condition']),0)]
        rows.append(o)
    return {'schema':'bind.collection-prediction-comparison-v1','program':graph['program'],'checked_ir_sha256':graph['checked']['checked_ir_sha256'],
            'prediction_sha256':sha(prediction),'global_completeness':False,
            'scope':'actual complete branch aggregates compare conditional predictions, not prove unobserved paths, call contexts or business policy',
            'cases':rows}
