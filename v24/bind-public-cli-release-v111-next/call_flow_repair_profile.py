"""Opt-in V35 call-flow evidence in the real V34 stable Project repair.
Old engine remains authority. Compatibility is per exact source/independent
wire and actual finite source+IR runs; no alternate workspace engine migration.
"""
from pathlib import Path
import hashlib
from experiments.object_view import need,canon,sha
import call_flow_evidence as ce
import flow_evidence,flow_view,goal_trace_alignment
PROFILE='call-flow-v2'
CORE_SHA='ee11a4aa7f8cc9af3e2e43cac17787cad6869dd59e676e4dc09f7ed0f951c4aa'
VERIFIER_SHA='14733febac403e748ebbed71499412bc2f2366e786f5fd74b2d40d319c150abf'
ADMITTED_OLD={'5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73','626cea87e5b4e6993f08cc2ea5333e09c0e456908c582dc85ceea7b965cef72c',CORE_SHA}
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pins():
    need(raw(ce.__file__)==VERIFIER_SHA,'E_ENGINE','exact V35 independent verifier bytes differ')
    return {'profile':PROFILE,'adapter_sha256':raw(__file__),'trace_core_sha256':CORE_SHA,'independent_verifier_sha256':VERIFIER_SHA}
def select(cli,workspace_core_sha):
    need(workspace_core_sha in ADMITTED_OLD,'E_TARGET_UNSUPPORTED','call-flow-v2 has no exact same-wire proof profile for this existing workspace engine')
    p=Path(cli).resolve().parents[1]/'bind-v35-call-flow/bind-core-call-flow-v35'
    need(p.is_file() and raw(p)==CORE_SHA,'E_ENGINE','exact V35 trace core missing or different; no fallback')
    pins();return p
def actual_case(a,core,core_hash,s,case,path,goal,expected_ir,ip,read_json):
    import node_goal_repair as ng
    trace_core=a.trace_core
    need(raw(core)==core_hash and raw(trace_core)==CORE_SHA and raw(ip)==expected_ir,'E_PIN','exact old/new core/wire changed before case')
    path.mkdir();sp=ng.save(path/'source.json',s);arg=ng.save(path/'args.json',case['args'])
    ir=read_json(ip);local_ir=ng.save(path/'checked-ir.json',ir)
    need(raw(local_ir)==expected_ir,'E_PIN','same checked wire differs')
    settings=['--args-file',arg,'--budget','100000','--revision','1']
    old_source=ng.invoke_json([core,'run',sp,'--expect-source-sha',sha(s),*settings])
    old_ir=ng.invoke_json([core,'run-ir',local_ir,'--expect-ir-sha',expected_ir,*settings])
    newsettings=[*settings,'--trace-limit',str(a.trace_limit),'--call-flow-trace']
    ns=ng.invoke_json([trace_core,'run',sp,'--expect-source-sha',sha(s),*newsettings])
    ni=ng.invoke_json([trace_core,'run-ir',local_ir,'--expect-ir-sha',expected_ir,*newsettings])
    for tag,x in [('actual-old-source',old_source),('actual-old-ir',old_ir),('actual-v2-source',ns),('actual-v2-ir',ni)]:ng.save(path/(tag+'.json'),x)
    need(raw(core)==core_hash and raw(trace_core)==CORE_SHA and raw(local_ir)==expected_ir,'E_PIN','core/wire changed during actual case')
    q=[x['actual']for x in (old_source,old_ir,ns,ni)]
    if any(not isinstance(x,dict)for x in q):return {'case_id':case['id'],'status':'unknown','reason':'one actual compatibility run unavailable'},[]
    old,oi,new,nir=q
    # The new core is only an observation engine if identical exact checked
    # IR, real return/exit/step agreement and source/IR trace agreement hold
    # on this concrete authorized case. It never replaces workspace core.
    identity=all(x.get('checked_ir_sha256')==expected_ir and x.get('revision')==1 for x in q)and old.get('source_sha256')==sha(s)and new.get('source_sha256')==sha(s)and oi.get('checked_ir_raw_sha256')==expected_ir and nir.get('checked_ir_raw_sha256')==expected_ir
    def outcome(x):return (x.get('ok'),x.get('status'),x.get('value'),x.get('code'),x.get('steps'))
    agreement=identity and all(outcome(x)==outcome(old)for x in q)and new.get('trace',{}).get('events')==nir.get('trace',{}).get('events')
    if not agreement or new.get('trace',{}).get('schema')!=ce.SCHEMA:
        return {'case_id':case['id'],'status':'unknown','reason':'old authority/new observation exact source/IR/runtime compatibility not established'},[]
    lk={'core_sha256':CORE_SHA,'raw_program_sha256':raw(sp),'kind':'source','expected_canonical_sha256':sha(s),'revision':1,'authority':None}
    j=ce.journal(lk,s['entry'],case['id'],case['args'],new,ns['exit'],a.trace_limit);ng.save(path/'call-journal-v2.json',j)
    il={'core_sha256':CORE_SHA,'raw_program_sha256':expected_ir,'kind':'checked-ir','expected_canonical_sha256':expected_ir,'revision':1,'authority':None}
    ji=ce.journal(il,s['entry'],case['id'],case['args'],nir,ni['exit'],a.trace_limit);ng.save(path/'call-ir-journal-v2.json',ji)
    try:
        evidence=ce.Evidence(j,ir,CORE_SHA);graph=evidence.report()
        ie=ce.Evidence(ji,ir,CORE_SHA);ig=ie.report()
    except ValueError as err:
        return {'case_id':case['id'],'status':'unknown','reason':'independent new trace verifier refused: '+str(err)},[]
    need(graph['status']==ig['status']and [(e['kind'],e['evidence'])for e in graph['edges']]==[(e['kind'],e['evidence'])for e in ig['edges']],'E_PIN','source/IR independently verified causal graphs differ')
    ng.save(path/'call-causal-v2.json',graph);ng.save(path/'call-ir-causal-v2.json',ig)
    fp={'store_id':None,'revision':'sha256:'+sha(s),'snapshot_sha256':None,'source_schema':s['schema'],'source_sha256':sha(s)}
    checked={'program':fp,'checked_ir_sha256':expected_ir,'checked_ir_raw_sha256':expected_ir,'resolved_graph_sha256':new.get('resolved_graph_sha256'),'scope_root_def_id':s['entry'],'compiler_sha256':CORE_SHA,'checker_sha256':CORE_SHA}
    f=flow_view.derive(s,ir,fp,checked,None,'full');ng.save(path/'checked-flow.json',f)
    alignment,_,_,causal,_,_=flow_evidence.components()
    obs,leaf=goal_trace_alignment.align_runtime_case(goal,f,j,evidence,graph,alignment,causal)
    ng.save(path/'target-observations.json',obs);ng.save(path/'target-runtime-leaves.json',leaf)
    # For return->activation independent before requirements, demand a
    # positive actual data-dependency witness as an additional conservative
    # admission condition in this optional profile. Never pretend same
    # numeric value or mere sequential order proves consumption. The approved
    # goal is not modified, and absence of that path is UNKNOWN, not failure.
    requirements=[];gcase=next((c for c in goal['cases']if c['id']==case['id']),None)
    if gcase:
        channels={c['id']:c.get('runtime_leaf',{})for c in goal['channels']}
        role={o['id']:channels[ch]for ch,xs in gcase['observations'].items()for o in xs}
        mapped={v['target_occurrence']:v for v in leaf.get('mapped_occurrences',[])}
        for edge in gcase['edges']:
            if edge['kind']!='causal_before' or role[edge['from']].get('kind')!='return_value' or role[edge['to']].get('kind')!='activation_input':continue
            a1=mapped.get(edge['from']);a2=mapped.get(edge['to'])
            proof=ce.reach_data(graph,a1['seq'],a2['seq'])if a1 and a2 else{'status':'unknown','reason':'one or both actual value occurrences do not match'}
            requirements.append({'from':edge['from'],'to':edge['to'],'data_dependency':proof})
    ng.save(path/'cross_activation_data_requirements.json',requirements)
    complete=graph['status']=='verified_complete'and leaf.get('event_stream_complete')is True and new.get('ok')is True and new.get('status')=='returned'
    statuses=[i['status']for i in obs.get('items',[])]+[i['status']for i in obs.get('edges',[])]
    status='unknown'
    if complete and statuses and all(z in ('observed_match','conflict','missing','extra')for z in statuses)and leaf['causal']['status'] in ('observed_match','conflict','not_specified'):
        if obs['status']=='conflict'and leaf['status']=='conflict':status='conflict'
        elif obs['status']=='observed_match'and leaf['status']=='observed_match'and all(x['data_dependency']['status']=='observed_data_dependency'for x in requirements):status='observed_match'
    row={'case_id':case['id'],'status':status,'source_sha256':sha(s),'checked_ir_sha256':expected_ir,'actual_journal_sha256':j['journal_sha256'],'actual_result':new.get('value'),'observation_status':obs['status'],'causal_status':leaf['causal']['status'],'complete_actual_trace':complete,'old_core_sha256':core_hash,'new_trace_core_sha256':CORE_SHA,'old_new_source_ir_actual_agreement':True,'cross_activation_data_requirements':requirements,'actual_issues':[i for i in obs.get('items',[])if i['status']!='observed_match']}
    return row,leaf.get('observed_value_witnesses',[])
