"""Read-only view of three accepted standard authorities.

The selected host workspace and its verified original Project, policy, core and
ProgramPin are the only authority. No execution, new graph or second store.
A view may validate/materialize the full source; it never claims a sparse read.
This module does not modify the original profile or its component pins.
"""
import copy
from pathlib import Path
from experiments.object_view import need,sha,canon
import standard_entry as se

RETURN_LIFECYCLE='standard-0.1-workbench-direct-callable-result-lifecycle'
RETURN_PORT_LIFECYCLE='standard-0.1-workbench-direct-callable-result-port-lifecycle'
RETURN_SCOPES=(RETURN_LIFECYCLE,RETURN_PORT_LIFECYCLE)
CLOSED_SCOPES=(se.CLOSED,*RETURN_SCOPES)
LOCK_LINEAGE='standard-0.1-workbench-direct-large-lock-revision'
PROFILES=(se.CLOSED,se.ATOMIC,se.FILE,*RETURN_SCOPES,LOCK_LINEAGE)
LIMIT=65536

def register(sub):
    p=sub.add_parser('scope-view',help='Read-only exact accepted closed/atomic/file standard scope; no execution or grants')
    p.add_argument('--workspace',required=True,type=Path)
    p.add_argument('--pin',type=Path)
    p.add_argument('--historical',action='store_true')
    rq=p.add_mutually_exclusive_group()
    rq.add_argument('--request',default=None)
    rq.add_argument('--request-file',type=Path)

def fields(req,required=(),optional=()):
    need(set(required)|{'relation'}<=set(req)<=set(required)|set(optional)|{'relation','max_bytes'},'E_QUERY','exact read-only scope-view request fields')

def cap_of(req):
    cap=req.get('max_bytes',16384)
    need(type(cap)is int and 1024<=cap<=LIMIT,'E_BUDGET','bounded scope view bytes')
    return cap

def page(rows,req,out,cap):
    off=req.get('offset',0);lim=req.get('limit',32)
    need(type(off)is int and 0<=off<=len(rows) and type(lim)is int and 1<=lim<=128,'E_QUERY','bounded scope view page')
    out.update(total=len(rows),offset=off,rows=[],next_offset=off if off<len(rows)else None)
    for i,r in enumerate(rows[off:off+lim],off):
        out['rows'].append(r);out['next_offset']=i+1 if i+1<len(rows)else None
        if len(canon(out))+1>cap:
            out['rows'].pop();out['next_offset']=i;break
    need(out['rows'] or off==len(rows),'E_BUDGET','one exact semantic row exceeds budget')
    return out

def provider(profile,s):
    src=s['source']
    if profile==LOCK_LINEAGE:
        import standard_upgrade_project as mod
        import standard_direct_large as adapter
        wire,_,_=adapter.wire_from_direct(src);orig,_=adapter.up.views(wire)
        return mod.query,adapter.defs_raw(src),orig,se.standard_meta(profile)
    if profile in RETURN_SCOPES:
        if profile==RETURN_PORT_LIFECYCLE:
            import standard_callable_port_lifecycle as mod
            import standard_direct_lifecycle_wire as adapter
        else:
            import standard_callable_lifecycle as mod
            import standard_direct_result as adapter
        wire,_,_=adapter.wire_from_direct(src);orig,_=adapter.up.views(wire)
        return mod.query,adapter.defs_raw(src),orig,se.standard_meta(profile)
    if profile==se.CLOSED:
        import standard_closed_callable as mod
        from standard_direct_callable import defs_raw,wire_from_direct
        from standard_large_project import views
        wire,_,_=wire_from_direct(src);orig,_=views(wire)
        return mod.query,defs_raw(src),orig,se.standard_meta(profile)
    if profile==se.ATOMIC:
        import standard_atomic_direct as mod
        wire,_,_=mod.wire_from_direct(src);orig,_=mod.views(wire)
        return mod.query,mod.defs_raw(src),orig,se.standard_meta(profile)
    need(profile==se.FILE,'E_SCOPE','unsupported exact standard scope')
    import standard_file_source as fs
    import standard_file_entry as mod
    _,_,orig,_=fs.definitions(src)
    return mod.query,fs.all_raw(src),orig,mod.metadata()

def evidence(profile,s,g):
    # The original accepted Gate already checks exact expected outcomes. No
    # user live endpoints, input bytes, environment cells or raw policy shown.
    rows=[]
    for case in g['cases']:
        actual=case['actual']
        r={'id':case['id'],'entry':case['entry'],'same_value':case['actual_sha256']==case['expected_sha256'],'steps':actual.get('steps')}
        if profile==se.ATOMIC:
            obs=case['virtual_observation']
            r.update(actual_revision=obs['actual_revision'],status=obs['status'],
                actual_source_ir_agreement=obs['source_ir_actual_agreement'],actual_trace_events=len(obs['source']['trace']['events']))
        elif profile==se.FILE:
            r.update(native_regions=case['native']['native_regions'],input_sha256=case['input_sha256'],output_sha256=case['output_sha256'])
        elif profile==LOCK_LINEAGE:
            # Original profile.verify_snapshot has already verified exact
            # stored VM/IR/ELF receipt for the immutable independent policy.
            xs=[v for v in g['native_upgrade_gate']['cases'] if v['id']==case['id']]
            need(len(xs)==1,'E_PIN','exact original lock native case receipt')
            v=xs[0];need(v['native']['value']==v['independent_ir']['value']==actual['value']
                and v['native']['steps']==v['independent_ir']['steps']==actual['steps']
                and v['native']['native_regions']>0,'E_PIN','stored original lock Gate agreement')
            r.update(native_regions=v['native']['native_regions'],all_three_agree=True,actual_revision=v['native']['revision'])
        rows.append(r)
    scopekey=None if profile==LOCK_LINEAGE else 'closed_callable_scope_sha256' if profile in CLOSED_SCOPES else {se.ATOMIC:'virtual_execution_scope_sha256',se.FILE:'file_execution_scope_sha256'}[profile]
    return {'approved_policy_sha256':g['spec_sha'],'stored_gate_sha256':sha(g),
            'checked_ir_sha256':g['checked']['checked_ir_sha256'],'transport_source_sha256':g['transport_source_sha256'],
            'execution_scope_sha256':g[scopekey] if scopekey else None,'evidence_kind':'stored_actual_independent_finite_cases_not_all_input_proof',
            'cases':rows,'state_publish_scope':g.get('state_publish_scope',g.get('external_publication'))}

def project(profile,s,request):
    need(isinstance(request,dict),'E_QUERY','exact scope view object')
    from flat_profile import at,pin
    rel=request.get('relation');cap=cap_of(request);src=s['source'];g=s['gate']
    q,defs,orig,meta=provider(profile,s)
    # Original accepted provider and the stored gate agree on exact transport.
    p=pin(s);m=q(s,{'relation':'standard-project','max_bytes':LIMIT})
    need(m['program']==p and g['status']=='tested' and g['program_sha']==p['source_sha256']
         and m['transport_source_sha256']==g['transport_source_sha256']==g['checked']['source_sha256'],'E_PIN','original verified canonical source/Gate/transport differ')
    root=src['entry']['package']+'@'+src['entry']['version']+'::'+src['entry']['def']
    lock=s['relation_report'].get('library_lock_provenance')
    locked={(v['id'],v['version'])for v in lock['locked_dependencies']} if profile in (se.FILE,LOCK_LINEAGE) else set()
    registry=s['relation_report']['identity_registry']
    out={'ok':True,'program':p,'relation':rel,'standard':meta,'authority_profile':profile,'view_only':True,
         'permissions':{'read':True,'run':False,'compile':False,'preview':False,'commit':False,'host_grant':False},
         'read_scope':'exact accepted source full validation; bounded response; not sparse index or execution'}
    if rel=='overview':
        fields(request)
        out.update(entry=root,package_count=len(src['packages']),definition_count=len(defs),
                   node_count=len(registry['live']),actual_gate=evidence(profile,s,g))
        if locked:
            # No original dependency source or host file paths; only fixed
            # coordinates and their exact stored content hashes.
            out['library_lock']=[{k:v[k]for k in ('id','version','sha256','canonical_direct_sha256')}for v in lock['locked_dependencies']]
        if profile==LOCK_LINEAGE:
            rr=s['relation_report'];out['lock_scope']={'origin_sha256':rr['lock_revision_origin_sha256'],'current_provenance_sha256':sha(lock),'current_ordinary_lock_sha256':sha(lock['ordinary_lock']),
                'grant_source':'none_from_library_lock','explicit_revision_count':len(rr['lock_revisions'])}
            out['lock_revision_choices']=[{'revision':v['base_program']['revision']+1,'original_base_program':v['base_program'],
                'draft_sha256':v['draft_sha256'],'before_provenance_sha256':v['before_provenance_sha256'],'after_provenance_sha256':v['after_provenance_sha256']}for v in rr['lock_revisions']]
        if profile==se.ATOMIC:out['constraint_ids']=sorted(src['constraints'])
        if profile in CLOSED_SCOPES:
            out['closed_scope_proof_sha256']=sha(g['closed_callable_proof'])
            out['runtime_targets']='not guessed; explicit independent finite target scope'
            out['possible_target_definitions']=sorted({f for fs in g['closed_callable_proof']['interface_targets'].values()for f in fs})
        if profile in RETURN_SCOPES:
            out.pop('possible_target_definitions',None) # exact result lifecycle draft supplies its own finite impact
            if profile==RETURN_PORT_LIFECYCLE:from standard_direct_lifecycle_wire import ci
            else:from standard_direct_result import ci
            owners=ci.declared(src,encoded=True)
            # The existing canonical declaration walker supplies these, not
            # guessed return owners or a parallel UI index.
            out['return_owners']=[{'definition_id':f,'interface_id':z['interface_id'],'approved':z['interface_id'] in g['closed_callable_proof']['interface_targets']}for i,(f,z) in sorted(owners.items())if i.startswith('return:')]
            out['signature_add_preview_only']=True
            out['preview_scope']='existing static candidate checker only; original business cases not executed or published'

    elif rel=='navigation':
        fields(request,optional=('offset','limit'))
        rows=[]
        for f in sorted(defs):
            o=orig[f]
            rows.append({'definition_id':f,'kind':o.get('section','defs'),'package':o['package'],'version':o['version'],
                         'module':o.get('module'),'locked_dependency':(o['package'],o['version'])in locked})
        out['entry']=root;page(rows,request,out,cap)
    elif rel=='definition':
        fields(request,('definition_id',));f=request['definition_id'];need(f in defs,'E_REFERENCE','exact declared DefID')
        v=defs[f];o=orig[f];ps=q(s,{'relation':'standard-ports','definition_id':f,'max_bytes':LIMIT})
        out.update(definition_id=f,definition_sha256=sha(v),ports=ps['ports'],returns=v.get('returns'),exits=v.get('exits'),
            kind=o.get('section','defs'),locked_dependency=(o['package'],o['version'])in locked)
    elif rel=='nodes':
        fields(request,('definition_id',),('offset','limit'));f=request['definition_id'];need(f in defs,'E_REFERENCE','exact declared DefID')
        rows=[]
        for i,v in sorted(registry['live'].items()):
            if v['definition_id']!=f:continue
            x=at(defs[f],v['path'])
            rows.append({'node_id':i,'path':v['path'],'kind':v['kind'],'op':x.get('op')if isinstance(x,dict)else None,'node_sha':sha(x)})
        out['definition_id']=f;page(rows,request,out,cap)
    elif rel=='node':
        fields(request,('node_id',));need(isinstance(request['node_id'],str),'E_QUERY','exact NodeID')
        v=q(s,{'relation':'node','node_id':request['node_id'],'max_bytes':LIMIT})['node']
        # Only the existing adapter's real node; do not manufacture dynamic
        # target edges or claim a static graph is a recorded trajectory.
        # Do not ask JavaScript to round a 64-bit integer in a source value.
        # Exact canonical JSON text is a derived display, not another source.
        value=v['value'];need(sha(value)==v['node_sha'],'E_PIN','exact node value hash differs')
        out['node']={k:z for k,z in v.items()if k!='value'}
        out['node_value_json']=canon(value).decode('utf-8')
    elif rel=='constraint':
        fields(request,('constraint_id',));need(profile==se.ATOMIC,'E_SCOPE','only exact atomic constraints')
        cs=q(s,{'relation':'standard-constraints','max_bytes':LIMIT})['constraints'];i=request['constraint_id'];need(i in cs,'E_REFERENCE','exact ConstraintID')
        # Reuse the exact V52 metadata authority's verified guard footprint.
        from standard_context_adapter import authority_query
        meta=authority_query(s,{'relation':'atomic-constraint','select':i,'max_bytes':LIMIT},expected_profile=profile)
        need(meta['program']==p and meta['query']['card']['canonical_constraint_sha256']==sha(cs[i]),'E_PIN','original guard metadata differs')
        out.update(constraint_id=i,constraint_json=canon(cs[i]).decode('utf-8'),guard_metadata=meta['query']['card'])
    elif rel=='possible-target':
        fields(request,('definition_id',),('offset','limit','expected_context_sha256'))
        need(profile==se.CLOSED,'E_SCOPE','only original finite closed callable scope; result lifecycle uses authoritative signature draft')
        from standard_context_adapter import authority_query
        req={'relation':'closed-callable-target','select':request['definition_id'],'max_bytes':LIMIT,'offset':request.get('offset',0),'limit':request.get('limit',40)}
        if 'expected_context_sha256'in request:req['expected_context_sha256']=request['expected_context_sha256']
        meta=authority_query(s,req,expected_profile=profile)
        need(meta['program']==p,'E_PIN','original closed callable metadata pin differs')
        out['possible_targets']=meta['query']
    elif rel in ('lock-package','lock-revision','lock-port-history'):
        fields(request,('select',),('offset','limit','expected_context_sha256'));need(profile==LOCK_LINEAGE,'E_SCOPE','only exact lock revision workspace')
        from standard_context_adapter import authority_query
        req={'relation':rel,'select':request['select'],'max_bytes':LIMIT,'offset':request.get('offset',0),'limit':request.get('limit',40)}
        if 'expected_context_sha256'in request:req['expected_context_sha256']=request['expected_context_sha256']
        v=authority_query(s,req,expected_profile=profile)
        need(v['program']==p,'E_PIN','exact original lock metadata ProgramPin')
        out['lock_metadata']=v['query']
    elif rel=='return-interface':
        fields(request,('definition_id',));need(profile in RETURN_SCOPES,'E_SCOPE','only exact callable return lifecycle workspace')
        f=request['definition_id'];need(f in defs,'E_REFERENCE','exact result definition')
        v=q(s,{'relation':'standard-callable-result-interface','definition_id':f,'max_bytes':LIMIT})
        need(v['program']==p and v['owner_return_def_id']==f,'E_PIN','exact original return interface owner')
        out.update(definition_id=f,definition_sha256=sha(defs[f]),interface=v['interface'],invocations=v['invocations'])
    elif rel=='signature-impact':
        fields(request,('definition_id',),('offset','limit','expected_context_sha256'));need(profile in RETURN_SCOPES,'E_SCOPE','only exact callable result lifecycle scope')
        # Actual package metadata projection: one existing authority/index
        # implementation, no GUI-created dependency graph or guesses.
        from standard_context_adapter import authority_query
        req={'relation':'callable-signature-impact','select':'return:'+request['definition_id'],'max_bytes':LIMIT,'offset':request.get('offset',0),'limit':request.get('limit',40)}
        if 'expected_context_sha256'in request:req['expected_context_sha256']=request['expected_context_sha256']
        v=authority_query(s,req,expected_profile=profile)
        need(v['program']==p,'E_PIN','exact advisory callable impact pin differs')
        out['advisory_impact']=v['query']
    elif rel=='signature-draft':
        fields(request,('design',));need(profile in RETURN_SCOPES,'E_SCOPE','only exact callable return lifecycle workspace')
        v=q(s,{'relation':'standard-callable-signature-draft','design':request['design'],'max_bytes':LIMIT})
        need(v['program']==p and sha(v['draft'])==v['draft_sha256'],'E_PIN','exact authoritative callable signature draft')
        out.update(draft=v['draft'],draft_sha256=v['draft_sha256'])
    else:need(False,'E_QUERY','scope-view supports only exact read-only source views and original signature draft')
    need(len(canon(out))+1<=cap,'E_BUDGET','exact scope-view exceeds hard byte cap')
    return out

def lock_compare(w,s,profile,req):
    # No candidate execution or historical identity guessed. Use the already
    # verified lineage and the V56 projection's original full ProgramPins.
    from flat_profile import pin
    from standard_context_adapter import authority_query
    need(profile==LOCK_LINEAGE,'E_SCOPE','only exact lock revision accepted workspace')
    fields(req,('select',));cap=cap_of(req);select=req['select']
    need(isinstance(select,str)and select.isdecimal()and len(select)<=12,'E_QUERY','exact accepted upgrade revision string')
    rows=[z for z in s['relation_report']['lock_revisions'] if str(z['base_program']['revision']+1)==select]
    need(len(rows)==1,'E_REFERENCE','exact stored explicit lock transition required');row=rows[0]
    q=authority_query(s,{'relation':'lock-revision','select':select,'limit':1,'max_bytes':LIMIT},expected_profile=profile)
    cur=pin(s);need(q['program']==cur,'E_PIN','exact lock history metadata pin')
    card=q['query']['card'];bp=row['base_program'];ap=card.get('exact_after_program')
    need(card['accepted_revision']==int(select)and card['base_program']==bp and card['draft_sha256']==row['draft_sha256']
         and card['before_provenance_sha256']==row['before_provenance_sha256']and card['after_provenance_sha256']==row['after_provenance_sha256']
         and card['old_lock_sha256']==row['draft']['old_lock_sha256']and card['new_lock_sha256']==row['draft']['new_lock_sha256'],
         'E_PIN','original metadata card/explicit lineage differ')
    need(bp['store_id']==cur['store_id'],'E_PIN','original base belongs to exact store')
    before=w.read(bp,True);need(pin(before)==bp and sha(before['relation_report']['library_lock_provenance'])==row['before_provenance_sha256'],'E_PIN','original before snapshot lock differs')
    def side(z):
        g=z['gate'];lock=z['relation_report']['library_lock_provenance']
        need(g['spec_sha']==row['approved_spec_sha256']==s['gate']['spec_sha'],'E_PIN','original independent approval changed')
        return {'program':pin(z),'lock_provenance_sha256':sha(lock),'ordinary_lock_sha256':sha(lock['ordinary_lock']),
                'locked_dependencies':[{k:v[k]for k in ('id','version','sha256','canonical_direct_sha256')}for v in lock['locked_dependencies']],
                'actual_gate':evidence(profile,z,g)}
    after=None
    if ap is not None:
        need(ap['store_id']==bp['store_id']and ap['revision']==bp['revision']+1
             and ap['source_sha256']==row['draft']['candidate_source_sha256'],'E_PIN','metadata after pin does not denote original candidate')
        z=w.read(ap,True);need(pin(z)==ap and sha(z['relation_report']['library_lock_provenance'])==row['after_provenance_sha256'],'E_PIN','original after snapshot lock differs')
        after=side(z);need(after['ordinary_lock_sha256']==card['new_lock_sha256'],'E_PIN','accepted after ordinary lock differs')
    prior=side(before);need(prior['ordinary_lock_sha256']==card['old_lock_sha256'],'E_PIN','accepted before ordinary lock differs')
    out={'ok':True,'program':cur,'relation':'lock-compare','standard':se.standard_meta(profile),'authority_profile':profile,'view_only':True,
         'permissions':{'read':True,'run':False,'compile':False,'preview':False,'commit':False,'host_grant':False},
         'read_scope':'original exact accepted before/after ProgramPins and stored Gate receipts, no execution or inferred historical pin',
         'transition_revision':int(select),'draft_sha256':row['draft_sha256'],'before':prior,'after':after,
         'after_unavailable_reason':None if after else 'exact accepted post-transition snapshot pin not present in verified lineage/card; not inferred'}
    need(len(canon(out))+1<=cap,'E_BUDGET','exact lock before/after evidence exceeds hard byte cap')
    return out

def invoke(args,*,Workspace,exact_config,read_json,parse):
    c=exact_config(args.workspace);profile=c.get('edit_profile')
    need(c.get('kind')=='flat' and profile in PROFILES,'E_SCOPE','exact closed, atomic or file standard workspace required')
    req=read_json(args.request_file)if args.request_file else parse(args.request)if args.request else {'relation':'overview'}
    need(isinstance(req,dict),'E_QUERY','scope view JSON object')
    need(args.pin is not None or (not args.historical and req.get('relation')=='overview'),'E_PIN','explicit ProgramPin required except current overview bootstrap')
    w=Workspace(c)
    try:
        if profile==se.FILE:
            import standard_file_project as f
            want=f.CORE_SHA
        else:want=se.ATOMIC_CORE_SHA if profile==se.ATOMIC else se.CORE_SHA
        need(c.get('core_sha256')==want,'E_PIN','exact installed scope core required')
        p=read_json(args.pin)if args.pin else w.head_pin()
        s=w.read(p,args.historical);w.impl.engine.verify_pins()
        need(s['gate']['spec_sha']==w.impl.policy.hash,'E_PIN','original approved policy differs')
        out=lock_compare(w,s,profile,req) if req.get('relation')=='lock-compare' else project(profile,s,req)
        need(out['program']==p and w.read(p,args.historical)==s,'E_STALE','scope view source changed during read')
        return out,0
    finally:w.close()
