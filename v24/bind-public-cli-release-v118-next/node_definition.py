"""Explicit ordinary stable NodeID function lifecycle over original Project.

No alternate DB, source or approval; original NodeProfile.apply is scoped
only within one verified public CLI request, like existing extraction adapter.
"""
from __future__ import annotations
from pathlib import Path
from contextlib import contextmanager
import copy,hashlib,re
import query_object_view as view
from query_object_view import Error,need,canon,sha,locate,at

MAX_HISTORY=256
MAX_HISTORY_BYTES=64*1024*1024

def exact(x,keys):return isinstance(x,dict)and set(x)==keys
def file_sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def components(ne):
    return {'definition_adapter_sha256':file_sha(__file__),'node_profile_sha256':file_sha(ne.__file__),'semantic_walker_sha256':file_sha(ne.semantic_nodes.__code__.co_filename),'read_reference_walker_sha256':file_sha(view.__file__)}

def history_defs(ws,snap):
    """The old registry tracks NodeIDs, not retired DefIDs. Walk the actual
    verified parent chain, never a second name registry or mutable cache."""
    need(snap['revision']<=MAX_HISTORY,'E_RESOURCE','definition reuse proof exceeds bounded historical revisions')
    cur=snap;used=set();total=0
    while True:
        total+=len(canon(cur));need(total<=MAX_HISTORY_BYTES,'E_RESOURCE','definition reuse proof exceeds bounded historical bytes')
        used.update(cur['source']['defs'])
        if cur['revision']==1:
            need(cur['parent']is None,'E_PIN','initial parent must be empty');break
        need(isinstance(cur['parent'],str),'E_PIN','historical parent missing')
        cur=ws.impl.historical(cur['store_id'],cur['revision']-1,cur['parent'])
    return used

def impact(source,fid,policy):
    origins=locate(source);need(fid in source['defs'],'E_NOT_FOUND','exact existing definition required')
    incoming=[];block=[];coverage='explicit_source_scan_only'
    try:
        rows,dyn=view._ref_rows(source,origins,sorted(origins))
        incoming=[{'owner':r['owner'],'relation':r['relation'],'port_order':r['port_order'],'locator':r['locator'],'node_sha':r['node_fingerprint']}for r in rows if r['target']==fid]
        if dyn:block.append({'kind':'dynamic_unknown','count':dyn})
        # Any unsupported/missing explicit static target means negative
        # reference absence is not proven for this read-only impact.
        unresolved=sum(r['target_status']=='unresolved_source'for r in rows)
        if unresolved:block.append({'kind':'unresolved_static','count':unresolved})
    except view.Error as e:
        coverage='unknown_unsupported_source_relation';block.append({'kind':'unknown_reference_scan','code':e.code,'reason':str(e)[:512]})
    if incoming:block.append({'kind':'incoming_references','count':len(incoming)})
    if source['entry']==fid:block.append({'kind':'program_entry'})
    for key,c in sorted(source.get('constraints',{}).items()):
        if fid in (c.get('target'),c.get('predicate')):block.append({'kind':'source_constraint','constraint_id':key})
    for c in policy.get('cases',[]):
        if c.get('entry')==fid:block.append({'kind':'independent_policy_case','case_id':c.get('id')})
    return {'definition':view._object(fid,origins[fid],source['defs'][fid]),'incoming':incoming,'blockers':block,'can_delete':not block,'scope':coverage,'runtime_reachability_not_proved':True,'independent_gate_still_required':True}

def plan(source,reg,req,ne,used,policy):
    ne.verify(source,reg);need(isinstance(req,dict),'E_EDIT','definition edit object required')
    op=req.get('op');fid=req.get('definition_id')
    need(isinstance(fid,str)and bool(fid),'E_EDIT','explicit stable definition name required')
    b=copy.deepcopy(source);r=copy.deepcopy(reg);new=[];retired=[]
    if op=='add_definition':
        need(exact(req,{'op','definition_id','definition'}),'E_EDIT','exact add definition fields required')
        need(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]{0,127}',fid)is not None,'E_EDIT','ordinary definition name: letters, digits, dots, underscores or hyphens')
        need(fid not in b['defs'],'E_EDIT','definition already exists')
        need(fid not in used,'E_ID_RETIRED','definition name was previously used; choose a new stable definition name')
        d=req['definition'];need(exact(d,{'params','returns','body'})and isinstance(d['params'],dict)and isinstance(d['body'],list)and d['body'],'E_EDIT','explicit ordinary parameter types, result type and nonempty body required')
        b['defs'][fid]=copy.deepcopy(d)
        wanted=ne.locations(b)
        for (owner,p),k in sorted(wanted.items(),key=lambda x:ne.order_key(x[0])):
            if owner==fid:new.append(ne.new_id(r,owner,p,k))
        proof={'previously_used_definition_count':len(used),'new_definition':fid}
    elif op=='remove_definition':
        need(exact(req,{'op','definition_id','expected_definition_sha'}),'E_EDIT','exact remove definition fields required')
        z=impact(source,fid,policy);need(z['definition']['fingerprint']==req['expected_definition_sha'],'E_STALE','definition changed')
        need(z['can_delete'],'E_REF','definition has incoming, policy/entry or unknown references; inspect exact deletion impact')
        del b['defs'][fid]
        for id,v in list(r['live'].items()):
            if v['definition_id']==fid:del r['live'][id];r['retired'].append(id);retired.append(id)
        proof=z
    else:raise Error('E_EDIT','only explicit add/remove definition admitted')
    ne.verify(b,r)
    for id,v in reg['live'].items():
        if v['definition_id']!=fid:need(r['live'][id]==v and sha(ne.node(source,v))==sha(ne.node(b,v)),'E_DIFF','unselected stable node changed')
    restore=copy.deepcopy(b)
    if op=='add_definition':del restore['defs'][fid]
    else:restore['defs'][fid]=copy.deepcopy(source['defs'][fid])
    need(canon(restore)==canon(source),'E_DIFF','unselected source/entry/guard changed')
    ch={'definition_id':fid,'operation':op,'changed_definitions':[fid],'allocated_node_ids':new,'retired_node_ids':retired,'preserved_node_count':len(reg['live'])-len(retired),'definition_impact':proof,'components':components(ne)}
    return b,r,ch

def scoped(source,reg,req,expected,ne,used,policy):
    from contextlib import contextmanager
    @contextmanager
    def hold():
        orig=ne.apply;need(orig.__module__==ne.__name__,'E_ENGINE','unexpected stable node planner')
        b,r,ch=expected
        q={'op':'node_definition_verified_v1','edit':copy.deepcopy(req),'components':ch['components'],'old_registry_sha256':sha(reg),'history_used_definitions_sha256':sha(sorted(used)),'candidate_source_sha256':sha(b),'candidate_registry_sha256':sha(r)}
        def apply(s,actual,x):
            need(canon(actual)==canon(q)and sha(s)==sha(source)and sha(x)==sha(reg)and components(ne)==q['components'],'E_STALE','exact definition edit base/components changed')
            z,n,c=plan(s,x,req,ne,used,policy)
            if 'new_definition_check'in ch:c['new_definition_check']=ch['new_definition_check']
            need(canon(z)==canon(b)and canon(n)==canon(r)and canon(c)==canon(ch),'E_GATE','definition candidate changed')
            return z,n,c
        ne.apply=apply
        try:yield q
        finally:ne.apply=orig
    return hold()

def register(subs):
    p=subs.add_parser('node-definition',help='exact stable-node definition lifecycle via original Project')
    sub=p.add_subparsers(dest='definition_action',required=True)
    for action in ('impact','preview','commit'):
        q=sub.add_parser(action);q.add_argument('--workspace',type=Path,required=True);q.add_argument('--pin',type=Path,required=True)
        r=q.add_mutually_exclusive_group(required=True);r.add_argument('--request');r.add_argument('--request-file',type=Path)
        if action=='commit':q.add_argument('--preview-token',required=True);q.add_argument('--candidate-sha256',required=True)

def invoke(args,Workspace,exact_config,read_json,request_value):
    c=exact_config(args.workspace)
    need(c['kind']=='flat'and c.get('edit_profile')=='node-edit-v1'and not c.get('source_profile'),'E_SCOPE','ordinary stable-node workspace required')
    ws=Workspace(c,write=args.definition_action=='commit')
    try:
        import node_edit_profile as ne
        need(type(ws.impl.profile)is ne.NodeEditProfile,'E_ENGINE','original stable-node Project required')
        pin=read_json(args.pin);snap=ws.read(pin);source=snap['source'];reg=snap['relation_report']['identity_registry'];policy=ws.impl.policy.doc;req=request_value(args)
        if args.definition_action=='impact':
            need(exact(req,{'definition_id'}),'E_QUERY','exact definition impact selector')
            return {'ok':True,'program':pin,'impact':impact(source,req['definition_id'],policy)},0
        used=history_defs(ws,snap)if isinstance(req,dict)and req.get('op')=='add_definition'else set()
        result=plan(source,reg,req,ne,used,policy);b,r,ch=result
        if req['op']=='add_definition':
            # Default entry reachability does not prove a fresh unused body.
            # Independently ask the SAME pinned checker to check the new
            # definition as entry before any preview or publication.
            check=ws.impl.engine.call(b,pin['revision']+1,'check',entry=req['definition_id'])
            need(check.get('ok') is True and check.get('entry')==req['definition_id'] and check.get('source_sha256')==sha(b)and check.get('revision')==pin['revision']+1,'E_PIN','new definition actual check identity differs')
            need(check.get('effect_mask')==0 and not check.get('requires_atomic') and not check.get('may_pause'),'E_PENDING','new ordinary function must have a proved effect-free checked root')
            ch['new_definition_check']={'entry':req['definition_id'],'source_sha256':sha(b),'revision':pin['revision']+1,'receipt_sha256':sha(check),'scope':'actual pinned checker on new definition even when not reachable from default entry; runtime cases still original independent approval'}
        with scoped(source,reg,req,result,ne,used,policy)as q:
            pv=ws.preview(pin,q)
            need(pv['candidate_source_sha256']==sha(b)and sha(pv['identity_registry'])==sha(r)and canon(pv['change'])==canon(ch),'E_GATE','actual original Project preview differs')
            if args.definition_action=='preview':return {'ok':True,'program':pin,'preview':pv,'candidate_source_sha256':sha(b)},0
            need(args.preview_token==pv['preview_token']and args.candidate_sha256==sha(b)and pv['preview_token']is not None,'E_STALE','exact checked candidate required')
            new,gate=ws.commit(pin,q,args.preview_token,False)
            need(new['source_sha256']==sha(b)and gate['program_sha']==sha(b)and gate['status']=='tested','E_GATE','actual publication differs')
            return {'ok':True,'program':new,'previous_program':pin,'status':'committed','definition_change':ch,'gate':gate},0
    finally:ws.close()
