"""Explicit checked re-proposal for a distinct, unchanged stable owner.

Authenticated accepted history is a read-set witness, not permission or
semantic equivalence. The actual current authority makes the new preview.
No old preview token is accepted, no source or approval is ever published.
"""
from flat_profile import need,sha,canon,at
import standard_graph_move as gm
import standard_direct_large as dl
import statement_history_index as sh
import statement_small_submit as st
from standard_mother_small_submit import envelope
import graph_index_v34 as ix

EXPR=('standard_replace_node_v1','standard_replace_leaf_v1')

def expr_anchor(rd,req):
    q=req['node_id']
    need(rd.node_state(q)=='live' and rd.has('node-meta',q),'E_CONFLICT','stable expression no longer live')
    z=rd.get('node-meta',q)['node'];f=z['definition_id']
    need(z['kind']=='expr' and z['node_sha']==req['old_node_sha'],'E_CONFLICT','exact old expression has changed')
    need(rd.has('statement-owner',f),'E_CACHE','exact selected owner registry absent')
    p=sh.proof(rd)
    return {'definition_id':f,'definition_sha256':p['definition_fingerprints'][f],
            'owner_identity_registry_sha256':rd.get('statement-owner',f)['owner_identity_registry_sha256'],
            'node_id':q,'path':z['path'],'node_sha256':z['node_sha']}

def anchor(rd,req):
    if req['op'] in EXPR:return expr_anchor(rd,req)
    a,_,why=sh.anchor(rd,req)
    need(a is not None and not why,'E_CONFLICT','explicit stable block/neighbor/statement anchors changed')
    return a

def current_anchor(s,req):
    if req['op'] not in EXPR:return st.facts(s,req)
    registry=s['relation_report']['identity_registry'];q=req['node_id']
    need(q in registry['live'],'E_CONFLICT','selected expression not live')
    z=registry['live'][q];f=z['definition_id'];d=dl.canonical_defs(s)[f]
    need(z['kind']=='expr' and sha(at(d,z['path']))==req['old_node_sha'],'E_CONFLICT','current exact old expression differs')
    return {'definition_id':f,'definition_sha256':sha(d),'owner_identity_registry_sha256':sha({i:v for i,v in registry['live'].items()if v['definition_id']==f}),
            'node_id':q,'path':z['path'],'node_sha256':req['old_node_sha']}

def request_admit(req):
    need(isinstance(req,dict) and req.get('op') in (*EXPR,sh.INSERT,sh.DELETE),'E_SCOPE','existing stable expression/statement operations only')
    if req['op'] in EXPR:
        need(set(req)=={'op','node_id','old_node_sha','value'} and ix.node_serial(req['node_id'])is not None and req['node_id'][0]=='N' and ix.hexhash(req['old_node_sha']) and isinstance(req['value'],dict) and len(canon(req['value']))<=32768,'E_QUERY','explicit bounded expression replacement only')
    else:sh.request_anchor(req,ix.node_serial)
    return req

def compact_actual(s,req,profile,program):
    candidate,_,pv=profile.plan(s,req)
    need(pv['program']==program and pv['request']==req and pv['candidate_source_sha256']==sha(candidate) and pv['runtime_cases']=='not_run_in_preview','E_PIN','actual original planner receipt differs')
    r=s['relation_report']['identity_registry'];allocated=pv['change'].get('allocated_node_ids',[])
    need(not((set(r['live'])|set(r['retired']))&set(allocated)),'E_DIFF','fresh provisional allocation collides with accepted identity')
    need(type(pv['approval_impact'].get('pending_approval'))is bool and pv['editor_profile']==gm.PROFILE,'E_PIN','original planner approval/profile must be explicit')
    brief={k:pv[k] for k in ('preview_token','candidate_source_sha256','candidate_revision','checked_receipt_sha256','approved_spec_sha256','status','runtime_cases','editor_profile')}
    brief['approval_impact']={'pending_approval':pv['approval_impact']['pending_approval']}
    # Existing UI needs the exact operation/identity facts, not the entire
    # accepted registry or an independently invented expression. Bound only
    # known operation proof arrays; leave precise counts and hashes.
    raw=pv['change']
    names=('operation','node_id','block_id','definition_id','index','preserved_node_identity','inserted_statement_id','removed_statement_id','old_statement_sha256','new_statement_sha256','new_node_count','old_node_count','unaffected_identities_preserved','unrelated_statement_order_preserved')
    change={k:raw[k]for k in names if k in raw}
    for k in ('allocated_node_ids','retired_node_ids','shifted_node_ids'):
        if k not in raw:continue
        v=raw[k];need(isinstance(v,list),'E_PIN','original actual identity change list required')
        change[k]=v[:64];change[k+'_count']=len(v);change[k+'_omitted']=max(0,len(v)-64);change[k+'_sha256']=sha(v)
    brief['change']=change
    brief['identity_registry_sha256']=sha(pv['identity_registry'])
    brief['allocation_count']=len(allocated);brief['allocation_sha256']=sha(allocated)
    brief['allocation_prefix']=allocated[:64]
    return brief

def compact_preview(ws,program,req,max_bytes):
    # Initial explicit request at exactly the currently accepted Pin; no historical claim.
    need(ws.kind=='flat' and ws.c.get('edit_profile')==gm.PROFILE and type(ws.impl.profile)is gm.Profile,'E_SCOPE','exact ordinary Graph-move authority only')
    need(type(max_bytes)is int and 4096<=max_bytes<=65536,'E_RESOURCE','bounded response')
    program=ix.pincheck(program);request_admit(req)
    s=ws.read(program)
    need(not s['source']['role_scope'] and not s['source']['types'],'E_SCOPE','ordinary role-free graph proposal only')
    a=current_anchor(s,req);brief=compact_actual(s,req,ws.impl.profile,program)
    result={'ok':True,'status':'fresh_checked_proposal_execution_pending','program':program,'current_program':program,'base_program':program,'request':req,'new_preview':brief,'owner':a['definition_id'],'owner_sha256':a['definition_sha256'],'owner_identity_registry_sha256':a['owner_identity_registry_sha256'],'changed_definitions':[],
            'current_original_authority_full_read':True,'scope':'exact current original authority, original planner only; actual business Gate pending','authorization_granted':False,'committed':False}
    need(len(canon(result))+1<=max_bytes,'E_BUDGET','bounded actual preview response')
    return result,0

def reconcile(ws,old,new,req,cache,max_bytes):
    need(ws.kind=='flat' and ws.c.get('edit_profile')==gm.PROFILE and type(ws.impl.profile)is gm.Profile,'E_SCOPE','exact ordinary Graph-move authority only')
    need(type(max_bytes)is int and 4096<=max_bytes<=65536,'E_RESOURCE','bounded response')
    old=ix.pincheck(old);new=ix.pincheck(new)
    need(old['store_id']==new['store_id']==ws.c['store_id'] and old['source_schema']==new['source_schema'] and type(old['revision'])is int and old['revision']+1==new['revision'],'E_PIN','adjacent exact same-store accepted ProgramPins required')
    request_admit(req)
    root=ix.cache_root(cache,False);key=ix.keyfile(root,False)
    metrics={k:0 for k in ('authenticated_records','authenticated_payload_bytes','source_bytes_read','semantic_full_scans','cache_files_opened','chain_depth','direct_record_reads','inherited_record_reads')}
    readers=[]
    try:
        for p in (old,new):readers.append(ix.IndexReader(root,key,p,metrics))
        b,a=readers;bp,ap=sh.proof(b),sh.proof(a)
        need(bp['profile']==ap['profile']==gm.PROFILE and ap['accepted_parent_snapshot_sha256']==old['snapshot_sha256'],'E_PIN','exact original profile and accepted parent required')
        need(all(bp[k]==ap[k] for k in ('approved_spec_sha256','original_engine_pins_sha256','declared_project_envelope_sha256')),'E_CONFLICT','policy, engine or non-body declaration envelope changed')
        x,y=anchor(b,req),anchor(a,req)
        need(canon(x)==canon(y),'E_CONFLICT','whole owner or stable identity registry changed; no automatic merge')
        before,after=bp['definition_fingerprints'],ap['definition_fingerprints']
        need(set(before)==set(after)==a.ids==b.ids,'E_CACHE','exact definition directory mismatch')
        changed=sorted(f for f in before if before[f]!=after[f])
    finally:
        for r in readers:r.close()
    # Read the authoritative current snapshot once, verifying policy/engine,
    # identity and full original snapshot by the real existing Workspace.
    s=ws.read(new)
    need(not s["source"]["role_scope"] and not s["source"]["types"],"E_SCOPE","ordinary role-free graph re-proposal only")
    need(s['parent']==old['snapshot_sha256'] and s['approved_spec_sha']==ap['approved_spec_sha256'] and sha(s['engine_pins'])==ap['original_engine_pins_sha256'] and envelope(s)==ap['declared_project_envelope_sha256'],'E_PIN','actual current authority and authenticated evidence differ')
    need(canon(current_anchor(s,req))==canon(y),'E_CONFLICT','actual current owner/anchor differs from authenticated read-set')
    brief=compact_actual(s,req,ws.impl.profile,new)
    out={'ok':True,'status':'fresh_checked_proposal_execution_pending','base_program':old,'current_program':new,'request':req,'new_preview':brief,
         'owner':y['definition_id'],'owner_sha256':y['definition_sha256'],'owner_identity_registry_sha256':y['owner_identity_registry_sha256'],
         'changed_definitions':changed[:32],'changed_definitions_omitted':max(0,len(changed)-32),'changed_definitions_sha256':sha(changed),
         'authenticated_history_metrics':metrics,'current_original_authority_full_read':True,
         'scope':'explicit adjacent exact history; whole unchanged owner and stable anchors; original current planner; not equivalence or old preview authentication',
         'freshness':'current exact pin observed before planning; normal complete Gate and CAS required for explicit publication',
         'authorization_granted':False,'committed':False}
    need(len(canon(out))+1<=max_bytes,'E_BUDGET','bounded exact re-proposal response')
    return out,0
