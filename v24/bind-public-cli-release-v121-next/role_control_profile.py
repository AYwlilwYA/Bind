"""Explicit independently pinned direct-role-control Bind 0.1 workspace.
The decoder is the exact existing direct-static decoder algorithm except its
final validation invokes this reviewed nominal-role/control scope. Old module,
canonical encoding, field/port identities and old store pins remain unchanged.
"""
from __future__ import annotations
import copy
from pathlib import Path
import standard_direct_large as dp
import standard_large_project as up
import composed_role_profile as cr
import role_workbench_profile as rp
import role_control as rc
from role_control import lower_role_control_wire
from standard_pure_transport import PureEngine
from flat_profile import FlatProfile,pin,sha,canon,at,need,Error,file_sha
PROFILE='standard-0.1-workbench-direct-role-control'
SCHEMA=dp.SCHEMA;ENC=dp.ENC;INV=dp.INV
bn,tp,tn=up.bn,up.tp,up.tn
defs_raw,visit,direct_from_wire,exact_imported_name=dp.defs_raw,dp.visit,dp.direct_from_wire,dp.exact_imported_name
def decode(s,check_inverse=True):
    bn.exact(s,('schema','entry','packages','types','role_scope','port_encoding','invoke_encoding','retired_ports','next_port_serial','retired_fields'))
    need(s['schema']==SCHEMA and s['port_encoding']==ENC and s['invoke_encoding']==INV,'E_SCHEMA','explicit direct static PortID encoding')
    b=copy.deepcopy(s);fr=b.pop('retired_fields');need(fr=={} and s['retired_ports']=={},'E_SCOPE','first role-control scope permits fresh identity registry only; no port/field tombstone migration')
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
    lower_role_control_wire(b)
    if check_inverse:need(canon(direct_from_wire(b,pr,labels,fr))==canon(s),'E_DIFF','canonical direct source inverse differs (no ambiguous compatibility)')
    return b,pr,labels
def model(s):
    w,pr,labels=decode(s);b,l=lower_role_control_wire(w);orig,defs=up.views(w)
    # Same existing stable semantic node locator with this exact reviewed
    # role projection (not the historical role_view validator).
    loc=up.locs(w,orig,defs,(l,b));return w,b,l,orig,defs,pr,labels,loc

def registry(loc):
    r={'schema':up.REG,'next_id':1,'live':{},'retired':[]}
    for (f,p),k in sorted(loc.items(),key=lambda z:tn.order_key(z[0])):bn.allocate(r,f,p,k)
    return r

def require_registry(s,m):
    old=s['relation_report']['identity_registry']
    need(canon(old)==canon(registry(m[-1])),'E_STORE','exact stable source node registry; no structural allocation/migration in leaf-only scope')
    return old

class RoleControlEngine(PureEngine):
    def __init__(self,policy,core=bn.CORE,core_sha=bn.CORE_SHA):
        super().__init__(policy,core,core_sha)
        modules={'role_control_profile':__file__,'role_control_checker':rc.__file__,'role_control_original_role_checker':cr.__file__,'role_control_original_projection':rp.__file__,'role_control_direct_decoder_base':dp.__file__,'role_control_standard_view':up.__file__,'role_control_nodes':bn.__file__,'role_control_node_allocator':tn.__file__,'role_control_port_allocator':tp.__file__,'role_control_semantic_nodes':bn.semantic_nodes.__code__.co_filename,'role_control_original_bundle_nodes':bn.legacy.__file__}
        self.components.update({k:Path(v).resolve()for k,v in modules.items()});self.pins.update({k:file_sha(v)for k,v in self.components.items()});self.verify_pins()
    def lower(self,s):
        w,_,_=decode(s);return lower_role_control_wire(w)[0]
    def prepare(self,s,rev):
        w,b,l,*_=model(s)
        roots={c['entry']for c in self.policy.doc['cases']};need(roots=={l.root},'E_POLICY','first role-control scope independently approves exact single scalar source root')
        p=super().prepare(b,rev)
        return {**p,'source_sha256':sha(s),'compat_source_sha256':sha(w),'transport_source_sha256':sha(b),'transport_prepared':p,'projection':{**p['projection'],'source_sha256':sha(s),'compat_source_sha256':sha(w),'transport_source_sha256':sha(b),'port_encoding':ENC,'role_declaration_count':len(l.types),'role_constructor_count':len(l.sites),'role_field_access_count':len(l.refsites)}}
    def verify(self,s,p):
        w,b,l,*_=model(s);need(p['source_sha256']==sha(s)and p['compat_source_sha256']==sha(w)and p['transport_source_sha256']==sha(b),'E_PIN','exact role-control canonical/derived transport')
        g=super().verify(b,p['transport_prepared'])
        return {**g,'mode':'actual_direct_static_role_control_vm','program_sha':sha(s),'compat_source_sha256':sha(w),'transport_source_sha256':sha(b),'projection':p['projection']}

class RoleControlProfile(FlatProfile):
    def __init__(self,policy,core=bn.CORE,core_sha=bn.CORE_SHA):self.policy=policy;self.engine=RoleControlEngine(policy,core,core_sha)
    def initialize(self,s):
        g,rep=super().initialize(s);m=model(s);return g,{**rep,'editor_profile':PROFILE,'identity_registry':registry(m[-1])}
    def verify_snapshot(self,s):
        need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'}and s['schema']=='bind-workspace-flat-revision-v1'and s['status']=='unpublished_workspace'and s['relation_report']['editor_profile']==PROFILE,'E_STORE','explicit role-control authority required')
        src=s['source'];m=model(src);w,b,l,*_=m;require_registry(s,m);g=s['gate'];ck=g['checked'];p=g['projection']
        need(src['retired_fields']=={},'E_SCOPE','first role-control scope no field lifecycle/tombstone migration')
        need(g['status']=='tested'and g['program_sha']==sha(src)and g['compat_source_sha256']==sha(w)and g['transport_source_sha256']==sha(b)==ck['source_sha256']and ck['revision']==s['revision']and ck['entry']==l.root and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins and ck['checked_ir_sha256']==p['checked_ir_sha256'] and ck['resolved_graph_sha256']==p['resolved_graph_sha256'],'E_PIN','role-control authority, independent IR, policy or derived transport differs')
    def plan(self,s,req):
        bn.exact(req,('op','node_id','old_node_sha','value'));need(req['op']=='standard_replace_leaf_v1','E_EDIT','first role-control scope stable leaf edit only')
        m=model(s['source']);r=require_registry(s,m);loc=tn.resolve(r,req['node_id']);f,path=tn.loc(loc);ds=defs_raw(s['source']);old=at(ds[f],path);x=req['value']
        need(loc['kind']=='expr'and up.leaf(old)and up.leaf(x)and sha(old)==req['old_node_sha'],'E_STALE','exact original canonical expression leaf and replacement')
        b=copy.deepcopy(s['source']);at(defs_raw(b)[f],path[:-1])[path[-1]]=copy.deepcopy(x)
        need(canon(registry(model(b)[-1]))==canon(r),'E_SCOPE','stable leaf replacement cannot alter semantic node shape')
        p=self.engine.prepare(b,s['revision']+1);change={'operation':'replace_role_control_leaf','node_id':req['node_id'],'definition_id':f,'old_node_sha':sha(old),'new_node_sha':sha(x),'preserved_node_identity':True,'allocated_node_ids':[]}
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':change,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r}
        report['preview_token']=sha(report);return b,p,report

def query(s,req):
    m=model(s['source']);w,b,l,orig,defs,pr,labels,locs=m;r=require_registry(s,m);ds=defs_raw(s['source']);rel=req.get('relation');out={'ok':True,'program':pin(s),'standard':'bind-0.1-candidate'}
    if rel=='standard-project':
        bn.exact(req,('relation',),('max_bytes',));out.update(definition_count=len(ds),package_count=len(w['packages']),role_count=len(l.types),node_count=len(r['live']),port_count=len(pr['live']),role_scope=w['role_scope'],identity_registry_sha256=sha(r),port_registry_sha256=sha(pr),transport_source_sha256=sha(b),scope='explicit nominal roles and existing pure keep/once and exact local scalar rebinding; leaf editing only')
    elif rel=='standard-definition':
        bn.exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];need(f in ds,'E_REFERENCE','exact source definition');out.update(definition_id=f,definition_sha256=sha(ds[f]),source_object=ds[f])
    elif rel=='standard-ports':
        bn.exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];need(f in ds,'E_REFERENCE','exact source definition');out.update(ports=[{'port_identity':i,**pr['live'][i],'type':ds[f]['ports'][i]['type'],'display_name':labels[i]}for i in pr['display'][f]])
    elif rel=='node':
        bn.exact(req,('relation','node_id'),('max_bytes',));i=req['node_id'];v=tn.resolve(r,i);x=at(ds[v['definition_id']],v['path']);out['node']={'node_id':i,**v,'node_sha':sha(x),'value':x}
    elif rel=='node-list':
        bn.exact(req,('relation','definition_id'),('max_bytes','cursor'));f=req['definition_id'];need(f in ds,'E_REFERENCE','exact source definition');ids=sorted((i for i,v in r['live'].items()if v['definition_id']==f),key=tn.serial);cur=req.get('cursor',0);need(type(cur)is int and 0<=cur<=len(ids),'E_QUERY','exact cursor');out.update(nodes=[],total=len(ids),next_cursor=None)
        for j,i in enumerate(ids[cur:],cur):
            v=r['live'][i];out['nodes'].append({'node_id':i,**v,'node_sha':sha(at(ds[f],v['path']))});out['next_cursor']=j+1 if j+1<len(ids)else None
            if len(canon(out))+1>req.get('max_bytes',65536):out['nodes'].pop();out['next_cursor']=j;break
    elif rel=='role-record':
        bn.exact(req,('relation','role_id'),('max_bytes',));k=req['role_id'];need(k in l.types,'E_REFERENCE','exact stable RoleID');rev={tn.loc(v):i for i,v in r['live'].items()}
        def sites(xs):
            return [{**v,'node_id':rev[v['definition_id'],tuple(v['path'])],'old_node_sha':sha(at(ds[v['definition_id']],v['path']))}for v in xs if v['role_id']==k]
        out.update(role_id=k,declaration=l.types[k],declaration_sha256=sha(l.types[k]),constructor_sites=sites(l.sites),field_access_sites=sites(l.refsites),direct_role_dependencies=sorted(l.role_deps[k]),transport_source_sha256=sha(b),role_identity_rule='exact original RoleID/FieldID tagged Sum; same-layout roles remain distinct')
    elif rel=='standard-refs':
        bn.exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];x=up.refs(w,orig,defs,r,pr,f)
        for z in x['calls']:z['old_node_sha']=sha(at(ds[z['owner']],z['path']))
        out.update(x)
    else:raise Error('E_QUERY','explicit role-control initial query scope')
    budget=req.get('max_bytes',65536);need(type(budget)is int and 512<=budget<=65536 and len(canon(out))+1<=budget,'E_BUDGET','exact role-control projection budget');return out
