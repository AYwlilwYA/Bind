"""Read-only guided authoring of the existing atomic leaf Project request.
No new language semantics, engine/version change, write, approval or auto commit.
"""
import copy
from pathlib import Path
from flat_profile import need,sha,canon,pin,file_sha
import standard_direct_large as direct
import standard_atomic_leaf_batch_project as batch_project
import atomic_leaf_batch as batch
ENGINE='aaf2b81fec50d918aa4ed1c6617642d1ff4ecb4ad1aa386bf7f79abf333bb781'
PLANNER='afc6eca381dfbec08112c355009926f83d9c78458b3382029f9f47bfb1ad33fe'
REL='standard-atomic-leaf-batch-draft'
SCHEMA='bind-atomic-leaf-batch-draft-v1'
def literal(x):
    return type(x)is int and -(1<<63)<=x<(1<<63)
def require_scope(ws):
    need(ws.kind=='flat' and ws.c.get('edit_profile')=='standard-0.1-workbench-direct-large-locked' and ws.c.get('atomic_leaf_batch_sha256')==ENGINE and not ws.c.get('frozen_head_sha256') and type(ws.impl.profile)is batch_project.Profile and type(ws.impl.engine)is batch_project.Engine,'E_SCOPE','exact existing atomic leaf batch Project only; no migration')
    need(file_sha(Path(batch_project.__file__))==ENGINE and file_sha(Path(batch.__file__))==PLANNER and ws.impl.engine.pins.get('atomic_leaf_batch_editor')==ENGINE and ws.impl.engine.pins.get('atomic_leaf_batch_planner')==PLANNER,'E_ENGINE','exact original batch implementation')
    ws.impl.engine.verify_pins()

def query(ws,program,req,*,historical=False):
    direct.bn.exact(req,('relation','edits'),('max_bytes','include_authority'))
    extended=req.get('include_authority',False);need(type(extended)is bool,'E_QUERY','include_authority must be an explicit boolean')
    need(req['relation']==REL and not historical,'E_SCOPE','exact current head draft only, never historical edit')
    require_scope(ws)
    limit=req.get('max_bytes',16384);need(type(limit)is int and 4096<=limit<=65536,'E_BUDGET','bounded draft result 4096..65536 bytes')
    edits=req['edits'];need(type(edits)is list and 2<=len(edits)<=8,'E_BUDGET','explicit 2..8 edits')
    for x in edits:
        direct.bn.exact(x,('node_id','value'))
        need(type(x['node_id'])is str and 1<=len(x['node_id'])<=32 and literal(x['value']),'E_TYPE','exact stable NodeID and explicit bounded i64 scalar')
    need(len({x['node_id']for x in edits})==len(edits),'E_CONFLICT','duplicate selected NodeID')
    s=ws.read(program,False);need(pin(s)==program,'E_STALE','exact accepted current ProgramPin')
    reg=s['relation_report']['identity_registry'];app=s['relation_report']['library_lock_provenance']['app'];owner=app['id']+'@'+app['version']
    selected=[]
    for x in edits:
        i=x['node_id'];row=direct.tn.resolve(reg,i);f=row['definition_id'];p=tuple(row['path'])
        need(f.split('::',1)[0]==owner,'E_SCOPE','selected leaf must belong to application, not locked dependency')
        old=direct.canon_node(s,i)
        need(row['kind']=='expr' and type(old)is dict and set(old)=={'op','value'}and old['op']=='const' and literal(old['value']) and old['value']!=x['value'],'E_TYPE','existing changed i64 literal only')
        for a in selected:
            q=tuple(a['path']);need(f!=a['owner'] or(p[:len(q)]!=q and q[:len(p)]!=p),'E_CONFLICT','selected graph paths overlap')
        selected.append({'node_id':i,'owner':f,'path':list(p),'type':'i64','old_value':old['value'],'new_value':x['value'],'old_node_sha':sha(old)})
    request={'op':batch.OP,'program':copy.deepcopy(program),'edits':[{'node_id':z['node_id'],'old_node_sha':z['old_node_sha'],'value':{'op':'const','value':z['new_value']}}for z in selected]}
    # The original Project computes and authenticates the actual preview;
    # no fake token, separate draft semantics or intermediate accepted source.
    # Same original readonly Project/connection, initial exact Workspace.read
    # just authenticated every ProgramPin field. Project.preview itself
    # immediately rechecks head, store/revision/digest, policy, engine and
    # original profile before calling plan. The Workspace.preview wrapper
    # would only repeat one entire Workspace.read. Final read below remains.
    from relations import Project as OriginalProject
    need(type(ws.impl)is OriginalProject and ws.impl.readonly is True,'E_SCOPE','exact original read-only Project connection for draft')
    pv=ws.impl.preview(program['store_id'],program['revision'],program['snapshot_sha256'],request)
    need(pv['program']==program and pv['request']==request and pv['engine_pins']==s['engine_pins'] and pv['approved_spec_sha256']==s['approved_spec_sha'] and pv['identity_registry']==reg and pv['library_lock_provenance']==s['relation_report']['library_lock_provenance'],'E_PIN','actual original preview authority and identities unchanged')
    need(pv['candidate_revision']==program['revision']+1 and pv['status']=='checked_candidate_execution_pending' and pv['runtime_cases']=='not_run_in_preview' and pv['change']['all_node_ids_preserved'] is True and pv['change']['inverse_source_exact'] is True and type(pv['preview_token'])is str and sha({k:v for k,v in pv.items()if k!='preview_token'})==pv['preview_token'],'E_PIN','exact original pending preview, not business acceptance')
    expected=[{'node_id':z['node_id'],'owner':z['owner'],'path':z['path'],'old':{'op':'const','value':z['old_value']},'new':{'op':'const','value':z['new_value']}}for z in selected]
    need(pv['change']['selected_leaves']==expected,'E_DIFF','exact selected old/new leaf evidence')
    brief={k:copy.deepcopy(pv[k])for k in ('preview_token','candidate_source_sha256','candidate_revision','checked_receipt_sha256','approved_spec_sha256','status','runtime_cases','change')}
    brief.update({k+'_sha256':sha(pv[k])for k in ('engine_pins','approval_impact','identity_registry','library_lock_provenance')})
    out={'ok':True,'schema':SCHEMA,'standard':'bind-0.1','program':copy.deepcopy(program),'selected_leaves':selected,'request':request,'preview':brief,'committed':False,'authorization_granted':False,'scope':'read-only exact current original Project preview; complete independent Gate and explicit CAS still required'}
    if extended:
        a=authority(ws,program,s)
        need(a['identity_registry_sha256']==brief['identity_registry_sha256'] and sha(a['library_lock_provenance'])==brief['library_lock_provenance_sha256'],'E_PIN','actual original preview authority differs')
        out['authority']=a
    need(len(canon(out))+1<=limit,'E_BUDGET','draft exceeds requested output budget')
    ws.read(program,False) # Refuse an observed concurrent head change; CAS still enforces the exact pin.
    return out


def authority(ws,program,s):
    # Caller must supply the same freshly authenticated original snapshot.
    # This is the original metadata projection, not a cache or a permission.
    from standard_locked_project import query as project_query
    q=project_query(s,{'relation':'standard-project','max_bytes':65536})
    g=s['gate'];eng=ws.impl.engine;lock=q['library_lock_provenance'];source=s['source'];root=lock['selected_root'];app=lock['app']
    need(ws.c.get('core_sha256')=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8' and source['types']=={} and source['role_scope']==[] and getattr(eng.policy,'execution',None)is None and root['package']==app['id'] and root['version']==app['version'],'E_SCOPE','original ordinary fixed-lock application only')
    need(q['program']==program and sha(source)==program['source_sha256'] and source['schema']==program['source_schema']=='bind-standard-bundle-v0.1' and g['program_sha']==program['source_sha256'] and q['transport_source_sha256']==g['transport_source_sha256']==g['checked']['source_sha256'] and g['spec_sha']==eng.policy.hash==s['approved_spec_sha'] and g['status']=='tested' and s['engine_pins']==eng.pins==g['pins'],'E_PIN','original current standard source, transport, engine and stored Gate evidence differ')
    need(q['identity_registry_sha256']==sha(s['relation_report']['identity_registry']) and type(q['port_registry_sha256'])is str and len(q['port_registry_sha256'])==64 and all(c in '0123456789abcdef' for c in q['port_registry_sha256']) and lock==s['relation_report']['library_lock_provenance'],'E_PIN','original accepted lock/registries differ')
    cases=g['cases']
    need(type(cases)is list and 1<=len(cases)<=4096 and len({x['id']for x in cases})==len(cases) and g['checked']['effect_mask']==0 and g['checked']['independent_transport_verified']is True and all(x['actual_sha256']==x['expected_sha256']==sha(x['actual']['value']) and x['actual']['independent_transport_verified']is True for x in cases),'E_PIN','original finite independent stored Gate differs')
    # Authenticate the approval list against the actual separately
    # approved policy document on this same original Project. Do not
    # derive approval from observed results or expose policy arguments.
    approved=[{'id':x['id'],'args_sha256':sha(x['args']),'expected_sha256':sha(x['expected'])}for x in eng.policy.doc['cases']]
    executed=[{'id':x['id'],'args_sha256':x['args_sha256'],'expected_sha256':x['expected_sha256']}for x in cases]
    need(approved==executed,'E_PIN','independently approved exact case order and hashes differ from stored Gate')
    return {'schema':'bind-atomic-leaf-batch-authority-v1','program':copy.deepcopy(program),'core_sha256':ws.c['core_sha256'],'editor_sha256':ENGINE,'planner_sha256':PLANNER,'engineering_scope':ws.c['edit_profile'],'verified_engine_class':type(ws.impl.profile).__module__+'.'+type(ws.impl.profile).__name__,'approved_policy_sha256':g['spec_sha'],'stored_gate_sha256':sha(g),'finite_case_count':len(cases),'approved_case_evidence_sha256':sha(approved),'engine_pins_sha256':sha(eng.pins),'identity_registry_sha256':q['identity_registry_sha256'],'port_registry_sha256':q['port_registry_sha256'],'library_lock_provenance':copy.deepcopy(lock),'fresh_execution':False,'authorization_granted':False,'automatic_migration':False}

REVIEWED_COMMIT='bind-atomic-leaf-reviewed-commit-v1'
def verify_reviewed(ws,program,envelope,token):
    # No candidate execution, publication, proof or authorization cache.
    # Every accepted fact is freshly rederived before the original commit.
    direct.bn.exact(envelope,('schema','request','authority'))
    need(envelope['schema']==REVIEWED_COMMIT and type(token)is str and len(token)==64 and all(c in '0123456789abcdef' for c in token),'E_INPUT','exact reviewed atomic envelope and original token')
    require_scope(ws)
    r=envelope['request'];direct.bn.exact(r,('op','program','edits'))
    need(r['op']==batch.OP and r['program']==program and type(r['edits'])is list and 2<=len(r['edits'])<=8,'E_SCOPE','exact current reviewed original batch request')
    need(type(envelope['authority'])is dict and len(canon(envelope))+1<=65536,'E_BUDGET','bounded reviewed authority envelope')
    s=ws.read(program,False);need(pin(s)==program,'E_STALE','exact accepted current ProgramPin')
    need(authority(ws,program,s)==envelope['authority'],'E_STALE','fresh original reviewed accepted authority differs')
    return r
def commit_reviewed(ws,program,envelope,token):
    from relations import Project as OriginalProject
    need(type(ws.impl)is OriginalProject and ws.impl.readonly is False and ws.c.get('writable')is True,'E_READONLY','original explicit writable Project only')
    r=verify_reviewed(ws,program,envelope,token)
    # Same exact accepted ProgramPin. Original Workspace.commit and
    # Project.commit still freshly verify current head and plan, recompute
    # the complete original preview report/token, require_ready, execute
    # the independent Gate and publication CAS. No custom publish route.
    return ws.commit(program,r,token,False)
