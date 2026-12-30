"""Bind 0.1 direct static PortID source, same public standard.
Canonical source declares port once and stores ordered direct PortID edges.
Derived name wire only for existing checked V37 compiler/ABI. Dynamic callable
interface invocation remains explicit named compatibility, not guessed target.
"""
from __future__ import annotations
import copy
import standard_virtual_execution as virtual
from pathlib import Path
import standard_virtual_project as up
from flat_profile import FlatProfile,pin,sha,canon,at,need,Error,file_sha
PROFILE='standard-0.1-workbench-direct-virtual'
SCHEMA=up.SCHEMA
ENC='direct-static-v1'
INV='named-callable-compat-v1'
tn,tp,bn,cr=up.tn,up.tp,up.bn,up.cr
def defs_raw(s):
    out={}
    for p in s['packages']:
        pref=p['id']+'@'+p['version']+'::'
        for n,v in p.get('defs',{}).items():need(pref+n not in out,'E_REFERENCE','duplicate definition');out[pref+n]=v
        for m in p.get('modules',{}).values():
            for n,v in m.get('defs',{}).items():need(pref+n not in out,'E_REFERENCE','duplicate definition');out[pref+n]=v
    return out
def stable_target(owner,t):
    if isinstance(t,str):return owner.split('::')[0]+'::'+t
    bn.exact(t,('package','version','def'));return t['package']+'@'+t['version']+'::'+t['def']
def wire_target(owner,t):
    need(isinstance(t,str)and '::'in t and t.split('::',1)[0].count('@')==1,'E_REFERENCE','direct qualified DefID')
    pkg,n=t.split('::',1);p,v=pkg.split('@');need(bool(n),'E_REFERENCE','nonempty qualified DefID member')
    return n if owner.split('::')[0]==pkg else {'package':p,'version':v,'def':n}
def slots(pr,f):return {v['name']:i for i,v in pr['live'].items()if v['definition_id']==f}
def owner_ports(pr):return {i:v for i,v in pr['live'].items()}
def visit(x,f,pr,forward,scope):
    """Only transform exact source operation/type envelopes; literal data is opaque.
    Post-decode real strict semantic walker and exact inverse reject unsupported shape.
    """
    if isinstance(x,list):return [visit(v,f,pr,forward,scope)for v in x]
    if not isinstance(x,dict):return copy.deepcopy(x)
    op=x.get('op')
    if op in ('const','const_int')if isinstance(op,str)else False:return copy.deepcopy(x)
    local=slots(pr,f);by=owner_ports(pr)
    out={k:visit(v,f,pr,forward,scope)for k,v in x.items()}
    if isinstance(op,str)and op in ('ref','bind','unbind'):
        key='id'if op=='ref'else'target';n=x.get(key)
        if isinstance(n,str):
            if forward and n in local:out[key]=local[n]
            elif not forward and n.startswith('port:'):
                need(n in by and by[n]['definition_id']==f,'E_REF','parameter reference direct PortID belongs to different definition');out[key]=by[n]['name']
            elif forward:need(not n.startswith('port:'),'E_SCOPE','legacy local collides with stable PortID namespace')
    if isinstance(op,str)and op=='match':
        for arm in x.get('cases',{}).values():
            if 'bind'in arm:
                n=arm['bind'];need(n not in local and (not isinstance(n,str)or not n.startswith('port:')),'E_SCOPE','parameter-shadowing case binder needs explicit migration')
    if isinstance(op,str)and op in ('call','closure'):
        key='args'if op=='call'else'captures';need(isinstance(x.get(key),list),'E_SCHEMA','ordered direct edges')
        dst=stable_target(f,x['target'])if forward else x['target'];need(dst in scope,'E_REFERENCE','exact static target definition')
        out['target']=dst if forward else wire_target(f,dst);a=[];target_slots=slots(pr,dst)
        seen=set()
        for v,z in zip(x[key],out[key]):
            if forward:
                bn.exact(v,('port','value'));need(v['port']in target_slots,'E_BIND','legacy static target port absent');pid=target_slots[v['port']];need(pid not in seen,'E_BIND','duplicate direct PortID');seen.add(pid);a.append({'port_id':pid,'value':z['value']})
            else:
                bn.exact(v,('port_id','value'));pid=v['port_id'];need(pid in by and by[pid]['definition_id']==dst and pid not in seen,'E_BIND','direct edge targets wrong or duplicate PortID');seen.add(pid);a.append({'port':by[pid]['name'],'value':z['value']})
        if op=='call':need(seen==set(target_slots.values()),'E_BIND','all exact target PortIDs required')
        out[key]=a
    if isinstance(op,str)and op=='invoke':
        # This is an abstract callable value, not a known DefID. Existing
        # approved dynamic interface names remain explicit compatibility.
        need(all(isinstance(v,dict)and set(v)=={'port','value'}for v in x.get('args',[])),'E_SCOPE','abstract invoke still named interface compatibility; no guessed concrete target')
    if isinstance(x.get('closure'),dict)and 'target'in x['closure']:
        raise Error('E_SCOPE','explicit closure-type target identity migration requires separate callable interface witness')
    return out
def direct_from_wire(src,pr,labels=None,field_tombstones=None):
    """Exact deterministic canonicalization of name compatibility source."""
    orig,ds=up.views(src);tp.verify(bn.port_view(ds),pr);labels=labels or{};b=copy.deepcopy(src);bd=defs_raw(b);scope=set(ds)
    for f,fn in bd.items():
        params=fn.pop('params');ps=slots(pr,f);need(set(params)==set(ps),'E_DIFF','wire signature PortID coverage differs')
        for field in ('body','returns','exits','type_params'):
            if field in fn:fn[field]=visit(fn[field],f,pr,True,scope)
        fn['ports']={ps[n]:{'name':labels.get(ps[n],n),'abi_name':n,'type':visit(t,f,pr,True,scope)}for n,t in params.items()}
        fn['port_display_order']=copy.deepcopy(pr['display'][f])
    b['port_encoding']=ENC;b['invoke_encoding']=INV;b['retired_ports']=copy.deepcopy(pr['retired']);b['next_port_serial']=pr['next_serial'];b['retired_fields']=copy.deepcopy(field_tombstones or {});return b
def exact_imported_name(n):
    # Existing imported qualified ABI identifiers remain opaque exact data.
    return isinstance(n,str)and 0<len(n.encode('utf-8'))<=4096 and '\x00'not in n
def wire_from_direct(s,check_inverse=True):
    bn.exact(s,('schema','entry','packages','types','role_scope','port_encoding','invoke_encoding','retired_ports','next_port_serial','retired_fields'))
    need(s['schema']==SCHEMA and s['port_encoding']==ENC and s['invoke_encoding']==INV,'E_SCHEMA','explicit direct static PortID encoding')
    b=copy.deepcopy(s);fr=b.pop('retired_fields');need(isinstance(fr,dict),'E_STORE','explicit retired field identity map')
    live={k for v in b['types'].values()for k in v['fields']}
    for k,v in fr.items():
        bn.exact(v,('role_id','name','type','revision'));need(cr.fid(k)and k not in live and v['role_id']in b['types']and cr.label(v['name'])and type(v['revision'])is int and v['revision']>=2,'E_STORE','retired FieldID metadata')
        need(all(z['name']!=v['name']for z in b['types'][v['role_id']]['fields'].values()),'E_ID_RETIRED','retired field name reused')
    ds=defs_raw(b);pr={'schema':tp.REGISTRY,'next_serial':b.pop('next_port_serial'),'live':{},'retired':b.pop('retired_ports'),'display':{}};b.pop('port_encoding');b.pop('invoke_encoding');labels={}
    for f,fn in ds.items():
        need('params'not in fn and isinstance(fn.get('ports'),dict)and isinstance(fn.get('port_display_order'),list),'E_SCHEMA','single canonical port declaration; no parallel named params')
        ps=fn.pop('ports');order=fn.pop('port_display_order');names=set();abis=set();params={}
        for i,v in ps.items():
            bn.exact(v,('name','abi_name','type'));tp.serial(i);need(i not in pr['live']and exact_imported_name(v['name'])and exact_imported_name(v['abi_name'])and v['name']not in names and v['abi_name']not in abis,'E_STORE','globally unique PortID and independent unambiguous labels/ABI aliases')
            names.add(v['name']);abis.add(v['abi_name']);pr['live'][i]={'definition_id':f,'name':v['abi_name']};params[v['abi_name']]=visit(v['type'],f,pr,False,set(ds));labels[i]=v['name']
        fn['params']=params;pr['display'][f]=order
    orig,views=up.views(b);tp.verify(bn.port_view(views),pr);scope=set(ds)
    for f,fn in ds.items():
        for field in ('body','returns','exits','type_params'):
            if field in fn:fn[field]=visit(fn[field],f,pr,False,scope)
    # Actual strict semantics and role boundary validation, including local refs.
    up.lower(b)
    if check_inverse:need(canon(direct_from_wire(b,pr,labels,fr))==canon(s),'E_DIFF','canonical direct source inverse differs (no ambiguous compatibility)')
    return b,pr,labels
def canonicalize(s):
    src,orig,defs,r,pr=up.state(s);b=direct_from_wire(src,pr,field_tombstones=s['relation_report']['field_tombstones']);w,p,_=wire_from_direct(b)
    need(canon(w)==canon(src) and canon(p)==canon(pr),'E_DIFF','explicit migration did not preserve old exact name-wire/program edges')
    return b
class Engine(up.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['direct_port_project']=p;self.pins['direct_port_project']=file_sha(p);self.verify_pins()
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
        z=visit(q['value'],sites[i]['owner'],pr,False,scope);converted.append({'call_node_id':i,'old_node_sha':sites[i]['old_node_sha'],'value':z})
    wire,r,pr,c=up.signature(v,w,{'bindings':converted});b=direct_from_wire(wire,pr,labels,s['source']['retired_fields']);wire_from_direct(b);return b,r,c
def role_creation_draft(s,d):
    v,labels=compat(s);w=copy.deepcopy(d);i=d['connection_node_id'];need(sha(canon_node(s,i))==d['old_node_sha'],'E_STALE','canonical connection leaf')
    loc=tn.resolve(v['relation_report']['identity_registry'],i);w['old_node_sha']=sha(at(defs_raw(v['source'])[loc['definition_id']],loc['path']))
    dw=up.create_draft(v,w);pub=copy.deepcopy(dw);pub['program']=pin(s);pub['design']=copy.deepcopy(d);pub['selected_leaf']['value']=copy.deepcopy(canon_node(s,i));return pub,dw
def role_creation(s,d,req):
    v,labels=compat(s);pub,w=role_creation_draft(s,d);pr=v['relation_report']['port_registry'];f=w['selected_leaf']['definition_id'];bindings=[]
    for q in req['bindings']:
        bn.exact(q,('field_id','value'));bindings.append({'field_id':q['field_id'],'value':visit(q['value'],f,pr,False,set(defs_raw(v['source'])))})
    wire,r,pr,c=up.create(v,w,{'bindings':bindings});b=direct_from_wire(wire,pr,labels,s['source']['retired_fields']);wire_from_direct(b);return b,r,c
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
            if 'value'in z:z['value']=visit(z['value'],q['definition_id'],pr,False,set(defs_raw(v['source'])))
            out.append(z)
        cons[k]=out
    wire,r,pr,ret,c=up.field_apply(v,w,cons);b=direct_from_wire(wire,pr,labels,ret);wire_from_direct(b);return b,r,c
def replace(s,req):
    v,labels=compat(s);src,orig,defs,r,pr=up.state(v);loc=tn.resolve(r,req['node_id']);old=canon_node(s,req['node_id']);need(loc['kind']=='expr'and up.leaf(old)and sha(old)==req['old_node_sha'],'E_STALE','canonical safe original expression leaf')
    x=req['value'];need(isinstance(x,dict)and isinstance(x.get('op'),str)and len(canon(x))<=8192,'E_EDIT','bounded canonical new expression')
    if req['op']=='standard_replace_leaf_v1':need(up.leaf(x),'E_EDIT','scalar leaf required')
    f,p=tn.loc(loc);z=visit(x,f,pr,False,set(defs));r=copy.deepcopy(r);b=copy.deepcopy(src);_,bd=up.views(b);at(bd[f],p[:-1])[p[-1]]=z;added=up.reindex(b,r);direct=direct_from_wire(b,pr,labels,s['source']['retired_fields']);wire_from_direct(direct)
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
        if virtual.enabled(self.policy):virtual.verify_stored(g,s,self.policy)
    def plan(self,s,req):
        v,labels=compat(s);r=s['relation_report']['identity_registry'];ret=copy.deepcopy(s['source']['retired_fields']);op=req.get('op')
        if op=='standard_port_display_rename_v1':
            bn.exact(req,('op','definition_id','port_id','expected_definition_sha','name'));f=req['definition_id'];ds=canonical_defs(s);need(f in ds and sha(ds[f])==req['expected_definition_sha'],'E_STALE','exact canonical def');pid=req['port_id'];need(pid in ds[f]['ports']and cr.label(req['name'])and all(q['name']!=req['name']for q in ds[f]['ports'].values()),'E_EDIT','unique new display label')
            b=copy.deepcopy(s['source']);defs_raw(b)[f]['ports'][pid]['name']=req['name'];need(canon(wire_from_direct(b)[0])==canon(v['source']),'E_DIFF','display rename changed machine wire');c={'operation':'rename_display_port','definition_id':f,'port_id':pid,'wire_unchanged':True}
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
    elif rel=='standard-signature-draft':
        bn.exact(req,('relation','design'),('max_bytes',));d,_=signature_design(s,req['design']);out.update(draft=d,draft_sha256=sha(d))
    elif rel=='standard-role-create-draft':
        bn.exact(req,('relation','design'),('max_bytes',));d,_=role_creation_draft(s,req['design']);out.update(draft=d,draft_sha256=sha(d))
    elif rel=='standard-role-field-draft':
        bn.exact(req,('relation','design'),('max_bytes',));d,_=role_field_draft(s,req['design']);out.update(draft=d,draft_sha256=sha(d))
    else:
        out=up.query(v,req);out['program']=pin(s)
        if rel=='standard-project':out['call_binding_encoding']=ENC;out['invoke_encoding']=INV;out['compat_source_sha256']=sha(v['source'])
        if rel=='node-list':
            for n in out['nodes']:n['node_sha']=sha(canon_node(s,n['node_id']))
        if rel=='role-record':
            for k in ('constructor_sites','field_access_sites'):
                for q in out[k]:q['old_node_sha']=sha(at(canonical_defs(s)[q['definition_id']],q['path']))
        if rel=='standard-refs':
            for q in out['calls']:
                q['old_node_sha']=sha(canon_node(s,q['call_node_id']))
                for e in q['evaluation_edges']:e['name']=labels[e['port_identity']]
    need(len(canon(out))+1<=req.get('max_bytes',65536),'E_BUDGET','bounded canonical projection');return out
