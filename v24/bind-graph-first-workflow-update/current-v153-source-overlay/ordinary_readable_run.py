"""Bounded readable input for original pure current locked V37 and exact scalar static GraphMove.
No authority transition, alternate entry, Gate, host grant or execution fallback.
"""
from pathlib import Path
import hashlib,importlib,json,os,re,sqlite3,stat

CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
PROFILE='standard-0.1-workbench-direct-large-locked'
GRAPH_PROFILE='standard-0.1-workbench-direct-graph-move'
GRAPH_COMPONENT='78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433'
GRAPH_SCALARS={'i64','bool','text','unit'}
PINS={'project_policy_transition_review.py':'73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a',
      'source_local_workspace.py':'1dac1fb85fbd571080133b7b1c9c67df3400e6435a6e7f042fc0e2aa3a3f6bb3',
      'project_text_bootstrap.py':'a69057f1a1c9dfbe2b7ac5baea9c712325fe3b8b237e084ecf27fbe50b98d4a9',
      'text_projection.py':'56715ea957217f40624fdba927c42cdca2b9e19fad4e0e6a2fe97a699cc84bd7'}
CONFIG={'schema','kind','database','store_id','writable','policy','approved_spec_sha256','core','core_sha256','edit_profile'}
PIN={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
CHECK=('entry','source_sha256','source_kind','source_schema','revision','resolved_graph_sha256','checked_ir_sha256','effect_mask','requires_atomic','may_pause','independent_transport_verified','ports')
ALLOW={'command','standard','workspace','pin','core','mode','args_text'}
MB=1024**2

def ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def capture(path,limit,need):
    p=Path(path).absolute()
    need(p.resolve()==p,'E_INPUT','exact regular readable-run file path required')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_size<=limit,'E_RESOURCE','bounded regular readable-run input required')
        with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
        z=os.fstat(fd);need(len(b)<=limit and ident(a)==ident(z)==ident(p.stat())and p.resolve()==p,'E_STALE','captured readable-run input changed')
        return b,ident(a)
    finally:os.close(fd)
def raw(b):return hashlib.sha256(b).hexdigest()
def db_identity(p,need):
    s=p.stat();need(p.resolve()==p and stat.S_ISREG(s.st_mode),'E_PIN','exact regular authority database required');return ident(s)

def invoke(a,*,cli,helper_capture,helper_sha,core_default,Workspace,exact_config,pin_validate,asserted_workspace,invoke_core,canon,need,wire_from_direct):
    need(a.command=='run' and a.standard=='bind-0.1' and a.workspace is not None and a.pin is not None and a.args_text is not None and a.core==core_default and a.mode=='interpreted','E_SCOPE','readable run requires explicit current ordinary Bind 0.1 workspace and Pin')
    need(all(k in ALLOW or v is None or v is False or (type(v)is list and not v) for k,v in vars(a).items()),'E_SCOPE','no alternate entry/core/host/tracing/locator/historical/evidence or execution option with readable args')
    cli=Path(cli).absolute();here=cli.parent;helper=here/'ordinary_readable_run.py'
    rows={};limits={}
    def add(p,limit,expected=None,mode=None):
        p=Path(p).absolute();z=capture(p,limit,need)
        need(p not in rows and all(z[1][:2]!=r[1][:2] for r in rows.values()),'E_INPUT','distinct exact readable-run input files required')
        if expected is not None:need(raw(z[0])==expected,'E_ENGINE','exact readable-run component differs: '+p.name)
        if mode is not None:need(stat.S_IMODE(z[1][2])==mode,'E_ENGINE','exact component mode differs: '+p.name)
        rows[p]=z;limits[p]=limit;return p
    add(helper,64*1024,helper_sha,0o644);need(Path(__file__).absolute()==helper and rows[helper]==helper_capture,'E_ENGINE','actual exact guarded helper import differs')
    add(cli,MB,mode=0o755)
    for n,h in PINS.items():add(here/n,MB,h,0o644)
    cfg=add(a.workspace,MB);pf=add(a.pin,64*1024);tf=add(a.args_text,MB)
    # Capture each module before import, including the original bounded JSON reader.
    def unchanged():
        need(all(capture(p,limits[p],need)==z for p,z in rows.items()),'E_STALE','readable-run captured input changed')
    mods={}
    for n in PINS:
        key=n[:-3];m=importlib.import_module(key);need(Path(m.__file__).absolute()==here/n,'E_ENGINE','actual exact readable-run parser module path differs')
        mods[key]=m
    review=mods['project_policy_transition_review'];local=mods['source_local_workspace'];boot=mods['project_text_bootstrap'];literal=mods['text_projection']
    need(boot.text is literal,'E_ENGINE','exact original parser literal identity')
    unchanged()
    d=review.parse(rows[cfg][0]);p=review.parse(rows[pf][0])
    issha=lambda x:type(x)is str and re.fullmatch(r'[0-9a-f]{64}',x)is not None
    need(type(d)is dict and set(d)==CONFIG and d['schema']=='bind-public-workspace-v1'and d['kind']=='flat'and d['edit_profile'] in (PROFILE,GRAPH_PROFILE) and d['core_sha256']==CORE and type(d['writable'])is bool and type(d['store_id'])is str and bool(d['store_id']) and issha(d['approved_spec_sha256']),'E_SCOPE','exact original locked direct-large or scalar static GraphMove V37 config only; no stacked or historic scope')
    graph_path=add(here/'standard_graph_move.py',MB,GRAPH_COMPONENT,0o644) if d['edit_profile']==GRAPH_PROFILE else None
    need(type(p)is dict and set(p)==PIN and p['store_id']==d['store_id']and type(p['revision'])is int and p['revision']>0 and issha(p['snapshot_sha256'])and issha(p['source_sha256'])and p['source_schema']=='bind-standard-bundle-v0.1','E_PIN','exact typed current ProgramPin required')
    def config_path(k):
        need(type(d[k])is str and bool(d[k]),'E_INPUT','explicit exact config path')
        x=(cfg.parent/d[k]).absolute();need(x.resolve()==x,'E_INPUT','no symlink or ambiguous config path');return x
    policy_path=add(config_path('policy'),8*MB);core=add(config_path('core'),64*MB,CORE,0o755);db=config_path('database');node=db_identity(db,need)
    need(node[:2]not in {z[1][:2] for z in rows.values()},'E_INPUT','database alias to captured input')
    policy=review.parse(rows[policy_path][0]);need(type(policy)is dict and set(policy)==review.FIELDS and policy['ordinary_rule_pins']is None and raw(canon(policy))==d['approved_spec_sha256'],'E_SCOPE','exact original independently approved pure case policy only')
    args=local.readable_args(rows[tf][0],boot,literal,need);ab=canon(args);need(len(ab)<=MB,'E_RESOURCE','bounded canonical readable data required')
    unchanged()
    # A separate persistent read-only watcher spans the first original Project
    # read, both actual core calls and the last original full head verification.
    watcher=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True);ws=None
    try:
        watcher.execute('PRAGMA query_only=ON');v=watcher.execute('PRAGMA data_version').fetchone()[0]
        c=asserted_workspace(a,exact_config,need)
        need(set(c)==CONFIG and c['database']==db and c['policy']==policy_path and c['core']==core,'E_PIN','original authenticated workspace paths differ')
        need(all(c[k]==d[k]for k in CONFIG-{'database','policy','core'}),'E_PIN','original exact config values differ')
        def watch():
            unchanged();need(db_identity(db,need)==node and watcher.execute('PRAGMA data_version').fetchone()[0]==v and exact_config(cfg)==c,'E_STALE','current readable-run authority changed')
            if ws is not None:ws.impl.engine.verify_pins()
        watch();ws=Workspace(c,write=False);watch();s=ws.read(p,False);pin_validate(p,ws.flat_pin(s));watch()
        if graph_path is not None:
            # Authenticated original profile only, not an arbitrary subclass or
            # locked/epoch locator disguised as the no-library graph route.
            graph=importlib.import_module('standard_graph_move')
            need(Path(graph.__file__).absolute()==graph_path and type(ws.impl.profile)is graph.Profile and type(ws.impl.engine)is graph.Engine and ws.impl.engine is ws.impl.profile.engine and graph.PROFILE==GRAPH_PROFILE,'E_ENGINE','exact original GraphMove Profile/Engine')
            need(ws.impl.engine.pins.get('graph_relocation_editor')==GRAPH_COMPONENT and s['engine_pins'].get('graph_relocation_editor')==GRAPH_COMPONENT and s['relation_report']['editor_profile']==GRAPH_PROFILE and 'library_lock_provenance' not in s['relation_report'],'E_PIN','exact current original unlocked GraphMove authority')
            watch()
        ck=s['gate']['checked'];wire,_,_=wire_from_direct(s['source'])
        need(wire['role_scope']==[]and s['approved_spec_sha']==d['approved_spec_sha256']and s['gate']['status']=='tested'and ck['ok'] is True and ck['effect_mask']==0 and ck['requires_atomic'] is False and ck['may_pause'] is False and ck['independent_transport_verified'] is True and type(ck['revision'])is int and ck['revision']==p['revision'] and ck['source_kind']=='bundle_source'and ck['source_schema']=='bind-bundle-v1','E_SCOPE','exact ordinary role-free pure independently checked current default root only')
        need(type(policy['cases'])is list and policy['cases'] and all(r['entry']==ck['entry']for r in policy['cases']),'E_SCOPE','single original default checked root only')
        ports=ck['ports'];need(type(ports)is list,'E_PIN','original exact checked input ports required')
        if graph_path is not None:
            # Restrict the new route to explicit scalar checked root ports and
            # return, with no generic parameters, closure or dynamic invoke.
            # The original checked engine (not this data parser) validates values.
            need(ck.get('type_params')==[] and ck.get('exits')==['value'] and type(ck.get('returns'))is str and ck['returns']in GRAPH_SCALARS and all(type(r)is dict and type(r.get('type'))is str and r['type']in GRAPH_SCALARS for r in ports),'E_SCOPE','readable GraphMove supports single-value static concrete scalar checked root only')
            pending=[wire]
            while pending:
                value=pending.pop()
                if type(value)is dict:
                    op=value.get('op')
                    need(op not in ('closure','invoke'),'E_SCOPE','dynamic callable outside readable GraphMove scope')
                    if op not in ('const','const_int'):pending.extend(value.values())
                elif type(value)is list:pending.extend(value)
        names=[r['id']for r in ports];need(all(type(n)is str for n in names)and len(set(names))==len(names) and set(args)==set(names),'E_INPUT','readable inputs must name each exact checked ABI parameter once')
        def checked(x):
            need(x.get('ok')is True and all(k in x and k in ck and canon(x[k])==canon(ck[k])for k in CHECK),'E_PIN','actual check/run source/revision/entry/graph/IR/admission/ports differ from accepted Gate')
            if graph_path is not None:need(x.get('exits')==ck['exits'],'E_PIN','actual GraphMove check/run single-value exit differs from accepted Gate')
        ctx={'args':args,'checked':checked,'watch':watch}
        watch()
        try:r,rc=invoke_core(a,p,s['source'],ws,None,readable=ctx)
        finally:watch();z=ws.read(p,False);need(canon(z)==canon(s),'E_STALE','current accepted snapshot changed');watch()
        need(r.get('program')==p and r.get('engine',{}).get('sha256')==CORE,'E_PIN','actual original execution provenance differs')
        if r.get('ok') is True:
            checked(r['core']);need(rc==0,'E_ENGINE','original successful execution status differs')
        else:need(rc!=0,'E_ENGINE','original rejected execution status differs')
        r.update(args_input_format='bind-readable-args-v1',args_text_raw_sha256=raw(rows[tf][0]),args_canonical_json_sha256=raw(ab),args_sha256=raw(ab))
        return r,rc
    finally:
        if ws is not None:ws.close()
        watcher.close()
