"""Bind 0.1 candidate unified object authority, versioned internal adapter.
One ordinary typed bundle + unique role declarations/scoped checked subgraph.
No implicit legacy migration; actual V37 checked transport and original Gate.
"""
from __future__ import annotations
import copy
import standard_virtual_execution as virtual,re
from pathlib import Path
import standard_bundle_nodes as bn
import composed_role_profile as cr
import shared_role_lifecycle as life
from role_workbench_profile import projection as role_projection,pkg_coord
from flat_profile import FlatProfile,pin,sha,canon,at,need,Error,file_sha
PROFILE='standard-0.1-workbench'
SCHEMA='bind-standard-bundle-v0.1'
REG='bind-project-stable-node-registry-v1'
tn,tp,Q=bn.tn,bn.tp,bn.Q
SCALARS={'i64','text','bool','unit'}
def bundle(s):
    return {'schema':'bind-bundle-v1','entry':s['entry'],'packages':s['packages']}
def views(s):
    bn.exact(s,('schema','entry','packages','types','role_scope'));need(s['schema']==SCHEMA,'E_SCHEMA','exact Bind 0.1 candidate project source')
    return bn.source_views(bundle(s))
def role_view(s,orig,defs):
    scope=s['role_scope'];need(isinstance(scope,list)and all(isinstance(f,str)and f in defs and orig[f]['module'] is None for f in scope)and len(scope)==len(set(scope)),'E_SCOPE','explicit package-level role scope')
    need(isinstance(s['types'],dict)and bool(scope)==bool(s['types']),'E_SCOPE','role declarations and explicit role scope must both present or absent')
    if not scope:return None,None
    pkgs={}
    for p in s['packages']:
        names={n:fn for n,fn in p.get('defs',{}).items()if cr.qualified(p,n)in scope}
        if names:pkgs[p['id']+'@'+p['version']]={'id':p['id'],'version':p['version'],'defs':names,'exports':[v for v in p.get('exports',[])if v in names]}
    entries=[f for f in scope if all(cr.scalar(v)for v in defs[f]['params'].values())and cr.scalar(defs[f]['returns'])]
    need(entries,'E_SCOPE','role subgraph must have explicit scalar bridge')
    f=sorted(entries)[0];pkg,ver=f.split('::')[0].split('@');src={'schema':cr.SCHEMA,'types':s['types'],'packages':list(pkgs.values()),'entry':{'package':pkg,'version':ver,'def':f.split('::')[1]}}
    l,wire=role_projection(src);return src,(l,wire)
def locs(s,orig,defs,rv=None):
    if rv is None:_,rv=role_view(s,orig,defs)
    role=set(s['role_scope']);out=virtual.locations({f:v for f,v in defs.items()if f not in role},bn)
    if rv:
        l,_=rv
        for f in role:
            out[f,('body',)]='block'
            for j,st in enumerate(defs[f]['body']):out[f,('body',j)]='stmt'
        for row in l.rows:
            k=(row['definition_id'],tuple(row['path']));need(k not in out,'E_DIFF','duplicate role semantic path');out[k]='expr'
    need(len(out)<=bn.NODE_LIMIT,'E_RESOURCE','project semantic node budget');return out
def initial(s,orig,defs):
    r={'schema':REG,'next_id':1,'live':{},'retired':[]}
    for (f,p),k in sorted(locs(s,orig,defs).items(),key=lambda z:tn.order_key(z[0])):bn.allocate(r,f,p,k)
    return r
def verify_nodes(s,orig,defs,r):
    bn.exact(r,('schema','next_id','live','retired'));need(r['schema']==REG and type(r['next_id'])is int and 1<=r['next_id']<=bn.NODE_LIMIT+1,'E_STORE','stable project node registry')
    ids=list(r['live'])+r['retired'];need(len(set(ids))==len(ids)and sorted(tn.serial(i)for i in ids)==list(range(1,r['next_id'])),'E_STORE','stable allocation reuse/gap')
    actual={}
    for i,v in r['live'].items():
        bn.exact(v,('definition_id','path','kind'));loc=tn.loc(v);need(loc not in actual and v['kind'] in tn.PREFIX and i[0]==tn.PREFIX[v['kind']],'E_STORE','exact stable node identity');actual[loc]=v['kind']
    need(actual==locs(s,orig,defs),'E_STORE','node registry does not cover exact semantic source');return r
def refs(s,orig,defs,r,pr,f):
    need(f in defs,'E_REFERENCE','exact definition');calls=[];closures=[];dynamic=[];types=[];inv={tn.loc(v):i for i,v in r['live'].items()};ports={v['name']:i for i,v in pr['live'].items()if v['definition_id']==f}
    for i,v in r['live'].items():
        if v['kind']!='expr':continue
        owner,p=tn.loc(v);x=at(defs[owner],p);op=x['op']
        if op=='invoke':dynamic.append({'owner':owner,'node_id':i,'argument_ports':[a['port']for a in x['args']]});continue
        if op not in ('call','closure'):continue
        dst=Q.target_q(orig[owner],x['target'])
        if dst!=f:continue
        if op=='closure':closures.append({'owner':owner,'node_id':i});continue
        order=[a['port']for a in x['args']];need(len(order)==len(set(order))and set(order)==set(defs[f]['params']),'E_BIND','exact static call ports')
        calls.append({'owner':owner,'package':orig[owner]['package'],'module':orig[owner]['module'],'call_node_id':i,'path':list(p),'old_node_sha':sha(x),'evaluation_edges':[{'name':a,'port_identity':ports[a],'argument_node_id':inv[owner,p+('args',j,'value')],'evaluation_index':j}for j,a in enumerate(order)]})
    for owner,fn in defs.items():
        if owner in s['role_scope']:continue
        for p,k,x in bn.walk(fn):
            if k=='closure_type'and 'target'in x and Q.target_q(orig[owner],x['target'])==f:types.append({'owner':owner,'path':list(p)})
    return {'calls':calls,'closures':closures,'type_refs':types,'dynamic':dynamic}
def lower(s):
    orig,defs=views(s);role=set(s['role_scope']);rs,rv=role_view(s,orig,defs)
    # Strictly walk actual ordinary source; unknown/role custom op outside
    # declared scope cannot silently enter ordinary program semantics.
    ordinary=virtual.locations({f:v for f,v in defs.items()if f not in role},bn);b=copy.deepcopy(bundle(s))
    if not rv:return b
    l,wire=rv
    for (f,p),k in ordinary.items():
        if k!='expr':continue
        x=at(defs[f],p);op=x['op']
        if op in ('call','closure'):
            dst=Q.target_q(orig[f],x['target'])
            if dst in role:need(op=='call'and all(cr.scalar(v)for v in defs[dst]['params'].values())and cr.scalar(defs[dst]['returns']),'E_ROLE','ordinary code enters only explicit scalar role bridge, never role values')
        if op=='invoke':
            args={a['port']for a in x['args']}
            for dst in role:need(args-set(defs[dst]['params']),'E_DYNAMIC','ordinary dynamic named invocation may target role scope')
    for f in defs:
        if f in role:continue
        for p,k,x in bn.walk(defs[f]):
            if k=='closure_type'and 'target'in x:need(Q.target_q(orig[f],x['target'])not in role,'E_DYNAMIC','ordinary closure type cannot target role scope')
    need(file_sha(bn.VM)==bn.VM_SHA and file_sha(bn.VM_BUILD)==bn.VM_BUILD_SHA,'E_ENGINE','exact named invocation exclusion witness')
    # Replace only declared scoped defs by derived checked Sum transport,
    # preserve every ordinary body and module unchanged.
    for p in wire['packages']:
        if p['id']==cr.GEN:
            need(not any(q['id']==cr.GEN for q in b['packages']),'E_REFERENCE','reserved compiler-derived role namespace');b['packages'].append(p);continue
        pp=next(q for q in b['packages']if q['id']==p['id']and q['version']==p['version'])
        for n,v in p['defs'].items():pp['defs'][n]=v
    return b
from standard_pure_transport import PureEngine as BundleEngine
class Engine(BundleEngine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);extras={'unified_project_profile':Path(__file__).resolve(),'unified_role_lower':Path(cr.__file__).resolve(),'unified_role_lifecycle':Path(life.__file__).resolve(),'unified_node_allocator':Path(tn.__file__).resolve(),'unified_port_allocator':Path(tp.__file__).resolve(),'unified_typed_bundle_node':Path(bn.__file__).resolve(),'standard_semantic_nodes':Path(bn.semantic_nodes.__code__.co_filename).resolve(),'standard_legacy_bundle_nodes':Path(bn.legacy.__file__).resolve(),'unified_vm_named':bn.VM.resolve(),'unified_vm_build':bn.VM_BUILD.resolve(),'standard_virtual_execution':Path(virtual.__file__).resolve()}
        self.components.update(extras);self.pins.update({k:file_sha(v)for k,v in extras.items()});self.verify_pins()
    def lower(self,s):return lower(s)
    def call(self,source,revision,command,*,entry=None,args=None,require_ok=True):
        if virtual.enabled(self.policy):
            need(command in ("check","translate"),"E_SCOPE","virtual execution requires an exact explicit approved scenario; no implicit scheduler")
            return virtual.actual_call(self,source,revision,command,entry)
        return super().call(source,revision,command,entry=entry,args=args,require_ok=require_ok)
    def prepare(self,s,rev):
        b=lower(s);p=virtual.prepare(self,b,rev) if virtual.enabled(self.policy) else super().prepare(b,rev);return {**p,'transport_prepared':p,'source_sha256':sha(s),'transport_source_sha256':sha(b),'projection':{**p['projection'],'source_sha256':sha(s),'transport_source_sha256':sha(b)}}
    def verify(self,s,p):
        b=lower(s);need(p['source_sha256']==sha(s)and p['transport_source_sha256']==sha(b),'E_PIN','exact source/derived transport');g=virtual.verify(self,b,p['transport_prepared']) if virtual.enabled(self.policy) else super().verify(b,p['transport_prepared']);return {**g,'mode':'unified_project_actual_typed_vm','program_sha':sha(s),'transport_source_sha256':sha(b),'projection':p['projection']}
def state(s):
    src=s['source'];orig,defs=views(src);rep=s['relation_report'];r=verify_nodes(src,orig,defs,rep['identity_registry']);pr=tp.verify(bn.port_view(defs),rep['port_registry']);return src,orig,defs,r,pr
def reindex(b,r):
    orig,defs=views(b);wanted=locs(b,orig,defs);existing={tn.loc(v):v['kind']for v in r['live'].values()}
    need(all(wanted.get(k)==v for k,v in existing.items()),'E_DIFF','prior stable node position not preserved')
    added=[]
    for (f,p),k in sorted(wanted.items(),key=lambda z:tn.order_key(z[0])):
        if (f,p)not in existing:added.append(bn.allocate(r,f,p,k))
    verify_nodes(b,orig,defs,r);return added
def signature_draft(s,d):
    bn.exact(d,('definition_id','expected_definition_sha','new_port','type','display_index'),('body_leaf_id','old_body_leaf_sha'));src,orig,defs,r,pr=state(s);f=d['definition_id'];need(f in defs and sha(defs[f])==d['expected_definition_sha'],'E_STALE','exact definition fingerprint')
    n=d['new_port'];need(cr.label(n)and n not in defs[f]['params']and isinstance(d['type'],str)and d['type']in SCALARS,'E_EDIT','new explicit scalar port')
    need(not any(v['definition_id']==f and v['name']==n for v in pr['retired'].values()),'E_ID_RETIRED','retired port name')
    need(type(d['display_index'])is int and 0<=d['display_index']<=len(pr['display'][f]),'E_EDIT','explicit display position')
    for v in r['live'].values():
        if v['definition_id']!=f:continue
        x=bn.node(defs,v)
        if v['kind']=='binder':need(x!=n,'E_EDIT','binder collision')
        if v['kind']=='stmt':need(x.get('target')!=n,'E_EDIT','local binding collision')
    rel=refs(src,orig,defs,r,pr,f);need(not rel['closures']and not rel['type_refs'],'E_DYNAMIC','signature closure dependencies require explicit migration');oldset=set(defs[f]['params']);newset=oldset|{n};exclude=[]
    for x in rel['dynamic']:
        need(set(x['argument_ports'])-oldset and set(x['argument_ports'])-newset,'E_DYNAMIC','dynamic named port scope may target old/new signature');exclude.append(x['node_id'])
    body=None
    if 'body_leaf_id'in d or 'old_body_leaf_sha'in d:
        need('body_leaf_id'in d and 'old_body_leaf_sha'in d,'E_EDIT','complete exact leaf change')
        v=tn.resolve(r,d['body_leaf_id']);x=bn.node(defs,v);need(v['definition_id']==f and v['kind']=='expr'and x['op']in ('const','ref')and sha(x)==d['old_body_leaf_sha'],'E_STALE','exact signature leaf')
        need(not any(z['owner']==f and tn.prefix(tuple(z['path']),tuple(v['path']))for z in rel['calls']),'E_EDIT','cannot overwrite old argument')
        body={'node_id':d['body_leaf_id'],'path':v['path']}
    return {'schema':'bind-project-signature-draft-v1','program':pin(s),'design':copy.deepcopy(d),'sites':rel['calls'],'dynamic_exclusions':exclude,'body_leaf':body}
def leaf(x):return isinstance(x,dict)and(x.get('op')=='const'and set(x)=={'op','value'}and type(x['value'])in(str,int,bool,type(None))or x.get('op')=='ref'and set(x)=={'op','id'}and isinstance(x['id'],str))
def signature(s,d,req):
    src,orig,defs,r,pr=state(s);r=copy.deepcopy(r);pr=copy.deepcopy(pr);b=copy.deepcopy(src);_,bd=views(b);f=d['design']['definition_id'];n=d['design']['new_port'];sites={v['call_node_id']:v for v in d['sites']};got={}
    for v in req['bindings']:
        bn.exact(v,('call_node_id','old_node_sha','value'));i=v['call_node_id'];need(i in sites and i not in got and v['old_node_sha']==sites[i]['old_node_sha'],'E_STALE','exact call binding');need(leaf(v['value']),'E_SCOPE','explicit scalar literal/ref');got[i]=copy.deepcopy(v['value'])
    need(set(got)==set(sites),'E_PENDING','explicit binding every actual static call')
    bd[f]['params'][n]=d['design']['type'];pid=tp.alloc(pr,f,n,d['design']['display_index'])
    for i,v in sites.items():at(bd[v['owner']],v['path'])['args'].append({'port':n,'value':got[i]})
    if d['body_leaf']:
        p=d['body_leaf']['path'];at(bd[f],p[:-1])[p[-1]]={'op':'ref','id':n}
    restored=copy.deepcopy(b);_,rd=views(restored);del rd[f]['params'][n]
    for v in sorted(sites.values(),key=lambda q:len(q['path']),reverse=True):at(rd[v['owner']],v['path'])['args'].pop()
    if d['body_leaf']:p=d['body_leaf']['path'];at(rd[f],p[:-1])[p[-1]]=copy.deepcopy(at(defs[f],p))
    need(canon(restored)==canon(src),'E_DIFF','inverse signature changed unrelated source')
    added=reindex(b,r);tp.verify(bn.port_view(bd),pr)
    for i,v in sites.items():need([a['port']for a in bn.node(bd,r['live'][i])['args']]==[e['name']for e in v['evaluation_edges']]+[n],'E_DIFF','old actual call evaluation order changed')
    return b,r,pr,{'operation':'signature_add','field_or_port_identity':pid,'affected_calls':list(sites),'allocated_node_ids':added,'inverse_source_exact':True}

def role_snapshot(s):
    src,orig,defs,r,pr=state(s);rs,rv=role_view(src,orig,defs);need(rs is not None,'E_SCOPE','no role declaration yet')
    return {**s,'source':rs}
def scalar_leaf_type(defs,r,v):
    f,p=tn.loc(v);x=at(defs[f],p);need(v['kind']=='expr'and leaf(x),'E_SCOPE','only exact safe scalar literal/parameter leaf admitted')
    if x['op']=='const':return cr.lit(x['value'])
    n=x['id'];need(n in defs[f]['params']and cr.scalar(defs[f]['params'][n]),'E_SCOPE','existing ordinary connection must be an unshadowed scalar parameter')
    for q in r['live'].values():
        if q['definition_id']!=f:continue
        z=bn.node(defs,q)
        if q['kind']=='binder':need(z!=n,'E_SCOPE','shadowed parameter')
        if q['kind']=='stmt':need(z.get('target')!=n,'E_SCOPE','rebound parameter')
    return defs[f]['params'][n]
def create_draft(s,d):
    bn.exact(d,('role_name','fields','producer','consumer','bridge','connection_node_id','old_node_sha'))
    src,orig,defs,r,pr=state(s);v=tn.resolve(r,d['connection_node_id']);x=bn.node(defs,v)
    need(v['definition_id']not in src['role_scope']and sha(x)==d['old_node_sha'],'E_STALE','ordinary connection exact old leaf')
    oldt=scalar_leaf_type(defs,r,v);p=d['producer'];q=d['consumer'];bridge=d['bridge'];bn.exact(q,('package','version','def','field_name'));q0={k:v for k,v in q.items()if k!='field_name'}
    names=[pkg_coord(z)for z in (p,q0,bridge)];need(len(set(names))==3 and all(f not in defs for f in names),'E_REFERENCE','fresh role producer/reader/scalar bridge definitions')
    n=d['role_name'];need(cr.label(n)and all(v['name']!=n for v in src['types'].values()),'E_EDIT','unique role name')
    need(isinstance(d['fields'],list)and 1<=len(d['fields'])<=16,'E_EDIT','explicit fields')
    rid=max([int(k[1:])for k in src['types']]+[0])+1;used=[int(k[1:])for v in src['types'].values()for k in v['fields']]+[int(k[1:])for k in s['relation_report']['field_tombstones']]
    k0=max(used,default=0)+1;need(rid<=999999 and k0+len(d['fields'])<=1000000,'E_RESOURCE','stable type/field identity budget')
    fs={};seen=set()
    for j,z in enumerate(d['fields']):
        bn.exact(z,('name','type'));need(cr.label(z['name'])and z['name']not in seen and cr.scalar(z['type']),'E_ROLE','initial explicit scalar bridge field type required');seen.add(z['name']);fs['F'+str(k0+j)]=z
    pick=[k for k,z in fs.items()if z['name']==q['field_name']];need(len(pick)==1 and fs[pick[0]]['type']==oldt,'E_ROLE','reader result must preserve exact selected ordinary leaf type')
    return {'schema':'bind-standard-role-create-draft-v1','program':pin(s),'design':copy.deepcopy(d),'role_id':'R'+str(rid),'fields':fs,'reader_field_id':pick[0],'new_definitions':names,'selected_leaf':{'node_id':d['connection_node_id'],'definition_id':v['definition_id'],'path':v['path'],'value':copy.deepcopy(x),'type':oldt}}
def create(s,d,req):
    src,orig,defs,r,pr=state(s);r=copy.deepcopy(r);pr=copy.deepcopy(pr);b=copy.deepcopy(src);design=d['design'];rid=d['role_id'];fs=d['fields'];got={}
    for z in req['bindings']:
        bn.exact(z,('field_id','value'));k=z['field_id'];need(k in fs and k not in got and leaf(z['value']),'E_EDIT','explicit distinct scalar constructor value');got[k]=z['value']
    need(set(got)==set(fs),'E_PENDING','explicitly supply every field')
    p=design['producer'];q={k:v for k,v in design['consumer'].items()if k!='field_name'};bridge=design['bridge'];params={v['name']:v['type']for v in fs.values()};k=d['reader_field_id'];rty={'role':rid};b['types'][rid]={'name':design['role_name'],'fields':copy.deepcopy(fs)}
    vals=[{'params':params,'returns':rty,'body':[{'op':'end','value':{'op':'make_role','role':rid,'fields':{k:{'op':'ref','id':z['name']}for k,z in fs.items()}}}]},
          {'params':{'value':rty},'returns':fs[k]['type'],'body':[{'op':'end','value':{'op':'get_role','role':rid,'field':k,'value':{'op':'ref','id':'value'}}}]},
          {'params':params,'returns':fs[k]['type'],'body':[{'op':'end','value':{'op':'call','target':q,'args':[{'port':'value','value':{'op':'call','target':p,'args':[{'port':n,'value':{'op':'ref','id':n}}for n in params]}}]}}]}]
    newpkgs=[]
    for coord,fn in zip((p,q,bridge),vals):
        f=pkg_coord(coord);pp=next((v for v in b['packages']if v['id']==coord['package']and v['version']==coord['version']),None)
        if pp is None:pp={'id':coord['package'],'version':coord['version'],'defs':{},'exports':[]};b['packages'].append(pp);newpkgs.append(coord['package']+'@'+coord['version'])
        pp.setdefault('defs',{})[coord['def']]=fn;pp.setdefault('exports',[]).append(coord['def']);b['role_scope'].append(f);pr['display'][f]=[]
        for n in sorted(fn['params']):tp.alloc(pr,f,n,len(pr['display'][f]))
    o,bd=views(b);f=d['selected_leaf']['definition_id'];path=d['selected_leaf']['path'];at(bd[f],path[:-1])[path[-1]]={'op':'call','target':bridge,'args':[{'port':z['name'],'value':got[k]}for k,z in fs.items()]}
    # Actual role boundary and full ordinary compiler lower will independently check.
    wire=lower(b);restored=copy.deepcopy(b);_,rd=views(restored);at(rd[f],path[:-1])[path[-1]]=copy.deepcopy(d['selected_leaf']['value']);del restored['types'][rid]
    for coord in (p,q,bridge):
        pp=next(v for v in restored['packages']if v['id']==coord['package']and v['version']==coord['version']);del pp['defs'][coord['def']];pp['exports'].remove(coord['def']);restored['role_scope'].remove(pkg_coord(coord))
        # Existing source may omit empty defs/exports; exact inverse refuses such case.
    restored['packages']=[p for p in restored['packages']if p['id']+'@'+p['version']not in newpkgs]
    need(canon(restored)==canon(src),'E_DIFF','inverse role creation differs from original source')
    added=reindex(b,r);tp.verify(bn.port_view(bd),pr)
    return b,r,pr,{'operation':'create_connected_role','role_id':rid,'field_ids':list(fs),'new_definitions':d['new_definitions'],'new_packages':newpkgs,'preserved_connection_node_id':d['selected_leaf']['node_id'],'allocated_node_ids':added,'inverse_source_exact':True}
def field_draft(s,d):
    rs=role_snapshot(s);v=life.draft(rs,d);v['program']=pin(s);return v
def field_apply(s,d,req):
    src,orig,defs,r,pr=state(s);r=copy.deepcopy(r);rs=role_snapshot(s);changed,ret,c=life.apply(rs,d,{'constructors':req['constructors'],'accesses':req['accesses']});b=copy.deepcopy(src);b['types']=changed['types'];_,bd=views(b);newdefs=life.defs(changed)
    for f in b['role_scope']:
        p=orig[f]['path'];at(b,p[:-1])[p[-1]]=newdefs[f]
    a=d['design']['action'];k=d['design']['field_id'];retired=[]
    for i,v in list(r['live'].items()):
        f,p=tn.loc(v);q=list(p);drop=False
        for z in d['constructors']:
            pos=tuple(z['path'])+('fields',k)
            if f==z['definition_id']and tn.prefix(pos,p):
                if a=='delete':drop=True
                elif a=='wrap':q[len(pos):len(pos)]=['fields',d['design']['member']]
        for z in d['accesses']:
            pos=tuple(z['path'])
            if a=='wrap'and f==z['definition_id']and tn.prefix(pos,p):q[len(pos):len(pos)]=['args',0]
        if drop:del r['live'][i];r['retired'].append(i);retired.append(i)
        else:v['path']=q
    added=reindex(b,r);_,bd=views(b);tp.verify(bn.port_view(bd),pr);c.update(allocated_node_ids=added,retired_node_ids=retired)
    return b,r,pr,ret,c
class StandardProfile(FlatProfile):
    def __init__(self,policy,core=bn.CORE,core_sha=bn.CORE_SHA):self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,rep=super().initialize(s);orig,defs=views(s);return g,{**rep,'editor_profile':PROFILE,'identity_registry':initial(s,orig,defs),'port_registry':tp.initial(bn.port_view(defs)),'field_tombstones':{}}
    def verify_snapshot(self,s):
        need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'}and s['status']=='unpublished_workspace'and s['relation_report']['editor_profile']==PROFILE,'E_STORE','standard project snapshot')
        src,orig,defs,r,pr=state(s);g=s['gate'];b=lower(src);need(g['status']=='tested'and g['program_sha']==sha(src)and g['transport_source_sha256']==sha(b)==g['checked']['source_sha256']and g['checked']['revision']==s['revision']and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins,'E_PIN','original authority/actual checked transport mismatch')
        if virtual.enabled(self.policy):virtual.verify_stored(g,s,self.policy)
        if src['role_scope']:life.tombstones(role_snapshot(s))
        else:need(s['relation_report']['field_tombstones']=={},'E_STORE','role tombstones without roles')
    def plan(self,s,req):
        src,orig,defs,r,pr=state(s);ret=copy.deepcopy(s['relation_report']['field_tombstones']);op=req.get('op')
        if op in ('standard_replace_leaf_v1','standard_replace_node_v1'):
            bn.exact(req,('op','node_id','old_node_sha','value'));v=tn.resolve(r,req['node_id']);x=bn.node(defs,v);need(v['kind']=='expr'and leaf(x)and sha(x)==req['old_node_sha'],'E_STALE','exact safe local original leaf')
            need(leaf(req['value'])if op=='standard_replace_leaf_v1'else isinstance(req['value'],dict)and isinstance(req['value'].get('op'),str)and len(canon(req['value']))<=8192,'E_EDIT','explicit bounded expression')
            r=copy.deepcopy(r);b=copy.deepcopy(src);_,bd=views(b);f,p=tn.loc(v);at(bd[f],p[:-1])[p[-1]]=copy.deepcopy(req['value']);added=reindex(b,r);c={'operation':'replace_leaf_with_expression','node_id':req['node_id'],'preserved_node_identity':True,'allocated_node_ids':added}
        elif op=='standard_signature_add_v1':
            bn.exact(req,('op','design','draft_sha256','bindings'));d=signature_draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact signature draft');b,r,pr,c=signature(s,d,req)
        elif op=='standard_role_create_v1':
            bn.exact(req,('op','design','draft_sha256','bindings'));d=create_draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact role creation draft');b,r,pr,c=create(s,d,req)
        elif op=='standard_role_field_v1':
            bn.exact(req,('op','design','draft_sha256','constructors','accesses'));d=field_draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact role field draft');b,r,pr,ret,c=field_apply(s,d,req)
        else:raise Error('E_EDIT','explicit standard project operation')
        p=self.engine.prepare(b,s['revision']+1)
        if op=='standard_role_create_v1':
            tr=self.engine.call(lower(b),s['revision']+1,'translate');actual={v['id']for v in tr['ir']['functions']};need(set(c['new_definitions'])<=actual and tr['checked_ir_sha256']==p['check']['checked_ir_sha256'],'E_PENDING','all newly created role functions must actual link');c['actual_linked_new_defs']=c['new_definitions'];c['actual_linked_count']=len(actual)
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'port_registry':pr,'field_tombstones':ret}
        report['preview_token']=sha(report);return b,p,report
def query(s,req):
    src,orig,defs,r,pr=state(s);rel=req.get('relation');out={'ok':True,'program':pin(s),'standard':'bind-0.1-candidate'}
    if rel=='standard-project':
        bn.exact(req,('relation',),('max_bytes',));out.update(definition_count=len(defs),package_count=len(src['packages']),node_count=len(r['live']),port_count=len(pr['live']),role_count=len(src['types']),role_scope=src['role_scope'],call_binding_encoding='compatibility wire port names resolved through unique pinned PortID registry; direct PortID source encoding not yet complete',identity_registry_sha256=sha(r),port_registry_sha256=sha(pr),transport_source_sha256=sha(lower(src)))
    elif rel=='node-list':
        bn.exact(req,('relation','definition_id'),('max_bytes','cursor'));f=req['definition_id'];need(f in defs,'E_REFERENCE','definition');ids=[i for i,v in r['live'].items()if v['definition_id']==f];cur=req.get('cursor',0);need(type(cur)is int and 0<=cur<=len(ids),'E_QUERY','exact cursor');out.update(nodes=[],total=len(ids),next_cursor=None)
        for j,i in enumerate(sorted(ids,key=tn.serial)[cur:],cur):
            v=r['live'][i];out['nodes'].append({'node_id':i,**v,'node_sha':sha(bn.node(defs,v))});out['next_cursor']=j+1 if j+1<len(ids)else None
            if len(canon(out))+1>req.get('max_bytes',65536):out['nodes'].pop();out['next_cursor']=j;break
    elif rel=='node':
        bn.exact(req,('relation','node_id'),('max_bytes',));i=req['node_id'];v=tn.resolve(r,i);out.update(node={'node_id':i,**v,'node_sha':sha(bn.node(defs,v)),'value':bn.node(defs,v)})
    elif rel=='standard-definition':
        bn.exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];need(f in defs,'E_REFERENCE','definition');out.update(definition_id=f,definition_sha256=sha(defs[f]),source_object=defs[f])
    elif rel=='standard-ports':
        bn.exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];need(f in defs,'E_REFERENCE','definition');out.update(ports=[{'port_identity':i,**pr['live'][i],'type':defs[f]['params'][pr['live'][i]['name']]}for i in pr['display'][f]])
    elif rel=='standard-refs':
        bn.exact(req,('relation','definition_id'),('max_bytes',));out.update(refs(src,orig,defs,r,pr,req['definition_id']))
    elif rel in ('standard-signature-draft','standard-role-create-draft','standard-role-field-draft'):
        bn.exact(req,('relation','design'),('max_bytes',));d={'standard-signature-draft':signature_draft,'standard-role-create-draft':create_draft,'standard-role-field-draft':field_draft}[rel](s,req['design']);out.update(draft=d,draft_sha256=sha(d))
    elif rel=='role-record':
        rs=role_snapshot(s);v=life.query(rs,req);subsha=v.pop('transport_source_sha256',None);out.update(v);out['program']=pin(s);out['role_analysis_transport_sha256']=subsha;out['transport_source_sha256']=sha(lower(src))
    else:raise Error('E_QUERY','explicit standard project query')
    budget=req.get('max_bytes',65536);need(type(budget)is int and 512<=budget<=65536 and len(canon(out))+1<=budget,'E_BUDGET','exact standard projection budget');return out
