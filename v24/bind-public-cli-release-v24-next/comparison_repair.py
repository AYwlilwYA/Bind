"""Bounded, caller-authorized comparison-name repair in an immutable file view.
No historical good source, source evaluator, runtime replacement or publication.
"""
import copy,itertools,json,os,subprocess,tempfile
from pathlib import Path
from experiments.object_view import need,canon,sha,locate,at,semantic_nodes
import flow_evidence,flow_analysis,flow_view,flow_trace,interval_search,collections_domain
from guided_search import type_map
from predict_collections import exact_normal,unknown_call_contexts
from goal_alignment_view import pinned_file

OPS={'eq','ne','lt','le','gt','ge'}
CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
MAX_POINTS=64;MAX_WORK=360000

def raw(p):return flow_evidence.rawsha(Path(p))
def file_pin(s):return {'store_id':None,'revision':'sha256:'+sha(s),'snapshot_sha256':None,'source_schema':s['schema'],'source_sha256':sha(s)}

def finite_domain(doc,sim):
    if doc.get('schema')=='bind.interval-search-v1':
        entry,fixed,domain=interval_search.accept(doc,sim)
        need(domain['authorized_point_count']<=MAX_POINTS,'E_RESOURCE','comparison search finite domain bound')
        cases=[]
        axes=domain['axes'];base=fixed[0][1]
        for i,p in enumerate(itertools.product(*(range(x['min'],x['max']+1)for x in axes))):
            cases.append(('point-'+str(i),interval_search.point_case(base,axes,p,sim)))
        controls={sha(c['args'])for _,c in fixed}
    else:
        need(doc.get('schema')=='bind.simulation-cases-v1','E_SCOPE','explicit ordinary finite case or bounded interval domain required')
        entry=doc['entry'];cases=sim.expand(doc);controls={sha(c['args'])for _,c in cases}
    need(1<=len(cases)<=MAX_POINTS and len({sha(c['args'])for _,c in cases})==len(cases)and len(controls)<=9 and all(not c['scheduler']and c['budget']<=100000 and c['trace_limit']<=512 for _,c in cases),'E_RESOURCE','bounded ordinary finite domain/control settings')
    return entry,cases,controls

def exact_goal(target,entry,cases):
    need(target['root_def_id']==entry and not target['edges'] and all(not c['edges']for c in target['cases']),'E_SCOPE','comparison repair requires independent finite value-only goal; no causal rule guessed')
    chs=target['channels'];need(1<=len(chs)<=12 and all(c['cardinality']=='one'and c['role_paths']==[]and c['path']and c['path'][0]=='result'for c in chs),'E_SCOPE','exact scalar/result observation channels only')
    table={};by={}
    for c in target['cases']:by.setdefault(c['input_sha256'],[]).append(c)
    need(len(by)==len(cases),'E_SCOPE','domain must equal independent finite goal input set')
    for name,c in cases:
        h=sha(c['args']);xs=by.get(h,[])
        need(len(xs)==1,'E_SCOPE','unique matching independent finite case required')
        goal=xs[0];obs=[]
        for ch in chs:
            v=goal['observations'].get(ch['id'],[])
            need(len(v)==1 and sha(v[0]['value'])==v[0]['value_sha256'],'E_SCOPE','complete independently pinned value observation required')
            obs.append((ch['path'],v[0]['value']))
        table[h]=(goal['id'],obs)
    return table

def site(source,req):
    need(set(req)=={'definition_id','relative_path','node_sha256','allowed'}and type(req['relative_path'])is list and 1<=len(req['relative_path'])<=32,'E_SCOPE','one explicit stable comparison source locator required')
    choices=req['allowed'];need(type(choices)is list and 2<=len(choices)<=6 and all(type(x)is str and x in OPS for x in choices)and len(set(choices))==len(choices),'E_SCOPE','explicit bounded comparison operator set')
    origins=locate(source);o=origins.get(req['definition_id']);need(o and o['section']=='defs','E_SCOPE','unknown source DefID')
    node=at(source,o['path']);rs=tuple(req['relative_path']);rows=[n for p,k,n in semantic_nodes(node,strict=True)if p==rs and k=='expr']
    need(len(rows)==1,'E_SCOPE','exact semantic expression locator required')
    n=rows[0];need(sha(n)==req['node_sha256']and n.get('op')=='prim'and n.get('name')in choices and len(n.get('args',[]))==2,'E_STALE','comparison node changed or current operator not in allowed set')
    return o['path']+req['relative_path'],n

def core_json(core,cmd):
    need(raw(core)==CORE_SHA,'E_ENGINE','actual trusted core changed')
    r=subprocess.run([str(core),*cmd],capture_output=True,timeout=60)
    need(len(r.stdout)+len(r.stderr)<=8*1024*1024,'E_RESOURCE','bounded actual checker transport')
    need(raw(core)==CORE_SHA,'E_ENGINE','actual trusted core changed')
    return {'exit':r.returncode,'actual':json.loads(r.stdout),'stderr':r.stderr.decode(errors='replace')}

def mutate(source,path,op):
    s=copy.deepcopy(source);n=at(s,path);n['name']=op;return s

def analyze(core,source,program,req,path,n,entry,cases,controls,goal,table,sim,pins,work,files):
    # All candidate source equality is derived only from current source.
    import predict_collections
    flow_analysis.verify_pins();ab=collections_domain.load(flow_analysis.PINS['abstract_analysis_sha256'][0]);rows=[];total=0;states={}
    for op in req['site']['allowed']:
        s=mutate(source,path,op);sp=file_pin(s)
        with tempfile.TemporaryDirectory(prefix='bind-comparison-static-')as td:
            p=Path(td)/'source.json';p.write_bytes(canon(s))
            a=core_json(core,['translate',str(p),'--expect-source-sha',sha(s)])
            row={'operator':op,'program':sp,'source_file':op+'-source.json','admission_file':op+'-translate.json','status':'unknown','finite_cases':[]}
            files[row['source_file']]=s;files[row['admission_file']]=a
            if a['exit'] or not a['actual'].get('ok'):
                row['reason']='actual compiler rejected candidate';rows.append(row);continue
            d=a['actual'];ir=d.get('ir')
            need(d['source_sha256']==sha(s)and sha(ir)==d['checked_ir_sha256'],'E_PIN','actual compiler source/checked IR differs')
            ip=Path(td)/'ir.json';ip.write_bytes(canon(ir));b=core_json(core,['check-ir',str(ip),'--expect-ir-sha',sha(ir),'--revision','1'])
            files[op+'-check-ir.json']=b;files[op+'-checked-ir.json']=ir
            if b['exit'] or not b['actual'].get('ok'):
                row['reason']='independent actual checked-IR gate rejected';rows.append(row);continue
            need(b['actual']['checked_ir_sha256']==sha(ir)==b['actual']['checked_ir_raw_sha256'],'E_PIN','independent actual IR gate changed')
            c={'program':sp,'checked_ir_sha256':sha(ir),'checked_ir_raw_sha256':sha(ir),'resolved_graph_sha256':d.get('resolved_graph_sha256'),'scope_root_def_id':ir['functions'][ir['entry']]['id'],'compiler_sha256':CORE_SHA,'checker_sha256':CORE_SHA}
            graph=flow_view.derive(s,ir,sp,c,None,'full');files[op+'-flow.json']=graph
            abstract=flow_analysis.declared_analysis(ir,graph,d,CORE_SHA);files[op+'-declared.json']=abstract
            idx,_=interval_search.admit(ir,graph,abstract,entry);tm=type_map(ir,abstract);f=ir['functions'][idx]
            expected_path='$/defs/'+req['site']['definition_id']+'/'+'/'.join(map(str,req['site']['relative_path']))
            sites=[x for fn in ir['functions']if fn['id']==req['site']['definition_id']for x in fn['code']if x['path']==expected_path and x.get('primitive')==op]
            need(len(sites)==1,'E_SCOPE','candidate expression did not resolve to unique checked comparison operation')
            row.update(checked_ir_sha256=sha(ir),checked_site=sites[0],checked_ir_file=op+'-checked-ir.json')
            for name,case in cases:
                h=sha(case['args']);cid,observations=table[h];r={'case':name,'args_sha256':h,'target_case_id':cid,'status':'unknown','comparisons':[]}
                if total+ab.WORK<=work:
                    need(set(case['args'])=={p['id']for p in f['ports']},'E_SCOPE','actual stable port IDs differ')
                    A=ab.Analyzer(ir,tm);v=A.analyze(idx,tuple(ab.const(case['args'][p['id']])for p in f['ports']));total+=A.total
                    r['work']=A.total;r['possible_trap_sites']=sum(len(j.facts.traps)for j in A.cache.values())
                    if v.facts.complete and not unknown_call_contexts(A,ir)and all(j.facts.complete for j in A.cache.values()):
                        for p,expect in observations:
                            q=interval_search.projection(ab,v.value,p);ok,value=exact_normal(ab,q)
                            status='conditional_match'if ok and canon(value)==canon(expect)else 'conditional_conflict'if ok else 'unknown'
                            r['comparisons'].append({'path':p,'status':status,**({'normal_value':value}if ok else {}),'expected':expect})
                        # No incomplete candidate wins, even when one other
                        # observation already predicts a discrepancy.
                        if all(z['status']!='unknown'for z in r['comparisons']):r['status']='conditional_conflict'if any(z['status']=='conditional_conflict'for z in r['comparisons'])else 'conditional_match'
                row['finite_cases'].append(r)
            statuses=[r['status']for r in row['finite_cases']]
            if len(statuses)==len(cases)and 'unknown'not in statuses:row['status']='conditional_rejected'if 'conditional_conflict'in statuses else 'conditional_all_match'
            rows.append(row)
    wins=[r for r in rows if r['status']=='conditional_all_match']
    unique=len(wins)==1 and all(r['status']in ('conditional_all_match','conditional_rejected') for r in rows)
    # Unchanged program must be independently predicted failing; never
    # manufacture an editing suggestion when the current source is viable.
    unique=unique and next(r for r in rows if r['operator']==n['name'])['status']=='conditional_rejected'
    return {'schema':'bind.comparison-repair-prediction-v1','program':program,'source_sha256':sha(source),'site':req['site'],'current_operator':n['name'],'allowed':req['site']['allowed'],
        'domain_sha256':req['domain']['sha256'],'approved_target_sha256':sha(goal),'actual_core_sha256':CORE_SHA,'components':pins,'conditional_normal_return_only':True,
        'case_count':len(cases),'abstract_work':total,'work_bound':work,'candidates':rows,'unique_within_explicit_scope':wins[0]['operator']if unique else None,'publication':'not_published',
        'status':'conditional_unique_candidate_requires_actual_gate'if unique else 'E_PENDING','scope':'all authorized finite input cases checked conditionally on normal return; not termination, universal correctness or all possible edits'}

def verify(core,source,program,req,path,n,entry,cases,controls,goal,tp,table,sim,alignment,causal,pins,pred,files):
    from finite_exploration import target_case
    winner=pred['unique_within_explicit_scope'];need(winner in req['site']['allowed'],'E_PENDING','no unique conditional candidate')
    by={sha(c['args']):(name,c)for name,c in cases}
    need(set(pred['allowed'])==set(req['site']['allowed'])and {r['operator']for r in pred['candidates']}==set(req['site']['allowed']),'E_PIN','candidate set differs')
    selected={};wincontrols=set(controls)
    for row in pred['candidates']:
        op=row['operator']
        conflict=next((r['args_sha256']for r in row['finite_cases']if r['status']=='conditional_conflict'),None)
        if op!=winner:
            need(row['status']=='conditional_rejected'and conflict in by,'E_PENDING','candidate lacks definite conditional rejection')
            selected[op]={conflict};wincontrols.add(conflict)
    selected[winner]=wincontrols;need(sum(map(len,selected.values()))<=24,'E_RESOURCE','bounded independent actual gate')
    actual=[]
    for row in pred['candidates']:
        op=row['operator'];s=files[op+'-source.json'];ir=files[op+'-checked-ir.json'];graph=files[op+'-flow.json']
        expected=mutate(source,path,op);need(s==expected and file_pin(s)==row['program']and sha(ir)==row['checked_ir_sha256'] and flow_view.derive(s,ir,row['program'],graph['checked'],None,'full')==graph,'E_PIN','exact candidate source/IR/flow differs')
        with tempfile.TemporaryDirectory(prefix='bind-comparison-actual-')as td:
            p=Path(td)/'source.json';p.write_bytes(canon(s))
            lock={'core_sha256':CORE_SHA,'raw_program_sha256':raw(p),'kind':'source','expected_canonical_sha256':sha(s),'revision':1,'authority':None}
            for h in sorted(selected[op]):
                name,c=by[h];rr=sim.run_case(core,p,lock,entry,c);j=sim.journal_for(lock,entry,name,c,rr)
                k=op+'-'+name;files[k+'-journal.json']=j
                a=rr.get('actual')or{};status='unknown'
                if rr.get('trace_available')and a.get('status')=='returned':
                    ov=flow_trace.overlay(graph,ir,j);need(a['checked_ir_sha256']==sha(ir),'E_PIN','actual selected candidate checked digest differs')
                    if ov['coverage_complete'] and ov['event_stream_complete']:
                        g,detail=target_case(goal,entry,j,alignment,graph,causal,tp);status=g['status'];files[k+'-target.json']=detail
                actual.append({'operator':op,'case':name,'args_sha256':h,'journal_sha256':j['journal_sha256'],'observed_target_status':status,'expected_status':'observed_match'if op==winner else 'conflict','agrees':status==('observed_match'if op==winner else 'conflict')})
    ok=all(r['agrees']for r in actual)
    return {'schema':'bind.comparison-repair-actual-v1','program':program,'approved_goal_pin':tp,'approved_target_sha256':sha(goal),'prediction_sha256':sha(pred),'actual_core_sha256':CORE_SHA,
         'status':'unique_within_authorized_comparison_space_actual_controls_match_not_committable'if ok else 'E_PENDING',
         'proposal':{'operator':winner,'source_file':winner+'-source.json','candidate_source_sha256':sha(files[winner+'-source.json']),'checked_ir_sha256':sha(files[winner+'-checked-ir.json']),
             'site':req['site'],'scope':'unique only in authorized explicit comparison operators and finite goal under conditional analysis + actual representative gate; not all possible source edits'}if ok else None,
         'actual_cases':actual,'publication':'not_published','global_completeness':False}

def invoke(args,program,source,req,read_json):
    need(args.source is not None and args.phase=='diagnose' and not any((args.historical,args.repair_roles,args.connection_gate,args.candidate_output,args.observed_flow)),'E_SCOPE','comparison repair supports immutable file candidate preview only')
    need(set(req)=={'op','stage','site','domain','abstract_work'}and req['stage']in ('predict','verify')and type(req['abstract_work'])is int and 90000<=req['abstract_work']<=MAX_WORK,'E_SCOPE','explicit bounded comparison search request')
    need(args.preview_core and args.preview_core_sha256==CORE_SHA and raw(args.preview_core)==CORE_SHA and args.preview_evidence_output and not os.path.lexists(args.preview_evidence_output),'E_PIN','explicit exact trusted interpreter and NEW evidence directory required')
    if req['stage']=='predict':need(not args.prior_recovery_proof,'E_SCOPE','prediction stage has no prior evidence')
    need(len(canon(source))<=512*1024,'E_RESOURCE','bounded comparison source transport')
    core=args.preview_core;d=req['domain'];need(set(d)=={'path','sha256'},'E_SCOPE','explicit finite domain pin required')
    doc=pinned_file(Path(d['path']),d['sha256'],read_json,max_bytes=512*1024);alignment,_,_,causal,sim,pins=flow_evidence.components()
    entry,cases,controls=finite_domain(doc,sim);goal,tp=flow_evidence.target_object(args,read_json);need(goal is not None and tp is not None,'E_PIN','exact independent approved GoalStore view required')
    table=exact_goal(goal,entry,cases);path,n=site(source,req['site']);files={}
    if req['stage']=='predict':
        pred=analyze(core,source,program,req,path,n,entry,cases,controls,goal,table,sim,pins,req['abstract_work'],files);pred['approved_goal_pin']=tp;files['prediction.json']=pred;summary=pred
    else:
        mpath=args.prior_recovery_proof;need(mpath and args.prior_recovery_proof_sha256,'E_PIN','exact previous pre-execution manifest required')
        m=pinned_file(mpath,args.prior_recovery_proof_sha256,read_json);need(m['schema']=='bind.flow-evidence-collection-v1'and m['program']==program,'E_PIN','prior prediction manifest differs')
        need(len(m['files'])<=64 and sum(r['bytes']for r in m['files'])<=8*1024*1024,'E_RESOURCE','prior prediction bounded')
        for r in m['files']:
            f=r['file'];need(Path(f).name==f and f not in files,'E_PIN','invalid prior member');files[f]=pinned_file(mpath.parent/f,r['sha256'],read_json)
        pred=files['prediction.json'];need(m['summary']==pred and pred['schema']=='bind.comparison-repair-prediction-v1'and pred['program']==program and pred['site']==req['site'] and pred['domain_sha256']==d['sha256']and pred['approved_goal_pin']==tp and pred['actual_core_sha256']==CORE_SHA and pred['components']==pins and pred['case_count']==len(cases)and pred['work_bound']==req['abstract_work'],'E_PIN','prior static evidence scope differs')
        # Caller pin alone is not proof that a static receipt was produced by
        # the actual analyzer. Recompute the bounded candidate matrix before
        # any VM run, from current source and independent goal only.
        rederived_files={}
        rederived=analyze(core,source,program,req,path,n,entry,cases,controls,goal,table,sim,pins,req['abstract_work'],rederived_files)
        rederived['approved_goal_pin']=tp
        need(rederived==pred and all(files.get(k)==v for k,v in rederived_files.items()),'E_PIN','prior static candidate proof differs from actual rederivation')
        if not pred['unique_within_explicit_scope']:summary={'schema':'bind.comparison-repair-actual-v1','program':program,'status':'E_PENDING','proposal':None,'reason':'no unique evidenced conditional candidate','actual_cases':[],'publication':'not_published'}
        else:summary=verify(core,source,program,req,path,n,entry,cases,controls,goal,tp,table,sim,alignment,causal,pins,pred,files)
        files['actual.json']=summary
    files['request.json']=req;files['independent-target.json']=goal;files['exact-domain.json']=doc
    need(raw(core)==CORE_SHA and raw(Path(d['path']))==d['sha256']and flow_evidence.verify_components()==pins,'E_PIN','authority or engine changed')
    scope=flow_evidence.emit_dir(args.preview_evidence_output,files,[],summary)
    return {'ok':summary['status']!='E_PENDING','program':program,'diagnosis':summary,'manifest_sha256':scope['manifest_sha256'],'publication':'not_published',**({'code':'E_PENDING'}if summary['status']=='E_PENDING'else {})},1 if summary['status']=='E_PENDING'else 0
