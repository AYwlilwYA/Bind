"""Read-only diagnosis for an existing actual interval exploration.

Localize changed control to a narrowly proven checked data slice through
actual ordinary call/return identities. Never infer a unique dynamic role
from position/name, re-run the program, or publish a repair.
"""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
from experiments.object_view import need,canon,sha
import flow_evidence,flow_view,flow_trace
from interaction_repair import read_collection,pinned_file
from interval_search import compare

MAX_WITNESSES=128

def identify(ir,graph,journal,events,branch):
    """Only a contiguous single-producer Bool chain: verified not, direct
    call/return forwarding, final comparator over direct i64 formal loads.
    Actual branch and activation/return identities remain separate from
    untraced PC dataflow. Ambiguous or noncontiguous shapes yield unknown."""
    funcs={f['id']:f for f in ir['functions']};by={n['id']:n for n in graph['nodes']}
    incoming=defaultdict(list)
    for e in graph['edges']:
        if e['kind']=='data':incoming[e['to']].append(e)
    acts={e['context']:e for e in events if e['kind']=='activation'};byseq={e['seq']:e for e in events}
    def producer(definition,pc,role):
        xs=[by[e['from']]for e in incoming.get(f'op:{definition}:{pc}',[])if e['role']==role and e['status']=='may_reach_on_normal_cfg']
        if len(xs)!=1:return None
        n=xs[0]
        return n['pc']if n.get('def_id')==definition and n.get('pc')==pc-1 else None
    def scalar_bool(o):return o.get('value')if isinstance(o,dict)and o.get('kind')=='bool'and type(o.get('value'))is bool else None
    event=branch;chain=[];visited=set()
    for depth in range(12):
        definition=event['definition'];context=event['context'];pc=event['pc'];f=funcs.get(definition)
        if f is None or not isinstance(pc,int) or not 0<=pc<len(f['code']) or context in visited:return None
        visited.add(context);row=f['code'][pc]
        if row['path']!=event['path']:return None
        if event['kind']=='branch' and row['op']=='jump_false':v=event['condition'];role='branch_condition'
        elif event['kind']=='return' and row['op']=='end' and event.get('exit')=='value':v=scalar_bool(event.get('value'));role='return_value'
        else:return None
        if type(v)is not bool:return None
        p=producer(definition,pc,role)
        if p is None:return None
        neg=[]
        while f['code'][p]['op']=='prim'and f['code'][p].get('primitive')=='not':
            neg.append({'definition':definition,'pc':p,'path':f['code'][p]['path']});p=producer(definition,p,'operand')
            if p is None:return None
        inst=f['code'][p]
        if inst['op']=='call':
            # Exact neighboring trace return, actual child activation and
            # checked callsite. No timestamp or name-only pairing.
            ret=byseq.get(event['seq']-1)
            if ret is None or ret.get('kind')!='return' or ret.get('parent_context')!=context or ret.get('exit')!='value' or event['step']-ret['step']!=pc-p:return None
            act=acts.get(ret['context'])
            target=ir['functions'][inst['a']]['id'];cs=act.get('callsite')if act else None
            if not act or act['definition']!=target or ret['definition']!=target or act.get('parent_context')!=context or not cs or (cs['definition'],cs['pc'],cs['path'])!=(definition,p,inst['path']):return None
            b=scalar_bool(ret.get('value'))
            if b is None or v!=(not b if len(neg)%2 else b):return None
            chain.append({'kind':'actual_consumer_of_direct_call','actual_consumer':{k:event[k]for k in ('kind','context','seq','step','definition','pc','path')},
                'consumer_bool':v,'checked_not_chain':neg,'callsite':cs,'child_activation_seq':act['seq'],'child_context':act['context'],'child_return_seq':ret['seq'],'child_return_bool':b})
            event=ret;continue
        if inst['op']!='prim' or inst.get('primitive')not in ('lt','le','gt','ge','eq','ne') or inst['b']!=2 or p<2 or neg:return None
        act=acts.get(context);loads=f['code'][p-2:p]
        if not act or not act.get('inputs_complete') or not all(x['op']=='load'and 0<=x['a']<len(f['ports'])for x in loads):return None
        # A direct scalar comparator kernel only: no other execution before
        # loading its two formals, so no local rebind/alias can change them.
        if p!=2 or pc!=3 or len(f['code'])!=4 or event['kind']!='return':return None
        edges=[e for e in incoming[f'op:{definition}:{p}']if e['role']=='operand'and e['status']=='may_reach_on_normal_cfg']
        if {(e.get('operand_index'),e['from'])for e in edges}!={(0,f'op:{definition}:0'),(1,f'op:{definition}:1')}:return None
        operands=[]
        for x in loads:
            port=f['ports'][x['a']]['id'];z=act['inputs'].get(port)
            if not isinstance(z,dict)or z.get('kind')!='i64'or type(z.get('value'))is not int:return None
            operands.append({'port':port,'value':z['value']})
        chain.append({'kind':'observed_bool_return_with_unique_checked_scalar_comparator','definition':definition,'pc':p,'path':inst['path'],'primitive':inst['primitive'],
             'context':context,'activation_seq':act['seq'],'return_seq':event['seq'],'return_bool':v,'actual_operand_values':operands,
             'scope':'actual scalar inputs/return; comparator operation and producer shape derived from checked IR, not a per-primitive trace'})
        return chain
    return None

def diagnose(args,program,source,request,read_json):
    from finite_exploration import target_case
    need(args.phase=='diagnose' and args.observed_flow and args.observed_flow_sha256 and args.approved_target and args.approved_target_sha256,
         'E_PIN','interval diagnosis requires actual collection and independently approved target')
    need(not any((args.repair_roles,args.repair_roles_sha256,args.connection_gate,args.prior_recovery_proof,args.prior_recovery_proof_sha256,args.candidate_output,args.preview_core,args.preview_core_sha256,args.preview_evidence_output)),
         'E_SCOPE','interval diagnosis is read-only and does not accept candidate/preview/repair approval flags')
    need(request.get('op')=='explain_interval_boundary' and set(request) in ({'op'},{'op','checked_ir','checked_ir_raw_sha256'}),'E_INPUT','interval diagnosis request requires exact IR evidence when run transport was source')
    coll=read_collection(args.observed_flow,args.observed_flow_sha256,read_json);s,g,t,load=(coll[k]for k in ('summary','graph','transport','load'))
    need(s['program']==program and s['domain']['kind']=='bounded_relational_interval_search'and sha(source)==program['source_sha256'],'E_PIN','actual interval collection is not this ProgramPin')
    target,tp=flow_evidence.target_object(args,read_json);risk=load('interval-predicted-risk.json');pred=load('interval-prediction.json');comparison=load('interval-comparison.json')
    need(risk['target_sha256']==sha(target)and risk['target_pin']==tp and risk['prediction_sha256']==sha(pred)and risk['program']==program and risk['checked_ir_sha256']==s['checked_ir_sha256'],
         'E_PIN','independent approved target or conditional risk identity differs')
    need(s['interval_search']['prediction_sha256']==sha(pred) and s['interval_search']['comparison_sha256']==sha(comparison)and s['interval_search']['risk_sha256']==sha(risk),'E_PIN','interval projection differs')
    if program['store_id'] is not None:
        need(set(request)=={'op'},'E_INPUT','workspace already carries exact checked IR transport');ir=t
    else:
        need(set(request)=={'op','checked_ir','checked_ir_raw_sha256'} and t==source,'E_PIN','file view requires independently supplied exact checked descriptor')
        ir=pinned_file(Path(request['checked_ir']),request['checked_ir_raw_sha256'],read_json,max_bytes=4*1024*1024)
    need(sha(ir)==s['checked_ir_sha256'] and flow_view.derive(source,ir,program,g['checked'],None,'full')==g,'E_PIN','checked IR/derived graph differs')
    alignment,_,_,causal,_,pins=flow_evidence.components()
    need(s['components']==pins,'E_ENGINE','flow evidence component differs')
    journals={};valid=[];unknown=[];details={}
    for r in s['cases']:
        if not r.get('file')or r.get('status')!='actual_traced' or r.get('outcome')!='returned':
            unknown.append({'case':r['case'],'reason':'no retained normal actual trace'});continue
        j=load(r['file']);journals[r['file']]=j
        need(j['journal_sha256']==r['journal_sha256'] and j['args_sha256']==r['args_sha256'] and j['lock']['core_sha256']==s['engine_sha256'] and j['result']['actual']['checked_ir_sha256']==s['checked_ir_sha256'],'E_PIN','actual journal differs')
        ov=flow_trace.overlay(g,ir,j)
        ev,_=flow_evidence.load_journal(j,coll['table'][r['file']]['sha256'],program,g['checked'],causal)
        need(ev is not None and ev.run==j['journal_sha256'],'E_PIN','actual causal journal differs')
        actual_target,detail=target_case(target,s['entry'],j,alignment,g,causal)
        need(actual_target==r['target'] and (not r.get('target_file')or load(r['target_file'])==detail),'E_PIN','independent actual case result differs')
        if not ov['coverage_complete']or not ov['event_stream_complete']:
            unknown.append({'case':r['case'],'reason':'truncated/unproven actual event stream'});continue
        valid.append(r);details[r['case']]={'journal':j,'events':ev.events,'target':actual_target}
    # Recompute the existing comparison using complete retained observations.
    # No candidate or relation from the predictor is accepted as executed.
    alljournals={r['file']:load(r['file'])for r in s['cases']if r.get('file')}
    need(compare(pred,g,alljournals,s['cases'])==comparison,'E_PIN','actual interval comparison not reproducible')
    pairs=defaultdict(set)
    for p in comparison['boundary_pairs']:
        if p['status']!='actual_projection_change':continue
        for ch in p['actual_branch_count_changes']:
            key=(ch['definition'],ch['pc'],ch['path'])
            for side in ('left','right'):pairs[p[side+'_case']].add(key)
    witnesses=[];omitted=0;nonresolved=0
    seen=set()
    for r in valid:
        case=r['case'];d=details[case];j=d['journal'];events=d['events'];conflict=d['target']['status']=='conflict'
        for ev in events:
            if ev['kind']!='branch':continue
            key=(ev['definition'],ev['pc'],ev['path'])
            if not conflict and key not in pairs[case]:continue
            chain=identify(ir,g,j,events,ev)
            if chain is None:nonresolved+=1;continue
            k=(case,ev['seq'])
            if k in seen:continue
            seen.add(k)
            if len(witnesses)>=MAX_WITNESSES:omitted+=1;continue
            witnesses.append({'case':case,'args_sha256':j['args_sha256'],'journal_sha256':j['journal_sha256'],'independent_case_status':d['target']['status'],
                 'branch':{k:ev[k]for k in ('definition','pc','path','seq','context','condition','successor_pc')},'checked_slice':chain})
    need(flow_evidence.rawsha(coll['directory']/'manifest.json')==coll['manifest_sha256']and flow_evidence.verify_components()==pins,'E_PIN','evidence changed during diagnosis')
    return {'schema':'bind.interval-boundary-diagnosis-v1','program':program,'checked_ir_sha256':s['checked_ir_sha256'],'manifest_sha256':coll['manifest_sha256'],
         'approved_goal_pin':tp,'approved_target_sha256':sha(target),'status':'localized_actual_decisions_requires_intent'if witnesses else 'unknown_no_unique_checked_slice',
         'conditional_risk_counts':risk['counts'],'actual_target_counterexamples':s['independent_target_counterexamples'],'witnesses':witnesses,'witnesses_omitted':omitted,
         'unresolved_branch_occurrences':nonresolved,'unknown_cases':unknown,'repair':{'status':'E_PENDING','candidate':None,'reason':'finite result conflict and local decision slices do not uniquely determine a source repair; independent goal remains immutable'},
         'scope':'same-run actual branch/call/return identity and unique contiguous checked data slice; no cross-run role correspondence, no per-primitive runtime trace, no execution, no publication'}
