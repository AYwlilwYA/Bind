"""Read-only bounded reconciliation of closed-literal local edits.
Exact accepted history and original Project planner are authoritative.
No merge commits, inference, execution authority or persisted second graph.
"""
from __future__ import annotations
from flat_profile import need,pin,sha,canon,at,Error
import standard_direct_large as base
MAX_HISTORY=16

def closed_literal_expr(x,depth=0):
    # Conservative syntax admission, not a proof of semantic equivalence.
    # Checking and independent policy execution remain mandatory.
    need(depth<=8 and isinstance(x,dict),'E_SCOPE','bounded closed literal replacement')
    if x.get('op')=='const':
        need(base.up.leaf(x),'E_SCOPE','scalar literal only');return
    need(set(x)=={'op','name','args'} and x['op']=='prim' and x['name'] in ('add','sub','mul','eq','ne','lt','le','gt','ge','and','or','not','select') and isinstance(x['args'],list) and len(x['args'])<=3,'E_SCOPE','closed literal expression only; no binding inference, calls, effects or dynamic target')
    for a in x['args']:closed_literal_expr(a,depth+1)

def anchor(s,req):
    loc=base.tn.resolve(s['relation_report']['identity_registry'],req['node_id'])
    f=loc['definition_id'];d=base.canonical_defs(s)[f];v=at(d,loc['path'])
    need(loc['kind']=='expr' and v.get('op')=='const' and base.up.leaf(v) and sha(v)==req['old_node_sha'],'E_STALE','exact original literal anchor required')
    return {'definition_id':f,'definition_sha256':sha(d),'location':loc,'node_sha256':sha(v)}

def envelope(s):
    # Topology/declarations outside function bodies matter even for a closed literal.
    # Require exact package fields, types, role declarations and all stable signatures.
    import copy
    t=copy.deepcopy(s['source'])
    for d in base.defs_raw(t).values():d.pop('body',None)
    return sha(t)

def reconcile(ws,oldpin,newpin,req,token,max_bytes):
    need(ws.kind=='flat' and ws.c.get('edit_profile')==base.PROFILE and type(ws.impl.profile)is base.DirectProfile,'E_SCOPE','exact direct-large pure standard authority required')
    need(req.get('op')in ('standard_replace_node_v1','standard_replace_leaf_v1'),'E_UNSUPPORTED','only existing closed literal local expression operations')
    base.bn.exact(req,('op','node_id','old_node_sha','value'));closed_literal_expr(req['value'])
    need(type(max_bytes)is int and 4096<=max_bytes<=262144,'E_RESOURCE','bounded response budget')
    old=ws.read(oldpin,historical=True);cur=ws.read(newpin)
    need(oldpin['store_id']==newpin['store_id'] and type(oldpin['revision'])is int and type(newpin['revision'])is int and 0<newpin['revision']-oldpin['revision']<=MAX_HISTORY,'E_STALE','same StoreID and bounded newer history required')
    p=ws.impl.profile;oc,op,orr=p.plan(old,req);need(orr['preview_token']==token,'E_STALE','exact historical preview token differs')
    a=anchor(old,req);f=a['definition_id'];env=envelope(old);chain=[cur];v=cur
    while v['revision']>old['revision']:
        v=ws.impl.historical(old['store_id'],v['revision']-1,v['parent']);chain.append(v)
    need(pin(v)==oldpin,'E_STALE','exact accepted ancestry differs')
    h=[];prev=old
    for v in reversed(chain[:-1]):
        try:
            need(v['approved_spec_sha']==old['approved_spec_sha'] and v['engine_pins']==old['engine_pins'],'E_PIN','original policy and engine pins changed')
            need(envelope(v)==env,'E_CONFLICT','project non-body declarations changed')
            need(canon(anchor(v,req))==canon(a),'E_CONFLICT','selected owner or stable literal location changed')
        except Error as e:
            out={'ok':False,'code':'E_CONFLICT','source_error_code':e.code,'error':str(e),'conflict_program':pin(v),'base_program':oldpin,'current_program':newpin,'selected_anchor':a,'committed':False}
            need(len(canon(out))+1<=max_bytes,'E_BUDGET','bounded conflict response');return out,1
        before=base.canonical_defs(prev);now=base.canonical_defs(v);changed=sorted(k for k in before if sha(before[k])!=sha(now[k]))
        h.append({'program':pin(v),'changed_definitions':changed,'selected_owner_unchanged':True});prev=v
    nc,np,nrr=p.plan(cur,req)
    need(canon(base.defs_raw(oc)[f])==canon(base.defs_raw(nc)[f]),'E_DIFF','local planned owner differs')
    r=cur['relation_report']['identity_registry'];old_n=orr['change']['allocated_node_ids'];new_n=nrr['change']['allocated_node_ids'];accepted=set(r['live'])|set(r['retired'])
    need(not(accepted&set(new_n)),'E_DIFF','new provisional NodeID collides with accepted authority')
    ws.read(newpin)
    # The full preview contains a large identity registry; return its digest and
    # exact actual token, not all of the authoritative program.
    brief={k:v for k,v in nrr.items()if k!='identity_registry'}
    brief['identity_registry_sha256']=sha(nrr['identity_registry'])
    out={'ok':True,'status':'reproposed_checked_candidate_execution_pending','base_program':oldpin,'current_program':newpin,'historical_preview_token':token,'new_request':req,'new_preview':brief,'selected_anchor':a,'history_checks':h,'old_provisional_node_ids':old_n,'new_provisional_node_ids':new_n,'old_provisional_nodes_now_accepted':sorted(set(old_n)&accepted),'accepted_identity_rebound':False,'committed':False,'scope':'whole selected definition, exact declared project envelope and every intervening revision; closed literal replacement only; unrelated body changes may affect behavior, so fresh original full Gate and CAS required; not global equivalence or general automatic merge'}
    need(len(canon(out))+1<=max_bytes,'E_BUDGET','bounded response');return out,0
