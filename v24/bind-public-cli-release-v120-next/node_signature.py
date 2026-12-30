"""Stable-node identity transport through the real existing signature planner.

The V29 profile stays byte-identical. Its original Project dispatch invokes an
exact scoped planner only within this command, as the existing signature
adapter already does for semantic-edit-v1. No separate candidate authority.
"""
from __future__ import annotations
import copy
from pathlib import Path
from contextlib import contextmanager
import signature_draft as sd
from experiments.object_view import Error,need,canon,sha,at

def components():
    return {'node_signature_adapter_sha256':sd.raw(Path(__file__).resolve()),'node_profile_sha256':sd.raw(Path(ne.__file__).resolve())}

def make_draft(source,reg,pin,request,sem):
    ne.verify(source,reg)
    need(isinstance(request,dict),'E_EDIT','stable node signature request')
    normalized=copy.deepcopy(request)
    body=request.get('body_edit');body_id=None
    if body is not None:
        need(sd.exact(body,{'node_id','old_node_sha','value'}),'E_EDIT','signature body edit requires stable NodeID, not array offset')
        body_id=body['node_id'];row=ne.resolve(reg,body_id)
        need(row['kind']=='expr'and row['definition_id']==request['definition_id']and sha(ne.node(source,row))==body['old_node_sha'],'E_STALE','signature body NodeID/version differs')
        normalized['body_edit']={'relative_path':row['path'],'old_node_sha':body['old_node_sha'],'value':copy.deepcopy(body['value'])}
    # Node-only profile has never supported port deletion. Existing source
    # plus the exact old signature planner proves new PortID uniqueness.
    old=sd.create_draft(source,None,pin,normalized,sem)
    inverse={ne.loc(v):i for i,v in reg['live'].items()};sites=[]
    for s in old['sites']:
        f,p=s['owner'],tuple(s['relative_path']);cid=inverse[f,p]
        n=ne.node(source,reg['live'][cid])
        sites.append({'site_id':s['site_id'],'call_node_id':cid,'argument_node_ids':{e['port']:inverse[f,p+('args',j,'value')]for j,e in enumerate(n['args'])}})
    return {'schema':'bind.node-signature-draft-v1','program':copy.deepcopy(pin),'request':copy.deepcopy(request),'planner_draft':old,'identity_registry_sha256':sha(reg),'components':components(),'sites':sites,'body_node_id':body_id,'status':old['status']}

def state(d,doc):
    need(sd.exact(doc,{'schema','draft_sha256','bindings'})and doc['schema']=='bind.node-signature-bindings-v1'and doc['draft_sha256']==sha(d)and isinstance(doc['bindings'],list)and len(doc['bindings'])<=sd.MAX_SITES,'E_STALE','bindings must select exact node signature draft')
    old=d['planner_draft'];sites={s['site_id']:s for s in d['sites']};inner={s['site_id']:s for s in old['sites']};rows=[]
    for x in doc['bindings']:
        need(sd.exact(x,{'site_id','call_node_id','old_node_sha','value'}),'E_EDIT','explicit site binding uses stable call NodeID')
        s=sites.get(x['site_id']);need(s and s['call_node_id']==x['call_node_id'],'E_STALE','call NodeID does not match exact draft')
        q=inner[x['site_id']];rows.append({'site_id':x['site_id'],'owner':q['owner'],'relative_path':q['relative_path'],'old_node_sha':x['old_node_sha'],'value':x['value']})
    st,bindings=sd.binding_state(old,{'schema':'bind.signature-bindings-v1','draft_sha256':sha(old),'bindings':rows})
    return {**st,'draft_sha256':sha(d)},bindings

def transport(source,candidate,registry,draft,old_change,trace):
    ne.verify(source,registry);r=copy.deepcopy(registry);wanted=ne.locations(candidate)
    derived='derivation' in draft['request'];body=draft['body_node_id'];bodyloc=ne.loc(r['live'][body])if body else None
    byowner={}
    for t in trace:byowner.setdefault(t['owner'],[]).append(t)
    touched=set(byowner);retired=[];preserved=[];exact_count=0
    oldsites={s['site_id']:s for s in draft['sites']}
    oldpaths={(s['owner'],tuple(s['relative_path']))for s in draft['planner_draft']['sites']}
    # Old semantic positions are accounted for exactly once by the explicit
    # trace of old lowering, not matched by node hashes or equal strings.
    for i,v in list(r['live'].items()):
        f,p=ne.loc(v);old_obj=ne.node(source,v)
        if bodyloc and f==bodyloc[0]and p!=bodyloc[1]and ne.prefix(bodyloc[1],p):
            del r['live'][i];r['retired'].append(i);retired.append(i);continue
        if derived and f in touched and p!=('body',):
            matches=[]
            for t in byowner[f]:
                a=tuple(t['old_path']);b=tuple(t['new_path'])
                if p==a or t['mode']=='whole_subtree'and ne.prefix(a,p):
                    matches.append((b+p[len(a):],t['mode']))
            need(len(matches)==1,'E_DIFF','old NodeID has absent or ambiguous lowering witness: '+i)
            path,mode=matches[0]
            if mode=='whole_subtree':
                need(sha(old_obj)==sha(at(candidate['defs'][f],path)),'E_DIFF','captured old subtree differs: '+i);exact_count+=1
        else:
            path=p
            # No migration site or target-body edit is an ancestor of an
            # untouched node; preserve exact value. Block/root ancestors may
            # change due to appended edges or relocated descendants.
            may_change=any(f==of and ne.prefix(p,op)for of,op in oldpaths)or (bodyloc and f==bodyloc[0]and ne.prefix(p,bodyloc[1]))or (derived and f in touched)
            if not may_change:need(sha(old_obj)==sha(at(candidate['defs'][f],path)),'E_DIFF','unaffected stable node content differs: '+i);exact_count+=1
        need(wanted.get((f,path))==v['kind'],'E_DIFF','lowered stable node kind/location differs')
        v['path']=list(path);preserved.append(i)
    have={ne.loc(v):v['kind']for v in r['live'].values()}
    need(len(have)==len(r['live']),'E_DIFF','distinct old NodeIDs collided in candidate')
    allocated=[]
    for (f,p),kind in sorted(wanted.items(),key=lambda x:ne.order_key(x[0])):
        if (f,p)not in have:allocated.append(ne.new_id(r,f,p,kind))
    ne.verify(candidate,r)
    # Independent cross-check call IDs against actual migration row and old
    # argument IDs against the corresponding captured/eager edge.
    migration=[]
    for m in old_change['direct_call_migrations']:
        s=oldsites[m['site_id']];cid=s['call_node_id'];f,p=ne.loc(r['live'][cid])
        newp=tuple(m.get('new_path',m['path']))
        need(f==m['from']and p==newp and sha(ne.node(candidate,r['live'][cid]))==m['new_node_sha'],'E_DIFF','actual migrated call identity differs')
        call=ne.node(candidate,r['live'][cid]);args={}
        for j,port in enumerate(m['before']):
            i=s['argument_node_ids'][port];argrow=r['live'][i];af,ap=ne.loc(argrow)
            need(af==f,'E_DIFF','argument identity moved to another definition')
            if derived:
                # Actual old expression was lifted once to the value of a
                # fresh capture bind; the NEW call edge is just its ref.
                need(len(ap)==3 and ap[0]=='body'and ap[2]=='value','E_DIFF','old argument root was not captured once')
                stmt=at(candidate['defs'][f],ap[:-1])
                need(stmt['op']=='bind'and stmt['target']==call['args'][j]['value']['id']==m['captured_ports'][port],'E_DIFF','old argument capture ref differs')
            else:need(ap==p+('args',j,'value'),'E_DIFF','old argument edge moved/reordered')
            args[port]={'node_id':i,'current_path':list(ap)}
        migration.append({**m,'call_node_id':cid,'preserved_argument_nodes':args})
    need(len(preserved)+len(retired)==len(registry['live']),'E_DIFF','incomplete original node identity accounting')
    return r,{'definition_id':draft['request']['definition_id'],'operation':'stable_node_signature_add','changed_definitions':old_change['changed_definitions'],'direct_call_migrations':migration,'retired_node_ids':retired,'allocated_node_ids':allocated,'preserved_node_count':len(preserved),'old_node_count':len(registry['live']),'exact_subtree_checks':exact_count,'lowering_trace':trace,'signature_draft_sha256':sha(draft),'components':draft['components'],'base_identity_registry_sha256':sha(registry),'candidate_identity_registry_sha256':sha(r),'scope':'exact old-to-new lowering witnesses; no structural matching guesses'}

def complete(source,reg,d,bindings,sem):
    need(components()==d['components'],'E_ENGINE','stable signature adapter/profile bytes changed')
    old=d['planner_draft'];trace=[]
    req={'op':'signature_add_bound_v1','draft_sha256':sha(old),'site_bindings':bindings,'request':copy.deepcopy(old['request']),'components':old['components']}
    b,c=sd.complete_plan(source,None,old,req,sem,identity_trace=trace)
    r,change=transport(source,b,reg,d,c,trace)
    return b,r,change

@contextmanager
def scoped(d,bindings,expected_source,expected_registry,expected_change,sem):
    original=ne.apply
    need(original.__module__==ne.__name__,'E_ENGINE','unexpected stable node planner')
    request={'op':'node_signature_add_v1','draft_sha256':sha(d),'bindings':copy.deepcopy(bindings),'components':d['components']}
    def apply(source,req,reg):
        need(canon(req)==canon(request),'E_EDIT','unexpected node signature request')
        b,r,c=complete(source,reg,d,bindings,sem)
        need(sha(b)==expected_source and sha(r)==expected_registry and canon(c)==canon(expected_change),'E_GATE','node signature candidate changed during actual gate')
        return b,r,c
    ne.apply=apply
    try:yield request
    finally:ne.apply=original

def invoke(args,Workspace,c,read_json,request_value):
    op=args.signature_action;ws=Workspace(c,write=op=='commit')
    try:
        global ne
        import node_edit_profile as ne
        import semantic_edit as sem
        need(type(ws.impl.profile)is ne.NodeEditProfile,'E_ENGINE','same stable node Project profile required')
        pin=read_json(args.pin);snap=ws.read(pin);source=snap['source'];reg=snap['relation_report']['identity_registry']
        if op=='draft':
            d=make_draft(source,reg,pin,request_value(args),sem)
            return {'ok':True,'program':pin,'draft':d,'draft_sha256':sha(d)},0
        supplied=read_json(args.draft)
        if sd.exact(supplied,{'ok','program','draft','draft_sha256'}):
            need(supplied['ok']is True and supplied['program']==pin and sha(supplied['draft'])==supplied['draft_sha256'],'E_STALE','node draft envelope differs');supplied=supplied['draft']
        need(isinstance(supplied,dict)and sd.h(args.expect_draft_sha256)and sha(supplied)==args.expect_draft_sha256 and supplied.get('program')==pin,'E_STALE','exact node draft and ProgramPin required')
        d=make_draft(source,reg,pin,supplied['request'],sem);need(canon(d)==canon(supplied),'E_STALE','node identity registry/draft differs')
        st,bindings=state(d,read_json(args.bindings))
        if st['status']!='bindings_complete_unchecked':
            need(op=='preview','E_PENDING','incomplete signature cannot commit')
            return {'ok':True,'program':pin,'draft_sha256':sha(d),'binding_state':st,'preview':None,'candidate_source_sha256':None},0
        b,r,change=complete(source,reg,d,bindings,sem);bs,rs=sha(b),sha(r)
        with scoped(d,bindings,bs,rs,change,sem)as req:
            pv=ws.preview(pin,req)
            need(pv['candidate_source_sha256']==bs and sha(pv['identity_registry'])==rs and canon(pv['change'])==canon(change),'E_GATE','actual node Project preview differs')
            if op=='preview':return {'ok':True,'program':pin,'draft_sha256':sha(d),'binding_state':{**st,'status':pv['status']},'candidate_source_sha256':bs,'preview':pv},0
            need(pv['preview_token'] is not None,'E_RECONFIRM','independent approval differs')
            need(args.candidate_sha256==bs and args.preview_token==pv['preview_token'],'E_STALE','exact previously checked candidate required')
            new,gate=ws.commit(pin,req,args.preview_token,False)
            need(new['source_sha256']==bs and gate['program_sha']==bs and gate['status']=='tested','E_GATE','actual publication differs')
            return {'ok':True,'program':new,'previous_program':pin,'draft_sha256':sha(d),'candidate_source_sha256':bs,'signature_change':change,'gate':gate,'status':'committed'},0
    finally:ws.close()
