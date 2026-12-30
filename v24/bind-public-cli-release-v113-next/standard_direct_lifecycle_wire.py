"""Bind 0.1 direct ordered static and declared callable interface PortIDs.
Existing checked compiler/ABI receives exact derived named wire; no concrete runtime target guessed.
"""
from __future__ import annotations
import copy
from pathlib import Path
import standard_large_project as up
from flat_profile import FlatProfile,pin,sha,canon,at,need,Error,file_sha
PROFILE='standard-0.1-workbench-direct-callable-result-lifecycle-wire'
SCHEMA=up.SCHEMA
ENC='direct-static-v1'
INV='direct-declared-callable-result-v1'
tn,tp,bn,cr=up.tn,up.tp,up.bn,up.cr
import standard_direct_large as old_direct
import callable_lifecycle_source as ci
defs_raw=old_direct.defs_raw
exact_imported_name=old_direct.exact_imported_name
def direct_from_wire(src,pr,labels=None,field_tombstones=None,prior=None):
    return ci.lift(old_direct.direct_from_wire(src,pr,labels,field_tombstones),prior=prior)
def wire_from_direct(s,check_inverse=True):
    _,wire,pr,labels=ci.decode(s,check_inverse);return wire,pr,labels
def canonicalize(s):
    # Explicit migration only; preserve V56 already assigned input interfaces.
    import callable_interface_source as prior
    old=prior.lower(s['source']);return ci.lift(old,prior=s['source'])
def edit_value(x,f,s,pr,scope):
    # On-demand conversion from the same canonical graph, not a second source.
    temp=ci.transform_body(x,f,ci.declared(s['source'],encoded=True),False,set())
    return old_direct.visit(temp,f,pr,False,scope)
class Engine(up.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['direct_port_project']=p;self.pins['direct_port_project']=file_sha(p)
        for k,m in [('direct_callable_source',ci),('direct_static_history',old_direct)]:
            q=Path(m.__file__).resolve();self.components[k]=q;self.pins[k]=file_sha(q)
        self.verify_pins()
    def lower(self,s):return up.lower(wire_from_direct(s)[0])
    def prepare(self,s,rev):
        w,pr,labels=wire_from_direct(s);p=super().prepare(w,rev);return {**p,'compat_prepared':p,'source_sha256':sha(s),'compat_source_sha256':sha(w),'projection':{**p['projection'],'source_sha256':sha(s),'compat_source_sha256':sha(w),'port_encoding':ENC}}
    def verify(self,s,p):
        w,pr,labels=wire_from_direct(s);need(p['source_sha256']==sha(s)and p['compat_source_sha256']==sha(w),'E_PIN','canonical source vs derived compatibility wire')
        g=super().verify(w,p['compat_prepared']);return {**g,'program_sha':sha(s),'compat_source_sha256':sha(w),'mode':'actual_direct_static_port_project_vm','projection':p['projection']}
def compat(s):
    w,pr,labels=wire_from_direct(s['source']);return {**s,'source':w,'relation_report':{**s['relation_report'],'port_registry':pr,'field_tombstones':copy.deepcopy(s['source']['retired_fields'])}},labels
def canonical_defs(s):return defs_raw(s['source'])
def canon_node(s,i):
    v=tn.resolve(s['relation_report']['identity_registry'],i);return at(canonical_defs(s)[v['definition_id']],v['path'])
def signature_design(s,d):
    v,labels=compat(s);src,orig,defs,r,pr=up.state(v);f=d['definition_id'];need(f in defs and sha(canonical_defs(s)[f])==d['expected_definition_sha'],'E_STALE','exact canonical definition fingerprint')
    name=d['new_port'];need(all(z['name']!=name for z in canonical_defs(s)[f]['ports'].values()),'E_EDIT','unique display label')
    wire=copy.deepcopy(d);wire['expected_definition_sha']=sha(defs[f])
    if 'body_leaf_id'in d:
        i=d['body_leaf_id'];need(sha(canon_node(s,i))==d['old_body_leaf_sha'],'E_STALE','exact canonical old leaf');wire['old_body_leaf_sha']=sha(bn.node(defs,tn.resolve(r,i)))
    w=up.signature_draft(v,wire);out=copy.deepcopy(w);out['program']=pin(s);out['design']=copy.deepcopy(d)
    for z in out['sites']:z['old_node_sha']=sha(canon_node(s,z['call_node_id']))
    return out,w
def direct_signature(s,d,req):
    v,labels=compat(s);pub,w=signature_design(s,d);converted=[]
    sites={q['call_node_id']:q for q in w['sites']};p_sites={q['call_node_id']:q for q in pub['sites']};pr=v['relation_report']['port_registry'];scope=set(defs_raw(v['source']))
    for q in req['bindings']:
        bn.exact(q,('call_node_id','old_node_sha','value'));i=q['call_node_id'];need(i in sites and q['old_node_sha']==p_sites[i]['old_node_sha'],'E_STALE','exact canonical call edge')
        z=edit_value(q['value'],sites[i]['owner'],s,pr,scope);converted.append({'call_node_id':i,'old_node_sha':sites[i]['old_node_sha'],'value':z})
    wire,r,pr,c=up.signature(v,w,{'bindings':converted});b=direct_from_wire(wire,pr,labels,s['source']['retired_fields'],prior=s['source']);wire_from_direct(b);return b,r,c
def role_creation_draft(s,d):
    v,labels=compat(s);w=copy.deepcopy(d);i=d['connection_node_id'];need(sha(canon_node(s,i))==d['old_node_sha'],'E_STALE','canonical connection leaf')
    loc=tn.resolve(v['relation_report']['identity_registry'],i);w['old_node_sha']=sha(at(defs_raw(v['source'])[loc['definition_id']],loc['path']))
    dw=up.create_draft(v,w);pub=copy.deepcopy(dw);pub['program']=pin(s);pub['design']=copy.deepcopy(d);pub['selected_leaf']['value']=copy.deepcopy(canon_node(s,i));return pub,dw
def role_creation(s,d,req):
    v,labels=compat(s);pub,w=role_creation_draft(s,d);pr=v['relation_report']['port_registry'];f=w['selected_leaf']['definition_id'];bindings=[]
    for q in req['bindings']:
        bn.exact(q,('field_id','value'));bindings.append({'field_id':q['field_id'],'value':edit_value(q['value'],f,s,pr,set(defs_raw(v['source'])))})
    wire,r,pr,c=up.create(v,w,{'bindings':bindings});b=direct_from_wire(wire,pr,labels,s['source']['retired_fields'],prior=s['source']);wire_from_direct(b);return b,r,c
def role_field_draft(s,d):
    v,labels=compat(s);w=up.field_draft(v,d);pub=copy.deepcopy(w);pub['program']=pin(s);ds=canonical_defs(s)
    for k in ('constructors','accesses'):
        for q in pub[k]:q['old_node_sha']=sha(at(ds[q['definition_id']],q['path']))
    return pub,w
def role_field(s,d,req):
    v,labels=compat(s);pub,w=role_field_draft(s,d);pr=v['relation_report']['port_registry'];cons={}
    for k in ('constructors','accesses'):
        old={(q['definition_id'],tuple(q['path'])):q for q in w[k]};new={(q['definition_id'],tuple(q['path'])):q for q in pub[k]};out=[]
        for q in req[k]:
            key=(q['definition_id'],tuple(q['path']));need(key in new and q['old_node_sha']==new[key]['old_node_sha'],'E_STALE','canonical field source site')
            z={**q,'old_node_sha':old[key]['old_node_sha']}
            if 'value'in z:z['value']=edit_value(z['value'],q['definition_id'],s,pr,set(defs_raw(v['source'])))
            out.append(z)
        cons[k]=out
    wire,r,pr,ret,c=up.field_apply(v,w,cons);b=direct_from_wire(wire,pr,labels,ret,prior=s['source']);wire_from_direct(b);return b,r,c
def replace(s,req):
    v,labels=compat(s);src,orig,defs,r,pr=up.state(v);loc=tn.resolve(r,req['node_id']);old=canon_node(s,req['node_id']);need(loc['kind']=='expr'and up.leaf(old)and sha(old)==req['old_node_sha'],'E_STALE','canonical safe original expression leaf')
    x=req['value'];need(isinstance(x,dict)and isinstance(x.get('op'),str)and len(canon(x))<=8192,'E_EDIT','bounded canonical new expression')
    if req['op']=='standard_replace_leaf_v1':need(up.leaf(x),'E_EDIT','scalar leaf required')
    f,p=tn.loc(loc);z=edit_value(x,f,s,pr,set(defs));r=copy.deepcopy(r);b=copy.deepcopy(src);_,bd=up.views(b);at(bd[f],p[:-1])[p[-1]]=z;added=up.reindex(b,r);direct=direct_from_wire(b,pr,labels,s['source']['retired_fields'],prior=s['source']);wire_from_direct(direct)
    return direct,r,{'operation':'replace_leaf_with_expression','node_id':req['node_id'],'preserved_node_identity':True,'allocated_node_ids':added}
class DirectProfile(FlatProfile):
    def __init__(self,policy,core=bn.CORE,core_sha=bn.CORE_SHA):self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,rep=super().initialize(s);w,pr,labels=wire_from_direct(s);orig,defs=up.views(w)
        return g,{**rep,'editor_profile':PROFILE,'identity_registry':up.initial(w,orig,defs)}
    def verify_snapshot(self,s):
        need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'}and s['schema']=='bind-workspace-flat-revision-v1'and s['relation_report']['editor_profile']==PROFILE and s['status']=='unpublished_workspace','E_STORE','direct canonical authority required')
        v,labels=compat(s);up.state(v);g=s['gate'];w=up.lower(v['source'])
        if v['source']['role_scope']:up.life.tombstones(up.role_snapshot(v))
        else:need(s['source']['retired_fields']=={},'E_STORE','role tombstones without role declarations')
        need(g['status']=='tested'and g['program_sha']==sha(s['source'])and g['compat_source_sha256']==sha(v['source'])and g['transport_source_sha256']==sha(w)==g['checked']['source_sha256']and g['checked']['revision']==s['revision']and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins,'E_PIN','direct canonical authority/derived transport mismatched')
    def plan(self,s,req):
        v,labels=compat(s);r=s['relation_report']['identity_registry'];ret=copy.deepcopy(s['source']['retired_fields']);op=req.get('op')
        if op=='standard_port_display_rename_v1':
            bn.exact(req,('op','definition_id','port_id','expected_definition_sha','name'));f=req['definition_id'];ds=canonical_defs(s);need(f in ds and sha(ds[f])==req['expected_definition_sha'],'E_STALE','exact canonical def');pid=req['port_id'];need(pid in ds[f]['ports']and cr.label(req['name'])and all(q['name']!=req['name']for q in ds[f]['ports'].values()),'E_EDIT','unique new display label')
            b=copy.deepcopy(s['source']);defs_raw(b)[f]['ports'][pid]['name']=req['name'];need(canon(wire_from_direct(b)[0])==canon(v['source']),'E_DIFF','display rename changed machine wire');c={'operation':'rename_display_port','definition_id':f,'port_id':pid,'wire_unchanged':True}
        elif op=='standard_callable_port_display_rename_v1':
            bn.exact(req,('op','definition_id','owner_port_id','port_id','expected_definition_sha','name'));f=req['definition_id'];ds=canonical_defs(s);need(f in ds and sha(ds[f])==req['expected_definition_sha'],'E_STALE','exact canonical definition fingerprint')
            owner=req['owner_port_id'];i=req['port_id'];interfaces=ci.declared(s['source'],encoded=True);need(owner in interfaces and interfaces[owner][0]==f,'E_REFERENCE','exact owner callable interface')
            z=interfaces[owner][1];need(i in z['ports']and cr.label(req['name'])and all(v['name']!=req['name']for v in z['ports'].values()),'E_EDIT','unique explicit interface port label')
            b=copy.deepcopy(s['source']);defs_raw(b)[f]['ports'][owner]['type']['closure']['ports'][i]['name']=req['name'];need(canon(wire_from_direct(b)[0])==canon(v['source']),'E_DIFF','callable label rename changed exact ABI wire')
            c={'operation':'rename_callable_interface_display_port','definition_id':f,'owner_port_id':owner,'interface_id':z['interface_id'],'port_id':i,'wire_unchanged':True}
        elif op=='standard_callable_result_port_display_rename_v1':
            bn.exact(req,('op','definition_id','port_id','expected_definition_sha','name'));f=req['definition_id'];ds=canonical_defs(s);need(f in ds and sha(ds[f])==req['expected_definition_sha'],'E_STALE','exact canonical definition fingerprint')
            owner=ci.result_owner(f);i=req['port_id'];interfaces=ci.declared(s['source'],encoded=True);need(owner in interfaces,'E_REFERENCE','exact callable result interface')
            z=interfaces[owner][1];need(i in z['ports']and cr.label(req['name'])and all(p['name']!=req['name']for p in z['ports'].values()),'E_EDIT','unique explicit result interface display label')
            b=copy.deepcopy(s['source']);defs_raw(b)[f]['returns']['closure']['ports'][i]['name']=req['name'];need(canon(wire_from_direct(b)[0])==canon(v['source']),'E_DIFF','result label rename changed ABI wire')
            c={'operation':'rename_callable_result_display_port','definition_id':f,'interface_id':z['interface_id'],'port_id':i,'wire_unchanged':True}
        elif op=='standard_signature_add_v1':
            bn.exact(req,('op','design','draft_sha256','bindings'));d,w=signature_design(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact canonical signature draft');b,r,c=direct_signature(s,req['design'],req)
        elif op in ('standard_replace_leaf_v1','standard_replace_node_v1'):
            bn.exact(req,('op','node_id','old_node_sha','value'));b,r,c=replace(s,req)
        elif op=='standard_role_create_v1':
            bn.exact(req,('op','design','draft_sha256','bindings'));d,w=role_creation_draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact direct role creation draft');b,r,c=role_creation(s,req['design'],req)
        elif op=='standard_role_field_v1':
            bn.exact(req,('op','design','draft_sha256','constructors','accesses'));d,w=role_field_draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact direct role field draft');b,r,c=role_field(s,req['design'],req)
        else:raise Error('E_EDIT','explicit same standard project operation')
        p=self.engine.prepare(b,s['revision']+1)
        if op=='standard_role_create_v1':
            tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate');actual={v['id']for v in tr['ir']['functions']};need(set(c['new_definitions'])<=actual and tr['checked_ir_sha256']==p['check']['checked_ir_sha256'],'E_PENDING','all direct role creation defs must actually link');c['actual_linked_new_defs']=c['new_definitions'];c['actual_linked_count']=len(actual)
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r}
        report['preview_token']=sha(report);return b,p,report
def query(s,req):
    rel=req.get('relation');v,labels=compat(s);out={'ok':True,'program':pin(s),'standard':'bind-0.1-candidate'}
    if rel=='standard-definition':
        bn.exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];ds=canonical_defs(s);need(f in ds,'E_REFERENCE','definition');out.update(definition_id=f,definition_sha256=sha(ds[f]),source_object=ds[f])
    elif rel=='standard-ports':
        bn.exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];ds=canonical_defs(s);need(f in ds,'E_REFERENCE','definition');out.update(ports=[{'port_identity':i,**ds[f]['ports'][i]}for i in ds[f]['port_display_order']])
    elif rel=='node':
        bn.exact(req,('relation','node_id'),('max_bytes',));i=req['node_id'];loc=tn.resolve(s['relation_report']['identity_registry'],i);x=canon_node(s,i);out.update(node={'node_id':i,**loc,'node_sha':sha(x),'value':x})
    elif rel in ('standard-callable-interface','standard-callable-result-interface'):
        if rel=='standard-callable-interface':
            bn.exact(req,('relation','owner_port_id'),('max_bytes',));i=req['owner_port_id'];need(isinstance(i,str)and i.startswith('port:'),'E_REFERENCE','exact callable input PortID')
        else:
            bn.exact(req,('relation','definition_id'),('max_bytes',));i=ci.result_owner(req['definition_id'])
        interfaces=ci.declared(s['source'],encoded=True);need(i in interfaces,'E_REFERENCE','exact declared callable owner');f,z=interfaces[i];rows=[];r=s['relation_report']['identity_registry'];inv={tn.loc(q):k for k,q in r['live'].items()};ds=canonical_defs(s)
        for n,q in r['live'].items():
            if q['kind']!='expr':continue
            owner=q['definition_id'];x=at(ds[owner],q['path'])
            if x.get('op')=='invoke'and ci.interface_of(x['value'],owner,interfaces)==i:
                path=tuple(q['path']);rows.append({'node_id':n,'definition_id':owner,'path':list(path),'node_sha':sha(x),'interface_id':z['interface_id'],'runtime_target':'not_inferred','evaluation_edges':[{'port_identity':a['port_id'],'evaluation_index':j,'argument_node_id':inv[owner,path+('args',j,'value')]}for j,a in enumerate(x['args'])]})
        out.update(definition_id=f,interface=z,invocations=rows,**({'owner_port_id':i}if not i.startswith('return:')else{'owner_return_def_id':f}))
    elif rel=='standard-signature-draft':
        bn.exact(req,('relation','design'),('max_bytes',));d,_=signature_design(s,req['design']);out.update(draft=d,draft_sha256=sha(d))
    elif rel=='standard-role-create-draft':
        bn.exact(req,('relation','design'),('max_bytes',));d,_=role_creation_draft(s,req['design']);out.update(draft=d,draft_sha256=sha(d))
    elif rel=='standard-role-field-draft':
        bn.exact(req,('relation','design'),('max_bytes',));d,_=role_field_draft(s,req['design']);out.update(draft=d,draft_sha256=sha(d))
    else:
        out=up.query(v,req);out['program']=pin(s)
        if rel=='standard-project':out['call_binding_encoding']=ENC;out['invoke_encoding']=INV;out['callable_interface_count']=len(ci.declared(s['source'],encoded=True));out['compat_source_sha256']=sha(v['source'])
        if rel=='node-list':
            for n in out['nodes']:n['node_sha']=sha(canon_node(s,n['node_id']))
        if rel=='role-record':
            for k in ('constructor_sites','field_access_sites'):
                for q in out[k]:q['old_node_sha']=sha(at(canonical_defs(s)[q['definition_id']],q['path']))
        if rel=='standard-refs':
            for d in out.get('dynamic',[]):
                node=canon_node(s,d['node_id']);ints=ci.declared(s['source'],encoded=True);owner=ci.interface_of(node['value'],d['owner'],ints);interface=ints[owner][1]
                d['abi_argument_ports_derived']=d.pop('argument_ports');d['interface_id']=interface['interface_id'];d['port_ids']=[a['port_id']for a in node['args']];d['runtime_target']='not_inferred'
            for q in out['calls']:
                q['old_node_sha']=sha(canon_node(s,q['call_node_id']))
                for e in q['evaluation_edges']:e['name']=labels[e['port_identity']]
    need(len(canon(out))+1<=req.get('max_bytes',65536),'E_BUDGET','bounded canonical projection');return out
