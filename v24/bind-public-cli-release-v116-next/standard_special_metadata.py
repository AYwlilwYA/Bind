"""Existing accepted declared-callable/closed-scope and atomic source facts.

No runtime dispatch, causal relation, authorization, or duplicate authority.
Only derived exact metadata from the original verified canonical source/Gate.
"""
from collections import defaultdict
from query_object_view import need,canon,sha,at
CALLABLE='standard-0.1-workbench-direct-callable'
CLOSED='standard-0.1-workbench-direct-callable-closed'
ATOMIC='standard-0.1-workbench-direct-atomic'
RESULT='standard-0.1-workbench-direct-callable-result'
CLOSED_RESULT='standard-0.1-workbench-direct-callable-result-closed'
LIFECYCLE='standard-0.1-workbench-direct-callable-result-lifecycle'
PORT_LIFECYCLE='standard-0.1-workbench-direct-callable-result-port-lifecycle'
CALLABLE_PROFILES=(CALLABLE,CLOSED,RESULT,CLOSED_RESULT,LIFECYCLE,PORT_LIFECYCLE)
RESULT_PROFILES=(RESULT,CLOSED_RESULT,LIFECYCLE,PORT_LIFECYCLE)

def callable_projection(source,snapshot,dp,orig,defs,registry,profile):
    if profile not in CALLABLE_PROFILES:return None
    has_result=profile in RESULT_PROFILES
    declarations=dp.ci.declared(source,encoded=True)
    proof=snapshot['gate'].get('closed_callable_proof')
    scope=snapshot['gate'].get('closed_callable_scope_sha256')
    need((profile in (CLOSED,CLOSED_RESULT,LIFECYCLE,PORT_LIFECYCLE))==(proof is not None and scope is not None),'E_PIN','exact closed callable scope/proof presence differs')
    owners={d['interface_id']:i for i,(_,d)in declarations.items()}
    cards={};sites=defaultdict(list);reverse=defaultdict(list);possible={}
    if proof:
        need(proof['schema']=='bind.closed-callable-target-proof-v1'and set(proof['interface_targets'])<=set(owners)and set(proof['reachable_definitions'])<=set(defs),'E_PIN','actual original closed callable proof directory differs')
        for q in proof['invocations']:
            k=(q['owner'],tuple(q['path']))
            need(k not in possible and q['interface_id']in owners and q['targets']==proof['interface_targets'][q['interface_id']]and set(q['targets'])<=set(proof['reachable_definitions']),'E_PIN','exact original closed possible invocation scope differs')
            possible[k]=q
        need(all(a in declarations and b in declarations for a,b in proof['forwarding_edges']),'E_PIN','exact declared forwarding owner identities')
    for i,(f,d)in declarations.items():
        card={'owner_port_id':i,'definition_id':f,'interface_id':d['interface_id'],'interface':d,'canonical_interface_sha256':sha(d),'source_path':orig[f]['path']+['ports',i,'type','closure'],'scope':'declared_callable_interface_not_concrete_dispatch'}
        if has_result:
            if i.startswith('return:'):
                need(i==dp.ci.result_owner(f) and defs[f]['returns']['closure']==d,'E_PIN','exact result owner declaration')
                del card['owner_port_id']
                card.update(owner_id=i,owner_kind='declared_return',owner_return_def_id=f,source_path=orig[f]['path']+['returns','closure'])
            else:card.update(owner_id=i,owner_kind='declared_input')
        if proof:
            v=proof['interface_targets'].get(d['interface_id'])
            if v is not None:
                card['closed_possible_targets']=v;card['closed_scope_sha256']=scope
                card['closed_scope']='stored_original_checked_finite_possible_targets_not_runtime_dispatch'
                card['forwarded_from_owner_ports']=[a for a,b in proof['forwarding_edges']if b==i]
                card['forwarded_to_owner_ports']=[b for a,b in proof['forwarding_edges']if a==i]
                if has_result:
                    card['forwarded_from_owner_ids']=card['forwarded_from_owner_ports']
                    card['forwarded_to_owner_ids']=card['forwarded_to_owner_ports']
                    # Old *_ports keys were valid only for input owners.
                    del card['forwarded_from_owner_ports'];del card['forwarded_to_owner_ports']
            else:card['closed_scope']='outside_original_checked_reachable_scope_unknown'
        cards[i]=card
    if has_result and proof:
        # Attach real canonical source coordinates to existing proved owner
        # pairs. The proof decides which pairs are admitted. This is not an
        # independently inferred target set and cannot extend its scope.
        checked_pairs={tuple(a)for a in proof['forwarding_edges']};seen_pairs=set()
        reachable=set(proof['reachable_definitions'])
        locators={(v['definition_id'],tuple(v['path'])):n for n,v in registry['live'].items()}
        witness=defaultdict(list)
        def attach(f,p,source,recipient,consumer):
            if source.get('op') not in ('call','ref'):return
            src=dp.ci.interface_of(source,f,declarations);pair=(src,recipient)
            need(pair in checked_pairs,'E_PIN','source forwarding site outside original checked owner pair')
            i=locators.get((f,p));need(i is not None,'E_PIN','original forwarding value NodeID unavailable')
            seen_pairs.add(pair)
            x={'from_owner_id':src,'to_owner_id':recipient,'value_node_id':i,'value_node_sha256':sha(source),'consumer_node_id':consumer,'source_definition_id':f,'source_path':list(p),'scope':'canonical_site_of_original_checked_owner_pair_not_runtime_value_flow'}
            for k in sorted(set(pair)):witness[k].append(x)
        for nid,v in registry['live'].items():
            f=v['definition_id'];p=tuple(v['path'])
            if f not in reachable or v['kind'] not in ('stmt','expr'):continue
            n=at(defs[f],p);op=n['op']
            if v['kind']=='stmt' and op=='end':
                dst=dp.ci.result_owner(f)
                if dst in cards:attach(f,p+('value',),n['value'],dst,nid)
            elif v['kind']=='expr' and op in ('call','closure'):
                key='args'if op=='call'else'captures'
                for j,a in enumerate(n[key]):
                    dst=a['port_id']
                    if dst in cards:attach(f,p+(key,j,'value'),a['value'],dst,nid)
        need(seen_pairs==checked_pairs,'E_PIN','original checked forwarding owner pairs lack canonical source witnesses')
        for i,c in cards.items():
            if 'closed_possible_targets'in c:c['forwarding_source_sites']=sorted(witness[i],key=canon)
    return {'cards':cards,'sites':sites,'reverse':reverse,'possible':possible,'proof':proof,'scope':scope,'seen':set(),'result_interface_selector':dp.ci.interface_of if has_result else None,'declarations':declarations}

def invoke_metadata(co,owner,p,n,nid,inv,row,fact):
    if co is None:return False
    val=n['value'];selector=co['result_interface_selector']
    if selector:
        # Reuse the original accepted canonical source's precise value selector;
        # static returned Callable has its declaring DefID's return-owner.
        i=selector(val,owner,co['declarations'])
        card=co['cards'].get(i)
        need(card is not None,'E_PIN','actual declared callable interface missing')
    else:
        need(val.get('op')=='ref','E_PIN','exact canonical declared callable reference')
        i=val['id'];card=co['cards'].get(i)
        need(card is not None and card['definition_id']==owner,'E_PIN','actual owned callable interface missing')
    d=card['interface'];order=[a['port_id']for a in n['args']]
    need(len(order)==len(set(order))and set(order)==set(d['ports']),'E_PIN','exact ordered callable-interface PortIDs differ')
    e=[]
    for j,pid in enumerate(order):
        a=inv.get((owner,p+('args',j,'value')));need(a is not None,'E_PIN','actual callable argument NodeID absent')
        e.append({'port_identity':pid,'evaluation_index':j,'argument_node_id':a})
    site={'node_id':nid,'definition_id':owner,'path':list(p),'node_sha':row['node_fingerprint'],'interface_id':d['interface_id'],'runtime_target':'not_inferred','evaluation_edges':e}
    labelled=[{'name':d['ports'][a['port_identity']]['name'],**a}for a in e]
    row.update(port_order=order,invoke_scope='declared_abstract_callable_interface_target_unknown',owner_port_id=i,interface_id=d['interface_id'],stable_invoke={'call_node_id':nid,'evaluation_edges':labelled,'evaluation_scope':'actual_ordered_canonical_interface_edges_not_runtime_trace'})
    fact.update(ordered_port_ids=order,owner_port_id=i,interface_id=d['interface_id'],stable_invoke=row['stable_invoke'])
    if selector:
        v=inv.get((owner,p+('value',)));need(v is not None,'E_PIN','actual callable value-site NodeID absent')
        source={'owner_id':i,'owner_kind':card['owner_kind'],'interface_value_node_id':v,'interface_value_node_sha256':sha(val),'interface_value_kind':val['op']}
        if card['owner_kind']=='declared_return':
            need(val['op']=='call' and val['target']==card['owner_return_def_id'],'E_PIN','exact return call source differs')
            source['owner_return_def_id']=card['owner_return_def_id'];del row['owner_port_id'];del fact['owner_port_id']
        row.update(source);fact.update(source);site.update(source)
    k=(owner,p);q=co['possible'].get(k)
    if q is not None:
        need(q['interface_id']==d['interface_id'],'E_PIN','actual original invocation proof identity differs');co['seen'].add(k)
        possible={'closed_possible_targets':q['targets'],'closed_scope_sha256':co['scope'],'closed_scope':'actual_original_checked_finite_possible_targets_not_runtime_dispatch'}
        row.update(possible);fact.update(possible);site.update(possible)
        for t in q['targets']:
            co['reverse'][t].append({'kind':'closed_possible_invocation_target','possible_target_definition_id':t,**site})
    elif co['proof'] is not None:
        row['closed_scope']=fact['closed_scope']=site['closed_scope']='outside_original_checked_reachable_scope_unknown'
    co['sites'][i].append(site)
    return True

def finish_callable(co,evidence):
    if co is None:return None
    need(co['seen']==set(co['possible']),'E_PIN','original finite callable invocation proof not completely indexed')
    cards=co['cards'];evidence['callable_interfaces']={'interface_count':len(cards),'exact_declared_interface_directory_sha256':sha(cards),'scope':'canonical_declared_interface_and_exact_source_invocations_not_runtime_dispatch'}
    if co['proof']:
        evidence['closed_callable']={'original_closed_proof_sha256':sha(co['proof']),'independent_scope_sha256':co['scope'],'scope':'stored_original_checked_finite_possible_targets_not_runtime_dispatch_or_all_input_proof'}
    for x in (co['sites'],co['reverse']):
        for rows in x.values():rows.sort(key=canon)
    directory={'owner_ports':sorted(k for k in cards if not k.startswith('return:')),'closed_target_definitions':sorted(co['reverse'])}
    if co['result_interface_selector']:
        directory['result_owner_ids']=sorted(k for k in cards if k.startswith('return:'))
    return {'callable_directory':directory,'callable_cards':cards,'callable_sites':dict(co['sites']),'closed_target_sites':dict(co['reverse'])}

def signature_impact_projection(co,source_rows,defs,registry,evidence,profile,source=None):
    """Advisory source impact family only, never the original edit draft.

    Union actual already-approved target sets and forwarding owner pairs.
    Build one authenticated record per connected family, not one repeated
    full graph per owner. The actual lifecycle draft still reads complete
    source, refuses unproved escapes, and requires all explicit bindings.
    """
    if profile not in (LIFECYCLE,PORT_LIFECYCLE):return None
    proof=co['proof'];cards=co['cards'];need(proof is not None,'E_PIN','original finite lifecycle proof required')
    approved={i:c for i,c in cards.items()if 'closed_possible_targets'in c}
    parent={i:i for i in approved}
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    def join(a,b):
        a=root(a);b=root(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    first={}
    retired_static=defaultdict(list)
    if profile==PORT_LIFECYCLE:
        need(source is not None,'E_PIN','exact canonical static retirement source')
        for p,v in source['retired_ports'].items():retired_static[v['definition_id']].append(p)
    for i,c in sorted(approved.items()):
        for t in c['closed_possible_targets']:
            if t in first:join(i,first[t])
            else:first[t]=i
    for a,b in proof['forwarding_edges']:
        need(a in approved and b in approved,'E_PIN','exact approved forwarding owner pair');join(a,b)
    groups=defaultdict(list)
    for i in sorted(approved):groups[root(i)].append(i)
    directory={};families={};by_owner={};by_target={};reachable=set(proof['reachable_definitions'])
    scope='advisory_original_checked_possible_target_family_and_explicit_source_sites_not_edit_draft_or_runtime_targets'
    for ids in groups.values():
        targets=sorted({x for i in ids for x in approved[i]['closed_possible_targets']})
        need(targets,'E_PIN','exact checked possible target family missing')
        f='family:'+sha(ids)
        for i in ids:
            by_owner[i]=f
            if i.startswith('return:'):directory[i]=f
        for t in targets:
            need(t in defs and t not in by_target,'E_PIN','family target overlap or absent DefID')
            by_target[t]=f
        card={'family_id':f,'declared_owner_count':len(ids),'concrete_possible_target_count':len(targets),'original_proof_sha256':sha(proof),'scope':scope,'draft_required':'Original whole declared-source lifecycle draft must independently check new name/type/placement, unproved escapes, every explicit argument and original business Gate. No proposed argument or approval in this index.'}
        rows=[]
        for i in ids:
            c=approved[i]
            row={'kind':'declared_interface','owner':i,'definition_id':c['definition_id'],'interface_id':c['interface_id'],'old_interface_sha':c['canonical_interface_sha256'],'old_display_order':c['interface']['port_display_order'],'approved_targets':c['closed_possible_targets']}
            if profile==PORT_LIFECYCLE:row['retired_port_ids']=sorted(c['interface'].get('retired_ports',{}))
            rows.append(row)
        for t in targets:
            n=defs[t];row={'kind':'concrete_possible_target','definition_id':t,'old_definition_sha':sha(n),'old_display_order':n['port_display_order']}
            if profile==PORT_LIFECYCLE:row['retired_port_ids']=sorted(retired_static[t])
            rows.append(row)
        families[f]={'card':card,'rows':rows}
    known={(x['owner'],tuple(x['path']),x['target'])for x in proof['closure_constructions']}
    for x in source_rows:
        op=x['relation'];owner=x['owner'];target=x['target'];nid=x['reference_node_id'];loc=registry['live'].get(nid)
        need(loc is not None and loc['definition_id']==owner,'E_PIN','exact stable call registry site')
        p=tuple(loc['path'])
        if op=='invoke':
            i=x['owner_id'];f=by_owner.get(i)
            if f is None:continue
            row={'kind':'invocation','definition_id':owner,'path':list(p),'node_id':nid,'old_node_sha':x['node_fingerprint'],'interface_owner':i,'interface_id':x['interface_id'],'old_evaluation_ports':x['port_order'],'checked_scope':'original_checked_possible_target_site'if 'closed_possible_targets'in x else'outside_original_checked_reachable_scope_unknown'}
        elif op in ('call','closure'):
            f=by_target.get(target)
            if f is None:continue
            row={'kind':'static_call'if op=='call'else'closure_construction','definition_id':owner,'path':list(p),'node_id':nid,'old_node_sha':x['node_fingerprint'],'target':target}
            if op=='call':row.update(old_evaluation_ports=x['port_order'],checked_scope='original_checked_reachable_definition'if owner in reachable else'outside_original_checked_reachable_scope_unknown')
            else:row.update(captured_ports=x['port_order'],checked_scope='original_checked_closure_construction'if (owner,p,target)in known else'unproved_constructor_original_draft_must_refuse')
        else:continue
        families[f]['rows'].append(row)
    seen=set()
    for i,c in approved.items():
        f=by_owner[i]
        for x in c.get('forwarding_source_sites',()):
            key=(x['from_owner_id'],x['to_owner_id'],x['value_node_id'])
            if key in seen:continue
            seen.add(key);families[f]['rows'].append({'kind':'checked_forwarding_witness',**x})
    # Only actual result owners are lifecycle action anchors. Families shared
    # exclusively by input declarations cannot be selected by this relation.
    families={f:families[f]for f in sorted(set(directory.values()))}
    for f,v in families.items():
        v['rows'].sort(key=canon)
        counts=defaultdict(int)
        for row in v['rows']:counts[row['kind']]+=1
        v['card']['row_counts']=dict(counts)
        v['card']['unproved_constructor_sites']=sum(row.get('checked_scope')=='unproved_constructor_original_draft_must_refuse'for row in v['rows'])
    evidence['callable_signature_impact']={'family_count':len(families),'result_owner_count':len(directory),'exact_family_directory_sha256':sha(directory),'scope':scope}
    return {'signature_impact_directory':directory,'signature_impact_families':families}

def port_history_projection(source,dp,orig,defs,registry,inv,profile,evidence,revision):
    """Exact live/retired declarations from the one accepted V60 source.

    Absence is not retirement. A retired record has the original canonical
    tombstone and exact retirement revision, no synthesized old edges. Read
    an older accepted ProgramPin to see its original live argument bindings.
    """
    if profile!=PORT_LIFECYCLE:return None
    records={};declared=dp.ci.declared(source,encoded=True)
    scope='exact_canonical_PortID_declaration_or_explicit_tombstone_and_live_source_sites_at_one_accepted_pin'
    def add(i,kind,f,path,z,owner=None,display=None,retired=False):
        need(i not in records and at(source,path)==z,'E_PIN','exact canonical unique PortID declaration/tombstone')
        if retired:need(type(z['retired_revision'])is int and 2<=z['retired_revision']<=revision,'E_PIN','exact original declared retirement revision')
        card={'port_id':i,'kind':kind,'definition_id':f,'status':'retired'if retired else'live','canonical_source_path':path,'canonical_object_sha256':sha(z),'declaration_or_tombstone':z,'scope':scope}
        if owner is not None:
            card.update(interface_owner_id=owner,interface_id=declared[owner][1]['interface_id'])
        if not retired:card['display_index']=display
        records[i]={'card':card,'rows':[]}
    for f,n in sorted(defs.items()):
        for display,i in enumerate(n['port_display_order']):
            add(i,'static_port',f,orig[f]['path']+['ports',i],n['ports'][i],display=display)
    for i,v in source['retired_ports'].items():
        need(v['definition_id'] in defs,'E_PIN','retired static port original DefID absent')
        add(i,'static_port',v['definition_id'],['retired_ports',i],v,retired=True)
    for owner,(f,d)in declared.items():
        prefix=orig[f]['path']+(['returns','closure']if owner.startswith('return:')else['ports',owner,'type','closure'])
        for display,i in enumerate(d['port_display_order']):add(i,'callable_interface_port',f,prefix+['ports',i],d['ports'][i],owner,display)
        for i,t in dp.ci.retired(d).items():add(i,'callable_interface_port',f,prefix+['retired_ports',i],t,owner,retired=True)
    def live(i):
        r=records.get(i);need(r is not None and r['card']['status']=='live','E_PIN','actual source uses missing or retired PortID');return r
    for nid,v in registry['live'].items():
        if v['kind']!='expr':continue
        f=v['definition_id'];p=tuple(v['path']);n=at(defs[f],p);op=n['op']
        if op=='ref' and n.get('id')in records:
            i=n['id'];r=live(i);need(r['card']['kind']=='static_port'and r['card']['definition_id']==f,'E_PIN','canonical exact static port reference owner differs')
            r['rows'].append({'kind':'port_reference','definition_id':f,'path':list(p),'node_id':nid,'node_sha256':sha(n),'scope':'canonical_explicit_source_reference_not_runtime_observation'})
        if op not in ('call','closure','invoke'):continue
        key='captures'if op=='closure'else'args'
        owner=dp.ci.interface_of(n['value'],f,declared)if op=='invoke'else None
        for j,edge in enumerate(n[key]):
            i=edge['port_id'];r=live(i);c=r['card']
            need(c['kind']=='callable_interface_port'and c['interface_owner_id']==owner if op=='invoke'else c['kind']=='static_port'and c['definition_id']==n['target'],'E_PIN','exact consumer PortID declaration ownership differs')
            a=inv.get((f,p+(key,j,'value')));need(a is not None,'E_PIN','exact canonical live edge argument NodeID absent')
            row={'kind':'invoke_argument'if op=='invoke'else 'closure_capture'if op=='closure'else 'static_call_argument','definition_id':f,'consumer_node_id':nid,'consumer_node_sha256':sha(n),'argument_node_id':a,'argument_node_sha256':sha(edge['value']),'argument_path':list(p)+[key,j,'value'],'evaluation_index':j,'scope':'canonical_explicit_source_ordered_edge_not_runtime_observation'}
            r['rows'].append(row)
    for i,r in records.items():
        if r['card']['status']=='retired':need(not r['rows'],'E_PIN','canonical retired port has live reference')
        r['rows'].sort(key=canon)
    evidence['port_history']={'exact_card_directory_sha256':sha({i:r['card']for i,r in records.items()}),'live_count':sum(r['card']['status']=='live'for r in records.values()),'retired_count':sum(r['card']['status']=='retired'for r in records.values()),'scope':scope}
    return {'port_history_directory':sorted(records),'port_history_records':records}

def atomic_projection(source,snapshot,orig,defs,registry,profile,evidence):
    if profile!=ATOMIC:return None
    g=snapshot['gate'];p=g['projection'];rules=source['constraints'];rs=p['rows']
    by={r['id']:r for r in rs}
    need(len(by)==len(rs)and set(by)==set(rules)and g['observed_guards']==sorted(rules) and p['virtual_execution_scope_sha256']==g['virtual_execution_scope_sha256'] and p['checked_ir_sha256']==g['checked']['checked_ir_sha256'],'E_PIN','actual stored atomic proof exact scope differs')
    cards={};refs=defaultdict(list);regions={}
    for n,v in registry['live'].items():
        if v['kind']!='stmt':continue
        f=v['definition_id'];x=at(defs[f],v['path'])
        if x.get('op')=='atomic':
            k=(f,x['id']);need(k not in regions,'E_PIN','atomic region identity scoped by DefID');regions[k]=(n,v,x)
    for cid,c in sorted(rules.items()):
        q=by[cid];t=c['target'];f=c['predicate'];deps=q['predicate_dependencies'];reg=q['atomic_region']
        need(q['target']==t and q['predicate']==f and q['atomic']==c['atomic'] and q['constraint_revision']==c['revision'] and reg['footprint_complete']is True and set(deps)<=set(defs) and set(q['target_dependencies'])<=set(defs),'E_PIN','actual checked guard target/predicate/footprint differs')
        v=regions.get((t,c['atomic']));need(v is not None,'E_PIN','actual canonical stable atomic region absent')
        nid,loc,expr=v;need(reg['locator']==['defs',t]+loc['path'],'E_PIN','stored actual checked region locator differs')
        bindings=[]
        for j,b in enumerate(c['bindings']):
            pid=b['port_id'];need(pid in defs[f]['ports'],'E_PIN','canonical direct predicate PortID absent')
            z=q['bindings'][j];need(z['binding_index']==j and z['observation']==b['observe'] and z['predicate_port']==defs[f]['ports'][pid]['abi_name'],'E_PIN','actual checked predicate ABI order differs from canonical bindings')
            bindings.append({'evaluation_index':j,'predicate_port_id':pid,'observe':b['observe']})
        card={'constraint_id':cid,'revision':c['revision'],'canonical_constraint_sha256':sha(c),'canonical_source_path':['constraints',cid],'target_definition_id':t,'predicate_definition_id':f,'atomic_id':c['atomic'],'atomic_node_id':nid,'atomic_node_sha256':sha(expr),'atomic_node_locator':orig[t]['path']+loc['path'],'ordered_predicate_bindings':bindings,'stored_checked_footprint':{'reads':reg['reads'],'writes':reg['writes'],'region_fingerprint':reg['fingerprint']},'predicate_dependencies':deps,'target_dependencies':q['target_dependencies'],'original_projection_row_sha256':sha(q),'scope':'canonical_commit_guard_binding_and_stored_checked_footprint_not_runtime_causal_order_or_permission'}
        cards[cid]=card
        for d in sorted({t,f}|set(deps)|set(q['target_dependencies'])):
            kinds=[]
            if d==t:kinds.append('guarded_target')
            if d==f:kinds.append('predicate_definition')
            if d in deps:kinds.append('predicate_dependency')
            if d in q['target_dependencies']:kinds.append('target_dependency')
            refs[d].append({'kind':'explicit_checked_guard_dependency','definition_id':d,'roles':kinds,'constraint_id':cid,'target_definition_id':t,'predicate_definition_id':f,'atomic_id':c['atomic'],'atomic_node_id':nid,'canonical_constraint_sha256':card['canonical_constraint_sha256'],'scope':card['scope']})
    evidence['atomic_constraints']={'constraint_count':len(cards),'canonical_constraint_declarations_sha256':sha(rules),'stored_actual_atomic_projection_sha256':sha(p),'approved_virtual_execution_scope_sha256':g['virtual_execution_scope_sha256'],'state_publish_scope':g['state_publish_scope'],'scope':'original_accepted_checked_lexical_footprints_and_guard_bindings_not_runtime_causal_order'}
    for rows in refs.values():rows.sort(key=canon)
    return {'atomic_directory':{'constraint_ids':sorted(cards),'guard_definition_ids':sorted(refs)},'atomic_cards':cards,'atomic_refs':dict(refs)}

from standard_lock_metadata import RELATIONS as LOCK_RELATIONS
RELATIONS=('callable-interface','closed-callable-target','atomic-constraint','atomic-guard-refs','callable-signature-impact','port-history',*LOCK_RELATIONS)
def select(info,rel,key):
    if rel in LOCK_RELATIONS:
        m=info.get('lock_metadata_records',{}).get(rel,{});need(key in m,'E_NOT_FOUND','exact original current/historical lock identity absent');return m[key]['card'],m[key]['rows']
    if rel=='port-history':
        need(key in info.get('port_history_records',{}),'E_NOT_FOUND','exact original current/historical PortID declaration or tombstone absent');v=info['port_history_records'][key];return v['card'],v['rows']
    if rel=='callable-signature-impact':
        need(key in info.get('signature_impact_directory',{}),'E_NOT_FOUND','exact checked return owner impact family absent')
        x=info['signature_impact_families'][info['signature_impact_directory'][key]];return x['card'],x['rows']
    if rel=='callable-interface':
        need(key in info.get('callable_cards',{}),'E_NOT_FOUND','exact declared callable input or return-owner identity absent')
        return info['callable_cards'][key],info['callable_sites'].get(key,[])
    if rel=='closed-callable-target':
        need('closed_callable'in info['evidence'] and key in info.get('closed_target_sites',{}),'E_NOT_FOUND','exact original closed possible target absent')
        return None,info['closed_target_sites'][key]
    if rel=='atomic-constraint':
        need(key in info.get('atomic_cards',{}),'E_NOT_FOUND','exact canonical ConstraintID absent')
        return info['atomic_cards'][key],[]
    if rel=='atomic-guard-refs':
        need(key in info.get('atomic_refs',{}),'E_NOT_FOUND','exact stored guard dependency DefID absent')
        return None,info['atomic_refs'][key]
    need(False,'E_QUERY','exact special standard metadata relation')
