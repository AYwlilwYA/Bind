"""Explicit unresolved signature drafts over existing semantic Project.

A draft has no executable/source candidate and never supplies placeholder
values. Complete all actual direct sites, then use ordinary checker and the
original Project/approved policy/CAS under an isolated exact planner extension.
"""
from __future__ import annotations
import copy,hashlib,re,sys
from pathlib import Path
from contextlib import contextmanager
from experiments.object_view import Error,need,canon,sha,at

MAX_SITES=256
MAX_BYTES=2*1024*1024
HEX=re.compile(r'[0-9a-f]{64}\Z')
PURE_PRIMS={'add','sub','mul','div','mod','eq','ne','lt','le','gt','ge','and','or','not','len','get','append','put','concat','slice','keys','has','drop_key','select'}
TYPED={'int_binary':{'op','operator','overflow','args'},'bit_binary':{'op','operator','args'},'bit_unary':{'op','operator','args'},'shift':{'op','operator','count_policy','args'},'int_compare':{'op','operator','args'}}

def exact(x,ks):return isinstance(x,dict) and set(x)==set(ks)
def h(x):return isinstance(x,str)and HEX.fullmatch(x)is not None
def named(x):return isinstance(x,str)and 0<len(x.encode('utf-8'))<=512 and '\x00'not in x
def path_ok(x):return isinstance(x,list)and 0<len(x)<=192 and all(type(k)is int and k>=0 or isinstance(k,str)and bool(k)for k in x)
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def components(sem):
    from relations import Project
    from flat_edit_profile import SemanticFlatProfile
    return {'signature_adapter_sha256':raw(Path(__file__).resolve()),'signature_derive_sha256':raw(Path(__file__).resolve().with_name('signature_derive.py')),'semantic_editor_sha256':raw(Path(sem.__file__).resolve()),'semantic_profile_sha256':raw(sys.modules[SemanticFlatProfile.__module__].__file__),'project_cas_sha256':raw(sys.modules[Project.__module__].__file__)}

def checked_expression(x):
    # Syntactic closed ordinary value subset, not an inferred all-input proof.
    # Actual existing compiler checks formal type and lexical reference scope
    # in each complete caller. Trapping arithmetic/get may still trap if
    # selected. No implicit duplication/reuse of an evaluated argument, and
    # no arbitrary calls, writes, resources, foreign/dynamic effects.
    count=0
    def visit(v,depth):
        nonlocal count
        count+=1;need(count<=4096 and depth<=96,'E_RESOURCE','bounded explicit expression')
        need(isinstance(v,dict)and isinstance(v.get('op'),str),'E_EDIT','ordinary explicit expression required')
        o=v['op']
        if o=='ref':need(exact(v,('op','id'))and named(v['id']),'E_EDIT','exact stable reference required')
        elif o=='const':need(exact(v,('op','value')),'E_EDIT','exact constant expression required')
        elif o=='const_int':need(exact(v,('op','type','bits_hex')),'E_EDIT','exact typed constant expression required')
        elif o=='cast_int':
            need(exact(v,('op','to','mode','value')),'E_EDIT','exact typed cast expression required');visit(v['value'],depth+1)
        elif o=='list':
            need(exact(v,('op','items'))and isinstance(v['items'],list),'E_EDIT','exact ordinary list expression');[visit(y,depth+1)for y in v['items']]
        elif o=='record':
            need(exact(v,('op','fields'))and isinstance(v['fields'],dict),'E_EDIT','exact ordinary record expression');[visit(y,depth+1)for y in v['fields'].values()]
        elif o=='prim' or o in TYPED:
            need((exact(v,('op','name','args'))and v.get('name')in PURE_PRIMS if o=='prim'else exact(v,TYPED[o]))and isinstance(v['args'],list),'E_EFFECT','explicit admitted ordinary value primitive only; no unknown effect')
            [visit(y,depth+1)for y in v['args']]
        else:raise Error('E_EFFECT','explicit signature binding does not admit arbitrary call, dynamic invocation or effectful expression: '+o)
    visit(x,0)
    need(len(canon(x))<=65536,'E_RESOURCE','explicit expression byte limit')
    return copy.deepcopy(x)

def route_key(owner,path):return canon([owner,path])
def family(source,sem,fid):
    calls,known,unknown=sem.reference_index(source)
    direct=[x for x in calls if x['target']==fid]
    blockers=[*unknown,*[{**x,'reason':'noncall_reference_requires_separate_migration'}for x in known if x['target']==fid and x['op']!='call']]
    return direct,blockers

def create_draft(source,ident,pin,request,sem):
    need(sha(source)==pin['source_sha256'],'E_PIN','signature draft source differs from ProgramPin')
    ident=sem.ensure_registry(source,ident)
    base_keys={'definition_id','expected_definition_sha','port_id','type','display_order','body_edit'}
    need(exact(request,base_keys)or exact(request,base_keys|{'derivation'}),'E_EDIT','exact signature draft request required')
    fid=request['definition_id'];port=request['port_id'];need(named(fid)and named(port)and fid in source['defs'],'E_REFERENCE','exact existing DefID/new PortID required')
    fn=source['defs'][fid];need(h(request['expected_definition_sha'])and sha(fn)==request['expected_definition_sha'],'E_STALE','target definition fingerprint differs')
    need(port not in fn['params'],'E_PORT','new PortID already declared')
    need([fid,port]not in ident['retired_ports'],'E_ID_RETIRED','retired PortID cannot be reused')
    old_display=sorted(fn['params']);order=request['display_order']
    need(isinstance(order,list)and all(named(x)for x in order)and len(order)==len(old_display)+1 and len(set(order))==len(order)and order.count(port)==1 and [x for x in order if x!=port]==old_display,'E_EDIT','display order must explicitly insert the new PortID without moving existing human display IDs')
    need(isinstance(request['type'],(str,dict))and len(canon(request['type']))<=4096,'E_TYPE','explicit bounded declared source type required')
    body=request['body_edit']
    if body is not None:
        need(exact(body,{'relative_path','old_node_sha','value'})and path_ok(body['relative_path'])and h(body['old_node_sha']),'E_EDIT','exact optional target body expression edit required')
        sem.exact_node(source,fid,body,('expr',));checked_expression(body['value'])
    direct,blockers=family(source,sem,fid)
    need(len(direct)<=MAX_SITES and len(blockers)<=MAX_SITES,'E_RESOURCE','complete signature reference scan exceeds bounded draft size')
    sites=[]
    for c in direct:
        owner=c['definition_id'];path=c['relative_path'];n=at(source['defs'][owner],path)
        need(sha(n)==c['old_node_sha']and n.get('op')=='call'and n['target']==fid,'E_STALE','actual source call fingerprint differs')
        args=n['args'];ports=[e['port']for e in args]
        need(len(ports)==len(set(ports))and set(ports)==set(fn['params']),'E_REFERENCE','existing admitted call ports not complete')
        key={'program':pin,'definition_id':fid,'owner':owner,'relative_path':path,'old_node_sha':sha(n)}
        sites.append({'site_id':sha(key),'owner':owner,'relative_path':path,'old_node_sha':sha(n),'old_evaluation_order':ports,
                      'old_edges':[{'port_id':e['port'],'declared_type':fn['params'][e['port']],'value_sha256':sha(e['value']),'value':copy.deepcopy(e['value'])}for e in args],
                      'new_slot':{'port_id':port,'declared_type':copy.deepcopy(request['type']),'status':'derived_unchecked'if 'derivation'in request else 'unbound','evaluation_position':'after_existing_edges'}})
    sites.sort(key=lambda x:route_key(x['owner'],x['relative_path']))
    need(len({s['site_id']for s in sites})==len(sites),'E_REFERENCE','ambiguous actual call-site identity')
    if body is not None:
        bp=body['relative_path']
        for row in sites:
            if row['owner']==fid:
                rp=row['relative_path']
                need(bp[:len(rp)]!=rp and rp[:len(bp)]!=bp,'E_CONFLICT','optional target body edit overlaps a migrated call; separate exact edit required')
    if 'derivation'in request:
        from signature_derive import validate
        validate(source,request,sites,blockers)
    draft={'schema':'bind.signature-draft-v1','program':copy.deepcopy(pin),'request':copy.deepcopy(request),'old_display_order':old_display,'new_display_order':copy.deepcopy(order),
           'status':'blocked_unknown_references'if blockers else 'derived_ready_unchecked'if 'derivation'in request else 'awaiting_explicit_bindings',
           'sites':sites,'blockers':blockers,'identity_registry_sha256':sha(ident),'components':components(sem),
           'scope':'draft_metadata_only_no_candidate_source_no_check_or_publication',
           'evaluation_rule':'old eager edge values captured once in original order; new derivation reads captures after old edges, never display order'if 'derivation'in request else 'old ordered argument edges stay in place; explicit new value evaluated once after all old edges, not by display order'}
    need(len(canon(draft))<=MAX_BYTES,'E_RESOURCE','full exact signature draft exceeds limit, no partial coverage')
    return draft

def binding_state(draft,doc):
    dsha=sha(draft)
    need(exact(doc,{'schema','draft_sha256','bindings'})and doc['schema']=='bind.signature-bindings-v1'and doc['draft_sha256']==dsha and isinstance(doc['bindings'],list)and len(doc['bindings'])<=MAX_SITES,'E_STALE','bindings must select this exact draft')
    if 'derivation'in draft['request']:
        need(not doc['bindings'],'E_EDIT','derived draft forbids caller overrides; authorize one exact old-port derivation')
        return {'draft_sha256':dsha,'bound_site_ids':[s['site_id']for s in draft['sites']]if not draft['blockers']else [],
                'unbound_site_ids':[]if not draft['blockers']else [s['site_id']for s in draft['sites']],
                'status':'blocked_unknown_references'if draft['blockers']else 'bindings_complete_unchecked'},[]
    sites={s['site_id']:s for s in draft['sites']};by={}
    for row in doc['bindings']:
        need(exact(row,{'site_id','owner','relative_path','old_node_sha','value'})and h(row['site_id']),'E_EDIT','exact explicit per-site binding required')
        sid=row['site_id'];need(sid in sites and sid not in by,'E_REFERENCE','unknown or duplicate actual site binding')
        site=sites[sid];need(all(row[k]==site[k]for k in ('owner','relative_path','old_node_sha')),'E_STALE','exact caller route/fingerprint differs')
        by[sid]={**copy.deepcopy(row),'value':checked_expression(row['value'])}
    missing=[s['site_id']for s in draft['sites']if s['site_id']not in by]
    state={'draft_sha256':dsha,'bound_site_ids':[s['site_id']for s in draft['sites']if s['site_id']in by],'unbound_site_ids':missing,
           'status':'blocked_unknown_references'if draft['blockers']else 'draft_unbound'if missing else 'bindings_complete_unchecked'}
    return state,[by[s['site_id']]for s in draft['sites']if s['site_id']in by]

def complete_plan(source,ident,draft,complete,sem,identity_trace=None):
    need(components(sem)==draft['components']and sha(source)==draft['program']['source_sha256']and canon(create_draft(source,ident,draft['program'],draft['request'],sem))==canon(draft),'E_STALE','signature draft or verified planner components differ')
    ident=sem.ensure_registry(source,ident)
    need(exact(complete,{'op','draft_sha256','site_bindings','request','components'})and complete['op']=='signature_add_bound_v1'and complete['draft_sha256']==sha(draft)and complete['request']==draft['request']and complete['components']==draft['components'],'E_EDIT','complete exact signature operation differs')
    st,rows=binding_state(draft,{'schema':'bind.signature-bindings-v1','draft_sha256':sha(draft),'bindings':complete['site_bindings']})
    need(st['status']=='bindings_complete_unchecked','E_PENDING','unresolved signature draft cannot construct or publish a candidate')
    if 'derivation'in draft['request']:
        from signature_derive import lower
        return lower(source,ident,draft,sem,identity_trace=identity_trace)
    req=draft['request'];fid=req['definition_id'];port=req['port_id'];out=copy.deepcopy(source)
    out['defs'][fid]['params'][port]=copy.deepcopy(req['type'])
    by={r['site_id']:r for r in rows}
    for site in draft['sites']:
        owner=site['owner'];path=site['relative_path'];old=at(source['defs'][owner],path);n=at(out['defs'][owner],path)
        # Check unchanged exact BASE before touching the candidate. Nested
        # call migration legitimately changes outer node digests; no caller
        # precondition is silently rewritten to a different old fingerprint.
        need(sha(old)==site['old_node_sha']and n['op']=='call'and n['target']==fid and [a['port']for a in n['args']]==site['old_evaluation_order'],'E_STALE','base caller or original ordered edges differ')
        n['args'].append({'port':port,'value':copy.deepcopy(by[site['site_id']]['value'])})
    # Prove every old source byte-semantic field unchanged except the new
    # declaration and appended edges, even when an old edge has a nested
    # migrated call. Removing only our new edges reconstructs the entire base.
    restored=copy.deepcopy(out);del restored['defs'][fid]['params'][port]
    for site in draft['sites']:
        n=at(restored['defs'][site['owner']],site['relative_path']);need(n['args'][-1]['port']==port,'E_STALE','new port not appended')
        n['args'].pop()
    need(canon(restored)==canon(source),'E_GATE','signature migration changed an existing source field')
    body_detail=None
    if req['body_edit']is not None:
        body=req['body_edit']
        # Reuse the existing exact semantic body-edit planner. A stale
        # original node hash is rejected, never replaced by a guessed hash.
        out,body_detail=sem.replace_expr(out,{'op':'replace_expr','definition_id':fid,**body})
    sem.source_profile(out);sem.ensure_registry(out,ident)
    direct,blockers=family(out,sem,fid);need(not blockers,'E_REFERENCE','new unresolved call/reference after migration')
    need({route_key(x['definition_id'],x['relative_path'])for x in direct}=={route_key(x['owner'],x['relative_path'])for x in draft['sites']},'E_REFERENCE','actual direct caller coverage changed')
    migrations=[]
    for site in draft['sites']:
        n=at(out['defs'][site['owner']],site['relative_path']);order=[a['port']for a in n['args']]
        need(order==site['old_evaluation_order']+[port]and canon(n['args'][-1]['value'])==canon(by[site['site_id']]['value']),'E_GATE','old argument order or explicit new value changed')
        migrations.append({'from':site['owner'],'to':fid,'path':site['relative_path'],'before':site['old_evaluation_order'],'after':order,'old_node_sha':site['old_node_sha'],'new_node_sha':sha(n),'action':'append_explicit_value_after_existing_edges','site_id':site['site_id'],'new_value_sha256':sha(n['args'][-1]['value'])})
    changed=sorted(k for k in source['defs']if sha(source['defs'][k])!=sha(out['defs'][k]))
    change={'changes':[{'op':'signature_add_bound_v1','definition_id':fid,'port_id':port,'old_definition_sha':req['expected_definition_sha'],'new_definition_sha':sha(out['defs'][fid]),'requested_display_order':draft['new_display_order'],'display_order_not_evaluation_order':True,'body_edit':body_detail,'scope':'exact explicit signature migration'}],
            'changed_definitions':changed,'direct_call_migrations':migrations,'identity_registry':ident,'scope':'one complete explicitly bound private source candidate; old fields reconstructed and exact; existing actual checker/independent policy/CAS required',
            'signature_draft_sha256':sha(draft),'adapter_components':draft['components']}
    return out,change

@contextmanager
def scoped_planner(sem,draft,complete,candidate_sha):
    original=sem.apply
    need(original.__module__==sem.__name__,'E_ENGINE','unexpected semantic planner function')
    def plan(source,request,registry):
        need(canon(request)==canon(complete),'E_EDIT','unexpected request in isolated signature planner scope')
        candidate,change=complete_plan(source,registry,draft,request,sem)
        need(sha(candidate)==candidate_sha,'E_GATE','complete signature candidate changed during actual gate')
        return candidate,change
    sem.apply=plan
    try:yield
    finally:sem.apply=original

def register(subs):
    q=subs.add_parser('signature',help='explicit stable-PortID unresolved draft and verified complete signature change')
    sub=q.add_subparsers(dest='signature_action',required=True)
    for op in ('draft','preview','commit'):
        p=sub.add_parser(op);p.add_argument('--workspace',type=Path,required=True);p.add_argument('--pin',type=Path,required=True)
        if op=='draft':
            r=p.add_mutually_exclusive_group(required=True);r.add_argument('--request');r.add_argument('--request-file',type=Path)
        else:
            p.add_argument('--draft',type=Path,required=True);p.add_argument('--expect-draft-sha256',required=True);p.add_argument('--bindings',type=Path,required=True)
            if op=='commit':p.add_argument('--preview-token',required=True);p.add_argument('--candidate-sha256',required=True)

def invoke(args,Workspace,exact_config,read_json,request_value):
    c=exact_config(args.workspace)
    if c['kind']=='flat'and c.get('edit_profile')=='node-edit-v1'and not c.get('source_profile'):
        from node_signature import invoke as node_invoke
        return node_invoke(args,Workspace,c,read_json,request_value)
    need(c['kind']=='flat'and c.get('edit_profile')=='semantic-edit-v1'and not c.get('source_profile'),'E_SCOPE','initial signature draft supports actual flat semantic-edit-v1 only')
    op=args.signature_action;ws=Workspace(c,write=op=='commit')
    try:
        import semantic_edit as sem
        from flat_edit_profile import SemanticFlatProfile
        need(type(ws.impl.profile)is SemanticFlatProfile,'E_ENGINE','signature adapter must reuse the real existing semantic Project')
        pin=read_json(args.pin);snapshot=ws.read(pin);source=snapshot['source'];ident=snapshot['relation_report']['identity_registry']
        if op=='draft':
            d=create_draft(source,ident,pin,request_value(args),sem)
            return {'ok':True,'program':pin,'draft':d,'draft_sha256':sha(d)},0
        supplied=read_json(args.draft)
        if exact(supplied,{'ok','program','draft','draft_sha256'}):
            need(supplied['ok']is True and supplied['program']==pin and sha(supplied['draft'])==supplied['draft_sha256'],'E_STALE','draft envelope differs');supplied=supplied['draft']
        need(isinstance(supplied,dict)and h(args.expect_draft_sha256)and sha(supplied)==args.expect_draft_sha256,'E_PIN','exact signature draft SHA required')
        need(supplied.get('program')==pin and isinstance(supplied.get('request'),dict),'E_STALE','signature draft ProgramPin differs')
        d=create_draft(source,ident,pin,supplied['request'],sem)
        need(canon(d)==canon(supplied),'E_STALE','actual source caller draft or components changed')
        st,rows=binding_state(d,read_json(args.bindings))
        if st['status']!='bindings_complete_unchecked':
            need(op=='preview','E_PENDING','unresolved signature draft cannot commit')
            return {'ok':True,'program':pin,'draft_sha256':sha(d),'binding_state':st,'preview':None,'candidate_source_sha256':None,'bindings':rows,'scope':'draft_only_no_candidate_no_actual_checker_or_publication'},0
        complete={'op':'signature_add_bound_v1','draft_sha256':sha(d),'site_bindings':rows,'request':copy.deepcopy(d['request']),'components':d['components']}
        candidate,change=complete_plan(source,ident,d,complete,sem);cs=sha(candidate)
        with scoped_planner(sem,d,complete,cs):
            preview=ws.preview(pin,complete)
            need(preview['candidate_source_sha256']==cs and preview['change']==change,'E_GATE','real semantic Project preview differs from exact complete signature candidate')
            if op=='preview':
                return {'ok':True,'program':pin,'draft_sha256':sha(d),'binding_state':{**st,'status':preview['status']},'candidate_source_sha256':cs,'preview':preview,'scope':'actual existing checker; independent publication gate not executed in preview'},0
            need(preview['preview_token'] is not None,'E_RECONFIRM','independent approval requires explicit reconfirmation; no publication')
            need(args.candidate_sha256==cs and args.preview_token==preview['preview_token'],'E_STALE','exact previously checked candidate/preview token differs')
            new,gate=ws.commit(pin,complete,args.preview_token,False)
            need(new['source_sha256']==cs and gate['program_sha']==cs and gate['status']=='tested','E_GATE','actual published gate/source differs')
            return {'ok':True,'program':new,'previous_program':pin,'draft_sha256':sha(d),'candidate_source_sha256':cs,'signature_change':change,'gate':gate,'status':'committed','scope':'same actual Project independent approved gate and CAS; no universal business proof'},0
    finally:ws.close()
