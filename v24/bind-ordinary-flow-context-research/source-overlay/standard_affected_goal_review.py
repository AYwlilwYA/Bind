"""Selective independent branch re-observation after an accepted shared edit.

The authenticated all-root advisory is an input to a review, not a business
contract. Only explicit current independent approvals + exact existing policy
inputs are observed. A repair is an isolated original Project draft, never a
commit, approval migration, new primitive or unrestricted code search.
"""
from pathlib import Path
import copy, json, hashlib, tempfile, os
from experiments.object_view import need,sha,canon,Error
from typed_node_goal_repair import raw,save,command,FIXED,path_text
import standard_root_goal_impact as impact
from goal_leaf_profile import selector,validate_common
from flow_view import Graph
from flow_trace import overlay

PROFILE='standard-0.1-workbench-direct-multi-entry-edit'
PINS={'standard_root_goal_impact': '27528c596f980a4053ebe7ad7a0af3fb94dbeee9193c7e027b681628f7637c64', 'flow_trace': '8652b5d6ffe37c49e04e4d0175abfd2e6701819361e21a5cd6cf57f9cf40c84b', 'flow_view': 'f329d14c82ccf56e3f7b4afd990ff0047f35257a5e3291c1007f6a845648de0d', 'goal_leaf_profile': '54cdc51fe7298b7c6d03a4934b6d892e2535e802809c74271839cb6184ae6e08', 'schema5_trace_view': 'c6e307275f0fc076e2fb0848013347f976a8c051ccde264b6f6fae3b9bdf1ff7', 'typed_node_goal_repair': '54736f975b5a6b1bddf3dda88bf47f57d8c20907296979c90cfad543a9464c37', 'goal_operations': '17bf7098b3504f611f754d6961a6db9c2f36f1469486f8929b80fefaf16c9225'}
def verify_components(cli):
    import importlib
    directory=Path(cli).resolve().parent
    need(all(Path(importlib.import_module(k).__file__).resolve()==directory/(k+'.py') and raw(directory/(k+'.py'))==h for k,h in PINS.items()),'E_ENGINE','exact original branch observation and independent goal/index components required')
def register(subs):
    p=subs.add_parser('standard-affected-goal-review',help='re-observe affected ordinary roots against independent approved branch targets; finite private repair draft only')
    for k in ('workspace','base-pin','pin','index-cache','output'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--goal',nargs=4,action='append',required=True,metavar=('ROOT','GOAL_STORE','REVISION','APPROVED_SHA256'),help='explicit independent approved root target, repeat; original policy arguments matched by exact input hash')
    p.add_argument('--trace-limit',type=int,default=16384)
    p.add_argument('--repair-node',help='stable existing text literal NodeID; finite explicitly supplied replacements only')
    p.add_argument('--candidate-text',action='append',default=[],help='one literal text candidate, repeat; no automatic application')

def strict_goal(cli,item):
    root,store,rev,h=item;path=Path(store)
    need(rev.isascii()and rev.isdigit()and int(rev)>0 and len(h)==64 and path.is_file()and path.stat().st_size<=64*1024*1024,'E_INPUT','explicit bounded independent goal store/revision/hash')
    before=raw(path)
    g,rc=command(None,'approved',[cli,'goal','view','--store',path,'--approved','--revision',rev])
    hd,hr=command(None,'head',[cli,'goal','view','--store',path,'--head'])
    need(rc==hr==0 and g and hd and g.get('ok')and hd.get('ok'),'E_TARGET','independent GoalStore read failed')
    v=g['value'];need(v['pin']==hd['value'] and v['pin']['approved_sha256']==h==sha(v['object']) and v['payload']['root_def_id']==root and raw(path)==before,'E_PIN','exact current original independent goal/root differs')
    validate_common(v['payload'])
    return {'root':root,'path':path,'raw':before,'view':v}

def loc(snapshot,leaf):
    # Relative source locator is never guessed or silently migrated. Only an
    # exact same live statement identity and path in both accepted registries.
    f=leaf['def_id'];p=leaf['source_path']
    rows=[(n,r)for n,r in snapshot['relation_report']['identity_registry']['live'].items()if r['definition_id']==f and r['kind']=='stmt' and path_text(f,r['path'])==p]
    return rows[0][0] if len(rows)==1 else None

def transports(ws,snap,roots,p):
    import standard_multi_entry_exported as me
    _,primary,common,tt=me.transports(snap['source'],ws.impl.policy);g=snap['gate'];rev=snap['revision']
    need(g['program_sha']==sha(snap['source'])and g['multi_entry']['primary']==primary and g['multi_entry']['entry_graph_sha256']==common and set(g['multi_entry']['entries'])==set(tt),'E_PIN','exact original per-root transport index')
    # Do not translate or execute roots which are not selected for recheck.
    ans={};core=ws.impl.engine.core
    need(raw(core)==ws.impl.engine.core_sha==FIXED,'E_ENGINE','exact original fixed actual core')
    for f in roots:
        b=tt[f];e=g['multi_entry']['entries'][f];h=e['checked_ir_sha256'];sh=sha(b);need(sh==e['transport_source_sha256'],'E_PIN','exact root source')
        q=p/('root-'+sha(f)[:16]);q.mkdir();sp=save(q/'source.json',b)
        tr,rc=command(None,'translate',[core,'translate',sp,'--expect-source-sha',sh,'--revision',rev])
        need(rc==0 and tr and tr.get('ok')and tr.get('independent_transport_verified')and tr['entry']==f and tr['checked_ir_sha256']==h==sha(tr['ir']),'E_PIN','actual fixed root translate differs')
        ir=tr['ir'];need(ir['schema'] in (1,5) and not ir['imports']and not ir.get('atomic_regions')and not ir.get('constraints') and all(not fn['effect_mask']and not fn['may_pause']and not fn['requires_atomic']for fn in ir['functions']),'E_SCOPE','ordinary pure exact schema1 or schema5 actual branch only')
        ip=save(q/'checked-ir.json',ir)
        ans[f]={'source':b,'sp':sp,'ip':ip,'ir':ir,'core':core,'h':h,'sh':sh,'rev':rev,'root':f}
    return ans

def leaf_channels(goal,base,current,t):
    d=goal['view']['payload'];rows=[]
    # No dropping unobserved causal/typed/effect or relation requirements.
    if d.get('edges') or any(c.get('edges') for c in d['cases']):return None,'independent relation predicates not admitted by fixed branch observer'
    for ch in d['channels']:
        s=selector(ch)
        if not s or s['kind']!='branch_condition' or s['schema']!='bind.runtime-leaf-selector-v1':return None,'only exact approved branch leaf channels admitted'
        n=loc(base,s)
        if n is None or loc(current,s)!=n:return None,'E_STALE stable branch locator changed'
        ins=[i for f in t['ir']['functions'] if f['id']==s['def_id'] for i in f['code'] if i['op']=='jump_false' and i['path']==s['source_path']]
        if len(ins)!=1:return None,'E_STALE exact actual branch not admitted'
        rows.append({'channel':ch['id'],'selector':s,'node_id':n,'pc':ins[0]['pc']})
    return (rows,None)if rows and len(rows)<=32 else(None,'bounded nonempty branch target required')

def observe(t,pin,case,args,channels,limit):
    opts=['--args',canon(args).decode(),'--revision',t['rev'],'--trace-limit',limit,'--budget',1000000]
    sr,rc=command(None,'source',[t['core'],'run',t['sp'],'--expect-source-sha',t['sh'],*opts])
    rr,rrc=command(None,'checked-ir',[t['core'],'run-ir',t['ip'],'--expect-ir-sha',t['h'],*opts])
    if rc or rrc or not sr or not rr or not sr.get('ok')or not rr.get('ok'):return {'case':case['id'],'status':'UNKNOWN','reason':'source or independent IR execution trapped/refused'}
    need(sr['entry']==rr['entry']==t['root'] and rr['revision']==sr['revision']==t['rev'] and sr['checked_ir_sha256']==rr['checked_ir_sha256']==t['h']==rr['checked_ir_raw_sha256'] and sr['value']==rr['value'] and sr['steps']==rr['steps'] and sr['trace']['events']==rr['trace']['events']and sr['trace']['branches']==rr['trace']['branches'],'E_EVIDENCE','actual source/independent IR disagreement')
    graph=Graph(t['source'],t['ir'],pin,{'checked_ir_sha256':t['h'],'checked_ir_raw_sha256':t['h']},select=channels[0]['selector']['def_id']).build()
    ov=overlay(graph,t['ir'],{'program_pin':pin,'actual':rr,'args_sha256':sha(args)})
    evidence={'case':case['id'],'input_sha256':sha(args),'actual_value':rr['value'],'actual_steps':rr['steps'],'checked_ir_sha256':t['h'],'source_trace_sha256':sha(sr['trace']),'ir_trace_sha256':sha(rr['trace']),'actual_event_count':ov['total_events'],'source_ir_events_equal':True,'complete_coverage':ov['coverage_complete'],'complete_event_stream':ov['event_stream_complete']}
    if not ov['coverage_complete']or not ov['event_stream_complete']:return {**evidence,'status':'UNKNOWN','reason':'actual evidence incomplete/truncated'}
    rows=[]
    for ch in channels:
        s=ch['selector'];actual=[{'condition':z['condition'],'seq':z['seq'],'pc':z['pc']}for z in rr['trace']['events']if z['kind']=='branch'and z['definition']==s['def_id']and z['path']==s['source_path']and z['pc']==ch['pc']]
        expected=case['observations'][ch['channel']];matches=[x['condition']for x in actual]==[x['value']for x in expected]
        rows.append({**ch,'expected':expected,'actual':actual,'status':'MATCH'if matches else'CONFLICT'})
    return {**evidence,'status':'MATCH'if all(x['status']=='MATCH'for x in rows)else'CONFLICT','observations':rows}

def review(ws,base,current,pin,goals,roots,td,limit):
    tt=transports(ws,current,roots,td);rows={}
    for f in roots:
        g=goals.get(f)
        if g is None:rows[f]={'status':'UNKNOWN','reason':'no independently approved goal supplied','cases':[]};continue
        doc=g['view']['payload'];channels,reason=leaf_channels(g,base,current,tt[f]);gv=g['view']['pin']
        if channels is None:rows[f]={'status':'UNKNOWN','reason':reason,'goal_pin':gv,'cases':[]};continue
        # Inputs come from actual independently approved project Policy, not
        # guessed from target hashes or generated from implementation.
        policy={sha(c['args']):c['args']for c in ws.impl.policy.doc['cases']if c['entry']==f}
        out=[]
        for c in doc['cases']:
            a=policy.get(c['input_sha256'])
            if a is None:out.append({'case':c['id'],'status':'UNKNOWN','reason':'independent concrete input absent from original root policy'});continue
            out.append(observe(tt[f],pin,c,a,channels,limit))
        status='CONFLICT'if any(x['status']=='CONFLICT'for x in out)else'MATCH'if out and all(x['status']=='MATCH'for x in out)else'UNKNOWN'
        rows[f]={'status':status,'goal_pin':gv,'cases':out,'runtime':'actual fixed source and independently checked IR branch events; not inferred'}
    return rows

def invoke(a,Workspace,exact_config,read_json,cli):
    need(1<=a.trace_limit<=16384 and 1<=len(a.goal)<=8 and len(a.candidate_text)<=4 and len(set(a.candidate_text))==len(a.candidate_text) and all(len(v.encode())<=256 for v in a.candidate_text)and bool(a.repair_node)==bool(a.candidate_text),'E_INPUT','bounded explicit independent goal and optional literal candidate family')
    verify_components(cli)
    cfg=exact_config(a.workspace);need(cfg['kind']=='flat' and cfg.get('edit_profile')==PROFILE,'E_SCOPE','exact ordinary multi-root editor only')
    bp=read_json(a.base_pin);pin=read_json(a.pin);report=impact.compare(a.index_cache,bp,pin)
    roots=[r['root_definition_id']for r in report['roots']];selected=[r['root_definition_id']for r in report['roots']if r['risk']!='NO_EXPLICIT_STATIC_PATH_SAME_CHECKED_ROOT_IR']
    need(len(roots)<=8,'E_RESOURCE','bounded re-observation root count')
    goals={}
    for item in a.goal:
        g=strict_goal(cli,item);f=g['root'];need(f in roots and f not in goals and g['path'].resolve()not in {v['path'].resolve()for v in goals.values()},'E_SCOPE','distinct independently approved goal selected exact root');goals[f]=g
    need(sum(len(v['view']['payload']['cases'])for v in goals.values())<=16,'E_RESOURCE','bounded fixed independent input cases')
    w=Workspace(cfg,write=False)
    try:
        base=w.read(bp,True);current=w.read(pin);eng=w.impl.engine
        need(base['source']['types']==current['source']['types']=={} and base['source']['role_scope']==current['source']['role_scope']==[] and getattr(w.impl.policy,'execution',None)is None and raw(eng.core)==eng.core_sha==FIXED,'E_SCOPE','ordinary pure role-free exact fixed core')
        need(current['gate']['status']=='tested' and current['approved_spec_sha']==base['approved_spec_sha']==report['approved_spec_sha256']==w.impl.policy.hash and len(current['gate']['cases'])==len(w.impl.policy.doc['cases']),'E_PIN','original all-root Gate must remain accepted')
        def unchanged():
            verify_components(cli);eng.verify_pins()
            need(w.read(pin)==current and all(raw(g['path'])==g['raw']for g in goals.values()),'E_STALE','program or independent approvals changed during read')
        need(not a.output.exists()and a.output.parent.is_dir(),'E_OUTPUT','new review evidence directory only')
        a.output.mkdir();save(a.output/'impact.json',report);unchanged()
        with tempfile.TemporaryDirectory(prefix='bind-affected-review-')as d:
            td=Path(d)
            review_rows=review(w,base,current,pin,goals,selected,td,a.trace_limit)
            for f in roots:
                if f not in selected:review_rows[f]={'status':'NOT_REVALIDATED','reason':'no explicit static path and same checked root IR; not evidence of independent target alignment','goal_pin':goals[f]['view']['pin'] if f in goals else None,'cases':[]}
            unchanged();candidates=[]
            if a.repair_node and selected and all(review_rows[f]['cases'] and all(c['status']in ('MATCH','CONFLICT')for c in review_rows[f]['cases'])for f in selected)and any(review_rows[f]['status']=='CONFLICT'for f in selected):
                import standard_direct_large as dl
                n=a.repair_node;reg=current['relation_report']['identity_registry']['live'];loc0=reg.get(n)
                need(loc0 and loc0['kind']=='expr'and report['changed_definition_ids']==[loc0['definition_id']],'E_SCOPE','repair restricted to one affected changed owner stable literal')
                old=dl.canon_node(current,n);need(old.get('op')=='const'and type(old.get('value'))is str,'E_SCOPE','explicit text literal candidate only')
                earlier={r['root_definition_id']:r['after']['checked_ir_sha256']for r in report['roots']}
                for i,v in enumerate(a.candidate_text):
                    unchanged();q=td/f'candidate-{i}';q.mkdir();edit={'op':'standard_replace_leaf_v1','node_id':n,'old_node_sha':sha(old),'value':{'op':'const','value':v}}
                    row={'edit':edit,'status':'UNKNOWN'}
                    try:
                        src,prep,pv=w.impl.profile.plan(current,edit);w.impl.profile.require_ready(pv,pv['preview_token']);g,rel=w.impl.profile.validate(current,src,prep,pv)
                        need(g['status']=='tested'and g['spec_sha']==current['approved_spec_sha']and len(g['cases'])==len(w.impl.policy.doc['cases'])and set(g['multi_entry']['entries'])==set(roots),'E_GATE','candidate must pass complete original all-root Gate')
                        need(all(g['multi_entry']['entries'][f]['checked_ir_sha256']==earlier[f]for f in roots if f not in selected),'E_SCOPE','candidate would affect a root not selected for goal review')
                        draft={**current,'source':src,'revision':pin['revision']+1,'gate':g,'relation_report':rel}
                        dp={**pin,'revision':draft['revision'],'source_sha256':sha(src),'snapshot_sha256':None}
                        obs=review(w,base,draft,dp,goals,selected,q,a.trace_limit)
                        states=[c['status']for r in obs.values()for c in r['cases']]
                        if any(not r['cases']for r in obs.values()):states.append('UNKNOWN')
                        row.update(status='MATCH'if states and all(x=='MATCH'for x in states)else'CONFLICT'if 'CONFLICT'in states and 'UNKNOWN'not in states else'UNKNOWN',candidate_source_sha256=sha(src),preview_token=pv['preview_token'],all_original_gate_cases=len(g['cases']),goal_results=obs)
                    except Exception as e:
                        if not hasattr(e,'code'):raise
                        row.update(status='REFUSED'if e.code in ('E_TYPE','E_REF','E_VALIDATOR','E_MATCH')else'UNKNOWN',code=e.code,reason=str(e))
                    candidates.append(row)
            wins=[c for c in candidates if c['status']=='MATCH'];unique=len(wins)==1 and len(candidates)==len(a.candidate_text) and all(c['status']in ('MATCH','CONFLICT','REFUSED')for c in candidates)
            unchanged()
            result={'ok':True,'schema':'bind-standard-affected-goal-review-v1','base_program':bp,'program':pin,'selected_roots':selected,'actual_reobserved_roots':[f for f in selected if any('actual_event_count'in c for c in review_rows[f]['cases'])],'roots':review_rows,'impact_metrics':report['metrics'],'stored_original_gate_cases':len(current['gate']['cases']),'stored_original_all_root_gate_preserved':True,'candidate_family':candidates,'proposal':wins[0]if unique else None,'repair_status':'UNIQUE_EXPLICIT_DRAFT'if unique else'UNKNOWN_REPAIR'if a.repair_node else'NOT_REQUESTED','publication':'NOT_PUBLISHED','approval_granted':False,'goal_approval_transferred':False,'scope':'explicit pure branch-only goal review; no new input inference or universal proof'}
            save(a.output/'review.json',result);return result,0
    finally:w.close()
