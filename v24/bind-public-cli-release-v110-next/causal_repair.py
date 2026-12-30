"""Read-only evidence-directed two-Wait binding permutation repair.
No authority, new VM, unapproved business rule change or commit route.
The single admissible transformation is a lexically closed transposition of
two uniquely observed Wait binding roles, with every def-use renamed to
preserve the previously observed business output. Other cases stay pending.
"""
from __future__ import annotations
import copy,hashlib,json,os,re,subprocess,sys
from pathlib import Path
from experiments.object_view import Error,need,canon,sha,at,semantic_nodes
import flow_evidence
from goal_leaf_profile import selector,IDENTITY_PROFILE

HERE=Path(__file__).resolve().parent
HEX=re.compile(r'[0-9a-f]{64}\Z')
MAX_COLLECTION=4*1024*1024
MAX_STEPS=500000 # actual finite dispatch; approved budget itself may be larger
MAX_PREVIEW_BUDGET=10_000_000
def hex_(v):return isinstance(v,str)and HEX.fullmatch(v)
def rawsha(p):return flow_evidence.rawsha(Path(p))
def write_new(p,value):
    p=Path(p);need(not os.path.lexists(p)and p.parent.is_dir(),'E_OUTPUT','new private candidate path required')
    with p.open('xb')as f:f.write(canon(value))
def exact_file(p,expected,read_json,limit=MAX_COLLECTION):
    p=Path(p);need(hex_(expected) and not p.is_symlink()and p.is_file()and p.stat().st_size<=limit and rawsha(p)==expected,'E_PIN','exact bounded evidence file required')
    v=read_json(p);need(rawsha(p)==expected,'E_PIN','evidence changed during read');return v
def load_collection(d,h,read_json):
    d=Path(d);m=exact_file(d/'manifest.json',h,read_json)
    need(m.get('schema')=='bind.flow-evidence-collection-v1' and isinstance(m.get('files'),list) and len(m['files'])<=64,'E_PIN','single actual flow collection required')
    table={};total=0
    for r in m['files']:
        n=r.get('file');need(set(r)=={'file','bytes','sha256'} and isinstance(n,str)and Path(n).name==n and n not in table and type(r['bytes'])is int and r['bytes']>=0 and hex_(r['sha256']),'E_PIN','invalid evidence member')
        p=d/n;need(not p.is_symlink()and p.is_file()and p.stat().st_size==r['bytes'] and rawsha(p)==r['sha256'],'E_PIN','evidence member changed')
        total+=r['bytes'];need(total<=MAX_COLLECTION,'E_RESOURCE','small single evidence collection bound');table[n]=r
    def get(n):
        need(n in table,'E_PIN','required actual evidence member absent: '+n)
        return exact_file(d/n,table[n]['sha256'],read_json)
    return m,table,get

def invoke_public(out,name,argv):
    # Existing public entry point, same checked/runtime/target components.
    # Does not send or commit anything. A reported target conflict is a
    # legitimate observed exit, not a failure to execute the source.
    cmd=[sys.executable,str(HERE/'bind'),*map(str,argv)]
    run=subprocess.run(cmd,capture_output=True,timeout=45,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    (out/(name+'.stdout')).write_bytes(run.stdout);(out/(name+'.stderr')).write_bytes(run.stderr)
    try:value=json.loads(run.stdout)
    except json.JSONDecodeError as e:raise Error('E_EXEC','actual public diagnosis/preview returned no JSON') from e
    return value,run.returncode

def exact_recheck(args,program,source,target,tp,original,out,read_json):
    m,table,get=original
    j=get('journal.json');flow=get('flow.json');actual=j['result']['actual']
    need(m['program']==program==flow['program'] and flow['checked']['program']==program and flow['checked']['checked_ir_sha256']==actual['checked_ir_sha256'],'E_PIN','source/checked ProgramPin differs from actual evidence')
    lock=j['lock'];need(lock['kind']=='source'and lock['authority'] is None and lock['expected_canonical_sha256']==program['source_sha256'] and lock['core_sha256']==args.preview_core_sha256,'E_PIN','actual file source/core identity differs')
    need(j['result']['status']=='actual_execution' and j['result']['trace_available'] is True and actual.get('mode')=='interpreted_scheduler','E_SCOPE','actual virtual interpreted journal required')
    need(type(actual.get('steps'))is int and 0<=actual['steps']<=MAX_STEPS and j['input']['budget']<=MAX_PREVIEW_BUDGET,'E_RESOURCE','bounded actual repair replay only')
    # Reproject current code from the actual pinned old journal instead of
    # trusting an externally edited target-report or role mapping.
    dst=out/'original-recheck';v,rc=invoke_public(out,'original-recheck',['query','--source',args.source,'--core',args.preview_core,'--core-sha256',args.preview_core_sha256,
        '--request','{"relation":"flow","detail":"full","analysis":"none","max_bytes":65536}',
        '--trace-evidence',args.observed_flow/'journal.json','--trace-evidence-sha256',table['journal.json']['sha256'],
        '--approved-target',args.approved_target,'--approved-target-sha256',args.approved_target_sha256,'--evidence-dir',dst])
    need(rc in (0,1) and(dst/'manifest.json').is_file(),'E_EXEC','same-pin actual journal re-projection unavailable')
    fm,ft,fg=load_collection(dst,rawsha(dst/'manifest.json'),read_json)
    leaves=fg('target-runtime-leaves.json');report=fg('target-report.json')
    need(fm['program']==program and leaves['program']==program and leaves['target_sha256']==sha(target) and leaves['journal_sha256']==j['journal_sha256'] and leaves['checked_ir_sha256']==actual['checked_ir_sha256'],'E_PIN','rederived target mapping differs from actual source/journal/approval')
    return j,flow,leaves,report,rawsha(dst/'manifest.json')

def derive_swap(source,target,leaf,report,graph):
    """Exact local def-use proof, intentionally narrow. Refusal is not repair."""
    def pending(s):raise Error('E_PENDING',s)
    if leaf['status']!='conflict' or not leaf.get('event_stream_complete'):pending('actual complete conflicting identity evidence required; omission/unknown is not a repair')
    counts=report.get('observation_counts',{})
    if not counts.get('observed_match')or any(counts.get(k,0)for k in ('unknown','conflict','missing','extra')):pending('business values, cardinality or publication conflict; identity-only alpha permutation cannot determine a repair')
    case=next((c for c in target['cases']if c['id']==leaf['case_id']),None)
    if case is None:pending('no exact independently approved concrete case')
    requested=case['edges'];rels=leaf['causal']['required_relations']
    if len(requested)!=2 or any(r['kind']!='same_event'for r in requested)or len(rels)!=2 or any(r['kind']!='same_event'or r['status']!='conflict'for r in rels):pending('only a complete two-way independently specified event-binding transposition is admitted; no arbitrary event or predicate rewrite')
    need({(r['from'],r['to'])for r in rels}=={(r['from'],r['to'])for r in requested},'E_PIN','observed identity relations differ from independently approved case')
    channels={c['id']:c for c in target['channels']};occ={x['id']:ch for ch,xs in case['observations'].items()for x in xs}
    lookup={w['target_occurrence']:w for w in leaf['mapped_occurrences']}
    if len(lookup)!=len(leaf['mapped_occurrences']):pending('ambiguous mapped occurrence')
    expected_by_id={};actual_by_id={};emit_channels=set();receiver_channels=set()
    for r in rels:
        a,b=lookup.get(r['from']),lookup.get(r['to'])
        if not a or not b or a.get('identity_kind')!='event'or b.get('identity_kind')!='event':pending('exact event identity endpoints missing')
        send,receive=channels[occ[r['from']]],channels[occ[r['to']]];ss,rs=selector(send),selector(receive)
        if not ss or not rs or ss['schema']!=IDENTITY_PROFILE or rs['schema']!=IDENTITY_PROFILE or ss['kind']!='event_emit'or rs['kind']!='event_receive' or send['cardinality']!='sequence'or receive['cardinality']!='one':pending('independent explicit send stream and unique receiver slots required')
        if type(a['event_id'])is not int or type(b['event_id'])is not int or a['event_id']==b['event_id']:pending('not a distinct actual event permutation')
        need(a['event_id']==r['from_identity'] and b['event_id']==r['to_identity'] and a['actual_occurrence']==r['from_actual'] and b['actual_occurrence']==r['to_actual'],'E_PIN','mapped identity evidence changed')
        if a['event_id']in expected_by_id or b['event_id']in actual_by_id:pending('nonbijective event binding')
        expected_by_id[a['event_id']]=rs['target_local_id'];actual_by_id[b['event_id']]={'selector':rs,'witness':b}
        emit_channels.add(send['id']);receiver_channels.add(receive['id'])
    if len(emit_channels)!=1 or len(receiver_channels)!=2 or set(expected_by_id)!=set(actual_by_id):pending('unknown or nonbijective correspondence')
    roles=set(expected_by_id.values())
    permutation={row['selector']['target_local_id']:expected_by_id[eid]for eid,row in actual_by_id.items()}
    if len(roles)!=2 or set(permutation)!=roles or set(permutation.values())!=roles or any(k==v for k,v in permutation.items()):pending('not a unique two-role swap')
    if source.get('schema')!=1 or set(source)!={'schema','entry','defs'}:pending('narrow ordinary flat schema1 source scope only; no constraint/host rewrite')
    d=source['entry'];fn=source['defs'].get(d)
    if not isinstance(fn,dict) or set(fn)!= {'params','returns','body'} or target['root_def_id']!=d or roles&set(fn['params']):pending('exact ordinary root-local bindings required')
    body=fn['body'];sites={};nodes={n['id']:n for n in graph['nodes']}
    for row in actual_by_id.values():
        rs=row['selector'];w=row['witness'];anch=w['checked_anchor'];loc=rs['target_local_id']
        if rs['def_id']!=d or anch['definition']!=d:pending('wait bindings not same ordinary root')
        idx=[i for i in range(len(body))if anch['path']==f'$/defs/{d}/body/{i}']
        if len(idx)!=1:pending('actual receiver must be one top-level ordered Wait statement')
        i=idx[0];stmt=body[i];gn=nodes.get(f"op:{d}:{anch['pc']}")
        need(gn and gn['op']=='wait'and gn['path']==anch['path']and gn['local_id']==loc and gn['event']==rs['event'] and stmt.get('op')=='wait'and stmt.get('target')==loc and stmt.get('event')==rs['event'],'E_PIN','actual checked Wait source binding differs')
        sites[i]=loc
    if sorted(sites)!=[len(body)-3,len(body)-2] or body[-1].get('op')!='end':pending('only adjacent terminal Wait declarations followed by a single return expression; possible intervening uses/control rejected')
    i,j=sorted(sites)
    if {k:v for k,v in body[i].items()if k!='target'}!={k:v for k,v in body[j].items()if k!='target'}:pending('only identical Wait operation/timeout shape; no operation-order change')
    # The existing semantic-position traversal leaves constants opaque.
    # Refuse unknown aliases, dynamic calls/captures, rebinds or control
    # transfers. Only terminal return references can observe the two names.
    safe_ops={'const','const_int','ref','record','list','prim','int_binary','bit_binary','int_compare','shift','bit_unary','cast_int'}
    pure={'get','has','keys','len','append','put','remove','drop_key','eq','ne','lt','le','gt','ge','add','sub','mul','div','mod','and','or','not','select','concat','is_list','is_record','is_text','is_i64','is_bool','is_unit'}
    ref_paths=[]
    for path,kind,n in semantic_nodes(fn,strict=True):
        if kind=='stmt':
            if len(path)!=2 or path[0]!='body' or n['op'] not in ('bind','emit','wait','end'):pending('nonlocal/branch/loop/transaction/task scope not uniquely repairable')
            if n.get('op')=='end' and path[1]!=len(body)-1:pending('early return escapes observed def-use scope')
            if n.get('op') in ('bind','wait')and n.get('target') in roles and path[1]not in sites:pending('rebind or shadow of approved identity role')
        elif kind=='expr':
            op=n['op']
            if op not in safe_ops:pending('unknown call, closure, alias or expression effect')
            if op=='prim' and n.get('name') not in pure|({'context_id'} if path[1]<i else set()):pending('unknown or nonlocal expression effect')
            if op=='ref'and n.get('id')in roles:
                if path[:3]!=('body',len(body)-1,'value'):pending('role used before terminal def-use scope')
                ref_paths.append(list(path))
    if not ref_paths or {at(fn,p)['id'] for p in ref_paths}!=roles:pending('both approved bound roles need exact terminal use evidence')
    # Alpha-transposition is UNIQUE within this explicit narrow repair
    # family. Simultaneously rename bindings+all actual lexical uses.
    b=copy.deepcopy(source);nf=b['defs'][d];changes=[]
    for idx,old in sorted(sites.items()):
        path=['body',idx];before=fn['body'][idx];after=nf['body'][idx];after['target']=permutation[old]
        changes.append({'kind':'wait_binding','definition_id':d,'relative_path':path,'old_node_sha':sha(before),'new_node_sha':sha(after),'old':old,'new':permutation[old]})
    for p in ref_paths:
        before=at(fn,p);after=at(nf,p);old=before['id'];after['id']=permutation[old]
        changes.append({'kind':'lexical_ref','definition_id':d,'relative_path':p,'old_node_sha':sha(before),'new_node_sha':sha(after),'old':old,'new':permutation[old]})
    # Reversibility and exact immutable source: no arbitrary text replace.
    back=copy.deepcopy(b);rev=back['defs'][d]
    for change in changes:
        n=at(rev,change['relative_path']);n['target'if change['kind']=='wait_binding'else'id']=change['old']
    need(canon(back)==canon(source),'E_SCOPE','delta outside checked alpha-permutation')
    return b,{'kind':'proved_unique_within_bounded_wait_alpha_permutation','permutation':permutation,'changes':changes,
              'scope':'exact two independently required local binding roles; unchanged wait evaluation/order, all references in single terminal return; no claim unique unrestricted business algorithm or authority update'}

def diagnose(args,program,source,read_json):
    need(not(args.historical or args.repair_roles or args.repair_roles_sha256 or args.connection_gate or args.tested or args.prior_recovery_proof),'E_SCOPE','file identity diagnosis refuses unrelated authority/commit evidence')
    need(args.observed_flow and args.approved_target and args.preview_core and hex_(args.preview_core_sha256)and args.preview_evidence_output and args.candidate_output,'E_PIN','exact actual collection, approved goal, original core and new private output paths required')
    need(rawsha(args.preview_core)==args.preview_core_sha256,'E_PIN','preview core changed')
    target,tp=flow_evidence.target_object(args,read_json);need(tp is not None,'E_PIN','exact independent approved GoalPin required')
    source_raw=rawsha(args.source);goal_raw=rawsha(args.approved_target)
    out=args.preview_evidence_output.absolute();need(not os.path.lexists(out)and out.parent.is_dir() and not os.path.lexists(args.candidate_output)and args.candidate_output.parent.is_dir(),'E_OUTPUT','new isolated evidence/candidate paths required');out.mkdir()
    original=load_collection(args.observed_flow,args.observed_flow_sha256,read_json)
    j,flow,leaf,report,recheck_sha=exact_recheck(args,program,source,target,tp,original,out,read_json)
    result={'schema':'bind.causal-identity-repair-v1','program':program,'approved_goal_pin':tp,'approved_target_sha256':sha(target),
        'actual_journal_sha256':j['journal_sha256'],'checked_ir_sha256':leaf['checked_ir_sha256'],'observed_manifest_sha256':args.observed_flow_sha256,
        'reprojected_manifest_sha256':recheck_sha,'preview_core_sha256':args.preview_core_sha256,'publication':'not_published','candidate_count':0,
        'existing_repair_diagnostic':leaf.get('repair_diagnostic'),'scope':'read-only file candidate; no workspace publication or approval token'}
    try:
        candidate,proof=derive_swap(source,target,leaf,report,flow)
    except Error as e:
        if e.code not in ('E_PENDING','E_SCOPE','E_SCHEMA'):raise
        result.update(status='pending_no_unique_repair',reason=str(e))
    else:
        # A candidate is just a detached source file. No edit to authority.
        write_new(args.candidate_output,candidate);result.update(candidate_count=1,candidate_source_sha256=sha(candidate),proof=proof,candidate_file=str(args.candidate_output))
        env=j['input'];a=j['result']['actual'];dst=out/'candidate-observation'
        case=next(c for c in target['cases']if c['id']==leaf['case_id'])
        need(case['input_sha256']==j['args_sha256'] and case['virtual_environment']=={k:env[k]for k in case['virtual_environment']},'E_PIN','preview inputs differ from independently approved case')
        flags=['run','--source',args.candidate_output,'--entry',j['entry'],'--core',args.preview_core,'--core-sha256',args.preview_core_sha256,
               '--args',canon(env['args']).decode(),'--scheduler','--cells',canon(env['cells']).decode(),'--post',canon(env['post']).decode(),'--cancel',canon(env['cancel']).decode(),
               '--budget',str(env['budget']),'--max-frames',str(env['max_frames']),'--quantum',str(env['quantum']),'--max-turns',str(env['max_turns']),'--trace-limit',str(env['trace_limit']),
               '--approved-target',args.approved_target,'--approved-target-sha256',args.approved_target_sha256,'--evidence-dir',dst]
        if env['until']is not None:flags.extend(['--until',str(env['until'])])
        v,rc=invoke_public(out,'candidate-run',flags)
        if not (dst/'manifest.json').is_file():
            result.update(status='preview_rejected_not_committable',reason='actual checked candidate observation unavailable',preview_actual=v)
        else:
            cm,ct,cg=load_collection(dst,rawsha(dst/'manifest.json'),read_json);cl=cg('target-runtime-leaves.json');cj=cg('journal.json')
            b=cj['result']['actual'];keys=('ok','status','value','code','message','path','steps','cells','commits','events','late_events','outcome','execution','constraint_receipts')
            preserved=[k for k in keys if a.get(k)==b.get(k)]
            valid=rc==0 and v.get('execution_ok')is True and cl['status']=='observed_match' and cl['causal']['status']=='observed_match' and len(preserved)==len(keys)
            result.update(status='isolated_candidate_verified_not_committable'if valid else 'preview_rejected_not_committable',
                          reason='actual same approved case and exact observable execution preserved; required event correspondence restored' if valid else 'actual preview did not preserve all prior observations and independent goal',
                          preview_program=cm['program'],preview_manifest_sha256=rawsha(dst/'manifest.json'),preview_journal_sha256=cj['journal_sha256'],
                          preserved_semantic_fields=preserved,compared_semantic_fields=list(keys),actual_target_status=cl['status'],actual_causal_status=cl['causal']['status'])
            need(cm['program']['source_sha256']==sha(candidate) and cl['target_sha256']==sha(target) and cj['input']==env,'E_PIN','candidate preview source or goal environment changed')
    # Recheck all original members, exact source and target files at end.
    load_collection(args.observed_flow,args.observed_flow_sha256,read_json)
    need(rawsha(args.source)==source_raw and rawsha(args.approved_target)==goal_raw and rawsha(args.preview_core)==args.preview_core_sha256,'E_PIN','original source/goal/core changed during diagnosis')
    (out/'REPAIR.json').write_bytes(canon(result))
    return result
