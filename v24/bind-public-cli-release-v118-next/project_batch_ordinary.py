"""Ordinary run/preview/commit for the existing explicit pinned batch Store.
Only a fresh V138 batch locator plus a separately selected current Pin.
Original Project CAS and engine stay unchanged; no policy epoch migration.
"""
from pathlib import Path
import os
import project_batch_gate as batch
from project_batch_gate import need,sha,canon,parse,capture,strictpath,validate_pin,db_identity,Error

def locator_kind(path):
    """Strict bounded read for explicit locator routing; never fallback."""
    return parse(capture(strictpath(path))[0]).get('schema')

def open_scope(a,result,*,write=False):
    root,core,runner=batch.bootstrap(result)
    lp=strictpath(a.locator);lr=capture(lp);loc=parse(lr[0])
    need(type(loc)is dict and set(loc)==batch.LOCATOR_FIELDS and loc['schema']==batch.LOCATOR and loc['scope']==batch.SCOPE and loc['core_sha256']==batch.CORE_SHA and loc['batch_driver_sha256']==batch.DRIVER_SHA and loc['batch_adapter_sha256']==batch.file_sha(Path(batch.__file__).resolve()) and type(loc['database'])is str and type(loc['policy'])is str and type(loc['store_id'])is str and all(batch.issha(loc[k])for k in ('engine_pins_sha256','approved_spec_sha256','policy_raw_sha256')),'E_PIN','exact explicit historical batch locator required')
    anchor=validate_pin(loc['program']);need(anchor['store_id']==loc['store_id'] and anchor['revision']==1,'E_PIN','exact original initial locator')
    pp=strictpath(loc['policy']);praw=capture(pp);doc=parse(praw[0]);need(batch.digest(praw[0])==loc['policy_raw_sha256'] and sha(doc)==loc['approved_spec_sha256'],'E_POLICY','exact original approved policy changed')
    pf=strictpath(a.pin);pr=capture(pf);program=validate_pin(parse(pr[0]));need(program['store_id']==anchor['store_id'],'E_PIN','explicit selected Pin is not in this Store')
    db=strictpath(loc['database']);inode=db_identity(db)[:3]
    need(len({lp,pf,pp,db})==4 and len({(q.stat().st_dev,q.stat().st_ino)for q in (lp,pf,pp,db)})==4 and not db.is_relative_to(root),'E_INPUT','separate local locator/Pin/policy/authority required')
    policy=batch.FlatPolicy(doc,loc['approved_spec_sha256']);batch.pure_policy(policy)
    profile=batch.Profile(policy,core,batch.CORE_SHA,runner)
    need(sha(profile.engine.pins)==loc['engine_pins_sha256'],'E_ENGINE','original batch engine pins changed')
    def unchanged():
        need(db_identity(db)[:3]==inode and capture(lp)==lr and capture(pf)==pr and capture(pp)==praw,'E_STALE','original locator/Pin/policy/DB identity changed')
    # The original require_policy is called inside the original BEGIN
    # IMMEDIATE before the unchanged original head/history CAS.
    class GuardedProject(batch.Project):
        def require_policy(self):
            unchanged()
            return super().require_policy()
    def authenticate(p):
        old=p.historical(anchor['store_id'],anchor['revision'],anchor['snapshot_sha256'])
        validate_pin(anchor,batch.pin(old))
        s=p.head(anchor['store_id']);validate_pin(program,batch.pin(s))
        unchanged()
        return s
    p=GuardedProject(db,policy,profile,readonly=True,create=False)
    # Watch begins before first historical/current admission. The reader
    # (not a second late connection) stays open throughout readonly work.
    version=p.db.execute('PRAGMA data_version').fetchone()[0];initial_db=db_identity(db)
    try:
        s=authenticate(p)
        need(p.db.execute('PRAGMA data_version').fetchone()[0]==version and db_identity(db)==initial_db,'E_STALE','authority changed during initial read admission')
    except BaseException:
        p.close();raise
    if write:
        p.close();unchanged()
        p=GuardedProject(db,policy,profile,readonly=False,create=False)
        try:s=authenticate(p)
        except BaseException:
            p.close();raise
    def final_read():
        need(not write,'E_READONLY','read-only admission watcher required')
        x=authenticate(p)
        need(canon(x)==canon(s) and p.db.execute('PRAGMA data_version').fetchone()[0]==version and db_identity(db)==initial_db,'E_STALE','authority changed during read or historical reauthentication')
    return root,p,s,program,unchanged,(lp,pf,pp,db),final_read

def guarded_leaf(s,req):
    # Existing ordinary graph leaf editor only (no new typed literal behavior).
    need(type(req)is dict and set(req)=={'op','node_id','old_node_sha','value'} and req['op']=='standard_replace_leaf_v1','E_EDIT','one existing ordinary leaf operation only')
    need(type(req['node_id'])is str and isinstance(req['value'],dict) and req['value'].get('op')=='const' and set(req['value'])=={'op','value'} and type(req['value']['value']) in (str,int,bool,type(None)) and batch.issha(req['old_node_sha']),'E_EDIT','exact existing ordinary const leaf request required')
    import standard_direct_large as dl
    old=dl.canon_node(s,req['node_id'])
    need(type(old)is dict and set(old)=={'op','value'} and old['op']=='const' and sha(old)==req['old_node_sha'] and type(old['value']) is type(req['value']['value']) and canon(old)!=canon(req['value']),'E_STALE','exact changed same-type existing const leaf only')

def run(a,result):
    root,p,s,program,unchanged,authority_inputs,final_read=open_scope(a,result)
    try:
        b=batch.pure_source(s['source'])
        root_id,origins=batch.eligibility(b)
        entry=a.entry if a.entry is not None else root_id
        need(type(entry)is str and bool(entry) and entry in origins and origins[entry]['section']=='defs','E_REFERENCE','unknown actual declared root')
        ip=None;iraw=None
        if a.args is not None:args=parse(a.args)
        else:
            ip=strictpath(a.args_file or Path('input.json'));iraw=capture(ip)
            need(not any(os.path.samefile(ip,x)for x in authority_inputs),'E_INPUT','separate exact run input file required')
            args=parse(iraw[0])
        need(type(args)is dict,'E_INPUT','named input object required')
        # Independently check this exact snapshot and selected input, not
        # merely a prior Gate case or policy cache.
        prepared=p.engine.prepare(s['source'],s['revision'])
        tr=p.engine.call(b,s['revision'],'translate')
        ir=tr['ir'];ih=prepared['check']['checked_ir_sha256'];resolved=prepared['check']['resolved_graph_sha256']
        stored=s['gate']['checked'];checked=prepared['check'];admission=checked.get('admission_profile')
        need(prepared['source_sha256']==program['source_sha256']==sha(s['source']) and sha(b)==stored['source_sha256']==checked['source_sha256']==tr['source_sha256'] and stored['revision']==checked['revision']==tr['revision']==program['revision'] and stored['entry']==checked['entry']==tr['entry']==root_id and sha(ir)==ih==tr['checked_ir_sha256']==stored['checked_ir_sha256'] and tr['resolved_graph_sha256']==resolved==stored['resolved_graph_sha256'] and admission in ('source_checked_then_independently_verified_ir','source_checked_then_independently_verified_mixed_scalar_ir','source_checked_then_independently_verified_v5') and admission==stored.get('admission_profile')==tr.get('admission_profile') and sha(tr)==prepared['projection']['actual_translate_receipt_sha256'],'E_PIN','original independently checked current IR differs')
        need(entry in {f['id'] for f in ir['functions']},'E_REFERENCE','selected root absent from checked program')
        rows,evidence=p.engine._run_batch(b,ir,s['revision'],[{'id':'explicit-run','entry':entry,'args':args}],sha(b),ih,resolved,tr['admission_profile'])
        final_read()
        if ip is not None:need(capture(ip)==iraw,'E_STALE','run input file changed during execution')
        x=rows[0]['result']
        return {'ok':x['ok'],'status':'executed' if x['ok'] else 'runtime_refused','program':program,'value':x.get('value'),'code':x.get('code'),'actual_core':x,'actual_independent_batch':evidence,'input_sha256':sha(args),'input_file_raw_sha256':None if iraw is None else batch.digest(iraw[0]),'business_accepted':False,'authority_write':False},0 if x['ok'] else 1
    finally:p.close()

def edit(a,result,*,publish_files):
    write=a.project_action=='commit'
    root,p,s,program,unchanged,authority_inputs,final_read=open_scope(a,result,write=write)
    try:
        rp=strictpath(a.request_file);rr=capture(rp);req=parse(rr[0]);guarded_leaf(s,req)
        need(not any(os.path.samefile(rp,x)for x in authority_inputs), 'E_INPUT','separate edit request required')
        dest=None
        if write:
            need(a.next_pin is not None,'E_OUTPUT','explicit new --next-pin required for batch commit')
            dest=strictpath(a.next_pin);need(dest.parent.is_dir()and not os.path.lexists(dest) and not dest.is_relative_to(root),'E_OUTPUT','new next Pin outside kit required')
        check_inputs=unchanged
        # Include request capture and destination guard inside original
        # require_policy (also invoked inside BEGIN IMMEDIATE).
        def inputs():
            check_inputs();need(capture(rp)==rr,'E_STALE','exact request changed')
        original_require=p.require_policy
        def require():
            inputs()
            return original_require()
        p.require_policy=require
        args=(program['store_id'],program['revision'],program['snapshot_sha256'],req)
        if not write:
            preview=p.preview(*args);inputs();final_read()
            return {'ok':True,'program':program,'preview':preview,'preview_token':preview['preview_token'],'status':preview['status'],'authority_write':False},0
        need(not os.path.lexists(dest),'E_OUTPUT','new next Pin already exists before commit')
        committed=p.commit(*args,preview_token=a.preview_token);nextpin=validate_pin(batch.pin(committed))
        response={'ok':True,'status':'committed','program':nextpin,'previous_program':program,'gate':committed['gate'],'actual_batch':p.engine.last_batch,'committed':True}
        # A late output collision cannot undo a committed CAS. Return its
        # exact new Pin, not a subsequently read HEAD or retry instruction.
        try:
            publish_files([(dest,canon(nextpin)+b'\n')])
        except Exception as exc:
            # The original CAS already returned a committed snapshot; the
            # original publisher may raise a different CLI Error class.
            # Authenticate its precise historical/current digest, not a
            # potentially newer HEAD. Never retry or claim rollback.
            try:
                actual=p.historical(nextpin['store_id'],nextpin['revision'],nextpin['snapshot_sha256'])
                validate_pin(nextpin,batch.pin(actual))
                need(canon(actual)==canon(committed),'E_PIN','actual committed candidate differs')
            except Exception as confirm:
                return {'ok':False,'code':'E_COMMIT_UNCONFIRMED','status':'commit_unconfirmed','error':str(exc),'confirmation_error':str(confirm),'program_candidate_not_accepted_claim':nextpin,'previous_program':program,'pin_file_written':False,'requested_pin_file':str(dest),'instruction':'Do not retry commit; verify exact candidate snapshot with original trusted authority.'},1
            return {**response,'ok':False,'code':'E_PIN_PUBLISH_AFTER_COMMIT','error':str(exc),'pin_file_written':False,'requested_pin_file':str(dest),'instruction':'Original CAS committed. Preserve returned exact program Pin; do not retry.'},1
        return {**response,'pin_file_written':True,'next_pin_file':str(dest)},0
    finally:p.close()

def invoke(a,result,*,publish_files):
    need(a.project_action in ('run','preview','commit'),'E_SCOPE','explicit batch run or single leaf preview/commit only')
    return run(a,result)if a.project_action=='run' else edit(a,result,publish_files=publish_files)
