"""Bounded finite actual exploration over the existing checked Program,
interpreter, branch analyzer, virtual simulation, and target-alignment engines.
No invented branch semantics, scheduler, evaluator, probability, or host grant.
"""
from __future__ import annotations
import copy,itertools,os,tempfile
from pathlib import Path
from experiments.object_view import Error,need,canon,sha
import flow_evidence,flow_view,flow_analysis,flow_trace
import goal_trace_alignment
import frame_condition
import guided_search
import guided_interactions
import shape_search
import interval_search

MAX_CASES=32
MAX_COLLECTION=24*1024*1024
MAX_BUDGET=32_000_000

def register(subs,core_default):
    p=subs.add_parser('explore',help='actual finite-input domain and virtual simulation; not global path proof')
    loc=p.add_mutually_exclusive_group(required=True)
    loc.add_argument('--source',type=Path);loc.add_argument('--workspace',type=Path)
    p.add_argument('--pin',type=Path);p.add_argument('--historical',action='store_true')
    p.add_argument('--root');p.add_argument('--checked-evidence',type=Path)
    p.add_argument('--core',type=Path,default=core_default);p.add_argument('--core-sha256')
    p.add_argument('--scenarios',type=Path,required=True)
    p.add_argument('--scenarios-sha256',required=True,help='exact raw finite-domain definition digest')
    p.add_argument('--output',type=Path,required=True,help='new evidence directory')
    p.add_argument('--max-executions',type=int,default=32)
    p.add_argument('--max-total-budget',type=int,default=MAX_BUDGET,help='hard aggregate configured budget bound before dispatch')
    p.add_argument('--analysis',choices=('declared','none'),default='declared')
    p.add_argument('--approved-target',type=Path);p.add_argument('--approved-target-sha256')

def route(container,path):
    for key in path:
        if isinstance(container,dict):
            need(type(key)is str and key in container,'E_INPUT','finite domain path must already exist in explicit base data')
        elif isinstance(container,list):
            need(type(key)is int and 0<=key<len(container),'E_INPUT','finite domain array position outside explicit base data')
        else:raise Error('E_INPUT','finite domain path crosses non-container')
        container=container[key]
    return container

def finite_cases(doc,sim):
    """Only explicit finite data/ranges, no input law or inferred type cast.
    Translate into the existing simulation suite; the old engine validates all
    scenario settings and performs actual execution.
    """
    if doc.get('schema')=='bind.interval-search-v1':
        return interval_search.accept(doc,sim)
    if doc.get('schema')=='bind.shape-search-v1':
        return shape_search.accept(doc,sim)
    if doc.get('schema')=='bind.interaction-search-v1':
        return guided_interactions.accept(doc,sim)
    if doc.get('schema')=='bind.predicate-search-v1':
        return guided_search.accept(doc,sim)
    if doc.get('schema')=='bind.simulation-cases-v1':
        return doc['entry'],sim.expand(doc),{'kind':'explicit_existing_simulation_suite'}
    need(isinstance(doc,dict) and set(doc)=={'schema','entry','base','domains'} and doc['schema']=='bind.finite-input-domain-v1','E_INPUT','unknown finite-domain schema')
    need(isinstance(doc['entry'],str) and doc['entry'] and isinstance(doc['base'],dict) and set(doc['base'])<=sim.FIELDS,'E_INPUT','invalid explicit base scenario')
    base={**copy.deepcopy(sim.DEFAULT),**copy.deepcopy(doc['base'])}
    domains=doc['domains'];need(isinstance(domains,list) and 1<=len(domains)<=8,'E_RESOURCE','one to eight explicit finite axes')
    axes=[];total=1
    for row in domains:
        need(isinstance(row,dict) and set(row) in ({'path','values'},{'path','range'}),'E_INPUT','axis must define exactly one finite set or integer range')
        path=row['path'];need(isinstance(path,list) and 1<=len(path)<=16 and all(type(k)is str or type(k)is int and k>=0 for k in path),'E_INPUT','invalid finite axis path')
        need(type(path[0])is str and path[0] in sim.FIELDS,'E_INPUT','finite axis must select explicit scenario data')
        route(base,path) # no invented fields, roots, or array extensions
        if 'values'in row:
            values=row['values'];need(isinstance(values,list) and 1<=len(values)<=MAX_CASES,'E_RESOURCE','finite values bound')
        else:
            r=row['range'];need(isinstance(r,dict) and set(r)=={'min','max','step'} and all(type(x)is int for x in r.values()),'E_INPUT','integer range is inclusive min/max with positive step')
            lo,hi,step=r['min'],r['max'],r['step'];need(-(1<<63)<=lo<=hi<(1<<63) and 0<step<1<<63,'E_INPUT','i64 finite range bound')
            count=(hi-lo)//step+1;need(count<=MAX_CASES,'E_RESOURCE','integer range exceeds finite case cap')
            values=[lo+i*step for i in range(count)]
        need(len({canon(v)for v in values})==len(values),'E_INPUT','duplicate finite axis value')
        p=tuple(path);need(not any(p[:len(q)]==q or q[:len(p)]==p for q,_ in axes),'E_INPUT','overlapping or duplicate finite domain paths')
        axes.append((p,values));total*=len(values);need(total<=MAX_CASES,'E_RESOURCE','finite Cartesian product exceeds 32 cases; explicitly narrow the domain')
    axes.sort(key=lambda z:canon(list(z[0])));items=[]
    for i,vs in enumerate(itertools.product(*(v for _,v in axes))):
        scenario=copy.deepcopy(base)
        for (path,_),value in zip(axes,vs):
            par=route(scenario,path[:-1]);par[path[-1]]=copy.deepcopy(value)
        items.append({'id':'domain/'+str(i),**scenario})
    existing={'schema':'bind.simulation-cases-v1','entry':doc['entry'],'cases':items}
    return doc['entry'],sim.expand(existing),{'kind':'exhaustive_explicit_cartesian_product','axes':[{'path':list(p),'values':v}for p,v in axes],'configured_count':total}

def outcome(a):
    if not isinstance(a,dict):return 'unknown'
    status=a.get('status','unknown');code=a.get('code')
    if code in ('E_BUDGET','E_DEPTH','E_RESOURCE','E_TIMEOUT','E_WAITING','E_STEP_LIMIT','E_TURN_LIMIT'):return 'incomplete_resource_or_wait'
    if a.get('ok') is True and status=='returned':return 'returned'
    if status in ('failed','error','cancelled') and code not in ('E_RUNTIME','E_ENGINE','E_GATE'):return 'observed_error_or_terminal_outcome'
    return 'unknown'

def target_case(target,entry,journal,alignment,graph,causal,target_pin=None,*,checked_ir=None):
    if target is None:return {'status':'not_requested'},None
    case=journal['input'];a=journal['result'].get('actual')
    if frame_condition.has_profile(target):
        if not journal['result'].get('trace_available'):return {'status':'unknown','reason':'frame condition requires exact retained actual journal'},None
        ev,_=flow_evidence.load_journal(journal,sha(journal),graph['program'],graph['checked'],causal)
        if ev is None:return {'status':'unknown','reason':'no exact actual frame journal'},None
        fr=frame_condition.observe(target,target_pin,graph,journal)
        issues=[x for c in fr['conditions']for x in c['violations']]
        return {'status':fr['status'],'target_case_id':None,'first_issue':issues[0]if issues else None},fr
    if goal_trace_alignment.has_profile(target):
        if not journal['result'].get('trace_available'):return {'status':'unknown','reason':'runtime leaf requires retained actual trace'},None
        ev,_=flow_evidence.load_journal(journal,sha(journal),graph['program'],graph['checked'],causal)
        if ev is None:return {'status':'unknown','reason':'no exact actual runtime leaf journal'},None
        obs,mapping=goal_trace_alignment.align_runtime_case(target,graph,journal,ev,ev.report(),alignment,causal,checked_ir=checked_ir)
        issues=[r for r in obs.get('items',[]) if r['status']in ('conflict','missing','extra')]
        order_issues=[r for r in mapping['causal']['required_relations']if r['status']=='conflict']
        return ({'status':obs['status'],'target_case_id':obs.get('case_id'),'first_issue':issues[0]if issues else order_issues[0]if order_issues else None,
                'mapped_occurrences':len(mapping.get('mapped_occurrences',[])),'causal_status':mapping['causal']['status']},
                {'schema':'bind.runtime-leaf-finite-case-v1','observations':obs,'runtime_leaf_alignment':mapping})
    # An ordinary concrete ApprovedFlow input case has no separately approved
    # virtual-cell/post/cancel/time lock. Never treat a changed scheduler
    # environment as the same independently specified scenario.
    if case['scheduler']:return {'status':'unknown','reason':'target case lacks independently pinned virtual environment assumptions'},None
    if not a or a.get('ok') is not True or a.get('status')!='returned':
        return {'status':'unknown','reason':'no complete normal result for independent value comparison'},None
    matches=[c for c in target['cases']if c['input_sha256']==journal['args_sha256'] and target['root_def_id']==entry]
    if len(matches)!=1:return {'status':'unknown','reason':'no unique independently specified concrete input case'},None
    c=matches[0];doc={'args':case['args'],'result':a['value']}
    complete=[ch['id']for ch in target['channels']if ch.get('path') and ch['path'][0] in doc]
    actual=alignment.align_case(target,c['id'],doc,approved_target_sha256=sha(target),complete_channels=complete,
        provenance={'kind':'actual finite interpreted simulation journal','program':graph['program'],
                    'checked_ir_sha256':graph['checked']['checked_ir_sha256'],'journal_sha256':journal['journal_sha256']})
    issues=[r for r in actual.get('items',[])if r.get('status') in ('conflict','missing','extra')]
    status='conflict' if actual.get('status')=='conflict' or issues else actual.get('status','unknown')
    return {'status':status,'target_case_id':c['id'],'first_issue':issues[0]if issues else None},actual

def adjacent_sensitivity(domain,files,summaries):
    """Actual one-axis pair observations. Adjacent means neighboring *declared*
    values, not a continuity/monotonicity theorem. Count changes are not an
    inferred instruction order, and identical counts do not prove same path."""
    axes=domain.get('axes',[])
    if not axes:return []
    actual=[]
    for row in summaries:
        if row.get('status')!='actual_traced' or row.get('coverage_complete') is not True or row.get('outcome') not in ('returned','observed_error_or_terminal_outcome'):continue
        j=files[row['file']];a=j['result']['actual'];t=a['trace']
        values=[route(j['input'],z['path'])for z in axes]
        count={(b['definition'],b['pc'],b['path']):(b['true_count'],b['false_count'])for b in t['branches']}
        actual.append((row,j,a,values,count))
    pairs=[]
    for axis,z in enumerate(axes):
        index={canon(v):i for i,v in enumerate(z['values'])};groups={}
        for row,j,a,vs,count in actual:
            k=canon([v for i,v in enumerate(vs)if i!=axis]);groups.setdefault(k,{})[index[canon(vs[axis])]]=(row,j,a,vs,count)
        for group in groups.values():
            for i in sorted(group):
                if i+1 not in group:continue
                r,j,a,v,c=group[i];rr,jj,aa,vv,cc=group[i+1]
                diffs=[]
                for k in sorted(set(c)|set(cc)):
                    old=c.get(k,(0,0));new=cc.get(k,(0,0))
                    if old!=new:diffs.append({'definition':k[0],'pc':k[1],'path':k[2],'before_true_false':list(old),'after_true_false':list(new)})
                returned=a.get('status')=='returned' and aa.get('status')=='returned'
                changed_value=returned and sha(a.get('value'))!=sha(aa.get('value'))
                changed_terminal=(a.get('status'),a.get('code'))!=(aa.get('status'),aa.get('code'))
                if not(diffs or changed_value or changed_terminal):continue
                pairs.append({'axis_path':z['path'],'before':v[axis],'after':vv[axis],
                    'left':{'case':r['case'],'file':r['file'],'journal_sha256':j['journal_sha256'],'result_value_sha256':sha(a['value'])if a.get('status')=='returned' else None},
                    'right':{'case':rr['case'],'file':rr['file'],'journal_sha256':jj['journal_sha256'],'result_value_sha256':sha(aa['value'])if aa.get('status')=='returned' else None},
                    'normal_return_value_changed':changed_value,'terminal_status_changed':changed_terminal,
                    'actual_branch_count_changes':diffs[:12],'branch_count_changes_omitted':max(0,len(diffs)-12),
                    'scope':'same other declared axes and two complete actual case traces; no inferred causality or interval property'})
    return pairs

def invoke(args,*,Workspace,exact_config,read_json,pin_validate,file_pin,core_identity,core_input,core_call,verify_core_pin,write_bound):
    need((args.workspace is not None)or not(args.historical or args.root or args.checked_evidence),'E_INPUT','historical/root/checked evidence require workspace')
    need(not args.historical or args.pin is not None,'E_PIN','historical exploration requires exact ProgramPin')
    need(type(args.max_executions)is int and 1<=args.max_executions<=MAX_CASES and type(args.max_total_budget)is int and 1<=args.max_total_budget<=MAX_BUDGET,'E_RESOURCE','finite exploration global resource bounds')
    need(bool(args.approved_target)==bool(args.approved_target_sha256),'E_PIN','independent target requires external canonical digest')
    need(not os.path.lexists(args.output) and args.output.parent.is_dir(),'E_OUTPUT','new derived output directory required')
    alignment,_,_,causal,sim,component_pins=flow_evidence.components()
    actual_suite_sha=sim.sha_file(args.scenarios);need(actual_suite_sha==args.scenarios_sha256,'E_PIN','finite domain raw digest differs')
    definition=sim.read(args.scenarios);entry,cases,domain=finite_cases(definition,sim)
    need(sim.sha_file(args.scenarios)==actual_suite_sha,'E_PIN','finite domain changed during admission')
    need(all(x['budget']<=10_000_000 and x['max_turns']<=10_000_000 for _,x in cases),'E_RESOURCE','per-case dispatch/turn ceiling')
    ws=None
    try:
        if args.workspace:
            ws=Workspace(exact_config(args.workspace),write=False);need(ws.kind!='flat','E_PENDING','guarded flat workspace has no verified trace/checked projection yet')
            program=read_json(args.pin)if args.pin else ws.head_pin();source=ws.query_input(program,args.historical)['source']
        else:
            source=read_json(args.source);program=file_pin(source)
            if args.pin:pin_validate(read_json(args.pin),program)
        target,target_pin=flow_evidence.target_object(args,read_json)
        core,engine_hash=core_identity(args)
        with tempfile.TemporaryDirectory(prefix='bind-finite-explore-')as d:
            work=Path(d);(work/'checked').mkdir()
            cmd,envelope,irfile=core_input(args,program,source,ws,work,core,'check' if ws else 'translate')
            admitted,rc=core_call(cmd,core,engine_hash);verify_core_pin(admitted,program,envelope)
            need(rc==0 and admitted['ok'],'E_FLOW_UNSUPPORTED','actual lossless checked admission failed: '+str(admitted.get('message','unknown'))[:200])
            if envelope:
                ir=read_json(irfile);transport=irfile;c={**envelope['checked'],'scope_root_def_id':envelope['scope_root_def_id']}
                lock={'kind':'checked-ir','expected_canonical_sha256':c['checked_ir_sha256'],'revision':program['revision'],
                      'authority':{'program_pin':program,'evidence_sha256':sha(envelope),'scope':'previous_checked_evidence_exact_ir_projection_not_live_store_lookup'}}
            else:
                ir=admitted.get('ir');need(admitted.get('checked_ir_serializable') is True and isinstance(ir,dict),'E_FLOW_UNSUPPORTED','source-only extended program lacks lossless branch projection')
                transport=work/'source.json';c={'program':program,'checked_ir_sha256':sha(ir),'checked_ir_raw_sha256':sha(ir),
                    'resolved_graph_sha256':admitted.get('resolved_graph_sha256'),'scope_root_def_id':ir['functions'][ir['entry']]['id'],
                    'compiler_sha256':engine_hash,'checker_sha256':engine_hash}
                need(c['checked_ir_sha256']==admitted.get('checked_ir_sha256'),'E_PIN','actual source translation digest differs')
                lock={'kind':'source','expected_canonical_sha256':program['source_sha256'],'revision':1,'authority':None}
            lock.update(core_sha256=engine_hash,raw_program_sha256=sim.sha_file(transport))
            need(sha(ir)==c['checked_ir_sha256'] and entry in {f['id']for f in ir['functions']},'E_PIN','entry or actual checked IR outside admitted scope')
            if envelope:need(lock['raw_program_sha256']==c['checked_ir_raw_sha256'],'E_PIN','checked transport hash differs')
            graph=flow_view.derive(source,ir,program,c,entry if domain.get('kind')=='bounded_structural_neighborhood' and domain.get('flow_scope')=='entry' else None,'full')
            abstract=None;bov=None;analysis_status='not_requested'
            if args.analysis=='declared':
                try:
                    abstract=flow_analysis.declared_analysis(ir,graph,admitted,engine_hash)
                    bov=flow_analysis.overlay(graph,abstract,'actual_declared_analysis');analysis_status='partial'
                except (Error,ValueError,KeyError,RuntimeError)as e:analysis_status='unknown:'+str(e)[:300]
            interval=domain['kind']=='bounded_relational_interval_search'
            interval_prediction=None
            interval_risk=None
            if interval:
                need(args.analysis=='declared' and abstract is not None,'E_FLOW_UNSUPPORTED','interval search requires real same-pin abstract analysis')
                need(target is None or not (frame_condition.has_profile(target) or goal_trace_alignment.has_profile(target)),'E_TARGET_UNSUPPORTED','interval normal-result profile requires ordinary target cases')
                proposals,interval_prediction=interval_search.predict(ir,graph,abstract,entry,cases,domain,args.max_executions,args.max_total_budget,sim)
                interval_risk=interval_search.predict_target_risk(interval_prediction,cases[0][1],target,target_pin)
                cases+=proposals
            structural=domain['kind']=='bounded_structural_neighborhood'
            prediction=None
            if structural:
                shape_search.admit_program(ir,graph,entry)
                need(target is None or not (frame_condition.has_profile(target) or goal_trace_alignment.has_profile(target)), 'E_TARGET_UNSUPPORTED', 'shape search currently accepts ordinary independently pinned result observations; typed runtime leaf/frame goals need their own exact environment gate')
                prediction=shape_search.predict(ir,graph,abstract,entry,cases,target,domain.get('abstract_profile','legacy'))
            interaction=domain['kind']=='bounded_interaction_search'
            guided=domain['kind']=='predicate_guided_one_leaf_search' or interaction;search=None;cached_seed=None
            if guided:
                if not interaction or domain['profile']=='predicate_argument_pairs':
                    need(args.analysis=='declared' and abstract is not None,'E_FLOW_UNSUPPORTED','guided argument search requires actual same-pin static branch analysis')
                    f=next(f for f in ir['functions']if f['id']==entry)
                    need(ir.get('schema')==1 and not f['effect_mask'] and not f['requires_atomic'] and not f.get('type_params'),'E_FLOW_UNSUPPORTED','guided argument search supports only pure non-generic schema1 entry')
                if interaction:guided_interactions.admit_program(ir,graph,entry,domain)
                need(cases[0][1]['budget']<=args.max_total_budget,'E_RESOURCE','guided seed exceeds configured total dispatch budget')
                name,base=cases[0]
                cached_seed=sim.run_case(core,transport,lock,entry,base)
                seed_journal=sim.journal_for(lock,entry,name,base,cached_seed)
                seed_overlay=flow_trace.overlay(graph,ir,seed_journal)if cached_seed.get('trace_available') else None
                planner=guided_interactions if interaction else guided_search
                proposals,search=planner.generate(ir,graph,abstract,entry,base,domain,cached_seed.get('actual')or{},seed_overlay,outcome(cached_seed.get('actual')),args.max_executions,args.max_total_budget,sim)
                cases+=proposals
                domain['generated_cases']=len(proposals)
            # Scope all checked control edges, including zero observations.
            rows={}
            nodes={n['id']:n for n in graph['nodes']}
            for e in graph['edges']:
                if e['kind']=='control' and e.get('role')in('branch_true','branch_false'):
                    g=e['guard'];k=(g['def_id'],g['pc'],g['path'],g['condition'])
                    rows[k]={'locator':{'definition':k[0],'pc':k[1],'path':k[2],'condition':k[3]},'successor_pc':nodes[e['to']]['pc'],
                        'static':(bov or {}).get('edge_annotations',{}).get(k,{'analysis_status':'unknown'}),'actual_count':0,
                        'observed_cases':[],'known_zero_cases':0,'unknown_cases':0}
            files={'flow.json':graph,'run-input.json':transport.read_bytes(),'finite-domain.json':definition}
            if envelope:files['checked-input-evidence.json']=envelope
            if abstract:files['branch-analysis.json']=abstract
            if interval:
                files['interval-prediction.json']=interval_prediction
                files['interval-predicted-risk.json']=interval_risk
            structure=alignment.align_structure(target,graph,approved_target_sha256=sha(target),program=program,checked_sha256=c['checked_ir_sha256'])if target and not frame_condition.has_profile(target) else None
            if structure:files['target-structure.json']=structure
            summaries=[];witnesses=[];faults=[];target_issues=[];static_conflicts=[];configured_budget=0;trace_complete_cases=0;definite_cases=0;executed=0
            bytes_used=sum(len(x if isinstance(x,bytes)else canon(x))for x in files.values())
            need(bytes_used<=MAX_COLLECTION//2,'E_RESOURCE','checked flow too large for safe finite evidence bundle')
            for i,(name,case) in enumerate(cases):
                if executed>=args.max_executions or configured_budget+case['budget']>args.max_total_budget:
                    summaries.append({'case':name,'args_sha256':sha(case['args']),'status':'not_executed_domain_budget_bound'});continue
                configured_budget+=case['budget'];executed+=1
                r=cached_seed if guided and i==0 else sim.run_case(core,transport,lock,entry,case);journal=sim.journal_for(lock,entry,name,case,r)
                jbytes=canon(journal);a=r.get('actual');out=outcome(a)
                row={'case':name,'args_sha256':journal['args_sha256'],'actual_status':r['status'],'outcome':out}
                # Keep complete case inputs/journal, never claim omitted cases
                # as negative observations. Push omitted result into unknown.
                if bytes_used+len(jbytes)>MAX_COLLECTION//2:
                    row.update(status='actual_run_not_retained_output_bound');summaries.append(row);continue
                file=f'case-{i:03d}.json';files[file]=journal;bytes_used+=len(jbytes)
                row.update(file=file,journal_sha256=journal['journal_sha256'],result_status=a.get('status')if a else None,
                           code=a.get('code')if a else None,steps=a.get('steps')if a else None)
                if r.get('trace_available'):
                    # Reuse actual flow overlay to check every branch locator,
                    # successor, count, trace pin and omission bound.
                    ov=flow_trace.overlay(graph,ir,journal)
                    if ov['coverage_complete']:trace_complete_cases+=1
                    if ov['coverage_complete'] and out in ('returned','observed_error_or_terminal_outcome'):definite_cases+=1
                    row.update(status='actual_traced',coverage_complete=ov['coverage_complete'],event_stream_complete=ov['event_stream_complete'],omitted_events=ov['omitted_events'])
                    for k,ed in rows.items():
                        v=ov['edge_annotations'].get(k,{})
                        if v.get('actual_status')=='observed':
                            ed['actual_count']+=v['count'];ed['observed_cases'].append(name)
                        elif v.get('actual_status')=='unobserved_in_this_run' and out in ('returned','observed_error_or_terminal_outcome'):ed['known_zero_cases']+=1
                        else:ed['unknown_cases']+=1
                    if abstract:
                        b={'program':program,'checked_ir_sha256':c['checked_ir_sha256'],'entry':entry,
                           'input_sha256':journal['args_sha256'],'result_sha256':sha(a.get('value')),'journal_sha256':journal['journal_sha256'],'actual_core_sha256':engine_hash}
                        alignment_run=alignment.overlay_branch_prediction(graph,abstract,program=program,checked_sha256=c['checked_ir_sha256'],actual_args=case['args'],entry=entry,trace=a['trace'],trace_binding=b)
                        for conflict in alignment_run.get('prediction_conflicts',[])[:8]:
                            static_conflicts.append({'case':name,'journal_sha256':journal['journal_sha256'],'evidence':conflict})
                else:
                    row['status']='actual_or_transport_unknown_no_trace'
                    for ed in rows.values():ed['unknown_cases']+=1
                if out=='observed_error_or_terminal_outcome':
                    faults.append({'case':name,'journal_sha256':journal['journal_sha256'],'code':a.get('code'),'status':a.get('status'),'path':a.get('path'),'scope':'actual terminal fault/cancellation witness, not an independently specified business violation'})
                t,detail=target_case(target,entry,journal,alignment,graph,causal,target_pin if interaction else None,checked_ir=ir)
                row['target']=t
                if detail:
                    fname=f'target-{i:03d}.json';v=canon(detail)
                    if bytes_used+len(v)<=MAX_COLLECTION//2:files[fname]=detail;bytes_used+=len(v);row['target_file']=fname
                    else:row['target']={'status':'unknown','reason':'target evidence output bound'}
                if row['target']['status']=='conflict':
                    target_issues.append({'case':name,'journal_sha256':journal['journal_sha256'],'args_sha256':journal['args_sha256'],'target_case_id':t['target_case_id'],'first_issue':t['first_issue'],'scope':'actual finite independently specified value counterexample; not inferred source fix'})
                summaries.append(row)
            retained=[x for x in summaries if x.get('status')=='actual_traced']
            unexplored=len(cases)-len(retained)
            for ed in rows.values():
                # Partial runs/omitted cases cannot close an edge negatively.
                observed=ed['observed_cases'];ed['unknown_cases']=len(cases)-len(observed)-ed['known_zero_cases']
                if observed:
                    ed['finite_status']='observed'
                    # Actual replayable witness by case and journal; no path reconstruction from a CFG.
                    name=observed[0];row=next(x for x in retained if x['case']==name)
                    ed['witness']={'case':name,'journal_sha256':row['journal_sha256'],'file':row['file']}
                elif guided:ed['finite_status']='unknown_not_observed_in_bounded_guided_search'
                elif ed['known_zero_cases']==len(cases):ed['finite_status']='not_seen_in_complete_explicit_cases'
                else:ed['finite_status']='unknown_unexecuted_or_incomplete_cases'
            all_pairs=[] if interaction or structural or interval else adjacent_sensitivity(domain,files,summaries);pairs=all_pairs[:32]
            conflict=bool(target_issues or static_conflicts or structure and structure.get('status')=='conflict')
            analysis_conflict=False
            complete=definite_cases==len(cases) and (not guided or search['status']=='bounded_candidates')
            if interaction:
                search['actual_observations']=guided_interactions.observations(search,files,summaries)
                search['observed_combination_specific_groups']=sum(r['status']=='observed_combination_specific'for r in search['actual_observations'])
                search['combination_only_target_conflict_groups']=sum(r.get('combination_only_independent_target_conflict') is True for r in search['actual_observations'])
                files['interaction-search.json']=search
            elif guided:
                search['actual_observations']=guided_search.observations(search,files,summaries,rows)
                search['actual_boundary_observations']=guided_search.boundary_observations(search,files,summaries)
                search['actual_new_branch_cases']=sum(r['status']=='observed_new_branch'for r in search['actual_observations'])
                files['predicate-search.json']=search
            summary={'schema':'bind.actual-finite-exploration-v1','program':program,'checked_ir_sha256':c['checked_ir_sha256'],
                'entry':entry,'scenario_raw_sha256':actual_suite_sha,'domain':domain,'engine_sha256':engine_hash,'components':component_pins,
                'configured_cases':len(cases),'executed_cases':executed,'retained_actual_traces':len(retained),'definite_complete_cases':definite_cases,
                'unknown_or_unexecuted_cases':len(cases)-definite_cases,'configured_dispatch_budget_used':configured_budget,
                'coverage_status':('selected_candidates_executed_global_unknown'if complete else 'guided_search_partial_or_unknown')if guided else 'complete_only_for_explicit_cases'if complete else 'partial_or_unknown',
                'analysis_status':analysis_status,'branches':list(rows.values()),'cases':summaries,
                'actual_fault_witnesses':faults,'independent_target_counterexamples':target_issues,'static_actual_contradictions':static_conflicts,
                'observed_one_axis_changes':pairs,'observed_pair_count':len(all_pairs),'observed_pairs_omitted':len(all_pairs)-len(pairs),
                'target_structure_status':structure['status']if structure else 'not_requested',
                'status':'conflict'if conflict else 'observed_bounded_guided_search'if complete and guided else 'observed_finite_domain'if complete else 'partial',
                'scope':('actual selected complete two-axis controls only; unobserved combinations and edges globally unknown' if interaction else 'actual selected one-leaf predicate-guided candidates only; unobserved edges globally unknown')if guided else 'actual finite explicit inputs and virtual settings only; not a global proof, probability or guessed business repair'}
            if interval:
                comparison=interval_search.compare(interval_prediction,graph,files,summaries)
                files['interval-comparison.json']=comparison
                analysis_conflict=any(x['prediction_comparison']=='actual_conflict' or bool(x['observed_condition_conflicts']) for x in comparison['observations'])
                summary['interval_search']={'prediction_file':'interval-prediction.json','prediction_sha256':sha(interval_prediction),
                    'comparison_file':'interval-comparison.json','comparison_sha256':sha(comparison),'risk_file':'interval-predicted-risk.json','risk_sha256':sha(interval_risk),'conditional_goal_risk':interval_risk.get('counts'),'global_completeness':False,
                    'authorized_point_count':interval_prediction['authorized_point_count'],'conditional_singleton_points':interval_prediction['conditional_singleton_points'],'unknown_points':interval_prediction['unknown_points'],
                    'actual_projection_changes':sum(x['status']=='actual_projection_change' for x in comparison['boundary_pairs']),
                    'actual_prediction_matches':sum(x['prediction_comparison']=='actual_match'for x in comparison['observations']),
                    'actual_prediction_conflicts':sum(x['prediction_comparison']=='actual_conflict'or bool(x['observed_condition_conflicts']) for x in comparison['observations']),
                    'independent_goal_status':'not_requested'if target is None else 'conflict'if target_issues else 'observed_matching_cases_only'if all(x.get('target',{}).get('status')=='observed_match'for x in summaries)else 'partial_unknown',
                    'repair':comparison['repair']}
                summary['coverage_status']='selected_interval_points_observed_global_unknown'if complete else 'interval_search_partial_or_unknown'
                summary['scope']=comparison['scope']
                summary['status']='analysis_contradiction'if analysis_conflict else 'conflict'if conflict else 'observed_bounded_interval_search'if complete else 'partial'
            if structural:
                structures=shape_search.observe(domain,prediction,files,summaries)
                files['shape-search.json']=structures
                contrasts=shape_search.contrast(source,ir,graph,domain,files,summaries)
                files['shape-contrasts.json']=contrasts
                if prediction.get('engine')=='collections-v1':
                    from predict_collections import compare as compare_prediction
                    comparison=compare_prediction(prediction,graph,files,summaries)
                    files['shape-prediction-comparison.json']=comparison
                    analysis_conflict=any(x['normal_result']=='actual_conflict' or x['contradictions'] for x in comparison['cases'])
                summary['shape_search']={'file':'shape-search.json','sha256':sha(structures),'global_completeness':False,'contrast_file':'shape-contrasts.json','contrast_sha256':sha(contrasts),'candidate_count':len(domain['proposals']),'observed_new_branch_cases':sum(x['status']=='observed_new_branch'for x in structures['observations']),'independent_conflicts':sum(x['target']['status']=='conflict'for x in structures['observations']),'independent_unknown':None if not target else sum(x['target']['status']=='unknown'for x in structures['observations']),'independent_goal_status':'not_requested'if not target else 'conflict'if target_issues else 'partial_unknown'if any(x.get('target',{}).get('status') not in ('observed_match',)for x in summaries) else 'observed_matching_cases_only'}
                if prediction.get('engine')=='collections-v1':
                    summary['shape_search']['conditional_prediction_comparison']={'file':'shape-prediction-comparison.json','sha256':sha(comparison),'actual_exact_normal_matches':sum(x['normal_result']=='actual_match'for x in comparison['cases']),'actual_exact_normal_conflicts':sum(x['normal_result']=='actual_conflict'for x in comparison['cases']),'conditional_contradiction_cases':sum(bool(x['contradictions'])for x in comparison['cases'])}
                summary['coverage_status']='selected_shape_neighborhood_observed_global_unknown'if complete else 'shape_search_partial_or_unknown'
                summary['scope']=structures['scope']
                summary['status']='analysis_contradiction'if analysis_conflict else 'observed_bounded_shape_search'if complete and not conflict else 'conflict'if conflict else 'partial'
            if interaction:
                summary['interaction_search']={'file':'interaction-search.json','sha256':sha(search),'selected_count':len(search['selected']),'observed_combination_specific_groups':search['observed_combination_specific_groups'],'combination_only_target_conflict_groups':search['combination_only_target_conflict_groups'],'global_completeness':False}
            elif guided:summary['guided_search']={'file':'predicate-search.json','sha256':sha(search),'selected_count':len(search['selected']),'actual_new_branch_cases':search['actual_new_branch_cases'],'global_completeness':False}
            need(sim.sha_file(args.scenarios)==actual_suite_sha and flow_evidence.verify_components()==component_pins,'E_PIN','domain/evidence component identity changed')
            if ws:ws.read(program,args.historical)
            files['exploration.json']=summary
            # Existing exclusive derived evidence directory publisher. The
            # multi-case summary is not a single-run repair manifest.
            manifest=flow_evidence.emit_dir(args.output,files,[],summary)
            return {'ok':not conflict and not analysis_conflict and complete,'program':program,'entry':entry,
                'status':summary['status'],'configured_cases':len(cases),'executed_cases':executed,'definite_complete_cases':definite_cases,
                'observed_edges':sum(bool(r['observed_cases'])for r in rows.values()),'unknown_or_unexecuted_cases':len(cases)-definite_cases,
                'actual_fault_witnesses':faults,'independent_target_counterexamples':target_issues,
                'static_actual_contradictions':static_conflicts,'observed_one_axis_change_count':len(all_pairs),**({'interaction_search':summary['interaction_search']}if interaction else {'guided_search':summary['guided_search']}if guided else {}),**({'shape_search':summary['shape_search']}if structural else {}),**({'interval_search':summary['interval_search']}if interval else {}),'manifest_sha256':manifest['manifest_sha256'],'output':str(args.output),
                **({'code':'E_FLOW_CONFLICT'}if conflict else {'code':'E_ANALYSIS_CONTRADICTION'}if analysis_conflict else {'code':'E_EXPLORATION_PARTIAL'}if not complete else {})},(1 if conflict or analysis_conflict or not complete else 0)
    finally:
        if ws:ws.close()
