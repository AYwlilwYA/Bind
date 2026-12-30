"""Bounded input-box analysis and adjacent contrasts for ordinary Bind explore.

Uses the existing verified schema1 collection/interval Analyzer; no concrete
interpreter, source evaluation, inferred business policy, or publication.
Each result fact is conditional on a normal return in that box. Exact values
on neighboring boxes suggest concrete boundary witnesses, not totality.
"""
from __future__ import annotations
import copy,hashlib,itertools,math
from collections import deque
from pathlib import Path
from experiments.object_view import need,canon,sha
from guided_search import route,type_map,actual_edges,locator
from predict_collections import aggregate,exact_normal,unknown_call_contexts

MAX_AXES=3
MAX_REGIONS=127
MAX_WORK=360000
MAX_POINTS=1_000_000_000
LO=-(1<<63);HI=(1<<63)-1

def rawsha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def path(p,prefix):
    return type(p)is list and 2<=len(p)<=16 and p[0]==prefix and all(type(k)is str or type(k)is int and k>=0 for k in p)

def point_case(base,axes,coords,sim):
    c=copy.deepcopy(base)
    for a,x in zip(axes,coords):
        need(type(x)is int and a['min']<=x<=a['max'],'E_INPUT','point outside explicit i64 interval')
        p=a['path'];route(c,p[:-1])[p[-1]]=x
    sim.checked_scenario(c)
    return c

def accept(doc,sim):
    need(type(doc)is dict and {'schema','entry','base','axes','observe'}<=set(doc)<={'schema','entry','base','axes','observe','heldout','max_regions'} and
         doc['schema']=='bind.interval-search-v1' and type(doc['entry'])is str and doc['entry'] and
         type(doc['base'])is dict and set(doc['base'])<={'args','budget','max_frames','trace_limit'} and type(doc['base'].get('args'))is dict,
         'E_INPUT','interval search requires pure ordinary seed, explicit existing i64 paths/ranges and result observations')
    need(len(canon(doc))<=512*1024,'E_RESOURCE','bounded interval request')
    base=sim.expand({'schema':'bind.simulation-cases-v1','entry':doc['entry'],'cases':[{'id':'seed',**doc['base']}]})[0][1]
    axes=doc['axes'];need(type(axes)is list and 1<=len(axes)<=MAX_AXES,'E_INPUT','one to three explicitly authorized axes')
    seen=[];n=1
    for a in axes:
        need(type(a)is dict and set(a)=={'path','min','max'}and path(a['path'],'args')and all(type(a[k])is int for k in ('min','max')),
             'E_INPUT','axis requires existing args path and inclusive integer min/max')
        p=a['path'];x=route(base,p)
        need(type(x)is int and LO<=a['min']<=x<=a['max']<=HI,'E_INPUT','explicit i64 range must contain existing seed scalar')
        need(not any(p[:len(q)]==q or q[:len(p)]==p for q in seen),'E_INPUT','duplicate/overlapping axes')
        seen.append(p);n*=a['max']-a['min']+1;need(n<=MAX_POINTS,'E_RESOURCE','authorized interval cardinality exceeds bound')
    # Axes retain explicit declared order; coordinates are never keyed by a
    # textual label or guessed from an endpoint name.
    obs=doc['observe'];need(type(obs)is list and 1<=len(obs)<=4 and all(path(p,'result')for p in obs) and len({canon(p)for p in obs})==len(obs),
        'E_INPUT','one to four explicit distinct result leaf selectors')
    lim=doc.get('max_regions',63);need(type(lim)is int and 1<=lim<=MAX_REGIONS,'E_RESOURCE','partition work bound 1..127')
    seedcoords=[route(base,a['path'])for a in axes]
    controls=doc.get('heldout',[]);need(type(controls)is list and len(controls)<=8,'E_RESOURCE','at most eight fixed independent controls')
    cases=[('seed',base)];ids={sha(base['args'])}
    declared=[{'case':'seed','coords':seedcoords,'args_sha256':sha(base['args']),'origin':'seed'}]
    for i,coords in enumerate(controls):
        need(type(coords)is list and len(coords)==len(axes),'E_INPUT','heldout coordinates must match authorized axes')
        c=point_case(base,axes,coords,sim);h=sha(c['args']);need(h not in ids,'E_INPUT','duplicate seed/heldout input')
        ids.add(h);name='heldout/'+str(i);cases.append((name,c));declared.append({'case':name,'coords':coords,'args_sha256':h,'origin':'fixed_control_not_generated'})
    return doc['entry'],cases,{'kind':'bounded_relational_interval_search','axes':axes,'observe':obs,'max_regions':lim,'authorized_point_count':n,
        'fixed_cases':declared,'global_completeness':False,'scope':'explicit i64 boxes only; normal-return projection conditional; no effects/host grants'}

def widen(ab,base,box,axes):
    replacements={tuple(a['path'][1:]):ab.integer(lo=l,hi=h) for a,(l,h)in zip(axes,box)}
    def rec(x,p,depth=0):
        if p in replacements:return replacements[p]
        # Retain the existing domain's resource/unknown policy. A large
        # collection cannot preserve item-specific evidence by assumption.
        if depth>ab.DEPTH:return ab.ANY
        if not any(q[:len(p)]==p for q in replacements):return ab.const(x,depth)
        if type(x)is dict:
            if len(x)>ab.FIELDS:return ab.ANY
            return ab.product({k:rec(v,p+(k,),depth+1)for k,v in x.items()})
        if type(x)is list:
            if len(x)>ab.ITEMS:return ab.seq(len(x),len(x),None,ab.ANY,True)
            vs=[rec(v,p+(i,),depth+1)for i,v in enumerate(x)]
            return ab.seq(len(vs),len(vs),vs,ab.merged(vs))
        return ab.ANY
    return {k:rec(v,(k,))for k,v in base['args'].items()}

def projection(ab,v,p):
    for k in p[1:]:
        if v is None or v.unknown:return None
        if v.kind=='record' and type(k)is str:v=dict(v.data).get(k)
        elif v.kind=='list' and type(k)is int:
            lo,hi,xs,_=v.data
            if xs is None or lo!=hi or lo!=len(xs) or not 0<=k<lo:return None
            v=xs[k]
        else:return None
    return v

def points(box):return math.prod(h-l+1 for l,h in box)

def contains(box,coords):return all(l<=x<=h for (l,h),x in zip(box,coords))

def admit(ir,graph,abstract,entry):
    need(ir.get('schema')==1 and not ir.get('imports') and sha(ir)==graph['checked']['checked_ir_sha256'] and abstract and
         abstract['program']==graph['program']and abstract['checked_ir_sha256']==graph['checked']['checked_ir_sha256'],'E_FLOW_UNSUPPORTED','interval search requires exact schema1 checked IR and analysis')
    fids={f['id']:i for i,f in enumerate(ir['functions'])};need(entry in fids,'E_PIN','entry outside checked program')
    # Only the actual ordinary pure direct-call closure is admitted. No
    # unsupported dynamic call/closure/transaction or scheduler prediction.
    todo=[fids[entry]];seen=set()
    while todo:
        i=todo.pop()
        if i in seen:continue
        seen.add(i);f=ir['functions'][i]
        need(not f['effect_mask'] and not f['requires_atomic'] and not f.get('type_params')and all(r['op']not in ('invoke','closure','spawn','foreign_call','wait','emit','join','atomic_begin','atomic_end')for r in f['code']),
             'E_FLOW_UNSUPPORTED','interval search requires ordinary pure non-generic direct-call closure')
        todo.extend(r['a']for r in f['code']if r['op']=='call')
    return fids[entry],seen

def predict(ir,graph,abstract,entry,cases,domain,max_exec,max_budget,sim):
    import flow_analysis,collections_domain
    pins=flow_analysis.verify_pins()
    idx,closure=admit(ir,graph,abstract,entry)
    ab=collections_domain.load(flow_analysis.PINS['abstract_analysis_sha256'][0])
    tm=type_map(ir,abstract);f=ir['functions'][idx]
    base=cases[0][1];axes=domain['axes'];obs=domain['observe']
    need(set(base['args'])=={p['id']for p in f['ports']},'E_INPUT','seed stable port IDs differ')
    start=tuple((a['min'],a['max'])for a in axes);todo=deque([(start,0,None)])
    nodes=[];leaves=[];work=0;limit=domain['max_regions'];dispatched=0
    # Breadth-first disjoint refinement. A terminal singleton projection may
    # cover many inputs; a resource/unsupported remainder is kept explicitly.
    while todo:
        box,depth,parent=todo.popleft()
        row={'region_id':len(nodes),'parent_id':parent,'box':[list(x)for x in box],'point_count':points(box),'depth':depth,
             'status':'unknown','conditional_observations':[]}
        nodes.append(row)
        if dispatched>=limit or work+ab.WORK>MAX_WORK:
            row['reason']='partition/work bound before analysis';leaves.append(row);continue
        aa=widen(ab,base,box,axes);A=ab.Analyzer(ir,tm);res=A.analyze(idx,tuple(aa[p['id']]for p in f['ports']))
        work+=A.total;dispatched+=1
        unknown=unknown_call_contexts(A,ir)
        row.update(abstract_work=A.total,abstract_contexts=len(A.cache),unknown_call_definitions=sorted(ir['functions'][i]['id']for i in unknown),
                   root_frame_analysis_complete=res.facts.complete,possible_trap_sites=sum(len(x.facts.traps)for x in A.cache.values()))
        projected=[]
        for p in obs:
            v=projection(ab,res.value,p);ok,value=exact_normal(ab,v)
            ok=ok and type(value)in (str,int,bool,type(None))
            projected.append({'path':p,'status':'conditional_singleton'if ok else 'unknown_or_multiple','domain':None if v is None else ab.fmt(v),**({'value':value}if ok else {})})
        row['conditional_observations']=projected
        # Do not promote known values from an incomplete call closure to
        # a certified box; report the bounded unknown and keep refining.
        complete=res.facts.complete and not unknown and all(x.facts.complete for x in A.cache.values())
        if complete and all(x['status']=='conditional_singleton'for x in projected):
            row['status']='conditional_singleton';row['signature']=[x['value']for x in projected]
            row['conditional_facts']=aggregate(ab,A,ir);leaves.append(row);continue
        if points(box)==1:
            row['reason']='singleton input yet abstract projection/call context unknown';leaves.append(row);continue
        if dispatched+len(todo)+2>limit or work+ab.WORK>MAX_WORK:
            row['reason']='unresolved region at configured bound';leaves.append(row);continue
        axis=max(range(len(box)),key=lambda i:(box[i][1]-box[i][0],-i))
        l,h=box[axis];mid=(l+h)//2
        a=list(box);b=list(box);a[axis]=(l,mid);b[axis]=(mid+1,h)
        row.update(status='split',split_axis=axis,split_after=mid)
        todo.append((tuple(a),depth+1,row['region_id']));todo.append((tuple(b),depth+1,row['region_id']))
    need(sum(x['point_count']for x in leaves)==points(start),'E_ENGINE','partition lost authorized points')
    good=[r for r in leaves if r['status']=='conditional_singleton']
    fixed=copy.deepcopy(domain['fixed_cases']);seed=fixed[0]['coords']
    def region(coords):return next((r for r in leaves if contains(r['box'],coords)),None)
    for r in fixed:
        q=region(r['coords']);need(q is not None,'E_ENGINE','control outside partition')
        r.update(region_id=q['region_id'],prediction_status=q['status'],**({'conditional_signature':q['signature']}if 'signature'in q else {}))
    adjacent=[]
    for a,b in itertools.combinations(good,2):
        if canon(a['signature'])==canon(b['signature']):continue
        for axis in range(len(axes)):
            x,y=a,b
            if b['box'][axis][1]+1==a['box'][axis][0]:x,y=b,a
            if x['box'][axis][1]+1!=y['box'][axis][0]:continue
            left=[];right=[];valid=True
            for j,((l,h),(m,n))in enumerate(zip(x['box'],y['box'])):
                if j==axis:left.append(h);right.append(m);continue
                lo=max(l,m);hi=min(h,n)
                if lo>hi:valid=False;break
                z=min(max(seed[j],lo),hi);left.append(z);right.append(z)
            if valid:adjacent.append({'axis':axis,'left':left,'right':right,'left_region':x['region_id'],'right_region':y['region_id'],
                'left_signature':x['signature'],'right_signature':y['signature']})
    # Deterministic pair-based proposals. The candidate choice is independent
    # of actual traces and independent target *expected* values.
    known={tuple(r['coords']):r['case']for r in fixed};selected=[];pairs=[];used_axes=set()
    free=max(0,min(max_exec,max_budget//base['budget'])-len(cases))
    need(free<=32,'E_RESOURCE','bounded execution selection')
    while adjacent:
        # Prefer new axes, then fully affordable boundary pairs; favor pairs
        # adding at least one new point, retaining exact fixed controls.
        def rank(z):
            count=sum(tuple(z[k]) not in known for k in ('left','right'))
            return (z['axis'] in used_axes, -count, sum(abs(c-d)for p in ('left','right')for c,d in zip(z[p],seed)),canon(z))
        feasible=[z for z in adjacent if 0<sum(tuple(z[k]) not in known for k in ('left','right'))<=free]
        if not feasible:break
        z=min(feasible,key=rank);adjacent.remove(z);used_axes.add(z['axis'])
        for side in ('left','right'):
            coords=tuple(z[side])
            if coords not in known:
                c=point_case(base,axes,coords,sim);name='interval/'+str(len(selected));known[coords]=name;free-=1;selected.append((name,c))
                q=region(coords);fixed.append({'case':name,'coords':list(coords),'args_sha256':sha(c['args']),'origin':'automatic_adjacent_box_boundary',
                    'region_id':q['region_id'],'prediction_status':q['status'],'conditional_signature':q['signature']})
            z[side+'_case']=known[coords]
        pairs.append(z)
    # No arbitrary probing of an unresolved region. Fixed controls there
    # may still execute, but no prediction is silently attached.
    report={'schema':'bind.relational-interval-prediction-v1','program':graph['program'],'checked_ir_sha256':graph['checked']['checked_ir_sha256'],
        'entry':entry,'base_args_sha256':sha(base['args']),'domain_sha256':sha(domain),'axes':axes,'observe':obs,
        'engine':{'planner_sha256':rawsha(__file__),'base_analyzer_sha256':collections_domain.BASE_SHA,'collection_extension_sha256':rawsha(collections_domain.__file__),'projection_sha256':rawsha(Path(__file__).parent/'predict_collections.py'),'type_projection_sha256':sha(abstract['assumptions']['canonical_type_projection'])},
        'scope':'pre-execution, only conditional normal-return facts in explicit integer boxes; branch facts conditional on reaching sites; no totality/goal/termination claim',
        'global_completeness':False,'authorized_point_count':points(start),'conditional_singleton_points':sum(r['point_count']for r in good),
        'unknown_points':sum(r['point_count']for r in leaves if r['status']!='conditional_singleton'), 'work':work,'analyzed_regions':dispatched,
        'regions':nodes,'leaf_regions':[r['region_id']for r in leaves],'cases':fixed,'boundary_pairs':pairs,
        'unselected_boundary_pairs':len(adjacent),'collection_transfers':ab.collection_transfer_metrics}
    flow_analysis.verify_pins()
    return selected,report

def compare(prediction,graph,files,summaries):
    need(prediction['program']==graph['program']and prediction['checked_ir_sha256']==graph['checked']['checked_ir_sha256'],'E_PIN','different actual Program')
    bycase={r['case']:r for r in summaries};nodes={r['region_id']:r for r in prediction['regions']};observations=[]
    def eligible(r):
        return r and r.get('status')=='actual_traced' and r.get('coverage_complete') is True and r.get('outcome') in ('returned','observed_error_or_terminal_outcome')
    for q in prediction['cases']:
        r=bycase.get(q['case']);out={**q,'actual_status':'unknown','observed_signature':None,'prediction_comparison':'unknown','branch_comparison':'unknown','observed_condition_conflicts':[]}
        if eligible(r):
            j=files[r['file']];need(j['args_sha256']==q['args_sha256'] and j['journal_sha256']==r['journal_sha256'],'E_PIN','actual case identity differs')
            a=j['result']['actual'];out.update(journal_sha256=j['journal_sha256'],actual_status=a['status'],target=r.get('target',{'status':'not_requested'}))
            if a.get('status')=='returned':
                try:values=[route({'result':a['value']},p)for p in prediction['observe']]
                except Exception:values=None
                out['observed_signature']=values
                if values is not None and 'conditional_signature'in q:out['prediction_comparison']='actual_match'if canon(values)==canon(q['conditional_signature'])else 'actual_conflict'
            facts=nodes[q['region_id']].get('conditional_facts',[]);edges=actual_edges(a);compared=0
            for f in facts:
                if f['status']not in ('conditional_singleton','conditional_possible'):continue
                key=(f['definition'],f['pc'],f['path'])
                seen={d for d in ('true','false')if edges.get((*key,d),0)}
                if not seen:continue
                allowed={'true'if x else 'false'for x in f['truth']};compared+=1
                if not seen<=allowed:out['observed_condition_conflicts'].append({'locator':list(key),'predicted':sorted(allowed),'observed':sorted(seen)})
            if compared:out['branch_comparison']='conditional_contradiction'if out['observed_condition_conflicts']else 'observed_conditional_agreement'
            out['compared_observed_sites']=compared
        observations.append(out)
    table={q['case']:q for q in observations};pairs=[]
    for p in prediction['boundary_pairs']:
        a,b=table[p['left_case']],table[p['right_case']];row={**p,'status':'unknown','actual_branch_count_changes':[]}
        if a['actual_status']==b['actual_status']=='returned'and a['observed_signature'] is not None and b['observed_signature']is not None:
            row['status']='actual_projection_change'if canon(a['observed_signature'])!=canon(b['observed_signature'])else 'actual_no_projected_change'
            ja=files[bycase[a['case']]['file']]['result']['actual'];jb=files[bycase[b['case']]['file']]['result']['actual'];ea=actual_edges(ja);eb=actual_edges(jb)
            row['actual_branch_count_changes']=[{**locator(k),'left_count':ea.get(k,0),'right_count':eb.get(k,0)}for k in sorted(set(ea)|set(eb))if ea.get(k,0)!=eb.get(k,0)][:64]
            row['journal_sha256s']=[a['journal_sha256'],b['journal_sha256']]
        pairs.append(row)
    return {'schema':'bind.relational-interval-observation-v1','program':graph['program'],'checked_ir_sha256':graph['checked']['checked_ir_sha256'],
        'prediction_sha256':sha(prediction),'observations':observations,'boundary_pairs':pairs,'global_completeness':False,
        'scope':'actual selected adjacent points; differences locate checked control decisions, not proof of a unique line repair or observed unexecuted inputs',
        'repair':{'status':'E_PENDING','reason':'finite adjacent contrasts and independently specified value conflict can localize risk; no uniquely certified source edit or authority to publish'}}

def predict_target_risk(prediction,base,target,target_pin):
    """Compare *only* exact approved finite observations of selected return
    paths. Selection never depends on the expected outcomes. No universal
    business assertion, no source edit, and no actual witness."""
    out={'schema':'bind.interval-independent-risk-v1','program':prediction['program'],'checked_ir_sha256':prediction['checked_ir_sha256'],
        'prediction_sha256':sha(prediction),'target_pin':target_pin,'target_sha256':None if target is None else sha(target),
        'scope':'pre-execution normal-return projection vs separately supplied exact finite case expectations; other channels, liveness and causality not evaluated',
        'status':'not_requested','case_projections':[],'global_completeness':False}
    if target is None:return out
    if target.get('root_def_id')!=prediction['entry']:
        out['status']='unknown_target_root';return out
    chs=[]
    for path in prediction['observe']:
        xs=[c for c in target['channels']if c.get('path')==path and c.get('cardinality')=='one' and c.get('role_paths')==[]]
        chs.append(xs[0]['id']if len(xs)==1 else None)
    goal={}
    for c in target['cases']:goal.setdefault(c['input_sha256'],[]).append(c)
    axes=prediction['axes'];nonexecuted_limit=256
    # Only hash finite concrete inputs when the exact declared scope permits
    # bounded work. For large scopes inspect selected points without claiming
    # applicability to other inputs. No arbitrary enumeration beyond this cap.
    if prediction['authorized_point_count']<=nonexecuted_limit and len(canon(base['args']))*prediction['authorized_point_count']<=16*1024*1024:
        coords=itertools.product(*(range(a['min'],a['max']+1)for a in axes));mode='all_explicit_points_hash_only'
    else:
        coords=(tuple(r['coords'])for r in prediction['cases']);mode='selected_points_only_due_bound'
    leaves=[prediction['regions'][i]for i in prediction['leaf_regions']]
    counters={'predicted_projection_match':0,'predicted_projection_conflict':0,'unknown':0}
    for coord in coords:
        args=copy.deepcopy(base['args'])
        for a,v in zip(axes,coord):
            p=a['path'][1:];route(args,p[:-1])[p[-1]]=v
        h=sha(args);region=next(r for r in leaves if contains(r['box'],coord));matches=goal.get(h,[])
        row={'coords':list(coord),'args_sha256':h,'region_id':region['region_id'],'status':'unknown'}
        if len(matches)==1 and region['status']=='conditional_singleton'and all(chs):
            c=matches[0];expected=[];ok=True
            for ch in chs:
                xs=c['observations'].get(ch,[])
                if len(xs)!=1 or sha(xs[0]['value'])!=xs[0]['value_sha256']:ok=False;break
                expected.append(xs[0]['value'])
            if ok:
                row.update(target_case_id=c['id'],expected_projection=expected,conditional_projection=region['signature'],
                           status='predicted_projection_match' if canon(expected)==canon(region['signature'])else 'predicted_projection_conflict')
        counters[row['status']]+=1;out['case_projections'].append(row)
    out.update(status='conditional_risk_identified'if counters['predicted_projection_conflict']else 'conditional_selected_matches_only'if counters['predicted_projection_match']else 'unknown',
               comparison_scope=mode,counts=counters,unmapped_or_uninspected_points=prediction['authorized_point_count']-len(out['case_projections']))
    return out
