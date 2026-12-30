"""Explicit verified fork of a semantic-edit-v1 Project to a new Node store.

The old source had no stable statement IDs. Nothing maps old positions to
historically persistent IDs. New IDs arise in revision 1 of a new StoreID.
"""
from __future__ import annotations
import copy,os,json,shlex,hashlib
from pathlib import Path

def register(subs):
    p=subs.add_parser('node-fork',help='显式从旧语义工作区生成全新稳定节点工作区（旧库只读，不自动迁移）')
    p.add_argument('--from-workspace',required=True,type=Path)
    p.add_argument('--from-pin',required=True,type=Path)
    p.add_argument('--historical',action='store_true',help='明确读取旧的不可变历史版本')
    out=p.add_mutually_exclusive_group(required=True)
    out.add_argument('--describe',action='store_true',help='实际验证兼容性并报告计划，不创建工作区')
    out.add_argument('--directory',type=Path,help='明确创建独立且不存在的新目录')

def invoke(a,*,Workspace,exact_config,read_json,get_flat_project,canon,sha,need,publish_files):
    cfg=exact_config(a.from_workspace)
    need(cfg['kind']=='flat' and cfg.get('edit_profile')=='semantic-edit-v1' and not cfg.get('source_profile'),'E_SCOPE','只支持显式旧 semantic-edit-v1 普通工作区')
    dest=a.directory.absolute()if a.directory else None
    if dest:need(dest.parent.is_dir()and not os.path.lexists(dest),'E_OUTPUT','必须是不存在的新目录，不能覆盖原工作区')
    old=Workspace(cfg,write=False)
    try:
        p=read_json(a.from_pin)
        snap=old.read(p,a.historical)
        source=snap['source']
        reg=snap['relation_report']['identity_registry']
        # The new profile's NodeIDs and retired statement IDs do not yet
        # transport old retired DefID/PortID restrictions. Never discard them.
        need(not reg['retired_definitions'] and not reg['retired_ports'],'E_PENDING','旧工作区存在退役定义或端口；新工作区必须支持原退休约束后才能迁移')
        row=old.impl.db.execute('SELECT digest,data FROM approved WHERE single=1').fetchone()
        doc=old.impl.policy.doc
        need(row and row[0]==cfg['approved_spec_sha256']==sha(doc) and bytes(row[1])==canon(doc),'E_POLICY','旧独立批准内容与确切 pin 不一致')
        Policy,Profile,Project,pin,new_project=get_flat_project('node-edit-v1',None,doc)
        policy=Policy(doc,row[0]);profile=Profile(policy,cfg['core'],cfg['core_sha256'])
        # Actual original checker and business gate, not existence of a
        # syntactic mapping. A describe never creates a DB or alters old DB.
        gate,report=profile.initialize(source)
        nr=report['identity_registry']
        origin={'schema':'bind-node-fork-origin-v1','from_program':copy.deepcopy(p),'from_editor_profile':'semantic-edit-v1','from_approved_spec_sha256':row[0],'from_identity_registry_sha256':sha(reg),'from_core_sha256':cfg['core_sha256'],'fork_adapter_sha256':hashlib.sha256(Path(__file__).resolve().read_bytes()).hexdigest(),'new_identity_registry_sha256':sha(nr),'history_scope':'new_node_ids_start_at_new_store_revision_1_no_legacy_body_node_identity_claim'}
        plan={'ok':True,'status':'verified_new_store_plan','from_program':p,'source_sha256':sha(source),'approved_spec_sha256':policy.hash,'node_identity_count':len(nr['live']),'fork_origin':origin,'actual_gate':{'status':gate['status'],'case_count':len(gate['cases']),'observed_guards':gate['observed_guards']},'old_workspace_read_only':True,'files_created':False,'old_body_node_identity_migrated':False}
        if a.describe:return plan,0
        # Same original new_project -> Project.init -> _insert_initial. The
        # only additional metadata is exact verified origin. Re-run actual
        # Profile.initialize inside that path and prove registry/gate pin.
        dest.mkdir()
        original=profile.initialize
        def initialize(candidate):
            need(sha(candidate)==sha(source),'E_PIN','fork source changed')
            g,r=original(candidate)
            need(sha(r['identity_registry'])==sha(nr)and g['program_sha']==sha(source)and g['spec_sha']==policy.hash,'E_PIN','fork initial proof changed')
            return g,{**r,'fork_origin':origin}
        profile.initialize=initialize
        try:new=new_project(dest/'project.sqlite',policy,profile,source)
        finally:profile.initialize=original
        profile.verify_snapshot(new);np=pin(new)
        need(np['store_id']!=p['store_id'] and np['revision']==1 and np['source_sha256']==p['source_sha256'] and new['approved_spec_sha']==row[0] and new['relation_report']['fork_origin']==origin,'E_PIN','新工作区身份或来源不符')
        # Validate the actual stored approved bytes and initial snapshot in
        # read-only mode before emitting host config / receipts.
        fresh=Project(dest/'project.sqlite',policy,profile,readonly=True,create=False)
        try:
            actual=fresh.head(np['store_id']);stored=fresh.db.execute('SELECT digest,data FROM approved WHERE single=1').fetchone()
            need(canon(actual)==canon(new) and stored==row,'E_PIN','新权威行与旧批准或新快照不同')
        finally:fresh.close()
        policyfile=dest/'approved-policy.json';config=dest/'workspace.json';pinfile=dest/'program-pin.json'
        c={'schema':'bind-public-workspace-v1','kind':'flat','database':str((dest/'project.sqlite').resolve()),'store_id':np['store_id'],'writable':True,'policy':str(policyfile.resolve()),'approved_spec_sha256':policy.hash,'core':str(profile.engine.core),'core_sha256':profile.engine.core_sha,'edit_profile':'node-edit-v1'}
        query=shlex.quote(json.dumps({'relation':'node-list','definition_id':source['entry'],'max_bytes':4096},ensure_ascii=False,separators=(',',':')))
        text='''# 新稳定节点工作区
这是独立的新 StoreID，revision 1。旧语义工作区没有持久语句 NodeID，因此这里不是旧节点身份迁移；原库保持只读，新的相同源码和批准规则经过原检查与实际独立用例门禁。fork-origin.json 为来源收据，具体原快照 pin 还保存在新初始权威快照中。program-pin.json 是初始版本收据，不是另一份源。
在本目录执行：
    bind check --workspace workspace.json
    bind query --workspace workspace.json --pin program-pin.json --request '''+query+'''
提交后保存新 program 收据。旧 NodeID 不曾存在，不能用历史路径冒充。
'''
        # Separate locator/receipt files are not source or a second DB.
        publish_files([(policyfile,bytes(row[1])),(config,canon(c)+b'\n'),(pinfile,canon(np)+b'\n'),(dest/'fork-origin.json',canon(origin)+b'\n'),(dest/'README.md',text.encode())])
        return {**plan,'status':'initialized_verified_node_fork','files_created':True,'program':np,'workspace_config':str(config),'program_pin_file':str(pinfile),'directory':str(dest)},0
    finally:old.close()
