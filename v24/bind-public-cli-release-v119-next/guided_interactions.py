"""Bounded two-dimensional proposals, using the existing abstract analyzer,
actual VM/Scheduler, and independently pinned goal comparison. No simulator.
Only the explicitly allowed scalar paths are changed. A four-case actual
control group is required before claiming a combination-specific observation.
"""
import copy,itertools
from pathlib import Path
from hashlib import sha256
from experiments.object_view import Error,need,canon,sha
import guided_search as gs
MAX_AXES=4
MAX_WORK=360000
MAX_PROBES=64
MAX_THRESHOLDS=24
MAX_VALUES=6
MAX_PAIR_POOL=48
LO=-(1<<63);HI=(1<<63)-1

def accept(doc,sim):
    need(isinstance(doc,dict) and set(doc)=={'schema','entry','base','vary'} and isinstance(doc['entry'],str) and doc['entry'] and isinstance(doc['base'],dict),'E_INPUT','interaction search requires one explicit seed and two to four allowed scalar axes')
    base_spec=doc['base'];need(set(base_spec)<=sim.FIELDS and isinstance(base_spec.get('args'),dict),'E_INPUT','explicit seed args/settings required')
    cases=sim.expand({'schema':'bind.simulation-cases-v1','entry':doc['entry'],'cases':[{'id':'seed',**base_spec}]})
    base=cases[0][1]
    axes=doc['vary'];need(isinstance(axes,list) and 2<=len(axes)<=MAX_AXES,'E_RESOURCE','interaction axes must number two to four')
    result=[];paths=[]
    for row in axes:
        need(isinstance(row,dict) and set(row) in ({'path'},{'path','min','max'}),'E_INPUT','axis selects existing scalar; integer axes must have min/max')
        p=row['path'];need(isinstance(p,list) and 2<=len(p)<=16 and all(type(k)is str or type(k)is int and k>=0 for k in p),'E_INPUT','invalid interaction path')
        need(not any(p[:len(q)]==q or q[:len(p)]==p for q in paths),'E_INPUT','duplicate/overlapping interaction axes')
        old=gs.route(base,p);need(type(old) in (int,bool,str),'E_INPUT','interaction axes must be exact scalar leaves')
        if type(old)is int:
            need(set(row)=={'path','min','max'} and type(row['min'])is type(row['max'])is int and LO<=row['min']<=old<=row['max']<=HI,'E_INPUT','integer axis requires explicit inclusive bounded domain containing seed')
        else:need(set(row)=={'path'} and (type(old)is bool or len(old)<=256),'E_INPUT','non-integer axis must be a short text or boolean; no arbitrary realm expansion')
        if base['scheduler']:
            need(len(p)==3 and p[0]in ('post','cancel') and type(p[1])is int and p[2]=='delay' and type(old)is int and row['min']>=0,'E_INPUT','scheduler profile changes only delays of existing virtual root posts/cancels with nonnegative explicit bounds')
            if p[0]=='post':need(isinstance(base['post'][p[1]].get('event'),str) and not base['post'][p[1]]['event'].startswith('@callback/'),'E_INPUT','reserved/external callback events are not virtual timing candidates')
        else:need(p[0]=='args','E_INPUT','pure mode only varies admitted argument paths')
        paths.append(p);result.append({**row,'seed_value':old})
    return doc['entry'],cases,{'kind':'bounded_interaction_search','profile':'virtual_timing_pairs'if base['scheduler'] else 'predicate_argument_pairs','axes':result,
       'seed_scenario_sha256':sha(base),'seed_args_sha256':sha(base['args']),'max_order':2,'global_completeness':False}

def changed(base,axes,assignments,sim):
    c=copy.deepcopy(base)
    for i,v in assignments.items():
        axis=axes[i];p=axis['path'];old=axis['seed_value']
        need(type(v)is type(old),'E_INPUT','candidate changes scalar kind')
        if type(v)is int:need(axis['min']<=v<=axis['max'],'E_INPUT','candidate outside declared axis bounds')
        elif type(v)is str:need(len(v)<=256,'E_INPUT','candidate string bound')
        gs.route(c,p[:-1])[p[-1]]=v
    sim.checked_scenario(c);return c

def values(axis,thresholds):
    """Only comparison constants or observed time boundaries; no range sweep.
    Keep near-seed boundary neighbors, prefer same canonical values across runs."""
    old=axis['seed_value'];out={}
    for evidence in thresholds:
        t=evidence['value']
        if type(t)is not type(old):continue
        for v in (t-1,t,t+1)if type(t)is int else (t,):
            if type(v)is int and not axis['min']<=v<=axis['max'] or type(v)is str and len(v)>256 or v==old:continue
            out.setdefault(v,[]).append(evidence)
    if type(old)is bool:out.setdefault(not old,[{'kind':'boolean_complement','value':not old}])
    ordered=sorted(out,key=lambda x:(abs(x-old)if type(x)is int else 0,canon(x)))[:MAX_VALUES]
    return [(x,out[x][:4])for x in ordered]

class ConditionalAnalyzer:
    def __init__(self,ir,graph,abstract,entry,base,axes):
        import flow_analysis
        flow_analysis.verify_pins()
        import abstract_branches as ab
        self.ab=ab;self.ir=ir;self.base=base;self.axes=axes;self.work=0;self.probes=0;self.cache={}
        need(abstract and abstract['program']==graph['program'] and abstract['checked_ir_sha256']==graph['checked']['checked_ir_sha256'],'E_PIN','interaction analysis requires exact same-pin abstract engine receipt')
        self.tm=gs.type_map(ir,abstract)
        self.n=next(i for i,f in enumerate(ir['functions'])if f['id']==entry)
        self.f=ir['functions'][self.n]
        need(not self.f['effect_mask'] and not self.f['requires_atomic'] and not self.f.get('type_params'),'E_FLOW_UNSUPPORTED','argument interaction planner requires pure non-generic schema1 entry')
        need(set(base['args'])=={p['id']for p in self.f['ports']},'E_INPUT','seed stable argument IDs differ')
    def analyze(self,c,axis=None):
        ab=self.ab
        key=(sha(c['args']),axis)
        if key in self.cache:return self.cache[key]
        if self.probes>=MAX_PROBES or self.work+ab.WORK>MAX_WORK:return None
        f=self.f;orig=ab.cmp;thresholds={}
        if axis is not None:
            p=self.axes[axis]['path'];old=self.axes[axis]['seed_value'];kind={int:'int',str:'text',bool:'bool'}[type(old)]
            aa=tuple(gs.widen(ab,c['args'][z['id']],p[2:])if z['id']==p[1]else ab.const(c['args'][z['id']])for z in f['ports'])
            def observe(op,a,b):
                if len(thresholds)<MAX_THRESHOLDS:
                    for relation,x,y in ((op,a,b),(ab.REV[op],b,a)):
                        if x.kind==y.kind==kind and not ab.exact(x) and ab.exact(y):
                            v=ab.only(y)
                            if type(v)is type(old):thresholds[(relation,v)]={'kind':'opposed_abstract_singleton','comparison':relation,'value':v}
                return orig(op,a,b)
            ab.cmp=observe
        else:aa=tuple(ab.const(c['args'][z['id']])for z in f['ports'])
        try:
            A=ab.Analyzer(self.ir,self.tm);A.analyze(self.n,aa)
        finally:ab.cmp=orig
        self.work+=A.total;self.probes+=1
        ret={'thresholds':list(thresholds.values()),'edges':gs.proposed_edges(ab,A,self.ir)}
        self.cache[key]=ret;return ret

def schedule_thresholds(seed,axis):
    # All posts/cancels already admitted and scheduled to the root. Treat
    # exact observed wait timeout and virtual request times as proposals only.
    # Never infer outcome order from equal timestamps, priority, or timeout.
    t=seed.get('trace',{});events=t.get('events',[])
    if not t.get('event_stream_complete') or t.get('omitted_events'):return []
    root={e.get('root_context')for e in events if e.get('kind')=='activation' and e.get('origin')=='root'}
    if len(root)!=1:return []
    context=next(iter(root))
    starts=[e for e in events if e.get('kind')=='simulated_input_requested' or e.get('kind')=='simulated_cancel_scheduled']
    # profile: schedules installed at virtual origin0. No inferred offset.
    if any(e.get('virtual_time')!=0 or e.get('target_context')!=context for e in starts):return []
    out=[]
    for e in starts:
        v=e.get('delay')
        if type(v)is int and v>=0:
            out.append({'kind':'actual_virtual_request_time','value':v,'event_seq':e['seq'],'request_kind':e['kind'],'event':e.get('event')})
    for e in events:
        if e.get('kind')=='scheduled_event_dequeued' and e.get('target_context')==context and e.get('event_kind')=='timeout' and type(e.get('due'))is int:
            out.append({'kind':'actual_root_timeout_boundary','value':e['due'],'event_seq':e['seq'],'event':e.get('event')})
    return out[:MAX_THRESHOLDS]

def admit_program(ir,graph,entry,domain):
    # Before any actual seed execution, bound this profile to same checked
    # local computation; no host imports or unresolved dynamic effects.
    need(ir.get('schema')==1 and sha(ir)==graph['checked']['checked_ir_sha256'],'E_FLOW_UNSUPPORTED','interaction search requires actual independently checked schema1 transport')
    f=next(f for f in ir['functions']if f['id']==entry)
    need(not ir.get('imports') and not f['requires_atomic'] and not f.get('type_params'),'E_FLOW_UNSUPPORTED','no host imports, root transaction requirement, or generic entry in interaction profile')
    if domain['profile']=='virtual_timing_pairs':
        need(not (f['effect_mask']&((1<<6)|(1<<7))),'E_FLOW_UNSUPPORTED','virtual timing profile excludes foreign and unresolved dynamic effects')
    else:need(not f['effect_mask'],'E_FLOW_UNSUPPORTED','argument interaction profile requires pure entry')

def generate(ir,graph,abstract,entry,base,domain,seed,seed_overlay,seed_outcome,max_exec,max_budget,sim):
    axes=domain['axes'];info={'schema':'bind.bounded-interaction-search-v1','planner_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),'program':graph['program'],'checked_ir_sha256':graph['checked']['checked_ir_sha256'],'profile':domain['profile'],'axes':axes,'seed_scenario_sha256':sha(base),'pool_count':0,'selected':[],'groups':[],'probes':[],'global_completeness':False,'status':'unknown','scope':'bounded pair proposals, not an exhaustive domain; no business conclusion without actual independently specified goal'}
    admit_program(ir,graph,entry,domain)
    if not seed_overlay or not seed_overlay.get('coverage_complete') or seed_outcome not in ('returned','observed_error_or_terminal_outcome'):
        info['reason']='seed actual complete terminal/branch evidence unavailable';return [],info
    limit=min(max_exec-1,max_budget//base['budget']-1,15)
    if limit<3:info['reason']='three additional actual controls do not fit configured limits';return [],info
    pool={};initial={};A=None;pool_omitted=False
    if base['scheduler']:
        if not seed_overlay.get('event_stream_complete'):
            info['reason']='seed actual event stream incomplete';return [],info
        for i,a in enumerate(axes):
            th=schedule_thresholds(seed,a)
            initial[i]=values(a,th);info['probes'].append({'axis':i,'fixed_changes':[],'thresholds':th})
    else:
        A=ConditionalAnalyzer(ir,graph,abstract,entry,base,axes)
        for i,a in enumerate(axes):
            r=A.analyze(base,i);th=r['thresholds']if r else []
            initial[i]=values(a,th)if r else []
            info['probes'].append({'axis':i,'fixed_changes':[],'thresholds':th,'bounded':r is None})
    def add(i,x,px,j,y,py):
        nonlocal pool_omitted
        # stable axes and values; no same-axis double change
        if i>j:i,x,px,j,y,py=j,y,py,i,x,px
        k=(i,canon(x),j,canon(y))
        if k in pool:return
        if len(pool)>=MAX_PAIR_POOL:pool_omitted=True;return
        pool[k]={'i':i,'j':j,'a':x,'b':y,'a_evidence':px,'b_evidence':py}
    # Conditional re-probe: hold a known threshold proposal fixed, then vary
    # the other allowed leaf. This exposes later gates hidden at the seed.
    for i,j in itertools.permutations(range(len(axes)),2):
        for x,px in initial[i][:3]:
            if A:
                c=changed(base,axes,{i:x},sim);r=A.analyze(c,j)
                if r is None:continue
                th=r['thresholds'];opts=values(axes[j],th)
                info['probes'].append({'axis':j,'fixed_changes':[{'axis':i,'value':x}],'thresholds':th,'bounded':False})
                # Prefer conditional discoveries, but retain independent pool
                # in case the abstract domain lost useful precision.
                by={v:ev for v,ev in opts}
                for v,ev in initial[j]:by.setdefault(v,ev)
                opts=list(by.items())[:MAX_VALUES]
            else:opts=initial[j]
            for y,py in opts:add(i,x,px,j,y,py)
    seed_edges=gs.actual_edges(seed);ranked=[]
    for r in pool.values():
        i,j,x,y=r['i'],r['j'],r['a'],r['b']
        a=changed(base,axes,{i:x},sim);b=changed(base,axes,{j:y},sim);both=changed(base,axes,{i:x,j:y},sim)
        score=(0,0,0)
        if A:
            # Bound abstract candidate ranking. A possible new combined
            # edge is a suggestion, never a proof of concrete interaction.
            aa,bb,cc=A.analyze(a),A.analyze(b),A.analyze(both)
            if all(z is not None for z in (aa,bb,cc)):
                new={k:v for k,v in cc['edges'].items()if k not in seed_edges and k not in aa['edges'] and k not in bb['edges']}
                score=(len(new),sum(v=='proven'for v in new.values()),len(set(cc['edges'])-set(seed_edges)))
                r['abstract_combination_only_candidates']=[{**gs.locator(k),'conditional_status':v}for k,v in sorted(new.items())][:24]
            else:r['abstract_ranking']='unknown_work_bound'
        else:
            # Arithmetic comparison of configured input delays only, not
            # event delivery/causal order. Prioritize relative-time reversals
            # requiring both perturbations; actual scheduler decides.
            cmp=lambda a,b:(a>b)-(a<b)
            s,t=axes[i]['seed_value'],axes[j]['seed_value']
            q0,qa,qb,qab=cmp(s,t),cmp(x,t),cmp(s,y),cmp(x,y)
            score=(int(qab!=q0 and qab!=qa and qab!=qb),int(qab!=q0),int(qab!=0 and q0!=0 and qab==-q0))
            r['relative_configured_delays']=[q0,qa,qb,qab]
        ranked.append((score,r,a,b,both))
    def rank(row):
        score,r,*_=row
        distance=sum(abs(r[k]-axes[r[i]]['seed_value'])for k,i in (('a','i'),('b','j'))if type(r[k])is int)
        return (*(-x for x in score),distance,canon([r['i'],r['j'],r['a'],r['b']]))
    ranked.sort(key=rank)
    selected=[];names={sha(base):'seed'}
    # One actual case per exact whole scenario. Every combination retains
    # both actual single-axis controls or is not selected.
    for score,r,a,b,both in ranked:
        if len(info['groups'])>=6:break
        hashes=[sha(c)for c in (a,b,both)]
        if len(selected)+sum(h not in names for h in set(hashes))>limit:continue
        group={'changes':[{'axis':r['i'],'path':axes[r['i']]['path'],'before':axes[r['i']]['seed_value'],'after':r['a'],'thresholds':r['a_evidence']},{'axis':r['j'],'path':axes[r['j']]['path'],'before':axes[r['j']]['seed_value'],'after':r['b'],'thresholds':r['b_evidence']}],
               'cases':{'seed':'seed'},'proposal_rank':list(score),'abstract_combination_only_candidates':r.get('abstract_combination_only_candidates',[])}
        if 'relative_configured_delays' in r:group['relative_configured_delays']=r['relative_configured_delays']
        for role,c,h in zip(('a_only','b_only','combined'),(a,b,both),hashes):
            if h not in names:
                name='interaction/'+str(len(selected));names[h]=name;selected.append((name,c));info['selected'].append({'id':name,'scenario_sha256':h,'args_sha256':sha(c['args'])})
            group['cases'][role]=names[h]
        info['groups'].append(group)
    if A:
        import flow_analysis
        flow_analysis.verify_pins();info.update(abstract_work=A.work,abstract_probes=A.probes)
    info.update(pool_count=len(pool),pool_limit=MAX_PAIR_POOL,pool_truncated=pool_omitted,selected_count=len(selected),status='bounded_candidates'if info['groups']else'unknown_no_selected_candidate',reason=None if info['groups']else'no authorized pair with available threshold/budget')
    return selected,info

def observations(info,journals,summaries):
    by={r['case']:r for r in summaries};out=[]
    for g in info['groups']:
        row={**g,'status':'unknown','global_completeness':False}
        cases=[by.get(g['cases'][k])for k in ('seed','a_only','b_only','combined')]
        if not all(r and r.get('status')=='actual_traced' and r.get('coverage_complete') and r.get('outcome')in ('returned','observed_error_or_terminal_outcome') and r.get('file')in journals for r in cases):
            row['reason']='at least one actual control incomplete or omitted';out.append(row);continue
        js=[journals[r['file']]for r in cases];actual=[j['result']['actual']for j in js]
        # Validate exact four inputs were produced by changing only the
        # two declared leaves; a branch count alone can't prove factorial control.
        base=js[0]['input'];need(sha(base)==info['seed_scenario_sha256'],'E_PIN','actual interaction seed differs')
        for i,roles in ((1,(0,)),(2,(1,)),(3,(0,1))):
            expected=copy.deepcopy(base)
            for k in roles:
                ch=g['changes'][k];p=ch['path'];need(gs.route(expected,p)==ch['before'],'E_PIN','actual interaction control seed differs')
                gs.route(expected,p[:-1])[p[-1]]=ch['after']
            need(expected==js[i]['input'],'E_PIN','actual scenario differs from exact pair controls')
        e=[gs.actual_edges(a)for a in actual];new=set(e[3])-set().union(*(set(z)for z in e[:3]))
        terminal=[(a.get('status'),a.get('code'))for a in actual]
        signatures=[sha({'status':a.get('status'),'code':a.get('code'),'value':a.get('value')})for a in actual]
        targets=[r.get('target',{}).get('status','unknown')for r in cases]
        target_new=targets==['observed_match','observed_match','observed_match','conflict']
        # Timing relations need complete actual event evidence, not inferred
        # order from timestamp equality. Report each observed event disposition
        # with its exact journal-local occurrence sequence and context.
        schedule=[]
        if info['profile']=='virtual_timing_pairs':
            if not all(r.get('event_stream_complete') for r in cases):
                row['reason']='actual virtual control event stream incomplete';out.append(row);continue
            for rr,a in zip(cases,actual):
                ev=[{k:x[k]for k in ('seq','virtual_time','target_context','event','status','due')if k in x}for x in a['trace']['events']if x.get('kind')=='scheduled_event_disposition']
                schedule.append({'case':rr['case'],'actual_dispositions':ev[:24],'omitted':max(0,len(ev)-24)})
        row.update(status='observed_combination_specific'if new or signatures[3]not in signatures[:3] or target_new else'no_combination_specific_observation_in_these_four_cases',
            journal_sha256_by_role={k:j['journal_sha256']for k,j in zip(('seed','a_only','b_only','combined'),js)},
            combination_only_actual_edges=[gs.locator(k)for k in sorted(new)],combined_terminal_differs_from_all_three=terminal[3]not in terminal[:3],
            combined_result_or_terminal_differs_from_all_three=signatures[3]not in signatures[:3],
            independent_target_statuses=targets,combination_only_independent_target_conflict=target_new,
            actual_terminal_status=[list(k)for k in terminal],actual_result_signature_sha256=signatures,
            actual_virtual_dispositions=schedule,
            scope='four exact retained terminal scenario observations; combination-only means absent in these controls, not global necessity, causal theorem, or approved repair')
        out.append(row)
    return out
