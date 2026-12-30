"""Predicate-guided proposals using the existing checked-IR abstract domain.
Only this bounded candidate planner is new. All concrete executions are made
by the existing explore VM path; no symbolic result is an actual witness.
"""
import copy,json
from pathlib import Path
from experiments.object_view import Error,need,canon,sha
from hashlib import sha256

MAX_LEAVES=12
MAX_PROBES=64
MAX_WORK=360000
MAX_COMPARISONS=64
LO=-(1<<63);HI=(1<<63)-1

def route(x,p):
    for k in p:
        need((type(x)is dict and type(k)is str and k in x) or (type(x)is list and type(k)is int and 0<=k<len(x)),'E_INPUT','search path must already exist in seed argument values')
        x=x[k]
    return x

def accept(doc,sim):
    need(set(doc) in ({'schema','entry','base'},{'schema','entry','base','vary'}) and isinstance(doc['entry'],str) and doc['entry'] and isinstance(doc['base'],dict) and set(doc['base'])<={'args','budget','max_frames','trace_limit'},'E_INPUT','guided search accepts only one pure ordinary seed and optional args path scope')
    need(isinstance(doc['base'].get('args'),dict),'E_INPUT','explicit seed args required')
    suite={'schema':'bind.simulation-cases-v1','entry':doc['entry'],'cases':[{'id':'seed',**doc['base']}]}
    cases=sim.expand(suite);base=cases[0][1]
    scope=doc.get('vary',[['args']]);need(isinstance(scope,list)and 1<=len(scope)<=MAX_LEAVES,'E_INPUT','one to twelve scopes')
    scopes=[];leaves=[]
    def walk(x,p):
        need(len(p)<=16,'E_RESOURCE','guided nested path depth exceeds 16')
        if type(x) in (int,bool,str):
            if type(x)is int:need(LO<=x<=HI,'E_INPUT','seed integer must be i64')
            if type(x)is str and len(x)>256:return
            leaves.append(p);need(len(leaves)<=MAX_LEAVES,'E_RESOURCE','more than 12 scalar leaves in selected scope; narrow vary')
        elif isinstance(x,dict):
            for k,v in sorted(x.items()):walk(v,p+[k])
        elif isinstance(x,list):
            for i,v in enumerate(x):walk(v,p+[i])
    for p in scope:
        need(isinstance(p,list)and 1<=len(p)<=16 and p[0]=='args'and all(type(k)is str or type(k)is int and k>=0 for k in p),'E_INPUT','vary is an existing args path; no external/cell/scheduler input generation')
        need(not any(p[:len(q)]==q or q[:len(p)]==p for q in scopes),'E_INPUT','overlapping vary scopes')
        scopes.append(p);walk(route(base,p),p)
    need(leaves,'E_INPUT','no supported scalar input leaf in vary scope')
    return doc['entry'],cases,{'kind':'predicate_guided_one_leaf_search','seed_args_sha256':sha(base['args']),'vary':scopes,'leaf_paths':leaves}

def type_map(ir,receipt):
    # Exact same type key enumeration as flow_analysis.declared_analysis;
    # consume its actual canonical normalization, not a second checker.
    types={}
    for f in ir['functions']:
        for t in [f['returns'],*[p['type']for p in f['ports']],*[r['literal']['type']for r in f['code']if r['op']=='const_int'],*[r['to']for r in f['code']if r['op']=='cast_int']]:
            types.setdefault(json.dumps(t,sort_keys=True,separators=(',',':')),t)
    vals=receipt['assumptions']['canonical_type_projection']
    need(len(vals)==len(types),'E_PIN','actual normalized type table mismatch')
    return dict(zip(types,vals))

def widen(ab,x,path):
    # Build one widened *abstract* input, retaining all other seed values.
    # Use existing domain constructors; no concrete instruction evaluator.
    if not path:
        if type(x)is bool:return ab.boolean()
        if type(x)is int:return ab.integer()
        if type(x)is str:return ab.text()
        return ab.ANY
    k=path[0]
    if type(x)is dict:
        return ab.product({s:widen(ab,v,path[1:])if s==k else ab.const(v)for s,v in x.items()})
    if type(x)is list:
        if len(x)>ab.ITEMS:return ab.ANY # no claim to item-specific analysis
        vs=[widen(ab,v,path[1:])if i==k else ab.const(v)for i,v in enumerate(x)]
        return ab.seq(len(x),len(x),vs,ab.merged(vs))
    return ab.ANY

def proposed_edges(ab,A,ir):
    # Union of conditional facts from actually visited *abstract* call contexts.
    # Unknown/nonvisited contexts cannot be ruled out or counted as candidates.
    found={}
    for (i,_),r in A.cache.items():
        for b in ab.branch_rows(ir['functions'][i],r.facts,'explicit_input_assumptions'):
            if b['kind']!='branch':continue
            for d in ('true','false'):
                s=b[d+'_edge']['status']
                if s in ('proven','possible'):
                    k=(b['def_id'],b['pc'],b['path'],d)
                    if found.get(k)!='proven':found[k]=s
    return found

def actual_edges(actual):
    can=actual.get('trace',{})
    return {(x['definition'],x['pc'],x['path'],d):x[d+'_count'] for x in can.get('branches',[]) for d in ('true','false')if x[d+'_count']>0}

def locator(k):return {'definition':k[0],'pc':k[1],'path':k[2],'condition':k[3]}

def generate(ir,graph,abstract,entry,base,domain,seed_result,seed_overlay,outcome,max_exec,max_budget,sim):
    """Return only selected candidates for the old explore loop. Compare probes
    have no authority to assert branch truth or publish a source edit."""
    import flow_analysis
    flow_analysis.verify_pins()
    need(ir.get('schema')==1,'E_FLOW_UNSUPPORTED','guided search currently requires admitted schema1 IR')
    fids={f['id']:i for i,f in enumerate(ir['functions'])};i=fids[entry];f=ir['functions'][i]
    need(not f['effect_mask'] and not f['requires_atomic'] and not f.get('type_params'),'E_FLOW_UNSUPPORTED','candidate generation only for declared pure non-generic entry; dynamic effects unknown')
    need(abstract and abstract['checked_ir_sha256']==graph['checked']['checked_ir_sha256']and abstract['program']==graph['program'],'E_FLOW_UNSUPPORTED','guided search requires same-pin actual abstract analysis')
    # Seed must have complete branch-count evidence before calling any edge new.
    info={'schema':'bind.predicate-guided-search-v1','planner_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),
          'program':graph['program'],'checked_ir_sha256':graph['checked']['checked_ir_sha256'],
          'seed_args_sha256':sha(base['args']),'leaf_paths':domain['leaf_paths'],'probes':[],
          'candidates':[],'selected':[],'work':0,'status':'unknown','global_completeness':False,
          'scope':'one leaf changes; bounded abstract comparison threshold suggestions; concrete VM decides; not global path proof or business approval'}
    if not seed_overlay or not seed_overlay.get('coverage_complete') or outcome not in ('returned','observed_error_or_terminal_outcome'):
        info['reason']='seed actual terminal or coverage incomplete';return [],info
    import abstract_branches as ab
    tm=type_map(ir,abstract);seed=actual_edges(seed_result)
    # Strictly scoped observer of the existing analysis transfer. The original
    # cmp always computes the result, even when observer capacity is exhausted.
    original=ab.cmp;pool={};work=0;probes=0
    args=base['args']
    need(set(args)=={p['id']for p in f['ports']},'E_INPUT','seed argument IDs mismatch exact checked entry')
    def analyze(aa):
        nonlocal work,probes
        if work+ab.WORK>MAX_WORK or probes>=MAX_PROBES:return None
        A=ab.Analyzer(ir,tm);A.analyze(i,aa);work+=A.total;probes+=1
        return A
    for path in domain['leaf_paths']:
        current=route(base,path);kind={int:'int',str:'text',bool:'bool'}[type(current)];thresholds={}
        def candidate_cmp(op,a,b):
            # No source model, no guessed truth. A non-singleton operand of
            # same kind and a singleton other side suggests a threshold.
            if len(thresholds)<MAX_COMPARISONS:
                for relation,x,y in ((op,a,b),(ab.REV[op],b,a)):
                    if x.kind==y.kind==kind and not ab.exact(x) and ab.exact(y):
                        v=ab.only(y)
                        if type(v)is type(current):thresholds[(relation,v)]=None
            return original(op,a,b)
        aa=tuple(widen(ab,args[p['id']],path[2:])if p['id']==path[1]else ab.const(args[p['id']])for p in f['ports'])
        ab.cmp=candidate_cmp
        try:A=analyze(aa)
        finally:ab.cmp=original
        if A is None:break
        vals={}
        # c-1,c,c+1 are precise boundaries for the observed integer relation,
        # but x may be derived from the chosen input rather than identical;
        # therefore proposals only, and all selected ones require actual VM.
        for (rel,v) in sorted(thresholds,key=lambda x:canon(list(x))):
            candidates=[v-1,v,v+1]if kind=='int'else [v]
            for c in candidates:
                if c==current or kind=='int'and not LO<=c<=HI:continue
                vals.setdefault(c,[]).append({'comparison':rel,'opposed_abstract_singleton':v})
        if kind=='bool':vals.setdefault(not current,[])
        elif kind=='text' and thresholds:
            compared={v for _,v in thresholds}
            if ''!=current and ''not in compared:vals.setdefault('',[{'comparison':'outside_observed_text_singletons'}])
        # Prefer candidate near the seed value and boundary; cap each leaf
        # before constructing massive cross products; no arbitrary role values.
        ranked=sorted(vals,key=lambda c:(abs(c-current)if kind=='int'else 0,canon(c)))[:16]
        info['probes'].append({'path':path,'seed_value':current,'opposed_singletons':[{'comparison':rel,'value':v}for rel,v in sorted(thresholds,key=lambda x:canon(list(x)))],
                              'abstract_work':A.total,'contexts':len(A.cache),'candidate_pool':len(vals),'pool_truncated':max(0,len(vals)-len(ranked)),
                              'scope':'observed abstract comparisons while this leaf widened; causal input dependency not proven'})
        for val in ranked:
            c=copy.deepcopy(base);route(c,path[:-1])[path[-1]]=val
            # actual simulation validates unchanged per-case settings.
            sim.checked_scenario(c)
            pool[sha(c['args'])]={'case':c,'path':path,'from':current,'to':val,'thresholds':vals[val]}
    # Fair per-leaf round robin ensures a large numeric pool doesn't starve enum probes.
    buckets={}
    for h,r in pool.items():buckets.setdefault(tuple(r['path']),[]).append((h,r))
    candidates=[]
    for round in range(max((len(x)for x in buckets.values()),default=0)):
        for path,rows in buckets.items():
            if round>=len(rows):continue
            h,r=rows[round];aa=tuple(ab.const(r['case']['args'][p['id']])for p in f['ports']);A=analyze(aa)
            if A is None:break
            deduced=proposed_edges(ab,A,ir);new={k:s for k,s in deduced.items()if k not in seed}
            r['candidate_sha256']=h;r['abstract_new_edges']=[{**locator(k),'conditional_status':s}for k,s in sorted(new.items())];r['predicted']=new
            r['abstract_work']=A.total;candidates.append(r)
        if A is None:break
    # Greedy set cover only over candidate suggestions, never over claim of all
    # reachable edges. Prefer conditional-proven new edges on tie.
    limit=max(0,min(max_exec-1,max_budget//base['budget']-1,11));seen=set(seed);selected=[]
    def select(r):
        r['selected_id']='guided/'+str(len(selected));selected.append((r['selected_id'],r['case']));seen.update(r['predicted'])
    # Reserve adjacent test pairs for threshold boundaries. Different inputs
    # may reach the same later edge for different reasons; greedy branch
    # novelty alone would suppress this useful discriminating observation.
    # c is an opposed abstract singleton, not necessarily an identity
    # projection of the leaf. Actual adjacency confirms or refutes.
    pairs=[];pair_seen=set()
    for probe in info['probes']:
        path=probe['path'];current=probe['seed_value']
        if type(current)is not int:continue
        for evidence in probe['opposed_singletons']:
            c=evidence['value'];rel=evidence['comparison']
            a,b=(c-1,c)if rel in ('lt','ge')else (c,c+1)
            if b>HI:a,b=c-1,c
            pairkey=(*path,a,b)
            if a<LO or pairkey in pair_seen:continue
            pair_seen.add(pairkey)
            left=next((r for r in candidates if r['path']==path and r['to']==a),None)if a!=current else 'seed'
            right=next((r for r in candidates if r['path']==path and r['to']==b),None)if b!=current else 'seed'
            if left is None or right is None:continue
            pending=[r for r in (left,right)if r!='seed' and 'selected_id'not in r]
            if len(selected)+len(pending)>limit:continue
            for r in pending:select(r)
            pairs.append({'path':path,'opposed_threshold':c,'comparison':rel,'values':[a,b],
                          'left':'seed'if left=='seed'else left['selected_id'],'right':'seed'if right=='seed'else right['selected_id']})
    info['boundary_pairs']=pairs
    while len(selected)<limit:
        opts=[r for r in candidates if 'selected_id'not in r and set(r['predicted'])-seen]
        if not opts:break
        def rank(r):
            delta=set(r['predicted'])-seen
            return (len(delta),sum(r['predicted'][k]=='proven'for k in delta),-abs(r['to']-r['from'])if type(r['to'])is int else 0)
        r=max(opts,key=rank);select(r)
    # If abstract transfer could not distinguish an edge, test a small number
    # of actual threshold candidates anyway; never equate no selected proof
    # with absence of a counterexample.
    for r in candidates:
        if len(selected)>=min(limit,3):break
        if 'selected_id'in r:continue
        select(r)
    for r in candidates:
        row={k:v for k,v in r.items()if k not in ('case','predicted')}
        info['candidates'].append(row)
        if r.get('selected_id'):info['selected'].append(row)
    info.update(work=work,abstract_probes=probes,pool_count=len(pool),ranked_count=len(candidates),selected_count=len(selected),
                unranked_due_bound=max(0,len(pool)-len(candidates)),status='bounded_candidates' if selected else 'unknown_no_selected_candidate',
                reason=None if selected else 'no derived candidate or configured budget/work exhausted')
    flow_analysis.verify_pins()
    return selected,info

def observations(info,journals,summaries,edges):
    # Exact actual edge counts retained by existing explorer. No branch count
    # difference claimed if either run lacks complete terminal observation.
    eligible=lambda r:r.get('status')=='actual_traced'and r.get('coverage_complete')and r.get('outcome')in ('returned','observed_error_or_terminal_outcome')
    seed=next((r for r in summaries if r['case']=='seed'),None);out=[]
    for proposal in sorted(info['selected'],key=lambda r:int(r['selected_id'].split('/')[-1])):
        r=next((r for r in summaries if r['case']==proposal['selected_id']),None)
        row={'case':proposal['selected_id'],'path':proposal['path'],'before':proposal['from'],'after':proposal['to'],'status':'unknown','actual_new_edges':[]}
        if seed and r and eligible(seed)and eligible(r):
            a=journals[seed['file']]['result']['actual'];b=journals[r['file']]['result']['actual'];aa=actual_edges(a);bb=actual_edges(b)
            new=set(bb)-set(aa);changes={k for k in set(aa)|set(bb)if aa.get(k,0)!=bb.get(k,0)}
            predicted={(p['definition'],p['pc'],p['path'],p['condition'])for p in proposal['abstract_new_edges']}
            row.update(status='observed_new_branch'if new else 'observed_count_or_outcome_change'if changes or (a.get('status'),a.get('code'),sha(a.get('value')))!=(b.get('status'),b.get('code'),sha(b.get('value')))else 'no_observed_change',
                       seed_journal_sha256=seed['journal_sha256'],candidate_journal_sha256=r['journal_sha256'],actual_new_edges=[locator(k)for k in sorted(new)],
                       actual_count_changes=[{**locator(k),'before':aa.get(k,0),'after':bb.get(k,0)}for k in sorted(changes)],
                       predicted_new_observed=[locator(k)for k in sorted(new&predicted)],
                       predicted_new_not_observed=[locator(k)for k in sorted(predicted-new)],
                       normal_result_changed=a.get('status')==b.get('status')=='returned'and sha(a['value'])!=sha(b['value']),actual_code=b.get('code'),target=r.get('target'))
        out.append(row)
    return out

def boundary_observations(info,journals,summaries):
    def eligible(r):
        return r and r.get('status')=='actual_traced' and r.get('coverage_complete') and r.get('outcome')in ('returned','observed_error_or_terminal_outcome')
    by={r['case']:r for r in summaries};out=[]
    for p in info.get('boundary_pairs',[]):
        row={**p,'status':'unknown'}
        left,right=by.get(p['left']),by.get(p['right'])
        if eligible(left)and eligible(right):
            a=journals[left['file']]['result']['actual'];b=journals[right['file']]['result']['actual'];aa=actual_edges(a);bb=actual_edges(b)
            changed={k for k in set(aa)|set(bb)if aa.get(k,0)!=bb.get(k,0)}
            row.update(status='actual_boundary_change'if changed or (a.get('status'),a.get('code'),sha(a.get('value')))!=(b.get('status'),b.get('code'),sha(b.get('value'))) else 'no_observed_boundary_change',
                       left_journal_sha256=left['journal_sha256'],right_journal_sha256=right['journal_sha256'],
                       actual_count_changes=[{**locator(k),'left':aa.get(k,0),'right':bb.get(k,0)}for k in sorted(changed)],
                       left_code=a.get('code'),right_code=b.get('code'),
                       normal_result_changed=a.get('status')==b.get('status')=='returned'and sha(a['value'])!=sha(b['value']))
        out.append(row)
    return out
