"""Bounded collection-shape proposals for the existing actual explorer.

A caller approves explicit existing argument containers and transformation
families. No invented keys/items, type mutations, source edits, external
inputs, or business-oracle inference. Shape interventions are proposals;
only the independently checked Program's concrete trace is observation.
"""
from __future__ import annotations
import copy,hashlib
from pathlib import Path
from experiments.object_view import need,canon,sha

MAX_AXES=4
MAX_MEMBERS=12
MAX_CASES=32
MAX_BYTES=512*1024
MAX_STATIC_WORK=270000
OPS={'remove_one','duplicate_one','replace_with_adjacent','swap_adjacent'}

def locate(x,p):
    for k in p:
        need((type(x)is dict and type(k)is str and k in x) or
             (type(x)is list and type(k)is int and 0<=k<len(x)),
             'E_INPUT','shape scope must select an existing argument container')
        x=x[k]
    return x

def accept(doc,sim):
    need(type(doc)is dict and {'schema','entry','base','vary'}<=set(doc)<={'schema','entry','base','vary','flow_scope','abstract_profile'} and
         doc['schema']=='bind.shape-search-v1' and
         type(doc['entry'])is str and doc['entry'] and type(doc['base'])is dict and
         set(doc['base'])<={'args','budget','max_frames','trace_limit'} and
         type(doc['base'].get('args'))is dict,'E_INPUT',
         'shape search uses a pure seed, existing argument-container scopes and explicit allowed operations')
    need(doc.get('abstract_profile','legacy') in ('legacy','collections-v1'),'E_INPUT','unknown structural abstract profile')
    need(doc.get('flow_scope','full') in ('full','entry'),'E_INPUT','shape flow_scope must be full or entry (execution always the complete Program)')
    need(len(canon(doc))<=MAX_BYTES,'E_RESOURCE','shape seed exceeds bounded transport')
    seed=sim.expand({'schema':'bind.simulation-cases-v1','entry':doc['entry'],
                     'cases':[{'id':'seed',**doc['base']}]})[0][1]
    axes=doc['vary'];need(type(axes)is list and 1<=len(axes)<=MAX_AXES,'E_RESOURCE','shape axes must number 1–4')
    validated=[];paths=[];cases=[('seed',seed)]
    seen={sha(seed['args'])};proposals=[]
    for axis in axes:
        need(type(axis)is dict and set(axis)=={'path','operations'},'E_INPUT','shape axis requires path and operations')
        p=axis['path'];ops=axis['operations']
        need(type(p)is list and 2<=len(p)<=16 and p[0]=='args' and
             all(type(k)is str or type(k)is int and k>=0 for k in p),
             'E_INPUT','shape axis must remain inside args')
        need(not any(p[:len(q)]==q or q[:len(p)]==p for q in paths),'E_INPUT','overlapping shape axes')
        x=locate(seed,p)
        need(type(x)in(list,dict) and 1<=len(x)<=MAX_MEMBERS,'E_RESOURCE','choose a nonempty argument collection with at most 12 members')
        need(type(ops)is list and 1<=len(ops)<=len(OPS) and
             all(type(op)is str and op in OPS for op in ops) and len(set(ops))==len(ops),
             'E_INPUT','unknown or duplicate shape operation')
        need(type(x)is list or ops==['remove_one'],'E_INPUT','record shape supports existing key removal only; no key/field inference')
        paths.append(p);validated.append({'path':p,'operations':ops,'kind':'list'if type(x)is list else 'record','seed_member_count':len(x)})
        def add(y,op,where):
            new=copy.deepcopy(seed);locate(new,p[:-1])[p[-1]]=y
            sim.checked_scenario(new);h=sha(new['args'])
            if h in seen:return
            need(len(cases)<MAX_CASES,'E_RESOURCE','shape proposal count exceeds 32 including seed; narrow authorized scope')
            need(len(canon(new))<=MAX_BYTES,'E_RESOURCE','shape candidate exceeds bounded transport')
            seen.add(h);name='shape/'+str(len(proposals))
            cases.append((name,new));proposals.append({'case':name,'axis_path':p,'operation':op,'members':where,
             'seed_collection_sha256':sha(x),'candidate_collection_sha256':sha(y),'candidate_args_sha256':h,
             'before_count':len(x),'after_count':len(y),'scope':'single explicitly authorized input shape edit, independent value semantics not inferred'})
        for op in ops:
            if type(x)is dict:
                for k in sorted(x):
                    y=copy.deepcopy(x);del y[k];add(y,op,[k])
            elif op=='remove_one':
                for i in range(len(x)):
                    add(copy.deepcopy(x[:i]+x[i+1:]),op,[i])
            elif op=='duplicate_one':
                for i in range(len(x)):
                    add(copy.deepcopy(x[:i]+[x[i]]+x[i:]),op,[i])
            elif op=='replace_with_adjacent':
                # Count-preserving candidate: replacement may reveal validators
                # that check arity but forget actual distinct bound identities.
                for i in range(len(x)-1):
                    for j,k in ((i,i+1),(i+1,i)):
                        y=copy.deepcopy(x);y[j]=copy.deepcopy(x[k]);add(y,op,[j,k])
            elif op=='swap_adjacent':
                for i in range(len(x)-1):
                    y=copy.deepcopy(x);y[i],y[i+1]=y[i+1],y[i];add(y,op,[i,i+1])
    return doc['entry'],cases,{'kind':'bounded_structural_neighborhood','axes':validated,'flow_scope':doc.get('flow_scope','full'),'abstract_profile':doc.get('abstract_profile','legacy'),
        'seed_args_sha256':sha(seed['args']),'proposals':proposals,'global_completeness':False,
        'planner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'scope':'only authorized collection neighbors; shape changes are not predicted valid inputs or approved business semantics'}

def admit_program(ir,graph,entry):
    f=next((f for f in ir['functions']if f['id']==entry),None)
    need(f is not None and not f['effect_mask'] and not f['requires_atomic'] and
         not f.get('type_params') and not ir.get('imports') and
         sha(ir)==graph['checked']['checked_ir_sha256'],'E_FLOW_UNSUPPORTED',
         'shape exploration requires same checked pure non-generic entry, no foreign import or live effects')

def predict(ir,graph,abstract,entry,cases,target,profile='legacy'):
    """Optional conditional abstract prediction, using the existing verified
    abstract analyzer. Unknown or skipped work is not a candidate rejection.
    Independent concrete goal applicability is attached, never inferred."""
    if profile=='collections-v1':
        from predict_collections import predict as predict_next
        return predict_next(ir,graph,abstract,entry,cases,target)
    import guided_search as gs
    fidx=next(i for i,f in enumerate(ir['functions'])if f['id']==entry);f=ir['functions'][fidx]
    goals={}
    if target and target.get('root_def_id')==entry:
        for t in target['cases']:
            goals.setdefault(t['input_sha256'],[]).append(t['id'])
    report={'schema':'bind.shape-prediction-v1','program':graph['program'],
            'checked_ir_sha256':graph['checked']['checked_ir_sha256'],'global_completeness':False,
            'scope':'pre-execution conditional abstract facts plus exact independent concrete-goal applicability; never predicted business verdict',
            'work':0,'cases':[]}
    if abstract and ir.get('schema')==1:
        import flow_analysis
        flow_analysis.verify_pins()
        import abstract_branches as ab
        need(abstract['program']==graph['program'] and
             abstract['checked_ir_sha256']==graph['checked']['checked_ir_sha256'],'E_PIN','shape prediction abstract source differs')
        tm=gs.type_map(ir,abstract)
    else:ab=None
    seed_edges=None
    for name,c in cases:
        h=sha(c['args']);matches=goals.get(h,[])
        item={'case':name,'args_sha256':h,'independent_case':matches[0]if len(matches)==1 else None,
              'independent_applicability':'exact_case'if len(matches)==1 else 'unknown_no_unique_case',
              'status':'unknown','abstract_contexts':0,'predicted_additional_edges':[]}
        if ab is not None and report['work']+ab.WORK<=MAX_STATIC_WORK and set(c['args'])=={p['id']for p in f['ports']}:
            A=ab.Analyzer(ir,tm);A.analyze(fidx,tuple(ab.const(c['args'][p['id']])for p in f['ports']))
            edges=gs.proposed_edges(ab,A,ir);report['work']+=A.total
            item['abstract_contexts']=len(A.cache);item['conditional_known_edges']=len(edges)
            item['unknown_functions']=len(A.unknown_functions)
            if name=='seed':seed_edges=set(edges)
            extra=set(edges)-(seed_edges or set())
            item['predicted_additional_edges']=[{**gs.locator(k),'conditional_status':edges[k]}for k in sorted(extra)[:128]]
            item['additional_edges_omitted']=max(0,len(extra)-128)
            item['status']='seed_conditional_facts'if name=='seed' and edges else 'conditional_candidates'if extra else 'unknown_no_distinguishing_prediction'if edges else 'unknown_no_supported_condition'
        else:item['reason']='no supported same-pin static domain or bounded abstract work exhausted'
        report['cases'].append(item)
    if ab is not None:flow_analysis.verify_pins()
    return report

def observe(domain,prediction,files,summaries):
    import guided_search as gs
    rows={r['case']:r for r in summaries}
    def eligible(r):
        return r and r.get('status')=='actual_traced' and r.get('coverage_complete') is True and r.get('outcome') in ('returned','observed_error_or_terminal_outcome')
    seed=rows.get('seed');out=[]
    for p in domain['proposals']:
        r=rows.get(p['case']);o={**p,'status':'unknown','actual_new_edges':[],'target':r.get('target',{'status':'unknown'})if r else {'status':'unknown'}}
        if eligible(seed) and eligible(r):
            a=files[seed['file']]['result']['actual'];b=files[r['file']]['result']['actual']
            aa=gs.actual_edges(a);bb=gs.actual_edges(b);new=set(bb)-set(aa)
            changed=[k for k in set(aa)|set(bb)if aa.get(k,0)!=bb.get(k,0)]
            pred=next(x for x in prediction['cases']if x['case']==p['case'])
            anticipated={(x['definition'],x['pc'],x['path'],x['condition']) for x in pred['predicted_additional_edges']}
            # Exact branch aggregate, not temporal causality. If raw events
            # truncate, no fabricated first missing decision or path order.
            prefix=[e for e in b['trace']['events'] if e['kind']=='branch' and
                    (e['definition'],e['pc'],e['path'],'true'if e['condition']else 'false') in new]
            o.update(status='observed_new_branch'if new else 'observed_count_change'if changed else 'no_observed_branch_change',
                seed_journal_sha256=seed['journal_sha256'],candidate_journal_sha256=r['journal_sha256'],
                actual_new_edges=[gs.locator(k)for k in sorted(new)[:128]],actual_new_edge_count=len(new),
                predicted_additional_observed=[gs.locator(k)for k in sorted(new&anticipated)],
                actual_branch_count_changes=[{**gs.locator(k),'before':aa.get(k,0),'after':bb.get(k,0)}for k in sorted(changed)[:128]],
                branch_count_changes_omitted=max(0,len(changed)-128),
                first_retained_new_branch=prefix[0]if prefix else None,
                event_stream_complete=r.get('event_stream_complete'),
                source_repair_status='pending_no_unique_program_repair'if o['target']['status']=='conflict' else 'not_asserted')
        out.append(o)
    return {'schema':'bind.shape-observations-v1','program':prediction['program'],'checked_ir_sha256':prediction['checked_ir_sha256'],
            'predictions':prediction,'observations':out,'global_completeness':False,
            'scope':'actual isolated authorized input-shape perturbations and independent exact-case comparisons; no program mutation, publish or global proof'}

def contrast(source,ir,graph,domain,files,summaries):
    """Contrast exact edge support across actual bounded interventions.
    Shared outcomes may be error propagation; no causal/temporal/root-cause
    inference. Return a small precise original source predicate when that
    checked locator has an unambiguous semantic node in the immutable source.
    """
    import guided_search as gs
    from experiments.object_view import locate as origins,at,semantic_nodes
    need(sha(source)==graph['program']['source_sha256'] and
         sha(ir)==graph['checked']['checked_ir_sha256'],'E_PIN','contrast Program differs')
    byid={r['case']:r for r in summaries}
    def valid(r):
        return r and r.get('status')=='actual_traced' and r.get('coverage_complete') is True and r.get('outcome') in ('returned','observed_error_or_terminal_outcome')
    seed=byid.get('seed')
    report={'schema':'bind.shape-branch-contrasts-v1','program':graph['program'],
            'checked_ir_sha256':graph['checked']['checked_ir_sha256'],
            'global_completeness':False,'patterns':[],'unknown_cases':[],
            'scope':'exact branch count support across only retained complete comparable runs; not first divergence, root cause or general business proof'}
    if not valid(seed):
        report['status']='unknown_seed';return report
    base=gs.actual_edges(files[seed['file']]['result']['actual'])
    # Positive support only. Unknown cases excluded and recorded, never treated
    # as counterexamples or absence of a branch.
    tested=[];edge_cases={};ops={}
    for p in domain['proposals']:
        name=p['case'];r=byid.get(name)
        if not valid(r):
            report['unknown_cases'].append(name);continue
        tested.append(name);ops[name]=p['operation']
        current=gs.actual_edges(files[r['file']]['result']['actual'])
        for k in set(current)-set(base):edge_cases.setdefault(k,set()).add(name)
    # Build exact source lookup lazily for only matched DefIDs. Bounded view
    # size avoids broad source reads to investigate sparse changed behavior.
    om=origins(source);cache={};fby={f['id']:f for f in ir['functions']}
    def anchor(k):
        did,pc,path,direction=k;ins=fby[did]['code'][pc]
        need(ins['op']=='jump_false' and ins['path']==path and ins['pc']==pc,'E_PIN','contrast locator differs from checked branch')
        a={**gs.locator(k),'source_predicate_status':'unknown','successor_pc':pc+1 if direction=='true'else ins['a']}
        if did not in cache:
            z={}
            for rel,kind,node in semantic_nodes(at(source,om[did]['path'])):
                if kind!='stmt' or node.get('op')!='activate' or 'cond'not in node:continue
                full='$/defs/'+did+'/'+ '/'.join(map(str,rel))
                z.setdefault(full,[]).append((list(rel),node))
            cache[did]=z
        candidates=cache[did].get(path,[])
        if len(candidates)==1:
            rel,node=candidates[0];cond=node['cond']
            a.update(source_predicate_status='exact_checked_source_locator',
                source_node_sha256=sha(node),source_predicate_sha256=sha(cond),
                source_path=om[did]['path']+rel+['cond'],
                source_predicate=cond if len(canon(cond))<=2048 else None,
                predicate_omitted=len(canon(cond))>2048)
        return a
    partitions={}
    for k,names in edge_cases.items():partitions.setdefault(tuple(sorted(names)),[]).append(k)
    # Discriminating support patterns before common propagation. The
    # complement is only those complete actual runs tested, not new inputs.
    ordered=sorted(partitions.items(),key=lambda z:(len(z[0])==len(tested),len(z[0]),z[0]))
    for names,keys in ordered[:32]:
        report['patterns'].append({'present_cases':list(names),'present_operations':sorted({ops[n]for n in names}),
          'absent_in_other_complete_cases':sorted(set(tested)-set(names)),
          'case_journals':[{'case':n,'journal_sha256':byid[n]['journal_sha256'],'target_status':byid[n].get('target',{}).get('status','unknown')}for n in names],
          'distinct_new_edge_count':len(keys),'edges':[anchor(k)for k in sorted(keys)[:16]],
          'edge_rows_omitted':max(0,len(keys)-16),
          'scope':'observed aggregate contrast; branches shared across cases are not asserted to be the cause'})
    report.update(status='actual_bounded_contrast'if tested else 'unknown_no_complete_candidate',
        seed_journal_sha256=seed['journal_sha256'],complete_candidate_cases=tested,
        omitted_patterns=max(0,len(ordered)-32))
    return report
