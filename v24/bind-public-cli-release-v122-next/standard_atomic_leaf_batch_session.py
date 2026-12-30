"""Private bounded memory navigation of exact current V130 atomic authoring.
Not a source authority, permission, draft/preview, run, Gate, or commit cache.
Created only by host-selected explicit existing editor session.
"""
from pathlib import Path
from types import MappingProxyType
import hashlib,json,os,re,runpy,sqlite3,stat,threading
PROFILE='standard-0.1-workbench-direct-large-locked'
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
EDITOR='aaf2b81fec50d918aa4ed1c6617642d1ff4ecb4ad1aa386bf7f79abf333bb781'
PLANNER='afc6eca381dfbec08112c355009926f83d9c78458b3382029f9f47bfb1ad33fe'
PIN_FIELDS=frozenset(('store_id','revision','snapshot_sha256','source_schema','source_sha256'))
HEX=re.compile('[a-f0-9]{64}\\Z')
NODE=re.compile('N[1-9][0-9]{0,18}\\Z')
MAX_DB=64*1024*1024
MAX_SNAPSHOT=32*1024*1024
MAX_RECORDS=65536
MAX_DIRECTORY=128
MAX_OWNER_NODES=2048
MAX_OWNER_LEAVES=512
MAX_INDEX_BYTES=8*1024*1024
class SessionError(ValueError):
    def __init__(self,code,message):self.code=code;super().__init__(message)
def need(ok,code,msg):
    if not ok:raise SessionError(code,msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def sid(st):return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,stat.S_IMODE(st.st_mode))
def file_guard(path,max_bytes=MAX_DB):
    # Hash exact opened regular inode, refuse symlinks and racing replacements.
    path=Path(path)
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
        try:
            st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and 0<=st.st_size<=max_bytes,'E_RESOURCE','bounded original regular session file')
            h=hashlib.sha256();count=0
            while True:
                q=os.read(fd,65536)
                if not q:break
                count+=len(q);need(count<=max_bytes,'E_RESOURCE','session file grew');h.update(q)
            after=os.fstat(fd)
            need(count==st.st_size and sid(st)==sid(after)==sid(path.lstat()),'E_STALE','original session file changed while hashing')
            return sid(st),h.hexdigest()
        finally:os.close(fd)
    except SessionError:raise
    except OSError as e:raise SessionError('E_STALE','missing or changed session file')from e

def database_guard(path):
    # No whole DB read per lookup. Original full Project verifies selected
    # snapshot; same-connection data_version and exact head tuple catch
    # committed changes. Stat includes ctime so direct writes/replacements
    # by ordinary filesystem actors invalidate; not a hostile FS proof.
    try:
        st=Path(path).lstat();need(stat.S_ISREG(st.st_mode) and 0<=st.st_size<=MAX_DB,'E_RESOURCE','bounded original database inode')
        return sid(st)
    except OSError as e:raise SessionError('E_STALE','missing or changed database')from e
def optional_guard(path,*,shared=False):
    # WAL bytes are publication state; monitor presence and full stat.
    # SQLite-reader SHM read marks are not immutable bytes. Watch path
    # presence/inode/mode only, never hash mutable read marks.
    if not os.path.lexists(path):return None
    if shared:
        st=Path(path).lstat();need(stat.S_ISREG(st.st_mode),'E_STALE','unexpected SQLite shared-memory file')
        return (st.st_dev,st.st_ino,stat.S_IMODE(st.st_mode))
    return database_guard(path)
def pincheck(p):
    need(type(p)is dict and set(p)==PIN_FIELDS and type(p['revision'])is int and p['revision']>0 and type(p['store_id'])is str and bool(p['store_id']) and p['source_schema']=='bind-standard-bundle-v0.1' and all(type(p[k])is str and HEX.fullmatch(p[k])for k in ('snapshot_sha256','source_sha256')),'E_PIN','exact ordinary ProgramPin required')
def strict_json(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,'E_INPUT','duplicate session JSON field');d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:need(False,'E_INPUT','nonfinite session JSON'))
def jsonfile(path,limit):
    state=file_guard(path,limit);raw=Path(path).read_bytes();need(hashlib.sha256(raw).hexdigest()==state[1] and file_guard(path,limit)==state,'E_STALE','session JSON changed during read')
    return strict_json(raw),state
def at(d,path):
    need(type(path)is list and 0<len(path)<=128 and path[0]=='body','E_PIN','original expression path')
    for x in path:
        need((type(d)is dict and type(x)is str and x in d)or(type(d)is list and type(x)is int and 0<=x<len(d)),'E_PIN','verified original graph path differs')
        d=d[x]
    return d
def literal(x):
    return type(x)is dict and set(x)=={'op','value'} and x['op']=='const' and type(x['value'])is int and -(1<<63)<=x['value']<(1<<63)
def derive(s,defs):
    """Only call after actual Project full current authority admission.
    Results frozen as immutable canonical bytes; no executable source retained.
    Project and UI old exact selectors define ordering/ownership and bounds.
    """
    r=s['relation_report'];source=s['source'];reg=r['identity_registry'];lock=r['library_lock_provenance'];app=lock['app'];prefix=app['id']+'@'+app['version']+'::'
    need(source['types']=={} and source['role_scope']==[] and len(defs)<=1024 and len(reg['live'])<=MAX_RECORDS,'E_SCOPE','exact bounded ordinary atomic metadata')
    owners=tuple(f for f in sorted(defs)if f.startswith(prefix));need(0<len(owners)<=MAX_DIRECTORY,'E_BUDGET','bounded app definition directory')
    owned=set(owners);by={f:[]for f in owners};errors={};counts={f:0 for f in owners};total=0
    for i,z in sorted(reg['live'].items(),key=lambda kv:int(kv[0][1:])):
        f=z['definition_id']
        if f not in owned:continue
        counts[f]+=1
        if counts[f]>MAX_OWNER_NODES:
            errors[f]='E_BUDGET';by[f].clear();continue
        if f in errors or z['kind']!='expr':continue
        need(type(i)is str and NODE.fullmatch(i),'E_PIN','verified semantic expression identity')
        x=at(defs[f],z['path'])
        if not literal(x):continue
        by[f].append({'node_id':i,'definition':f,'path':z['path'],'old_integer':str(x['value']),'type':'i64'})
        if len(by[f])>MAX_OWNER_LEAVES:errors[f]='E_BUDGET';by[f].clear()
    data={}
    for f in owners:
        if f not in errors:
            b=canon(by[f]);total+=len(b);need(total<=MAX_INDEX_BYTES,'E_BUDGET','bounded immutable leaf directory');data[f]=b
    return owners,MappingProxyType(data),MappingProxyType(errors)

class Session:
    """Host-local, exact current V130 authoring only. Never auto reopen."""
    def __init__(self,cli_path,cli_sha,workspace_path,pin_path,program):
        pincheck(program);self._lock=threading.RLock();self._bad=False;self._conn=None;self._engine=None
        self._pin=canon(program);self._owners=();self._leaves=MappingProxyType({});self._errors=MappingProxyType({})
        # Trust boundary: caller is host's already pinned CLI, never browser path.
        self._cli=Path(cli_path).absolute();self._cfg=Path(workspace_path).absolute();self._pinpath=Path(pin_path).absolute()
        try:
            actual_pin,ps=jsonfile(self._pinpath,4096);need(actual_pin==program,'E_STALE','host pin file differs')
            cfg,cs=jsonfile(self._cfg,16384);need(cfg.get('kind')=='flat' and cfg.get('edit_profile')==PROFILE and cfg.get('atomic_leaf_batch_sha256')==EDITOR and cfg.get('core_sha256')==CORE and cfg.get('store_id')==program['store_id'] and not cfg.get('frozen_head_sha256'),'E_SCOPE','exact current V130 ordinary atomic Project only')
            ls=file_guard(self._cli);need(ls[1]==cli_sha,'E_ENGINE','exact host CLI bytes required')
            # Load original CLI definitions (not main) from exact selected executable.
            loader=runpy.run_path(str(self._cli),run_name='bind_atomic_certified_readonly_session')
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
                import standard_atomic_leaf_batch_project as editor
                import atomic_leaf_batch as planner
                import standard_direct_large as direct
                from relations import Project
                need(type(w.impl)is Project and w.impl.readonly and type(w.impl.profile)is editor.Profile and type(w.impl.engine)is editor.Engine,'E_SCOPE','exact original atomic readonly Project')
                e=w.impl.engine;e.verify_pins()
                need(e.pins==s['engine_pins']==s['gate']['pins'] and e.pins.get('atomic_leaf_batch_editor')==EDITOR and e.pins.get('atomic_leaf_batch_planner')==PLANNER and file_guard(Path(editor.__file__).resolve())[1]==EDITOR and file_guard(Path(planner.__file__).resolve())[1]==PLANNER and s['approved_spec_sha']==e.policy.hash==self._config_policy_sha and s['gate']['spec_sha']==self._config_policy_sha and s['gate']['status']=='tested' and sha(s)==program['snapshot_sha256'] and sha(s['source'])==program['source_sha256'],'E_PIN','complete exact accepted Project evidence')
                need(len(canon(s))<=MAX_SNAPSHOT,'E_RESOURCE','bounded original accepted snapshot')
                self._engine=e;self._engine_pins=canon(e.pins);self._engine_components=tuple(sorted((k,str(Path(v).resolve()))for k,v in e.components.items()))
                self._gate_sha=sha(s['gate']);self._lock_sha=sha(s['relation_report']['library_lock_provenance'])
                self._owners,self._leaves,self._errors=derive(s,direct.defs_raw(s['source']))
                self._certificate=canon({'program':program,'engine_pins_sha256':sha(e.pins),'approved_policy_sha256':e.policy.hash,'library_lock_provenance_sha256':self._lock_sha,'stored_gate_sha256':self._gate_sha,'identity_registry_sha256':sha(s['relation_report']['identity_registry']),'reader_sha256':self._files[Path(__file__).resolve()][1],'cli_sha256':cli_sha,'scope':'immutable derived atomic navigation only; original accepted source verified'})
            finally:w.close()
            self._check(program)
        except Exception:
            self.close();raise
    def _version(self):
        return self._conn.execute('PRAGMA data_version').fetchone()[0]
    def _check_sql(self):
        c=self._conn;need(self._version()==self._dv,'E_STALE','database current data version changed')
        c.execute('BEGIN')
        try:
            h=c.execute('SELECT id,rev,digest FROM head WHERE single=1').fetchone()
            row=c.execute('SELECT digest,data FROM approved WHERE single=1').fetchone()
            need(h==self._head and row is not None and row[0]==self._config_policy_sha and len(row[1])<=MAX_SNAPSHOT and sha(strict_json(row[1]))==self._config_policy_sha,'E_STALE','original current head or independent policy changed')
            c.execute('COMMIT')
        except Exception:
            c.execute('ROLLBACK');raise
        need(self._version()==self._dv,'E_STALE','database changed during current head check')
    def _check(self,p):
        try:
            need(not self._bad and self._conn is not None and canon(p)==self._pin,'E_STALE','exact fixed current session Pin only')
            self._check_sql()
            need(all(q.resolve()==self._resolved[k] and sid(q.lstat())==self._locator_ids[k]for k,q in self._locators.items())and all(file_guard(q)==v for q,v in self._files.items())and database_guard(self._db)==self._db_guard and optional_guard(self._wal)==self._wal_guard and optional_guard(self._shm,shared=True)==self._shm_guard,'E_STALE','original program files or host locators changed')
            e=self._engine;need(e is not None and canon(e.pins)==self._engine_pins and tuple(sorted((k,str(Path(v).resolve()))for k,v in e.components.items()))==self._engine_components,'E_STALE','original engine identity changed')
            e.verify_pins() # Complete actual original core and component byte verification.
            self._check_sql()
        except Exception as x:
            self._bad=True
            if getattr(x,'code',None)=='E_STALE':raise
            raise SessionError('E_STALE','original current session authority changed; reopen explicitly')from x
    def _read(self,p,fn):
        with self._lock:
            self._check(p)
            try:out=fn()
            finally:self._check(p)
            return out
    def directory(self,p):
        return self._read(p,lambda:list(self._owners))
    def leaves(self,p,definition_id):
        def get():
            need(type(definition_id)is str and definition_id in self._owners,'E_SCOPE','exact app-owned definition')
            need(definition_id not in self._errors,'E_BUDGET','bounded original selected owner leaf list')
            return json.loads(self._leaves[definition_id])
        return self._read(p,get)
    def certificate(self,p):
        return self._read(p,lambda:json.loads(self._certificate))
    def close(self):
        with self._lock:
            self._bad=True
            if self._conn is not None:self._conn.close();self._conn=None
            self._engine=None;self._owners=();self._leaves=MappingProxyType({});self._errors=MappingProxyType({})
