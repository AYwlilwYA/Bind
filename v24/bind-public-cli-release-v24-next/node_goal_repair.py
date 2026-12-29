"""Finite, evidence-directed stable NodeID repair using real approved GoalStore
and existing public Flow runtime leaf evidence. No guessed business rule,
goal write, hidden candidate, interpreter, or new program authority.
"""
from __future__ import annotations
import copy,hashlib,json,os,subprocess,sys
from pathlib import Path
from contextlib import contextmanager
from types import SimpleNamespace
from experiments.object_view import Error,need,canon,sha,at
import flow_evidence,goal_trace_alignment
OPS={'eq','ne','lt','le','gt','ge'}
MAX_BYTES=64*1024*1024
def exact(x,k):return isinstance(x,dict)and set(x)==set(k)
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def components(ne,flow_profile=None):
    here=Path(__file__).resolve().parent
    out={'node_repair_sha256':raw(__file__),'node_profile_sha256':raw(ne.__file__),'flow_adapter_sha256':raw(here/'flow_evidence.py'),'goal_leaf_components':goal_trace_alignment.component_pins(),**flow_evidence.verify_components()}
    if flow_profile:
        import call_flow_repair_profile as profile
        out['call_flow_profile']=profile.pins()
    return out
def invoke_json(argv):
    try:r=subprocess.run(list(map(str,argv)),capture_output=True,timeout=90,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    except subprocess.TimeoutExpired:return {'exit':-1,'actual':None,'stderr':'actual command timeout'}
    need(len(r.stdout)+len(r.stderr)<=8*1024*1024,'E_RESOURCE','bounded actual command response')
    try:x=json.loads(r.stdout)
    except ValueError:x=None
    return {'exit':r.returncode,'actual':x,'stderr':r.stderr.decode(errors='replace')}
def save(p,x):p.write_bytes(canon(x));return p
def goal_view(a,cli):
    head=invoke_json([sys.executable,cli,'goal','view','--store',a.goal_store,'--head'])
    v=invoke_json([sys.executable,cli,'goal','view','--store',a.goal_store,'--approved','--revision',a.goal_revision])
    need(head['exit']==v['exit']==0 and head['actual']['ok'] and v['actual']['ok'],'E_TARGET','actual independent GoalStore read failed')
    x=v['actual'];p=x['value']['pin'];t=x['value']['object']
    need(p==head['actual']['value'] and p['approved_revision']==a.goal_revision and p['approved_sha256']==a.approved_target_sha256==sha(t),'E_STALE','exact currently approved independent goal revision differs')
    need(goal_trace_alignment.has_profile(t)and not goal_trace_alignment.identity_profile(t),'E_SCOPE','runtime leaf finite synchronous goal required')
    goal_trace_alignment.validate_common(t)
    return x
def verify_inputs(req,target,source):
    need(exact(req,{'op','sites','cases','trace_limit'})and req['op']=='node_finite_leaf_repair_v1','E_EDIT','exact repair request required')
    need(target['root_def_id']==source['entry']and type(req['trace_limit'])is int and 1<=req['trace_limit']<=1024,'E_SCOPE','exact source root and bounded trace required')
    cases=req['cases'];need(isinstance(cases,list)and 1<=len(cases)<=6,'E_RESOURCE','one to six complete independently approved input cases')
    expected={r['id']:r['input_sha256']for r in target['cases']}
    need(all(exact(c,{'id','args'})and isinstance(c['args'],dict)for c in cases)and len(cases)==len(expected)and {c['id']:sha(c['args'])for c in cases}==expected,'E_SCOPE','finite cases must exactly equal independent approved input set')
    need(len(canon(source))<=256*1024,'E_RESOURCE','bounded ordinary source')
def possible_edits(source,reg,req,ne):
    sites=req['sites'];need(isinstance(sites,list)and 1<=len(sites)<=4,'E_SCOPE','explicit one to four stable repair sites')
    seen=set();out=[]
    for s in sites:
        need(exact(s,{'node_id','old_node_sha','alternatives'})and s['node_id']not in seen,'E_EDIT','unique exact stable repair site');seen.add(s['node_id'])
        row=ne.resolve(reg,s['node_id']);node=ne.node(source,row);need(row['kind']=='expr'and sha(node)==s['old_node_sha'],'E_STALE','exact node digest differs')
        if node.get('op')=='prim'and node.get('name')in OPS and len(node.get('args',[]))==2:
            field='name';kind='comparison';valid=lambda x:type(x)is str and x in OPS
        elif exact(node,{'op','id'})and node['op']=='ref':
            field='id';kind='local_reference';valid=lambda x:type(x)is str and 0<len(x.encode())<=128 and '\x00'not in x
        elif exact(node,{'op','value'})and node['op']=='const'and type(node['value'])is int:
            field='value';kind='signed_literal';valid=lambda x:type(x)is int and -(1<<63)<=x<(1<<63)
        else:raise Error('E_SCOPE','repair supports exact comparison or ref/i64 leaf only')
        values=s['alternatives'];need(isinstance(values,list)and 1<=len(values)<=4 and all(valid(x)for x in values)and len(set(values))==len(values)and node[field]not in values,'E_SCOPE','explicit finite same-kind alternatives required')
        for v in values:
            out.append({'node_id':s['node_id'],'old_node_sha':s['old_node_sha'],'definition_id':row['definition_id'],'source_path':row['path'],'field':field,'kind':kind,'old':node[field],'new':v})
    need(len(out)<=6 and (len(out)+1)*len(req['cases'])<=30,'E_RESOURCE','bounded single-edit search (30 actual runs maximum)')
    return out
def candidate(source,reg,edit,ne):
    ne.verify(source,reg);row=ne.resolve(reg,edit['node_id']);old=ne.node(source,row)
    need(row['definition_id']==edit['definition_id']and row['path']==edit['source_path']and sha(old)==edit['old_node_sha']and old[edit['field']]==edit['old'],'E_STALE','exact stable edit site changed')
    b=copy.deepcopy(source);new=ne.node(b,row);new[edit['field']]=edit['new']
    restored=copy.deepcopy(b);ne.node(restored,row)[edit['field']]=edit['old'];need(canon(restored)==canon(source),'E_DIFF','other source fields changed')
    r=copy.deepcopy(reg);ne.verify(b,r)
    # Same loc/kind and all other AST subtrees unchanged: compared primitive
    # root or reference/literal identity remains, no changed operands or new
    # IDs. Only the root and ancestor subtree digests can differ.
    for i,v in reg['live'].items():
        f,p=ne.loc(v);s,q=ne.loc(row)
        if f!=s or not ne.prefix(p,q):need(sha(ne.node(source,v))==sha(ne.node(b,v)),'E_DIFF','unrelated stable identity changed')
    return b,r,sha(new)
def branch_anchor(source,reg,edit,witnesses,ne):
    row=ne.resolve(reg,edit['node_id']);f,p=ne.loc(row)
    # Exact lexical condition ancestor, not a guessed nearest branch or
    # global event sequence. If the independent branch selector has drifted,
    # no actual verified witness matches, hence do not propose.
    escape=lambda x:str(x).replace('~','~0').replace('/','~1')
    for n in range(len(p),0,-1):
        if p[n-1]!='cond':continue
        parent=at(source['defs'][f],p[:n-1])
        if not isinstance(parent,dict)or parent.get('op')!='activate':continue
        path='$/defs/'+escape(f)+'/'+('/'.join(escape(x)for x in p[:n-1]))
        found=[w for w in witnesses if w.get('kind')=='branch'and w.get('definition')==f and w.get('path')==path and w.get('value_status')=='conflict']
        if found:return {'node_id':edit['node_id'],'branch_path':path,'actual_conflicting_occurrences':found}
    return None
def independent_admit(core,core_hash,s,path):
    # Explicit second loader verification, separately from source compiler
    # and public runtime Flow adapter. Exact wire is retained for review.
    path.mkdir();p=save(path/'source.json',s)
    need(raw(core)==core_hash,'E_ENGINE','workspace actual core changed')
    chk=invoke_json([core,'check',p,'--expect-source-sha',sha(s)]);save(path/'check-source.json',chk);c=chk['actual']
    if chk['exit'] or not isinstance(c,dict)or not c.get('ok'):
        return ('compile_rejected'if isinstance(c,dict)and c.get('code')in ('E_REF','E_TYPE')and c.get('source_sha256')==sha(s)else'unknown'),None
    if c.get('effect_mask')!=0 or c.get('requires_atomic')is not False or c.get('may_pause')is not False:return 'unknown',None
    tr=invoke_json([core,'translate',p,'--expect-source-sha',sha(s)])
    save(path/'translate.json',tr);q=tr['actual']
    if tr['exit'] or not isinstance(q,dict)or not q.get('ok'):
        return ('compile_rejected'if isinstance(q,dict)and q.get('code')in ('E_REF','E_TYPE')and q.get('source_sha256')==sha(s)else'unknown'),None
    if not q.get('checked_ir_serializable')or not q.get('independent_transport_verified')or not isinstance(q.get('ir'),dict):return 'unknown',None
    wire=q['ir'];h=sha(wire);need(q.get('source_sha256')==sha(s)and h==q['checked_ir_sha256']==c['checked_ir_sha256'],'E_PIN','exact candidate source/IR differs')
    ip=save(path/'checked-ir.json',wire)
    cr=invoke_json([core,'check-ir',ip,'--expect-ir-sha',h,'--revision','1'])
    save(path/'check-ir.json',cr);x=cr['actual']
    need(raw(core)==core_hash,'E_ENGINE','workspace actual core changed')
    if cr['exit'] or not isinstance(x,dict)or not x.get('ok'):return 'unknown',None
    need(x['checked_ir_sha256']==h==x['checked_ir_raw_sha256'],'E_PIN','independent checked wire identity differs')
    return 'checked',h
def actual_case(a,cli,core,core_hash,s,case,path,goalfile,goal,read_json,expected_ir):
    # Existing public flow run reads an immutable private source projection of
    # exact accepted source/candidate. It is NOT a workspace checked run, and
    # its distinct file ProgramPin is deliberately retained.
    path.mkdir();sp=save(path/'source.json',s);ev=path/'flow'
    r=invoke_json([sys.executable,cli,'run','--source',sp,'--core',core,'--core-sha256',core_hash,'--args',canon(case['args']).decode(),'--trace-limit',a.trace_limit,'--budget',100000,'--evidence-dir',ev,'--approved-target',goalfile,'--approved-target-sha256',sha(goal),'--target-case',case['id']])
    save(path/'actual-public-run.json',r)
    x=r['actual']
    if not isinstance(x,dict):return {'case_id':case['id'],'status':'unknown','reason':'actual command unavailable'},[]
    if not ev.exists():
        # No evidence directory is not a proof of an invalid candidate.
        # Only actual source-bound static E_TYPE/E_REF can eliminate one.
        q=x.get('core',{})
        status='compile_rejected'if r['exit'] and q.get('code')in ('E_TYPE','E_REF')and q.get('source_sha256')==sha(s) else'unknown'
        return {'case_id':case['id'],'status':status,'reason':x.get('code')},[]
    m=read_json(ev/'manifest.json');need(raw(ev/'manifest.json')==x['evidence']['manifest_sha256'],'E_PIN','actual collection manifest differs')
    need(len(m['files'])<=32 and sum(f['bytes']for f in m['files'])<=24*1024*1024,'E_RESOURCE','actual flow evidence bound')
    files={}
    for f in m['files']:
        n=f['file'];need(Path(n).name==n and n not in files and (ev/n).stat().st_size==f['bytes'],'E_PIN','collection member differs')
        files[n]=flow_evidence.load_exact(ev/n,f['sha256'],read_json)
    fp={'store_id':None,'revision':'sha256:'+sha(s),'snapshot_sha256':None,'source_schema':s['schema'],'source_sha256':sha(s)}
    need(m['program']==fp and files['run-input.json']==s and files['journal.json']['args_sha256']==sha(case['args']),'E_PIN','private source/run case identity differs')
    if 'flow.json' not in files or 'target-runtime-leaves.json' not in files:return {'case_id':case['id'],'status':'unknown','reason':'missing checked actual flow/runtime leaf evidence'},[]
    graph=files['flow.json'];journal=files['journal.json'];checked=graph['checked'];need(graph['program']==fp and journal['lock']['core_sha256']==core_hash and checked['checked_ir_sha256']==expected_ir,'E_PIN','actual checked flow source/core/independent IR identity differs')
    alignment,_,_,causal,_,_=flow_evidence.components()
    actual,_=flow_evidence.load_journal(journal,raw(ev/'journal.json'),fp,checked,causal)
    if not actual:return {'case_id':case['id'],'status':'unknown','reason':'actual journal not admitted'},[]
    obs,leaf=goal_trace_alignment.align_runtime_case(goal,graph,journal,actual,actual.report(),alignment,causal)
    need(canon(leaf)==canon(files['target-runtime-leaves.json']),'E_PIN','independently recomputed runtime leaf mapping differs')
    q=journal['result']['actual']
    complete=leaf.get('event_stream_complete')is True and not leaf.get('omitted_events') and q.get('ok')is True and q.get('status')=='returned' and q.get('checked_ir_sha256')==checked['checked_ir_sha256']
    statuses=[i['status']for i in obs.get('items',[])]+[i['status']for i in obs.get('edges',[])]
    status='unknown'
    if complete and statuses and all(z in ('observed_match','conflict','missing','extra')for z in statuses)and leaf['causal']['status'] in ('observed_match','conflict','not_specified'):
        status='observed_match'if obs['status']=='observed_match'and leaf['status']=='observed_match'else'conflict'if obs['status']=='conflict'and leaf['status']=='conflict'else'unknown'
    return {'case_id':case['id'],'status':status,'source_sha256':sha(s),'checked_ir_sha256':checked['checked_ir_sha256'],'actual_journal_sha256':journal['journal_sha256'],'manifest_sha256':raw(ev/'manifest.json'),'actual_result':q.get('value'),'observation_status':obs['status'],'causal_status':leaf['causal']['status'],'structural_status':m['summary']['target'].get('structure_status'),'complete_actual_trace':complete,'actual_issues':[i for i in obs.get('items',[])if i['status']!='observed_match']},leaf.get('observed_value_witnesses',[])
@contextmanager
def scoped(source,reg,edit,goalpin,candidate_sha,anchor,ne,flow_profile=None):
    original=ne.apply;need(original.__module__==ne.__name__,'E_ENGINE','unexpected original node planner')
    request={'op':'node_goal_repair_exact_v1','edit':edit,'approved_goal_pin':goalpin,'components':components(ne,flow_profile),'candidate_source_sha256':candidate_sha,'base_registry_sha256':sha(reg)}
    def apply(s,q,r):
        need(canon(q)==canon(request)and sha(s)==sha(source)and sha(r)==sha(reg)and components(ne,flow_profile)==request['components'],'E_STALE','repair base/request/component differs')
        b,n,new_hash=candidate(s,r,edit,ne);need(sha(b)==candidate_sha,'E_GATE','candidate changed during actual Project')
        return b,n,{'definition_id':edit['definition_id'],'operation':'node_goal_repair_exact_v1','edit':edit,'new_node_sha':new_hash,'preserved_node_count':len(r['live']),'old_approved_goal_pin':goalpin,'runtime_witness':anchor,'scope':'one exact field change; unchanged structure and identity registry'}
    ne.apply=apply
    try:yield request
    finally:ne.apply=original
def register(subs):
    p=subs.add_parser('node-goal-repair',help='finite independently approved flow repair by exact stable NodeID')
    sub=p.add_subparsers(dest='node_repair_action',required=True)
    for name in ('diagnose','commit'):
        q=sub.add_parser(name);q.add_argument('--workspace',type=Path,required=True);q.add_argument('--pin',type=Path,required=True)
        q.add_argument('--flow-profile',choices=('call-flow-v2',),help='explicit verified V35 synchronous call/data evidence; old default flow unchanged');q.add_argument('--goal-store',type=Path,required=True);q.add_argument('--goal-revision',type=int,required=True);q.add_argument('--approved-target-sha256',required=True)
        q.add_argument('--evidence-dir',type=Path,required=True);r=q.add_mutually_exclusive_group(required=True);r.add_argument('--request');r.add_argument('--request-file',type=Path)
        if name=='commit':q.add_argument('--repair-token',required=True);q.add_argument('--preview-token',required=True);q.add_argument('--candidate-sha256',required=True)
def invoke(a,Workspace,exact_config,read_json,request_value,cli):
    cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')=='node-edit-v1'and not cfg.get('source_profile'),'E_SCOPE','exact stable-node ordinary workspace required')
    ws=Workspace(cfg,write=a.node_repair_action=='commit')
    try:
        import node_edit_profile as ne
        need(type(ws.impl.profile)is ne.NodeEditProfile,'E_ENGINE','same actual Node Project required')
        pin=read_json(a.pin);snap=ws.read(pin);source=snap['source'];reg=snap['relation_report']['identity_registry']
        req=request_value(a);v=goal_view(a,cli);goal=v['value']['object'];gp=v['value']['pin'];verify_inputs(req,goal,source);a.trace_limit=req['trace_limit']
        edits=possible_edits(source,reg,req,ne);profile=getattr(a,'flow_profile',None);comp=components(ne,profile);core=ws.impl.engine.core;core_hash=ws.impl.engine.core_sha
        if profile:
            import call_flow_repair_profile as call_profile
            a.trace_core=call_profile.select(cli,core_hash)
        dest=a.evidence_dir.absolute();need(dest.parent.is_dir()and not os.path.lexists(dest),'E_OUTPUT','new repair evidence directory required');dest.mkdir()
        go=save(dest/'approved-goal-view.json',v);save(dest/'request.json',req);save(dest/'base-program-pin.json',pin)
        # Existing target object validator checks actual GoalStore view envelope
        # and exact approved canonical digest, no approval operation here.
        t,tp=flow_evidence.target_object(SimpleNamespace(approved_target=go,approved_target_sha256=a.approved_target_sha256),read_json);need(t==goal and tp==gp,'E_PIN','goal view exact object differs')
        rows=[];witnesses=[]
        for j,edit in enumerate([None,*edits]):
            s=source if edit is None else candidate(source,reg,edit,ne)[0]
            statuses=[];details=[]
            admitted,expected_ir=independent_admit(core,core_hash,s,dest/f'candidate-{j}-independent')
            trace_ip=None;trace_ir_sha=None;admission_reason='independent actual source/IR admission'
            if profile and admitted=='checked':
                path=dest/f'candidate-{j}-call-flow-independent'
                sa,sh=independent_admit(a.trace_core,call_profile.CORE_SHA,s,path)
                # The trace engine must independently admit EXACT same wire
                # as current workspace engine, not just equivalent output.
                trace_ir_sha=sh
                if sa!='checked'or sh!=expected_ir:
                    admitted='unknown';admission_reason='trace core did not independently admit exact same checked wire as original workspace engine'
                else:trace_ip=path/'checked-ir.json'
            for k,case in enumerate(req['cases']):
                if admitted!='checked':statuses.append(admitted);details.append({'case_id':case['id'],'status':admitted,'reason':admission_reason});continue
                if sum(f.stat().st_size for f in dest.rglob('*')if f.is_file())>MAX_BYTES:
                    statuses.append('unknown');details.append({'case_id':case['id'],'status':'unknown','reason':'overall repair evidence budget'});continue
                if profile:
                    row,ww=call_profile.actual_case(a,core,core_hash,s,case,dest/f'candidate-{j}-case-{k}',goal,expected_ir,trace_ip,read_json)
                else:
                    row,ww=actual_case(a,cli,core,core_hash,s,case,dest/f'candidate-{j}-case-{k}',go,goal,read_json,expected_ir)
                statuses.append(row['status']);details.append(row)
                if j==0:witnesses.extend(ww)
            status='unknown'
            if all(z=='observed_match'for z in statuses):status='all_match'
            elif all(z in ('observed_match','conflict')for z in statuses)and 'conflict'in statuses:status='conflict'
            elif all(z=='compile_rejected'for z in statuses):status='compile_rejected'
            rows.append({'candidate_index':j,'edit':edit,'status':status,'source_sha256':sha(s),'cases':details,**({'original_checked_ir_sha256':expected_ir,'trace_checked_ir_sha256':trace_ir_sha}if profile else{})})
        wins=[x for x in rows[1:]if x['status']=='all_match']
        result={'schema':'bind.node-goal-repair-v1','program':pin,'approved_goal_pin':gp,'approved_target_sha256':sha(goal),'approved_workspace_spec_sha256':ws.impl.policy.hash,'identity_registry_sha256':sha(reg),'components':comp,'candidates':rows,'proposal':None,'status':'UNKNOWN','scope':'finite authorized single leaf edits; actual separately pinned runtime observations/causal DAG; not global repair or structure proof','publication':'not_published'}
        if profile:result['flow_profile']=profile
        need(goal_view(a,cli)==v and components(ne,profile)==comp,'E_STALE','goal/evidence component changed during diagnosis');ws.read(pin)
        if rows[0]['status']!='conflict' or len(wins)!=1 or any(x['status']not in ('all_match','conflict','compile_rejected')for x in rows):
            result['reason']='original lacks complete conflict, multiple/no winners, or incomplete candidate evidence'
        else:
            edit=wins[0]['edit'];anchor=branch_anchor(source,reg,edit,witnesses,ne)
            if anchor is None:result['reason']='unique value candidate lacks exact observed conflicting branch for this stable site'
            else:
                b,n,nh=candidate(source,reg,edit,ne)
                try:
                    prepared=ws.impl.engine.prepare(b,snap['revision']+1);gate=ws.impl.engine.verify(b,prepared)
                except Exception as exc:
                    if not hasattr(exc,'code'):raise
                    result['reason']='original independent workspace gate refused candidate';result['gate_refusal']={'code':exc.code,'message':str(exc)}
                else:
                    need(gate['program_sha']==sha(b)and gate['spec_sha']==ws.impl.policy.hash and gate['status']=='tested','E_GATE','original independent workspace gate evidence differs')
                    with scoped(source,reg,edit,gp,sha(b),anchor,ne,profile)as complete:
                        pv=ws.preview(pin,complete)
                        need(pv['preview_token'] is not None and pv['candidate_source_sha256']==sha(b)and sha(pv['identity_registry'])==sha(n),'E_GATE','actual Project preview differs')
                        # No runtime journal nonce in token: exact semantic
                        # candidate and old approved rule identity plus pins.
                        tok=sha({'program':pin,'goal':gp,'request':req,'candidate':sha(b),'components':comp,'preview_token':pv['preview_token']})
                        result.update(status='unique_tested_candidate',proposal={'edit':edit,'new_node_sha':nh,'runtime_anchor':anchor,'candidate_source_sha256':sha(b),'repair_token':tok,'preview_token':pv['preview_token'],'actual_gate':gate})
                        if a.node_repair_action=='commit':
                            need(a.repair_token==tok and a.preview_token==pv['preview_token']and a.candidate_sha256==sha(b),'E_STALE','exact previously tested correction required')
                            need(goal_view(a,cli)==v,'E_STALE','independent goal changed before program CAS')
                            new,g=ws.commit(pin,complete,pv['preview_token'],False);need(new['source_sha256']==sha(b)and g['spec_sha']==gate['spec_sha']and g['status']=='tested','E_GATE','actual Project publication differs')
                            result.update(status='committed',publication='committed',new_program=new,actual_committed_gate=g)
        save(dest/'diagnosis.json',result)
        ok=result['status']in ('unique_tested_candidate','committed')
        if a.node_repair_action=='commit'and not ok:raise Error('E_PENDING','no unique exact repair; no publication')
        return {'ok':ok,'diagnosis':result,'evidence_directory':str(dest),**({'code':'E_PENDING'}if not ok else{})},0 if ok else 1
    finally:ws.close()
