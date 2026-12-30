"""Compare retained actual finite executions under one independent target.
No execution, new approvals, predictive claims, source writes or publication.
"""
from collections import defaultdict, Counter
from pathlib import Path
from experiments.object_view import need, canon, sha
from interaction_repair import read_collection, pinned_file
from finite_exploration import target_case
import flow_evidence, flow_trace, flow_view

MAX_CASES=64
MAX_BRANCH_DIFFS=128

def register(subs):
    p=subs.add_parser('goal-diff',help='compare actual goal observations across exact program versions')
    for side in ('before','after'):
        p.add_argument('--'+side,type=Path,required=True)
        p.add_argument('--'+side+'-sha256',required=True,help='raw retained collection manifest digest')
        p.add_argument('--'+side+'-ir',type=Path)
        p.add_argument('--'+side+'-ir-sha256')
    p.add_argument('--approved-target',type=Path,required=True)
    p.add_argument('--approved-target-sha256',required=True)

def read_side(a,side,read_json,target,tp,components):
    align,_,_,causal,sim,pins=components
    coll=read_collection(getattr(a,side),getattr(a,side+'_sha256'),read_json)
    s,g,t,load,table=(coll[k] for k in ('summary','graph','transport','load','table'))
    need(s['components']==pins,'E_ENGINE','flow components differ')
    structure=load('target-structure.json')
    need(structure['target_sha256']==sha(target) and structure['program']==s['program'] and structure['checked_ir_sha256']==s['checked_ir_sha256'],'E_PIN','retained collection has different independent target or program')
    need(s['entry']==target['root_def_id'] and 0<len(s['cases'])<=MAX_CASES,'E_SCOPE','entry/case bound differs')
    path=getattr(a,side+'_ir');h=getattr(a,side+'_ir_sha256')
    need(bool(path)==bool(h),'E_PIN','explicit file IR requires raw digest')
    if s['program']['store_id'] is None:
        need(path and sha(t)==s['program']['source_sha256'],'E_PIN','file collection requires original exact source and checked IR')
        ir=pinned_file(path,h,read_json)
        need(flow_view.derive(t,ir,s['program'],g['checked'],None,'full')==g,'E_PIN','actual file-source checked flow differs')
    else:
        need(not path,'E_SCOPE','workspace collection has its own exact checked IR')
        ir=t
        checked=load('checked-input-evidence.json')
        need(checked['program']==s['program'] and checked['checked']['checked_ir_sha256']==s['checked_ir_sha256'],'E_PIN','workspace checked input identity differs')
    need(sha(ir)==s['checked_ir_sha256'],'E_PIN','checked IR digest differs')
    result={}
    for row in s['cases']:
        key=row['args_sha256']
        need(key not in result,'E_SCOPE','duplicate actual inputs cannot be paired uniquely')
        if not row.get('file'):
            need(row['status'].startswith('not_executed'),'E_PIN','missing journal for purported actual case')
            result[key]={'state':'unknown','reason':row['status'],'row':row};continue
        j=load(row['file']);actual=j['result']['actual'];lock=j['lock']
        need(j['entry']==s['entry'] and j['case']==row['case'] and j['journal_sha256']==row['journal_sha256'] and j['args_sha256']==key
             and lock['core_sha256']==s['engine_sha256'] and lock['raw_program_sha256']==table['run-input.json']['sha256']
             and actual.get('checked_ir_sha256')==s['checked_ir_sha256'],'E_PIN','actual journal identity differs')
        if s['program']['store_id'] is not None:
            need(lock['kind']=='checked-ir' and lock['authority']['evidence_sha256']==sha(checked),'E_PIN','workspace authority evidence differs')
        sim.checked_scenario(j['input'])
        if not j['result'].get('trace_available'):
            result[key]={'state':'unknown','reason':'no retained actual trace','row':row};continue
        ev,_=flow_evidence.load_journal(j,table[row['file']]['sha256'],s['program'],g['checked'],causal)
        need(ev is not None and ev.run==j['journal_sha256'],'E_PIN','actual causal evidence differs')
        ov=flow_trace.overlay(g,ir,j)
        # Recompute independent observations, never trust a stored success flag.
        state,detail=target_case(target,s['entry'],j,align,g,causal)
        need(state==row['target'] and (not row.get('target_file') or load(row['target_file'])==detail),'E_PIN','retained target observation differs from same independent target')
        if j['input']['scheduler'] or not ov['coverage_complete'] or not ov['event_stream_complete'] or actual.get('status')!='returned' or not actual.get('ok'):
            result[key]={'state':'unknown','reason':'actual run not complete normal synchronous observation','row':row};continue
        # Scope deliberately restricted to ordinary independent finite value leaves;
        # richer frame and causal profiles need independent cross-version role mapping.
        need(detail is None or ('items' in detail and 'case_id' in detail),'E_SCOPE','only ordinary independent value leaf target supported')
        result[key]={'state':state['status'],'row':row,'journal':j,'detail':detail,'events':ev.events}
    need(flow_evidence.rawsha(coll['directory']/'manifest.json')==coll['manifest_sha256'] and flow_evidence.verify_components()==pins,'E_PIN','retained evidence changed')
    return {'program':s['program'],'engine_sha256':s['engine_sha256'],'manifest_sha256':coll['manifest_sha256'],'checked_ir_sha256':s['checked_ir_sha256'],'ir':ir,'cases':result}

def complete_input(x):
    if isinstance(x,dict):
        return x.get('complete',True) is not False and x.get('kind') not in ('omitted','unknown','opaque') and all(complete_input(v) for v in x.values())
    if isinstance(x,list):return all(complete_input(v) for v in x)
    return True

def index_branches(side,row):
    """Only actual complete unique activations with exact inputs and direct
    call chain. PC is checked per version, never used as cross-version identity.
    """
    fs={f['id']:f for f in side['ir']['functions']}
    funcs=side['ir']['functions'];keys={};acts={};chain={};freq=Counter();branches=defaultdict(list)
    for e in row['events']:
        if e['kind']!='activation':continue
        context=e['context'];acts[context]=e
        if not e.get('inputs_complete') or not complete_input(e['inputs']):continue
        if e.get('parent_context') is None:
            if e.get('origin')!='root':continue
            path=[]
        else:
            parent=e['parent_context'];cs=e.get('callsite')
            if parent not in keys or not cs or cs.get('kind')!='call':continue
            owner=acts[parent]['definition'];pc=cs.get('pc')
            if cs.get('definition')!=owner or owner not in fs or type(pc)is not int or not 0<=pc<len(fs[owner]['code']):continue
            inst=fs[owner]['code'][pc]
            if inst['op']!='call' or inst['path']!=cs['path'] or funcs[inst['a']]['id']!=e['definition']:continue
            path=chain[parent]+[{'caller':owner,'source_path':cs['path'],'parent_input_chain_sha256':keys[parent]}]
        k=sha({'definition':e['definition'],'inputs':e['inputs'],'chain':path})
        keys[context]=k;chain[context]=path;freq[k]+=1
    for b in row['events']:
        if b['kind']!='branch' or b['context'] not in keys:continue
        context=b['context'];k=keys[context];a=acts[context]
        if freq[k]!=1 or b['definition']!=a['definition']:continue
        # Exact parent key uniqueness throughout the chain prevents matching a
        # descendant of indistinguishable repeated activations by occurrence rank.
        if any(freq[x['parent_input_chain_sha256']]!=1 for x in chain[context]):continue
        branches[(k,b['definition'],b['path'])].append({'definition':b['definition'],'source_path':b['path'],'pc':b['pc'],
            'context':context,'seq':b['seq'],'condition':b['condition'],'call_chain':chain[context],'inputs_sha256':sha(a['inputs'])})
    return {k:v[0] for k,v in branches.items() if len(v)==1},sum(len(v) for v in branches.values() if len(v)!=1)

def pair(left,right,a,b):
    if a is None or b is None or 'journal' not in a or 'journal' not in b:
        return {'classification':'unknown','before':a['state'] if a else 'unobserved','after':b['state'] if b else 'unobserved',
                'reasons':[x.get('reason','no actual comparable case') if x else 'case not present' for x in (a,b)]}
    j,k=a['journal'],b['journal']
    if canon(j['input'])!=canon(k['input']):
        return {'classification':'unknown','before':a['state'],'after':b['state'],'reasons':['different full runtime scenario (including budget and evidence settings)']}
    if not a['detail'] or not b['detail'] or a['detail']['case_id']!=b['detail']['case_id']:
        return {'classification':'unknown','before':a['state'],'after':b['state'],'reasons':['no unique identical independent case binding']}
    states=(a['state'],b['state'])
    classification={('observed_match','conflict'):'regression',('conflict','observed_match'):'recovery',
                    ('observed_match','observed_match'):'retained_match',('conflict','conflict'):'retained_conflict'}.get(states,'unknown')
    aa={x['occurrence']:x for x in a['detail']['items'] if 'occurrence' in x};bb={x['occurrence']:x for x in b['detail']['items'] if 'occurrence' in x}
    changed=[]
    for ident in sorted(set(aa)|set(bb)):
        x=aa.get(ident);y=bb.get(ident)
        if x is None or y is None:
            changed.append({'occurrence':ident,'status':'unknown_missing_correspondence'});continue
        if 'expected' not in x or 'expected' not in y:
            changed.append({'occurrence':ident,'status':'unknown_nonrequired_observation'});continue
        need(canon(x['expected'])==canon(y['expected']) and x['channel']==y['channel'],'E_PIN','independent observed leaf identity differs')
        if x['status']!=y['status'] or ('actual'in x)!=('actual'in y) or canon(x.get('actual'))!=canon(y.get('actual')):
            changed.append({'occurrence':ident,'channel':x['channel'],'expected':x['expected'],'before':{'status':x['status'],'actual':x.get('actual'),'has_actual':'actual'in x},'after':{'status':y['status'],'actual':y.get('actual'),'has_actual':'actual'in y}})
    p,pa=index_branches(left,a);q,qa=index_branches(right,b)
    common=set(p)&set(q);dif=[]
    for x in sorted(common,key=lambda x:(p[x]['seq'],x)):
        if p[x]['condition']!=q[x]['condition']:
            dif.append({'matching_activation_chain_sha256':x[0],'before':p[x],'after':q[x]})
    return {'classification':classification,'before':states[0],'after':states[1],'goal_case_id':a['detail']['case_id'],
            'before_journal_sha256':j['journal_sha256'],'after_journal_sha256':k['journal_sha256'],
            'changed_observations':changed,'observed_branch_differences':dif[:MAX_BRANCH_DIFFS],
            'omitted_branch_differences':max(0,len(dif)-MAX_BRANCH_DIFFS),
            'branch_scope':{'unique_common_sites':len(common),'before_unpaired_unique_sites':len(set(p)-common),'after_unpaired_unique_sites':len(set(q)-common),
                'before_ambiguous_branch_events':pa,'after_ambiguous_branch_events':qa,
                'meaning':'actual unique direct activation input chain + stable DefID + matching revision-relative path; not stable operation identity across arbitrary refactors or proven causation'}}

def invoke(a,read_json):
    target,tp=flow_evidence.target_object(a,read_json)
    need(tp is not None,'E_PIN','existing independently approved goal view/pin required')
    comps=flow_evidence.components()
    left=read_side(a,'before',read_json,target,tp,comps);right=read_side(a,'after',read_json,target,tp,comps)
    rows=[]
    for key in sorted(set(left['cases'])|set(right['cases'])):
        rows.append({'input_sha256':key,**pair(left,right,left['cases'].get(key),right['cases'].get(key))})
    ident=lambda s:{k:v for k,v in s.items() if k not in ('cases','ir')}
    return {'ok':True,'schema':'bind-goal-regression-diff-v1','before':ident(left),'after':ident(right),'approved_goal_pin':tp,
            'target_sha256':sha(target),'cases':rows,'counts':dict(sorted(Counter(x['classification'] for x in rows).items())),
            'scope':'same independent finite goal, exact retained actual synchronous normal observations only; unknown never accepted; read-only no execution, no approval, no repair or proof of general behavior'},0
