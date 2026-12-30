"""Exact existing direct canonical PortID transform including spawn and commit guard bindings."""
import copy
from standard_direct_virtual import defs_raw,stable_target,wire_target,slots,owner_ports,exact_imported_name
from standard_virtual_project import bn,tp,tn,SCHEMA,REG,leaf
from flat_profile import need,Error,sha,canon,at
ENC="direct-static-v1";INV="named-callable-compat-v1"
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
    if isinstance(op,str)and op=='spawn'and 'bind'in x:need(x['bind'] not in local and not x['bind'].startswith('port:'),'E_SCOPE','spawn binder cannot shadow stable parameter')
    if isinstance(op,str)and op=='wait':need(x['target'] not in local and not x['target'].startswith('port:'),'E_SCOPE','wait binder cannot shadow stable parameter')
    if isinstance(op,str)and op=='match':
        for arm in x.get('cases',{}).values():
            if 'bind'in arm:
                n=arm['bind'];need(n not in local and (not isinstance(n,str)or not n.startswith('port:')),'E_SCOPE','parameter-shadowing case binder needs explicit migration')
    if isinstance(op,str)and op in ('call','closure','spawn'):
        key='args'if op in ('call','spawn')else'captures';need(isinstance(x.get(key),list),'E_SCHEMA','ordered direct edges')
        dst=stable_target(f,x['target'])if forward else x['target'];need(dst in scope,'E_REFERENCE','exact static target definition')
        out['target']=dst if forward else wire_target(f,dst);a=[];target_slots=slots(pr,dst)
        seen=set()
        for v,z in zip(x[key],out[key]):
            if forward:
                bn.exact(v,('port','value'));need(v['port']in target_slots,'E_BIND','legacy static target port absent');pid=target_slots[v['port']];need(pid not in seen,'E_BIND','duplicate direct PortID');seen.add(pid);a.append({'port_id':pid,'value':z['value']})
            else:
                bn.exact(v,('port_id','value'));pid=v['port_id'];need(pid in by and by[pid]['definition_id']==dst and pid not in seen,'E_BIND','direct edge targets wrong or duplicate PortID');seen.add(pid);a.append({'port':by[pid]['name'],'value':z['value']})
        if op in ('call','spawn'):need(seen==set(target_slots.values()),'E_BIND','all exact target PortIDs required')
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
    orig,ds=views(src);tp.verify(bn.port_view(ds),pr);labels=labels or{};b=copy.deepcopy(src);bd=defs_raw(b);scope=set(ds)
    for f,fn in bd.items():
        params=fn.pop('params');ps=slots(pr,f);need(set(params)==set(ps),'E_DIFF','wire signature PortID coverage differs')
        for field in ('body','returns','exits','type_params'):
            if field in fn:fn[field]=visit(fn[field],f,pr,True,scope)
        fn['ports']={ps[n]:{'name':labels.get(ps[n],n),'abi_name':n,'type':visit(t,f,pr,True,scope)}for n,t in params.items()}
        fn['port_display_order']=copy.deepcopy(pr['display'][f])
    b['constraints']=constraint_wire(src['constraints'],pr,True);b['port_encoding']=ENC;b['invoke_encoding']=INV;b['retired_ports']=copy.deepcopy(pr['retired']);b['next_port_serial']=pr['next_serial'];b['retired_fields']=copy.deepcopy(field_tombstones or {});return b
def exact_imported_name(n):
    # Existing imported qualified ABI identifiers remain opaque exact data.
    return isinstance(n,str)and 0<len(n.encode('utf-8'))<=4096 and '\x00'not in n
def wire_from_direct(s,check_inverse=True):
    bn.exact(s,('schema','entry','packages','types','role_scope','port_encoding','invoke_encoding','retired_ports','next_port_serial','retired_fields','constraints'))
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
    orig,dviews=views(b);tp.verify(bn.port_view(dviews),pr);scope=set(ds)
    for f,fn in ds.items():
        for field in ('body','returns','exits','type_params'):
            if field in fn:fn[field]=visit(fn[field],f,pr,False,scope)
    # Actual strict semantics and role boundary validation, including local refs.
    b['constraints']=constraint_wire(s['constraints'],pr,False)
    lower(b)
    if check_inverse:need(canon(direct_from_wire(b,pr,labels,fr))==canon(s),'E_DIFF','canonical direct source inverse differs (no ambiguous compatibility)')
    return b,pr,labels

def views(s):
    bn.exact(s,('schema','entry','packages','types','role_scope','constraints'))
    need(s['schema']==SCHEMA and s['types']=={} and s['role_scope']==[],'E_SCOPE','explicit ordinary guarded state cut; role composition not admitted')
    return bn.source_views({'schema':'bind-bundle-v1','entry':s['entry'],'packages':s['packages']})
def pinned_id(f):
    need(type(f)is str and '::'in f and f.split('::',1)[0].count('@')==1,'E_REF','exact qualified DefID')
    pkg,member=f.split('::',1);p,v=pkg.split('@');return {'package':p,'version':v,'def':member}
def qualified_id(d):
    bn.exact(d,('package','version','def'));need(all(type(x)is str and x for x in d.values()),'E_REF','exact pinned DefID')
    return d['package']+'@'+d['version']+'::'+d['def']
def constraint_wire(cs,pr,forward):
    need(type(cs)is dict and 0<len(cs)<=32,'E_SCOPE','explicit bounded existing commit constraints')
    out={}
    for cid,c in cs.items():
        bn.exact(c,('revision','target','boundary','predicate','bindings','atomic'))
        need(type(cid)is str and cid and c['boundary']=='commit' and type(c['revision'])is int and c['revision']>0 and type(c['atomic'])is str and c['atomic'],'E_SCOPE','exact ordinary commit relation')
        t=qualified_id(c['target'])if forward else c['target'];f=qualified_id(c['predicate'])if forward else c['predicate']
        need(t in pr['display'] and f in pr['display'],'E_REF','exact guarded target/predicate')
        pl=slots(pr,f);by=owner_ports(pr);edges=[];seen=set()
        for e in c['bindings']:
            bn.exact(e,('port' if forward else 'port_id','observe'));ob=e['observe'];bn.exact(ob,('kind','cell'))
            need(ob['kind']in ('before','tentative')and type(ob['cell'])is str and ob['cell'],'E_SCOPE','existing explicit commit CellID observation')
            p=e['port'] if forward else e['port_id']
            if forward:need(p in pl,'E_PORT','exact predicate input');q=pl[p]
            else:need(p in by and by[p]['definition_id']==f,'E_PORT','direct predicate PortID belongs to correct definition');q=by[p]['name']
            need(p not in seen,'E_PORT','duplicate constraint argument');seen.add(p);edges.append({'port_id'if forward else'port':q,'observe':copy.deepcopy(ob)})
        need(seen==set(pl if forward else pl.values()),'E_PORT','all exact predicate input edges required')
        out[cid]={**c,'target':t if forward else pinned_id(t),'predicate':f if forward else pinned_id(f),'bindings':edges}
    return out
def locations(defs):
    out={}
    def put(f,p,k):
        need((f,p)not in out,'E_DIFF','unique semantic location');out[f,p]=k;need(len(out)<=bn.NODE_LIMIT,'E_RESOURCE','stable node capacity')
    for f,fn in sorted(defs.items()):
        put(f,('body',),'block')
        for p,k,x in bn.walk(fn):
            if k=='expr':
                op=x['op'];need(op not in ('invoke','closure'),'E_SCOPE','no dynamic/heap callable in initial atomic cut')
                put(f,p,'expr')
                if op=='call':
                    bn.exact(x,('op','target','args'));need(all(type(e)is dict and set(e)=={'port','value'}for e in x['args']),'E_SCOPE','exact ordered call edges')
            elif k=='stmt':
                put(f,p,'stmt')
                if x['op']in ('activate','atomic'):
                    for z in ('body','else'):
                        if z in x:put(f,p+(z,),'block')
                if x['op']=='atomic':need(type(x.get('id'))is str and bool(x['id']),'E_SCOPE','explicit stable AtomicID')
                if x['op']=='spawn':need(all(type(e)is dict and set(e)=={'port','value'}for e in x['args']),'E_SCOPE','exact ordered spawn edges')
            elif k=='match_arm':
                put(f,p,'case');put(f,p+('body',),'block')
                if 'bind'in x:put(f,p+('bind',),'binder')
        if isinstance(fn.get('exits'),dict):
            for tag in fn['exits']:put(f,('exits',tag),'exit')
    return out
def lower(s):
    _,defs=views(s);locations(defs)
    return {'schema':'bind-bundle-v1','entry':s['entry'],'packages':s['packages'],'constraints':s['constraints']}
def initial(w):
    _,defs=views(w);r={'schema':REG,'next_id':1,'live':{},'retired':[]}
    for (f,p),k in sorted(locations(defs).items(),key=lambda z:tn.order_key(z[0])):bn.allocate(r,f,p,k)
    return r
def verify_registry(w,r):
    _,defs=views(w);bn.exact(r,('schema','next_id','live','retired'))
    need(r['schema']==REG and type(r['next_id'])is int and 1<=r['next_id']<=bn.NODE_LIMIT+1,'E_STORE','exact atomic stable registry')
    ids=list(r['live'])+r['retired'];need(len(set(ids))==len(ids) and sorted(tn.serial(i)for i in ids)==list(range(1,r['next_id'])),'E_STORE','retired identity reuse')
    got={}
    for i,v in r['live'].items():
        bn.exact(v,('definition_id','path','kind'));a=tn.loc(v);need(a not in got and v['kind']in tn.PREFIX and i[0]==tn.PREFIX[v['kind']],'E_STORE','exact unique stable node');got[a]=v['kind']
    need(got==locations(defs),'E_STORE','exact stable registry coverage');return r
def query(s,req):
    from flat_profile import pin
    rel=req.get('relation');w,pr,labels=wire_from_direct(s['source']);r=verify_registry(w,s['relation_report']['identity_registry']);defs=defs_raw(s['source']);row={'ok':True,'program':pin(s)}
    if rel=='node':
        bn.exact(req,('relation','node_id'),('max_bytes',));i=req['node_id'];v=tn.resolve(r,i);x=at(defs[v['definition_id']],v['path']);row['node']={'node_id':i,**v,'value':x,'node_sha':sha(x)}
    elif rel=='node-list':
        bn.exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];need(f in defs,'E_REF','exact DefID');row['nodes']=[{'node_id':i,**v,'node_sha':sha(at(defs[f],v['path']))}for i,v in r['live'].items() if v['definition_id']==f]
    elif rel=='standard-definition':
        bn.exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];need(f in defs,'E_REF','exact DefID');row.update(definition_id=f,definition_sha256=sha(defs[f]),source_object=defs[f])
    elif rel=='standard-ports':
        bn.exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];need(f in defs,'E_REF','exact DefID');row['ports']=[{'port_identity':i,**defs[f]['ports'][i]}for i in defs[f]['port_display_order']]
    elif rel=='standard-project':
        bn.exact(req,('relation',),('max_bytes',));row.update(standard='bind-0.1-candidate',definition_count=len(defs),package_count=len(s['source']['packages']),node_count=len(r['live']),port_count=len(pr['live']),constraint_count=len(s['source']['constraints']),role_count=0,call_binding_encoding=ENC,invoke_encoding=INV,identity_registry_sha256=sha(r),port_registry_sha256=sha(pr),transport_source_sha256=sha(lower(w)))
    elif rel=='standard-constraints':
        bn.exact(req,('relation',),('max_bytes',));row['constraints']=s['source']['constraints']
    else:raise Error('E_QUERY','explicit atomic standard query subset')
    need(len(canon(row))+1<=req.get('max_bytes',65536),'E_BUDGET','bounded standard atomic query');return row
