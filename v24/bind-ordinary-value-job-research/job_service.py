#!/usr/bin/env python3
"""Source-only, exact scoped V145 generic research adapter: independently reviewed validator and explicit local IO.
This is not an installed Bind command or a new permission/authority system.
Review requires a human to inspect both actual independent source and full approved policy, not only a digest.
If receipt transport fails after publication, inspect the exclusive destination; never retry/overwrite blindly.
Run with the reviewed system interpreter: python3 -I -S -B <this file> ...
"""
from __future__ import annotations
import argparse,hashlib,json,os,runpy,stat,subprocess,sys,tempfile,re,importlib
from pathlib import Path
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise SystemExit('E_ENGINE: isolated no-site no-bytecode interpreter required')
# Exact reviewed local helper; only trusted local OS/interpreter environment supported.
here=Path(__file__).resolve().parent
helper=here/'file_guard.py';definition_helper=here/'job_definition.py'
for p,h in ((helper,'1bb3c337d829bff51c06c047a4669dae97c99f377f8d8a0975952715b4e69bd5'),(definition_helper,'131b82e14eb40cf7eca4809abd66c2d58ba9e647a4860cb22461e977f76d4354')):
    z=p.lstat()
    if not (p.resolve()==p and stat.S_ISREG(z.st_mode) and z.st_nlink==1 and hashlib.sha256(p.read_bytes()).hexdigest()==h):raise SystemExit('E_ENGINE: reviewed helper differs')
if any(k in ('TMPDIR','TEMP','TMP') or k.startswith(('LD_','DYLD_')) or (k.startswith('PYTHON') and k!='PYTHONDONTWRITEBYTECODE') for k in os.environ):raise SystemExit('E_ENGINE: nonstandard child runtime environment')
if (here/'__pycache__').exists() or 'file_guard' in sys.modules or 'job_definition' in sys.modules:raise SystemExit('E_ENGINE: clean explicit research modules required')
sys.path.insert(0,str(here))
try:
    import file_guard as fg
    import job_definition as jd
    from file_guard import Watch,Refusal,digest,need,di,fi,parts,absent,publish_new
    if Path(fg.__file__).absolute()!=helper or Path(jd.__file__).absolute()!=definition_helper:raise SystemExit('E_ENGINE: exact helper import required')
finally:sys.path.remove(str(here))
os.environ['PYTHONDONTWRITEBYTECODE']='1'

CLI='bind-public-cli-release-v145-next'
CORE='bind-v37-flow-fix/bind-core-flow-fix'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
SCOPE='65646db6c29e403c314dc239242a6919ef09329f58065716ba49aa7d1a772017'
EXTRAS={
 'LICENSE':'15725ab27c839e1879e8f5d3dfe37d3b4b68998d204c4ba6460b57f128957a1a',
 'SCOPED-MANIFEST.json':SCOPE,
 'SCOPED-RECEIPT.json':'cc72dbbcf28db70afeceea93814b4f282554b07a3fdf99d6b69449e0912aab44',
 'START-HERE.zh-CN.md':'499f2a5a52b7f1df141186998937d7fb5622b3eb309fe2ad87a0ee99b577a664',
 'verify-scoped-kit.py':'57b4358df511fb2cb830794638dd41e1a113ccf5302d641265ed164c33e5ff97',
 CLI+'/PACK-MANIFEST.json':'ed8954088a603062144dbb6125729db4045884305af896f97513a775c841f57e'}
WRAPPER_BYTES=dict(zip(EXTRAS,(5180,1733964,4933,341,2118,24076231)))
PROFILE='standard-0.1-workbench-direct-large-locked'
CONFIG={'schema','kind','database','store_id','writable','policy','approved_spec_sha256','core','core_sha256','edit_profile'}
LIMITS={'steps':15000000,'timeout_seconds':120}
MAX_JSON=64*1024*1024

def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return digest(canon(x))
def parse(b):
    def pairs(rows):
        out={}
        for k,v in rows:need(k not in out,'E_INPUT','duplicate JSON key');out[k]=v
        return out
    def wrong(x):raise Refusal('E_INPUT','nonfinite number')
    return json.loads(b,object_pairs_hook=pairs,parse_constant=wrong)
def under(p,base):return Path(p).is_relative_to(Path(base))
def rawfile(p):return digest(p.read_bytes())

def strict_kit(kit,old=None):
    """Read all actual selected originals and exact six wrappers, no extra files/directories."""
    parts(str(kit));need(kit.resolve()==kit,'E_INSTALL','physical exact kit location')
    captures=Watch()
    try:
        for name,digest_expected in EXTRAS.items():
            z=captures.file(str(kit/name),WRAPPER_BYTES[name])
            need(z.identity[3]==WRAPPER_BYTES[name] and stat.S_IMODE(z.identity[2])==0o644 and digest(z.data)==digest_expected,'E_INSTALL','strict original wrapper identity differs')
        scope_obj=parse(captures.files[str(kit/'SCOPED-MANIFEST.json')].data)
        selected=scope_obj['files'];need(len(selected)==9115,'E_INSTALL','exact selected cardinality')
        fm=parse(captures.files[str(kit/CLI/'PACK-MANIFEST.json')].data)['files']
        need(all(fm.get(n)==x for n,x in selected.items()),'E_INSTALL','exact original formal mapping')
        captured_wrapper_id={n:captures.files[str(kit/n)].identity for n in EXTRAS}
        captures.guard()
    finally:captures.close()
    expected=set(selected)|set(EXTRAS);dirs={str(Path(p).parent) for p in expected}
    dirs|={str(a) for p in expected for a in Path(p).parents}
    actual={};ds=set()
    for root,sub,files in os.walk(kit,followlinks=False):
        r=Path(root);sr=str(r.relative_to(kit));ds.add(sr);z=r.lstat()
        need(stat.S_ISDIR(z.st_mode) and not stat.S_ISLNK(z.st_mode),'E_INSTALL','physical directories only')
        for q in sub:need(stat.S_ISDIR((r/q).lstat().st_mode),'E_INSTALL','no linked dirs')
        for q in files:
            p=r/q;n=str(p.relative_to(kit));st=p.lstat()
            need(n in expected and stat.S_ISREG(st.st_mode) and st.st_nlink==1,'E_INSTALL','unknown or nonregular file')
            size=selected[n]['bytes'] if n in selected else WRAPPER_BYTES[n]
            expected_hash=selected[n]['sha256'] if n in selected else EXTRAS[n]
            mode=int(selected[n]['mode'],8) if n in selected else 0o644
            need(st.st_size==size and stat.S_IMODE(st.st_mode)==mode,'E_INSTALL','original file size/mode differs')
            with os.fdopen(os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC),'rb') as f:
                need(fi(os.fstat(f.fileno()))==fi(st),'E_STALE','original member identity changed before raw read')
                h=hashlib.sha256();left=size
                while left:
                    raw=f.read(min(left,1024*1024));need(bool(raw),'E_STALE','unexpected shorter original file');h.update(raw);left-=len(raw)
                need(not f.read(1) and h.hexdigest()==expected_hash and fi(os.fstat(f.fileno()))==fi(st),'E_INSTALL','original bytes changed')
            if n in EXTRAS:need(fi(st)==captured_wrapper_id[n],'E_STALE','wrapper identity diverged from anchored preflight')
            need(fi(p.lstat())==fi(st),'E_STALE','kit file changed during read');actual[n]=fi(st)
    # Exact directory set derives from all manifest/wrapper parent paths, including root.
    need(set(actual)==expected and len({i[:2] for i in actual.values()})==len(actual) and len(ds)==1130 and ds==dirs,'E_INSTALL','strict exact file and directory identities required')
    current=(actual,{d:di((kit/d).lstat()) for d in ds})
    if old is not None:need(current==old,'E_STALE','kit identity changed')
    return current

class Authority:
    def __init__(self,ns,kit,watch,locator,pinpath,job_root,outside_kit):
        self.watch=watch;self.locator=locator;self.pinpath=pinpath;self.w=None
        locator_raw=watch.file(locator,65536);pin_raw=watch.file(pinpath,65536)
        need(all(under(q,job_root) for q in (locator,pinpath)) and outside_kit(locator_raw) and outside_kit(pin_raw),'E_PATH','selected authorities within job root and outside physical kit')
        raw=parse(locator_raw.data);self.pin=parse(pin_raw.data)
        need(type(raw)is dict and set(raw)==CONFIG and raw['schema']=='bind-public-workspace-v1' and raw['kind']=='flat' and raw['edit_profile']==PROFILE and type(raw['writable'])is bool,'E_SCOPE','exact ordinary current locked profile only')
        need(type(self.pin)is dict and set(self.pin)==ns['PIN_KEYS'] and type(self.pin['revision'])is int and self.pin['revision']>0 and self.pin['store_id']==raw['store_id'],'E_PIN','exact explicit current ProgramPin')
        for k in ('database','policy','core'):parts(raw[k])
        self.db=raw['database'];self.policy_path=raw['policy']
        need(raw['core']==str(kit/CORE) and raw['core_sha256']==CORE_SHA,'E_ENGINE','exact selected V37')
        for q in (locator,pinpath,self.db,self.policy_path):need(not under(q,kit),'E_SCOPE','authority outside installed kit')
        need(under(self.db,job_root) and under(self.policy_path,job_root),'E_PATH','selected authority database and policy within explicit job root')
        db=watch.file(self.db,MAX_JSON);pol=watch.file(self.policy_path,8*1024*1024)
        need(outside_kit(db) and outside_kit(pol),'E_PATH','authority outside physical kit')
        self.policy=parse(pol.data);need(sha(self.policy)==raw['approved_spec_sha256'] and self.policy['ordinary_rule_pins'] is None and 'execution' not in self.policy,'E_POLICY','original independently approved pure case policy')
        self.c=ns['exact_config'](locator)
        need(all(self.c[k]==Path(raw[k]) for k in ('database','policy','core')) and all(self.c[k]==v for k,v in raw.items() if k not in ('database','policy','core')),'E_STALE','raw config vs original canonical config differs')
        watch.guard();self.side_guard(pre=True)
        try:
            self.w=ns['Workspace'](self.c,write=False,local_query_current=True);self.eng=self.w.impl.engine;self.conn=self.w.impl.db
            need(self.w.impl.readonly and self.conn.execute('PRAGMA query_only').fetchone()==(1,) and not self.conn.in_transaction,'E_SCOPE','actual read-only connection')
            self.version=self.conn.execute('PRAGMA data_version').fetchone();self.row=self.conn.execute('SELECT id,rev,digest FROM head WHERE single=1').fetchone();self.side=self.side_guard()
            need(self.row==(self.pin['store_id'],self.pin['revision'],self.pin['snapshot_sha256']),'E_STALE','actual current head')
            self.s=self.w.read(self.pin,False);g=self.g=self.s['gate'];x=g['checked'];self.entry=x['entry']
            approval=self.conn.execute('SELECT digest,data FROM approved WHERE single=1').fetchone()
            need(approval is not None and approval[0]==raw['approved_spec_sha256'] and bytes(approval[1])==canon(self.policy) and canon(self.w.impl.policy.doc)==canon(self.policy),'E_POLICY','actual original approved policy')
            source=self.s['source'];root=source['entry'];self.lock=self.s['relation_report']['library_lock_provenance'];owner=self.lock['app']
            need(root['package']==owner['id'] and root['version']==owner['version'] and self.entry==root['package']+'@'+root['version']+'::'+root['def'],'E_SCOPE','actual app-owned selected entry')
            need(source['role_scope']==[] and source['types']=={} and g['status']=='tested' and g['observed_guards']==[] and g['not_all_inputs_proved'] is True and g['program_sha']==self.pin['source_sha256'] and g['spec_sha']==self.s['approved_spec_sha']==raw['approved_spec_sha256'],'E_SCOPE','pure exact original Gate')
            need(self.eng.pins==self.s['engine_pins']==g['pins'] and self.eng.core==kit/CORE and self.eng.core_sha==CORE_SHA and all(under(q,kit) for q in self.eng.components.values()),'E_ENGINE','selected original engine')
            need(len(self.policy['cases'])==len(g['cases']) and len(g['cases'])>0,'E_POLICY','complete original stored Gate')
            for c,z in zip(self.policy['cases'],g['cases']):
                a=z['actual'];need(c['id']==z['id'] and c['entry']==z['entry']==a['entry']==self.entry and sha(c['args'])==z['args_sha256'] and sha(c['expected'])==z['expected_sha256']==z['actual_sha256']==sha(a['value']) and canon(a['value'])==canon(c['expected']) and a['checked_ir_sha256']==x['checked_ir_sha256'] and a['source_sha256']==g['transport_source_sha256'] and a['revision']==self.pin['revision'] and a['status']=='returned' and a['ok'] is True and type(a['steps'])is int and 0<=a['steps']<=LIMITS['steps'],'E_POLICY','original ordered Gate receipt differs')
            pkg=[p for p in source['packages'] if p['id']==root['package'] and p['version']==root['version']]
            need(len(pkg)==1 and root['def'] in pkg[0]['exports'],'E_SCOPE','declared exported root')
            defs=[m['defs'][root['def']] for m in pkg[0].get('modules',{}).values() if root['def'] in m['defs']]
            if root['def'] in pkg[0].get('defs',{}):defs.append(pkg[0]['defs'][root['def']])
            need(len(defs)==1,'E_REFERENCE','exact canonical root');self.ports=defs[0]['ports'];self.returns=defs[0]['returns']
            need(len({r['abi_name'] for r in self.ports.values()})==len(self.ports) and len({r['id'] for r in x['ports']})==len(x['ports']) and {r['abi_name']:r['type'] for r in self.ports.values()}=={r['id']:r['type'] for r in x['ports']} and canon(self.returns)==canon(x['returns']),'E_PIN','canonical PortID vs checked ABI')
            self.wire=self.eng.lower(source);p=self.eng.prepare(source,self.pin['revision']);need(canon(p['check'])==canon(x) and canon(p['projection'])==canon(g['projection']) and canon(p['impact'])==canon(g['approval_impact']),'E_PIN','actual original preparation differs')
            self.tr=self.eng.call(self.wire,self.pin['revision'],'translate');ir=self.tr['ir'];schema=ir['schema']
            need(sha(self.tr)==g['projection']['actual_translate_receipt_sha256'] and sha(ir)==self.tr['checked_ir_sha256']==x['checked_ir_sha256'] and type(schema)is int and schema in (1,4,5) and ir['imports']==[] and ir.get('constraints',[])==[] and ir.get('atomic_regions',[])==[] and all(f['effect_mask']==0 and not f['requires_atomic'] and not f['may_pause'] for f in ir['functions']),'E_PIN','exact original checked pure transport')
            self.guard()
        except BaseException:self.close();raise
    def side_guard(self,pre=False):
        out={}
        for suffix in ('-wal','-shm','-journal'):
            p=Path(self.db+suffix)
            try:st=p.lstat()
            except FileNotFoundError:out[suffix]=None;continue
            need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and (suffix!='-wal' or st.st_size==0) and suffix!='-journal','E_SCOPE','no nonempty WAL, recovery journal or links')
            # SQLite read connections may touch SHM metadata without logical writes.
            out[suffix]=(*di(st),st.st_size,st.st_nlink) if suffix=='-shm' else fi(st)
        return out
    def guard(self):
        self.watch.guard();need(self.side_guard()==self.side,'E_STALE','sidecar physical identity changed')
        need(self.conn.execute('PRAGMA data_version').fetchone()==self.version and not self.conn.in_transaction and self.conn.execute('PRAGMA query_only').fetchone()==(1,) and self.conn.execute('SELECT id,rev,digest FROM head WHERE single=1').fetchone()==self.row,'E_STALE','authority changed')
        need(canon(self.w.read(self.pin,False))==canon(self.s),'E_STALE','exact current snapshot changed');self.eng.verify_pins();self.watch.guard()
        need(self.side_guard()==self.side and self.conn.execute('PRAGMA data_version').fetchone()==self.version,'E_STALE','authority changed during check')
    def desc(self):
        def record(p):
            f=self.watch.files[p];return {'path':p,'identity':list(f.identity),'raw_sha256':digest(f.data)}
        return {'workspace':record(self.locator),'pin_file':record(self.pinpath),'database':record(self.db),'sidecar_identity':{k:None if v is None else list(v) for k,v in self.side.items()},'policy':record(self.policy_path),'program':self.pin,'approved_spec_sha256':self.s['approved_spec_sha'],'entry':self.entry,'owner':self.lock['app'],'ports':self.ports,'returns':self.returns,'engine_pins':self.eng.pins,'gate_sha256':sha(self.g),'gate_case_count':len(self.g['cases']),'gate_cases':[{'id':z['id'],'args_sha256':z['args_sha256'],'expected_sha256':z['expected_sha256'],'actual_sha256':z['actual_sha256']} for z in self.g['cases']],'lock_sha256':sha(self.lock),'checked_ir_schema':self.tr['ir']['schema'],'checked_ir_sha256':self.tr['checked_ir_sha256'],'translate_sha256':sha(self.tr)}
    def close(self):
        if self.w is not None:self.w.close();self.w=None

def checked_receipt(x,d,source,run):
    h=d.tr['checked_ir_sha256'];g=d.g['checked']
    need(x['ok'] is True and type(x['revision']) is int and x['revision']==d.pin['revision'] and x['entry']==d.entry and x['checked_ir_sha256']==h and x['independent_transport_verified'] is True and x['checked_ir_serializable'] is True and type(x['effect_mask'])is int and x['effect_mask']==0 and x['requires_atomic'] is False and x['may_pause'] is False and canon(x['ports'])==canon(g['ports']) and canon(x['returns'])==canon(g['returns']) and x['type_params']==[] and x['exits']==['value'] and x['mode']==x['requested_mode']=='interpreted','E_PIN','exact checked pure root receipt')
    if source:need(x['source_kind']=='bundle_source' and x['source_schema']=='bind-bundle-v1' and x['input_raw_sha256']==x['source_sha256']==d.tr['source_sha256'] and x['resolved_graph_sha256']==g['resolved_graph_sha256'],'E_PIN','source receipt identity')
    else:need(x['source_kind']=='checked_ir_only' and x['input_raw_sha256']==x['checked_ir_raw_sha256']==h and x.get('source_sha256') is None and x.get('resolved_graph_sha256') is None and type(x['input_schema'])is int and x['input_schema']==d.tr['ir']['schema'],'E_PIN','independent IR bytes')
    if run:
        z=x['host_admission'];need(x['status']=='returned' and x['reason']=='value' and type(x['steps'])is int and 0<=x['steps']<=LIMITS['steps'] and z['default_deny'] is True and z['profiles']==[] and z['input_endpoint_configured'] is False and z['output_endpoint_configured'] is False and 'value'in x,'E_SCOPE','pure returned value without host grants')
    else:need(x['status']=='checked','E_PIN','actual checked receipt required')

def run_core(d,*argv):
    d.eng.verify_pins()
    try:r=subprocess.run([str(d.eng.core),*map(str,argv)],stdin=subprocess.DEVNULL,capture_output=True,timeout=LIMITS['timeout_seconds'])
    except subprocess.TimeoutExpired as exc:raise Refusal('E_TIMEOUT','actual independent core deadline')from exc
    d.eng.verify_pins()
    need(len(r.stdout)<=MAX_JSON,'E_RESOURCE','bounded actual receipt');x=parse(r.stdout)
    need(type(x)is dict and type(x.get('ok'))is bool and (r.returncode==0)==x['ok'],'E_ENGINE','actual engine status differs')
    if not x['ok']:raise Refusal(x.get('code','E_ENGINE'),x.get('message','actual independent core refusal'))
    return x

def paired(d,args,guard):
    with tempfile.TemporaryDirectory(prefix='bind-value-proof-') as temp:
        ip=Path(temp)/'checked.json';ap=Path(temp)/'args.json'
        for p,b in ((ip,canon(d.tr['ir'])),(ap,canon(args))):
            with p.open('xb')as f:f.write(b)
        h=d.tr['checked_ir_sha256'];rev=d.pin['revision'];guard()
        k=run_core(d,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev);checked_receipt(k,d,False,False);guard()
        s=d.eng.call(d.wire,rev,'run',entry=d.entry,args=args);checked_receipt(s,d,True,True);guard()
        r=run_core(d,'run-ir',ip,'--expect-ir-sha',h,'--revision',rev,'--args-file',ap,'--budget',LIMITS['steps']);checked_receipt(r,d,False,True);guard()
        need(ip.read_bytes()==canon(d.tr['ir']) and ap.read_bytes()==canon(args) and canon(s['value'])==canon(r['value']) and s['steps']==r['steps'] and s['value_encoding']==r['value_encoding'],'E_EVIDENCE','source/IR execution result or steps disagree')
        return s['value'],{'args_sha256':sha(args),'value_sha256':sha(s['value']),'steps':s['steps'],'actual_source_receipt_sha256':sha(s),'actual_ir_receipt_sha256':sha(r),'independent_check_sha256':sha(k)}

MAX_ARGS_CANON=2*1024*1024; MAX_VALUES_TEXT=1024*1024
SCALARS={'i64','bool','text','unit'}
def live_path(v,base):
    need(type(v)is str,'E_PATH','explicit path')
    p=v if v.startswith('/') else str(Path(base)/jd.relative(v));parts(p);return p

def rec(f):return {'path':f.path,'identity':list(f.identity),'raw_sha256':digest(f.data)}
def dirs_disjoint(a,b):
    return not under(a.path,b.path) and not under(b.path,a.path) and a.chain[-1][:2] not in {z[:2]for z in b.chain} and b.chain[-1][:2] not in {z[:2]for z in a.chain}
def path_disjoint_from_dir(p,d):
    return not under(p,d.path)

def closed(t,depth=0):
    need(depth<=32,'E_RESOURCE','bounded closed root type')
    if type(t)is str:need(t in SCALARS,'E_SCOPE','ordinary closed scalar only');return
    need(type(t)is dict and len(t)==1,'E_SCOPE','closed type descriptor required');k,d=next(iter(t.items()))
    if k=='list':closed(d,depth+1);return
    need(k in ('record','sum') and type(d)is dict and 0<len(d)<=128 and all(type(n)is str and n for n in d),'E_SCOPE','closed list/record/sum only')
    for x in d.values():closed(x,depth+1)

def typed_value(v,t,counter,depth=0):
    counter[0]+=1;need(counter[0]<=262144 and depth<=32,'E_RESOURCE','bounded typed transport')
    if t=='i64':need(type(v)is int and -(2**63)<=v<2**63,'E_TYPE','exact typed i64');return
    if t=='bool':need(type(v)is bool,'E_TYPE','exact typed bool');return
    if t=='unit':need(v is None,'E_TYPE','exact typed unit');return
    if t=='text':
        need(type(v)is str,'E_TYPE','exact typed text')
        try:v.encode('utf8')
        except UnicodeError:raise Refusal('E_TYPE','exact UTF8 text')
        return
    k,d=next(iter(t.items()))
    if k=='list':
        need(type(v)is list,'E_TYPE','typed list')
        for z in v:typed_value(z,d,counter,depth+1)
    elif k=='record':
        need(type(v)is dict and set(v)==set(d),'E_TYPE','exact typed record fields')
        for n,u in d.items():typed_value(v[n],u,counter,depth+1)
    elif k=='sum':
        need(type(v)is dict and set(v)=={'case','value'} and type(v['case'])is str and v['case']in d,'E_TYPE','exact typed sum case')
        typed_value(v['value'],d[v['case']],counter,depth+1)
    else:raise Refusal('E_SCOPE','unsupported closed transport')

def ports_by_abi(a):return {z['abi_name']:{'port_id':pid,'type':z['type']} for pid,z in a.ports.items()}
def bind_job(d,app,validator):
    ap=ports_by_abi(app);vp=ports_by_abi(validator);bindings=[]
    for z in d['inputs']:
        a=z['app_port'];v=z['check_port'];need(a in ap and v in vp and canon(ap[a]['type'])==canon(vp[v]['type']),'E_TYPE','exact checked input mapping')
        t=ap[a]['type'];closed(t)
        if z['mode']=='file_bytes':need(t=={'list':'i64'},'E_TYPE','file transport requires exact list[i64]')
        bindings.append({**z,'app_port_id':ap[a]['port_id'],'check_port_id':vp[v]['port_id'],'type':t})
    r=d['result'];rp=r['check_port'];closed(app.returns)
    need(set(ap)=={z['app_port']for z in bindings} and set(vp)=={z['check_port']for z in bindings}|{rp} and rp in vp and rp not in {z['check_port']for z in bindings} and canon(vp[rp]['type'])==canon(app.returns) and validator.returns=='bool','E_TYPE','complete bijection plus exact whole result to bool validator')
    if r['emit']=='new-json-on-ok':need(type(app.returns)is dict and set(app.returns)=={'sum'} and set(app.returns['sum'])=={'Ok','Error'},'E_TYPE','exact closed Ok/Error for new report')
    expected=[c['expected']for c in validator.policy['cases']]
    need(all(type(v)is bool for v in expected) and True in expected and False in expected,'E_POLICY','independent validator original actual Gate needs both accepting and rejecting cases')
    return bindings,{**r,'check_port_id':vp[rp]['port_id'],'type':app.returns},[{'id':c['id'],'expected':c['expected'],'args_sha256':sha(c['args'])}for c in validator.policy['cases']]

def file_args(flags,base,bindings):
    out={};names={b['app_port']for b in bindings if b['mode']=='file_bytes'}
    for raw in flags:
        k,sep,v=raw.partition('=');need(sep=='=' and k in names and k not in out and bool(v),'E_INPUT','explicit unique file ROLE=PATH for declared file ports');out[k]=live_path(v,base)
    need(set(out)==names,'E_INPUT','all exact declared file ports required');return out

def namespace_guard(watch,kit,baseline,auth,definition_file,requirement_file,domains,output):
    # definition/spec/review may be in project root containing separate IO dirs;
    # only their exact file identity/path is protected, not all parent siblings.
    protected=[watch.directory(str(kit)),watch.directory(str(Path(__file__).resolve().parent))]
    for a in auth:
        for p in (a.locator,a.pinpath,a.db,a.policy_path):protected.append(watch.directory(str(Path(p).parent)))
    ids={z[:2]for z in baseline[1].values()}
    for d in domains:
        need(all(dirs_disjoint(d,p) for p in protected) and not any(z[:2] in ids for z in d.chain) and path_disjoint_from_dir(definition_file,d) and path_disjoint_from_dir(requirement_file,d),'E_PATH','IO directory disjoint from installed kit, authorities and exact metadata')
    unique={d.path:d for d in domains}
    need(all(dirs_disjoint(x,y) for x in unique.values() for y in unique.values() if x is not y),'E_PATH','different reviewed dirs must not nest or alias')
    return protected

def outside_files(f,dirs):
    return all(not under(f.path,d.path) and d.chain[-1][:2] not in {z[:2] for z in f.directory.chain} for d in dirs)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['review','run']);p.add_argument('--kit',required=True);p.add_argument('--definition',required=True)
    p.add_argument('--contract');p.add_argument('--approved-contract-sha256');p.add_argument('--accept-independent-review',action='store_true')
    p.add_argument('--file',action='append',default=[]);p.add_argument('--args-text');p.add_argument('--output')
    a=p.parse_args();need((a.action=='review' and a.contract is None and a.approved_contract_sha256 is None and not a.accept_independent_review and not a.file and a.args_text is None and a.output is None) or (a.action=='run' and a.contract is not None and type(a.approved_contract_sha256)is str and re.fullmatch('[0-9a-f]{64}',a.approved_contract_sha256) is not None and a.accept_independent_review),'E_INPUT','read-only review or explicit independently reviewed contract acceptance and run')
    kit=Path(a.kit);baseline=strict_kit(kit)
    prospective_base=Path(live_path(a.definition,Path.cwd())).parent
    need(prospective_base!=Path('/tmp') and not under(Path('/tmp'),prospective_base),'E_SCOPE','explicit job root separate from temporary scratch')
    scratch=tempfile.TemporaryDirectory(prefix='bind-generic-job-private-',dir='/tmp')
    try:
        scratch_path=Path(scratch.name)
        need(not under(scratch_path,kit) and not under(scratch_path,prospective_base) and not under(scratch_path,Path(__file__).resolve().parent),'E_SCOPE','private scratch outside reviewed job and installed source')
        tempfile.tempdir=str(scratch_path);os.environ['TMPDIR']=str(scratch_path)
        sys.path.insert(0,str(kit/CLI));ns=runpy.run_path(str(kit/CLI/'bind'),run_name='readonly_generic_value_job')
        need(ns['canon']({'a':1})==canon({'a':1}),'E_ENGINE','original canonical encoding')
        mods={}
        for n in ('project_text_bootstrap','text_projection','source_local_workspace'):
            m=importlib.import_module(n);need(Path(m.__file__).absolute()==kit/CLI/(n+'.py'),'E_ENGINE','exact selected original readable parser');mods[n]=m
    except BaseException:
        scratch.cleanup()
        raise
    watch=Watch();auth=[];published=None
    kit_dirs={z[:2] for z in baseline[1].values()};kit_files={z[:2] for z in baseline[0].values()}
    def outside_kit(f):return f.identity[:2] not in kit_files and all(z[:2] not in kit_dirs for z in f.directory.chain)
    try:
        for q in (str(Path(__file__).resolve()),str(helper),str(definition_helper)):watch.file(q,MAX_JSON)
        for n in mods:
            q=watch.file(str(kit/CLI/(n+'.py')),MAX_JSON)
            need(q.identity==baseline[0][CLI+'/'+n+'.py'],'E_ENGINE','exact loaded original parser physical identity')
        definition_path=live_path(a.definition,Path.cwd());f=watch.file(definition_path,jd.MAX_TEXT);base=Path(definition_path).parent
        need(outside_kit(f),'E_PATH','definition outside exact physical kit')
        d=jd.parse_definition(f.data,bootstrap=mods['project_text_bootstrap'],text=mods['text_projection'])
        requirement_path=live_path(d['requirement'],base);spec=watch.file(requirement_path,1024*1024)
        need(outside_kit(spec),'E_PATH','requirement outside exact physical kit')
        try:requirement_text=spec.data.decode('utf8')
        except UnicodeError:raise Refusal('E_INPUT','independent requirement needs exact UTF8')
        need(bool(requirement_text.strip()) and '\x00' not in requirement_text,'E_INPUT','explicit nonempty independent requirement required')
        for label in ('application','validator'):
            x=d[label];auth.append(Authority(ns,kit,watch,live_path(x['workspace'],base),live_path(x['pin'],base),base,outside_kit))
        app,validator=auth;authority_files={q for x in auth for q in (x.locator,x.pinpath,x.db,x.policy_path)}
        need(len(authority_files)==8 and app.pin['store_id']!=validator.pin['store_id'] and app.entry.split('::')[0]!=validator.entry.split('::')[0] and definition_path not in authority_files and requirement_path not in authority_files and requirement_path!=definition_path,'E_SCOPE','distinct original app/validator authorities and independent requirement')
        bindings,result,judge_cases=bind_job(d,app,validator);bounds=d['bounds'];need(bounds['runtime_steps']==LIMITS['steps'] and bounds['timeout_seconds']==LIMITS['timeout_seconds'],'E_SCOPE','fixed original runtime limits')
        role_dirs={z['app_port']:watch.directory(live_path(z['directory'],base)) for z in bindings if z['mode']=='file_bytes'}
        output=watch.directory(live_path(result['directory'],base)) if result['emit']=='new-json-on-ok' else None
        need(output is None or all(output.path!=z.path for z in role_dirs.values()),'E_PATH','output separate from every input role')
        domains=list(role_dirs.values())+([output]if output is not None else [])
        protected=namespace_guard(watch,kit,baseline,auth,definition_path,requirement_path,domains,output)
        need(outside_files(f,domains+protected) and outside_files(spec,domains+protected) and not under(definition_path,kit) and not under(requirement_path,kit),'E_PATH','metadata external and not aliased into IO domains')
        contract={'schema':'bind-ordinary-value-job-contract-v1','definition':rec(f),'job':d,'requirement':rec(spec),'app':app.desc(),'validator':validator.desc(),'input_binding':bindings,'result_binding':result,'validator_prior_boolean_cases':judge_cases,'input_dirs':{k:z.record()for k,z in role_dirs.items()},'output_dir':None if output is None else output.record(),'limits':{**bounds,'value_text_bytes':MAX_VALUES_TEXT,'canonical_args_bytes':MAX_ARGS_CANON},'adapter':{str(q):digest(watch.files[str(q)].data)for q in (Path(__file__).resolve(),helper,definition_helper)},'kit_scope_sha256':SCOPE,'independence_boundary':'Distinct original program authorities and actual accepting/rejecting validator cases; independent human review of adequacy/ownership required, not proof of authorship or all inputs','approval_granted':False}
        def guard():
            watch.guard()
            for q in auth:q.guard()
        guard();strict_kit(kit,baseline)
        if a.action=='review':return {'ok':True,'status':'review_only','contract':contract,'contract_sha256':sha(contract),'requirement_text':requirement_text,'approval_granted':False,'independent_review_required':True,'review_instructions':'Inspect both exact current actual program sources and full approved policies, independently authored requirement, actual accepting/rejecting cases and file permissions before explicitly accepting the exact digest; this is not a proof of independent authorship or completeness.','execution_performed':False}
        cp=live_path(a.contract,base);need(cp not in authority_files|{definition_path,requirement_path} and not under(cp,kit),'E_PATH','exact separate reviewed contract path')
        approval=watch.file(cp,MAX_JSON);need(outside_kit(approval) and outside_files(approval,domains+protected),'E_PATH','contract outside authority and IO directories')
        need(canon(parse(approval.data))==canon(contract) and sha(contract)==a.approved_contract_sha256,'E_RECONFIRM','explicit exact independently reviewed current contract required')
        paths=file_args(a.file,base,bindings);used=set(authority_files)|{cp,definition_path,requirement_path};args={};receipts={};total=0
        for role,path in paths.items():
            q=role_dirs[role];need(str(Path(path).parent)==q.path and path not in used,'E_PATH','distinct explicit selected file within reviewed role directory');used.add(path)
            f0=watch.file(path,bounds['input_bytes_per_file']);need(f0.directory.chain==q.chain,'E_PATH','exact selected input directory identity');total+=len(f0.data)
            need(total<=bounds['input_bytes_total'],'E_RESOURCE','aggregate file input bytes');args[role]=list(f0.data);receipts[role]={'mode':'file_bytes','path':path,'raw_sha256':digest(f0.data),'bytes':len(f0.data)}
        values={z['app_port']for z in bindings if z['mode']=='literal_value'};vf=None
        need((a.args_text is not None)==bool(values),'E_INPUT','exactly one readable args file iff declared value inputs')
        if values:
            vp=live_path(a.args_text,base);need(vp not in used and not under(vp,kit),'E_PATH','distinct explicit value arguments');used.add(vp)
            vf=watch.file(vp,MAX_VALUES_TEXT);need(outside_kit(vf) and outside_files(vf,protected+([output]if output is not None else [])),'E_PATH','value args outside authorities and report directory')
            vals=mods['source_local_workspace'].readable_args(vf.data,mods['project_text_bootstrap'],mods['text_projection'],need)
            need(type(vals)is dict and set(vals)==values,'E_INPUT','exact declared pure value ports only');args.update(vals)
            for k,v in vals.items():receipts[k]={'mode':'literal_value','value_sha256':sha(v)}
        need(set(args)=={z['app_port']for z in bindings} and len(canon(args))<=MAX_ARGS_CANON,'E_RESOURCE','complete bounded application arguments')
        count=[0]
        for z in bindings:typed_value(args[z['app_port']],z['type'],count)
        name=None;need((a.output is not None)==(output is not None),'E_INPUT','output path only for reviewed file emission')
        if output is not None:
            op=live_path(a.output,base);need(str(Path(op).parent)==output.path and op not in used,'E_PATH','new file inside reviewed output directory');name=Path(op).name;absent(output,name)
        guard();value,app_receipt=paired(app,args,guard);typed_value(value,app.returns,[0]);report=canon(value)+b'\n';need(len(report)<=bounds['output_bytes'],'E_RESOURCE','bounded actual typed result')
        check_args={z['check_port']:args[z['app_port']]for z in bindings};check_args[result['check_port']]=value
        need(len(canon(check_args))<=MAX_ARGS_CANON,'E_RESOURCE','bounded independent validator arguments')
        validated,validator_receipt=paired(validator,check_args,guard);need(validated is True,'E_PROPERTY','independent validator refused; no output')
        guard();strict_kit(kit,baseline)
        receipt={'ok':True,'contract_sha256':sha(contract),'app_program':app.pin,'validator_program':validator.pin,'inputs':receipts,'value_args_raw_sha256':None if vf is None else digest(vf.data),'app_receipt':app_receipt,'validator_receipt':validator_receipt,'validator':True,'contract_acceptance_explicit':True}
        if output is None:return {**receipt,'status':'VALIDATED_VALUE','published':False,'value':value}
        need(type(value)is dict and set(value)=={'case','value'} and value['case']in ('Ok','Error'),'E_TYPE','exact checked closed sum')
        if value['case']=='Error':return {**receipt,'status':'VALIDATED_ERROR_NO_REPORT','published':False,'error':value['value']}
        def final_guard():guard();strict_kit(kit,baseline)
        published=publish_new(output,name,report,final_guard);return {**receipt,**published}
    finally:
        pending=sys.exception()
        try:
            for q in reversed(auth):q.close()
            watch.close()
            scratch.cleanup()
        except BaseException as exc:
            if published is not None:raise Refusal('E_OUTPUT',str(exc),published=True,published_state='unconfirmed_after_cleanup',intended_sha256=published['report_sha256'],never_retry_or_overwrite=True)from exc
            if isinstance(pending,Refusal) and pending.evidence.get('published'):raise pending from exc
            raise

if __name__=='__main__':
    try:print(json.dumps(main(),ensure_ascii=False,separators=(',',':'),allow_nan=False))
    except Exception as exc:
        print(json.dumps({'ok':False,'code':getattr(exc,'code','E_INPUT'),'message':str(exc),'evidence':getattr(exc,'evidence',{})},ensure_ascii=False,separators=(',',':'),default=str));sys.exit(2)
