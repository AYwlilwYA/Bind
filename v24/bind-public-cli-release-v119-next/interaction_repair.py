"""Read-only composition of actual bounded interaction evidence, existing
frame diagnosis and existing Project preview, then actual finite VM rerun.
No independent editor, repair algorithm, verifier, approval or commit route.
"""
from __future__ import annotations
import copy,hashlib,re,os,subprocess,tempfile,shutil
from pathlib import Path
from experiments.object_view import Error,need,canon,sha
import flow_evidence,frame_condition,frame_repair,flow_trace,guided_interactions
from goal_alignment_view import pinned_file
MAX_BYTES=4*1024*1024
MAX_CASES=12
MAX_BUDGET=500000
FLOOR=20*1024*1024
HEX=re.compile('[0-9a-f]{64}\\Z')
HERE=Path(__file__).resolve().parent

def exact_hash(x):return isinstance(x,str)and HEX.fullmatch(x) is not None

def read_collection(directory,h,read_json):
    d=Path(directory);m=pinned_file(d/'manifest.json',h,read_json)
    need(m.get('schema')=='bind.flow-evidence-collection-v1','E_PIN','expected actual finite evidence collection')
    table={};size=0
    for r in m['files']:
        n=r['file'];need(set(r)=={'file','bytes','sha256'} and isinstance(n,str) and Path(n).name==n and n not in table and type(r['bytes'])is int and r['bytes']>=0 and exact_hash(r['sha256']),'E_PIN','invalid bounded evidence member')
        f=d/n;need(not f.is_symlink() and f.is_file() and f.stat().st_size==r['bytes'] and flow_evidence.rawsha(f)==r['sha256'],'E_PIN','actual collection member changed')
        size+=r['bytes'];need(size<=MAX_BYTES,'E_RESOURCE','small interaction repair collection bound');table[n]=r
    need(len(table)<=64,'E_RESOURCE','small collection file bound')
    def load(n):
        need(n in table,'E_SCOPE','required actual evidence missing: '+n)
        return pinned_file(d/n,table[n]['sha256'],read_json,max_bytes=MAX_BYTES)
    s=load('exploration.json');g=load('flow.json');transport=load('run-input.json')
    need(s==m['summary'] and s.get('schema')=='bind.actual-finite-exploration-v1' and g['program']==s['program']==m['program'] and g['checked']['program']==s['program'] and g['checked']['checked_ir_sha256']==s['checked_ir_sha256'],'E_PIN','actual collection/flow/ProgramPin differs')
    return {'directory':d,'manifest_sha256':h,'summary':s,'graph':g,'transport':transport,'load':load,'table':table,'size':size}

def actual_cases(coll,target,tp,pin,core_sha,*,original):
    """Recheck actual evidence and same independent frame target, not source
    inference. All requested controls must be complete, ordinary pure roots."""
    s,g,t,load,table=(coll[k]for k in ('summary','graph','transport','load','table'))
    need(s['program']==pin and s['engine_sha256']==core_sha,'E_PIN','actual run engine or program mismatch')
    need(s['entry']==target['root_def_id'] and s['configured_cases']==s['executed_cases']==s['definite_complete_cases']==len(s['cases']) and 1<=len(s['cases'])<=MAX_CASES,'E_PENDING','all bounded actual controls must be complete')
    _,_,_,causal,sim,pins=flow_evidence.components()
    need(s['components']==pins,'E_ENGINE','actual collection engine pins differ')
    checked=None
    if original:
        need(sha(t)==s['checked_ir_sha256'],'E_PIN','original actual checked IR differs')
        checked=load('checked-input-evidence.json')
        need(checked['program']==pin and checked['checked']['checked_ir_sha256']==s['checked_ir_sha256'],'E_PIN','actual checked source envelope differs')
    else:need(sha(t)==pin['source_sha256'],'E_PIN','actual candidate source transport differs')
    cases={};journals={};summaries=[];total=0
    for c in s['cases']:
        name=c['case'];need(name not in cases and c.get('status')=='actual_traced' and c.get('coverage_complete') is True and c.get('event_stream_complete') is True and c.get('outcome')=='returned','E_PENDING','all exact controls need complete normal actual traces')
        j=load(c['file']);a=j['result']['actual'];lock=j['lock']
        need(j['case']==name and j['entry']==s['entry'] and j['journal_sha256']==c['journal_sha256'] and j['args_sha256']==c['args_sha256'] and lock['core_sha256']==core_sha and lock['raw_program_sha256']==table['run-input.json']['sha256'] and a.get('checked_ir_sha256')==s['checked_ir_sha256'],'E_PIN','actual control journal/IR identity differs')
        if original:need(lock['kind']=='checked-ir' and lock['authority']['evidence_sha256']==sha(checked),'E_PIN','original authority evidence does not match actual journal')
        else:need(lock['kind']=='source','E_PIN','isolated preview must be exact candidate source')
        sim.checked_scenario(j['input']);need(not j['input']['scheduler'] and j['input']['trace_limit']<=512,'E_PENDING','frame preview profile requires bounded pure synchronous controls')
        total+=j['input']['budget'];need(total<=MAX_BUDGET,'E_RESOURCE','control replay dispatch bound')
        ev,_=flow_evidence.load_journal(j,table[c['file']]['sha256'],pin,g['checked'],causal)
        need(ev is not None and ev.run==j['journal_sha256'] and ev.t.get('coverage_complete') and ev.t.get('event_stream_complete'),'E_PIN','actual complete evidence mismatch')
        if original:
            ov=flow_trace.overlay(g,t,j);need(ov['coverage_complete'] and ov['event_stream_complete'],'E_PIN','original checked overlay differs')
        actual=frame_condition.observe(target,tp,g,j)
        need(actual['status'] in ('observed_match','conflict'),'E_PENDING','independent frame observation unknown')
        detail=load(c['target_file'])
        # Ordinary existing explicit finite cases did not include the
        # optional GoalPin in the frame output; the exact target digest
        # was still pinned. Require all same fields; recompute against the
        # original exact independent pin here (never manufacture approval).
        compare=copy.deepcopy(actual)
        if not original and detail.get('approved_goal_pin') is None:compare['approved_goal_pin']=None
        need(detail==compare and c['target']['status']==actual['status'],'E_PIN','actual per-case independent frame receipt differs')
        cases[name]={'journal':j,'frame':actual,'actual':a,'summary':c};journals[c['file']]=j;summaries.append(c)
    need(flow_evidence.rawsha(coll['directory']/'manifest.json')==coll['manifest_sha256'] and flow_evidence.verify_components()==pins,'E_PIN','evidence identity changed')
    return cases,journals,summaries,total

def restored_value(old):
    """Expected *comparison* only: original complete output except precisely
    observed missing protected subtrees restored from the supplied independent
    before-boundary data. Refuse other differences; not a generated policy."""
    result=copy.deepcopy(old['actual']['value']);args=old['journal']['input']['args'];seen=set();paths=[]
    for c in old['frame']['conditions']:
        need(not c['omitted_violations'],'E_PENDING','omitted frame violations')
        for v in c['violations']:
            p=v['path'];rule=c['definition'];before=frame_condition.get(args,[rule['before']['port_id'],*rule['before']['path'],*p])
            dest=[*rule['after']['path'],*p]
            need(v['kind']=='preserved_subtree_missing' and v.get('before_present') is True and v.get('after_present') is False and 'before'in v and before is not frame_condition.MISSING and canon(before)==canon(v['before']) and dest and type(dest[-1])is str,'E_PENDING','not fully witnessed original protected record field loss')
            parent=frame_condition.get(result,dest[:-1])
            need(type(parent)is dict and dest[-1]not in parent and tuple(dest)not in seen,'E_PENDING','ambiguous or overlapping restoration comparison path')
            seen.add(tuple(dest));parent[dest[-1]]=copy.deepcopy(before);paths.append(dest)
    return result,paths

def diagnose(args,ws,program,source,read_json):
    need(ws.kind=='relationship' and ws.bundle_expr is not None and sha(source)==program['source_sha256'],'E_PENDING','interaction repair requires same existing relationship authority and pinned expression editor')
    need(args.observed_flow is not None and args.approved_target is not None and args.preview_core is not None and exact_hash(args.preview_core_sha256) and args.preview_evidence_output is not None,'E_PIN','exact interaction collection, independent approved goal, original core and new isolated preview evidence path required')
    need(not(args.repair_roles or args.connection_gate or args.tested or args.prior_recovery_proof),'E_SCOPE','interaction diagnosis refuses unrelated repair/commit evidence')
    target,tp=flow_evidence.target_object(args,read_json)
    need(tp is not None and frame_condition.has_profile(target),'E_SCOPE','same explicitly pinned independently approved frame goal required')
    core=args.preview_core.resolve();core_sha=args.preview_core_sha256
    need(core.is_file() and flow_evidence.rawsha(core)==core_sha,'E_PIN','original exact interpreter executable required for preview')
    out=args.preview_evidence_output.absolute()
    need(not os.path.lexists(out) and out.parent.is_dir(),'E_OUTPUT','new derived preview evidence directory required')
    if args.candidate_output:need(not os.path.lexists(args.candidate_output) and args.candidate_output.parent.is_dir(),'E_OUTPUT','new private candidate path required')
    coll=read_collection(args.observed_flow,args.observed_flow_sha256,read_json);s=coll['summary'];g=coll['graph'];ir=coll['transport']
    search=coll['load']('interaction-search.json')
    need(search.get('schema')=='bind.bounded-interaction-search-v1' and search.get('profile')=='predicate_argument_pairs' and search['global_completeness'] is False and search['program']==program and search['checked_ir_sha256']==s['checked_ir_sha256'] and s['interaction_search']['sha256']==sha(search),'E_PIN','actual same-pin pure argument interaction evidence required')
    # All old inputs taken from the actual journal, not supplied by a human or
    # synthesized from paths in this repair operation.
    cases,journals,summaries,total=actual_cases(coll,target,tp,program,core_sha,original=True)
    observed=guided_interactions.observations(search,journals,summaries)
    need(observed==search['actual_observations'],'E_PIN','rederived actual interaction controls differ')
    report={'schema':'bind.interaction-frame-repair-v1','program':program,'approved_goal_pin':tp,'approved_target_sha256':sha(target),
          'approved_spec_sha256':ws.impl.policy.hash,'observed_manifest_sha256':args.observed_flow_sha256,'checked_ir_sha256':s['checked_ir_sha256'],'preview_runtime_sha256':core_sha,
          'status':'pending','publication':'not_published','candidate_count':0,'proposal':None,
          'scope':'existing strict frame repair proof consensus over all observed combination-only conflicts, actual same-core six-control style isolated candidate validation, not full independent policy gate/approval'}
    # A valid report may contain unknown groups; no proposed unique repair
    # when unobserved controls or other failure families could change it.
    if any(x.get('status')=='unknown'for x in observed):
        report['reason']='interaction control evidence incomplete; no reliable repair';return report
    groups=[x for x in observed if x.get('combination_only_independent_target_conflict') is True]
    conflict_names={n for n,c in cases.items()if c['frame']['status']=='conflict'}
    covered={x['cases']['combined']for x in groups}
    if not groups or conflict_names!=covered:
        report['reason']='no uniquely localized combination-only frame conflict, or another failure family remains';return report
    # Scope the preview to all retained control cases of all admitted groups.
    control_names={n for group in groups for n in group['cases'].values()}
    if control_names!=set(cases):
        report['reason']='other selected actual cases lie outside complete qualifying controls';return report
    from relations import relations,at
    proposals=[]
    for n in sorted(covered):
        case=cases[n];d=frame_repair.suggest(source,program,target,tp,g,ir,case['journal'],case['frame'],relations,at)
        proposals.append({'case':n,'report':d})
    report['per_conflict_diagnoses']=proposals
    suggestions=[x['report']['suggestion']for x in proposals if x['report']['candidate_count']==1 and x['report']['suggestion']is not None]
    if len(suggestions)!=len(proposals) or len({canon(x['delta'])for x in suggestions})!=1:
        report['reason']='existing frame repair cannot prove one identical minimal delta across every actual conflict';return report
    delta=suggestions[0]['delta'];adapter=ws.bundle_expr;adapter.validate_component(ws.c['editor_sha256'])
    candidate,_,impact=adapter.edit_plan(source,ws.impl.policy,delta)
    need(sha(candidate)==impact['candidate_bundle_sha'],'E_PIN','actual existing Project candidate digest differs')
    if ws.head_pin()==program:
        preview=ws.preview(program,delta);need(preview['candidate_source_sha256']==sha(candidate),'E_PIN','current Project preview candidate differs')
        preview={k:v for k,v in preview.items()if k!='preview_token'}
    else:
        preview={'schema':'bind.historical-project-expression-preview-v1','program':program,'request':delta,'candidate_source_sha256':sha(candidate),'impact':impact,'status':'historical_unvalidated_proposal_not_committable','spec_sha256':ws.impl.policy.hash}
    report.update(candidate_count=1,proposal={'delta':delta,'candidate_source_sha256':sha(candidate),'actual_project_preview':preview},control_groups=[x['cases']for x in groups])
    expected={}
    for name,c in cases.items():
        try:expected[name]=restored_value(c)
        except Error as e:report.update(reason=str(e));return report
    # No approving or committing anything. Run the existing actual finite
    # explorer in a private source-only candidate view, preserving each
    # unique original control scenario exactly. Source pin is distinct from
    # the live/historical ProgramPin, so no publication evidence is forged.
    suite={'schema':'bind.simulation-cases-v1','entry':s['entry'],'cases':[{'id':name,**copy.deepcopy(c['journal']['input'])}for name,c in cases.items()]}
    candidate_sha=sha(candidate);file_pin={'store_id':None,'revision':'sha256:'+candidate_sha,'snapshot_sha256':None,'source_sha256':candidate_sha,'source_schema':candidate['schema']}
    cli=HERE/'bind';cli_sha=flow_evidence.rawsha(cli)
    need(shutil.disk_usage(tempfile.gettempdir()).free>=FLOOR+MAX_BYTES and shutil.disk_usage(out.parent).free>=FLOOR+MAX_BYTES,'E_RESOURCE','small isolated preview disk floor')
    with tempfile.TemporaryDirectory(prefix='bind-frame-interaction-preview-')as d:
        w=Path(d);src=w/'candidate.json';src.write_bytes(canon(candidate));scenario=w/'controls.json';scenario.write_bytes(canon(suite));private=w/'actual'
        target_path=w/'approved.json';target_path.write_bytes(canon({'object':target,'pin':tp}))
        cmd=[str(cli),'explore','--source',str(src),'--scenarios',str(scenario),'--scenarios-sha256',flow_evidence.rawsha(scenario),'--approved-target',str(target_path),'--approved-target-sha256',tp['approved_sha256'],'--core',str(core),'--core-sha256',core_sha,'--analysis','none','--max-executions',str(len(cases)),'--max-total-budget',str(total),'--output',str(private)]
        try:r=subprocess.run(cmd,capture_output=True,timeout=60)
        except subprocess.TimeoutExpired:
            report['reason']='actual isolated preview timed out; no validated suggestion';return report
        need(flow_evidence.rawsha(cli)==cli_sha and flow_evidence.rawsha(core)==core_sha and len(r.stdout)<=2*1024*1024,'E_ENGINE','preview CLI/core identity or response bound')
        try:result=__import__('json').loads(r.stdout)
        except (ValueError,UnicodeError):
            report['reason']='actual preview transport unavailable';return report
        report['actual_preview_cli']={**result,'output':str(out)};report['actual_preview_returncode']=r.returncode
        if not private.is_dir() or not result.get('manifest_sha256'):
            report['reason']='actual preview produced no verifyable collection';return report
        preview_coll=read_collection(private,result['manifest_sha256'],read_json)
        # Preserve actual candidate run even on negative; no forged success,
        # no new accepted version. Copy only the strictly bounded collection
        # to one new directory, never overwrite an existing path.
        need(shutil.disk_usage(out.parent).free>=FLOOR+preview_coll['size']+65536,'E_RESOURCE','preview publication disk floor')
        shutil.copytree(private,out)
        report['candidate_program_pin']=file_pin;report['candidate_checked_ir_sha256']=preview_coll['summary']['checked_ir_sha256'];report['preview_manifest_sha256']=result['manifest_sha256']
        if r.returncode or result.get('ok')is not True:
            report['reason']='actual isolated candidate did not satisfy all independent preview cases';return report
        new,_,_,_=actual_cases(preview_coll,target,tp,file_pin,core_sha,original=False)
        need(set(new)==set(cases),'E_PIN','isolated preview did not rerun exactly original controls')
        rows=[]
        for name,c in cases.items():
            n=new[name];want,paths=expected[name]
            same=n['journal']['input']==c['journal']['input']
            equals=canon(n['actual']['value'])==canon(want)
            rows.append({'case':name,'args_sha256':c['journal']['args_sha256'],'same_whole_actual_scenario':same,'original_journal_sha256':c['journal']['journal_sha256'],'candidate_journal_sha256':n['journal']['journal_sha256'],
                         'original_target_status':c['frame']['status'],'candidate_target_status':n['frame']['status'],'candidate_exact_approved_goal_pin':n['frame']['approved_goal_pin'],
                         'restored_missing_paths':paths,'every_other_observed_output_equal':equals,'expected_comparison_value_sha256':sha(want),'actual_candidate_value_sha256':sha(n['actual']['value']),
                         'original_steps':c['actual']['steps'],'candidate_steps':n['actual']['steps']})
        report['actual_control_validation']=rows
        if not all(x['same_whole_actual_scenario'] and x['candidate_target_status']=='observed_match'and x['every_other_observed_output_equal'] for x in rows):
            report['reason']='candidate changed another observed output or failed the same independent goal; no validated repair';return report
    ws.read(program,historical=args.historical)
    need(flow_evidence.rawsha(coll['directory']/'manifest.json')==args.observed_flow_sha256,'E_PIN','original observed collection changed during preview')
    # Still not full approved policy or a tested/publish token.
    report.update(status='unique_candidate_observed_controls_match_not_committable',reason=None,
                  fresh_full_policy_gate='not_run_no_publication',preview_cases=len(cases),program_unchanged=True)
    if args.candidate_output:
        with args.candidate_output.open('xb')as f:f.write(canon(candidate))
        report['candidate_file']=str(args.candidate_output)
    return report
