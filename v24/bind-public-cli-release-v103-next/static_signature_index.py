"""Exact ordinary static PortID lifecycle observations from accepted snapshots.

Derived only; no candidate edits, bindings guessed, dynamic targets or approval.
"""
from query_object_view import need,canon,sha,at
PROFILE='standard-0.1-workbench-direct-signature-lifecycle'
MOVE='standard-0.1-workbench-direct-graph-move'
from multi_entry_history_index import PROFILE as MULTI_EDIT, transition as root_transition
PROFILES=(PROFILE,MOVE,MULTI_EDIT)
SCOPE='exact_accepted_static_PortID_lifecycle_and_ordered_source_edges_not_runtime_or_authorization'
RELATIONS=('static-port-retirement','static-port-addition')
RECORDS={RELATIONS[0]:'static_retirement_records',RELATIONS[1]:'static_addition_records'}
def project(snapshot,registry,defs,info,evidence,profile=PROFILE):
    need(profile in (PROFILE,MOVE,MULTI_EDIT),'E_SCOPE','exact signature or graph-move inherited authority only')
    if profile==MULTI_EDIT:need(not snapshot['source']['role_scope'],'E_SCOPE','ordinary V75 signature history only')
    import standard_signature_lifecycle as original
    h=original.history(snapshot);need(h['schema']==original.AUDIT,'E_PIN','exact original static port retirement schema')
    live=registry['live'];ret=set(registry['retired']);ports=info['port_history_records']
    byloc={(z['definition_id'],tuple(z['path'])):i for i,z in live.items()}
    def actual(i):
        z=live[i];return z,at(defs[z['definition_id']],z['path'])
    def actual_call(i,f):
        z,v=actual(i);need(z['kind']=='expr' and v['op']=='call' and v['target']==f,'E_PIN','exact current static call and owner');order=[e['port_id']for e in v['args']];ids=[byloc[z['definition_id'],tuple(z['path'])+('args',j,'value')]for j in range(len(order))]
        return z,v,order,ids
    retire={};added={}
    for pid,a in sorted(h['items'].items()):
        need(pid in ports and ports[pid]['card']['status']=='retired' and a['port_id']==pid and set(a['retired_node_ids'])<=ret and set(a['retired_node_ids'])=={z['argument_node_id']for z in a['sites']},'E_PIN','exact original retired PortID/argument identities')
        rows=[];f=a['definition_id'];seen=set()
        for z in a['sites']:
            i=z['call_node_id'];j=z['removed_evaluation_index'];order=z['old_ordered_port_ids'];surv=z['surviving_ordered_port_ids'];need(i not in seen and z['removed_port_id']==pid and order[j]==pid and order[:j]+order[j+1:]==surv and len(surv)==len(z['surviving_argument_node_ids']) and sha(z['argument_value'])==z['old_argument_sha'],'E_PIN','exact original static argument retirement facts');seen.add(i)
            row={'kind':'retired_static_call_argument',**z}
            if a['retired_revision']==snapshot['revision']:
                zz,v,oo,ids=actual_call(i,f);need(zz['definition_id']==z['owner'] and oo==surv and ids==z['surviving_argument_node_ids'],'E_PIN','exact accepted retirement surviving call order/identities')
                row.update(accepted_call_path=zz['path'],accepted_call_sha256=sha(v),accepted_surviving_argument_paths=[zz['path']+['args',k,'value']for k in range(len(oo))])
            rows.append(row)
        for b in a['body_replacements']:
            need(sha(b['value'])==b['new_node_sha'],'E_PIN','exact original explicit body replacement hash')
            if a['retired_revision']==snapshot['revision']:
                z,v=actual(b['node_id']);need(z['definition_id']==f and sha(v)==b['new_node_sha'],'E_PIN','same accepted body leaf replacement')
            rows.append({'kind':'retired_port_body_reference_replacement',**b})
        card={k:v for k,v in a.items()if k not in ('sites','body_replacements')};card.update(original_audit_sha256=sha(a),site_count=len(a['sites']),body_replacement_count=len(a['body_replacements']),scope=SCOPE,accepted_target_call_facts='actual_at_selected_retirement_pin'if a['retired_revision']==snapshot['revision']else'unavailable_select_exact_retirement_pin_not_reconstructed')
        retire[pid]={'card':card,'rows':rows}
    rep=snapshot['relation_report'];ch=rep.get('change',{});req=rep.get('request',{})
    if req.get('op')=='standard_signature_add_v1':
        need(ch['operation']=='signature_add' and ch['inverse_source_exact'] is True,'E_PIN','exact accepted static signature addition')
        pid=ch['field_or_port_identity'];d=req['design'];f=d['definition_id'];card=ports[pid]['card'];need(card['status']=='live'and card['definition_id']==f and card['display_index']==d['display_index'] and canon(card['declaration_or_tombstone']['type'])==canon(d['type']),'E_PIN','exact newly accepted static PortID declaration')
        bindings={z['call_node_id']:z for z in req['bindings']};need(len(bindings)==len(req['bindings']) and set(bindings)==set(ch['affected_calls']),'E_PIN','exact accepted all-call binding authorization')
        rows=[];new=set()
        for i,b in bindings.items():
            z,v,order,ids=actual_call(i,f);need(order[-1]==pid and sha(v['args'][-1]['value'])==sha(b['value']),'E_PIN','exact accepted appended static evaluation edge and explicit binding')
            new.add(ids[-1]);rows.append({'kind':'added_static_call_argument','call_node_id':i,'owner':z['definition_id'],'old_call_sha256':b['old_node_sha'],'accepted_call_sha256':sha(v),'accepted_call_path':z['path'],'accepted_ordered_port_ids':order,'accepted_argument_node_ids':ids,'argument_node_id':ids[-1],'argument_value_sha256':sha(b['value']),'accepted_evaluation_index':len(order)-1})
        need(new==set(ch['allocated_node_ids']),'E_PIN','exact original newly allocated argument IDs')
        if d.get('body_leaf_id'):
            z,v=actual(d['body_leaf_id']);need(z['definition_id']==f and v=={'op':'ref','id':pid},'E_PIN','exact same accepted body leaf uses new port')
            rows.append({'kind':'added_port_body_reference','node_id':d['body_leaf_id'],'old_node_sha':d['old_body_leaf_sha'],'new_node_sha':sha(v),'accepted_path':z['path']})
        added[pid]={'card':{'port_id':pid,'definition_id':f,'added_revision':snapshot['revision'],'old_definition_sha256':d['expected_definition_sha'],'original_change_sha256':sha(ch),'original_request_sha256':sha(req),'allocated_node_ids':ch['allocated_node_ids'],'site_count':len(bindings),'body_reference_count':sum(z['kind']=='added_port_body_reference'for z in rows),'accepted_port_declaration':card,'scope':SCOPE,'availability':'exact_accepted_addition_snapshot_only'},'rows':rows}
    proof={'profile':profile,'retirement_history_sha256':sha(h),'retired_port_count':len(retire),'accepted_addition_count':len(added),'scope':SCOPE}
    evidence['static_signature_history']=proof;return {'static_signature_projection':proof,'static_retirement_records':retire,'static_addition_records':added}
def proof(rd):
    p=rd.m.get('static_signature_projection');need(rd.m.get('admission')=='exact_accepted_snapshot_original_authority_read' and (rd.m.get('node_registry')or{}).get('profile')in PROFILES and isinstance(p,dict) and p['profile']==rd.m['node_registry']['profile'],'E_SCOPE','exact accepted static-signature lifecycle index required');return p
def read(rd,rel,pid):
    proof(rd);need(isinstance(pid,str)and pid.startswith('port:'),'E_QUERY','exact static PortID required')
    need(rd.has(rel,pid),'E_NOT_FOUND','exact original static signature event absent at selected pin')
    x=rd.get(rel,pid);need(x['card']['port_id']==pid,'E_CACHE','exact selected original PortID record differs');return x['card'],x['rows']
def port(rd,pid,allow_absent=False):
    if not rd.has('port-history-card',pid):
        need(allow_absent,'E_NOT_FOUND','exact PortID absent');return {'port_id':pid,'status':'absent_from_exact_registry_not_retirement'},[]
    x=rd.get('port-history-card',pid);need(x['card']['port_id']==pid and x['card']['kind']=='static_port','E_SCOPE','exact ordinary static PortID required');return x['card'],x['rows']
def node(rd,id):
    st=rd.node_state(id)
    if st!='live':return {'node_id':id,'status':'retired'if st=='retired'else'absent_from_exact_registry_not_retirement'}
    z=rd.get('node-meta',id)['node'];return {'node_id':id,'status':'live','definition_id':z['definition_id'],'path':z['path'],'kind':z['kind'],'node_sha256':z['node_sha']}
def call(rd,id,f):
    z=node(rd,id);need(z['status']=='live','E_PIN','exact stable call identity live')
    fact=rd.get('node-meta',id)['call_facts'];need(fact['relation']=='call'and fact['target_definition_id']==f,'E_PIN','exact stable static call target')
    order=fact['ordered_port_ids'];e=fact['stable_call']['evaluation_edges'];need([v['port_identity']for v in e]==order,'E_CACHE','exact ordered PortID posting differs')
    args=[]
    for j,v in enumerate(e):
        n=node(rd,v['argument_node_id']);need(v['evaluation_index']==j and n['status']=='live' and n['definition_id']==z['definition_id'] and n['path']==z['path']+['args',j,'value'],'E_CACHE','exact argument NodeID locator differs');args.append(n)
    return z,order,args
def compare_readers(readers,base,current,pid,cap,metrics,serial):
    need(len(readers)==2,'E_SCOPE','select one exact adjacent signature transition; each event is independently bounded')
    b,a=readers;proof(b);proof(a)
    bc,br=port(b,pid,True);ac,ar=port(a,pid,True)
    add=bc['status']=='absent_from_exact_registry_not_retirement'and ac['status']=='live';delete=bc['status']=='live'and ac['status']=='retired'
    need(add or delete,'E_NOT_FOUND','no explicit accepted add/retire for this PortID at selected adjacent pins')
    rel=RELATIONS[1]if add else RELATIONS[0];card,rows=read(a,rel,pid);f=card['definition_id']
    need((card['added_revision']if add else card['retired_revision'])==a.pin['revision'] and (ac if add else bc)['definition_id']==f,'E_PIN','actual adjacent original lifecycle event')
    d=b.get('definition-history-card',f);need(d['canonical_definition_sha256']==card['old_definition_sha256'],'E_PIN','exact original old owning definition fingerprint differs')
    refs=ar if add else br;sites=[z for z in refs if z['kind']=='static_call_argument'];events=[z for z in rows if z['kind'] in ('added_static_call_argument','retired_static_call_argument')];need({z['consumer_node_id']for z in sites}=={z['call_node_id']for z in events},'E_PIN','exact original all-call PortID coverage')
    out=[];bod=[]
    for r in events:
        i=r['call_node_id'];old,bo,ba=call(b,i,f);new,ao,aa=call(a,i,f)
        need(old['definition_id']==new['definition_id']==r['owner'],'E_PIN','exact same stable call owner')
        if add:
            need(ao==bo+[pid] and old['node_sha256']==r['old_call_sha256'] and new['node_sha256']==r['accepted_call_sha256'] and ao==r['accepted_ordered_port_ids'] and [z['node_id']for z in aa]==r['accepted_argument_node_ids'],'E_PIN','actual added edge and retained order')
            removed=None;fresh=aa[-1];before_arg=node(b,fresh['node_id']);need(fresh['node_id']==r['argument_node_id'] and fresh['node_sha256']==r['argument_value_sha256'] and before_arg['status']=='absent_from_exact_registry_not_retirement','E_PIN','actual freshly allocated argument identity');kept=aa[:-1];prior=ba
        else:
            j=r['removed_evaluation_index'];need(bo==r['old_ordered_port_ids'] and bo[j]==pid and ao==r['surviving_ordered_port_ids'] and [z['node_id']for z in aa]==r['surviving_argument_node_ids'] and old['node_sha256']==r['old_node_sha'] and old['path']==r['path'] and new['node_sha256']==r['accepted_call_sha256'],'E_PIN','actual original retired edge source/order')
            removed=ba[j];fresh=None;after_arg=node(a,removed['node_id']);need(removed['node_id']==r['argument_node_id']and removed['node_sha256']==r['old_argument_sha']and after_arg['status']=='retired','E_PIN','actual explicit argument NodeID tombstone');prior=ba[:j]+ba[j+1:];kept=aa
        survivors=[]
        need([n['node_id']for n in prior]==[n['node_id']for n in kept],'E_PIN','actual existing argument identities preserved')
        for u,v in zip(prior,kept):
            survivors.append({'node_id':u['node_id'],'before_path':u['path'],'after_path':v['path'],'before_sha256':u['node_sha256'],'after_sha256':v['node_sha256']})
        out.append({'call_node_id':i,'owner':r['owner'],'before_call_sha256':old['node_sha256'],'after_call_sha256':new['node_sha256'],'before_call_path':old['path'],'after_call_path':new['path'],'before_ordered_port_ids':bo,'after_ordered_port_ids':ao,'argument_before':before_arg if add else removed,'argument_after':fresh if add else after_arg,'surviving_arguments':survivors,'retained_relative_evaluation_order_preserved':True})
    for r in rows:
        if r['kind'] not in ('added_port_body_reference','retired_port_body_reference_replacement'):continue
        u=node(b,r['node_id']);v=node(a,r['node_id']);need(u['status']==v['status']=='live'and u['definition_id']==v['definition_id']==f and u['node_sha256']==r['old_node_sha']and v['node_sha256']==r['new_node_sha'],'E_PIN','same exact replaced body NodeID before/after');bod.append({'before':u,'after':v})
    result={'ok':True,'schema':'bind-authenticated-static-signature-history-v1','base_program':base,'current_program':current,'selected_port_id':pid,'definition_id':f,'operation':'added_static_port'if add else'explicit_retired_static_port','before_port':bc,'after_port':ac,'original_event_card':card,'actual_call_changes':out,'body_reference_changes':bod,'metrics':metrics,'scope':SCOPE,'authorization_granted':False,'committed':False,'freshness':'exact_adjacent_cached_pins_only_current_head_not_checked'}
    if b.m['node_registry']['profile']==MULTI_EDIT:result['multi_root_gate_transition']=root_transition(b,a,ordinary=True)
    need(len(canon(result))+1<=cap,'E_BUDGET','bounded exact selected static signature receipt; use paginated original event query');return result
