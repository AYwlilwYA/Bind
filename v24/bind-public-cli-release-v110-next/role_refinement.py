"""Read-only finite role refinement over actual checked pure call frames.

The immutable independent goal remains unchanged. A root boundary can be
refined through a mechanically certified pure forwarding chain, then one
uniquely observed indexed role stream. No business approval, name matching,
source edit, scheduler, evaluator, or general refactoring equivalence proof.
"""
from __future__ import annotations
from collections import defaultdict,deque
from experiments.object_view import need,sha,canon

SCHEMA='bind.actual-role-refinement-v1'
MAX_CHAIN=8
MAX_ROLE_OCCURRENCES=128
MAX_CONTEXTS=4096
MAX_SITES=32

def pure(f):
    return f.get('effect_mask')==0 and f.get('requires_atomic') is False and f.get('may_pause') is False and f.get('exits')==['value'] and not f.get('type_params')
def signature(f):
    return ({p['id']:p['type']for p in f['ports']},f['returns'],f['exits'])

def forwarding_chain(ir,root):
    """Certify exact Load stable slots -> direct Call complete same stable
    port binding -> End return. No repeated described ABI or source labels.
    Different helper names and parameter display orders do not grant rights.
    """
    fs=ir['functions'];by={f['id']:f for f in fs}
    chain=[];seen={root};f=by[root]
    while len(chain)<MAX_CHAIN:
        code=f['code'];n=len(f['ports'])
        if len(code)!=n+2 or not pure(f) or f['locals']!=[p['id']for p in f['ports']] or [x['op']for x in code]!=['load']*n+['call','end']:
            break
        c,e=code[-2:];target=fs[c['a']]
        if c['b']!=n or e['a']!=0 or not pure(target) or signature(f)!=signature(target) or target['id'] in seen:break
        loads=code[:-2];ps={p['slot']:p['id']for p in f['ports']};ts={p['slot']:p['id']for p in target['ports']}
        binds=[]
        for i,(load,slot) in enumerate(zip(loads,c['edges'])):
            a=ps.get(load['a']);b=ts.get(slot)
            if a is None or b is None or a!=b:break
            binds.append({'port_id':a,'caller_slot':load['a'],'callee_slot':slot,'evaluation_index':i})
        if len(binds)!=n or len(c['edges'])!=n or {b['port_id']for b in binds}!=set(ps.values()):break
        chain.append({'from_definition':f['id'],'to_definition':target['id'],'pc':c['pc'],'path':c['path'],
            'source_signature_sha256':sha(signature(f)),'bindings':binds,
            'forwarded_exit':'value','kind':'checked_exact_pure_stable_port_forward'})
        f=target;seen.add(f['id'])
    return chain,f['id']

def data_path(flow,owner,first,last):
    # A local *may reach* data path is only independent structural evidence,
    # not concrete value identity. Do not walk unrelated definitions or
    # interfacial reference edges to fabricate a local producer.
    nodes={n['id']:n for n in flow['nodes'] if n.get('def_id')==owner}
    allowed={'may_reach_on_normal_cfg','normal_return_possible'}
    adj=defaultdict(list)
    for e in flow['edges']:
        if e['kind']=='data'and e.get('status')in allowed and e['from']in nodes and e['to']in nodes:adj[e['from']].append(e)
    todo=deque(first);prev={x:None for x in first}
    ends=set(last)
    while todo:
        x=todo.popleft()
        if x in ends:
            out=[]
            while prev[x]is not None:
                edge=prev[x];out.append(edge);x=edge['from']
            return list(reversed(out))
        for e in adj[x]:
            z=e['to']
            if z not in prev:prev[z]=e;todo.append(z)
    return None

def align(alignment,causal,target,case_id,actual,flow,ir,trace,*,approved_target_sha256,program,checked_sha256,trace_binding,input_channel,output_channel,causal_graph):
    exact_case=next((x for x in target.get('cases',[])if x.get('id')==case_id and x.get('input_sha256')==trace_binding.get('input_sha256')),None)
    required_count=len(exact_case['observations'].get(input_channel,[]))if exact_case else None
    base={'schema':SCHEMA,'target_sha256':approved_target_sha256,'target_case_id':case_id,
          'program':program,'checked_ir_sha256':checked_sha256,'trace_binding':trace_binding,
          'target_identity':{'id':target['id'],'revision':target['revision'],'authority':target['authority']},
          'refinement_scope':'independently pinned root roles; exact checked pure transparent forwarding chain; unique actual complete inner role stream only; never implementation approval or proof of all behavior'}
    def unknown(why,**fields):
        return {**base,'status':'unknown','reason':why,'scope':base['refinement_scope'],'matches':[],
            'mapped_occurrences':0,'unknown_occurrences':fields.pop('unknown_occurrences',required_count),
            'trace_event_stream_complete':trace.get('event_stream_complete'),
            'trace_omitted_events':trace.get('omitted_events'),'matched_callsite':None,**fields}
    if sha(target)!=approved_target_sha256:return unknown('independent target revision differs')
    if flow.get('program')!=program or flow.get('checked',{}).get('checked_ir_sha256')!=checked_sha256 or sha(ir)!=checked_sha256:
        return unknown('checked IR and source ProgramPin do not match')
    if trace_binding.get('program')!=program or trace_binding.get('checked_ir_sha256')!=checked_sha256 or trace_binding.get('input_sha256')!=sha(actual.get('args',{})) or trace_binding.get('result_sha256')!=sha(actual.get('result')):
        return unknown('actual run input/output or ProgramPin differs')
    if ir['schema']!=1 or not trace.get('scope')=='interpreted_actual_dispatch':
        return unknown('current transparent refinement is pure lossless schema1 interpreted only')
    # Validate complete actual identity stream. An omitted suffix cannot prove
    # uniqueness or a missing role. We do not guess a later matching frame.
    if trace.get('program_identity_mismatches')!=0 or trace.get('projection_failures')!=0 or trace.get('event_stream_complete')is not True or trace.get('omitted_events')!=0:
        return unknown('complete actual occurrence stream required for uniqueness')
    events=trace.get('events',[])
    if [x.get('seq')for x in events]!=list(range(1,len(events)+1))or not causal_graph or causal_graph.get('run_id')!=trace_binding['journal_sha256'] or causal_graph.get('trace_event_stream_complete')is not True:
        return unknown('actual occurrence / causal journal does not bind exact complete trace')
    lock=causal_graph.get('source_lock')or{}
    if lock.get('core_sha256')!=trace_binding.get('actual_core_sha256') or (lock.get('kind')=='checked-ir' and ((lock.get('authority')or{}).get('program_pin')!=program or lock.get('expected_canonical_sha256')!=checked_sha256)) or (lock.get('kind')=='source' and lock.get('expected_canonical_sha256')!=program['source_sha256']) or lock.get('kind')not in ('source','checked-ir'):
        return unknown('causal evidence authority differs')
    root=target['root_def_id'];byf={f['id']:f for f in ir['functions']}
    if root not in byf or not pure(byf[root]):return unknown('independent root is not a supported pure activation')
    if target.get('interface') and {k:v for k,v in target['interface'].items()if k!='type_params'}!={'params':signature(byf[root])[0],'returns':signature(byf[root])[1]}:
        return unknown('independent root signature mismatch')
    case=next((x for x in target['cases']if x['id']==case_id),None)
    if not case or sha(actual['args'])!=case['input_sha256']:return unknown('input outside approved case')
    channels={x['id']:x for x in target['channels']};ch_in=channels[input_channel];ch_out=channels[output_channel]
    if (ch_in.get('endpoint')or{}).get('def_id')!=root or (ch_in.get('endpoint')or{}).get('kind')!='input_port' or (ch_out.get('endpoint')or{}).get('def_id')!=root or (ch_out.get('endpoint')or{}).get('kind')!='return' or ch_out['endpoint'].get('exit')!='value':
        return unknown('independent indexed role is not attached to exact root ports/exit')
    inputs,err=alignment.values(actual,ch_in);outputs,err2=alignment.values(actual,ch_out)
    exin=case['observations'][input_channel];exout=case['observations'][output_channel]
    total=len(exin)
    if total>MAX_ROLE_OCCURRENCES:return unknown('role occurrence scope exceeds bounded refinement')
    links={(e['from'],e['to'])for e in case['edges']if e['kind']=='indexed_correspondence'}
    if err or err2 or len(inputs)!=len(outputs) or len(inputs)!=total or len(exout)!=total or not total or any((x['id'],y['id'])not in links for x,y in zip(exin,exout)):
        return unknown('complete independently specified indexed occurrence cardinality differs',unknown_occurrences=total)
    if any(not alignment.same(v,x['value'])for v,x in zip(inputs,exin)):
        return unknown('observed root input roles differ from independent case',unknown_occurrences=total)
    contexts={};returns={};children=defaultdict(list);branches=[]
    for e in events:
        if e['kind']=='activation':
            ctx=e['context']
            if ctx in contexts or len(contexts)>=MAX_CONTEXTS:return unknown('duplicate or excessive actual activation identity')
            contexts[ctx]=e;children[e.get('parent_context')].append(e)
        elif e['kind']=='return':
            if e['context']in returns:return unknown('duplicate actual return identity')
            returns[e['context']]=e
        elif e['kind']=='branch':branches.append(e)
    roots=children[None]
    if len(roots)!=1 or roots[0]['definition']!=root:return unknown('nonunique actual root activation')
    root_ctx=roots[0]['context']
    def complete(e):
        r=returns.get(e['context'])
        return r and r.get('definition')==e['definition']and r.get('parent_context')==e.get('parent_context') and r['seq']>e['seq']
    if not complete(roots[0]):return unknown('root not actually completed')
    # Checked transparent chain and exact actual child/return bind the
    # replacement region; truncated record/list inputs are not guessed.
    chain,anchor=forwarding_chain(ir,root);outer=root_ctx;steps=[]
    for hop in chain:
        kids=children[outer]
        if len(kids)!=1:return unknown('transparent checked layer did not have exactly one observed child',checked_forwarding_chain=chain)
        child=kids[0];site=child.get('callsite')or{}
        if child['definition']!=hop['to_definition']or site.get('definition')!=hop['from_definition']or site.get('pc')!=hop['pc']or site.get('path')!=hop['path']or not complete(child):
            return unknown('actual forwarding child/callsite differs from checked path',checked_forwarding_chain=chain)
        parent=contexts[outer];parent_ret=returns[outer];ret=returns[child['context']]
        if not parent['seq']<child['seq']<ret['seq']<parent_ret['seq']:return unknown('actual forwarding lifetime order differs')
        before=causal.reach(causal_graph,parent['seq'],child['seq']);after=causal.reach(causal_graph,ret['seq'],parent_ret['seq'])
        if before['status']!='observed_happens_before'or after['status']!='observed_happens_before':
            return unknown('actual causal parent/return connection not established')
        steps.append({**hop,'parent_context':outer,'child_context':child['context'],
              'parent_activation_seq':parent['seq'],'child_activation_seq':child['seq'],
              'child_return_seq':ret['seq'],'parent_return_seq':parent_ret['seq'],
              'actual_enter_witness':before,'actual_return_witness':after})
        outer=child['context']
    # All candidate groups under the mechanically proven boundary, using
    # actual checked callsite + possible local data dependency and exact
    # complete observed input/result values. No semantic role name guesses.
    fn=byf[anchor];calls={r['pc']:r for r in fn['code']if r['op']=='call'}
    groups=defaultdict(list)
    for e in children[outer]:
        site=e.get('callsite')or{};r=calls.get(site.get('pc'))
        if not r or site.get('definition')!=anchor or site.get('path')!=r['path']or ir['functions'][r['a']]['id']!=e['definition']or not complete(e):
            return unknown('observed child not an exact complete checked direct call',checked_forwarding_chain=chain)
        groups[(r['pc'],e['definition'])].append(e)
        if len(groups)>MAX_SITES:return unknown('actual callsite candidate bound',checked_forwarding_chain=chain,actual_forwarding_chain=steps,anchor_definition=anchor)
    input_multiplicity=defaultdict(int)
    for v in inputs:input_multiplicity[sha(v)]+=1
    start=[n['id']for n in flow['nodes']if n.get('def_id')==anchor and n['kind']=='input_port'and n.get('port_id')==ch_in['endpoint']['port_id']]
    end=[n['id']for n in flow['nodes']if n.get('def_id')==anchor and n['kind']=='return'and n.get('exit')=='value']
    candidates=[]
    rejected=[]
    for (pc,callee),group in sorted(groups.items()):
        node='op:'+anchor+':'+str(pc)
        if len(group)!=total:
            rejected.append({'definition':callee,'pc':pc,'reason':'observed occurrence cardinality differs'});continue
        inp=data_path(flow,anchor,start,[node]);out=data_path(flow,anchor,[node],end)
        if not inp or not out:
            rejected.append({'definition':callee,'pc':pc,'reason':'no checked local possible input/output dependency'});continue
        mapped=[];why=None
        for i,e in enumerate(group):
            r=returns[e['context']]
            mv=[]
            for port,v in e.get('inputs',{}).items():
                for p in alignment.outline_matches(v,inputs[i]):mv.append((port,p))
            mids=alignment.outline_matches(r.get('value'),outputs[i])
            if len(mv)!=1 or len(mids)!=1:why='nonunique or incomplete exact observed input/return subvalue';break
            porta,ipath=mv[0]
            if not any(x['kind']=='data'and x['from']==node and x.get('target_def_id')==callee and x.get('port_id')==porta for x in flow['edges']):
                why='matched actual input has no checked stable port edge';break
            q=causal.reach(causal_graph,e['seq'],r['seq'])
            if q['status']!='observed_happens_before':why='no justified activation-to-return causal witness';break
            descendants={e['context']}
            for ev in events:
                if ev['kind']=='activation'and ev.get('parent_context') in descendants and e['seq']<ev['seq']<r['seq']:descendants.add(ev['context'])
            b=[{'definition':z['definition'],'def_id':z['definition'],'pc':z['pc'],'path':z['path'],'condition':z['condition'],'successor_pc':z['successor_pc'],'context':z['context'],'seq':z['seq']}for z in branches if z['context']in descendants and e['seq']<z['seq']<r['seq']]
            mapped.append({'index':i,'target_input_occurrence':exin[i]['id'],'target_output_occurrence':exout[i]['id'],'input_role_id':exin[i]['role_id'],'expected_output_role_id':exout[i]['role_id'],
                'actual_input':inputs[i],'actual_output':outputs[i],'target_expected_output':exout[i]['value'],
                'occurrence_identity_grade':'distinct_complete_input_value_in_this_case'if input_multiplicity[sha(inputs[i])]==1 else 'ordered_index_only_not_distinct_semantic_identity',
                'status':'observed_match'if alignment.same(outputs[i],exout[i]['value'])else 'conflict',
                'implementation':{'stable_def_id':callee,'callsite':node,'callsite_path':calls[pc]['path'],'input_port_id':porta,'input_subpath':ipath,'return_subpath':mids[0],
                    'activation_context':e['context'],'parent_context':outer,'activation_seq':e['seq'],'return_seq':r['seq'],'branches':b,
                    'actual_causal_support':q,'forwarding_contexts':[root_ctx]+[x['child_context']for x in steps]}})
        if why:rejected.append({'definition':callee,'pc':pc,'reason':why});continue
        candidates.append({'definition':callee,'pc':pc,'path':calls[pc]['path'],'possible_local_input_dependency':inp,'possible_local_output_dependency':out,'matches':mapped})
    if len(candidates)!=1:
        return unknown('multiple exact role-stream candidates; no arbitrary assignment'if len(candidates)>1 else 'no complete unique indexed role-stream candidate under checked refinement',
                        checked_forwarding_chain=chain,actual_forwarding_chain=steps,anchor_definition=anchor,
                        candidate_sites=[{**{k:v for k,v in x.items()if k!='matches'},'actual_candidate_occurrences':[{
                            'target_input_occurrence':m['target_input_occurrence'],'target_output_occurrence':m['target_output_occurrence'],
                            'activation_context':m['implementation']['activation_context'],'activation_seq':m['implementation']['activation_seq'],'return_seq':m['implementation']['return_seq'],
                            'input_port_id':m['implementation']['input_port_id'],'input_subpath':m['implementation']['input_subpath'],'return_subpath':m['implementation']['return_subpath']}for m in x['matches']]}for x in candidates],
                        rejected_sites=rejected,unknown_occurrences=total)
    c=candidates[0];status='conflict'if any(x['status']=='conflict'for x in c['matches'])else 'observed_match'
    return {**base,'status':status,'scope':base['refinement_scope'],
            'checked_forwarding_chain':chain,'actual_forwarding_chain':steps,'anchor_definition':anchor,
            'matched_callsite':{'definition':c['definition'],'pc':c['pc'],'path':c['path']},
            'possible_local_input_dependency':c['possible_local_input_dependency'],'possible_local_output_dependency':c['possible_local_output_dependency'],
            'mapped_occurrences':total,'unknown_occurrences':0,'total_target_occurrences':total,
            'trace_event_stream_complete':True,'trace_omitted_events':0,'matches':c['matches'],
            'relation_semantics':'indexed correspondence + actual activation/return causal witnesses; possible data dependency is not exact runtime value-flow proof; no added causal obligation'}
