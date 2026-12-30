"""Read-only exact typed bundle index projection, not another graph authority.

Only accepted typed bundle edit profiles admit historical node/port/field IDs.
No inference from structural type spelling or dynamic invoke target. Build is a
complete strict source scan; warm existing authenticated index reads are local.
"""
from __future__ import annotations
from collections import defaultdict
import query_object_view as view
from query_object_view import need,at,sha,canon
PROFILES=('typed-bundle-node-edit-v1','typed-bundle-port-edit-v1','typed-bundle-record-edit-v1','typed-bundle-record-lifecycle-v1')
def is_typed(profile):return profile in PROFILES

def accepted(source,snapshot,profile):
    """Called only after original Workspace.read exact verified ProgramPin."""
    import typed_bundle_node_profile as bn
    need(is_typed(profile)and snapshot['relation_report'].get('editor_profile')==profile,'E_PIN','exact accepted typed bundle profile required')
    rep=snapshot['relation_report'];orig,defs=bn.source_views(source)
    nodes=bn.verify(defs,rep['identity_registry']);ports=bn.portreg(defs,rep['port_registry'])
    inv={(x['definition_id'],tuple(x['path'])):k for k,x in nodes['live'].items()}
    port_ids={(x['definition_id'],x['name']):k for k,x in ports['live'].items()}
    fields=None;field_cards={};field_ids={};retired_fields={}
    if profile in ('typed-bundle-record-edit-v1','typed-bundle-record-lifecycle-v1'):
        if profile=='typed-bundle-record-lifecycle-v1':
            import typed_bundle_record_lifecycle as br
        else:import typed_bundle_record_profile as br
        fields=br.check(defs,rep['field_registry']);anchors=br.anchors(defs);field_cards={f:[] for f in anchors}
        for fid,v in sorted(fields.get('retired',{}).items(),key=lambda kv:int(kv[0].split(':')[1])):
            retired_fields.setdefault(v['definition_id'],[]).append({'field_identity':fid,**v,'status':'retired'})
        for fid,v in sorted(fields['live'].items(),key=lambda kv:int(kv[0].split(':')[1])):
            f=v['definition_id'];n=v['name'];ty=anchors[f][n];p=br.CTOR+(n,);nid=inv.get((f,p))
            need(nid is not None,'E_PIN','direct producer constructor value lacks verified node identity')
            card={'field_identity':fid,'definition_id':f,'name':n,'type':ty,'constructor_value_node_id':nid,'constructor_value_sha256':sha(at(defs[f],p)),'scope':'one_exact_direct_record_return_producer'}
            field_cards.setdefault(f,[]).append(card);field_ids[f,n]=fid
    return {'registry':nodes,'profile':profile,'owners':{},'ports':ports,'fields':fields,'field_cards':field_cards,'field_ids':field_ids,'retired_fields':retired_fields,'port_ids':port_ids,'inv':inv,'origins':orig,'defs':defs}

def decorate_cards(cards,info):
    for f,n in info['defs'].items():
        reg=info['ports'];ports=[]
        for i,p in enumerate(reg['display'][f]):
            v=reg['live'][p];need(v['definition_id']==f and v['name']in n['params'],'E_PIN','verified display port projection differs')
            ports.append({'port_identity':p,'name':v['name'],'type':n['params'][v['name']],'display_index':i})
        cards[f]['stable_ports']=ports
        cards[f]['stable_port_scope']='exact_accepted_definition_port_identity_display_not_evaluation_order'
        if info['fields']is not None:
            cards[f]['stable_return_fields']=info['field_cards'].get(f,[])
            if info['profile']=='typed-bundle-record-lifecycle-v1':cards[f]['retired_return_fields']=info['retired_fields'].get(f,[])
            cards[f]['stable_field_scope']='direct_record_return_producer_only'if f in info['field_cards']else'not_an_admitted_unique_direct_record_producer'

def scan(source,origins,info):
    import typed_bundle_node_profile as bn
    need(origins==info['origins'],'E_PIN','typed accepted origin projection differs from index')
    defs=info['defs'];inv=info['inv'];ports=info['port_ids'];rows=[];facts={};dynamic=0;field_known=0;field_unknown=0
    for owner,fn in sorted(defs.items()):
        o=origins[owner]
        for path,kind,n in bn.walk(fn):
            if not isinstance(n,dict):continue
            op=n.get('op')
            if kind=='expr' and op in ('invoke','call','closure'):
                rel=op;target=None if op=='invoke'else view.target_q(o,n['target']);ek='captures'if op=='closure'else'args'
            elif kind=='closure_type' and 'target'in n:
                rel='closure_type';target=view.target_q(o,n['target']);ek=None
            else:continue
            if target is None:dynamic+=1
            else:need(target in defs,'E_PIN','typed accepted static target differs')
            edges=n.get(ek,[])if ek else [];order=[e['port']for e in edges]
            route=o['path']+list(path);row={'owner':owner,'relation':rel,'target':target,'target_status':'dynamic_unknown'if target is None else'present_source','locator':route,'node_fingerprint':sha(n),'port_order':order}
            node_id=inv.get((owner,path))
            if rel!='closure_type':
                need(node_id is not None,'E_PIN','typed accepted reference node differs')
                row['reference_node_id']=node_id
            if op=='call' and kind=='expr':
                need(len(order)==len(set(order)) and set(order)==set(defs[target]['params']),'E_PIN','typed exact call named edge set differs')
                evaluation=[]
                for j,e in enumerate(edges):
                    i=inv.get((owner,path+('args',j,'value')));pid=ports.get((target,e['port']))
                    need(i is not None and pid is not None,'E_PIN','call argument or stable target port identity differs')
                    evaluation.append({'name':e['port'],'port_identity':pid,'argument_node_id':i,'evaluation_index':j})
                row['stable_call']={'call_node_id':node_id,'evaluation_edges':evaluation,'evaluation_scope':'actual_ordered_source_edges_not_runtime_trace'}
                if info['fields']is not None and target in info['field_cards']:
                    # Explicit original producer call in argument zero of a
                    # scalar constant-key get/has/drop_key only. Escapes,
                    # aliases, dynamic keys and same-shaped records are
                    # never guessed to use a field identity.
                    rec={'producer_definition_id':target,'status':'unknown_record_return_use','scope':'direct_producer_only'}
                    if len(path)>=2 and path[-2:]==('args',0):
                        pp=path[:-2];parent=at(fn,pp)
                        if isinstance(parent,dict)and parent.get('op')=='prim'and parent.get('name')in ('get','has','drop_key')and isinstance(parent.get('args'),list)and len(parent['args'])==2:
                            key=parent['args'][1]
                            if isinstance(key,dict)and key.get('op')=='const'and type(key.get('value'))is str:
                                nkey=key['value'];fid=info['field_ids'].get((target,nkey))
                                rec.update(consumer_kind=parent['name'],consumer_node_id=inv.get((owner,pp)),key_node_id=inv.get((owner,pp+('args',1))),key_node_sha256=sha(key),literal_key=nkey,field_identity=fid,status='exact_direct_constant_field_reference'if fid else'literal_key_not_declared_in_producer')
                                need(rec['consumer_node_id']and rec['key_node_id'],'E_PIN','exact field consumer node differs')
                    if rec['status']=='exact_direct_constant_field_reference':field_known+=1
                    else:field_unknown+=1
                    row['record_consumer']=rec
            if rel!='closure_type':
                f={'relation':rel,'target_definition_id':target,'target_status':row['target_status'],'ordered_port_ids':order,'order_scope':'explicit_source_evaluation_order_not_runtime_execution'}
                if 'stable_call'in row:f['stable_call']=row['stable_call']
                if 'record_consumer'in row:f['record_consumer']=row['record_consumer']
                facts[tuple(route)]=f
            rows.append(row)
    coverage={'status':'complete_explicit_typed_declared_bundle_scan_only','unresolved_dynamic_invokes':dynamic,'unresolved_static_targets':0,'can_rule_out_indirect_callers':False,'typed_editor_profile':info['profile'],'stable_call_edge_scope':'exact_declared_static_calls_only'}
    if info['fields']is not None:coverage.update(record_field_scope='direct_record_return_producer_constant_key_only_not_structural_type_or_alias_analysis',known_direct_field_references=field_known,unknown_or_undeclared_record_return_uses=field_unknown,dynamic_record_producer_target_unknown=dynamic)
    return rows,coverage,facts

def semantic_walk(fn):
    import typed_bundle_node_profile as bn
    return bn.walk(fn)
