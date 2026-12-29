"""Explicit scoped typed signature deletion, original typed Project authority.
No dead-code/side-effect inference. Only checked scalar literal/ref arguments
may be discarded. All surviving old edges retain order and stable identity.
"""
from __future__ import annotations
import copy,hashlib
from contextlib import contextmanager
from pathlib import Path
from experiments.object_view import need,Error,sha,canon,at
tn=None
PROFILE='bind.typed-signature-delete-v1'
LIMIT=256
SCALARS={'i64','bool','text','unit'}

def exact(x,k):
    need(isinstance(x,dict)and set(x)==set(k),'E_EDIT','explicit exact delete-signature fields required')

def components():
    return {'adapter_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'typed_node_profile_sha256':hashlib.sha256(Path(tn.__file__).read_bytes()).hexdigest()}

def safe_leaf(v):
    return isinstance(v,dict)and (set(v)=={'op','id'}and v['op']=='ref'and isinstance(v['id'],str)or set(v)=={'op','value'}and v['op']=='const'and type(v['value'])in (str,int,bool,type(None)))

def draft(source,reg,pin,design):
    tn.verify(source,reg);exact(design,('definition_id','expected_definition_sha','port_id'))
    fid=design['definition_id'];need(isinstance(fid,str)and fid in source['defs'],'E_REFERENCE','exact target definition')
    fn=source['defs'][fid];need(sha(fn)==design['expected_definition_sha'],'E_STALE','definition fingerprint differs')
    port=design['port_id'];need(isinstance(port,str)and port in fn['params'],'E_REFERENCE','exact existing port required')
    ty=fn['params'][port];need(isinstance(ty,str)and ty in SCALARS,'E_SCOPE','only ordinary scalar parameter may be deleted; resource/composite semantics not inferred')
    sites=[];refs=[];inv={tn.loc(v):i for i,v in reg['live'].items()}
    for i,r in reg['live'].items():
        f,p=tn.loc(r);v=tn.node(source,r)
        # No speculative name resolution through local shadowing/rebinding.
        if f==fid and r['kind']=='binder':need(v!=port,'E_SCOPE','port name shadowed by case payload; explicit lexical migration not admitted')
        if f==fid and r['kind']=='stmt':need(v.get('target')!=port,'E_SCOPE','port name rebound or unbound; explicit lexical migration not admitted')
        if r['kind']!='expr':continue
        if v['op']=='invoke'or v['op']=='closure'and v['target']==fid:raise Error('E_DYNAMIC','dynamic/capture signature dependency not admitted')
        if f==fid and v['op']=='ref'and v['id']==port:refs.append({'node_id':i,'owner':f,'path':list(p),'old_node_sha':sha(v)})
        if v['op']!='call'or v['target']!=fid:continue
        order=[a['port']for a in v['args']];need(len(order)==len(set(order))and set(order)==set(fn['params']),'E_DIFF','accepted old call edge set differs')
        j=order.index(port);arg=v['args'][j]['value']
        need(safe_leaf(arg),'E_EFFECT','deleted argument is not an exact scalar literal/reference; evaluation may have effects, trap or other unknown semantics')
        a=inv[f,p+('args',j,'value')]
        sites.append({'call_node_id':i,'owner':f,'path':list(p),'old_node_sha':sha(v),'old_evaluation_order':order,'removed_argument_node_id':a,'removed_argument_sha':sha(arg),'removed_argument_value':copy.deepcopy(arg),'argument_index':j,'surviving_argument_nodes':{e['port']:inv[f,p+('args',k,'value')]for k,e in enumerate(v['args'])if k!=j}})
    # Body reference inside the deleted edge itself is retired, not migrated.
    removed={s['removed_argument_node_id']for s in sites}
    refs=[r for r in refs if r['node_id']not in removed]
    need(len(sites)+len(refs)<=LIMIT,'E_RESOURCE','too many exact signature interactions')
    return {'schema':PROFILE,'program':copy.deepcopy(pin),'design':copy.deepcopy(design),'removed_type':ty,'sites':sorted(sites,key=lambda x:tn.serial(x['call_node_id'])),'body_references':sorted(refs,key=lambda x:tn.serial(x['node_id'])),'identity_registry_sha256':sha(reg),'components':components(),'scope':'all admitted static direct calls, explicit safe scalar leaf deletion; all other evaluation refused'}

def complete(source,reg,d,confirmations,replacements):
    need(d['components']==components(),'E_ENGINE','delete signature adapter differs')
    need(isinstance(confirmations,list)and isinstance(replacements,list)and len(confirmations)+len(replacements)<=LIMIT,'E_EDIT','bounded exact site confirmations and body replacements')
    sites={s['call_node_id']:s for s in d['sites']};refs={r['node_id']:r for r in d['body_references']};checked=set();rep={}
    for c in confirmations:
        exact(c,('call_node_id','old_node_sha','removed_argument_node_id','removed_argument_sha'))
        i=c['call_node_id'];need(isinstance(i,str)and i in sites and i not in checked,'E_STALE','exact distinct call confirmation required')
        s=sites[i];need(all(c[k]==s[k]for k in c),'E_STALE','deleted argument or call fingerprint differs');checked.add(i)
    need(checked==set(sites),'E_PENDING','explicitly confirm every deleted call argument')
    for b in replacements:
        exact(b,('node_id','old_node_sha','value'))
        i=b['node_id'];need(isinstance(i,str)and i in refs and i not in rep and b['old_node_sha']==refs[i]['old_node_sha'],'E_STALE','exact distinct body reference selection required')
        v=b['value'];need(safe_leaf(v),'E_SCOPE','explicit scalar literal/reference replacement required')
        need(v.get('op')!='ref'or v['id']!=d['design']['port_id'],'E_REF','removed port cannot remain as replacement')
        rep[i]=copy.deepcopy(v)
    need(set(rep)==set(refs),'E_PENDING','explicitly replace every surviving reference to removed parameter')
    f=d['design']['definition_id'];port=d['design']['port_id'];b=copy.deepcopy(source);r=copy.deepcopy(reg)
    for i,ref in refs.items():
        p=ref['path'];at(b['defs'][f],p[:-1])[p[-1]]=rep[i]
    # Nested calls: change deepest first while all old parent paths remain exact.
    for s in sorted(sites.values(),key=lambda v:len(v['path']),reverse=True):
        node=at(b['defs'][s['owner']],s['path']);j=s['argument_index'];need(node['args'][j]['port']==port,'E_DIFF','removed edge changed')
        del node['args'][j]
    del b['defs'][f]['params'][port]
    # Independent inverse transport check: reinsert ancestors first,
    # reconstruct all old positions, restore only explicit reference edits.
    restored=copy.deepcopy(b);restored['defs'][f]['params'][port]=copy.deepcopy(d['removed_type'])
    for s in sorted(sites.values(),key=lambda v:len(v['path'])):
        node=at(restored['defs'][s['owner']],s['path']);node['args'].insert(s['argument_index'],{'port':port,'value':copy.deepcopy(s['removed_argument_value'])})
    for i,ref in refs.items():
        p=ref['path'];at(restored['defs'][f],p[:-1])[p[-1]]={'op':'ref','id':port}
    need(canon(restored)==canon(source),'E_DIFF','inverse delete transport changed old source facts')
    retired=[];old_registry=reg['live'];touched=[(s['owner'],tuple(s['path']))for s in sites.values()]+[(f,tuple(v['path']))for v in refs.values()];changed_paths=0;exactcount=0
    for i,v in list(r['live'].items()):
        owner,p=tn.loc(v);path=list(p);drop=False
        for s in sites.values():
            if s['owner']!=owner:continue
            q=tuple(s['path'])+('args',)
            if not tn.prefix(q,p)or len(p)<=len(q):continue
            ix=p[len(q)];need(type(ix)is int,'E_DIFF','call edge index invalid')
            if ix==s['argument_index']:
                need(i==s['removed_argument_node_id'] and len(p)==len(q)+2,'E_DIFF','deleted arg is not exact single leaf');drop=True;break
            if ix>s['argument_index']:path[len(q)]-=1
        if drop:del r['live'][i];r['retired'].append(i);retired.append(i);continue
        v['path']=path
        if path!=list(p):changed_paths+=1
        if not any(owner==g and tn.prefix(p,q)for g,q in touched):
            need(sha(tn.node(source,old_registry[i]))==sha(tn.node(b,v)),'E_DIFF','unaffected old subtree differs');exactcount+=1
    need(set(retired)=={s['removed_argument_node_id']for s in sites.values()},'E_DIFF','deleted argument identity accounting differs')
    tn.verify(b,r);inv={tn.loc(v):i for i,v in r['live'].items()};migration=[]
    for i,s in sites.items():
        owner,p=tn.loc(r['live'][i]);node=tn.node(b,r['live'][i]);order=[q['port']for q in node['args']]
        expected=[q for q in s['old_evaluation_order']if q!=port];need(order==expected,'E_DIFF','surviving edge evaluation order differs')
        for j,po in enumerate(order):need(inv[owner,p+('args',j,'value')]==s['surviving_argument_nodes'][po],'E_DIFF','surviving argument identity differs')
        migration.append({'owner':owner,'call_node_id':i,'before':s['old_evaluation_order'],'after':order,'retired_argument_node_id':s['removed_argument_node_id'],'surviving_argument_nodes':s['surviving_argument_nodes']})
    need(b['defs'][f].get('exits')==source['defs'][f].get('exits'),'E_DIFF','typed exits changed')
    change={'definition_id':f,'operation':'typed_signature_delete_port_v1','removed_port_id':port,'removed_type':d['removed_type'],'direct_call_migrations':migration,'body_replaced_node_ids':list(rep),'preserved_node_count':len(reg['live'])-len(retired),'retired_node_ids':retired,'allocated_node_ids':[],'shifted_node_paths':changed_paths,'exact_subtree_checks':exactcount,'old_registry_sha256':sha(reg),'new_registry_sha256':sha(r),'signature_draft_sha256':sha(d),'components':d['components'],'evaluation_order':'old edges minus explicitly confirmed effect-free leaf; other order unchanged; body refs replaced explicitly; no port tombstone registry beyond node IDs'}
    return b,r,change

@contextmanager
def scoped(d,confirmations,replacements,expect):
    original=tn.apply;need(original.__module__==tn.__name__,'E_ENGINE','unexpected typed planner')
    request={'op':'typed_signature_delete_port_v1','draft_sha256':sha(d),'confirmations':copy.deepcopy(confirmations),'replacements':copy.deepcopy(replacements),'components':d['components']}
    def apply(s,req,r):
        need(canon(req)==canon(request),'E_EDIT','unexpected delete signature request')
        x,y,z=complete(s,r,d,confirmations,replacements)
        need((sha(x),sha(y),sha(z))==expect,'E_GATE','delete candidate differs during original gate');return x,y,z
    tn.apply=apply
    try:yield request
    finally:tn.apply=original

def register(subs):
    p=subs.add_parser('typed-signature-delete',help='atomic explicit typed stable-node signature deletion')
    sub=p.add_subparsers(dest='typed_signature_delete_action',required=True)
    for a in ('draft','preview','commit'):
        q=sub.add_parser(a);q.add_argument('--workspace',type=Path,required=True);q.add_argument('--pin',type=Path,required=True)
        r=q.add_mutually_exclusive_group(required=True);r.add_argument('--request');r.add_argument('--request-file',type=Path)
        if a=='commit':q.add_argument('--preview-token',required=True);q.add_argument('--candidate-sha256',required=True)

def invoke(args,Workspace,exact_config,read_json,request_value):
    action=args.typed_signature_delete_action;c=exact_config(args.workspace);need(c.get('edit_profile')=='typed-node-edit-v1','E_SCOPE','explicit typed node workspace required')
    ws=Workspace(c,write=action=='commit')
    global tn
    import typed_node_profile as tn
    try:
        need(type(ws.impl.profile)is tn.TypedNodeProfile,'E_ENGINE','same exact typed Project required')
        pin=read_json(args.pin);snap=ws.read(pin);s=snap['source'];r=snap['relation_report']['identity_registry'];packet=request_value(args)
        if action=='draft':
            d=draft(s,r,pin,packet);return {'ok':True,'program':pin,'draft':d,'draft_sha256':sha(d)},0
        exact(packet,('design','draft_sha256','confirmations','replacements'))
        d=draft(s,r,pin,packet['design']);need(sha(d)==packet['draft_sha256'],'E_STALE','exact current delete draft required')
        b,n,c=complete(s,r,d,packet['confirmations'],packet['replacements']);expected=(sha(b),sha(n),sha(c))
        with scoped(d,packet['confirmations'],packet['replacements'],expected)as req:
            p=ws.preview(pin,req);need(p['candidate_source_sha256']==expected[0]and sha(p['identity_registry'])==expected[1]and sha(p['change'])==expected[2],'E_GATE','actual typed Project preview differs')
            if action=='preview':return {'ok':True,'program':pin,'preview':p,'draft_sha256':sha(d)},0
            need(p['preview_token']is not None,'E_RECONFIRM','independent approval differs');need(args.candidate_sha256==expected[0]and args.preview_token==p['preview_token'],'E_STALE','exact previously checked candidate required')
            new,gate=ws.commit(pin,req,args.preview_token,False);need(new['source_sha256']==expected[0]and gate['program_sha']==expected[0]and gate['status']=='tested','E_GATE','actual publication differs')
            return {'ok':True,'program':new,'previous_program':pin,'signature_change':c,'gate':gate,'status':'committed'},0
    finally:ws.close()
