"""Evidence-directed repair admission for the existing public workspace CLI.
No alternate source store/editor/VM; a repair is an explicit stable delta on
one exact current ProgramPin. Only the existing Project may publish.
"""
from __future__ import annotations
import copy, hashlib, re
from pathlib import Path
from experiments.object_view import Error, need, canon, sha
import flow_evidence

HEX=re.compile(r'[0-9a-f]{64}\Z')
MAX_COLLECTION=24*1024*1024
EMPTY_ROLES={'schema':'bind-repair-role-declarations-v1','endpoints':[],
             'provenance':'no role declaration supplied; no implicit name/type guessing'}

def role_flags(p):
    p.add_argument('--repair-roles',type=Path,help='explicit host role declaration, never inferred from names')
    p.add_argument('--repair-roles-sha256',help='trusted canonical role declaration digest')

def register(subs):
    p=subs.add_parser('repair',help='propose/test an exact repair; explicit commit only with tested receipt')
    p.add_argument('phase',choices=('propose','test','commit','diagnose'))
    scope=p.add_mutually_exclusive_group(required=True);scope.add_argument('--workspace',type=Path);scope.add_argument('--source',type=Path,help='immutable file view; only exact causal diagnosis, never commit')
    p.add_argument('--pin',type=Path,required=True)
    r=p.add_mutually_exclusive_group(required=True)
    r.add_argument('--request');r.add_argument('--request-file',type=Path)
    role_flags(p)
    p.add_argument('--connection-gate',type=Path)
    p.add_argument('--tested',type=Path,help='exact external JSON receipt from repair test')
    p.add_argument('--tested-sha256',help='trusted raw SHA-256 of tested receipt')
    p.add_argument('--observed-flow',type=Path,help='previous actual unified flow-evidence collection directory')
    p.add_argument('--observed-flow-sha256',help='trusted raw manifest SHA-256')
    p.add_argument('--approved-target',type=Path)
    p.add_argument('--approved-target-sha256')
    p.add_argument('--prior-recovery-proof',type=Path,help='prior exact actually tested recovery (read-only evidence, never a commit token)')
    p.add_argument('--prior-recovery-proof-sha256')
    p.add_argument('--historical',action='store_true',help='explicit historical frame diagnosis only, no publication')
    p.add_argument('--candidate-output',type=Path,help='new derived frame suggestion source file only')
    p.add_argument('--preview-core',type=Path,help='exact original actual core for interaction diagnosis isolated preview')
    p.add_argument('--preview-core-sha256',help='trusted original core SHA256')
    p.add_argument('--preview-evidence-output',type=Path,help='new actual isolated preview evidence directory')

def digest(s,what):
    need(isinstance(s,str) and HEX.fullmatch(s) is not None,'E_PIN','trusted '+what+' SHA-256 required')
    return s

def load_exact(path,h,read_json):
    digest(h,'evidence raw')
    p=Path(path);need(not p.is_symlink() and p.is_file() and p.stat().st_size<=MAX_COLLECTION,
                      'E_RESOURCE','bounded regular evidence file required')
    return flow_evidence.load_exact(p,h,read_json)

def make_planner(args,request,read_json,ConnectionGate):
    # This import occurs only after the public Workspace has selected the
    # same patched generalized relations module as ProgramAuthority.
    from repair_planner import ExplicitRoles, choose_repairs
    require_pair=bool(args.repair_roles)==bool(args.repair_roles_sha256)
    need(require_pair,'E_PIN','explicit roles require exact canonical digest')
    if args.repair_roles:
        doc=read_json(args.repair_roles);h=digest(args.repair_roles_sha256,'role declaration')
    else:doc=EMPTY_ROLES;h=sha(doc)
    roles=ExplicitRoles(doc,h);gate=None
    if request.get('choice')=='unique_role':
        need(args.connection_gate is not None and args.repair_roles is not None,'E_PENDING',
             'unique-role repair needs an explicit role declaration and pinned semantic.connect interface')
        gate=ConnectionGate(read_json(args.connection_gate),Path(args.connection_gate).parent)
    elif args.connection_gate is not None:
        # An irrelevant component must not influence a default-based repair.
        raise Error('E_INPUT','connection gate is for unique-role repair only')
    return roles,gate,choose_repairs

def plan(args,ws,program,source,request,read_json,ConnectionGate):
    need(ws is not None and ws.kind=='relationship','E_PENDING','repair is admitted for relationship workspace; other profiles require a checked identity-preserving adapter')
    need(sha(source)==program['source_sha256'],'E_STALE','repair source differs from selected ProgramPin')
    ws.read(program)
    roles,gate,choose_repairs=make_planner(args,request,read_json,ConnectionGate)
    _,fixed,req,report=choose_repairs(program,ws.impl.policy,source,request,roles,gate)
    if fixed is not None:
        from repair_relation_adapter import edit_plan,components
        component_lock=components()
        original=ws.edit_plan
        # The exact public workspace preview consumes the same explicit
        # planner extension, confined to this call.
        try:
            ws.edit_plan=edit_plan;preview=ws.preview(program,req)
        finally:ws.edit_plan=original
        need(preview['status']=='unvalidated_proposal' and preview['candidate_source_sha256']==report['candidate_source_sha256']==sha(fixed),
             'E_STALE','repair and existing semantic preview candidate differ')
        report['actual_workspace_preview']=preview
        report['repair_components']=component_lock
        report['repair_token']=sha({'planner_token':report['repair_token'],'workspace_preview_token':preview['preview_token'],
                                   'engine_pins':ws.impl.engine.pins,'repair_components':component_lock})
        report['scope']='exact current ProgramPin, uniquely evidenced repair candidate, not yet executed or published'
    return fixed,req,report

def query(args,ws,program,source,request,read_json,ConnectionGate):
    need(set(request)=={'relation','intent'} and isinstance(request['intent'],dict), 'E_QUERY','repair query requires one explicit missing-port intent')
    need(not args.historical,'E_STALE','repair query needs current authority head')
    _,_,r=plan(args,ws,program,source,request['intent'],read_json,ConnectionGate)
    return {'ok':True,'program':program,'query':{'relation':'repair','proposal':r,'publication':'not_published'}},0

def build_test_receipt(program,report,gate):
    identity={'schema':'bind.repair-tested-v1','program':program,
              'repair_token':report['repair_token'],'request':report['intent'],'candidate_source_sha256':report['candidate_source_sha256'],
              'approved_spec_sha256':report['approved_spec_sha256'],'gate_sha256':sha(gate)}
    return {**identity,'test_token':sha(identity),'gate':gate,'status':'actually_tested_not_published'}

def consume_test(args,program,report,engine,read_json):
    need(args.tested is not None and args.tested_sha256,'E_PENDING','explicit repair commit requires pinned repair test receipt')
    outer=load_exact(args.tested,args.tested_sha256,read_json)
    t=outer.get('tested')
    need(outer.get('ok') is True and isinstance(t,dict) and outer.get('program')==program,'E_STALE','tested receipt belongs to another authority or failed')
    gate=t.get('gate')
    need(isinstance(gate,dict) and gate.get('status')=='tested' and gate.get('pins')==engine.pins and gate.get('program_sha')==report['candidate_source_sha256']
         and gate.get('spec_sha')==report['approved_spec_sha256'] and gate.get('observed') and all(x.get('passed') is True for x in gate['observed']),'E_GATE','tested receipt candidate/policy/engine/cases do not align')
    need(t==build_test_receipt(program,report,gate),'E_STALE','test receipt differs from exact reconstructed repair')
    # The receipt is caller-pinned evidence, NOT authentication of an old
    # execution, authorization, or a permission to skip current real gates.
    return t

def observed_flow(args,expected_program,source,read_json):
    need(args.observed_flow is not None and args.observed_flow_sha256 and args.approved_target and args.approved_target_sha256,
         'E_PIN','observed flow manifest and separate target object require explicit pins')
    directory=Path(args.observed_flow);m=load_exact(directory/'manifest.json',args.observed_flow_sha256,read_json)
    need(m['schema']=='bind.flow-evidence-collection-v1' and m['program']==expected_program and m['summary']['program']==expected_program,
         'E_STALE','flow evidence is not this exact ProgramPin/draft source view')
    need(len(m['files'])<=32 and sum(r['bytes'] for r in m['files'])<=MAX_COLLECTION,'E_RESOURCE','flow collection bound')
    files={}
    for r in m['files']:
        n=r['file'];need(isinstance(n,str) and Path(n).name==n and n not in files and set(r)=={'file','sha256','bytes'},'E_PIN','invalid collection member')
        p=directory/n;need(p.stat().st_size==r['bytes'],'E_PIN','flow evidence size differs')
        files[n]=load_exact(p,r['sha256'],read_json)
    refs={r['file']:r for r in m['files']}
    target,_=flow_evidence.target_object(args,read_json)
    need(sha(target)==m['summary']['target']['approved_target_sha256'],'E_PIN','same target revision required')
    g=files['flow.json'];journal=files['journal.json'];report=files['target-report.json']
    checked=g['checked'];need(g['program']==expected_program and report['program']==expected_program and report['checked_ir_sha256']==checked['checked_ir_sha256'],'E_PIN','same checked flow/target report required')
    need(report['target']['sha256']==sha(target),'E_PIN','target report independent object mismatch')
    if expected_program['store_id'] is None:
        need(files['run-input.json']==source and sha(source)==expected_program['source_sha256'],'E_PIN','private draft actual run source differs')
    _,_,_,causal,_,pins=flow_evidence.components()
    ev,_=flow_evidence.load_journal(journal,refs['journal.json']['sha256'],expected_program,checked,causal)
    need(ev is not None and report['actual_provenance']['journal_sha256']==ev.run,'E_PIN','target report differs from actual journal')
    need(m['summary']['components']==pins,'E_ENGINE','flow component identity changed')
    issue=m['summary']['repair']['first_goal_issue']
    # No causal derivation by chronology or names: each non-null mapped branch
    # must name an actual exact observed row with matching condition/successor.
    occurrence=issue.get('occurrence') if isinstance(issue,dict) else None
    if occurrence:
        act=occurrence.get('actual_activation')
        if act:
            rows={e['seq']:e for e in ev.events}
            for b in act['branches']:
                e=rows.get(b['seq'])
                need(e and e['kind']=='branch' and e['definition']==b['def_id'] and all(e[k]==b[k] for k in ('path','pc','condition','context','successor_pc')),'E_PIN','proposed witness is not an actual branch')
    need(flow_evidence.verify_components()==pins,'E_ENGINE','flow components changed during repair observation')
    # Separate independently pinned goal, actually observed evidence, and
    # authority policy. Finite observation conflict is not a unique rule edit.
    return {'program':expected_program,'manifest_sha256':args.observed_flow_sha256,'checked_ir_sha256':checked['checked_ir_sha256'],
            'actual_journal_sha256':ev.run,'independent_target_sha256':sha(target),'target_case_id':report['case_id'],
            'status':report['overall_alignment_status'],'first_goal_issue':issue,
            'causal':report['actual_causal_alignment'],'branch_summary':report['actual_branch_overlay'],
            'scope':'caller-pinned previous actual flow collection; no new proof, no target approval, no inferred order or edit'}

def first_difference(expected,actual):
    # Generic value-path diagnostic, independent of inventory naming.
    pending=[([],expected,actual)]
    while pending:
        path,a,b=pending.pop()
        if not isinstance(a,(dict,list)) and a==b and type(a)==type(b):continue
        if isinstance(a,dict) and isinstance(b,dict) and set(a)==set(b):
            pending.extend((path+[k],a[k],b[k]) for k in reversed(sorted(a)));continue
        if isinstance(a,list) and isinstance(b,list) and len(a)==len(b):
            pending.extend((path+[i],a[i],b[i]) for i in reversed(range(len(a))));continue
        def outline(x):
            return x if len(canon(x))<=4096 else {'value_sha256':sha(x),'omitted':True}
        return {'path':path,'expected':outline(a),'actual':outline(b)}
    return None

def diagnostic(args,ws,program,source,request,read_json,file_pin):
    from relations import edit_plan, relations, at, Error as ProjectError
    need(ws.kind=='relationship','E_PENDING','same-pin relationship diagnosis currently admitted')
    need(not args.tested and not args.repair_roles and not args.connection_gate,'E_INPUT','business diagnosis never accepts automatic repair choice tokens')
    if request=={'op':'observe_goal'}:
        need(args.observed_flow is not None,'E_INPUT','actual flow evidence required')
        observed=observed_flow(args,program,source,read_json)
        return {'schema':'bind.business-repair-diagnosis-v1','program':program,'observation':observed,
                'status':'pending_business_decision','suggestion':None,'reason':'actual outcome is evidence, not a unique business rule; no known exact source edit to reverse','publication':'not_published'}
    need(request.get('op')=='replace_primitive','E_PENDING','only exact single prior primitive edit supports a recovery suggestion')
    candidate,r,impact=edit_plan(source,ws.impl.policy,request)
    # Never reuse the base workspace pin for the private changed draft.
    draft=file_pin(candidate);old_node=at(source,relations(source)['origins'][request['definition_id']]['path']+request['relative_path'])
    new_node=at(candidate,r['origins'][request['definition_id']]['path']+request['relative_path'])
    need(old_node['op']==new_node['op']=='prim' and sha(old_node)==request['old_node_sha'] and impact['changed_definitions']==[request['definition_id']],'E_PENDING','exact single edit proof required')
    flow=observed_flow(args,draft,candidate,read_json) if args.observed_flow else None
    if args.prior_recovery_proof:
        proof=load_exact(args.prior_recovery_proof,args.prior_recovery_proof_sha256,read_json)
        # An old independently pinned proof is not a publication token. Use
        # only if every authority/policy/node/candidate identity matches.
        need(proof['schema']=='bind-business-repair-proposal-v1' and proof['base_program']==program
             and proof['approved_spec_sha256']==ws.impl.policy.hash and proof['mutant_source_sha256']==draft['source_sha256']
             and proof['old_node_sha']==sha(old_node) and proof['mutant_node_sha']==sha(new_node)
             and proof['suggestion']['replacement']==old_node and proof['actual_rechecked_candidate']==ws.read(program)['gate'],
             'E_STALE','prior recovery evidence is not the exact current base/draft/policy')
        counterexample=proof['counterexample'];failure=proof['actual_failed_case'];receipt=proof['actual_rechecked_candidate'];provenance='prior_actual_gate_exact_pinned_evidence'
    else:
        try:ws.impl.engine.verify(candidate,r)
        except ProjectError as e:
            need(e.code=='E_VALIDATOR' and hasattr(e,'evidence'),'E_PENDING','no actual value counterexample from independent policy')
            failure=e.evidence['failed_case'];m=e.evidence['mismatch'];counterexample=first_difference(m['expected'],m['actual'])
        else:raise Error('E_PENDING','actual configured independent cases did not contradict this candidate')
        receipt=ws.impl.engine.verify(source,relations(source));provenance='fresh_actual_gate'
    need(receipt['program_sha']==program['source_sha256'] and receipt['spec_sha']==ws.impl.policy.hash and all(x['passed'] for x in receipt['observed']),'E_GATE','previous accepted source lacks actual recovery evidence')
    ws.read(program)
    return {'schema':'bind.business-repair-diagnosis-v1','program':program,'private_draft':draft,
            'approved_spec_sha256':ws.impl.policy.hash,'status':'restoration_suggestion_requires_decision',
            'failed_case':failure,'counterexample':counterexample,'actual_flow':flow,'evidence_provenance':provenance,
            'suggestion':{'kind':'restore_exact_previous_primitive_in_private_draft','definition_id':request['definition_id'],
                'relative_path':request['relative_path'],'old_draft_node_sha':sha(new_node),'replacement':old_node,
                'restored_source_sha256':program['source_sha256'],'checked_gate':receipt,
                'reason':'same previously accepted source, not a guessed new business policy'},
            'publication':'not_published; failed draft is uncommitted, so restoring means discard/revert the private edit'}

def invoke(args,Workspace,exact_config,read_json,request_value,pin_validate,file_pin,ConnectionGate):
    request=request_value(args);need(isinstance(request,dict),'E_INPUT','repair request object required')
    need(bool(args.observed_flow)==bool(args.observed_flow_sha256) and bool(args.prior_recovery_proof)==bool(args.prior_recovery_proof_sha256)
         and bool(args.approved_target)==bool(args.approved_target_sha256),'E_PIN','supplied evidence requires exact host pin')
    need(args.phase=='diagnose' or not(args.observed_flow or args.prior_recovery_proof or args.approved_target),'E_INPUT','observational evidence only in diagnosis')
    need(args.phase=='commit' or not(args.tested or args.tested_sha256),'E_INPUT','tested receipt only for explicit commit')
    if args.phase=='diagnose' and request.get('op')=='search_data_leaf':
        from value_repair import invoke as value_search
        need(args.source is not None,'E_SCOPE','value repair only in immutable file view')
        source=read_json(args.source);program=pin_validate(read_json(args.pin),file_pin(source))
        return value_search(args,program,source,request,read_json)
    if args.phase=='diagnose' and request.get('op')=='search_comparison_operator':
        from comparison_repair import invoke as comparison_search
        need(args.source is not None,'E_SCOPE','comparison repair only in immutable file view')
        source=read_json(args.source);program=pin_validate(read_json(args.pin),file_pin(source))
        return comparison_search(args,program,source,request,read_json)
    if args.phase=='diagnose' and request.get('op')=='explain_interval_boundary':
        from interval_diagnosis import diagnose
        if args.source is not None:
            need(not args.historical,'E_SCOPE','file view is not a historical workspace')
            source=read_json(args.source);program=pin_validate(read_json(args.pin),file_pin(source))
            d=diagnose(args,program,source,request,read_json)
        else:
            ws=Workspace(exact_config(args.workspace),write=False)
            try:
                program=read_json(args.pin)if args.historical else pin_validate(read_json(args.pin),ws.head_pin())
                source=ws.query_input(program,args.historical)['source']
                d=diagnose(args,program,source,request,read_json)
                ws.read(program,args.historical)
            finally:ws.close()
        return {'ok':True,'program':program,'diagnosis':d,'publication':'not_published'},0
    if args.source is not None:
        need(args.phase=='diagnose' and request=={'op':'restore_event_bindings'},'E_SCOPE','file source supports only readonly causal binding diagnosis; no commit or policy write')
        from causal_repair import diagnose
        source=read_json(args.source);program=pin_validate(read_json(args.pin),file_pin(source))
        d=diagnose(args,program,source,read_json)
        ok=d['status']=='isolated_candidate_verified_not_committable'
        return {'ok':ok,'program':program,'diagnosis':d,'publication':'not_published',**({} if ok else {'code':'E_PENDING','error':d.get('reason','no unique admissible binding repair')})},0 if ok else 1
    frame=(args.phase=='diagnose'and request=={'op':'preserve_frame'})
    interaction=(args.phase=='diagnose'and request=={'op':'preserve_frame_interaction'})
    need(frame or interaction or not(args.historical or args.candidate_output),'E_SCOPE','historical/candidate-output only for readonly frame diagnosis')
    need(interaction or not(args.preview_core or args.preview_core_sha256 or args.preview_evidence_output),'E_SCOPE','isolated preview options only for actual interaction frame diagnosis')
    config=exact_config(args.workspace)
    ws=Workspace(config,write=args.phase=='commit')
    try:
        if interaction:
            from interaction_repair import diagnose
            program=read_json(args.pin)if args.historical else pin_validate(read_json(args.pin),ws.head_pin())
            source=ws.query_input(program,args.historical)['source']
            d=diagnose(args,ws,program,source,read_json)
            ok=d['status']=='unique_candidate_observed_controls_match_not_committable'
            return {'ok':ok,'program':program,'diagnosis':d,'publication':'not_published',**({}if ok else {'code':'E_PENDING','error':d.get('reason','no verified interaction repair')})},0 if ok else 1
        if frame:
            from frame_repair import diagnose
            program=read_json(args.pin)if args.historical else pin_validate(read_json(args.pin),ws.head_pin())
            source=ws.query_input(program,args.historical)['source']
            d=diagnose(args,ws,program,source,read_json)
            return {'ok':True,'program':program,'diagnosis':d,'publication':'not_published'},0
        program=pin_validate(read_json(args.pin),ws.head_pin());source=ws.query_input(program)['source']
        if args.phase=='diagnose':
            d=diagnostic(args,ws,program,source,request,read_json,file_pin);return {'ok':True,'program':program,'diagnosis':d},0
        fixed,delta,report=plan(args,ws,program,source,request,read_json,ConnectionGate)
        if args.phase=='propose':
            return {'ok':True,'program':program,'proposal':report,'publication':'not_published'},0
        if fixed is None:
            return {'ok':False,'code':'E_PENDING','error':'ambiguous, unknown or independent approval pending; no publication','program':program,'proposal':report},1
        from relations import Project, relations, Error as ProjectError
        checked=ws.impl.engine
        if args.phase=='test':
            try:g=checked.verify(fixed,relations(fixed))
            except ProjectError as e:
                return {'ok':False,'code':e.code,'error':str(e),'program':program,'proposal':report,
                        'failure':getattr(e,'evidence',None),'publication':'not_published'},1
            ws.read(program)
            need(g['program_sha']==report['candidate_source_sha256'] and g['spec_sha']==report['approved_spec_sha256'],'E_GATE','actual test source or independent policy mismatch')
            return {'ok':True,'program':program,'proposal':report,'tested':build_test_receipt(program,report,g),'publication':'not_published'},0
        tested=consume_test(args,program,report,checked,read_json)
        # Exact candidate digest is an actual pre-publication Project
        # precondition; whole program/unchanged independent policy are
        # revalidated in that Project and its existing SQLite CAS.
        with_project=Project(config['database'],ws.impl.policy,create=False)
        from repair_relation_adapter import publication_scope
        try:
            with publication_scope(with_project,report['candidate_source_sha256'],report['repair_components']):
                s=with_project.commit(program['store_id'],program['revision'],program['snapshot_sha256'],delta)
        finally:with_project.close()
        # Return the exact snapshot this CAS published. Another authorized
        # commit may already advance HEAD, which does not undo our success.
        p={'store_id':s['store_id'],'revision':s['revision'],'snapshot_sha256':sha(s),'source_sha256':sha(s['bundle']),'source_schema':s['bundle']['schema']}
        return {'ok':True,'program':p,'previous_program':program,'status':'committed_after_fresh_actual_gates','repair_token':report['repair_token'],
                'pretested_receipt_sha256':args.tested_sha256,'actual_gate':s['gate'],'impact':s['relation_report'],
                'approved_spec_sha256':report['approved_spec_sha256'],'publication':'existing_Project_CAS'},0
    finally:ws.close()
