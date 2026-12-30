"""Explicit stable typed bundle nodes and PortIDs on actual bundle authority.
Read-only semantic position projection over exact declared package/module DefIDs.
One signature transaction modifies only original bundle definition and precise
direct caller nodes. Dynamic exclusions require a provable absent named port.
"""
from __future__ import annotations
import copy,json,re
from pathlib import Path
from flat_profile import pin,sha,canon,at,need,Error,file_sha
import typed_node_profile as tn
import typed_port_profile as tp
import query_object_view as Q
from typed_bundle_profile import BundleProfile,eligibility,CORE,CORE_SHA
PROFILE='typed-bundle-node-edit-v1'
REGISTRY='bind-typed-bundle-stable-node-registry-v1'
VM=Path(__file__).resolve().parent.parent/'bind-v37-restored-large-typed-native/source/src/vm.cpp'
VM_SHA='bd41344809ce74628cb87319178e90313224ff88eaf6986d9d8d595d3df6ac99'
VM_BUILD=VM.parents[2]/'runtime-build-expected.json'
VM_BUILD_SHA='d0421efa8e67f0e1c7f7c3c9937b487275f7d5e707b3aee1fdd613c77ff1ff8d'
LIMIT_SITES=256

def exact(x,keys,optional=()):
    need(isinstance(x,dict)and set(keys)<=set(x)<=set(keys)|set(optional),'E_EDIT','exact typed bundle stable edit fields required')
def source_views(source):
    _,origins=eligibility(source)
    return origins,{f:at(source,o['path'])for f,o in origins.items()if o['section']=='defs'}
def port_view(defs):
    # Only exact live signature membership, not a second executable graph.
    return {'defs':{f:{'params':fn['params']}for f,fn in defs.items()}}
def node(defs,r):return at(defs[r['definition_id']],r['path'])
def walk(fn):
    # Exact frozen semantic walker in strict mode over each original child.
    # Definition envelope admits typed exit maps as well as old returns,
    # then type, block, edge, match-arm and expression fields all fail closed.
    exact(fn,('params','body'),('returns','exits','type_params'))
    need('returns'in fn or isinstance(fn.get('exits'),dict),'E_SCOPE','exact return/typed exits declaration')
    if 'type_params'in fn:need(isinstance(fn['type_params'],list)and all(isinstance(x,str)and x for x in fn['type_params']),'E_SCOPE','exact generic parameter declarations')
    yield from Q.semantic_nodes(fn['params'],('params',),'type_map',strict=True)
    yield from Q.semantic_nodes(fn['body'],('body',),'block',strict=True)
    if 'returns'in fn:yield from Q.semantic_nodes(fn['returns'],('returns',),'type',strict=True)
    if isinstance(fn.get('exits'),dict):
        for tag,t in sorted(fn['exits'].items()):yield from Q.semantic_nodes(t,('exits',tag),'type',strict=True)
    elif 'exits'in fn:need(isinstance(fn['exits'],list)and all(isinstance(x,str)for x in fn['exits']),'E_SCOPE','exact legacy named exits')
def locations(defs):
    out={}
    def put(f,p,k):
        need((f,p)not in out,'E_DIFF','duplicate semantic node position');out[f,p]=k;need(len(out)<=tn.LIMIT,'E_RESOURCE','typed bundle node budget exceeded')
    for f,fn in sorted(defs.items()):
        need(isinstance(fn.get('params'),dict)and isinstance(fn.get('body'),list),'E_SCOPE','exact declared bundle definition shape')
        put(f,('body',),'block')
        if isinstance(fn.get('exits'),dict):
            for tag in sorted(fn['exits']):put(f,('exits',tag),'exit')
        for path,k,x in walk(fn):
            if k=='expr':
                put(f,path,'expr')
                if x['op']in ('call','closure','invoke'):
                    ek='captures'if x['op']=='closure'else'args'
                    exact(x,('op','value'if x['op']=='invoke'else'target',ek))
                    need(isinstance(x[ek],list)and all(isinstance(e,dict)and set(e)=={'port','value'}and isinstance(e['port'],str)for e in x[ek]),'E_SCOPE','exact ordered named argument edges')
            elif k=='stmt':
                need(x['op']not in ('spawn','emit','wait','join','atomic'),'E_SCOPE','state/host/scheduler source is outside stable typed bundle profile')
                put(f,path,'stmt')
                if x['op']=='activate':
                    for b in ('body','else'):
                        if b in x:need(isinstance(x[b],list),'E_SCOPE','exact typed block');put(f,path+(b,),'block')
            elif k=='match_arm':
                put(f,path,'case');need(isinstance(x['body'],list),'E_SCOPE','exact match body');put(f,path+('body',),'block')
                if 'bind'in x:need(isinstance(x['bind'],str),'E_SCOPE','payload binder name');put(f,path+('bind',),'binder')
    return out
def initial(defs):
    r={'schema':REGISTRY,'next_id':1,'live':{},'retired':[]}
    for (f,p),k in sorted(locations(defs).items(),key=lambda z:tn.order_key(z[0])):tn.allocate(r,f,p,k)
    verify(defs,r);return r
def verify(defs,r):
    exact(r,('schema','next_id','live','retired'));need(r['schema']==REGISTRY and type(r['next_id'])is int and 1<=r['next_id']<=tn.LIMIT+1,'E_STORE','invalid bundle node registry')
    need(isinstance(r['live'],dict)and isinstance(r['retired'],list),'E_STORE','invalid bundle node tables')
    ids=list(r['live'])+r['retired'];need(len(ids)==len(set(ids))and sorted(tn.serial(i)for i in ids)==list(range(1,r['next_id'])),'E_STORE','bundle NodeID allocation reuse/gap')
    actual={}
    for i,z in r['live'].items():
        exact(z,('definition_id','path','kind'));need(z['kind']in tn.PREFIX and i[0]==tn.PREFIX[z['kind']]and isinstance(z['definition_id'],str)and isinstance(z['path'],list)and all(type(a)in(str,int)for a in z['path']),'E_STORE','bundle NodeID shape differs')
        loc=tn.loc(z);need(loc not in actual,'E_STORE','duplicate bundle stable path');actual[loc]=z['kind']
    need(actual==locations(defs),'E_STORE','bundle registry actual source structure differs');return r
def portreg(defs,r):
    return tp.verify(port_view(defs),r)
def refs(origins,defs,r,ports,target):
    need(target in defs,'E_REFERENCE','exact bundle DefID required')
    inv={tn.loc(v):i for i,v in r['live'].items()};portids={v['name']:i for i,v in ports['live'].items()if v['definition_id']==target};calls=[];closures=[];dynamic=[];type_refs=[]
    for i,v in r['live'].items():
        if v['kind']!='expr':continue
        f,p=tn.loc(v);x=node(defs,v);op=x['op']
        if op=='invoke':
            dynamic.append({'owner':f,'module':origins[f]['module'],'node_id':i,'path':list(p),'argument_ports':[a['port']for a in x['args']]});continue
        if op not in ('call','closure'):continue
        t=Q.target_q(origins[f],x['target']);need(t in defs,'E_REFERENCE','unresolved static bundle target: '+t)
        if t!=target:continue
        if op=='closure':
            closures.append({'owner':f,'node_id':i,'path':list(p),'target':t});continue
        order=[e['port']for e in x['args']];need(len(order)==len(set(order)) and set(order)==set(defs[target]['params']),'E_DIFF','static call edge set differs from exact declared target')
        calls.append({'owner':f,'package':origins[f]['package'],'module':origins[f]['module'],'call_node_id':i,'path':list(p),'old_node_sha':sha(x),'target':t,'evaluation_edges':[{'name':e['port'],'port_identity':portids[e['port']],'argument_node_id':inv[f,p+('args',j,'value')],'evaluation_index':j}for j,e in enumerate(x['args'])]})
    for f,fn in defs.items():
        for p,k,x in walk(fn):
            if k=='closure_type'and 'target'in x:
                t=Q.target_q(origins[f],x['target']);need(t in defs,'E_REFERENCE','unresolved type-level closure target')
                if t==target:type_refs.append({'owner':f,'path':list(p),'target':t})
    return {'calls':sorted(calls,key=lambda s:tn.serial(s['call_node_id'])),'closures':closures,'type_refs':type_refs,'dynamic':dynamic,'scope':'complete static declared bundle source including unlinked definitions, actual dynamic named edges not target-guessed'}
def draft(s,design):
    exact(design,('definition_id','expected_definition_sha','new_port','type','display_index'),('body_leaf_id','old_body_leaf_sha'))
    source=s['source'];origins,defs=source_views(source);rep=s['relation_report'];r=verify(defs,rep['identity_registry']);pr=portreg(defs,rep['port_registry'])
    f=design['definition_id'];need(isinstance(f,str)and f in defs,'E_REFERENCE','exact target DefID')
    fn=defs[f];need(sha(fn)==design['expected_definition_sha'],'E_STALE','exact function fingerprint differs')
    n=design['new_port'];need(isinstance(n,str)and bool(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}',n))and n not in fn['params'],'E_EDIT','new unique explicit PortID name')
    need(isinstance(design['type'],str)and design['type']in ('i64','text','bool','unit'),'E_SCOPE','ordinary scalar new parameter only')
    need(not any(v['definition_id']==f and v['name']==n for v in pr['retired'].values()),'E_ID_RETIRED','retired port name cannot be reused')
    pos=design['display_index'];need(type(pos)is int and 0<=pos<=len(pr['display'][f]),'E_EDIT','explicit display placement index')
    for v in r['live'].values():
        if v['definition_id']!=f:continue
        if v['kind']=='binder':need(node(defs,v)!=n,'E_EDIT','new port collides with payload binder')
        if v['kind']=='stmt':need(node(defs,v).get('target')!=n,'E_EDIT','new port collides with local binder')
    rel=refs(origins,defs,r,pr,f);need(not rel['closures']and not rel['type_refs'],'E_DYNAMIC','explicit target closure capture or type annotation requires separate migration')
    oldset=set(fn['params']);newset=oldset|{n};exclusions=[]
    for q in rel['dynamic']:
        # Exact V37 VM::invoke names checked against target ports. An
        # absent required name in both old/new signatures makes successful
        # invocation of this target impossible even if external closure
        # values were supplied. All other dynamic edges fail closed.
        oldbad=sorted(set(q['argument_ports'])-oldset);newbad=sorted(set(q['argument_ports'])-newset)
        need(oldbad and newbad,'E_DYNAMIC','dynamic invocation may target old/new named parameter set; cannot infer')
        exclusions.append({'node_id':q['node_id'],'owner':q['owner'],'argument_ports':q['argument_ports'],'absent_old':oldbad,'absent_new':newbad})
    need(len(rel['calls'])<=LIMIT_SITES,'E_RESOURCE','too many exact call sites')
    body=None
    if 'body_leaf_id'in design or 'old_body_leaf_sha'in design:
        need('body_leaf_id'in design and 'old_body_leaf_sha'in design,'E_EDIT','complete exact leaf edit required')
        i=design['body_leaf_id'];v=tn.resolve(r,i);q,p=tn.loc(v);z=node(defs,v)
        need(v['kind']=='expr'and q==f and z['op']in ('const','ref')and sha(z)==design['old_body_leaf_sha'],'E_STALE','exact target body leaf differs')
        need(not any(c['owner']==f and tn.prefix(tuple(c['path']),p)for c in rel['calls']),'E_EDIT','cannot overwrite preserved migrated old argument')
        body={'node_id':i,'path':list(p),'old_node_sha':sha(z)}
    need(file_sha(VM)==VM_SHA and file_sha(VM_BUILD)==VM_BUILD_SHA and json.loads(VM_BUILD.read_bytes())['all_sources_sha256']['src/vm.cpp']==VM_SHA,'E_ENGINE','exact pinned V37 named invoke ABI witness/build lock differs')
    return {'schema':'bind-typed-bundle-signature-draft-v1','program':pin(s),'design':copy.deepcopy(design),'identity_registry_sha256':sha(r),'port_registry_sha256':sha(pr),'sites':rel['calls'],'body_leaf':body,'existing_ports':copy.deepcopy(fn['params']),'dynamic_exclusions':exclusions,'dynamic_rule':'actual named invoke requires each provided key in target ports; all listed dynamic sites have absent names on both signatures; no target closure captures','vm_named_invoke_source_sha256':VM_SHA,'vm_runtime_build_lock_sha256':VM_BUILD_SHA,'external_scope':'closed exact workspace bundle; no external consumer compatibility implied'}

def complete(s,d,binding):
    source=s['source'];origins,defs=source_views(source);rep=s['relation_report'];r=copy.deepcopy(rep['identity_registry']);pr=copy.deepcopy(rep['port_registry'])
    exact_ids={a['call_node_id']:a for a in d['sites']};got={}
    need(isinstance(binding,list)and len(binding)<=LIMIT_SITES,'E_EDIT','explicit stable call bindings required')
    for v in binding:
        exact(v,('call_node_id','old_node_sha','value'));i=v['call_node_id'];need(isinstance(i,str)and i in exact_ids and i not in got and v['old_node_sha']==exact_ids[i]['old_node_sha'],'E_STALE','exact distinct call/PIN required')
        z=v['value'];need(isinstance(z,dict)and ((z.get('op')=='const'and set(z)=={'op','value'}and type(z['value'])in(str,int,bool,type(None)))or (z.get('op')=='ref'and set(z)=={'op','id'}and isinstance(z['id'],str))),'E_SCOPE','explicit scalar literal or visible ref only')
        got[i]=copy.deepcopy(z)
    need(set(got)==set(exact_ids),'E_PENDING','every exact cross-module static calling edge requires explicit binding')
    f=d['design']['definition_id'];n=d['design']['new_port'];b=copy.deepcopy(source);_,bd=source_views(b);bd[f]['params'][n]=d['design']['type']
    for i,c in exact_ids.items():at(bd[c['owner']],c['path'])['args'].append({'port':n,'value':got[i]})
    body=d['body_leaf']
    if body:at(bd[f],body['path'][:-1])[body['path'][-1]]={'op':'ref','id':n}
    # Exact inverse proof: remove only newly appended edges and chosen
    # body leaf edit; old original bundle (including exports/modules/targets)
    # must recover byte-for-byte, even for nested direct calls.
    restored=copy.deepcopy(b);_,rd=source_views(restored)
    for c in sorted(exact_ids.values(),key=lambda x:len(x['path']),reverse=True):
        z=at(rd[c['owner']],c['path']);need(z['args'][-1]['port']==n,'E_DIFF','explicit appended edge witness differs');z['args'].pop()
    if body:at(rd[f],body['path'][:-1])[body['path'][-1]]=copy.deepcopy(at(defs[f],body['path']))
    del rd[f]['params'][n]
    need(canon(restored)==canon(source),'E_DIFF','inverse signature migration changed another source fact')
    wanted=locations(bd);have={tn.loc(v):v['kind']for v in r['live'].values()};need(all(wanted.get(k)==v for k,v in have.items()),'E_DIFF','old stable node positions differ')
    allocated=[]
    for (q,p),k in sorted(wanted.items(),key=lambda z:tn.order_key(z[0])):
        if (q,p)not in have:allocated.append(tn.allocate(r,q,p,k))
    verify(bd,r);pid=tp.alloc(pr,f,n,d['design']['display_index']);portreg(bd,pr)
    inv={tn.loc(v):i for i,v in r['live'].items()};migrations=[]
    for i,c in exact_ids.items():
        z=node(bd,r['live'][i]);order=[e['port']for e in z['args']];oldorder=[e['name']for e in c['evaluation_edges']]
        need(order==oldorder+[n],'E_DIFF','existing actual evaluation order changed')
        for j,e in enumerate(c['evaluation_edges']):need(inv[c['owner'],tuple(c['path'])+('args',j,'value')]==e['argument_node_id'],'E_DIFF','old argument node identity differs')
        migrations.append({'owner':c['owner'],'package':c['package'],'module':c['module'],'call_node_id':i,'before':oldorder,'after':order,'old_evaluation_edges':c['evaluation_edges'],'new_port_identity':pid,'new_argument_node_id':inv[c['owner'],tuple(c['path'])+('args',len(oldorder),'value')],'new_value':got[i]})
    return b,r,pr,{'operation':'bundle_signature_add_v1','definition_id':f,'allocated_port_identity':pid,'display_order':pr['display'][f],'old_node_count':len(rep['identity_registry']['live']),'preserved_node_count':len(rep['identity_registry']['live']),'allocated_node_ids':allocated,'retired_node_ids':[],'migrations':migrations,'body_leaf_id':body['node_id']if body else None,'dynamic_exclusions':d['dynamic_exclusions'],'vm_named_invoke_source_sha256':VM_SHA,'inverse_source_exact':True,'draft_sha256':sha(d)}

class BundleNodeProfile(BundleProfile):
    def __init__(self,policy,core=CORE,core_sha=CORE_SHA):
        super().__init__(policy,core,core_sha)
        need(file_sha(VM)==VM_SHA and file_sha(VM_BUILD)==VM_BUILD_SHA and json.loads(VM_BUILD.read_bytes())['all_sources_sha256']['src/vm.cpp']==VM_SHA,'E_ENGINE','exact V37 named invoke semantics source/build lock differs')
        extra={'typed_bundle_node_profile':Path(__file__).resolve(),'typed_bundle_node_allocator':Path(tn.__file__).resolve(),'typed_bundle_port_allocator':Path(tp.__file__).resolve(),'typed_bundle_vm_named_invoke':VM.resolve(),'typed_bundle_runtime_build_lock':VM_BUILD.resolve()}
        self.engine.components.update(extra);self.engine.pins.update({k:file_sha(v)for k,v in extra.items()});self.engine.verify_pins()
    def initialize(self,s):
        g,rep=super().initialize(s);_,defs=source_views(s);r=initial(defs);pr=tp.initial(port_view(defs))
        return g,{**rep,'editor_profile':PROFILE,'identity_registry':r,'port_registry':pr}
    def verify_snapshot(self,s):
        # Original bundle profile verification expects its explicit profile
        # marker; this new profile adds registries, same source/Gate contract.
        need(s['relation_report'].get('editor_profile')==PROFILE,'E_STORE','explicit typed bundle node authority required')
        g=s['gate'];source=s['source'];root,_=eligibility(source)
        need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'}and s['schema']=='bind-workspace-flat-revision-v1'and s['status']=='unpublished_workspace'and g['status']=='tested'and g['program_sha']==sha(source)and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins and g['checked']['revision']==s['revision']and g['checked']['source_sha256']==sha(source)and g['checked']['entry']==root and g['checked']['checked_ir_sha256']==g['projection']['checked_ir_sha256']and g['checked']['resolved_graph_sha256']==g['projection']['resolved_graph_sha256']and g['observed_guards']==[],'E_PIN','stored typed bundle Gate/source evidence differs')
        _,defs=source_views(source);verify(defs,s['relation_report']['identity_registry']);portreg(defs,s['relation_report']['port_registry'])
    def plan(self,s,req):
        need(isinstance(req,dict),'E_EDIT','exact typed bundle node request')
        if req.get('op')=='bundle_signature_add_v1':
            exact(req,('op','draft_sha256','design','bindings'));d=draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact bundle signature draft differs')
            b,r,pr,change=complete(s,d,req['bindings']);p=self.engine.prepare(b,s['revision']+1)
            report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':change,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'port_registry':pr}
        else:
            b,p,report=super().plan(s,req);_,defs=source_views(b);r=copy.deepcopy(s['relation_report']['identity_registry']);pr=s['relation_report']['port_registry'];wanted=locations(defs);have={tn.loc(v):v['kind']for v in r['live'].values()}
            need(all(wanted.get(k)==v for k,v in have.items()),'E_DIFF','ordinary literal edit unexpectedly changed prior nodes')
            for (f,q),k in sorted(wanted.items(),key=lambda z:tn.order_key(z[0])):
                if (f,q)not in have:tn.allocate(r,f,q,k)
            verify(defs,r);portreg(defs,pr);report.update(editor_profile=PROFILE,identity_registry=r,port_registry=pr);report.pop('preview_token')
        report['preview_token']=sha(report);return b,p,report

def query(s,req):
    source=s['source'];origins,defs=source_views(source);rep=s['relation_report'];r=verify(defs,rep['identity_registry']);pr=portreg(defs,rep['port_registry']);rel=req.get('relation')
    budget=req.get('max_bytes',65536);need(type(budget)is int and 512<=budget<=65536,'E_QUERY','exact byte budget')
    out={'ok':True,'program':pin(s),'editor_profile':PROFILE,'identity_registry_sha256':sha(r),'port_registry_sha256':sha(pr),'max_bytes':budget}
    if rel=='bundle-signature-draft':
        exact(req,('relation','design'),('max_bytes',));d=draft(s,req['design']);out.update(draft=d,draft_sha256=sha(d))
    elif rel=='bundle-refs':
        exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];out.update(definition_id=f,**refs(origins,defs,r,pr,f))
    elif rel=='bundle-ports':
        exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];need(f in defs,'E_REFERENCE','exact definition');out.update(definition_id=f,ports=[{'port_identity':i,**pr['live'][i],'type':defs[f]['params'][pr['live'][i]['name']],'display_index':j}for j,i in enumerate(pr['display'][f])])
    elif rel=='node':
        exact(req,('relation','node_id'),('max_bytes','expand'));i=req['node_id'];v=tn.resolve(r,i);n={'node_id':i,**v,'node_sha':sha(node(defs,v))}
        need(type(req.get('expand',True))is bool,'E_QUERY','expand Bool')
        if req.get('expand',True):n['value']=node(defs,v)
        out['node']=n
    elif rel=='node-list':
        exact(req,('relation','definition_id'),('max_bytes','cursor'));f=req['definition_id'];need(f in defs,'E_REFERENCE','exact definition');ids=[i for i in sorted(r['live'],key=tn.serial)if r['live'][i]['definition_id']==f];cur=req.get('cursor',0);need(type(cur)is int and 0<=cur<=len(ids),'E_QUERY','cursor outside exact definition')
        out.update(definition_id=f,total=len(ids),nodes=[],next_cursor=None)
        for j,i in enumerate(ids[cur:],cur):
            v=r['live'][i];out['nodes'].append({'node_id':i,**v,'node_sha':sha(node(defs,v))});out['next_cursor']=j+1 if j+1<len(ids)else None
            if len(canon(out))+1>budget:out['nodes'].pop();out['next_cursor']=j;break
        need(out['nodes']or cur==len(ids),'E_BUDGET','next exact node row exceeds budget')
    else:raise Error('E_QUERY','exact bundle stable node/port/reference query required')
    need(len(canon(out))+1<=budget,'E_BUDGET','exact typed bundle projection exceeds byte budget');return out
