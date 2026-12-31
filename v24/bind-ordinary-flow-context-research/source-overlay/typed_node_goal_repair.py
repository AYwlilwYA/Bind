"""Exact typed-node-edit-v1 Project finite goal repair; no authority override."""
from pathlib import Path
import json,hashlib,subprocess,re,os
from experiments.object_view import Error,need,canon,sha
FIXED='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
TRACE='bd55652bfda112fa6af027f064d047120369eb485de5575cdb690ae46e43cd34'
NODE='3236523acac5eb729739e24f84de1733ef043185e14b6b08adf470c49b223944'
KNOWN_STATIC={'E_TYPE','E_MATCH','E_REF'}
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_bytes(canon(x));return p
def read(p):return json.loads(p.read_bytes())
def valid_id(s):return type(s)is str and bool(re.fullmatch('[a-zA-Z0-9_.-]{1,64}',s))
def outcome(a):return (a.get('ok'),a.get('status'),a.get('value'),a.get('code'),a.get('steps'))
def command(out,tag,args):
    try:r=subprocess.run(list(map(str,args)),capture_output=True,timeout=90,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    except subprocess.TimeoutExpired:return None,-1
    need(len(r.stdout)+len(r.stderr)<=16*1024*1024,'E_RESOURCE','bounded repair actual response')
    if out is not None:(out/(tag+'.stdout')).write_bytes(r.stdout);(out/(tag+'.stderr')).write_bytes(r.stderr)
    try:return json.loads(r.stdout),r.returncode
    except (ValueError,TypeError):return None,r.returncode or 1
def register(subs):
    p=subs.add_parser('typed-node-goal-repair',help='explicit finite typed stable NodeID correction under actual independent GoalStore and original Project gate/CAS')
    op=p.add_subparsers(dest='typed_repair_action',required=True)
    for n in ('diagnose','commit'):
        q=op.add_parser(n);q.add_argument('--workspace',type=Path,required=True);q.add_argument('--pin',type=Path,required=True);q.add_argument('--request-file',type=Path,required=True);q.add_argument('--request-sha256',required=True);q.add_argument('--evidence-dir',type=Path,required=True)
        if n=='commit':q.add_argument('--repair-token',required=True);q.add_argument('--preview-token',required=True);q.add_argument('--candidate-sha256',required=True)
def goal_views(cli,goals,out=None):
    views={};pins={};buckets={}
    for g in goals:
        need(set(g)=={'id','store','revision','approved_sha256','args'}and valid_id(g['id'])and type(g['revision'])is int and g['revision']>0 and type(g['args'])is dict,'E_INPUT','exact explicit approved goal and input required')
        need(g['id']not in views,'E_INPUT','duplicate approved goal input ID')
        p=Path(g['store']);h=raw(p)
        a,rc=command(out,'goal-head-'+g['id'],[cli,'goal','view','--store',p,'--head'])
        b,br=command(out,'goal-approved-'+g['id'],[cli,'goal','view','--store',p,'--approved','--revision',g['revision']])
        need(rc==br==0 and a and b and a.get('ok')and b.get('ok'),'E_TARGET','actual independent GoalStore read failed')
        v=b['value'];need(v['pin']==a['value'],'E_STALE','exact current goal revision differs')
        need(v['pin']['approved_sha256']==g['approved_sha256']==sha(v['object'])and raw(p)==h,'E_STALE','exact current approved target changed')
        from typed_goal_profile import validate_common
        validate_common(v['object'])
        views[g['id']]=v;pins[g['id']]={'goal_pin':v['pin'],'raw_goal_store_sha256':h}
        key=(str(p.resolve()),g['revision'],g['approved_sha256']);bucket=buckets.setdefault(key,{'expected':[c['input_sha256']for c in v['object']['cases']],'provided':[]})
        bucket['provided'].append(sha(g['args']))
    for b in buckets.values():need(sorted(b['expected'])==sorted(b['provided'])and len(set(b['provided']))==len(b['provided']),'E_SCOPE','inputs must exactly cover every independently approved finite case')
    return views,pins
def components():
    H=Path(__file__).resolve().parent;wanted={'typed_node_profile.py':NODE,'typed_match_evidence.py':'efe46f33bb1e429c1f21d1aff7bcbf5ab34215695b874b8d3b9cabd3765ad286','typed_match_observer.py':'b9b09a4bdc2a0a1213ebadd7417b2d57440a8c482fd8d0c2e55d4af52c4d9be6','typed_goal_alignment.py':'1c39da80d18a2b97ac2d8f2a697e740cc45ad3cfd69d43045dc030874434ae50','typed_goal_profile.py':'66a6f386066e0cb313325bffaee5bbae642d5ef73735218bba3ab1e501b80853','goal_operations.py':'17bf7098b3504f611f754d6961a6db9c2f36f1469486f8929b80fefaf16c9225'}
    need(all(raw(H/k)==v for k,v in wanted.items()),'E_ENGINE','exact frozen typed authority/observer/alignment component differs')
    return {**wanted,'typed_node_goal_repair.py':raw(__file__),'fixed_core_sha256':FIXED,'trace_core_sha256':TRACE}
def admit(path,source,core,trace):
    sp=save(path/'source.json',source);sh=sha(source)
    t,rc=command(path,'fixed-translate',[core,'translate',sp,'--expect-source-sha',sh])
    if rc or not t or not t.get('ok'):return ('invalid_static'if t and t.get('code')in KNOWN_STATIC else'unknown'),None,None,None
    u,ur=command(path,'trace-translate',[trace,'translate',sp,'--expect-source-sha',sh])
    ir=t['ir'];h=sha(ir)
    if ur or not u or not u.get('ok')or not t.get('independent_transport_verified')or not u.get('independent_transport_verified')or t['checked_ir_sha256']!=h or u['checked_ir_sha256']!=h or ir!=u['ir']:return 'unknown',None,None,None
    ip=save(path/'checked-ir.json',ir)
    for name,co in [('fixed',core),('trace',trace)]:
        x,rc=command(path,name+'-check-ir',[co,'check-ir',ip,'--expect-ir-sha',h,'--revision',1])
        if rc or not x or not x.get('ok')or x['checked_ir_sha256']!=h or x['checked_ir_raw_sha256']!=h:return 'unknown',None,None,None
    return 'checked',sp,ip,h
def one_goal(path,cli,core,source,sp,ip,h,g,limit):
    opts=['--args',canon(g['args']).decode(),'--revision',1,'--budget',1000000];sh=sha(source)
    a,ar=command(path,g['id']+'-fixed-source',[core,'run',sp,'--expect-source-sha',sh,*opts]);b,br=command(path,g['id']+'-fixed-ir',[core,'run-ir',ip,'--expect-ir-sha',h,*opts])
    if ar or br or not a or not b or not a.get('ok')or not b.get('ok')or outcome(a)!=outcome(b)or a['checked_ir_sha256']!=h or b['checked_ir_sha256']!=h:return {'goal':g['id'],'status':'unknown','reason':'fixed actual source/IR not compatible'}
    out=path/('goal-'+g['id']);x,rc=command(path,g['id']+'-target-check',[cli,'goal','typed-match-check','--store',g['store'],'--approved','--revision',g['revision'],'--approved-target-sha256',g['approved_sha256'],'--source',sp,'--args',canon(g['args']).decode(),'--trace-limit',limit,'--output',out])
    if not x or x.get('code')not in (None,'E_FLOW_CONFLICT','E_FLOW_UNKNOWN')or not out.is_dir():return {'goal':g['id'],'status':'unknown','reason':'typed actual independent goal unavailable'}
    try:c=read(out/'actual-source.stdout');d=read(out/'actual-ir.stdout')
    except (OSError,ValueError):return {'goal':g['id'],'status':'unknown','reason':'typed source/IR actual logs unavailable'}
    v=x['value']
    if any(outcome(y)!=outcome(a)or y['checked_ir_sha256']!=h for y in (c,d))or not v['actual_source_ir_agreement']:return {'goal':g['id'],'status':'unknown','reason':'fixed and trace core exact actual results disagree'}
    return {'goal':g['id'],'status':v['alignment']['status'],'approved_sha256':g['approved_sha256'],'alignment':v['alignment'],'fixed_trace_source_ir_actual_agreement':True}
def path_text(f,p):return '$/defs/'+f+'/'+('/'.join(str(x).replace('~','~0').replace('/','~1')for x in p))
def anchor(source,reg,edit,baseline,dest):
    # Narrow proof: exact stable node is the actual get expression or its
    # literal key child, not a guessed nearest value or control branch.
    import typed_node_profile as ne
    row=ne.resolve(reg,edit['node_id']);f,p=ne.loc(row);node=ne.node(source,row);paths=[]
    if row['kind']!='expr':return None
    if node.get('op')=='prim'and node.get('name')=='get':paths.append(path_text(f,p))
    if node.get('op')=='const'and type(node.get('value'))is str and p[-2:]==('args',1):
        parent=ne.node(source,{'definition_id':f,'path':list(p[:-2])})
        if parent.get('op')=='prim'and parent.get('name')=='get':paths.append(path_text(f,p[:-2]))
    for g in baseline['typed_goal_cases']:
        if g['status']!='conflict':continue
        j=read(dest/'baseline'/('goal-'+g['goal'])/'source-journal.json');ir=read(dest/'baseline'/'checked-ir.json');events={e['seq']:e for e in j['actual']['trace']['events']};fn={a['id']:a for a in ir['functions']}
        for rel in g['alignment']['relations']:
            if rel['status']!='conflict'or 'expected_field'not in rel or 'actual_port_evidence'not in rel:continue
            pe=rel['actual_port_evidence'];e=events.get(pe['from'])
            if not e or e['kind']!='typed_flow_instruction'or e['definition']!=f or e['path']not in paths:continue
            ins=fn[f]['code'][e['pc']]
            if ins['op']=='prim'and ins['primitive']=='get'and ins['path']==e['path']:
                return {'node_id':edit['node_id'],'old_node_sha':edit['old_node_sha'],'definition_id':f,'checked_actual_get_path':e['path'],'actual_get_seq':e['seq'],'actual_get_pc':e['pc'],'goal_id':g['goal'],'actual_wrong_field':pe['evidence']['field_path'],'required_field':rel['expected_field'],'actual_conflicting_relation':rel}
    return None
def invoke(a,Workspace,exact_config,read_json,cli):
    cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')=='typed-node-edit-v1'and not cfg.get('source_profile'),'E_SCOPE','explicit admitted typed-node-edit-v1 workspace required')
    comp=components();need(raw(a.request_file)==a.request_sha256,'E_PIN','exact finite candidate request raw pin differs')
    req=read_json(a.request_file);need(set(req)=={'schema','candidates','goals','trace_limit'}and req['schema']=='bind.typed-node-goal-repair-v1'and type(req['trace_limit'])is int and 1<=req['trace_limit']<=16384,'E_INPUT','exact typed NodeID repair request required')
    cs=req['candidates'];goals=req['goals'];need(type(cs)is list and 1<=len(cs)<=6 and type(goals)is list and 1<=len(goals)<=4 and (len(cs)+1)*len(goals)<=28,'E_RESOURCE','bounded explicit single-node candidates and approved cases')
    ws=Workspace(cfg,write=a.typed_repair_action=='commit')
    try:
        import typed_node_profile as ne
        need(type(ws.impl.profile)is ne.TypedNodeProfile,'E_ENGINE','actual exact typed NodeID Project profile required')
        pin=read_json(a.pin);snap=ws.read(pin);source=snap['source'];reg=snap['relation_report']['identity_registry'];ne.verify(source,reg)
        core=ws.impl.engine.core;trace=Path(cli).resolve().parents[1]/'bind-v39-typed-match-flow/bind-core-typed-match-flow'
        need(ws.impl.engine.core_sha==FIXED==raw(core)and raw(trace)==TRACE,'E_ENGINE','exact fixed authority/trace core required; no alternate engine')
        ids=set();candidates=[]
        for c in cs:
            need(set(c)=={'id','request'}and valid_id(c['id'])and c['id']not in ids and c['id']!='baseline','E_INPUT','explicit unique candidate ID required');ids.add(c['id'])
            e=c['request'];need(set(e)=={'op','node_id','old_node_sha','value'}and e['op']=='replace_node','E_SCOPE','only exact explicit single NodeID replacement admitted')
            row=ne.resolve(reg,e['node_id']);need(row['kind']=='expr'and sha(ne.node(source,row))==e['old_node_sha'],'E_STALE','exact current typed expression node differs')
            b,r,change=ne.apply(source,e,reg);candidates.append((c,b,r,change))
        views,gpins=goal_views(cli,goals)
        need(all(v['object']['root_def_id']==source['entry']for v in views.values()),'E_SCOPE','approved goal must match exact program root')
        dest=a.evidence_dir;need(not dest.exists(),'E_OUTPUT','new typed repair evidence directory required');dest.mkdir(parents=True)
        save(dest/'request.json',req);save(dest/'program-pin.json',pin);save(dest/'base-registry.json',reg);save(dest/'approved-goals.json',views)
        policy=ws.impl.policy.hash
        def inspect(name,s,r=None,e=None):
            p=dest/name;p.mkdir();result={'id':name,'source_sha256':sha(s),'status':'unknown','typed_goal_cases':[]}
            admit_status,sp,ip,h=admit(p,s,core,trace);result['checked_ir_sha256']=h
            if admit_status!='checked':result['status']=admit_status;return result
            if e is not None:
                try:
                    pv=ws.preview(pin,e);need(pv['candidate_source_sha256']==sha(s)and sha(pv['identity_registry'])==sha(r)and pv['approved_spec_sha256']==policy,'E_GATE','real typed Project preview differs')
                    save(p/'actual-project-preview.json',pv)
                    if pv['preview_token']is None:result['reason']='actual Project preview requires independent reapproval';return result
                    prepared=ws.impl.engine.prepare(s,snap['revision']+1);gate=ws.impl.engine.verify(s,prepared)
                except Exception as exc:
                    if not hasattr(exc,'code'):raise
                    result.update(reason='actual original Project gate refused',gate_refusal={'code':exc.code,'message':str(exc),'evidence':getattr(exc,'evidence',None)},status='conflict'if exc.code=='E_VALIDATOR'else'unknown');return result
                need(gate['program_sha']==sha(s)and gate['spec_sha']==policy and gate['status']=='tested','E_GATE','original Policy actual gate identity differs')
                result.update(preview=pv,actual_gate=gate,identity_registry_sha256=sha(r));save(p/'actual-project-gate.json',gate)
            else:
                need(snap['gate']['program_sha']==sha(s)and snap['gate']['spec_sha']==policy and snap['gate']['status']=='tested','E_GATE','accepted base gate differs')
                result['accepted_old_gate']=snap['gate']
            result['typed_goal_cases']=[one_goal(p,cli,core,s,sp,ip,h,g,req['trace_limit'])for g in goals]
            st=[x['status']for x in result['typed_goal_cases']];result['status']='conflict'if 'conflict'in st else'all_match'if st and all(x=='observed_match'for x in st)else'unknown';return result
        baseline=inspect('baseline',source);rows=[inspect(c['id'],b,r,c['request'])for c,b,r,change in candidates]
        wins=[r for r in rows if r['status']=='all_match']
        result={'schema':'bind.typed-node-goal-repair-result-v1','status':'UNKNOWN','program':pin,'approved_workspace_policy_sha256':policy,'approved_goal_pins':gpins,'components':comp,'baseline':baseline,'candidates':rows,'proposal':None,'publication':'not_published'}
        need(components()==comp and raw(a.request_file)==a.request_sha256 and raw(core)==FIXED and raw(trace)==TRACE and goal_views(cli,goals)[1]==gpins,'E_STALE','goal/core/component changed during diagnosis');ws.read(pin)
        if baseline['status']=='conflict'and len(wins)==1 and all(r['status']in ('conflict','invalid_static','all_match')for r in rows):
            winner=wins[0];c,b,r,change=next(v for v in candidates if v[0]['id']==winner['id']);e=c['request'];proof=anchor(source,reg,e,baseline,dest)
            if proof:
                pv=winner['preview'];gate=winner['actual_gate'];tok=sha({'program':pin,'request':req,'goals':gpins,'policy':policy,'components':comp,'candidate':sha(b),'registry_sha256':sha(r),'preview_token':pv['preview_token']})
                result.update(status='unique_tested_candidate',proposal={'edit':e,'candidate_source_sha256':sha(b),'candidate_registry_sha256':sha(r),'repair_token':tok,'preview_token':pv['preview_token'],'runtime_anchor':proof,'actual_gate':gate})
                if a.typed_repair_action=='commit':
                    need((a.repair_token,a.preview_token,a.candidate_sha256)==(tok,pv['preview_token'],sha(b)),'E_STALE','explicit previously tested repair/preview/candidate tokens required')
                    need(goal_views(cli,goals)[1]==gpins,'E_STALE','independent approval changed before actual CAS')
                    new,g=ws.commit(pin,e,pv['preview_token'],False);actual=ws.read(new)
                    need(new['source_sha256']==sha(b)and g['spec_sha']==policy and g['status']=='tested'and sha(actual['relation_report']['identity_registry'])==sha(r),'E_GATE','actual Project committed source/registry/gate differs')
                    result.update(status='committed',publication='committed_by_original_Project_CAS',new_program=new,actual_committed_gate=g)
            else:result['reason']='unique candidate lacks exact actual wrong-field evidence anchored at current stable NodeID'
        else:result['reason']='original complete conflict not established, multiple/no winners, or incomplete candidate evidence'
        save(dest/'diagnosis.json',result)
        return ({'ok':True,'diagnosis':result},0)if result['status']in ('unique_tested_candidate','committed')else({'ok':False,'code':'E_PENDING','diagnosis':result},1)
    finally:ws.close()
