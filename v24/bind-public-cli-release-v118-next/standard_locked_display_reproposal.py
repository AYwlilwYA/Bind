"""Conservative exact re-proposal for one existing app port display rename.

The original accepted locked Project alone validates snapshots, calculates
both previews and later commits. No write, migration, synthetic authority,
business approval, merge or inference about dynamic target resolution.
"""
import copy,re
from flat_profile import need,pin,sha,canon,at
import standard_locked_project as locked
import standard_direct_large as base

OP='standard_port_display_rename_v1'
MAX_HISTORY=8
HEX=re.compile(r'[0-9a-f]{64}\Z')
PIN_KEYS={'store_id','revision','snapshot_sha256','source_schema','source_sha256'}

def pin_check(v):
    need(isinstance(v,dict)and set(v)==PIN_KEYS and isinstance(v['store_id'],str)and bool(v['store_id'])and type(v['revision'])is int and v['revision']>0 and v['source_schema']==base.SCHEMA and all(isinstance(v[k],str)and HEX.fullmatch(v[k])for k in ('snapshot_sha256','source_sha256')),'E_PIN','exact standard ProgramPin required')
    return v

def request_check(req,token):
    need(isinstance(req,dict)and req.get('op')==OP,'E_SCOPE','only existing explicit app port display rename')
    need(set(req)=={'op','definition_id','port_id','expected_definition_sha','name'}and all(isinstance(req[k],str)and bool(req[k])for k in ('definition_id','port_id','expected_definition_sha','name')) and HEX.fullmatch(req['expected_definition_sha']) and len(req['name'].encode('utf8'))<=256 and isinstance(token,str)and HEX.fullmatch(token),'E_INPUT','exact bounded original rename request and preview token required')

def owned(s):
    lock=s['relation_report']['library_lock_provenance'];app=lock['app']
    return app['id']+'@'+app['version']

def view(s):
    src=s['source']
    need(src.get('schema')==base.SCHEMA and src.get('port_encoding')==base.ENC and src.get('invoke_encoding')==base.INV and src.get('types')=={} and src.get('role_scope')==[],'E_SCOPE','exact ordinary locked direct static encoding only')
    return base.canonical_defs(s)

def anchor(s,req):
    d=view(s);f=req['definition_id'];pid=req['port_id']
    need(f in d,'E_REFERENCE','exact requested definition absent')
    need(f.split('::',1)[0]==owned(s),'E_SCOPE','locked dependency is not an application display edit')
    fn=d[f];ports=fn['ports']
    need(pid in ports,'E_REFERENCE','exact stable requested PortID belongs to another definition or is missing')
    registry=s['relation_report']['identity_registry']['live'];own={n:r for n,r in registry.items()if r['definition_id']==f}
    facts=[]
    for n,r in registry.items():
        if r['kind'] not in ('expr','stmt'):continue
        v=at(d[r['definition_id']],r['path'])
        if not isinstance(v,dict):continue
        op=v.get('op')
        # Only exact explicit structural references are enumerated. Unresolved
        # dynamic targets are NOT inferred; the whole raw graph and actual
        # lowered transport must remain unchanged outside display fields.
        if op in ('call','closure') and v.get('target')==f:
            facts.append({'node_id':n,'owner':r['definition_id'],'path':r['path'],'kind':op,'source_sha256':sha(v)})
        elif r['definition_id']==f and ((op=='ref' and v.get('id')==pid)or(op in ('bind','unbind') and v.get('target')==pid)):
            facts.append({'node_id':n,'owner':f,'path':r['path'],'kind':op,'source_sha256':sha(v)})
    facts.sort(key=lambda z:z['node_id'])
    return {'definition_id':f,'definition_sha256':sha(fn),'port_id':pid,'port_declaration_sha256':sha(ports[pid]),'owner_identity_registry_sha256':sha(own),'explicit_static_ref_count':len(facts),'explicit_static_refs_sha256':sha(facts)}

def fixed(s):
    return {'approved_spec_sha256':s['approved_spec_sha'],'original_engine_pins_sha256':sha(s['engine_pins']),
            'library_lock_provenance_sha256':sha(s['relation_report']['library_lock_provenance']),
            'identity_registry_sha256':sha(s['relation_report']['identity_registry']),
            'checked_ir_sha256':s['gate']['checked']['checked_ir_sha256'],'transport_source_sha256':s['gate']['transport_source_sha256']}

def display_delta(prev,nxt,request_owner):
    """Only single existing app display field differences per adjacent revision.
    Never infer a historical request; prove the exact accepted source delta."""
    pd=view(prev);nd=view(nxt)
    need(set(pd)==set(nd),'E_CONFLICT','definition directory changed')
    revcopy=copy.deepcopy(nxt['source']);restore=base.defs_raw(revcopy);changes=[]
    for f in pd:
        a,z=pd[f],nd[f];need(set(a['ports'])==set(z['ports']),'E_CONFLICT','stable port set changed')
        for pid in a['ports']:
            q,r=a['ports'][pid],z['ports'][pid]
            if q['name']==r['name']:continue
            need(f.split('::',1)[0]==owned(prev)and f!=request_owner,'E_CONFLICT','selected owner or locked dependency display changed during accepted history')
            changes.append({'definition_id':f,'port_id':pid,'old_display_name':q['name'],'new_display_name':r['name']})
            restore[f]['ports'][pid]['name']=q['name']
    need(len(changes)==1 and canon(revcopy)==canon(prev['source']),'E_CONFLICT','intervening revision is not exactly one disjoint application display-field change')
    return changes[0]

def verify_preview(pv,s,req,program):
    expected=copy.deepcopy(s['source']);d=base.defs_raw(expected)[req['definition_id']]
    d['ports'][req['port_id']]['name']=req['name']
    need(pv['program']==program and pv['request']==req and pv['candidate_source_sha256']==sha(expected) and pv['status']=='checked_candidate_execution_pending' and pv['runtime_cases']=='not_run_in_preview' and pv['change'].get('wire_unchanged')is True and pv['identity_registry']==s['relation_report']['identity_registry'] and pv['library_lock_provenance']==s['relation_report']['library_lock_provenance'] and pv['approved_spec_sha256']==s['approved_spec_sha'] and pv['engine_pins']==s['engine_pins'],'E_PIN','original actual checked preview differs from exact display candidate')
    return {k:pv[k]for k in ('preview_token','candidate_source_sha256','candidate_revision','checked_receipt_sha256','approved_spec_sha256','status','runtime_cases','change')}

def reconcile(ws,oldpin,newpin,req,token,max_bytes):
    need(ws.kind=='flat'and ws.c.get('edit_profile')==locked.PROFILE and type(ws.impl.profile)is locked.LockedDirectProfile,'E_SCOPE','exact current locked ordinary authority only; no other profile migration')
    need(type(max_bytes)is int and 4096<=max_bytes<=65536,'E_RESOURCE','bounded response 4096..65536')
    oldpin=pin_check(oldpin);newpin=pin_check(newpin);request_check(req,token)
    need(oldpin['store_id']==newpin['store_id']==ws.c['store_id'],'E_PIN','same exact original locked StoreID required')
    need(0<newpin['revision']-oldpin['revision']<=MAX_HISTORY,'E_STALE','bounded newer accepted history 1..8 revisions required')
    old=ws.read(oldpin,historical=True);cur=ws.read(newpin)
    a=anchor(old,req);need(a['definition_sha256']==req['expected_definition_sha'],'E_STALE','actual old selected owner fingerprint differs')
    facts=fixed(old);history=[cur];v=cur
    while v['revision']>old['revision']:
        v=ws.impl.historical(oldpin['store_id'],v['revision']-1,v['parent']);history.append(v)
    need(pin(v)==oldpin,'E_STALE','actual accepted ancestry differs from requested base')
    h=[];prev=old
    for s in reversed(history[:-1]):
        need(s['parent']==pin(prev)['snapshot_sha256'] and s['revision']==prev['revision']+1,'E_PIN','actual adjacent accepted ancestry differs')
        need(fixed(s)==facts,'E_CONFLICT','original policy, engine, exact lock, identity registry or checked transport changed')
        need(anchor(s,req)==a,'E_CONFLICT','complete selected owner/port or explicit reference facts changed')
        change=display_delta(prev,s,a['definition_id'])
        h.append({'program':pin(s),'accepted_source_delta':change});prev=s
    # The historical preview is a prior checked proposal, not approval.
    oc,_,op=ws.impl.profile.plan(old,req)
    need(op['candidate_source_sha256']==sha(oc)and op['preview_token']==token,'E_STALE','exact original historical preview token differs')
    verify_preview(op,old,req,oldpin)
    # Original current API rechecks exact accepted head and actual candidate.
    pv=ws.preview(newpin,req);brief=verify_preview(pv,cur,req,newpin)
    need(brief['preview_token']!=token,'E_PIN','new original preview token must differ')
    ws.read(newpin)
    out={'ok':True,'status':'fresh_checked_proposal_execution_pending','base_program':oldpin,'current_program':newpin,
         'request':req,'historical_preview_token':token,'new_preview':brief,'selected_anchor':a,'accepted_history':h,'unchanged_original_facts':facts,
         'scope':'bounded exact original locked display-only history, complete selected owner and explicit static references unchanged; no dynamic-target inference, no automatic merge or business approval',
         'authorization_granted':False,'committed':False,'actual_original_Gate_not_run_in_preview':True}
    need(len(canon(out))+1<=max_bytes,'E_BUDGET','bounded actual re-proposal receipt')
    return out,0
