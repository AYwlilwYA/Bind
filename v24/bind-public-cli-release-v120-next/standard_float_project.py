"""Same Bind 0.1 authority, exact pure Float implementation, initial read-only."""
from pathlib import Path
import copy,json,subprocess,tempfile,os,stat
from flat_profile import FlatPolicy,FlatEngine,need,sha,canon,file_sha,Error,approval
from typed_bundle_profile import eligibility
import standard_direct_large as direct
import standard_locked_project as locked
import standard_locked_import as locks
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
CORE_SHA='6e49b825ad19fb01936cfb785c0a3c72bed2f60ffd950f208de1e9d9090d45ad'
RUNTIME=ROOT/'bind-v99-pure-float-runtime'
CORE=RUNTIME/'bind-core-float-native'
MANIFEST=RUNTIME/'runtime-manifest.json'
# Fixed at assembly after source-only manifest frozen; no caller override.
MANIFEST_SHA='42813330565d539fbf7fcf37d85d53bbc06ef7acef5eb3a48c51aed44e36d33d'
MAX=1024*1024
BUDGET='15000000'
FLOAT_OP={'const_float','float_binary','float_unary','float_compare','cast_numeric'}
OTHER_FLAGS=('role_control','multi_entry_editor','statement_editor','definition_editor','definition_migration','clipboard_editor','control_clipboard_editor','signature_lifecycle_editor','graph_move_editor','project_clipboard_editor','library_upgrades','typed_literal_editor')

def mentions(s):
    # Only strict source positions, opaque ordinary Const payloads never
    # mint a feature. Exact direct inverse does no type coercion.
    if s.get('port_encoding')!=direct.ENC or s.get('invoke_encoding')!=direct.INV or s.get('role_scope'):return False
    w,_,_=direct.wire_from_direct(s);_,defs=direct.up.views(w)
    return any((k=='type' and isinstance(x,dict)and x.get('kind')=='float')or(k=='expr'and x.get('op')in FLOAT_OP)
               for f in defs.values()for _,k,x in direct.bn.walk(f))

def runtime_manifest():
    need(MANIFEST.is_file()and file_sha(MANIFEST)==MANIFEST_SHA,'E_ENGINE','exact installed pure Float runtime manifest')
    m=json.loads(MANIFEST.read_bytes());need(m['schema']=='bind-pure-float-native-runtime-v1' and m['core_sha256']==CORE_SHA,'E_ENGINE','exact Float core manifest')
    for rel,h in m['files'].items():
        p=ROOT/rel;need(p.is_file() and p.resolve().is_relative_to(ROOT) and file_sha(p)==h,'E_ENGINE','exact Float component differs '+rel)
    return m

def checked_call(core,transport,rev,op,args=None):
    typ='ir'if op in ('check-ir','run-ir')else'source'
    with tempfile.TemporaryDirectory(prefix='bind-float-observe-')as td:
        f=Path(td)/'input.json';f.write_bytes(canon(transport))
        cmd=[str(core),op,str(f),'--expect-'+typ+'-sha',sha(transport),'--revision',str(rev)]
        if op in ('run','run-ir'):
            aa=canon(args);need(len(aa)<=MAX,'E_RESOURCE','bounded concrete input')
            a=Path(td)/'args.json';a.write_bytes(aa);cmd+=['--args-file',str(a),'--mode','interpreted','--budget',BUDGET]
        try:z=subprocess.run(cmd,capture_output=True,timeout=120)
        except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual Float core deadline')from e
    need(len(z.stdout)<=8*MAX,'E_RESOURCE','bounded Float actual receipt')
    r=json.loads(z.stdout);need(type(r) is dict and type(r.get('ok'))is bool and (z.returncode==0)==r['ok'] and r.get('revision')==rev,'E_ENGINE','actual Float core status/revision')
    if not r['ok']:
        e=Error(r.get('code','E_ENGINE'),r.get('message','actual Float core refused'));e.evidence=r;raise e
    need(r.get('source_sha256'if typ=='source'else'input_raw_sha256')==sha(transport)and r.get('checked_ir_serializable')is True and r.get('independent_transport_verified')is True,'E_PIN','actual Float identity and checked transport')
    return r

def scope(s):
    need(s.get('role_scope')==[] and s.get('types')=={} and mentions(s),'E_SCOPE','pure ordinary role-free exact Float source')
    w,_,_=direct.wire_from_direct(s);_,defs=direct.up.views(w)
    # Bounded first deployment only: no dynamic callable or resource/Map/Sum
    # schema, no role/state or typed exits. Independent checker is authority.
    for fn in defs.values():
        for _,k,x in direct.bn.walk(fn):
            if k=='type' and isinstance(x,dict):
                need(not any(t in x for t in ('map','sum','cell','closure','resource','alias')),'E_TARGET_UNSUPPORTED','Float initial composite type scope')
            if k in ('expr','stmt'):
                need(x['op'] not in ('closure','invoke','atomic','spawn','join','wait','emit','variant','match','attempt'),'E_TARGET_UNSUPPORTED','Float dynamic/host/state/exit scope not admitted')
    return direct.up.lower(w)

def prepare_actual(s,core,rev):
    b=scope(s);root,origins=eligibility(b)
    ck=checked_call(core,b,rev,'check');tr=checked_call(core,b,rev,'translate');ir=tr['ir'];ih=sha(ir)
    need(set(ir)=={'schema','source_schema','functions','imports','constraints','atomic_regions','entry'}and ir['schema']==5 and ir['source_schema']==1 and ir['imports']==ir['constraints']==ir['atomic_regions']==[] and 0<len(ir['functions'])<=64 and len(canon(ir))<=MAX and sum(len(f['code'])for f in ir['functions'])<=4096,'E_SCOPE','exact bounded pure checked schema5 Float')
    need(all(f['id']in origins and f['effect_mask']==0 and f['requires_atomic']is False and f['may_pause']is False and f['exits']==['value']for f in ir['functions']),'E_SCOPE','actual pure value roots only')
    def concrete(t,depth=0):
        if depth>64:return False
        if isinstance(t,str):return t in ('i64','bool','text','unit')
        if not isinstance(t,dict):return False
        if set(t)=={'kind','bits'} and t['kind']=='float':return type(t['bits'])is int and t['bits']in (32,64)
        if set(t)=={'kind','bits','signed'} and t['kind']=='int':return type(t['bits'])is int and t['bits']in (8,16,32,64)and type(t['signed'])is bool
        if t=={'kind':'bool'}:return True
        if set(t)=={'list'}:return concrete(t['list'],depth+1)
        if set(t)=={'record'} and isinstance(t['record'],dict):return all(concrete(v,depth+1)for v in t['record'].values())
        return False
    rootfn=ir['functions'][ir['entry']]
    need(not rootfn['type_params'] and concrete(rootfn['returns'])and all(concrete(v['type'])for v in rootfn['ports']),'E_SCOPE','exact concrete named external Float data root')
    need(ir['functions'][ir['entry']]['id']==root and ck['entry']==tr['entry']==root and ck['checked_ir_sha256']==tr['checked_ir_sha256']==ih and ck['resolved_graph_sha256']==tr['resolved_graph_sha256'],'E_PIN','source/IR entry and checked identity')
    ic=checked_call(core,ir,rev,'check-ir');need(ic['checked_ir_sha256']==ih and ic['checked_ir_raw_sha256']==ih and ic['entry']==root and ic['effect_mask']==0 and ic['requires_atomic'] is False and ic['may_pause'] is False,'E_PIN','exact independent Float IR')
    # Exact checked marker projection using only checked type locations.
    def has(t):
        if not isinstance(t,dict):return False
        if set(t)=={'kind','bits'}and t['kind']=='float'and t['bits'] in (32,64):return True
        return any(has(t[k])for k in ('list','map')if k in t)or any(has(v)for k in ('record','sum')if isinstance(t.get(k),dict)for v in t[k].values())
    fmark=any(has(f['returns'])or any(has(p['type'])for p in f['ports'])or any(i['op']in FLOAT_OP or has(i.get('type'))for i in f['code'])for f in ir['functions'])
    need(fmark,'E_SCOPE','actual independently checked Float capability required')
    p={'source_sha256':sha(s),'engine_sha256':CORE_SHA,'rows':{},'resolved_graph_sha256':ck['resolved_graph_sha256'],'checked_ir_sha256':ih,'actual_translate_receipt_sha256':sha(tr),'declared_definition_count':sum(v['section']=='defs'for v in origins.values()),'checked_function_count':len(ir['functions']),'transport_source_sha256':sha(b),'port_encoding':direct.ENC}
    return {'source_sha256':sha(s),'root':root,'revision':rev,'transport':b,'check':ck,'translate':tr,'independent':ic,'ir':ir,'projection':p}

class Engine(FlatEngine):
    def __init__(self,policy,core,core_sha,*,is_locked):
        need(core_sha==CORE_SHA and policy.doc['ordinary_rule_pins'] is None,'E_ENGINE','exact pure Float core/policy only')
        need(file_sha(HERE/'standard_float_native.py')=='f875b660fcb0e838a6793a2348a5087720f53457b61f06ce003ff9d2e3b9fafb','E_ENGINE','exact Float native adapter');runtime_manifest();super().__init__(policy,core,core_sha)
        self.is_locked=is_locked
        up=direct.up;bn=direct.bn
        extras={'float_project':Path(__file__),'float_native':HERE/'standard_float_native.py','float_runtime_manifest':MANIFEST,
                'direct_port_project':Path(direct.__file__),'unified_project_profile':Path(up.__file__),'unified_node_allocator':Path(direct.tn.__file__),'unified_port_allocator':Path(direct.tp.__file__),'unified_typed_bundle_node':Path(bn.__file__),'standard_semantic_nodes':Path(bn.semantic_nodes.__code__.co_filename),'unified_legacy_node_helpers':Path(bn.legacy.__file__),'float_typed_bundle_scope':Path(__import__('typed_bundle_profile').__file__),'ordinary_bundle_locator':Path(__import__('typed_bundle_profile').locator.__file__),'ordinary_bundle_semantic_view':Path(__import__('typed_bundle_profile').semantic.__file__)}
        if is_locked:extras.update(locked_direct_project=Path(locked.__file__),locked_ordinary_import=Path(locks.__file__),locked_library_loader=Path(locked.library_lock.__file__))
        self.components.update(extras);self.pins.update({k:file_sha(p)for k,p in extras.items()});self.verify_pins()
    def lower(self,s):return scope(s)
    def prepare(self,s,rev):
        self.verify_pins();p=prepare_actual(s,self.core,rev);p['impact']=self.policy.impact(p['projection']);self.verify_pins();return p
    def observe(self,s,p,args):
        self.verify_pins();need(p['source_sha256']==sha(s),'E_PIN','exact Float authority')
        a=checked_call(self.core,p['transport'],p['revision'],'run',args);b=checked_call(self.core,p['ir'],p['revision'],'run-ir',args)
        for x in (a,b):
            need(x['ok'] and x['status']=='returned' and x['mode']=='interpreted' and x['reason']=='value' and x['entry']==p['root'] and x['checked_ir_sha256']==p['projection']['checked_ir_sha256'] and x['effect_mask']==0 and x['requires_atomic'] is False and x['may_pause'] is False and x['host_admission']['profiles']==[] and x['host_admission']['default_deny'] is True,'E_GATE','actual pure Float return')
        need(all(a.get(k)==b.get(k)for k in ('value','steps','peak_frames','reason')),'E_GATE','same actual source/independent IR result')
        self.verify_pins();return a,b
    def verify(self,s,p):
        q=self.prepare(s,p['revision']);need(q==p,'E_PIN','fresh exact Float source proof');approval.require_approved(p['impact'])
        need(all(c['entry']==p['root'] for c in self.policy.doc['cases']),'E_POLICY','only exact independent root')
        cases=[]
        for c in self.policy.doc['cases']:
            a,b=self.observe(s,p,c['args'])
            need(canon(a['value'])==canon(c['expected']),'E_VALIDATOR','independent case mismatch: '+c['id'])
            cases.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(a['value']),'actual':a,'actual_independent_ir':b})
        return {'mode':'actual_direct_static_pure_float_vm','status':'tested','program_sha':sha(s),'compat_source_sha256':sha(direct.wire_from_direct(s)[0]),'transport_source_sha256':sha(p['transport']),'spec_sha':self.policy.hash,'pins':self.pins,'checked':p['check'],'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':[],'not_all_inputs_proved':True,'independent_check':p['independent']}

class ReadOnly:
    def verify_snapshot(self,s):
        super().verify_snapshot(s);need(s['revision']==1 and s['engine_pins']==self.engine.pins,'E_PIN','exact original readonly Float authority')
        p=self.engine.prepare(s['source'],1);need(p['check']==s['gate']['checked'] and p['independent']==s['gate']['independent_check'],'E_PIN','stored exact Float proof differs')
    def plan(self,*a,**kw):raise Error('E_EDIT','Float editor not yet verified; original accepted source is readonly')
    def validate(self,*a,**kw):raise Error('E_EDIT','Float editor not yet verified')

class Profile(ReadOnly,direct.DirectProfile):
    def __init__(self,policy,core,core_sha):
        self.policy=policy;self.engine=Engine(policy,core,core_sha,is_locked=False)
class LockedProfile(ReadOnly,locked.LockedDirectProfile):
    def __init__(self,policy,core,core_sha):
        self.policy=policy;self.engine=Engine(policy,core,core_sha,is_locked=True);self.initial_lock_provenance=None

def select(args,s,policy,*,is_locked):
    if not mentions(s):return False
    need(not any(getattr(args,k,False)for k in OTHER_FLAGS)and isinstance(policy,dict)and 'execution'not in policy,'E_TARGET_UNSUPPORTED','ordinary pure Float cannot stack other editor or execution modes')
    pol=FlatPolicy(policy,args.approved_spec_sha256)
    if is_locked:locks.validate(s,args.locked_provenance,direct,initial=True)
    eng=Engine(pol,CORE,CORE_SHA,is_locked=is_locked)
    # Actual original gate before creating any Store; same gate again by Project.
    p=eng.prepare(s,1);eng.verify(s,p)
    args.core=CORE;args.core_sha256=CORE_SHA
    return True

def get_args(args,parse):
    if args.args_file:
        try:h=os.open(args.args_file,os.O_PATH|os.O_CLOEXEC|os.O_NOFOLLOW)
        except OSError as exc:raise Error('E_INPUT','bounded regular argument file required')from exc
        try:
            a=os.fstat(h);key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
            need(stat.S_ISREG(a.st_mode)and 0<=a.st_size<=MAX,'E_INPUT','bounded regular argument file')
            fd=os.open('/proc/self/fd/'+str(h),os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
            try:
                b=os.fstat(fd);need(key(b)==key(a),'E_INPUT','argument identity changed')
                with os.fdopen(fd,'rb',closefd=False)as f:raw=f.read(MAX+1)
                need(key(os.fstat(fd))==key(b)and len(raw)==a.st_size,'E_INPUT','argument file changed or exceeded bound')
            finally:os.close(fd)
        finally:os.close(h)
    else:raw=(args.args if args.args is not None else '{}').encode('utf8')
    need(len(raw)<=MAX and b'\0'not in raw,'E_INPUT','bounded argument bytes')
    v=parse(raw);need(type(v)is dict and len(canon(v))<=MAX,'E_TYPE','exact bounded named arguments');return v

def invoke_core(args,program,source,ws,*,parse,core_default):
    eng=ws.impl.engine
    need(type(eng)is Engine and args.command in ('check','run') and not args.core_explicit and args.core_sha256 is None and not args.root and not args.checked_evidence and not getattr(args,'evidence_dir',None),'E_SCOPE','exact accepted Float check/run without overrides')
    snap=ws.read(program,args.historical);p=eng.prepare(source,program['revision'])
    need(p['check']==snap['gate']['checked']and p['independent']==snap['gate']['independent_check'] and args.entry in (None,p['root']),'E_PIN','exact accepted Float root/checked IR')
    if args.command=='run':
        need(args.mode=='interpreted' and not args.scheduler and not args.allow_host and not any(getattr(args,k,None)is not None for k in ('directory_path','directory_max_entries','stdlib_input','stdlib_output','stdlib_first','stdlib_second','file_case','listen_max_requests','listen_port','listen_timeout_ms','listen_max_request','listen_max_response','loopback_port','loopback_timeout_ms','loopback_max_response','sqlite_input','sqlite_output','budget','heap_objects','max_frames','quantum','until','max_turns','trace_limit','cells','post','cancel','approved_target','approved_target_sha256','target_case','target_occurrence','branch_evidence','branch_evidence_sha256','causal_evidence','causal_evidence_sha256')) and not getattr(args,'refine_roles',False),'E_SCOPE','bounded pure Float interpreted execution only, no host/grants/other options')
        a,b=eng.observe(source,p,get_args(args,parse))
    else:a,b=p['check'],p['independent']
    return {'ok':True,'program':program,'engine':{'mode':'actual_ordinary_pure_float_vm'if args.command=='run'else'actual_ordinary_pure_float_check','sha256':CORE_SHA},'core':a,'actual_independent_ir':b,'source_projection':{'authority_source_sha256':sha(source),'transport_source_sha256':sha(p['transport']),'mode':'exact_direct_ordinary_float_lowering'}},0

def query(s,req):
    need(req.get('relation') in ('standard-project','standard-definition','standard-ports','node','node-list','standard-refs'),'E_TARGET_UNSUPPORTED','readonly Float metadata only; other editor or evidence tools unverified')
    return locked.query(s,req)if 'library_lock_provenance'in s['relation_report'] else direct.query(s,req)

def capabilities(args,w,s,pin,q):
    import standard_capabilities as c,standard_entry as se
    supported={'accepted_source_metadata':(c.READ,'原权威及原定门禁读取'), 'fresh_check':(c.GATE,'同一程序实际源与独立IR检查'), 'interpreted_execution':(c.GATE,'纯同步Float固定根，原生相同数值语义'), 'native_compile':(c.GATE,'原全部单根独立案例通过后Linux AMD64原生发布')}
    return {'schema':c.SCHEMA,'standard_id':se.STANDARD,'normative_sha256':se.NORMATIVE_SHA256,'selected_program':pin,'engineering_scope':w.c['edit_profile'],'compatibility_route':'exact_ordinary_pure_float_no_migration','engine_pins_sha256':sha(w.impl.engine.pins),'finite_case_count':len(s['gate']['cases']),'capability_query_read_only':True,'authorization_granted':False,'automatic_migration':False,'scope':c.SCOPE,'features':[{'id':k,'label_zh':v,'status':supported.get(k,(c.ABSENT,''))[0],'note_zh':supported.get(k,(None,'当前Float只读工程此工具尚未独立验证'))[1]}for k,v in c.FEATURE_LABELS.items()]}
