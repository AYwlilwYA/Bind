"""Design candidate only: stable ordinary private signature + closed captures.

Not a language/profile or a registered public editor. Caller must use the
actual newly pinned exact Project implementation, original independent proof,
Gate and CAS. No execution/approval performed by planning this helper.
"""
from __future__ import annotations
import copy
import standard_direct_large as direct
import standard_local_closed_editor as editor
import standard_locked_project as locked
from flat_profile import need,sha,canon,pin,at

up,bn,tn,tp=direct.up,direct.bn,direct.tn,direct.tp
OP='standard_signature_add_v1'
DRAFT='bind-closed-capture-signature-draft-v1'
UNCHANGED=('root','root_data_types','root_return','reachable_defs','interface_targets','forwarding_edges','actual_effects','root_effect_ceiling','root_may_pause_conservative','static_dynamic_edges')

def own(s,f):
    app=s['relation_report']['library_lock_provenance']['app']
    return f.split('::',1)[0]==app['id']+'@'+app['version']

def root_proof(s):
    g=s['gate'];p=g['local_closed_data_proof']
    need(g['status']=='tested' and p['source_sha256']==sha(s['source']) and p['checked_ir_sha256']==g['checked']['checked_ir_sha256'] and g['pins']==s['engine_pins'],'E_PIN','exact accepted closed local proof and original engine')
    return p

def slot_names(source,f):
    ds=direct.defs_raw(source);need(f in ds,'E_REFERENCE','exact definition')
    # Existing canonical compatibility uses checked ABI names. Independent
    # actual proof already compared each capture slot to the checker table.
    # Sort is the existing core named-port table encoding, but verify below
    # against actual independent translated port tables before acceptance.
    return {p:z['abi_name']for p,z in ds[f]['ports'].items()}

def exact_capture_rows(proof):
    rows=proof['closure_constructions'];out={}
    for z in rows:
        key=(z['owner'],tuple(z['path']))
        need(key not in out,'E_PIN','one checked closure construction per exact site')
        out[key]=z
    return out

def exact_source_edge_rows(x,owner,path,reg,key):
    ix={tn.loc(v):i for i,v in reg['live'].items()}
    need(len(x[key])==len({a['port_id']for a in x[key]}),'E_BIND','exact unique static PortID edges')
    out=[]
    for j,a in enumerate(x[key]):
        p=tuple(path)+(key,j,'value');need((owner,p)in ix,'E_PIN','exact argument node identity')
        out.append({'port_id':a['port_id'],'argument_node_id':ix[(owner,p)],'argument_sha256':sha(a['value']),'evaluation_index':j})
    return out

def draft(s,d):
    bn.exact(d,('definition_id','expected_definition_sha','new_port','type','display_index','body_leaf_id','old_body_leaf_sha'))
    v,labels=direct.compat(s);src,orig,defs,r,pr=up.state(v);ds=direct.canonical_defs(s);f=d['definition_id'];oldproof=root_proof(s)
    need(f in defs and sha(ds[f])==d['expected_definition_sha'],'E_STALE','exact canonical definition fingerprint')
    need(own(s,f) and f in oldproof['reachable_defs'] and f!=oldproof['root'],'E_SCOPE','reachable private app-owned function only')
    app=next(p for p in src['packages']if p['id']+'@'+p['version']==f.split('::',1)[0]);need(f.split('::',1)[1] not in app.get('exports',[]),'E_SCOPE','exported definition contract unchanged')
    n=d['new_port'];need(d['type']=='i64' and up.cr.label(n) and n not in defs[f]['params'] and all(z['name']!=n for z in ds[f]['ports'].values()),'E_EDIT','explicit unique i64 new port')
    need(not any(z['definition_id']==f and z['name']==n for z in pr['retired'].values()),'E_ID_RETIRED','retired port name')
    need(type(d['display_index'])is int and 0<=d['display_index']<=len(pr['display'][f]),'E_EDIT','explicit display position')
    for z in r['live'].values():
        if z['definition_id']!=f:continue
        x=bn.node(defs,z)
        if z['kind']=='binder':need(x!=n,'E_EDIT','binder collision')
        if z['kind']=='stmt':need(x.get('target')!=n,'E_EDIT','local binding collision')
    rel=up.refs(src,orig,defs,r,pr,f)
    need(bool(rel['closures']) and not rel['type_refs'],'E_DYNAMIC','actual explicit closure sites; no targeted closure-type migration')
    # The accepted finite proof covers every reachable invocation and
    # determines its abstract interface target set. Require at least one
    # actual such proved target; never select by argument-name coincidence.
    need(any(f in ts for ts in oldproof['interface_targets'].values()),'E_DYNAMIC','selected definition is not an actual finite interface target')
    rows=exact_capture_rows(oldproof);want={k for k,z in rows.items()if z['target']==f};found=set();closures=[]
    for z in rel['closures']:
        i=z['node_id'];loc=tn.resolve(r,i);owner=loc['definition_id'];path=tuple(loc['path']);key=(owner,path)
        need(own(s,owner) and owner in oldproof['reachable_defs'] and key in want,'E_SCOPE','only actual checked, app-owned closure construction')
        x=direct.canon_node(s,i);w=rows[key];edges=exact_source_edge_rows(x,owner,path,r,'captures')
        need(x['op']=='closure'and x['target']==f and set(a['port_id']for a in edges)==set(w['captured_ports'])and len(edges)==len(w['refs'])==len(w['edges']),'E_PIN','actual closure capture proof and source differ')
        need(all(a['port_id']in ds[f]['ports']for a in edges),'E_BIND','exact target PortID')
        closures.append({'owner':owner,'path':list(path),'closure_node_id':i,'old_node_sha':sha(x),'evaluation_edges':edges,'old_alias_modes':copy.deepcopy(w['refs']),'old_checked_slots':copy.deepcopy(w['edges']),'exposed_port_ids':sorted(set(ds[f]['ports'])-set(w['captured_ports']))})
        found.add(key)
    need(found==want,'E_DYNAMIC','all actual proved closure constructions covered')
    calls=[]
    for z in rel['calls']:
        owner=z['owner'];i=z['call_node_id'];p=tuple(z['path'])
        need(own(s,owner)and owner in oldproof['reachable_defs'],'E_SCOPE','locked/unreachable direct caller cannot edit')
        x=direct.canon_node(s,i);need(x['target']==f and x['op']=='call','E_PIN','exact actual static caller')
        edges=exact_source_edge_rows(x,owner,p,r,'args')
        need(set(e['port_id']for e in edges)==set(ds[f]['ports']),'E_BIND','all old target ports')
        calls.append({'owner':owner,'path':list(p),'call_node_id':i,'old_node_sha':sha(x),'evaluation_edges':edges})
    body=tn.resolve(r,d['body_leaf_id']);x=direct.canon_node(s,d['body_leaf_id'])
    need(body['definition_id']==f and body['kind']=='expr' and sha(x)==d['old_body_leaf_sha'],'E_STALE','exact old body leaf')
    need(editor.scalar(x,ds[f]['ports'])=='i64','E_TYPE','existing scalar i64 body leaf only')
    for site in calls+closures:
        need(site['owner']!=f or not tn.prefix(tuple(site['path']),tuple(body['path'])),'E_EDIT','not inside old argument/capture')
    return {'schema':DRAFT,'program':pin(s),'design':copy.deepcopy(d),'sites':calls,'closure_sites':closures,'body_leaf':{'node_id':d['body_leaf_id'],'path':body['path']},'original_closed_proof_sha256':sha(oldproof),'scope':'all actual checked explicit closures; new by-value i64 capture, exposed interface unchanged'}

def bindings(rows,req,field):
    sites={v[field]:v for v in rows};need(type(req)is list and len(req)<=len(sites),'E_PENDING','exact explicit binding count')
    got={}
    for q in req:
        bn.exact(q,(field,'old_node_sha','value'));i=q[field]
        need(i in sites and i not in got and q['old_node_sha']==sites[i]['old_node_sha'],'E_STALE','exact unique site and original node SHA')
        x=q['value'];need(type(x)is dict and x.get('op')=='const' and set(x)=={'op','value'} and type(x['value'])is int and -2**63<=x['value']<2**63,'E_TYPE','explicit by-value bounded i64 literal only')
        got[i]=copy.deepcopy(x)
    need(set(got)==set(sites),'E_PENDING','explicit binding every direct caller and capture site; no default')
    return got

def candidate(s,req):
    bn.exact(req,('op','design','draft_sha256','bindings','closure_bindings'));need(req['op']==OP,'E_EDIT','explicit existing signature operation')
    d=draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact original draft')
    direct_values=bindings(d['sites'],req['bindings'],'call_node_id');capture_values=bindings(d['closure_sites'],req['closure_bindings'],'closure_node_id')
    v,labels=direct.compat(s);src,orig,defs,r,pr=up.state(v);b=copy.deepcopy(src);r=copy.deepcopy(r);pr=copy.deepcopy(pr);_,bd=up.views(b)
    f=d['design']['definition_id'];n=d['design']['new_port'];bd[f]['params'][n]='i64';pid=tp.alloc(pr,f,n,d['design']['display_index'])
    for k,sit,vals,idkey in [('args',d['sites'],direct_values,'call_node_id'),('captures',d['closure_sites'],capture_values,'closure_node_id')]:
        for z in sit:at(bd[z['owner']],z['path'])[k].append({'port':n,'value':vals[z[idkey]]})
    p=d['body_leaf']['path'];at(bd[f],p[:-1])[p[-1]]={'op':'ref','id':n}
    restored=copy.deepcopy(b);_,rd=up.views(restored);del rd[f]['params'][n]
    for k,sit in [('args',d['sites']),('captures',d['closure_sites'])]:
        for z in sorted(sit,key=lambda q:len(q['path']),reverse=True):at(rd[z['owner']],z['path'])[k].pop()
    at(rd[f],p[:-1])[p[-1]]=copy.deepcopy(at(defs[f],p));need(canon(restored)==canon(src),'E_DIFF','exact inverse changed unrelated source')
    added=up.reindex(b,r);tp.verify(bn.port_view(bd),pr)
    c=direct.direct_from_wire(b,pr,labels,s['source']['retired_fields']);direct.wire_from_direct(c)
    oldr=s['relation_report']['identity_registry'];need(all(r['live'].get(i)==z for i,z in oldr['live'].items()) and r['retired']==oldr['retired'] and len(added)==len(d['sites'])+len(d['closure_sites']),'E_ID','only new edge operands allocated; all existing nodes retained')
    nd=direct.defs_raw(c)
    for k,sit,idkey in [('args',d['sites'],'call_node_id'),('captures',d['closure_sites'],'closure_node_id')]:
        for z in sit:
            x=at(nd[z['owner']],z['path']);oldx=direct.canon_node(s,z[idkey])
            need(x[k][:-1]==oldx[k] and x[k][-1]['port_id']==pid and x['target']==oldx['target'],'E_DIFF','old ordered edge expressions and target unchanged')
    need(nd[f]['ports'][pid]['type']=='i64' and all(nd[f]['ports'][i]==z for i,z in direct.canonical_defs(s)[f]['ports'].items()),'E_DIFF','original PortIDs preserved')
    locked.locks.validate(c,s['relation_report']['library_lock_provenance'],direct)
    return c,r,d,{'operation':'signature_add_with_explicit_closed_captures','definition_id':f,'field_or_port_identity':pid,'affected_calls':[z['call_node_id']for z in d['sites']],'affected_closures':[z['closure_node_id']for z in d['closure_sites']],'allocated_node_ids':added,'inverse_source_exact':True,'old_evaluation_edges_preserved':True}

def verify_actual(s,c,d,ch,prepared,old_prepared):
    """Actual old/new prepare must come from original independent Engine, not request."""
    old=root_proof(s);new=prepared['proof'];f=d['design']['definition_id'];pid=ch['field_or_port_identity']
    need(old_prepared['proof']==old and old_prepared['source_sha256']==sha(s['source']) and prepared['source_sha256']==sha(c) and new['source_sha256']==sha(c),'E_PIN','exact independently re-prepared old and new source')
    need(all(new[k]==old[k]for k in UNCHANGED),'E_DYNAMIC','exposed callable targets, root type or effects changed')
    need({tuple(x)for x in new['immutable_captured_ports']}=={tuple(x)for x in old['immutable_captured_ports']}|{(f,pid)},'E_DYNAMIC','only new captured target becomes immutable; old aliases unchanged')
    oldrows=exact_capture_rows(old);newrows=exact_capture_rows(new);need(set(oldrows)==set(newrows),'E_DYNAMIC','actual closure construction membership changed')
    changed={(z['owner'],tuple(z['path'])):z for z in d['closure_sites']}
    olds={g['id']:[p['id']for p in g['ports']]for g in old_prepared['ir']['functions']};news={g['id']:[p['id']for p in g['ports']]for g in prepared['ir']['functions']}
    oldnames=slot_names(s['source'],f);newnames=slot_names(c,f);need(set(oldnames.values())==set(olds[f]) and set(newnames.values())==set(news[f]),'E_PIN','actual checked ABI names')
    for key,a in oldrows.items():
        b=newrows[key]
        if key not in changed:need(a==b,'E_DYNAMIC','unaffected closure witness changed');continue
        z=changed[key];owner=key[0];need(a['target']==b['target']==f and b['captured_ports']==sorted(set(a['captured_ports'])|{pid}) and len(b['refs'])==len(a['refs'])+1 and b['refs'][-1]==-1,'E_DYNAMIC','new capture exact by-value and old target')
        # Map old checked numeric slots through actual original ABI names to
        # stable source PortID, not by assuming lexical order or slot equality.
        oldedge=[olds[f][i]for i in a['edges']]
        need(oldedge==[oldnames[e['port_id']]for e in z['evaluation_edges']] and [news[f][i]for i in b['edges']]==oldedge+[newnames[pid]],'E_PIN','actual old capture evaluation and ABI ports plus new')
        alias=lambda q,table: [-1 if i==-1 else table[i] for i in q]
        need(alias(a['refs'],olds[owner])==alias(b['refs'][:-1],news[owner]),'E_DYNAMIC','old capture alias modes and actual source parameter identity unchanged')
        need(set(newnames)-set(b['captured_ports'])==set(z['exposed_port_ids']),'E_DYNAMIC','exposed callable interface changed')
    return True
