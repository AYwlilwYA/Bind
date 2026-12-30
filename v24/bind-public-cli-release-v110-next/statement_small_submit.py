"""Read-only exact original statement proposal reconciliation on pure direct workbench.
No future order inference, no merge, no new permissions or published revision.
"""
from __future__ import annotations
from flat_profile import need,pin,sha,canon,Error
import standard_statement_project as st
import standard_direct_large as base
from standard_mother_small_submit import envelope
MAX_HISTORY=16

def facts(s,req):
    f,path,body,rows=st.block(s,req['block_id'])
    ids=[r['statement_id']for r in rows]
    # Entire selected block is intentionally an atomic optimistic read set.
    need(sha(body)==req['old_block_sha'],'E_CONFLICT','selected stable block contents changed; no automatic future ordering')
    if req['op']==st.OPS[0]:
        a,b=req['previous_statement_id'],req['next_statement_id']
        matches=[j for j in range(len(ids)+1)if (ids[j-1]if j else None)==a and (ids[j]if j<len(ids)else None)==b]
        need(len(matches)==1,'E_CONFLICT','selected stable neighbor identities no longer adjacent')
        index=matches[0];selected=None
    else:
        i=req['statement_node_id'];need(i in ids,'E_CONFLICT','selected statement no longer in old block')
        index=ids.index(i);selected=rows[index];need(selected['statement_sha256']==req['old_statement_sha'],'E_CONFLICT','selected statement fingerprint changed')
    return {'definition_id':f,'definition_sha256':sha(base.canonical_defs(s)[f]),'owner_identity_registry_sha256':sha({i:v for i,v in s['relation_report']['identity_registry']['live'].items()if v['definition_id']==f}),'block_id':req['block_id'],'block_path':list(path),'block_sha256':sha(body),'ordered_statements':rows,'index':index,'previous_statement_id':ids[index-1]if index else None,'next_statement_id':ids[index]if req['op']==st.OPS[0]and index<len(ids)else ids[index+1]if req['op']==st.OPS[1]and index+1<len(ids)else None,'selected_statement':selected}

def reconcile(ws,oldpin,newpin,req,token,max_bytes):
    need(ws.kind=='flat'and ws.c.get('edit_profile')==st.PROFILE and type(ws.impl.profile)is st.Profile,'E_SCOPE','exact explicitly enabled stable statement authority required')
    need(req.get('op')in st.OPS,'E_UNSUPPORTED','explicit stable statement insertion/deletion only')
    need(type(max_bytes)is int and 4096<=max_bytes<=262144,'E_RESOURCE','bounded statement reproposal output')
    old=ws.read(oldpin,historical=True);cur=ws.read(newpin)
    need(oldpin['store_id']==newpin['store_id']and type(oldpin['revision'])is int and type(newpin['revision'])is int and 0<newpin['revision']-oldpin['revision']<=MAX_HISTORY,'E_STALE','same StoreID and exact bounded accepted history required')
    p=ws.impl.profile;oc,_,op=p.plan(old,req);need(op['preview_token']==token,'E_STALE','exact historical statement preview token differs')
    anchor=facts(old,req);f=anchor['definition_id'];env=envelope(old);chain=[cur];v=cur
    while v['revision']>old['revision']:
        v=ws.impl.historical(old['store_id'],v['revision']-1,v['parent']);chain.append(v)
    need(pin(v)==oldpin,'E_STALE','exact accepted ancestry differs')
    h=[];prev=old
    for v in reversed(chain[:-1]):
        try:
            need(v['approved_spec_sha']==old['approved_spec_sha']and v['engine_pins']==old['engine_pins'],'E_PIN','original policy or engine pins changed')
            need(envelope(v)==env,'E_CONFLICT','project declaration envelope changed')
            a=facts(v,req)
            need(canon(a)==canon(anchor),'E_CONFLICT','selected stable whole owner/block/neighbor facts changed')
        except Error as e:
            out={'ok':False,'code':'E_CONFLICT','source_error_code':e.code,'error':str(e),'conflict_program':pin(v),'base_program':oldpin,'current_program':newpin,'selected_anchor':anchor,'committed':False}
            need(len(canon(out))+1<=max_bytes,'E_BUDGET','bounded exact conflict output');return out,1
        a=base.canonical_defs(prev);b=base.canonical_defs(v);changed=sorted(k for k in a if sha(a[k])!=sha(b[k]))
        h.append({'program':pin(v),'changed_definitions':changed,'stable_owner_block_and_neighbors_unchanged':True})
        prev=v
    nc,_,np=p.plan(cur,req)
    need(canon(base.defs_raw(oc)[f])==canon(base.defs_raw(nc)[f]),'E_DIFF','reproposed exact local owner behavior source differs')
    a=op['change'];b=np['change']
    need(a['retired_node_ids']==b['retired_node_ids'] and a['shifted_node_ids']==b['shifted_node_ids'],'E_DIFF','existing retired/moved stable identities differ')
    r=cur['relation_report']['identity_registry'];accepted=set(r['live'])|set(r['retired']);old_n=a['allocated_node_ids'];new_n=b['allocated_node_ids']
    need(not(accepted&set(new_n)),'E_DIFF','new provisional statement IDs collide with accepted authority')
    ws.read(newpin)
    short={k:v for k,v in np.items()if k!='identity_registry'};short['identity_registry_sha256']=sha(np['identity_registry'])
    out={'ok':True,'status':'reproposed_checked_candidate_execution_pending','base_program':oldpin,'current_program':newpin,'historical_preview_token':token,'selected_anchor':anchor,'new_request':req,'new_preview':short,'history_checks':h,'old_provisional_node_ids':old_n,'new_provisional_node_ids':new_n,'old_provisional_nodes_now_accepted':sorted(set(old_n)&accepted),'retired_node_ids':b['retired_node_ids'],'shifted_node_ids':b['shifted_node_ids'],'accepted_identity_rebound':False,'committed':False,'scope':'same whole definition plus exact stable block, neighbors and declaration envelope at every intervening revision; shared owner or adjacency change refused; unrelated code can change behavior; fresh original Gate and CAS required; no global equivalence, no future order inference'}
    need(len(canon(out))+1<=max_bytes,'E_BUDGET','bounded exact reproposal output');return out,0
