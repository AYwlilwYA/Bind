"""Read-only exact plain locked ordinary signature directory.
Reuse V133 guard methods; no new graph authority, preview, run, Gate, CAS.
"""
from pathlib import Path
from types import MappingProxyType
import sqlite3,threading,runpy,json
import standard_atomic_leaf_batch_session as base
from standard_atomic_leaf_batch_session import (SessionError,need,canon,sha,sid,file_guard,database_guard,optional_guard,pincheck,jsonfile,CORE,MAX_SNAPSHOT,MAX_INDEX_BYTES)
PROFILE='standard-0.1-workbench-direct-large-locked'
LOCKED_SHA='bfb2f9a0907f3fa77e043e1e068c33dfefd40c3952e6e456a039df54d394c14d'
GUARD_SHA='0b38c2b88e7dbc682f288c2a77922342729fce2c3e07a014444e886f5332edfd'
REFERENCE_SHA='f86fe8691325000c885139387a64c059b9235783a6b6b10bb3c9974e0c2104b6'
NODE_DIRECTORY_SHA='eb8ac89ac7ed4ec7002789f57e987c56429d3d3a0a8b565f58ef35246b4199e9'
VIEW_SHA='1b1d1ca44b88d4f8969e0a66850ac02cf2a58f4176fdd07e3106255651e70bec'
CONFIG_FIELDS={'approved_spec_sha256','core','core_sha256','database','edit_profile','kind','policy','schema','store_id','writable'}
SCALARS=('i64','bool','text')
CAP=65536
def derive(s,direct,program):
    src=s['source'];r=s['relation_report'];need(not src['types'] and not src['role_scope'],'E_SCOPE','role-free exact plain locked graph signatures')
    wire,pr,_=direct.wire_from_direct(src);orig,_=direct.up.views(wire);defs=direct.defs_raw(src)
    need(0<len(defs)<=1024 and set(defs)==set(orig) and len(r['identity_registry']['live'])<=65536,'E_BUDGET','bounded actual graph')
    lock=r['library_lock_provenance'];locked={(p['id'],p['version'])for p in lock['locked_dependencies']}
    public={p['id']+'@'+p['version']+'::'+e for p in src['packages']if (p['id'],p['version'])in locked for e in p.get('exports',[])}
    nr=sha(r['identity_registry']);psha=sha(pr);rows=[];exports=[];cards={};size=0
    for f in sorted(defs):
        v=defs[f];o=orig[f];l=(o['package'],o['version'])in locked
        row={'kind':'definition','id':f,'package':o['package'],'version':o['version'],'module':o['module'],'role_scoped':False,'locked_dependency':l};rows.append(canon(row))
        if f in public and l and not v.get('type_params')and v.get('returns')in SCALARS and len(v['ports'])<=32 and all(z['type']in SCALARS for z in v['ports'].values()):
            exports.append(canon({**row,'exported':True,'returns':v['returns'],'parameter_count':len(v['ports'])}))
        card={'definition_id':f,'definition_sha256':sha(v),'ports':[{'port_identity':i,**v['ports'][i]}for i in v['port_display_order']],'returns':v.get('returns'),'exits':v.get('exits'),'type_params':v.get('type_params',[]),'role_scoped':False,'locked_dependency':l,'node_registry_sha256':nr,'port_registry_sha256':psha}
        cards[f]=canon(card);size+=len(cards[f])+len(rows[-1])
    size+=sum(map(len,exports));need(size<=MAX_INDEX_BYTES,'E_BUDGET','bounded immutable signature index')
    entry=src['entry']['package']+'@'+src['entry']['version']+'::'+src['entry']['def']
    # Exact original startup metadata derived only from this already fully
    # admitted immutable snapshot, using the same original checked transport.
    # No fresh business execution, approval or candidate information.
    transport=direct.up.lower(wire);trsha=sha(transport);g=s['gate']
    need(g['status']=='tested' and g['program_sha']==program['source_sha256'] and g['transport_source_sha256']==trsha,'E_PIN','exact original stored acceptance and transport')
    q={'ok':True,'program':program,'standard':'bind-0.1-candidate','definition_count':len(defs),'package_count':len(src['packages']),'node_count':len(r['identity_registry']['live']),'port_count':len(pr['live']),'role_count':0,'role_scope':[],'call_binding_encoding':direct.ENC,'identity_registry_sha256':nr,'port_registry_sha256':psha,'transport_source_sha256':trsha,'invoke_encoding':direct.INV,'compat_source_sha256':sha(wire),'library_lock_provenance':lock}
    ev={'ok':True,'program':program,'relation':'standard-workbench-evidence','scope':'actual canonical source metadata; full accepted source validation, no sparse read claim','approved_policy_sha256':g['spec_sha'],'checked_ir_sha256':g['checked']['checked_ir_sha256'],'transport_source_sha256':trsha,'cases':[{'id':c['id'],'entry':c['entry'],'steps':c['actual'].get('steps'),'same_value':c['actual_sha256']==c['expected_sha256']}for c in g['cases']],'evidence_kind':'stored_actual_independent_case_executions_not_branch_trace_or_all_input_proof'}
    qb,eb=canon(q),canon(ev)
    need(len(qb)+1<=CAP and len(eb)+1<=CAP and size+len(qb)+len(eb)<=MAX_INDEX_BYTES,'E_BUDGET','bounded exact original initial metadata')
    return tuple(rows),tuple(exports),MappingProxyType(cards),entry,qb,eb,transport
def canonical_node_detail(direct,snap,node_id):
    """The original direct node branch after completed original admission.

    Preserve pre-UI canonical envelope, original stable resolver and budget.
    Only the unused second compatibility projection is omitted; verify_snapshot
    has already checked actual canonical authority/derived transport and lock.
    """
    try:
        out={'ok':True,'program':direct.pin(snap),'standard':'bind-0.1-candidate'}
        loc=direct.tn.resolve(snap['relation_report']['identity_registry'],node_id)
        x=direct.canon_node(snap,node_id)
        out.update(node={'node_id':node_id,**loc,'node_sha':direct.sha(x),'value':x})
        direct.need(len(direct.canon(out))+1<=CAP,'E_BUDGET','bounded canonical projection')
        return out
    except Exception as e:
        # Preserve exact original public CLI error detail for actual selector
        # failures only. Admission/watcher errors use existing stale latch.
        code=getattr(e,'code',None)
        if code not in ('E_EDIT','E_REFERENCE','E_ID_RETIRED','E_BUDGET'):raise
        x=SessionError(code,str(e));x.original_cli_detail={'ok':False,'code':code,'error':str(e),**({'evidence':e.evidence}if hasattr(e,'evidence')else {})}
        raise x from e
class Session:
    # Share the exact independently tested guard routines, rather than weaken or
    # create a new persistent cache. Only admission and pure projection differ.
    _version=base.Session._version;_check_sql=base.Session._check_sql;_check=base.Session._check;_read=base.Session._read
    certificate=base.Session.certificate
    def close(self):
        base.Session.close(self);self._rows=();self._exports=();self._signature_cards=MappingProxyType({});self._project=b'';self._evidence=b'';self._reference_directory=None;self._node_directory=None
    def __init__(self,cli_path,cli_sha,workspace_path,pin_path,program):
        pincheck(program);self._lock=threading.RLock();self._bad=False;self._conn=None;self._engine=None
        self._reference_directory=None;self._node_directory=None;self._pin=canon(program);self._owners=();self._leaves=MappingProxyType({});self._errors=MappingProxyType({})
        # Trust boundary: caller is host's already pinned CLI, never browser path.
        self._cli=Path(cli_path).absolute();self._cfg=Path(workspace_path).absolute();self._pinpath=Path(pin_path).absolute()
        try:
            actual_pin,ps=jsonfile(self._pinpath,4096);need(actual_pin==program,'E_STALE','host pin file differs')
            cfg,cs=jsonfile(self._cfg,16384);need(cfg.get('kind')=='flat' and cfg.get('edit_profile')==PROFILE and set(cfg)==CONFIG_FIELDS and cfg.get('writable') is False and cfg.get('core_sha256')==CORE and cfg.get('store_id')==program['store_id'] and not cfg.get('frozen_head_sha256'),'E_SCOPE','exact plain locked ordinary Project only')
            ls=file_guard(self._cli);need(ls[1]==cli_sha,'E_ENGINE','exact host CLI bytes required')
            # Load original CLI definitions (not main) from exact selected executable.
            loader=runpy.run_path(str(self._cli),run_name='bind_locked_signature_readonly_session')
            exact=loader['exact_config'](self._cfg)
            self._db=Path(exact['database']);self._policy=Path(exact['policy']);self._core=Path(exact['core'])
            # Bind resolves trusted config relative paths. Preserve both locator
            # and resolved target identity so changes invalidate rather than follow.
            self._locators={k:(self._cfg.parent/Path(cfg[k])).absolute()for k in ('database','policy','core')}
            self._resolved={k:Path(exact[k]).resolve()for k in self._locators}
            self._locator_ids={k:sid(p.lstat())for k,p in self._locators.items()}
            need(all(p.resolve()==self._resolved[k]for k,p in self._locators.items()),'E_PIN','exact trusted host locator')
            self._db=self._resolved['database'];self._policy=self._resolved['policy'];self._core=self._resolved['core']
            self._wal=Path(str(self._db)+'-wal');self._shm=Path(str(self._db)+'-shm');self._config_policy_sha=cfg['approved_spec_sha256']
            policy,policy_state=jsonfile(self._policy,MAX_SNAPSHOT);need(sha(policy)==self._config_policy_sha,'E_POLICY','exact original independent policy')
            self._files={self._cli:ls,self._cfg:cs,self._pinpath:ps,self._policy:policy_state,self._core:file_guard(self._core),Path(__file__).resolve():file_guard(Path(__file__).resolve())}
            self._files[Path(base.__file__).resolve()]=file_guard(Path(base.__file__).resolve());need(self._files[Path(base.__file__).resolve()][1]==GUARD_SHA,'E_ENGINE','exact original reusable guard module')
            view=self._cli.parent/'standard_view_query.py';self._files[view]=file_guard(view);need(self._files[view][1]==VIEW_SHA,'E_ENGINE','exact original workbench projection source')
            need(self._files[self._core][1]==CORE,'E_ENGINE','exact original core bytes')
            # Watcher exists *before* original Project admission; no inherited
            # SQLite transaction kept open between requests. Cross-thread usage
            # serialized by self._lock; original Workspace DB closes after read.
            self._conn=sqlite3.connect(self._db.as_uri()+'?mode=ro',uri=True,isolation_level=None,timeout=2,check_same_thread=False)
            self._conn.execute('PRAGMA query_only=ON')
            self._dv=self._version()
            self._head=(program['store_id'],program['revision'],program['snapshot_sha256'])
            # First watcher query may establish SQLite reader sidecars.
            # Capture guards only after it, then verify again before full read.
            self._check_sql()
            self._db_guard=database_guard(self._db);self._wal_guard=optional_guard(self._wal);self._shm_guard=optional_guard(self._shm,shared=True)
            self._check_sql()
            # Existing local-query constructor path: exactly current read-only
            # unfrozen flat scope, immediately followed by original full read.
            w=loader['Workspace'](exact,write=False,local_query_current=True)
            try:
                s=w.read(program,False)
                import standard_locked_project as editor
                import standard_direct_large as direct
                from relations import Project
                need(type(w.impl)is Project and w.impl.readonly and type(w.impl.profile)is editor.LockedDirectProfile and type(w.impl.engine)is editor.Engine,'E_SCOPE','exact original plain locked readonly Project')
                e=w.impl.engine;e.verify_pins()
                need(e.pins==s['engine_pins']==s['gate']['pins'] and e.pins.get('locked_direct_project')==LOCKED_SHA and file_guard(Path(editor.__file__).resolve())[1]==LOCKED_SHA and s['approved_spec_sha']==e.policy.hash==self._config_policy_sha and s['gate']['spec_sha']==self._config_policy_sha and s['gate']['status']=='tested' and sha(s)==program['snapshot_sha256'] and sha(s['source'])==program['source_sha256'],'E_PIN','complete exact accepted Project evidence')
                need(len(canon(s))<=MAX_SNAPSHOT,'E_RESOURCE','bounded original accepted snapshot')
                self._engine=e;self._engine_pins=canon(e.pins);self._engine_components=tuple(sorted((k,str(Path(v).resolve()))for k,v in e.components.items()))
                self._gate_sha=sha(s['gate']);self._lock_sha=sha(s['relation_report']['library_lock_provenance'])
                self._rows,self._exports,self._signature_cards,self._entry,self._project,self._evidence,transport=derive(s,direct,program)
                # Preserve original UI's actual fresh static core check (not
                # mere stored receipt reuse). Same checked source/revision,
                # same original engine.call admission, no business cases.
                ck=e.call(transport,program['revision'],'check')
                need(ck['ok'] and ck['revision']==program['revision'] and ck['entry']==self._entry and ck['source_sha256']==s['gate']['transport_source_sha256'] and ck['checked_ir_sha256']==s['gate']['checked']['checked_ir_sha256'] and ck['independent_transport_verified'] is True and ck['effect_mask']==0 and ck['requires_atomic'] is False and ck['may_pause'] is False,'E_PIN','fresh original checked transport/Gate identity differs')
                self._fresh_check_sha=sha(ck)
                self._certificate=canon({'program':program,'engine_pins_sha256':sha(e.pins),'approved_policy_sha256':e.policy.hash,'library_lock_provenance_sha256':self._lock_sha,'stored_gate_sha256':self._gate_sha,'fresh_original_checked_receipt_sha256':self._fresh_check_sha,'fresh_original_core_check':True,'identity_registry_sha256':sha(s['relation_report']['identity_registry']),'reader_sha256':self._files[Path(__file__).resolve()][1],'cli_sha256':cli_sha,'scope':'immutable derived ordinary locked signature navigation only; original accepted source verified'})
            finally:w.close()
            self._check(program)
        except Exception:
            self.close();raise
    def initial_info(self,p):
        # Guard all three exact original response objects as one read. The
        # original navigation method retains its own independent cap/guard.
        return self._read(p,lambda:{'project':json.loads(self._project),'gate_evidence':json.loads(self._evidence),'navigation':self.navigation(p,0,48)})
    def reference_page(self,p,req):
        # Explicit local read request only. Keep initial V135 handshake exact;
        # on first reference query lazily re-admit the same original current
        # snapshot, under the already-open watcher/Pin. No new core execution.
        def get():
            if self._reference_directory is None:
                path=Path(__file__).resolve().parent/'standard_locked_reference_directory.py'
                state=file_guard(path);need(state[1]==REFERENCE_SHA,'E_ENGINE','exact original reference directory tool')
                import standard_locked_reference_directory as ref
                need(Path(ref.__file__).resolve()==path and file_guard(path)==state,'E_ENGINE','exact reference directory tool path/bytes')
                adapter,states=ref.components(self._cli)
                self._files[path]=state;self._files.update(states)
                ref.validate_request(adapter,p,self._signature_cards,req)
                loader=runpy.run_path(str(self._cli),run_name='bind_locked_reference_readonly_session')
                w=loader['Workspace'](loader['exact_config'](self._cfg),write=False,local_query_current=True)
                try:
                    snap=w.read(p,False)
                    import standard_locked_project as locked
                    from relations import Project
                    need(type(w.impl)is Project and w.impl.readonly and type(w.impl.profile)is locked.LockedDirectProfile and type(w.impl.engine)is locked.Engine and canon(w.impl.engine.pins)==self._engine_pins and sha(snap)==p['snapshot_sha256'] and sha(snap['gate'])==self._gate_sha and snap['approved_spec_sha']==self._config_policy_sha and sha(snap['relation_report']['library_lock_provenance'])==self._lock_sha,'E_PIN','same original certified locked Project')
                    w.impl.engine.verify_pins()
                    self._reference_directory=ref.Directory(adapter,snap,p,self._signature_cards,json.loads(self._certificate))
                finally:w.close()
            return self._reference_directory.page(p,req)
        return self._read(p,get)
    def node_page(self,p,definition_id,cursor):
        # Same original fixed-Pin watcher, lazy exact read admission as
        # reference pages. Only immutable node-list metadata is retained.
        def get():
            need(type(definition_id)is str and definition_id in self._signature_cards,'E_REFERENCE','exact original definition')
            need(type(cursor)is int and cursor>=0,'E_QUERY','exact node cursor')
            if self._node_directory is None:
                path=Path(__file__).resolve().parent/'standard_locked_node_directory.py'
                state=file_guard(path);need(state[1]==NODE_DIRECTORY_SHA,'E_ENGINE','exact original node-directory tool')
                import standard_locked_node_directory as nd
                need(Path(nd.__file__).resolve()==path and file_guard(path)==state,'E_ENGINE','exact node-directory tool path/bytes')
                self._files[path]=state
                loader=runpy.run_path(str(self._cli),run_name='bind_locked_node_readonly_session')
                w=loader['Workspace'](loader['exact_config'](self._cfg),write=False,local_query_current=True)
                try:
                    snap=w.read(p,False)
                    import standard_locked_project as locked
                    import standard_direct_large as direct
                    from relations import Project
                    need(type(w.impl)is Project and w.impl.readonly and type(w.impl.profile)is locked.LockedDirectProfile and type(w.impl.engine)is locked.Engine and canon(w.impl.engine.pins)==self._engine_pins and sha(snap)==p['snapshot_sha256'] and sha(snap['gate'])==self._gate_sha and snap['approved_spec_sha']==self._config_policy_sha and sha(snap['relation_report']['library_lock_provenance'])==self._lock_sha,'E_PIN','same original certified locked Project')
                    w.impl.engine.verify_pins()
                    self._node_directory=nd.Directory(direct,snap,p,self._signature_cards,json.loads(self._certificate))
                finally:w.close()
            return self._node_directory.page(p,definition_id,cursor)
        return self._read(p,get)
    def node_detail(self,p,node_id):
        # Current fixed readonly session only: fresh original full accepted
        # Project read on every detail. No value, body, or approval cache;
        # node-directory metadata never supplies the value.
        def get():
            loader=runpy.run_path(str(self._cli),run_name='bind_locked_detail_readonly_session')
            w=loader['Workspace'](loader['exact_config'](self._cfg),write=False,local_query_current=True)
            try:
                snap=w.read(p,False)
                import standard_locked_project as locked
                import standard_direct_large as direct
                from relations import Project
                e=w.impl.engine;cert=json.loads(self._certificate)
                need(type(w.impl)is Project and w.impl.readonly and type(w.impl.profile)is locked.LockedDirectProfile and type(e)is locked.Engine and canon(e.pins)==self._engine_pins and e.pins==snap['engine_pins']==snap['gate']['pins'] and direct.pin(snap)==p and sha(snap['gate'])==self._gate_sha and snap['approved_spec_sha']==self._config_policy_sha==e.policy.hash and sha(snap['relation_report']['library_lock_provenance'])==self._lock_sha and sha(snap['relation_report']['identity_registry'])==cert['identity_registry_sha256'],'E_PIN','same original certified locked Project')
                e.verify_pins()
                return canonical_node_detail(direct,snap,node_id)
            finally:w.close()
        return self._read(p,get)
    def _out(self,p,rel):return {'ok':True,'program':p,'relation':rel,'scope':'actual canonical source metadata; full accepted source validation, no sparse read claim'}
    def navigation(self,p,offset=0,limit=48,*,locked_exports=False,search='',max_bytes=CAP):
        def get():
            need(type(offset)is int and type(limit)is int and 1<=limit<=128 and type(max_bytes)is int and 1024<=max_bytes<=CAP and type(locked_exports)is bool and type(search)is str and len(search)<=96 and (locked_exports or not search),'E_QUERY','exact bounded original navigation page')
            source=self._exports if locked_exports else self._rows;rows=[json.loads(v)for v in source];rows=[r for r in rows if search.casefold()in r['id'].casefold()]
            need(0<=offset<=len(rows),'E_QUERY','bounded navigation offset')
            x={**self._out(p,'standard-workbench-navigation'),'total':len(rows),'offset':offset,'rows':[],'next_offset':offset if offset<len(rows)else None,'entry':self._entry}
            for i,row in enumerate(rows[offset:offset+limit],offset):
                x['rows'].append(row);x['next_offset']=i+1 if i+1<len(rows)else None
                if len(canon(x))+1>max_bytes:x['rows'].pop();x['next_offset']=i;break
            need(bool(x['rows'])or offset==len(rows),'E_BUDGET','single definition metadata exceeds budget')
            need(len(canon(x))+1<=max_bytes,'E_BUDGET','exact view byte cap')
            return x
        return self._read(p,get)
    def definition(self,p,f,*,max_bytes=CAP):
        def get():
            need(type(f)is str and f in self._signature_cards,'E_REFERENCE','one exact original DefID')
            need(type(max_bytes)is int and 1024<=max_bytes<=CAP,'E_QUERY','exact view byte cap')
            x={**self._out(p,'standard-workbench-definition'),**json.loads(self._signature_cards[f])}
            need(len(canon(x))+1<=max_bytes,'E_BUDGET','exact workbench metadata exceeds budget');return x
        return self._read(p,get)
