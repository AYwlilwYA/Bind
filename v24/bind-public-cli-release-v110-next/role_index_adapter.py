"""Authenticated read-only projection of unique nominal/composed role source.

Observe existing strict Lower.expr; do not implement another evaluator,
invent NodeID/PortID, infer roles from equal shape, or index generated
Bind.RoleGenerated helpers as original source functions.
"""
from __future__ import annotations
import importlib
from collections import defaultdict
from query_object_view import need,canon,sha,at
import query_object_view as view

PROFILES={'nominal-role-bundle-v1':'nominal_role_profile','composed-role-bundle-v1':'composed_role_profile'}
SCHEMAS={'bind-role-bundle-v1':'nominal-role-bundle-v1','bind-composed-role-bundle-v1':'composed-role-bundle-v1'}
def is_role(profile):return profile in PROFILES
def source_profile(s):return SCHEMAS.get(s.get('schema')) if isinstance(s,dict)else None

def role_paths(t,p=()):
    """Only explicit role type object routes, after the actual Lower validated."""
    if not isinstance(t,dict):return
    if set(t)=={'role'}:
        yield t['role'],p;return
    if set(t) in ({'list'},{'map'}):
        k=next(iter(t));yield from role_paths(t[k],p+(k,));return
    if set(t) in ({'record'},{'sum'}):
        root=next(iter(t))
        for k,v in sorted(t[root].items()):yield from role_paths(v,p+(root,k))

def observe(source,profile,snapshot=None):
    need(profile in PROFILES and source_profile(source)==profile,'E_SCOPE','exact admitted original role source/profile required')
    impl=importlib.import_module(PROFILES[profile])
    # Only observation of existing exact typed lowering. Original recursion
    # dispatches through this override for every validated source expression,
    # and derived generated helpers are intentionally not visited.
    class Observed(impl.Lower):
        def __init__(self,s):super().__init__(s);self.original_calls=[];self.explicit_variant_types=[]
        def expr(self,f,x,env,path):
            t,z=super().expr(f,x,env,path)
            if x.get('op')=='variant':self.explicit_variant_types.append((f,tuple(path)+('type',),x['type']))
            if x.get('op')=='call':
                self.original_calls.append({'owner':f,'relative_path':list(path),'target':impl.target(f,x['target']),'node_fingerprint':sha(x),'port_order':[a['port']for a in x['args']],'checked_original_return_type':t})
            return t,z
    l=Observed(source);transport=l.lower();th=sha(transport);sh=sha(source)
    evidence={'scope':'actual_deterministic_original_role_lowering_not_generated_source_authority','original_source_sha256':sh,'transport_source_sha256':th,'derived_transport_schema':transport['schema'],'role_identity_rule':'source RoleID/FieldID, derived tagged Sum only; never structural equivalence','checked_gate_scope':'file_content_lowering_only_no_independent_checked_gate'}
    if snapshot is not None:
        g=snapshot['gate'];ck=g['checked'];rep=snapshot['relation_report']
        need(rep['editor_profile']==profile and g['status']=='tested'and g['program_sha']==sh and g['transport_source_sha256']==th and ck['source_sha256']==th and ck['revision']==snapshot['revision'] and g['spec_sha']==snapshot['approved_spec_sha'] and ck['checked_ir_sha256']==g['projection']['checked_ir_sha256'],'E_PIN','original accepted role authority/lower/checked Gate identity differs')
        evidence.update(checked_gate_scope='stored_accepted_original_role_gate_not_rerun',checked_ir_sha256=ck['checked_ir_sha256'],stored_gate_sha256=sha(g),approved_spec_sha256=snapshot['approved_spec_sha'])
    origins={}
    for i,p in enumerate(source['packages']):
        for name in p['defs']:
            f=impl.qualified(p,name);need(f in l.defs,'E_PIN','original DefID missing from actual Lower')
            origins[f]={'definition':name,'module':None,'package':p['id'],'version':p['version'],'section':'defs','path':['packages',i,'defs',name]}
    need(set(origins)==set(l.defs),'E_PIN','actual original role definition directory differs')
    lower_defs={impl.qualified(p,n):d for p in transport['packages']if p['id']!=impl.GEN for n,d in p['defs'].items()}
    need(set(lower_defs)==set(l.defs),'E_PIN','derived transport original definition mapping differs')
    cards={};role_cards={};role_sites=defaultdict(list);field_cards={};field_sites=defaultdict(list);defs_by_role=defaultdict(set);deps=defaultdict(set)
    role_dependents=defaultdict(set);field_owner={}
    for rid,decl in sorted(l.types.items()):
        for fid,field in sorted(decl['fields'].items()):
            need(fid not in field_owner,'E_PIN','not globally unique original FieldID')
            field_owner[fid]=rid
            fp=['types',rid,'fields',fid]
            field_cards[fid]={'role_id':rid,'field_id':fid,'declaration':field,'declaration_sha256':sha(field),'source_path':fp,'source_role_declaration_sha256':sha(decl)}
            for target,p in role_paths(field['type'],tuple(fp)+('type',)):
                need(target in l.types,'E_PIN','actual declared role dependency absent')
                deps[rid].add(target);role_dependents[target].add(rid)
                row={'kind':'declared_field_type_role_reference','role_id':target,'owner_role_id':rid,'owner_field_id':fid,'source_path':list(p),'source_fingerprint':sha(at(source,p)),'scope':'explicit_original_type_reference'}
                role_sites[target].append(row);field_sites[fid].append(row)
    if hasattr(l,'role_deps'):
        need(all(set(l.role_deps[k])==deps[k]for k in l.types),'E_PIN','original role dependency walk differs from actual Lower')
    type_lowerer=impl.Lower(source)
    for rid,decl in sorted(l.types.items()):
        lowered_type=type_lowerer.lowered_type({'role':rid})
        need(isinstance(lowered_type,dict)and set(lowered_type)=={'sum'}and set(lowered_type['sum'])=={rid},'E_PIN','actual deterministic role tag differs from original RoleID')
        role_cards[rid]={'role_id':rid,'declaration':decl,'declaration_sha256':sha(decl),'source_path':['types',rid],'field_ids':sorted(decl['fields']),'direct_role_dependencies':sorted(deps[rid]),'direct_role_dependents':sorted(role_dependents[rid]),'derived_role_tag':rid,'derived_transport_role_type_sha256':sha(lowered_type)}
    for f,fn in sorted(l.defs.items()):
        c=view._object(f,origins[f],fn)
        for slot in ('params','returns'):
            vals=fn[slot]
            it=sorted(vals.items())if slot=='params'else [(None,vals)]
            for key,v in it:
                prefix=(slot,key)if key is not None else(slot,)
                for rid,p in role_paths(v,prefix):
                    need(rid in l.types,'E_PIN','actual source signature role absent')
                    absolute=origins[f]['path']+list(p)
                    role_sites[rid].append({'kind':'declared_signature_role_reference','role_id':rid,'definition_id':f,'path':list(p),'source_path':absolute,'source_fingerprint':sha(at(source,absolute)),'scope':'explicit_original_signature_type'})
                    defs_by_role[rid].add(f)
        derived=lower_defs[f]
        c.update(original_role_source_schema=source['schema'],explicit_named_ports_only_no_stable_port_registry=True,derived_signature_sha256=sha({k:derived[k]for k in ('params','returns','type_params')if k in derived}),derived_definition_sha256=sha(derived))
        cards[f]=c
    for f,p,t in l.explicit_variant_types:
        for rid,q in role_paths(t,p):
            absolute=origins[f]['path']+list(q);need(rid in l.types and at(source,absolute)=={'role':rid},'E_PIN','exact explicit variant type role reference absent')
            role_sites[rid].append({'kind':'explicit_variant_role_reference','role_id':rid,'definition_id':f,'path':list(q),'source_path':absolute,'source_fingerprint':sha(at(source,absolute)),'scope':'actual_lower_validated_variant_type'})
            defs_by_role[rid].add(f)
    for q in l.sites:
        rid=q['role_id'];f=q['definition_id'];path=origins[f]['path']+q['path']
        need(sha(at(source,path))==q['old_node_sha'],'E_PIN','actual constructor source path differs')
        role_sites[rid].append({'kind':'actual_lower_constructor',**q,'source_path':path,'scope':'original_constructor_all_exact_field_ids'})
        defs_by_role[rid].add(f)
        for fid in q['fields']:
            need(field_owner[fid]==rid,'E_PIN','constructor field belongs to different role')
            p=path+['fields',fid]
            field_sites[fid].append({'kind':'actual_constructor_field_value','role_id':rid,'field_id':fid,'definition_id':f,'source_path':p,'source_fingerprint':sha(at(source,p)),'constructor_path':path,'constructor_sha256':q['old_node_sha']})
    for q in l.refsites:
        rid=q['role_id'];fid=q['field_id'];f=q['definition_id'];path=origins[f]['path']+q['path']
        need(field_owner[fid]==rid and sha(at(source,path))==q['old_node_sha'],'E_PIN','actual same-role field access anchor differs')
        row={'kind':'actual_lower_field_access',**q,'source_path':path,'scope':'original_same_role_field_id_checked_not_structural_match'}
        role_sites[rid].append(row);field_sites[fid].append(row);defs_by_role[rid].add(f)
    gcalls={(q['definition_id'],tuple(q['path'])):q for q in getattr(l,'generic_calls',[])}
    need(len(gcalls)==len(getattr(l,'generic_calls',[])),'E_PIN','duplicate actual generic source site')
    rows=[];facts={}
    for c in l.original_calls:
        f=c['owner'];dst=c['target'];p=tuple(c['relative_path']);o=origins[f];target_def=l.defs[dst];loc=o['path']+list(p)
        need(sha(at(source,loc))==c['node_fingerprint'],'E_PIN','observed original call source route differs')
        q=gcalls.get((f,p))
        row={'owner':f,'relation':'call','target':dst,'target_status':'present_source','locator':loc,'node_fingerprint':c['node_fingerprint'],'port_order':c['port_order'],'checked_original_return_type':c['checked_original_return_type'],'ordered_argument_names_scope':'ordinary_original_named_edges_no_stable_port_ids'}
        if target_def.get('type_params'):
            if q:
                need(q['target']==dst and q['return_type']==c['checked_original_return_type'],'E_PIN','actual generic Lower witness differs')
                row['generic_witness']={'inferred':q['inferred'],'return_type':q['return_type'],'scope':'actual_validated_original_lower_substitution'}
                witness_roles={r for v in list(q['inferred'].values())+[q['return_type']]for r,_ in role_paths(v)}
                for rid in sorted(witness_roles):
                    role_sites[rid].append({'kind':'actual_lower_generic_inference',**q,'source_path':loc,'source_fingerprint':c['node_fingerprint']})
                    defs_by_role[rid].add(f)
            else:row['generic_witness_scope']='original_lower_validates_but_does_not_export_substitution'
        rows.append(row)
        facts[tuple(loc)]={'relation':'call','target_definition_id':dst,'target_status':'present_source','ordered_argument_names':c['port_order'],'order_scope':'ordinary_named_edges_not_stable_PortIDs',**({'generic_witness':row['generic_witness']}if 'generic_witness'in row else {})}
    for f,c in cards.items():
        c['original_direct_role_ids']=sorted(r for r in l.types if f in defs_by_role[r])
    for d in (role_sites,field_sites):
        for k,rs in d.items():d[k]=sorted(rs,key=canon)
    coverage={'status':'complete_explicit_original_closed_role_direct_calls_only','role_profile':profile,'unresolved_dynamic_invokes':0,'unresolved_static_targets':0,'can_rule_out_indirect_callers':False,'dynamic_scope':'dynamic_foreign_closure_and_unadmitted_source_expressions_rejected_by_original_profile','generic_witness_scope':'actual_lower_witnesses'if hasattr(l,'generic_calls')else'original_lower_validated_not_exported','generated_helpers_not_original_graph':True}
    return {'role_scope':True,'registry':None,'profile':profile,'owners':{},'origins':origins,'cards':cards,'rows':rows,'facts':facts,'coverage':coverage,'evidence':evidence,'role_cards':role_cards,'role_sites':dict(role_sites),'field_cards':field_cards,'field_sites':dict(field_sites),'field_owner':field_owner,'defs_by_role':{r:sorted(v)for r,v in defs_by_role.items()}}

def adjacency(rows,coverage):
    owner=defaultdict(list);target=defaultdict(list);incoming=defaultdict(list);outgoing=defaultdict(list);dangling=defaultdict(list)
    for i,r in enumerate(rows):
        owner[r['owner']].append(i);target[r['target']].append(i)
        if r['target_status']=='present_source':incoming[r['target']].append(r);outgoing[r['owner']].append(r)
        else:dangling[r['owner']].append(i)
    return rows,coverage,dict(owner),dict(target),dict(incoming),dict(outgoing),dict(dangling)

def role_seeds(info,role_id,field_id=None):
    need(role_id in info['role_cards'],'E_NOT_FOUND','exact original RoleID absent')
    if field_id is not None:need(info['field_owner'].get(field_id)==role_id,'E_REFERENCE','FieldID does not belong to selected RoleID')
    affected={role_id};front=[role_id]
    while front:
        r=front.pop()
        for x in info['role_cards'][r]['direct_role_dependents']:
            if x not in affected:affected.add(x);front.append(x)
    return sorted({f for r in affected for f in info['defs_by_role'].get(r,[])})
