"""Read-only ordinary rule review against an explicit authenticated current epoch.

No new approval/transition, no evaluation, no mutation or old locator adoption.
The selected existing epoch reader authenticates the actual complete chain.
"""
import hashlib,pathlib,stat,types
from project_policy_transition_review import capture,parse,canon,sha,comparison,need,FIELDS,FLAT

SCHEMA='bind-standard-policy-epoch-locator-v1'

def invoke(a,result,*,q,detected,adapter_self):
    need(a.previous_workspace is not None and a.previous_pin is not None,
         'E_INPUT','explicit current epoch locator and ProgramPin both required')
    need(type(a.transition_offset)is int and a.transition_offset>=0 and
         type(a.transition_limit)is int and 1<=a.transition_limit<=128,
         'E_INPUT','bounded transition page')
    root=pathlib.Path(result['root']).resolve()
    lp=pathlib.Path(a.previous_workspace).absolute()
    pf=pathlib.Path(a.previous_pin).absolute()
    dp=pathlib.Path(a.policy).absolute()
    watched={}
    def add(p,limit=8*1024*1024):
        need(p not in watched,'E_INPUT','distinct exact epoch review inputs')
        b=capture(p,limit)
        need(b[1][:2] not in [v[1][:2] for v in watched.values()],
             'E_INPUT','distinct exact epoch review input inodes')
        watched[p]=b
        return b[0]
    helper,helper_raw,helper_sha=adapter_self
    need(helper==pathlib.Path(__file__).absolute() and
         stat.S_IMODE(helper_raw[1][2])==0o644 and
         hashlib.sha256(helper_raw[0]).hexdigest()==helper_sha and
         add(helper,256*1024)==helper_raw[0] and watched[helper]==helper_raw,
         'E_ENGINE','exact dispatched review helper identity differs')
    loc=parse(add(lp,65536))
    need(canon(loc)==canon(detected) and loc.get('schema')==SCHEMA,
         'E_STALE','explicit epoch locator changed during dispatch')
    which=loc.get('epoch_adapter_sha256')
    need(which in (q.EPOCH_INTERVAL_SHA,q.EPOCH_V2_SHA,q.EPOCH_SCALAR_SHA,q.EPOCH_BATCH_SHA,q.EPOCH_LOCKED_SHA),
         'E_SCOPE','explicit current supported epoch adapter required; old recovery locator is not promoted')
    # Capture exact allowlisted original adapter before dispatch. The
    # original bootstrap/load_locator validates its schema, exact core,
    # current adapter, policy raw and declared DB identity BEFORE SQLite.
    names={q.EPOCH_INTERVAL_SHA:'project_policy_epoch_ordinary.py',
           q.EPOCH_V2_SHA:'project_policy_epoch_structural_v2.py',
           q.EPOCH_SCALAR_SHA:'project_policy_epoch_scalar_formal.py',
           q.EPOCH_BATCH_SHA:'project_policy_epoch_fresh_batch.py',q.EPOCH_LOCKED_SHA:'project_policy_epoch_locked.py'}
    mp=pathlib.Path(result['current_cli']).absolute().parent/names[which]
    raw=add(mp,256*1024)
    need(hashlib.sha256(raw).hexdigest()==which and
         stat.S_IMODE(watched[mp][1][2])==0o644,
         'E_ENGINE','exact original epoch reader bytes/mode differ')
    m=q.epoch_module(which)
    need(pathlib.Path(m.__file__).absolute()==mp and capture(mp)==watched[mp],
         'E_ENGINE','exact dispatched old epoch reader identity differs')
    flat,rel,graph,draft_module,core=m.bootstrap(result)
    if which==q.EPOCH_INTERVAL_SHA:
        loaded,lr,oldp,opr,old=m.load_locator(lp,core)
    else:
        loaded,lr,oldp,opr,old=m.load_locator(lp,core,(mp,watched[mp],which))
    need(canon(loaded)==canon(loc) and watched[lp]==lr and
         add(oldp)==opr[0] and watched[oldp]==opr,
         'E_STALE','original exact locator/policy changed during authentication')
    oldraw=opr[0]
    need(loaded.get('allow_policy_transition') is True,'E_READONLY',
         'explicit trusted epoch transition scope required')
    pin=parse(add(pf));draft=parse(add(dp))
    need(type(pin)is dict and set(pin)==m.PIN_FIELDS and
         type(pin['revision'])is int and pin['revision']>=1 and
         canon(pin)==canon(loaded['current_program']),
         'E_STALE','exact externally selected current epoch Pin required')
    # Persistent watcher is opened only after original locator checks and
    # before the first actual full chain authentication. No DB supplied by
    # a malformed/unmatched locator reaches this new connection.
    db=pathlib.Path(loaded['database'])
    identity=m.db_inode(db)
    need(type(loaded['database_identity'])is list and
         all(type(x)is int for x in loaded['database_identity']) and
         canon(list(identity))==canon(loaded['database_identity']),
         'E_STALE','externally pinned exact DB identity changed')
    need(identity[:2] not in [v[1][:2] for v in watched.values()],
         'E_INPUT','authority DB must be distinct from review inputs')
    need(all(capture(p)==b for p,b in watched.items()),
         'E_STALE','exact inputs changed before opening watcher')
    c=m.open_db(db,expected=identity)
    try:
        v=c.execute('PRAGMA data_version').fetchone()[0]
        args=types.SimpleNamespace(locator=lp,pin=pf)
        def checked_read():
            rec,rc=q.epoch_route(which,'read',args,result)
            need(rc==0 and rec.get('ok') is True and rec.get('read_only') is True and
                 rec.get('historical') is False and
                 canon(rec.get('program'))==canon(rec.get('current_program'))==canon(pin) and
                 canon(loc.get('current_program'))==canon(pin) and
                 rec.get('selected_epoch')==rec.get('current_epoch') and
                 rec.get('epoch_chain_sha256')==loc.get('epoch_chain_sha256') and
                 rec.get('selected_policy_sha256')==loc.get('approved_spec_sha256') and
                 rec.get('source_sha256')==pin.get('source_sha256'),
                 'E_STALE','exact current epoch and Pin required for rule review')
            return rec
        before=checked_read()
        # The actual reader checks the stored canonical policy and full chain.
        # Bind the compared external bytes to that authenticated current policy.
        oldh=sha(old)
        need(oldh==before['selected_policy_sha256'] and
             hashlib.sha256(oldraw).hexdigest()==loc.get('policy_raw_sha256') and
             before['stored_gate_cases']==len(old['cases']),
             'E_POLICY','exact current approved policy/raw bytes differ')
        need(type(old)is dict and type(draft)is dict and set(old)==set(draft)==FIELDS and
             old['schema']==draft['schema']=='bind-approved-flat-workspace-v1' and
             old['ordinary_rule_pins'] is None and draft['ordinary_rule_pins'] is None,
             'E_SCOPE','plain independent finite cases only')
        import flat_profile
        need(flat_profile is flat,'E_ENGINE','original bootstrapped policy validator differs')
        fp=root/'bind-flat-authority-next/src/flat_profile.py'
        need(pathlib.Path(flat_profile.__file__).resolve()==fp and
             hashlib.sha256(add(fp)).hexdigest()==FLAT,
             'E_ENGINE','exact original finite policy schema validator')
        newh=sha(draft)
        # Same original schema constructor + verifier as ordinary rules.
        # It checks unique case IDs; comparison checks unique entry/args.
        flat_profile.FlatPolicy(draft,newh).verify()
        rows,counts=comparison(old,draft);ctx=sha(rows)
        need(a.expected_transition_sha256 is None or a.expected_transition_sha256==ctx,
             'E_STALE','exact comparison context changed')
        need(a.transition_offset<=len(rows),'E_INPUT','transition page offset outside result')
        page=rows[a.transition_offset:a.transition_offset+a.transition_limit]
        noff=a.transition_offset+len(page)
        # This is review, not admission: legal draft shape can still contain
        # a wrong expected value; the original new Gate decides execution.
        eligible=(newh!=oldh and draft['revision']>old['revision'])
        after=checked_read()
        need(canon(before)==canon(after) and
             c.execute('PRAGMA data_version').fetchone()[0]==v and
             m.db_inode(db)==identity and
             all(capture(p)==b for p,b in watched.items()),
             'E_STALE','original epoch authority or exact review inputs changed')
        return {'ok':True,'schema':'bind.project-independent-policy-transition-review-v1',
          'standard_id':'bind-0.1','program':pin,
          'original_approved_policy_sha256':oldh,'original_policy_revision_label':old['revision'],
          'original_gate_case_count':before['stored_gate_cases'],'draft_policy_sha256':newh,
          'draft_raw_sha256':hashlib.sha256(watched[dp][0]).hexdigest(),
          'draft_policy_revision_label':draft['revision'],
          'draft_label_increased':draft['revision']>old['revision'],'draft_schema_checked_only':True,
          'original_case_count':len(old['cases']),'draft_case_count':len(draft['cases']),
          'comparison_counts':counts,'comparison_sha256':ctx,'offset':a.transition_offset,
          'next_offset':noff if noff<len(rows) else None,'rows':page,
          'approval_granted':False,'draft_approved':False,'new_authority_created':False,
          'same_store_policy_transition_supported':True,'draft_meets_epoch_digest_and_label_prerequisite':eligible,
          'original_current_epoch':before['current_epoch'],'original_epoch_chain_sha256':before['epoch_chain_sha256'],
          'original_gate_sha256':before['gate_sha256'],'original_checked_ir_sha256':before['checked_ir_sha256'],
          'execution_performed':False,'original_full_gate_reexecuted':False,
          'explicit_new_independent_approval_and_full_gate_required':True,
          'scope':'exact current epoch finite-case overlap/difference review only; no business equivalence, approval, execution or policy update; original full Gate and CAS remain separate'},0
    finally:c.close()
