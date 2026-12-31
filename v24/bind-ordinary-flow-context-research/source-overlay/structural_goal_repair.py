"""Read-only finite structural repair over actual typed NodeID authority and V43 proof."""
from pathlib import Path
from types import SimpleNamespace
from experiments.object_view import Error,need,canon,sha
import typed_node_goal_repair as old
import typed_goal_diagram as diagram

def components():
    pins={"typed_node_goal_repair.py":"54736f975b5a6b1bddf3dda88bf47f57d8c20907296979c90cfad543a9464c37","typed_goal_diagram.py":"4e97b524ba0d4dd0c95a980e83105bc1cab6ddd1a73537b50d70ec339388846b"}
    need(old.raw(old.__file__)==pins["typed_node_goal_repair.py"] and old.raw(diagram.__file__)==pins["typed_goal_diagram.py"],"E_ENGINE","exact prior repair and diagram components required")
    return {**pins,**old.components(),"structural_goal_repair.py":old.raw(__file__)}

def register(subs):
    p=subs.add_parser('structural-goal-repair',help='read-only finite match-input rewiring from explicit stable local binding NodeIDs')
    for n in ('workspace','pin','request-file','evidence-dir'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--request-sha256',required=True)

def binding(source,reg,f,p,bid):
    row=ne.resolve(reg,bid);g,q=ne.loc(row);v=ne.node(source,row)
    need(row['kind']=='stmt' and g==f and q[:-1]==p[:-1] and type(q[-1]) is int and q[-1]<p[-1] and v['op']=='bind','E_SCOPE','donor must be an earlier direct binding in the same block')
    return q,v

def family(source,reg,req):
    f,p=ne.loc(ne.resolve(reg,req['match_input_node_id']));node=ne.node(source,ne.resolve(reg,req['match_input_node_id']))
    need(len(p)==3 and p[0]=='body' and type(p[1]) is int and p[2]=='value' and node.get('op')=='ref','E_SCOPE','only root-body direct match input reference admitted')
    stmt=source['defs'][f]['body'][p[1]];need(stmt['op']=='match','E_SCOPE','exact match input required')
    need(sha(node)==req['old_node_sha'],'E_STALE','exact match input node fingerprint differs')
    before=source['defs'][f]['body'][:p[1]]
    names={};roots={}
    for i,v in enumerate(before):
        need(v.get('op')=='bind' and v['value'] is not None and v['target'] not in names and v['target'] not in source['defs'][f]['params'],'E_SCOPE','only immutable straight-line local bindings before match')
        x=v['value']
        if x['op']=='call':roots[v['target']]=(i,x['target'])
        elif x['op']=='ref' and x['id'] in roots:roots[v['target']]=roots[x['id']]
        else:raise Error('E_SCOPE','local producer family requires direct call or prior immutable alias')
        names[v['target']]=i
    need(node['id'] in roots,'E_SCOPE','current input must originate from a direct local call')
    cs=[];choices={}
    for bid in req['allowed_binding_node_ids']:
        q,v=binding(source,reg,f,p[:-1],bid);name=v['target']
        c={'id':bid,'request':{'op':'replace_node','node_id':req['match_input_node_id'],'old_node_sha':req['old_node_sha'],'value':{'op':'ref','id':name}}}
        cs.append(c);choices[bid]={'binding_node_id':bid,'binding_name':name,'bind_path':list(q),'producer_call_path':old.path_text(f,('body',roots[name][0],'value')),'producer_definition_id':roots[name][1]}
    return f,p,node,cs,choices,roots

def proof(path,case,f,p,node,roots,choice=None):
    j=old.read(path/'source-journal.json');ir=old.read(path/'checked-ir.json');graph=old.read(path/'source-causal.json')
    # V43 freshly executed and independently checked these exact journals;
    # rederive the graph and independently reviewed approved comparison again.
    import typed_match_evidence as ev
    import typed_goal_alignment as ta
    target=old.read(path/'approved-target-view.json')['object'];a=ta.align(target,j,ir)
    need(ev.Evidence(j,ir).report()==graph and a==case['alignment'],'E_EVIDENCE','actual causal comparison differs')
    cards=diagram.cards(target,j,a,graph)
    old.save(path/'structural-comparison-cards.json',cards)
    if graph['status']!='verified_complete':return []
    events={e['seq']:e for e in j['actual']['trace']['events']}
    fn=next(x for x in ir['functions'] if x['id']==f);loadpath=old.path_text(f,p);matchpath=old.path_text(f,p[:-1]);loads=[i for i in fn['code'] if i['path']==loadpath and i['op']=='load']
    if len(loads)!=1:return []
    ins=loads[0]
    if fn['locals'][ins['a']]!=node['id']:return []
    obs={o['occurrence']:o for o in a['observations'] if 'occurrence' in o}
    def pub(ret,match):
        x=[e for e in graph['edges'] if e['kind']=='typed_return_publication' and e['from']==ret]
        if len(x)!=1:return None
        e=events[x[0]['to']]
        if e['definition']!=f or e['context']!=match['context']:return None
        return e
    findings=[]
    for r in a['relations']:
        if r['kind']!='typed_return_to_match':continue
        to=obs.get(r['to'],{}).get('actual_seq');match=events.get(to)
        if not match or match['kind']!='match' or match['path']!=matchpath or match['definition']!=f:continue
        actual_load=[e for e in events.values() if e['kind']=='typed_flow_instruction' and e['context']==match['context'] and e['pc']==ins['pc'] and e['path']==loadpath]
        if len(actual_load)!=1 or ins['pc']+1!=match['pc']:continue
        src=obs.get(r['from'],{}).get('actual_seq')
        if src is None:continue
        expected=pub(src,match)
        origin=roots[node['id']]
        if not expected:continue
        links=[x for x in graph['edges'] if x['kind']=='typed_result_matched' and x['to']==to]
        if len(links)!=1:continue
        actual=events[links[0]['from']]
        if actual['path']!=old.path_text(f,('body',origin[0],'value')) or actual['child_definition']!=origin[1]:continue
        if choice and (actual['path']!=choice['producer_call_path'] or actual['child_definition']!=choice['producer_definition_id']):continue
        if r['status']=='conflict':
            if r.get('required_return_seq')!=src or pub(r.get('actual_return_seq'),match)!=actual:continue
        elif r['status']=='observed_match':
            if expected!=actual:continue
        else:continue
        findings.append({'relation':r,'match_seq':to,'load_seq':actual_load[0]['seq'],'load_pc':ins['pc'],'match_pc':match['pc'],'current_input':node['id'],'actual_producer_seq':actual['seq'],'actual_producer_definition':actual['child_definition'],'actual_producer_call_path':actual['path'],'approved_producer_return_seq':src,'approved_producer_definition':expected['child_definition'],'approved_producer_call_path':expected['path'],'cards_sha256':sha(cards)})
    return findings

def invoke(a,Workspace,exact_config,read_json,cli):
    comp=components()
    need(old.raw(a.request_file)==a.request_sha256,'E_PIN','exact structural family raw request pin differs')
    req=read_json(a.request_file)
    need(set(req)=={'schema','match_input_node_id','old_node_sha','allowed_binding_node_ids','goals','trace_limit'} and req['schema']=='bind.structural-goal-repair-v1','E_INPUT','exact structural family request required')
    ds=req['allowed_binding_node_ids'];need(type(ds)is list and 1<=len(ds)<=6 and all(type(x)is str for x in ds) and len(ds)==len(set(ds)),'E_INPUT','explicit bounded distinct binding NodeIDs required')
    cfg=exact_config(a.workspace);need(cfg['kind']=='flat' and cfg.get('edit_profile')=='typed-node-edit-v1' and not cfg.get('source_profile'),'E_SCOPE','exact typed-node workspace required')
    ws=Workspace(cfg,write=False);pin=read_json(a.pin)
    global ne
    import typed_node_profile as ne
    try:
        snap=ws.read(pin);source=snap['source'];reg=snap['relation_report']['identity_registry'];ne.verify(source,reg)
        f,p,node,cs,choices,roots=family(source,reg,req)
        dest=a.evidence_dir;need(not dest.exists(),'E_OUTPUT','new evidence directory required');dest.mkdir(parents=True)
        r={'schema':'bind.typed-node-goal-repair-v1','goals':req['goals'],'trace_limit':req['trace_limit'],'candidates':cs}
        rp=old.save(dest/'generated-explicit-candidates.json',r);old.save(dest/'structural-request.json',req)
        # Reuse original read-only actual source/IR, exact approved target and
        # actual Project preview/Gate for every finite candidate. Old V43
        # cannot anchor producer rewiring; discard its verdict only, not evidence.
        v,rc=old.invoke(SimpleNamespace(workspace=a.workspace,pin=a.pin,request_file=rp,request_sha256=old.raw(rp),evidence_dir=dest/'finite-proof',typed_repair_action='diagnose'),Workspace,exact_config,read_json,cli)
        d=v['diagnosis'];base=d['baseline'];rows=d['candidates'];wins=[x for x in rows if x['status']=='all_match'];anchors=[]
        for c in base['typed_goal_cases']:
            if c.get('alignment'):
                anchors.extend({'goal':c['goal'],**x} for x in proof(dest/'finite-proof'/'baseline'/('goal-'+c['goal']),c,f,p,node,roots) if x['relation']['status']=='conflict')
        result={'schema':'bind.structural-goal-repair-result-v1','status':'UNKNOWN','program':pin,'components':comp,'approved_goal_pins':d['approved_goal_pins'],'approved_workspace_policy_sha256':d['approved_workspace_policy_sha256'],'family':choices,'base_conflict_anchors':anchors,'candidate_states':[{k:x[k] for k in ('id','status','source_sha256','checked_ir_sha256')} for x in rows],'proposal':None,'publication':'not_published','scope':'finite explicitly permitted local source bindings only; no global uniqueness, source edit or approval'}
        for row in rows:
            choice=choices[row['id']];new={'op':'ref','id':choice['binding_name']};captures=[]
            for c in row['typed_goal_cases']:
                if c.get('alignment'):
                    captures.extend({'goal':c['goal'],**x} for x in proof(dest/'finite-proof'/row['id']/('goal-'+c['goal']),c,f,p,new,roots,choice))
            result['candidate_states'][rows.index(row)]['actual_producer_anchors']=captures
        if anchors and base['status']=='conflict' and len(wins)==1 and all(x['status'] in ('conflict','invalid_static','all_match') for x in rows):
            w=wins[0];matches=result['candidate_states'][rows.index(w)]['actual_producer_anchors']
            # Every anchored baseline producer mismatch must have corresponding
            # re-executed positive relation, and exact required callsite identity.
            if all(any(y['goal']==x['goal'] and y['relation']['status']=='observed_match' and (y['relation']['from'],y['relation']['to'],y['approved_producer_call_path'],y['approved_producer_definition'])==(x['relation']['from'],x['relation']['to'],x['approved_producer_call_path'],x['approved_producer_definition']) for y in matches)for x in anchors):
                c=next(c for c in cs if c['id']==w['id']);need(w['identity_registry_sha256']==sha(reg),'E_GATE','reference rewiring must preserve stable registry exactly')
                result.update(status='unique_tested_structural_draft',proposal={'edit':c['request'],'donor_binding_node_id':c['id'],'candidate_source_sha256':w['source_sha256'],'candidate_registry_sha256':w['identity_registry_sha256'],'actual_gate':w['actual_gate'],'preview':w['preview'],'anchor_proofs':matches})
        if result['proposal'] is None:result['reason']='no exact anchored conflict, no unique complete feasible candidate, or incomplete actual proof; cannot infer a structural change'
        need(components()==comp and ws.read(pin)==snap and old.raw(a.request_file)==a.request_sha256 and old.goal_views(cli,req['goals'])[1]==d['approved_goal_pins'],'E_STALE','workspace, family or independent approval changed')
        old.save(dest/'structural-result.json',result)
        return ({'ok':True,'result':result},0) if result['proposal'] else ({'ok':False,'code':'E_PENDING','result':result},1)
    finally:ws.close()
