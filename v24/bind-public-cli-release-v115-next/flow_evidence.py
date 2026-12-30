"""G05/G06/G07/G08 integration of the already shared real runtime/flow engines.
No evaluator, target authoring, edits, external grant, or speculative order.
"""
from pathlib import Path
import hashlib,importlib.util,sys,json,copy,os,tempfile
from experiments.object_view import Error,need,canon,sha
import flow_view,flow_analysis,flow_trace
import goal_trace_alignment
import frame_condition
ROOT=Path(__file__).resolve().parent.parent
PINS={
 'alignment':(ROOT/'bind-target-flow-probe/src/alignment.py','58a733ab21fe1b653fdc66c399ddc9b41b8ea80c1dc003df34f1dcd67fef9165'),
 'report':(ROOT/'bind-target-flow-probe/src/report.py','25a3102875679608c75dd98151cda33509d14341a0162f358c7166397e554465'),
 'causal_alignment':(ROOT/'bind-target-flow-probe/src/causal_alignment.py','a04ac5e54d94c389ce32c995c9edbecc778718f8635834fab8a8333fcebd59a7'),
 'causal':(ROOT/'bind-causal-evidence/src/causal.py','91f0d6c785bd987a6fddf030091889d12042b26a251d20c7019e71c483840da8'),
 'simulation':(ROOT/'bind-unified-simulation-next/simulate.py','78cbb1792008394850b673ae2bc17eff00959325ca39a8992c52d06fedc0f578')}
def rawsha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def verify_components():
    for k,(p,h) in PINS.items():need(p.is_file()and rawsha(p)==h,'E_ENGINE','flow evidence component changed: '+k)
    return {k:h for k,(_,h) in PINS.items()}
def components():
    hashes=verify_components();sys.path.insert(0,str(PINS['alignment'][0].parent))
    import alignment,report,causal_alignment
    for name,m in [('alignment',alignment),('report',report),('causal_alignment',causal_alignment)]:
        need(Path(m.__file__).resolve()==PINS[name][0].resolve(),'E_ENGINE','wrong pinned component '+name)
    def load(name):
        spec=importlib.util.spec_from_file_location('_bind_flow_'+name,PINS[name][0]);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
    return alignment,report,causal_alignment,load('causal'),load('simulation'),hashes
def register(q,command):
    q.add_argument('--evidence-dir',type=Path,help='new read-only derived evidence collection from actual run/checked flow')
    q.add_argument('--approved-target',type=Path,help='separately approved target object/view; not generated from implementation')
    q.add_argument('--approved-target-sha256',help='trusted canonical approved target OBJECT digest')
    q.add_argument('--refine-roles',action='store_true',help='derive exact finite role refinement through checked pure forwarding layers; target remains unchanged')
    q.add_argument('--target-case',help='approved concrete scenario ID (default exact unique input match)')
    q.add_argument('--target-occurrence',help='select actual occurrence issue/role')
    q.add_argument('--causal-evidence',type=Path,help='optional previously derived exact actual journal causal graph')
    q.add_argument('--causal-evidence-sha256',help='trusted raw SHA-256 of existing causal graph')
    if command=='run':
        q.add_argument('--branch-evidence',type=Path,help='optional pinned exact branch-analysis receipt; otherwise declared analysis')
        q.add_argument('--branch-evidence-sha256')
def requested(a):
    active=bool(getattr(a,'evidence_dir',None))
    extra=any(getattr(a,k,None) is not None for k in ('approved_target','approved_target_sha256','target_case','target_occurrence','causal_evidence','causal_evidence_sha256'))
    need(active or not(extra or getattr(a,'refine_roles',False)),'E_INPUT','target/causal/refinement evidence options require --evidence-dir')
    need(not getattr(a,'refine_roles',False) or a.approved_target,'E_INPUT','role refinement requires independent approved target')
    if active:
        d=a.evidence_dir.absolute();need(d.parent.is_dir()and not os.path.lexists(d),'E_OUTPUT','new evidence directory required')
        need(bool(a.approved_target)==bool(a.approved_target_sha256),'E_PIN','approved target object requires externally supplied canonical digest')
        need(not(a.target_case or a.target_occurrence)or a.approved_target,'E_INPUT','target case/occurrence requires approved target')
        need(bool(a.causal_evidence)==bool(a.causal_evidence_sha256),'E_PIN','causal evidence requires exact host digest')
        verify_components()
    return active
def prepare_run(a):
    if not requested(a):
        need(not(a.branch_evidence or a.branch_evidence_sha256),'E_INPUT','run branch-evidence needs --evidence-dir')
        return
    need(a.mode=='interpreted'and not(a.allow_host or a.stdlib_input or a.stdlib_output),'E_TARGET_UNSUPPORTED','actual evidence profile is interpreted virtual/no-host')
    need(bool(a.branch_evidence)==bool(a.branch_evidence_sha256),'E_PIN','branch evidence requires host digest')
    need(not a.causal_evidence,'E_INPUT','new run cannot borrow causal evidence from an old execution; query its existing journal instead')
    # Explicit actual settings rather than guessing current implicit defaults
    # in a later replay journal. Current core's standard bounds preserved.
    for k,v in [('budget',10_000_000),('max_frames',65536),('trace_limit',4096)]:
        if getattr(a,k)is None:setattr(a,k,v)
    a.scheduler=bool(a.scheduler or any(getattr(a,k)is not None for k in ('quantum','cells','post','cancel','until','max_turns')))
    if a.scheduler:
        for k,v in [('quantum',1),('max_turns',10_000_000),('cells','{}'),('post','[]'),('cancel','[]')]:
            if getattr(a,k)is None:setattr(a,k,v)
def load_exact(path,digest,read_json):
    need(rawsha(path)==digest,'E_PIN','external evidence file SHA differs')
    value=read_json(path);need(rawsha(path)==digest,'E_PIN','external evidence changed during read')
    return value
def target_object(a,read_json):
    if not a.approved_target:return None,None
    x=read_json(a.approved_target);pin=None
    if isinstance(x,dict)and 'goal_operation'in x:
        # Actual separate public goal view shape; not draft/head/approve or a
        # self-approval shortcut. Caller still pins canonical approved object.
        need(set(x)=={'ok','value','goal_operation','authority_scope','component_sha256'} and x['ok']is True and x['goal_operation']=='view' and
             x['authority_scope']=='independent_target_authoring_not_program_authority' and x['component_sha256']=='6943b05f986c6a3f3b9f197bdcf28c59889ef0a9dfc18b29fa6449a64e8cccbc' and
             isinstance(x['value'],dict)and {'pin','object','receipt'}<=set(x['value']),'E_TARGET','expected exact existing approved goal view envelope')
        x=x['value']
    if isinstance(x,dict)and 'object'in x and 'pin'in x:
        pin=x['pin'];t=x['object']
        need(pin.get('approved_sha256')==a.approved_target_sha256 and pin.get('target_id')==t.get('id') and pin.get('approved_revision')==t.get('revision'),'E_PIN','approved view exact pin differs')
        if 'receipt'in x and t.get('authority',{}).get('receipt_sha256'):need(sha(x['receipt'])==t['authority']['receipt_sha256'],'E_PIN','approval receipt digest differs')
    else:t=x
    need(isinstance(t,dict)and t.get('schema')=='bind.approved-flow-v1'and sha(t)==a.approved_target_sha256,'E_PIN','approved target canonical digest differs')
    # Scope is exact caller-pinned independent target, not self-approval or
    # proof of a live GoalStore lookup.
    for key in ('channels','nodes','cases'):
        v=t[key];need(isinstance(v,list)and len({r['id']for r in v})==len(v),'E_TARGET','duplicate target '+key)
    for case in t['cases']:
        obs=[r['id']for xs in case['observations'].values()for r in xs]
        need(len(set(obs))==len(obs),'E_TARGET','duplicate approved occurrence ID')
        need(all(e['from']in obs and e['to']in obs for e in case['edges']),'E_TARGET','dangling approved occurrence relation')
    return t,pin
def trace_view(program,actual,args_sha,engine):
    return {'program':program,'core':actual,'args_sha256':args_sha,'engine':{'sha256':engine}}
def make_run_journal(a,program,result,data,work,irfile,checked,transport,simulation):
    x=result['core'];trace=x.get('trace')
    need(isinstance(trace,dict)and trace.get('schema')=='bind.actual-flow-trace-v1'and isinstance(trace.get('events'),list),'E_TRACE','actual run did not return an admitted trace')
    source=(irfile if checked else work/'source.json')
    raw=rawsha(source);kind='checked-ir'if checked else 'source';key='checked_ir_sha256'if checked else 'source_sha256'
    expected=checked['checked']['checked_ir_sha256']if checked else program['source_sha256']
    need(x.get('input_raw_sha256')==raw and x.get(key)==expected and trace['program'].get(key)==expected,'E_PIN','actual trace execution transport/source differs')
    if checked:need(checked['program']==program and raw==checked['checked']['checked_ir_raw_sha256'] and x.get('revision')==program['revision'],'E_PIN','actual trace workspace revision differs')
    need(x.get('revision')==trace['program_revision']==trace['program']['revision'],'E_PIN','trace execution revision differs')
    need(x.get('mode')==('interpreted_scheduler'if a.scheduler else 'interpreted'),'E_PIN','actual execution mode differs from captured virtual settings')
    # Precisely the actual explicit CLI settings from this invocation.
    case={'args':data,'scheduler':a.scheduler,'cells':json.loads(a.cells)if a.cells is not None else {},
          'post':json.loads(a.post)if a.post is not None else [],'cancel':json.loads(a.cancel)if a.cancel is not None else [],
          'budget':a.budget,'max_frames':a.max_frames,'quantum':a.quantum if a.scheduler else 1,
          'max_turns':a.max_turns if a.scheduler else 10_000_000,'until':a.until,'trace_limit':a.trace_limit}
    simulation.checked_scenario(case)
    authority=None
    if checked:authority={'program_pin':program,'evidence_sha256':sha(checked),'scope':'actual_existing_authority_checked_evidence_exact_ir_projection'}
    lock={'core_sha256':result['engine']['sha256'],'raw_program_sha256':raw,'kind':kind,
          'expected_canonical_sha256':expected,'revision':x['revision'],'authority':authority}
    actual={'status':'actual_execution','exit':transport['returncode'],'trace_available':True,'actual':x,'stderr':transport['stderr']}
    journal=simulation.journal_for(lock,x['entry'],'actual-public-run',case,actual)
    return journal,source
def load_journal(receipt,raw_digest,program,checked,causal):
    # Consume complete actual journal only; legacy branch-only run wrappers
    # are still valid flow annotations but not causal/target-case evidence.
    if receipt.get('schema')!='bind.virtual-reexecution-journal-v1':return None,None
    lock=receipt['lock'];x=receipt['result']['actual']
    if checked and program['store_id'] is not None:
        need((lock.get('authority')or{}).get('program_pin')==program and lock['kind']=='checked-ir' and lock['expected_canonical_sha256']==checked['checked_ir_sha256']and lock['raw_program_sha256']==checked['checked_ir_raw_sha256']and lock['revision']==program['revision'],'E_PIN','journal workspace Program/IR mismatch')
    else:
        need(lock['kind']=='source'and lock['expected_canonical_sha256']==program['source_sha256']and x.get('source_sha256')==program['source_sha256'],'E_PIN','journal source-view identity differs')
    needed={'core_sha256','raw_program_sha256','kind','expected_canonical_sha256','revision','authority'}
    need(set(lock)==needed and sha(receipt['input']['args'])==receipt['args_sha256'],'E_PIN','journal argument/lock identity differs')
    obj=causal.Evidence(receipt,raw_digest,lock['core_sha256'])
    return obj,receipt
def checked_graph(program,source,x,checked,irfile,work,core,engine_hash,core_call,parse):
    if checked:
        ir=parse(irfile.read_bytes());c={**checked['checked'],'scope_root_def_id':checked['scope_root_def_id']}
        need(sha(ir)==c['checked_ir_sha256']and rawsha(irfile)==c['checked_ir_raw_sha256']and x.get('checked_ir_sha256')==c['checked_ir_sha256'],'E_PIN','run and exact checked flow IR differ')
        return flow_view.derive(source,ir,program,c,None,'full'),ir,x
    if x.get('checked_ir_serializable')is not True:
        return None,None,{'status':'unknown','reason':'actual constrained/mixed source has no lossless admitted checked projection'}
    f=work/'source.json';t,rc=core_call([str(core),'translate',str(f),'--expect-source-sha',program['source_sha256']],core,engine_hash)
    if rc or not t['ok']:return None,None,{'status':'unknown','reason':'actual source translation unavailable','code':t.get('code')}
    ir=t['ir'];need(t['source_sha256']==program['source_sha256']and sha(ir)==t['checked_ir_sha256']==x['checked_ir_sha256'],'E_PIN','actual translation differs from actual run')
    c={'program':program,'checked_ir_sha256':sha(ir),'checked_ir_raw_sha256':sha(ir),'resolved_graph_sha256':t.get('resolved_graph_sha256'),
       'scope_root_def_id':ir['functions'][ir['entry']]['id'],'compiler_sha256':engine_hash,'checker_sha256':engine_hash}
    return flow_view.derive(source,ir,program,c,None,'full'),ir,t
def branch_view(graph,bov,tov):
    if not graph:return {'status':'unknown','reason':'no independently admitted exact checked graph'}
    rows=[];b=(bov or {}).get('edge_annotations',{});t=(tov or {}).get('edge_annotations',{})
    for edge in graph['edges']:
        if edge['kind']!='control'or edge['role']not in ('branch_true','branch_false','match_case'):continue
        guard=edge['guard'];k=(guard['def_id'],guard['pc'],guard['path'],guard['condition'])
        rows.append({'locator':{'definition':k[0],'pc':k[1],'path':k[2],'condition':k[3]},'from':edge['from'],'to':edge['to'],
          'static':b.get(k,{'analysis_status':'unknown','reason':'not analyzed under checked scope'}),
          'actual':t.get(k,{'actual_status':'unknown','reason':'no exact real trace coverage evidence'})})
    return {'status':'partial','program':graph['program'],'checked_ir_sha256':graph['checked']['checked_ir_sha256'],'rows':rows,
      **({'typed_trace':{k:(tov or {}).get(k) for k in ('decision_profile','typed_decision_coverage_complete','typed_decisions','constraint_observations','constraint_scope')}} if graph.get('checked_descriptor_schema')==5 else {}),
      'scope':'analysis conditional on recorded assumptions; observed is actual run only; unobserved is never impossible'}
def emit_dir(dst,files,refs,summary):
    # New derived directory only. Existing authoritative source/DB/target and
    # frozen evidence are never edited. Each file exclusive, complete; no
    # multi-file crash-atomic or authority publication claim.
    data={name:canon(x)if not isinstance(x,bytes)else x for name,x in files.items()}
    total=sum(len(v)for v in data.values())
    need(total<=24*1024*1024,'E_RESOURCE','derived evidence collection exceeds bound; select smaller scope')
    dst=dst.absolute();need(not os.path.lexists(dst)and dst.parent.is_dir(),'E_OUTPUT','evidence directory already exists or parent absent')
    manifest={'schema':'bind.flow-evidence-collection-v1','program':summary['program'],'summary':summary,'files':[{ 'file':k,'sha256':hashlib.sha256(v).hexdigest(),'bytes':len(v)}for k,v in sorted(data.items())],
      'references':refs,'scope':'derived read-only observations/refinement evidence; no authority write or approval'}
    data['manifest.json']=canon(manifest);dst.mkdir();written=[]
    try:
        for name,value in data.items():
            p=dst/name
            with p.open('xb')as f:
                st=os.fstat(f.fileno());written.append((p,st.st_dev,st.st_ino));f.write(value)
    except BaseException:
        for p,dev,ino in written:
            # Only exact inodes actually created by this invocation. A failed
            # exclusive open may be an unrelated concurrent creator.
            try:
                st=p.lstat()
                if (st.st_dev,st.st_ino)==(dev,ino):p.unlink()
            except FileNotFoundError:pass
        try:dst.rmdir()
        except OSError:pass
        raise
    return {'directory':str(dst),'manifest_sha256':rawsha(dst/'manifest.json'),'summary':summary}
def collect(a,program,source,graph,ir,checked,admission,engine_hash,receipt,receipt_raw_sha,branch_receipt,read_json,work,
            *,run_journal=False,transport_file=None,checked_envelope=None,extra_refs=(),derive_branch=True):
    alignment,report,causal_alignment,causal,simulation,hashes=components()
    files={};refs=list(extra_refs)
    summary={'program':program,'status':'partial','components':hashes,'execution_status':'unknown',
             'flow':{'status':'unknown','reason':'no lossless exact checked flow projection'},
             'causal':{'status':'unknown','reason':'no exact actual journal'},
             'target':{'status':'not_requested'},'repair':{'status':'no_automated_business_edit','requires_independent_approval':True}}
    journal=None;actual=None;trace=None;causal_path=None;causal_sha=None
    if receipt is not None:
        evidence,journal=load_journal(receipt,receipt_raw_sha,program,checked,causal)
        if journal:
            actual=journal['result']['actual'];trace=actual['trace'];summary['execution_status']=actual.get('status','unknown')
            summary['actual_core_sha256']=journal['lock']['core_sha256'];summary['journal_sha256']=journal['journal_sha256']
            if a.causal_evidence:
                graph_c=causal.read_checked(a.causal_evidence,a.causal_evidence_sha256)
                need(graph_c['schema']=='bind.actual-causal-evidence-v1'and graph_c['run_id']==journal['journal_sha256'] and graph_c['source_lock']==journal['lock'] and graph_c['journal_raw_sha256']==receipt_raw_sha,'E_PIN','cached causal evidence belongs to another journal')
                causal_path=a.causal_evidence;causal_sha=a.causal_evidence_sha256;refs.append({'file':str(causal_path),'sha256':causal_sha,'kind':'existing_actual_causal_projection'})
                if getattr(a,'refine_roles',False):
                    need(canon(graph_c)==canon(evidence.report()),'E_PIN','role refinement causal projection differs from exact rederived journal')
            else:
                graph_c=evidence.report()
                causal_path=work/'derived-causes.json';causal_path.write_bytes(canon(graph_c));causal_sha=rawsha(causal_path)
                files['causal.json']=causal_path.read_bytes()
            summary['causal']={'status':'observed_partial_order','trace_event_stream_complete':graph_c['trace_event_stream_complete'],
                'omitted_events':graph_c['omitted_events'],'explicit_unknown_links':len(graph_c['unknown_links']),
                'identity_scope':graph_c.get('occurrence_identity_scope'),'scope':'reachability on actual evidence only; no path is unknown'}
            if run_journal:files['journal.json']=receipt
        else:
            summary['causal']={'status':'unknown','reason':'existing trace-only receipt lacks exact virtual input/checked execution journal'}
            if isinstance(receipt.get('core'),dict):actual=receipt['core']
            elif isinstance(receipt.get('actual'),dict):actual=receipt['actual']
            trace=actual.get('trace')if actual else None
    if transport_file is not None:
        # Exact immutable execution input copy for re-execution, derived
        # transport only. Not a second editable authority.
        files['run-input.json']=transport_file.read_bytes()
        if checked_envelope:files['checked-input-evidence.json']=checked_envelope
    branch_alignment=None
    if graph is None and isinstance(admission,dict)and admission.get('reason'):summary['flow']['reason']=admission['reason']
    if graph is not None:
        files['flow.json']=graph
        summary['flow']={'status':'actual_checked_projection','checked_ir_sha256':checked['checked_ir_sha256'],
                         'checked_ir_raw_sha256':checked['checked_ir_raw_sha256'],'scope':graph['scope']}
        # The public flow derivation validates the exact checked operation
        # IDs/targets. Existing branch and actual overlay engines reused.
        if branch_receipt is None and a.branch_evidence:
            branch_receipt=load_exact(a.branch_evidence,a.branch_evidence_sha256,read_json)
        if branch_receipt is None and derive_branch:
            try:branch_receipt=flow_analysis.declared_analysis(ir,graph,admission,engine_hash)
            except (Error,ValueError,KeyError,RuntimeError)as ex:summary['branch_analysis']={'status':'unknown','reason':str(ex)}
        bov=flow_analysis.overlay(graph,branch_receipt,'actual_or_exact_pinned_branch_analysis')if branch_receipt is not None else None
        if branch_receipt is not None:files['branch-analysis.json']=branch_receipt
        tov=None
        if actual is not None and trace is not None:
            view=trace_view(program,actual,journal['args_sha256']if journal else receipt.get('args_sha256'),journal['lock']['core_sha256']if journal else (receipt.get('engine')or{}).get('sha256'))
            tov=flow_trace.overlay(graph,ir,view)
        files['branch-view.json']=branch_view(graph,bov,tov)
        rows=files['branch-view.json']['rows']
        summary['branch_analysis']={**summary.get('branch_analysis',{}),'status':'partial'if bov else 'unknown','scope':bov.get('scope')if bov else None,
            'statuses':{k:sum(r['static']['analysis_status']==k for r in rows)for k in ('proven','impossible','possible','unknown')},
            'actual_statuses':{k:sum(r['actual']['actual_status']==k for r in rows)for k in ('observed','unobserved_in_this_run','unknown_in_partial_trace','unknown')}}
        if journal and branch_receipt and trace:
            args=journal['input']['args'];binding={'program':program,'checked_ir_sha256':checked['checked_ir_sha256'],'entry':actual['entry'],
                'input_sha256':sha(args),'result_sha256':sha(actual.get('value')),'journal_sha256':journal['journal_sha256'],'actual_core_sha256':journal['lock']['core_sha256']}
            branch_alignment=alignment.overlay_branch_prediction(graph,branch_receipt,program=program,checked_sha256=checked['checked_ir_sha256'],actual_args=args,entry=actual['entry'],trace=trace,trace_binding=binding)
            files['static-actual-branch-alignment.json']=branch_alignment
            summary['branch_analysis']['observed_prediction_contradictions']=len(branch_alignment.get('prediction_conflicts',[]))
            summary['branch_analysis']['comparison_status']=branch_alignment['status']
            if branch_alignment.get('prediction_conflicts'):summary['repair']['first_static_actual_contradiction']=branch_alignment['prediction_conflicts'][0]
    t,target_pin=target_object(a,read_json)
    if getattr(a,'refine_roles',False):
        need(t is not None and not (frame_condition.has_profile(t)or goal_trace_alignment.has_profile(t)),'E_TARGET_UNSUPPORTED','current refinement supports ordinary independent indexed-call roles; runtime event/frame selectors retain their existing profiles')
    if t and frame_condition.has_profile(t):
        need(not(a.target_case or a.target_occurrence),'E_SCOPE','frame relation does not select a finite concrete target case/occurrence')
        fr=frame_condition.observe(t,target_pin,graph,journal,program=program,checked=checked)
        files['target-frame-observation.json']=fr
        summary['target']={'status':fr['status'],'target_id':t['id'],'approved_target_sha256':a.approved_target_sha256,
                           'frame_observation':{'schema':fr['schema'],'sha256':sha(fr),'conditions':[{k:r[k]for k in ('id','status','compared_nodes','allowed_subtrees','omitted_violations')}for r in fr['conditions']]}}
        refs.append({'kind':'caller_pinned_independent_target_object','file':str(a.approved_target.absolute()),'approved_target_sha256':a.approved_target_sha256,'target_pin':target_pin,'scope':'independently authored permitted subtree changes; no implementation-derived approval'})
        if fr['status']=='conflict':
            issue=next(r for r in fr['conditions']if r['status']=='conflict')
            summary['repair']['first_frame_violation']={'condition_id':issue['id'],'path':issue['violations'][0]['path']if issue['violations']else None,
                'action':'inspect exact before/after field preservation and propose checked candidate; rerun this independent relation; no automatic write or rule weakening'}
    elif t and goal_trace_alignment.has_profile(t):
        target_sha=a.approved_target_sha256
        structure=alignment.align_structure(t,graph,approved_target_sha256=target_sha,program=program,
                                            checked_sha256=checked['checked_ir_sha256']if checked else None)
        if graph and journal and evidence is not None:
            # Prior caller-pinned causal projection is an artifact, not a
            # signature; for extended strict requirements derive the graph
            # from this exact admitted actual journal if supplied externally.
            if a.causal_evidence:
                graph_c=evidence.report();files['causal.json']=graph_c
                summary['causal']={'status':'observed_partial_order','trace_event_stream_complete':graph_c['trace_event_stream_complete'],
                    'omitted_events':graph_c['omitted_events'],'explicit_unknown_links':len(graph_c['unknown_links']),
                    'identity_scope':graph_c.get('occurrence_identity_scope'),'scope':'fresh derivation from exact retained actual journal for strict runtime-leaf requirements'}
            observed,leaf_map=goal_trace_alignment.align_runtime_case(t,graph,journal,evidence,graph_c,alignment,causal,checked_ir=ir)
        else:
            provenance={'program':program,'checked_ir_sha256':checked['checked_ir_sha256']if checked else None,'kind':'no exact actual journal/checked flow'}
            observed={'status':'unknown','target_sha256':target_sha,'case_id':None,'provenance':provenance,'reason':'runtime leaf goal requires exact actual trace and checked graph'}
            leaf_map={'status':'unknown','mapped_occurrences':[],'causal':{'status':'unknown','reason':'actual trace absent','required_relations':[]}}
        selected=a.target_occurrence
        if selected is None:selected=next((r.get('occurrence')for r in observed.get('items',[]) if r.get('occurrence') and r['status']in ('conflict','missing','extra','unknown')),None)
        target_report=report.build_report(t,observed,approved_target_sha256=target_sha,structure=structure,select_occurrence=selected)
        # Existing report format; this explicitly new runtime-leaf mapping is
        # not mislabeled as the older indexed direct-call mapping.
        target_report['actual_runtime_leaf_mapping']=leaf_map
        target_report['actual_causal_alignment']=leaf_map['causal']
        if branch_alignment:
            target_report['actual_branch_overlay']={'status':branch_alignment['status'],'scope':branch_alignment['scope'],
                'observed':branch_alignment['actual_observations_aligned'],'prediction_conflicts':branch_alignment['prediction_conflicts']}
        if leaf_map['causal']['status']=='conflict':target_report['overall_alignment_status']='conflict'
        files['target-report.json']=target_report;files['target-runtime-leaves.json']=leaf_map;files['target-causal-alignment.json']=leaf_map['causal']
        refs.append({'kind':'caller_pinned_independent_target_object','file':str(a.approved_target.absolute()),'approved_target_sha256':target_sha,
                     'target_pin':target_pin,'scope':'exact independent runtime observation target; no new approval or implementation permission'})
        summary['target']={'status':target_report.get('overall_alignment_status',observed['status']),
                           'target_id':t['id'],'approved_target_sha256':target_sha,'case_id':target_report.get('case_id'),
                           'structure_status':structure['status'],'counts':observed.get('counts',{}),
                           'actual_runtime_leaves':{'status':leaf_map['status'],'mapped_occurrences':len(leaf_map.get('mapped_occurrences',[])),
                            'unknown_expected_occurrence_count':leaf_map.get('unknown_expected_occurrence_count')},
                           'causal_status':leaf_map['causal']['status']}
        if target_report.get('selected_occurrence'):
            issue=target_report['selected_occurrence'];summary['target']['selected_occurrence']=issue
            if issue.get('status')in ('conflict','missing','extra','unknown'):
                summary['repair']['first_goal_issue']={'occurrence':issue,'action':'inspect exact approved selector and observed stable endpoint; propose explicit checked delta only; not a guessed business fix'}
        elif leaf_map['causal']['status']=='conflict':
            summary['repair']['first_goal_issue']={'causal_relation':next(x for x in leaf_map['causal']['required_relations']if x['status']=='conflict'),
                'action':'review independently specified causal direction and verified actual endpoints; no automatic target or implementation edit'}
        if leaf_map.get('repair_diagnostic'):summary['repair']['runtime_leaf_diagnostic']=leaf_map['repair_diagnostic']
        if structure['status']=='conflict':summary['target']['status']='conflict'
    elif t:
        # Goal target is independently selected, never generated from program
        # output. Actual only args and published root result are in this
        # adapter's complete observation scope; provider/ledger/roles not
        # exactly linked are unknown, not guessed from similar labels.
        target_sha=a.approved_target_sha256
        structure=alignment.align_structure(t,graph,approved_target_sha256=target_sha,program=program,checked_sha256=checked['checked_ir_sha256']if checked else None)
        provenance={'program':program,'checked_ir_sha256':checked['checked_ir_sha256']if checked else None,'kind':'exact actual interpreted journal'if journal else 'checked structural observation only'}
        if journal:provenance.update({'journal_sha256':journal['journal_sha256'],'result_sha256':sha(actual.get('value')),'actual_core_sha256':journal['lock']['core_sha256']})
        matches=[c for c in t['cases']if journal and c['input_sha256']==journal['args_sha256']and actual.get('entry')==t['root_def_id'] and (not a.target_case or c['id']==a.target_case)]
        complete=[];observed=None;dynamic=None;causal_alignment_result=None;refined=None
        if len(matches)==1:
            case=matches[0];args=journal['input']['args'];doc={'args':args}
            if actual.get('ok')is True and actual.get('status')=='returned' and 'value'in actual:doc['result']=actual['value']
            for c in t['channels']:
                path=c.get('path',[])
                if path and path[0] in doc:complete.append(c['id'])
            observed=alignment.align_case(t,case['id'],doc,approved_target_sha256=target_sha,provenance=provenance,complete_channels=complete)
            selected=a.target_occurrence
            if selected is None:selected=next((r.get('occurrence')for r in observed.get('items',[])if r.get('occurrence') and r['status']in ('conflict','missing','extra','unknown')),None)
            if graph and trace and 'result'in doc:
                # Infer ONLY from explicit independently authored indexed
                # relations between observed channels, not their display names.
                channel_of={r['id']:ch for ch,xs in case['observations'].items()for r in xs}
                pairs={(channel_of[e['from']],channel_of[e['to']])for e in case['edges']if e['kind']=='indexed_correspondence'}
                if len(pairs)==1:
                    ip,op=next(iter(pairs));binding={'program':program,'checked_ir_sha256':checked['checked_ir_sha256'],'entry':actual['entry'],'input_sha256':sha(args),
                         'result_sha256':sha(doc['result']),'journal_sha256':journal['journal_sha256'],'actual_core_sha256':journal['lock']['core_sha256']}
                    dynamic=alignment.align_call_observations(t,case['id'],doc,graph,trace,approved_target_sha256=target_sha,program=program,checked_sha256=checked['checked_ir_sha256'],trace_binding=binding,input_channel=ip,output_channel=op)
                    if getattr(a,'refine_roles',False):
                        import role_refinement
                        summary['components']['role_refinement']=rawsha(Path(role_refinement.__file__))
                        files['target-direct-roles.json']=dynamic
                        refined=role_refinement.align(alignment,causal,t,case['id'],doc,graph,ir,trace,
                           approved_target_sha256=target_sha,program=program,checked_sha256=checked['checked_ir_sha256'],
                           trace_binding=binding,input_channel=ip,output_channel=op,causal_graph=graph_c if causal_path else None)
                        files['target-role-refinement.json']=refined
                        dynamic=refined

                    if causal_path and dynamic.get('matches'):
                        pair=next(((m['target_input_occurrence'],m['target_output_occurrence'])for m in dynamic['matches']if selected in (m['target_input_occurrence'],m['target_output_occurrence'])),None)
                        if pair is None:
                            m=dynamic['matches'][0];pair=(m['target_input_occurrence'],m['target_output_occurrence'])
                        causal_alignment_result=causal_alignment.compare(t,case['id'],dynamic,approved_target_sha256=target_sha,occurrence_mapping_sha256=sha(dynamic),
                              causal_evidence_path=causal_path,causal_evidence_sha256=causal_sha,corroborate=[pair])
            target_report=report.build_report(t,observed,approved_target_sha256=target_sha,structure=structure,dynamic=dynamic,branch=branch_alignment,causal=causal_alignment_result,
                        causal_sha256=sha(causal_alignment_result)if causal_alignment_result else None,select_occurrence=selected)
        else:
            observed={'status':'unknown','reason':'no unique independently approved concrete input case at this actual entry','target_sha256':target_sha,'case_id':None,'provenance':provenance}
            target_report=report.build_report(t,observed,approved_target_sha256=target_sha,structure=structure)
        files['target-report.json']=target_report
        if dynamic:files['target-actual-roles.json']=dynamic
        if causal_alignment_result:files['target-causal-alignment.json']=causal_alignment_result
        refs.append({'kind':'caller_pinned_independent_target_object','file':str(a.approved_target.absolute()),'approved_target_sha256':target_sha,
                     'target_pin':target_pin,'scope':'not approval creation or live authority revalidation'})
        summary['target']={'status':target_report.get('overall_alignment_status',target_report.get('status','unknown')),
            'target_id':t['id'],'approved_target_sha256':target_sha,'case_id':target_report.get('case_id'),
            'structure_status':structure['status'],'counts':target_report.get('observation_counts',{}),
            'actual_roles':target_report.get('actual_trace_mapping',{}),'causal_status':target_report.get('actual_causal_alignment',{}).get('status','unknown')}
        if getattr(a,'refine_roles',False):
            summary['target']['role_refinement']={'status':refined['status'],'reason':refined.get('reason'),
                'mapped_occurrences':refined.get('mapped_occurrences'),'unknown_occurrences':refined.get('unknown_occurrences'),
                'anchor_definition':refined.get('anchor_definition'),'forwarding_hops':len(refined.get('actual_forwarding_chain',[])),
                'refinement_sha256':sha(refined),'scope':refined['refinement_scope']}if refined else {
                'status':'unknown','reason':'no exact independently approved indexed case/actual observation'}

        if target_report.get('selected_occurrence'):
            issue=target_report['selected_occurrence'];summary['target']['selected_occurrence']=issue
            if issue.get('status')in ('conflict','missing','extra','unknown'):
                summary['repair']['first_goal_issue']={'occurrence':issue,'action':'inspect actual stable implementation binding if known; formulate explicit delta then recheck independent rule and replay exact case; no guessed edit'}
        if structure['status']=='conflict':summary['target']['status']='conflict'
    if summary['target']['status']=='conflict' or summary.get('branch_analysis',{}).get('observed_prediction_contradictions',0):
        summary['status']='conflict'
    elif summary['flow']['status']=='unknown'and summary['causal']['status']=='unknown':summary['status']='unknown'
    verify_components()
    return emit_dir(a.evidence_dir,files,refs,summary)
def actual_run(a,program,source,result,data,checked,irfile,work,core,engine_hash,transport,core_call,parse,read_json):
    alignment,report,causal_alignment,causal,simulation,hashes=components()
    journal,transport_file=make_run_journal(a,program,result,data,work,irfile,checked,transport,simulation)
    try:graph,ir,admission=checked_graph(program,source,result['core'],checked,irfile,work,core,engine_hash,core_call,parse)
    except Error as exc:
        if exc.code not in ('E_RESOURCE','E_FLOW_UNSUPPORTED','E_FLOW','E_SCOPE'):raise
        graph=ir=None;admission={'status':'unknown','reason':'actual flow projection unavailable: '+str(exc),'code':exc.code}
    c=graph['checked']if graph else checked['checked']if checked else None
    # Exact bytes that will be saved in the new evidence directory.
    raw_digest=hashlib.sha256(canon(journal)).hexdigest()
    return collect(a,program,source,graph,ir,c,admission,engine_hash,journal,raw_digest,None,read_json,work,run_journal=True,transport_file=transport_file,checked_envelope=checked)
def prior_query(a,program,source,graph,ir,admission,engine_hash,receipt,branch_receipt,read_json,work,derive_branch=True):
    refs=[]
    raw=None
    if receipt is not None:
        raw=rawsha(a.trace_evidence)
        need(raw==a.trace_evidence_sha256,'E_PIN','trace receipt changed before integrated observation')
        refs.append({'file':str(a.trace_evidence.absolute()),'sha256':raw,'kind':'existing_pinned_actual_trace_journal'})
    if a.branch_evidence:refs.append({'file':str(a.branch_evidence.absolute()),'sha256':a.branch_evidence_sha256,'kind':'existing_pinned_branch_analysis'})
    return collect(a,program,source,graph,ir,graph['checked'],admission,engine_hash,receipt,raw,branch_receipt,read_json,work,extra_refs=refs,derive_branch=derive_branch)
