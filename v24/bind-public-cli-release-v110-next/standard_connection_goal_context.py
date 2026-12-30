"""Authenticated run-local connection context, separate from static source index.

Only actual accepted ProgramPin and independently current approved GoalStore
inputs admitted when built. Warm reads never execute, re-read source or goals,
guess a provider from equal values, authorize a change or propose a candidate.
"""
from pathlib import Path
import os,sqlite3,tempfile
from query_object_view import need,canon,sha
import graph_index_v34 as ix
import standard_connection_goal_repair as old
from standard_goal_workflow import raw,read,prior,ev
import standard_goal_workflow as flow
SCHEMA='bind-authenticated-connection-goal-context-v1'
SCOPE='actual_typed_payload_occurrence_identity_in_exact_accepted_program_and_independent_goal_case_not_authorization'
MAX_CASE=512*1024
MAX_LOADS=16

def register(subs):
    p=subs.add_parser('standard-connection-goal-context',help='Build actual accepted goal/PortID occurrence context; immutable local query/diff only')
    q=p.add_subparsers(dest='context_action',required=True)
    b=q.add_parser('build')
    for k in ('workspace','pin','request'):b.add_argument('--'+k,type=Path,required=True)
    b.add_argument('--request-sha256',required=True);b.add_argument('--historical',action='store_true');b.add_argument('--trace-limit',type=int,default=4096)
    r=q.add_parser('query');c=q.add_parser('compare')
    for x in (r,c):
        x.add_argument('--index-id',required=True);x.add_argument('--pin',type=Path,required=True)
        x.add_argument('--goal-pin',type=Path,required=True);x.add_argument('--goal-id',required=True)
        x.add_argument('--input-sha256',required=True);x.add_argument('--node-id',required=True);x.add_argument('--port-id',required=True)
        x.add_argument('--max-bytes',type=int,default=65536)
    c.add_argument('--base-index-id',required=True);c.add_argument('--base-pin',type=Path,required=True)
    for x in (b,r,c):x.add_argument('--cache-dir',type=Path,required=True)

def engine_pins(cli):
    return {**prior.components(),'context_module_sha256':raw(__file__),'connection_observer_sha256':raw(old.__file__),'goal_workflow_sha256':raw(flow.__file__),'graph_authentication_sha256':raw(ix.__file__),'cli_sha256':raw(cli)}

def occurrence(events,seq,run):
    z=events.get(seq);need(z is not None,'E_EVIDENCE','exact event occurrence absent')
    out={'run_sha256':run,'seq':seq,'context':z['context'],'definition_id':z['definition'],'kind':z['kind'],'pc':z.get('pc'),'source_path':z.get('path'),'program_revision':z['program_revision']}
    for k in ('parent_context','case','exit','callsite','bind_slot'):
        if k in z:out[k]=z[k]
    if 'payload'in z:out['payload_sha256']=sha(z['payload'])
    return out

def origin(graph,events,match,load,run):
    # Follow the verifier's occurrence edges, not same-value matching.
    m=[z for z in graph['edges'] if z['kind']=='typed_result_matched'and z['to']==match]
    need(len(m)==1,'E_EVIDENCE','nonunique actual matched publication')
    pub=[z for z in graph['edges']if z['kind']=='typed_return_publication'and z['to']==m[0]['from']]
    need(len(pub)==1,'E_EVIDENCE','nonunique actual return publication')
    r=pub[0]['from'];w=ev.reach(graph,r,load)
    need(w['status']=='observed_payload_dependency'and events[r]['kind']=='return'and events[match]['kind']=='match','E_EVIDENCE','exact actual producer-to-load causal occurrence path')
    return {'provider_return':occurrence(events,r,run),'match_occurrence':occurrence(events,match,run),'load_occurrence':occurrence(events,load,run),'verified_payload_edge_witness':w['witness']}

def declared_choices(ds,reg,loc,choices,ir):
    f=loc['owner'];fn=next(z for z in ir['functions']if z['id']==f);out=[]
    for c in choices:
        i=c['id'];name=c['value']['id']
        if c['kind']=='binding':
            owner,p,k,x=old.node(ds,reg,i);path=prior.path_text(f,p)
            ins=[z for z in fn['code']if z['path']==path and z['op']=='bind' and fn['locals'][z['a']]==name]
            need(len(ins)==1,'E_EVIDENCE','exact explicit source binding checked slot not unique')
            out.append({'id':i,'kind':'binding','owner':owner,'source_path':p,'declaration_sha256':sha(x),'reference':name,'checked_slot':ins[0]['a']})
        else:
            port=ds[f]['ports'][i];abi=port['abi_name'];slots=[j for j,z in enumerate(fn['locals'])if z==abi]
            need(len(slots)==1,'E_EVIDENCE','exact source input PortID checked slot not unique')
            out.append({'id':i,'kind':'input_port','owner':f,'declaration_sha256':sha(port),'reference':name,'checked_slot':slots[0]})
    return out

def case_card(t,path,row,loc,declared,g,gpin,target):
    args_hash=sha(g['args']);base={'goal_id':g['id'],'goal_pin':gpin['goal_pin'],'raw_goal_store_sha256_at_build':gpin['raw_goal_store_sha256'],'input_sha256':args_hash,'goal_input_status':row['status'],'consumer_node_id':loc['node_id'],'canonical_port_id':loc['port_id'],'consumer':loc,'actual_checked_ir_sha256':t['h'],'actual_revision':t['rev'],'actual_occurrence_status':'unknown','consumer_occurrences':[],'explicit_binding_sources':[dict(z,observed_loads=[],scope='declared_explicit_source_only_no_runtime_claim')for z in declared],'scope':SCOPE}
    if row['status']not in ('conflict','observed_match'):return base
    j=read(path/'source-journal.json');graph=read(path/'source-causal.json')
    need(canon(graph)==canon(ev.Evidence(j,t['ir']).report()),'E_EVIDENCE','exact independent typed causal evidence differs')
    if graph['status']!='verified_complete':return base
    run=j['journal_sha256'];events={z['seq']:z for z in j['actual']['trace']['events']}
    target_case=[c for c in target['cases'] if c['input_sha256']==args_hash];need(len(target_case)==1,'E_EVIDENCE','unique independent approved input occurrence case')
    tc=target_case[0];need(row['alignment']['target_sha256']==sha(target)and row['alignment']['case_id']==tc['id'],'E_PIN','exact independent approved target case differs')
    obs={z['occurrence']:z for z in row['alignment']['observations']};edges={(z['from'],z['to'],z['kind'])for z in tc['edges']}
    anchors=old.actual_anchor(t,path,row,loc);group={}
    for a in anchors:
        rel=a['relation'];key=(rel['from'],rel['to'],rel['kind']);need(key in edges,'E_EVIDENCE','positive actual relation not in independent target case')
        pe=rel['actual_port_evidence'];match=pe['evidence']['match_seq'];ls=a['actual_load_seq'];cs=a['actual_consumer_seq']
        o=origin(graph,events,match,ls,run);need(pe in graph['edges']and pe['from']==ls and pe['to']==cs,'E_EVIDENCE','exact actual consumption edge differs')
        consumer=occurrence(events,cs,run);need(consumer['kind']=='activation'and consumer['definition_id']==loc['target']and pe['evidence']['port_id']==loc['abi_name'],'E_EVIDENCE','exact actual target activation and ABI port')
        source_obs=obs[rel['from']];dest_obs=obs[rel['to']];need(dest_obs['actual_seq']==cs and source_obs['actual_seq'] in events,'E_EVIDENCE','exact independent occurrence selectors did not resolve')
        actual_seq=o['provider_return']['seq'] if rel['kind']=='typed_return_to_port'else match
        expect_seq=source_obs['actual_seq'];need((actual_seq==expect_seq)==(rel['status']=='observed_match'),'E_EVIDENCE','actual occurrence identity alignment differs')
        if rel['status']=='conflict':need(rel['actual_source_seq']==actual_seq and rel['expected_source_seq']==expect_seq,'E_EVIDENCE','actual conflicting occurrence witness differs')
        gr=group.setdefault((ls,cs),{'actual_consumer_activation':consumer,'actual_consumption_edge':pe,**o,'goal_relations':[]})
        gr['goal_relations'].append({'goal_from_occurrence_id':rel['from'],'goal_to_occurrence_id':rel['to'],'relation_kind':rel['kind'],'status':rel['status'],'expected_actual_occurrence':occurrence(events,expect_seq,run),'actual_source_occurrence':occurrence(events,actual_seq,run),'approved_observation_sha256':sha(source_obs['expected'])})
    if not group:return base
    need(len(group)<=16,'E_RESOURCE','bounded actual consumer occurrences per case')
    base.update(actual_occurrence_status='verified_complete_anchored',run_sha256=run,trace_total_events=graph['trace_total_events'],trace_omitted_events=graph['trace_omitted_events'],consumer_occurrences=list(group.values()),goal_case_id=tc['id'],goal_case_sha256=sha(tc),actual_result_sha256=sha(row['actual_value']))
    fn=next(z for z in t['ir']['functions']if z['id']==loc['owner']);loads_by_to={}
    for z in graph['edges']:
        if z['kind']=='matched_payload_load':loads_by_to.setdefault(z['to'],[]).append(z)
    # Report only ACTUAL earlier/same consumer-slot loads proven by existing
    # verifier, in that exact caller activation. No assumption of value now
    # residing in binding or of a future replacement's behavior.
    choices=[]
    for z in declared:
        rows=[]
        for (ls,cs),v in group.items():
            ctx=events[ls]['context']
            for e in events.values():
                if e['kind']!='typed_flow_instruction'or e['definition']!=loc['owner']or e['context']!=ctx or e['seq']>ls:continue
                ins=fn['code'][e['pc']]
                if ins['op']!='load'or ins['a']!=z['checked_slot']:continue
                hits=loads_by_to.get(e['seq'],[])
                if len(hits)!=1:continue
                hit=hits[0];need(hit['evidence']['slot']==z['checked_slot'],'E_EVIDENCE','actual matched payload load checked slot differs')
                rows.append({'consumer_activation_seq':cs,'observed_load':occurrence(events,e['seq'],run),**origin(graph,events,hit['evidence']['match_seq'],e['seq'],run)})
        choices.append({**z,'observed_loads':rows[:MAX_LOADS],'omitted_observed_load_count':max(0,len(rows)-MAX_LOADS),'scope':'actual_proven_payload_loads_in_selected_caller_context_only_not_current_binding_or_replacement_effect'if rows else'declared_explicit_source_no_proven_payload_load_for_selected_consumer_context_unknown'})
    base['explicit_binding_sources']=choices;return base

def put_index(root,key,token,manifest,rows):
    path=root/('connection-'+token+'.sqlite')
    def verify_existing():
        met=metrics()
        with ix.connect_ro(path) as db:
            need(canon(ix.verified(db,key,token,'connection-manifest','root',met))==canon(manifest),'E_CACHE','existing exact connection manifest differs')
            for i,z in rows.items():need(canon(ix.verified(db,key,token,'connection-case',i,met))==canon(z),'E_CACHE','existing exact connection case differs')
    if path.exists():verify_existing();return
    fd,tmp=tempfile.mkstemp(prefix='.connection-build-',suffix='.sqlite',dir=root);os.close(fd)
    try:
        with sqlite3.connect(tmp)as db:
            db.execute('CREATE TABLE records(kind TEXT NOT NULL,id TEXT NOT NULL,payload BLOB NOT NULL,mac TEXT NOT NULL,PRIMARY KEY(kind,id)) WITHOUT ROWID')
            for k,i,v in [('connection-manifest','root',manifest),*[('connection-case',i,z)for i,z in rows.items()]]:
                b=canon(v);need(len(b)<=MAX_CASE,'E_RESOURCE','bounded local goal context record');db.execute('INSERT INTO records VALUES(?,?,?,?)',(k,i,b,ix.signature(key,token,k,i,b)))
        with open(tmp,'rb')as f:os.fsync(f.fileno())
        try:os.link(tmp,path)
        except FileExistsError:verify_existing()
    finally:os.unlink(tmp)
def metrics():return {'authenticated_records':0,'authenticated_payload_bytes':0,'source_bytes_read':0,'goal_store_bytes_read':0,'semantic_full_scans':0,'actual_execution_count':0}
def select(root,key,token,pin,gpin,gid,input_sha,node,port,cli):
    need(ix.hexhash(token)and ix.hexhash(input_sha),'E_PIN','exact local cache and case input digests required')
    path=root/('connection-'+token+'.sqlite');need(path.exists(),'E_CACHE_MISS','exact selected immutable connection cache absent')
    m=metrics()
    with ix.connect_ro(path)as db:
        h=ix.verified(db,key,token,'connection-manifest','root',m)
        need(h['schema']==SCHEMA and h['index_id']==token and canon(h['program'])==canon(pin)and canon(h['engine_pins'])==canon(engine_pins(cli)),'E_STALE','exact accepted ProgramPin or observation engine differs')
        need(h['consumer_node_id']==node and h['canonical_port_id']==port and gid in h['case_directory'],'E_SCOPE','exact selected indexed consumer/goal case required')
        item=h['case_directory'][gid];need(canon(item['goal_pin'])==canon(gpin)and item['input_sha256']==input_sha,'E_PIN','exact independent approved GoalPin and case input required')
        z=ix.verified(db,key,token,'connection-case',gid,m);need(sha(z)==item['case_sha256']and canon(z['goal_pin'])==canon(gpin)and z['input_sha256']==input_sha and z['consumer_node_id']==node and z['canonical_port_id']==port,'E_CACHE','authenticated selected connection case differs')
    return h,z,m
def build(a,Workspace,exact_config,read_json,cli):
    req=read_json(a.request);rh=raw(a.request);old.exact(req,('schema','node_id','old_node_sha','allowed_binding_node_ids','allowed_input_port_ids','goals'))
    need(req['schema']==old.SCHEMA and rh==a.request_sha256 and 1<=a.trace_limit<=16384,'E_INPUT','exact existing bounded connection goal request')
    cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==old.PROFILE,'E_SCOPE','exact original control clipboard scope only')
    root=ix.cache_root(a.cache_dir,True);key=ix.keyfile(root,True);engine=engine_pins(cli)
    ws=Workspace(cfg,write=False);pin=ix.pincheck(read_json(a.pin))
    try:
        import standard_control_clipboard_project as cp
        import standard_direct_large as direct
        import standard_large_project as base
        need(raw(cp.__file__)==old.CONTROL and raw(direct.__file__)==flow.DIRECT_ADAPTER and raw(base.__file__)==flow.DIRECT_BASE_ADAPTER and raw(flow.__file__)==old.FLOW and type(ws.impl.profile)is cp.Profile and getattr(ws.impl.policy,'execution',None)is None,'E_ENGINE','exact original standard and observation engines required')
        snap=ws.read(pin,historical=a.historical);src=snap['source'];need(src['role_scope']==[]and src['types']=={},'E_SCOPE','ordinary exact source scope only')
        policy=ws.impl.policy.hash;need(policy==snap['approved_spec_sha'],'E_PIN','exact accepted original independent policy differs')
        ds=direct.canonical_defs(snap);reg=snap['relation_report']['identity_registry'];trace=Path(cli).resolve().parents[1]/'bind-v60-variant-observer/bind-core-typed-match-flow'
        need(raw(trace)==ev.CORE_VARIANT and raw(ws.impl.engine.core)==prior.FIXED,'E_ENGINE','exact actual and typed trace cores required')
        with tempfile.TemporaryDirectory(prefix='bind-connection-context-')as td:
            out=Path(td);views,pins=prior.goal_views(cli,req['goals'],out)
            t=flow.transport(ws,src,pin['revision'],flow.expected_wire(snap),out/'accepted',trace);need(t is not None,'E_SCOPE','exact accepted source/IR observation unsupported')
            linked=next(f['id']for f in t['ir']['functions']if f['index']==t['ir']['entry']);need(all(v['object']['root_def_id']==linked for v in views.values()),'E_SCOPE','independent approved goal root differs')
            loc=old.locator(ds,reg,req,t['ir']);loc['node_id']=req['node_id'];loc['node_sha256']=req['old_node_sha']
            fam=declared_choices(ds,reg,loc,old.family(ds,reg,req,loc),t['ir']);rows={}
            need(1<=len(req['goals'])<=8,'E_RESOURCE','bounded complete goal catalog')
            for g in req['goals']:
                p=out/g['id'];v,_=flow.actual(t,p,g['args'],views[g['id']]['object'],a.trace_limit)
                rows[g['id']]=case_card(t,p,v,loc,fam,g,pins[g['id']],views[g['id']]['object'])
            need(canon(ws.read(pin,historical=a.historical))==canon(snap)and raw(a.request)==rh and canon(prior.goal_views(cli,req['goals'])[1])==canon(pins)and canon(engine_pins(cli))==canon(engine),'E_STALE','accepted program or independently approved target changed during build')
        manifest={'schema':SCHEMA,'program':pin,'accepted_parent_snapshot_sha256':snap['parent'],'approved_policy_sha256':policy,'accepted_transport':t['receipt'],'request_sha256':rh,'engine_pins':engine,'consumer_node_id':loc['node_id'],'canonical_port_id':loc['port_id'],'trace_limit':a.trace_limit,'case_directory':{i:{'goal_pin':z['goal_pin'],'input_sha256':z['input_sha256'],'case_sha256':sha(z),'status':z['actual_occurrence_status']}for i,z in rows.items()},'scope':SCOPE}
        token=sha(manifest);manifest['index_id']=token;put_index(root,key,token,manifest,rows)
        return {'ok':True,'schema':SCHEMA,'index_id':token,'program':pin,'consumer_node_id':loc['node_id'],'canonical_port_id':loc['port_id'],'case_directory':manifest['case_directory'],'build_scope':'full_exact_accepted_source_IR_and_approved_goal_observation_executed_not_sparse_build','scope':SCOPE,'authorization_granted':False,'publication':'NOT_PUBLISHED'},0
    finally:ws.close()
def invoke(a,Workspace,exact_config,read_json,cli):
    if a.context_action=='build':return build(a,Workspace,exact_config,read_json,cli)
    need(4096<=a.max_bytes<=65536,'E_RESOURCE','bounded local context output')
    root=ix.cache_root(a.cache_dir,False);key=ix.keyfile(root,False)
    pin=ix.pincheck(ix.read_small(a.pin));gp=ix.read_small(a.goal_pin)
    h,z,m=select(root,key,a.index_id,pin,gp,a.goal_id,a.input_sha256,a.node_id,a.port_id,cli)
    result={'ok':True,'schema':SCHEMA,'program':pin,'index_id':a.index_id,'goal_pin':gp,'input_sha256':a.input_sha256,'consumer_node_id':a.node_id,'canonical_port_id':a.port_id,'metrics':m,'scope':SCOPE,'freshness':'exact_cached_program_and_goal_pins_only_current_heads_not_checked','authorization_granted':False,'publication':'NOT_PUBLISHED'}
    if a.context_action=='query':result['case']=z
    else:
        bp=ix.pincheck(ix.read_small(a.base_pin));bh,bz,bm=select(root,key,a.base_index_id,bp,gp,a.goal_id,a.input_sha256,a.node_id,a.port_id,cli)
        need(bp['store_id']==pin['store_id']and pin['revision']==bp['revision']+1 and h['accepted_parent_snapshot_sha256']==bp['snapshot_sha256'] and h['approved_policy_sha256']==bh['approved_policy_sha256'],'E_PIN','exact adjacent accepted same-store program and policy required')
        need(all(z['consumer'][k]==bz['consumer'][k]for k in ('owner','path','target','abi_name','port_id','node_id')),'E_SCOPE','same exact canonical consumer identity required')
        for k,v in bm.items():m[k]+=v
        # Each actual occurrence remains qualified by its own run; compare
        # by independently approved occurrence-role IDs, never raw seq/value.
        oldrel={};newrel={}
        for case,dst in ((bz,oldrel),(z,newrel)):
            for o in case['consumer_occurrences']:
                for r in o['goal_relations']:
                    k=(r['goal_from_occurrence_id'],r['goal_to_occurrence_id'],r['relation_kind']);need(k not in dst,'E_SCOPE','ambiguous multiple actual occurrences for same independently approved relation');dst[k]={'provider_return':o['provider_return'],'actual_consumer_activation':o['actual_consumer_activation'],'relation':r}
        changes=[]
        for k in sorted(set(oldrel)|set(newrel)):
            b=oldrel.get(k);v=newrel.get(k);changes.append({'independent_goal_relation_id':list(k),'before':b,'after':v,'status':'observed_relation_alignment_changed'if b and v and b['relation']['status']!=v['relation']['status']else'observed_same_alignment_separate_occurrences'if b and v else'unknown_one_side_unobserved'})
        result.update(base_program=bp,base_index_id=a.base_index_id,comparison=changes,before_consumer_reference=bz['consumer']['reference'],after_consumer_reference=z['consumer']['reference'],before_case_status=bz['actual_occurrence_status'],after_case_status=z['actual_occurrence_status'])
    need(len(canon(result))+1<=a.max_bytes,'E_BUDGET','bounded exact local context output');return result,0
