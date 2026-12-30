"""Finite structured map/list domains and ordered actual typed match patterns.
Uses frozen V44 static checked IR predictor and V39 actual verifier; optional
existing independent GoalStore case witness and V42 actual diagram.
No guessed business input or source modification.
"""
from pathlib import Path
import itertools,copy,json,subprocess,os
from experiments.object_view import Error,need,canon,sha
import typed_case_witness as model
import typed_match_evidence as ev
import typed_match_observer as observer
MODEL='56add74964003554977a33a7961b039a8aa8366c7ba2aa25656f25fcf0ae4d88'
EVIDENCE='efe46f33bb1e429c1f21d1aff7bcbf5ab34215695b874b8d3b9cabd3765ad286'
OBSERVER='b9b09a4bdc2a0a1213ebadd7417b2d57440a8c482fd8d0c2e55d4af52c4d9be6'
def raw(p):return model.raw(p)
def read(p):return model.read(p)
def save(p,x):model.save(p,x)
def distinct(v):return type(v)is list and bool(v)and len({sha(x)for x in v})==len(v)
def structured_axis(a,cap):
    if 'map'in a:
        need(set(a)=={'path','map'} and type(a['map'])is dict and set(a['map'])=={'fixed','entries'},'E_INPUT','exact finite map axis')
        m=a['map'];fixed=m['fixed'];entries=m['entries'];need(type(fixed)is dict and all(type(k)is str for k in fixed)and type(entries)is list and 1<=len(entries)<=8,'E_INPUT','bounded explicit map entry choices')
        seen=set(fixed);rows=[];count=1
        for e in entries:
            need(set(e)=={'key','values','optional'}and type(e['key'])is str and e['key']not in seen and distinct(e['values'])and type(e['optional'])is bool,'E_INPUT','distinct finite map keys and explicit optional presence')
            seen.add(e['key']);choices=[(True,x)for x in e['values']]
            if e['optional']:choices.insert(0,(False,None))
            count*=len(choices);rows.append((e['key'],choices))
            if count>cap:return None,'structured map variant cap'
        values=[]
        for vs in itertools.product(*(v for k,v in rows)):
            x=copy.deepcopy(fixed)
            for (k,_),(present,v)in zip(rows,vs):
                if present:x[k]=copy.deepcopy(v)
            values.append(x)
        return {'path':a['path'],'values':values},None
    if 'sequence'in a:
        need(set(a)=={'path','sequence'}and type(a['sequence'])is dict,'E_INPUT','exact finite sequence axis')
        s=a['sequence'];need(set(s)in ({'min_length','max_length','items'},{'min_length','max_length','positions'})and type(s['min_length'])is type(s['max_length'])is int and 0<=s['min_length']<=s['max_length']<=8,'E_INPUT','bounded explicit finite sequence lengths')
        if 'items'in s:
            need(distinct(s['items']),'E_INPUT','distinct finite element values');positions=[s['items']]*s['max_length']
        else:
            positions=s['positions'];need(type(positions)is list and len(positions)==s['max_length']and all(distinct(v)for v in positions),'E_INPUT','explicit finite choices per sequence position')
        count=0
        for n in range(s['min_length'],s['max_length']+1):
            c=1
            for p in positions[:n]:c*=len(p)
            count+=c
            if count>cap:return None,'structured sequence variant cap'
        values=[]
        for n in range(s['min_length'],s['max_length']+1):
            for v in itertools.product(*positions[:n]):values.append(copy.deepcopy(list(v)))
        return {'path':a['path'],'values':values},None
    return a,None
def domain(req,cap):
    axes=req['axes'];need(type(axes)is list and 1<=len(axes)<=8,'E_INPUT','explicit finite typed axes required')
    concrete=[]
    for a in axes:
        b,why=structured_axis(a,cap)
        if why:return None,why,None
        concrete.append(b)
    try:return model.domain({'schema':'bind.typed-case-domain-v1','baseline':req['baseline'],'axes':concrete},cap)
    except model.Unknown as err:raise Error('E_INPUT',str(err))
def command(out,tag,args):
    q=subprocess.run([str(x)for x in args],capture_output=True,timeout=90,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    (out/(tag+'.stdout')).write_bytes(q.stdout);(out/(tag+'.stderr')).write_bytes(q.stderr)
    try:return json.loads(q.stdout),q.returncode
    except (ValueError,TypeError):return None,q.returncode or 1
def sequence(p,target):
    return [m['case']for m in p.get('matches',[])if m['definition']==target['def_id']and m['path']==target['source_path']]
def run(cli,source,request,out,cap=64,budget=30000,trace_limit=2048,diagram=True):
    root=Path(cli).resolve().parents[1];core=root/'bind-v39-typed-match-flow/bind-core-typed-match-flow'
    need(raw(core)==ev.CORE and raw(model.__file__)==MODEL and raw(ev.__file__)==EVIDENCE and raw(observer.__file__)==OBSERVER,'E_ENGINE','exact frozen V44/V39 predictor/observer required')
    need(1<=cap<=128 and 1<=budget<=50000 and 1<=trace_limit<=16384,'E_RESOURCE','bounded structured domain/model/trace resources')
    need(not out.exists(),'E_INPUT','new workbench directory required')
    sr=raw(source);rr=raw(request);doc=read(source);req=read(request)
    need(set(req)=={'schema','baseline','axes','target','goal'}and req['schema']=='bind.typed-pattern-workbench-v1','E_INPUT','explicit finite typed pattern workbench request')
    target=req['target'];need(set(target)=={'def_id','source_path','case_sequence'}and type(target['def_id'])is str and type(target['source_path'])is str and type(target['case_sequence'])is list and 1<=len(target['case_sequence'])<=16 and all(type(x)is str for x in target['case_sequence']),'E_INPUT','exact checked match locator and ordered case sequence')
    inputs,why,count=domain(req,cap);out.mkdir(parents=True)
    approved=None;goal_store=None;goal_raw=None;goal=req['goal'];approved_cases={}
    if goal is not None:
        need(type(goal)is dict and set(goal)=={'store','revision','approved_sha256'}and type(goal['revision'])is int and goal['revision']>0,'E_INPUT','exact independent goal pin required')
        goal_store=Path(goal['store']);goal_raw=raw(goal_store)
        v,rc=command(out,'approved-view',[cli,'goal','view','--store',goal_store,'--approved','--revision',goal['revision']])
        need(rc==0 and v and v.get('ok')and v['value']['pin']['approved_sha256']==goal['approved_sha256']==sha(v['value']['object']),'E_PIN','independent approved target differs')
        approved=v['value']
        from typed_goal_profile import validate_common
        validate_common(approved['object']);need(approved['object']['root_def_id']==doc['entry'],'E_SCOPE','goal root differs')
        for c in approved['object']['cases']:approved_cases.setdefault(c['input_sha256'],[]).append(c['id'])
    t,rc=command(out,'translate',[core,'translate',source,'--expect-source-sha',sha(doc)])
    need(rc==0 and t and t.get('ok')and t['independent_transport_verified'],'E_TARGET_UNSUPPORTED','actual checked typed IR admission failed')
    ir=t['ir'];h=sha(ir);need(t['checked_ir_sha256']==h,'E_PIN','checked IR pin differs');ip=out/'checked-ir.json';save(ip,ir)
    c,rc=command(out,'check-ir',[core,'check-ir',ip,'--expect-ir-sha',h,'--revision',1]);need(rc==0 and c and c['checked_ir_sha256']==c['checked_ir_raw_sha256']==h,'E_PIN','independent checked IR differs')
    loc=[i for f in ir['functions']if f['id']==target['def_id']for i in f['code']if i['op']=='match'and i['path']==target['source_path']]
    need(len(loc)==1 and all(x in {a['case']for a in loc[0]['arms']}for x in target['case_sequence']),'E_SCOPE','exact unique checked match case locator required')
    def actual(tag,args):
        p=out/tag
        try:
            observer.run(core,source,args,p,trace_limit);need(read(p/'checked-ir.json')==ir,'E_PIN','actual checked wire differs')
            a=model.actual_path(read(p/'source-journal.json'),ir);b=model.actual_path(read(p/'checked-ir-journal.json'),ir);need(a==b,'E_EVIDENCE','actual source/IR case path differs');return a
        except (ValueError,OSError,KeyError,TypeError)as e:return {'status':'UNKNOWN','reason':str(e)}
    baseline=actual('baseline-actual',req['baseline']);basehash=sha(req['baseline']);rows=[];left=budget
    for args in inputs or []:
        step=min(4096,left)
        if step<=0:p={'status':'UNKNOWN','reason':'static aggregate budget exhausted'}
        else:
            try:p=model.predict(ir,args,step);left-=p['steps']
            except (model.Unknown,KeyError,IndexError,TypeError)as e:p={'status':'UNKNOWN','reason':str(e)};left-=step
        rows.append({'args':args,'args_sha256':sha(args),'prediction':p})
    b=next((r['prediction']for r in rows if r['args_sha256']==basehash),None);calibrated=b is not None and model.verify_prediction(b,baseline)
    complete=inputs is not None and all(r['prediction']['status']=='predicted_normal'for r in rows)
    matching=[r for r in rows if r['prediction']['status']=='predicted_normal'and sequence(r['prediction'],target)==target['case_sequence']]if calibrated else []
    approved_matching=[r for r in matching if len(approved_cases.get(r['args_sha256'],[]))==1]
    selected=next(iter(approved_matching or matching),None)
    plan={'schema':'bind.typed-pattern-plan-v1','source_raw_sha256':sr,'request_raw_sha256':rr,'checked_ir_sha256':h,'target':target,'domain_count':count,'domain_reason':why,'static_model_complete':complete,'baseline_actual':baseline,'baseline_prediction_matches_actual':calibrated,'all_predicted_inputs':rows,'pattern_candidate_count':len(matching),'approved_unique_input_count':len(approved_matching),'selected_input':selected,'selected_approved_case_id':approved_cases[selected['args_sha256']][0]if selected and selected in approved_matching else None,'approved_target_sha256':goal['approved_sha256']if goal else None,'scope':'explicit finite structured domains and ordered same-site match cases. Approved concrete input hash selects a witness; no inferred goal or new approval'}
    pp=out/'prediction.json';save(pp,plan);ph=raw(pp)
    result={'ok':True,'schema':'bind.typed-pattern-workbench-v1','pattern_status':'UNKNOWN','approved_goal_status':'not_requested'if goal is None else'UNKNOWN','prediction_raw_sha256':ph,'domain_count':count,'static_model_complete':complete,'pattern_candidate_count':len(matching),'approved_unique_input_count':len(approved_matching),'selected_input':selected['args']if selected else None,'actual_baseline_attempts':1,'actual_candidate_attempts':0,'actual_goal_recheck_attempts':0,'fresh_diagram_recheck_attempts':0,'reason':None}
    if selected:
        result['actual_candidate_attempts']=1;a=actual('candidate-actual',selected['args']);result['actual']=a
        if model.verify_prediction(selected['prediction'],a)and sequence(a,target)==target['case_sequence']:
            result['pattern_status']='VERIFIED_ORDERED_CASE_PATTERN';result['actual_case_sequence']=sequence(a,target)
            if approved and selected in approved_matching:
                result['actual_goal_recheck_attempts']=1
                qpath=out/'approved-goal-actual';x,rc=command(out,'typed-goal-check',[cli,'goal','typed-match-check','--store',goal_store,'--approved','--revision',goal['revision'],'--approved-target-sha256',goal['approved_sha256'],'--source',source,'--args',canon(selected['args']).decode(),'--trace-limit',trace_limit,'--output',qpath])
                need(x and x.get('code')in (None,'E_FLOW_CONFLICT','E_FLOW_UNKNOWN')and qpath.is_dir(),'E_TARGET','actual independent approved goal comparison unavailable')
                # Same concrete prediction witness and actual goal check.
                for n in ('source-journal.json','checked-ir-journal.json','checked-ir.json'):
                    need(read(qpath/n)==read(out/'candidate-actual'/n),'E_EVIDENCE','actual goal witness does not match preselected actual execution')
                result['approved_goal_status']=x['value']['alignment']['status'];result['approved_goal_sha256']=goal['approved_sha256'];result['approved_goal_case_id']=plan['selected_approved_case_id'];result['approved_goal_alignment']=x['value']['alignment']
                if diagram:
                    result['fresh_diagram_recheck_attempts']=1
                    dp=out/'approved-goal-diagram';y,yr=command(out,'typed-goal-diagram',[cli,'typed-goal-diagram','--source',source,'--store',goal_store,'--revision',goal['revision'],'--approved-target-sha256',goal['approved_sha256'],'--evidence',qpath,'--output',dp])
                    need(yr==0 and y and y.get('ok')and y['status']==result['approved_goal_status'],'E_EVIDENCE','actual approved goal diagram unavailable or inconsistent')
                    result['diagram']={'comparison_svg_sha256':y['comparison_svg_sha256'],'target_svg_sha256':y['target_svg_sha256'],'cards_sha256':y['cards_sha256']}
            elif approved:result['reason']='pattern witness found but no unique approved concrete input; no business approval inferred'
        else:result['reason']='actual candidate path/typed payload does not match frozen prediction'
    else:result['reason']='no verified pattern candidate in explicit bounded static model; not a proof of absence'
    need(raw(pp)==ph and raw(source)==sr and raw(request)==rr and raw(core)==ev.CORE and (goal_store is None or raw(goal_store)==goal_raw),'E_PIN','source, request, core, prediction or independent goal changed')
    result['actual_observation_pair_attempts']=sum(result[k]for k in ('actual_baseline_attempts','actual_candidate_attempts','actual_goal_recheck_attempts','fresh_diagram_recheck_attempts'))
    save(out/'workbench.json',result);return result
def summary(v,output):
    """Small human/AI receipt; full verified paths/goal evidence remain in workbench.json."""
    r={k:x for k,x in v.items()if k not in ('actual','approved_goal_alignment')}
    if 'actual'in v:r.update(actual_value=v['actual'].get('value'),actual_steps=v['actual'].get('steps'))
    if 'approved_goal_alignment'in v:
        a=v['approved_goal_alignment'];r['approved_observation_counts']={s:sum(x['status']==s for x in a['observations'])for s in ('observed_match','conflict','unknown')};r['approved_relation_counts']={s:sum(x['status']==s for x in a['relations'])for s in ('observed_match','conflict','unknown')}
    r['workbench_evidence']=str(Path(output)/'workbench.json');return r
