"""Versioned command adapter for the original typed Node Project; no new store.
Explicit one-port addition, old call-edge evaluation order unchanged.
All registered scopes, including each typed match arm, are enumerated exactly.
"""
from __future__ import annotations
import copy,re
from contextlib import contextmanager
from pathlib import Path
from experiments.object_view import need,Error,sha,canon,at
import hashlib
def file_sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
tn=None
PROFILE='bind.typed-signature-v1'
LIMIT_SITES=256

def components():
    return {'adapter_sha256':file_sha(Path(__file__).resolve()),'typed_node_profile_sha256':file_sha(Path(tn.__file__).resolve())}

def exact(x,keys,optional=()):
    need(isinstance(x,dict)and set(keys)<=set(x)<=set(keys)|set(optional),'E_EDIT','explicit exact typed signature fields required')

def draft(source,registry,pin,design):
    tn.verify(source,registry);exact(design,('definition_id','expected_definition_sha','port_id','type'),('body_leaf_id','old_body_leaf_sha','body_mode'))
    fid=design['definition_id'];need(isinstance(fid,str)and fid in source['defs'],'E_REFERENCE','exact target function')
    fn=source['defs'][fid];need(sha(fn)==design['expected_definition_sha'],'E_STALE','definition fingerprint differs')
    port=design['port_id'];need(isinstance(port,str)and bool(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}',port))and port not in fn['params'],'E_EDIT','new unique PortID')
    tn.type_value(design['type'])
    # No rebind/shadowing implicit introduction. Check target's real nodes,
    # not names in literals. Existing refs to missing port are impossible in
    # already accepted source, but a local bind/binder/closure may shadow it.
    inv={tn.loc(v):i for i,v in registry['live'].items()};sites=[];body=None
    for i,r in registry['live'].items():
        f,p=tn.loc(r);x=tn.node(source,r)
        if f==fid:
            if r['kind']=='binder':need(x!=port,'E_EDIT','new port collides with payload binder')
            if r['kind']=='stmt':need(x.get('target')!=port,'E_EDIT','new port collides with target local binding')
        if r['kind']!='expr':continue
        if x['op']=='closure' and x['target']==fid:raise Error('E_DYNAMIC','closure captures target signature; cannot infer migration')
        if x['op']=='invoke':raise Error('E_DYNAMIC','dynamic invocation unsupported')
        if x['op']!='call'or x['target']!=fid:continue
        oldports=[e['port']for e in x['args']]
        need(len(oldports)==len(set(oldports))and set(oldports)==set(fn['params']),'E_DIFF','accepted old direct call edge set differs')
        sites.append({'call_node_id':i,'owner':f,'path':list(p),'old_node_sha':sha(x),'old_evaluation_order':oldports,'argument_nodes':{e['port']:{'node_id':inv[f,p+('args',j,'value')],'value':copy.deepcopy(e['value'])}for j,e in enumerate(x['args'])}})
    need(len(sites)<=LIMIT_SITES,'E_RESOURCE','too many exact signature sites')
    if 'body_leaf_id'in design or 'old_body_leaf_sha'in design or 'body_mode'in design:
        need('body_leaf_id'in design and 'old_body_leaf_sha'in design,'E_EDIT','complete exact body leaf selection')
        i=design['body_leaf_id'];r=tn.resolve(registry,i);f,p=tn.loc(r);x=tn.node(source,r)
        need(r['kind']=='expr'and f==fid and x['op']in ('const','ref')and sha(x)==design['old_body_leaf_sha'],'E_STALE','exact body leaf selection differs')
        need(not any(s['owner']==fid and tn.prefix(tuple(s['path']),p)for s in sites),'E_EDIT','body leaf cannot overwrite a preserved old migrated argument')
        mode=design.get('body_mode','replace_with_port');need(mode in ('replace_with_port','add_new_port'),'E_EDIT','explicit body leaf mode')
        need(mode!='add_new_port' or design['type']=='i64','E_TYPE','explicit integer add requires new i64 port')
        body={'node_id':i,'old_node_sha':sha(x),'value':copy.deepcopy(x),'path':list(p),'mode':mode}
    return {'schema':PROFILE,'program':copy.deepcopy(pin),'design':copy.deepcopy(design),'definition_sha':sha(fn),'existing_ports':copy.deepcopy(fn['params']),'existing_exits':copy.deepcopy(fn.get('exits')),'sites':sorted(sites,key=lambda v:tn.serial(v['call_node_id'])),'body_leaf':body,'identity_registry_sha256':sha(registry),'components':components(),'coverage':'all admitted static call expressions; closures to target/invoke rejected; no argument reorder'}

def complete(source,reg,d,bindings):
    need(components()==d['components'],'E_ENGINE','typed signature adapter pin differs')
    need(isinstance(bindings,list)and len(bindings)<=LIMIT_SITES,'E_EDIT','explicit bindings list required')
    target=d['design']['definition_id'];port=d['design']['port_id'];site={s['call_node_id']:s for s in d['sites']};got={}
    for b in bindings:
        exact(b,('call_node_id','old_node_sha'),('value','copy_leaf_port'))
        i=b['call_node_id'];need(i in site and i not in got and b['old_node_sha']==site[i]['old_node_sha'],'E_STALE','exact distinct call and old fingerprint required')
        need(('value'in b)!=('copy_leaf_port'in b),'E_EDIT','one explicit binding method')
        if 'value'in b:
            v=b['value'];need(isinstance(v,dict)and v.get('op')in ('const','ref'),'E_SCOPE','explicit leaf constant or reference required')
            exact(v,('op','value')if v['op']=='const'else('op','id'))
        else:
            op=b['copy_leaf_port'];s=site[i];need(isinstance(op,str)and op in s['argument_nodes'],'E_REFERENCE','exact existing port required')
            v=s['argument_nodes'][op]['value'];need(v.get('op')in ('const','ref'),'E_SCOPE','copy only existing literal/reference, not arbitrary expression')
            # A later old edge could alter the referenced state. Restrict
            # all following edges to pure leaves before re-reading a ref.
            j=s['old_evaluation_order'].index(op)
            need(v['op']=='const' or all(s['argument_nodes'][p]['value']['op']in ('const','ref')for p in s['old_evaluation_order'][j+1:]),'E_SCOPE','reference may change before append; explicit binding required')
        got[i]=copy.deepcopy(v)
    need(set(got)==set(site),'E_PENDING','new port must bind every exact static call site')
    b=copy.deepcopy(source);r=copy.deepcopy(reg);b['defs'][target]['params'][port]=copy.deepcopy(d['design']['type'])
    for i,s in site.items():
        p=tuple(s['path']);f=s['owner'];node=at(b['defs'][f],p);node['args'].append({'port':port,'value':got[i]})
    body=d['body_leaf']
    if body:
        p=tuple(body['path']);v={'op':'ref','id':port}
        if body['mode']=='add_new_port':v={'op':'prim','name':'add','args':[copy.deepcopy(body['value']),v]}
        at(b['defs'][target],p[:-1])[p[-1]]=v
    # Exact inverse transport check: undo only admitted new edges and optional
    # leaf edit on a private verification copy. Handles nested old calls
    # without mistaking their deliberate appended leaf for argument replacement.
    restored=copy.deepcopy(b)
    for s in sorted(site.values(),key=lambda v:len(v['path']),reverse=True):
        q=at(restored['defs'][s['owner']],s['path'])
        need(q['op']=='call'and q['args'][-1]['port']==port,'E_DIFF','append witness differs')
        q['args'].pop()
    if body:at(restored['defs'][target],body['path'][:-1])[body['path'][-1]]=copy.deepcopy(body['value'])
    del restored['defs'][target]['params'][port]
    need(canon(restored)==canon(source),'E_DIFF','inverse transport changed old source facts')
    wanted=tn.locations(b);have={tn.loc(v):v['kind']for v in r['live'].values()}
    need(all(wanted.get(loc)==k for loc,k in have.items()),'E_DIFF','old stable location changed')
    allocated=[]
    for (f,p),k in sorted(wanted.items(),key=lambda z:tn.order_key(z[0])):
        if (f,p)not in have:allocated.append(tn.allocate(r,f,p,k))
    tn.verify(b,r)
    inv={tn.loc(v):i for i,v in r['live'].items()};migration=[];unchanged=0
    touched=[(s['owner'],tuple(s['path']))for s in site.values()]
    if body:touched.append((target,tuple(body['path'])))
    for i,old in reg['live'].items():
        f,p=tn.loc(old);need(r['live'][i]==old,'E_DIFF','stable identity moved unexpectedly')
        if not any(f==g and tn.prefix(p,q)for g,q in touched):
            need(sha(tn.node(source,old))==sha(tn.node(b,r['live'][i])),'E_DIFF','unaffected old subtree differs');unchanged+=1
    for i,s in site.items():
        f,p=s['owner'],tuple(s['path']);old=at(source['defs'][f],p);new=at(b['defs'][f],p)
        need([e['port']for e in new['args'][:-1]]==[e['port']for e in old['args']] and new['args'][-1]['port']==port,'E_DIFF','old argument edge order changed')
        args={}
        for j,e in enumerate(old['args']):
            oldid=s['argument_nodes'][e['port']]['node_id'];need(inv[f,p+('args',j,'value')]==oldid,'E_DIFF','old argument NodeID differs');args[e['port']]=oldid
        migration.append({'owner':f,'call_node_id':i,'before':s['old_evaluation_order'],'after':s['old_evaluation_order']+[port],'old_argument_nodes':args,'new_argument_node_id':inv[f,p+('args',len(old['args']),'value')],'new_value':copy.deepcopy(got[i])})
    need(source['defs'][target].get('exits')==b['defs'][target].get('exits'),'E_DIFF','typed exit declaration changed')
    change={'definition_id':target,'operation':'typed_signature_add_port_v1','port_id':port,'body_leaf_id':body['node_id']if body else None,'direct_call_migrations':migration,'preserved_node_count':len(reg['live']),'exact_subtree_checks':unchanged,'retired_node_ids':[],'allocated_node_ids':allocated,'old_exit_map_unchanged':True,'signature_draft_sha256':sha(d),'components':d['components'],'old_registry_sha256':sha(reg),'new_registry_sha256':sha(r),'evaluation_order':'existing edges exact; new leaf appended; params map has no declaration/display ordering'}
    return b,r,change

@contextmanager
def scoped(d,bindings,expected):
    original=tn.apply;need(original.__module__==tn.__name__,'E_ENGINE','unexpected typed node planner')
    request={'op':'typed_signature_add_port_v1','draft_sha256':sha(d),'bindings':copy.deepcopy(bindings),'components':d['components']}
    def apply(source,req,reg):
        need(canon(req)==canon(request),'E_EDIT','unexpected typed signature request')
        b,r,c=complete(source,reg,d,bindings)
        need((sha(b),sha(r),sha(c))==expected,'E_GATE','typed signature candidate differs during original gate')
        return b,r,c
    tn.apply=apply
    try:yield request
    finally:tn.apply=original

def register(subs):
    p=subs.add_parser('typed-signature',help='explicit atomic typed stable-node signature addition')
    sub=p.add_subparsers(dest='typed_signature_action',required=True)
    for action in ('draft','preview','commit'):
        q=sub.add_parser(action);q.add_argument('--workspace',type=Path,required=True);q.add_argument('--pin',type=Path,required=True)
        r=q.add_mutually_exclusive_group(required=True);r.add_argument('--request');r.add_argument('--request-file',type=Path)
        if action=='commit':q.add_argument('--preview-token',required=True);q.add_argument('--candidate-sha256',required=True)

def invoke(args,Workspace,exact_config,read_json,request_value):
    action=args.typed_signature_action;c=exact_config(args.workspace);need(c.get('edit_profile')=='typed-node-edit-v1','E_SCOPE','explicit existing typed-node-edit-v1 workspace required')
    ws=Workspace(c,write=action=='commit')
    global tn
    import typed_node_profile as tn
    try:
        need(type(ws.impl.profile)is tn.TypedNodeProfile,'E_ENGINE','same typed Project profile required')
        pin=read_json(args.pin);snap=ws.read(pin);source=snap['source'];reg=snap['relation_report']['identity_registry'];packet=request_value(args)
        if action=='draft':
            d=draft(source,reg,pin,packet);return {'ok':True,'program':pin,'draft':d,'draft_sha256':sha(d)},0
        exact(packet,('design','draft_sha256','bindings'))
        d=draft(source,reg,pin,packet['design']);need(sha(d)==packet['draft_sha256'],'E_STALE','draft differs from current authoritative ports/calls')
        b,r,change=complete(source,reg,d,packet['bindings']);expected=(sha(b),sha(r),sha(change))
        with scoped(d,packet['bindings'],expected)as req:
            pv=ws.preview(pin,req)
            need(pv['candidate_source_sha256']==expected[0] and sha(pv['identity_registry'])==expected[1] and sha(pv['change'])==expected[2],'E_GATE','original typed Project preview differs')
            if action=='preview':return {'ok':True,'program':pin,'preview':pv,'draft_sha256':sha(d)},0
            need(pv['preview_token'] is not None,'E_RECONFIRM','independent approval differs')
            need(args.candidate_sha256==expected[0] and args.preview_token==pv['preview_token'],'E_STALE','exact checked candidate required')
            new,gate=ws.commit(pin,req,args.preview_token,False);need(new['source_sha256']==expected[0]and gate['program_sha']==expected[0]and gate['status']=='tested','E_GATE','actual publication differs')
            return {'ok':True,'program':new,'previous_program':pin,'signature_change':change,'gate':gate,'status':'committed'},0
    finally:ws.close()
