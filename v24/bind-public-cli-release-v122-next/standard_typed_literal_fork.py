"""Explicit non-destructive Bind 0.1 authoring branch. No language/engine change."""
from __future__ import annotations
import copy,os,stat
from pathlib import Path

def invoke(a,*,Workspace,exact_config,read_json,get_flat_project,canon,sha,need,root,publish_files,rawsha,standard_entry,typed_editor_sha):
    need(a.standard==standard_entry.STANDARD and a.edit_profile=='expression-v1' and a.source_profile=='ordinary-v1' and a.typed_literal_editor and a.from_workspace is not None and a.from_pin is not None and not any(getattr(a,k,None) for k in ('source','package','package_entry','library_dir','library_lock','core','core_sha256','editable_package','role_control','multi_entry_editor','statement_editor','definition_editor','definition_migration','clipboard_editor','control_clipboard_editor','signature_lifecycle_editor','graph_move_editor','project_clipboard_editor','library_upgrades')),'E_INPUT','explicit current source workspace/pin and new independent approval only; no source, engine or scope override')
    db,ws=a.database.absolute(),a.workspace.absolute()
    need(db.resolve()!=ws.resolve() and all(p.parent.is_dir() and not os.path.lexists(p) for p in (db,ws)),'E_OUTPUT','two distinct absent output paths required')
    c=exact_config(a.from_workspace)
    need(c['kind']=='flat' and c.get('edit_profile')==standard_entry.DIRECT_LARGE and not any(k in c for k in ('source_profile','definition_clone_editor_sha256','typed_literal_editor_sha256')),'E_SCOPE','exact original ordinary direct editor only, no stacked permissions')
    core=Path(root)/standard_entry.CORE_REL
    need(core.is_file()and rawsha(core)==c['core_sha256']==standard_entry.CORE_SHA and stat.S_IMODE(core.stat().st_mode)==0o755 and c['core'].is_file() and rawsha(c['core'])==c['core_sha256'],'E_ENGINE','exact existing and installed standard core required')
    need(a.policy.is_file() and not os.path.samefile(a.policy,c['policy']),'E_POLICY','explicit separately supplied independently approved rule document required')
    doc=read_json(a.policy)
    need(isinstance(doc,dict) and 'execution' not in doc and isinstance(doc.get('cases'),list) and len({x.get('entry') for x in doc['cases'] if isinstance(x,dict) and isinstance(x.get('entry'),str)})==1 and sha(doc)==a.approved_spec_sha256==c['approved_spec_sha256'],'E_POLICY','explicit identical independently approved single-root rules and digest required; changed rule/permission is not an editor branch')
    old=Workspace(c,write=False)
    try:
        import standard_direct_large as base
        import standard_typed_literal_project as literal
        need(type(old.impl.profile)is base.DirectProfile and type(old.impl.engine)is base.Engine,'E_SCOPE','exact original direct authoring implementation required')
        p=read_json(a.from_pin);s=old.read(p);source=s['source'];reg=s['relation_report']['identity_registry']
        row=old.impl.db.execute('SELECT digest,data FROM approved WHERE single=1').fetchone()
        need(row and row[0]==a.approved_spec_sha256 and bytes(row[1])==canon(doc) and canon(old.impl.policy.doc)==canon(doc),'E_POLICY','original accepted independent policy differs')
        need(literal.admits(source),'E_TARGET_UNSUPPORTED','ordinary role-free source containing actual canonical fixed-width integer literal required')
        w,ports,_=base.wire_from_direct(source);orig,defs=base.up.views(w)
        base.up.verify_nodes(w,orig,defs,reg)
        Policy,Profile,Project,pin,new_project=get_flat_project(base.PROFILE,None,doc,None,typed_editor_sha)
        policy=Policy(doc,a.approved_spec_sha256);profile=Profile(policy,core,standard_entry.CORE_SHA)
        newpins=profile.engine.pins;oldpins=s['engine_pins']
        need(set(newpins)==set(oldpins)|{'typed_literal_editor'} and all(newpins[k]==v for k,v in oldpins.items()) and newpins['typed_literal_editor']==typed_editor_sha,'E_ENGINE','only exact new typed editing component may differ')
        origin={'schema':'bind-standard-typed-editor-branch-origin-v1','from_program':copy.deepcopy(p),'from_registry_sha256':sha(reg),'source_sha256':sha(source),'old_engine_pins_sha256':sha(oldpins),'new_engine_pins_sha256':sha(newpins),'approved_spec_sha256':policy.hash,'checked_ir_sha256':s['gate']['checked']['checked_ir_sha256'],'adapter_sha256':rawsha(Path(__file__).resolve()),'identity_scope':'exact_retained_ids_and_tombstones_in_distinct_store_namespace','history_scope':'old_history_remains_in_original_store_new_history_starts_revision_1','approval_scope':'explicit_new_approval_document_and_full_new_gate'}
        original=profile.initialize
        def initialize(candidate):
            need(canon(candidate)==canon(source),'E_PIN','branch source differed')
            g,r=original(candidate)
            # Normal independent actual core check + all approved cases runs above.
            need(g['status']=='tested' and g['program_sha']==sha(source) and g['spec_sha']==policy.hash and g['checked']['checked_ir_sha256']==origin['checked_ir_sha256'] and g['transport_source_sha256']==s['gate']['transport_source_sha256'] and len(g['cases'])==len(doc['cases']),'E_PIN','actual new gate or checked transport differs')
            need(canon(old.read(p))==canon(s) and sha(read_json(a.policy))==policy.hash,'E_STALE','source head or separately supplied rules changed while gates ran')
            base.up.verify_nodes(w,orig,defs,reg)
            return g,{**r,'identity_registry':copy.deepcopy(reg),'fork_origin':copy.deepcopy(origin)}
        profile.initialize=initialize
        try:new=new_project(db,policy,profile,source)
        finally:profile.initialize=original
        np=pin(new)
        need(np['store_id']!=p['store_id'] and np['revision']==1 and new['parent'] is None and np['source_sha256']==p['source_sha256'] and new['relation_report']['identity_registry']==reg and new['relation_report']['fork_origin']==origin,'E_PIN','new independent store or retained graph identities differ')
        fresh=Project(db,policy,profile,readonly=True,create=False)
        try:
            stored=fresh.db.execute('SELECT digest,data FROM approved WHERE single=1').fetchone();actual=fresh.head(np['store_id'])
            need(canon(actual)==canon(new) and stored==row,'E_PIN','new independent authority proof differs')
        finally:fresh.close()
        cfg={'schema':'bind-public-workspace-v1','kind':'flat','database':str(db.resolve()),'store_id':np['store_id'],'writable':True,'policy':str(a.policy.resolve()),'approved_spec_sha256':policy.hash,'core':str(core.resolve()),'core_sha256':standard_entry.CORE_SHA,'edit_profile':base.PROFILE,'typed_literal_editor_sha256':typed_editor_sha}
        publish_files([(ws,canon(cfg)+b'\n')])
        return {'ok':True,'status':'initialized_verified_typed_editor_branch','standard':standard_entry.standard_meta(base.PROFILE),'program':np,'workspace_config':str(ws),'gate':new['gate'],'fork_origin':origin,'identity_registry_counts':{'live':len(reg['live']),'retired':len(reg['retired'])},'original_store_read_only':True,'same_store_upgrade':False,'typed_literal_editor_sha256':typed_editor_sha},0
    finally:old.close()
