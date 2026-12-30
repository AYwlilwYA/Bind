"""Bounded ordinary locked local-callable implementation, not a new language.
The existing Project, original lock and independent FlatPolicy remain authoritative.
Only the selected concrete external data root is admitted; no external grants.
"""
from pathlib import Path
import json,subprocess,tempfile,copy,os,stat
from flat_profile import FlatPolicy,need,sha,canon,file_sha,Error,approval
from typed_bundle_profile import eligibility,CORE_SHA,MAX_IR
import standard_locked_project as locked
import standard_direct_large as direct
import standard_direct_callable as callable_direct
import callable_interface_source as ci
import ordinary_closed_proof as proof

FIELD='local_closed_data_engine_sha256'
HERE=Path(__file__).resolve().parent
BUDGET='15000000'
MAX_RESULT=1024*1024

def command(core,source,rev,op,args=None):
    """Private transport only; callers enforce source/external boundary."""
    typ='ir' if op in ('check-ir','run-ir') else 'source'
    with tempfile.TemporaryDirectory(prefix='bind-closed-data-') as td:
        p=Path(td)/'input.json';p.write_bytes(canon(source))
        cmd=[str(core),op,str(p),'--expect-'+typ+'-sha',sha(source),'--revision',str(rev)]
        if op in ('run','run-ir'):
            a=Path(td)/'args.json';a.write_bytes(canon(args))
            cmd+=['--args-file',str(a),'--mode','interpreted','--budget',BUDGET,'--heap-objects','65536']
        try:z=subprocess.run(cmd,capture_output=True,timeout=120)
        except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','local closed actual core deadline')from e
    need(len(z.stdout)<=MAX_IR,'E_RESOURCE','bounded actual core receipt')
    x=json.loads(z.stdout);need(type(x) is dict and type(x.get('ok'))is bool and (z.returncode==0)==x['ok'] and x.get('revision')==rev,'E_ENGINE','actual core receipt status/revision')
    if typ=='ir':
        need(x.get('input_raw_sha256')==sha(source),'E_PIN','exact independent raw IR identity')
    else:need(x.get('source_sha256')==sha(source),'E_PIN','exact original bundle identity')
    if not x['ok']:
        e=Error(x.get('code','E_ENGINE'),x.get('message','actual local runtime rejected'));e.evidence=x;raise e
    need(x.get('checked_ir_serializable') is True and x.get('independent_transport_verified') is True,'E_PIN','actual independent checked receipt')
    return x

def result_match(x,p,*,running=False):
    need(x.get('effect_mask')==proof.EFFECTS and x.get('requires_atomic') is False and x.get('may_pause') is True and x.get('entry')==p['proof']['root'] and x.get('checked_ir_sha256')==p['proof']['checked_ir_sha256'] and x.get('checked_ir_raw_sha256')==(None if x.get('source_kind')=='bundle_source' else p['proof']['checked_ir_sha256']),'E_PIN','exact original closed local root and effect witness')
    if running:
        need(x.get('status')=='returned' and x.get('requested_mode')=='interpreted' and x.get('mode')=='interpreted' and x.get('reason')=='value' and x.get('host_admission',{}).get('profiles')==[] and x.get('host_admission',{}).get('default_deny') is True and x.get('managed_gc',{}).get('limit')==65536 and type(x.get('steps'))is int and 0<=x['steps']<=int(BUDGET),'E_GATE','bounded actual local data VM return, no host')
        # Exact checked concrete return is independently verified by the
        # existing runtime. Its normal output resource limits remain unchanged.

def check_input(args,p):
    ts=p['proof']['root_data_types'];need(type(args)is dict and set(args)==set(ts) and len(canon(args))<=MAX_RESULT and all(proof.data_value(args[k],t)for k,t in ts.items()),'E_TYPE','exact bounded closed local concrete named data arguments only')

class Engine(locked.Engine):
    def __init__(self,policy,core,core_sha):
        super().__init__(policy,core,core_sha)
        extras={'local_closed_data_engine':Path(__file__).resolve(),'local_closed_data_proof':Path(proof.__file__).resolve(),'local_closed_callable_analysis':Path(ci.__file__).resolve(),'local_closed_direct_callable':Path(callable_direct.__file__).resolve(),'local_closed_native_adapter':HERE/'local_closed_native.py'}
        expected={'local_closed_data_proof':'9b6b7c3769a276a87b68e757cd29bac2817a34d14bba07109839cc3321664a3c','local_closed_callable_analysis':'74ef3504f58937c8c4f1cab62dacc69d196f37614da3c39be6a1a41d488b7021','local_closed_direct_callable':'661bd297f4d80fe67b1aaca7b5b20bbef166ed6644ec7699755426ce3f5457a5','local_closed_native_adapter':'7dc493d42910cc85c0d277afba6dfefaecebf5c4406ef17ac978c5350f0d9ceb'}
        need(all(file_sha(extras[k])==v for k,v in expected.items()),'E_ENGINE','exact closed data proof/native component dependencies required')
        self.components.update(extras);self.pins.update({k:file_sha(v)for k,v in extras.items()});self.verify_pins()

    def inspect(self,s,rev):
        self.verify_pins();b=self.lower(s);root,origins=eligibility(b)
        ck=command(self.core,b,rev,'check')
        need(ck.get('entry')==root and ck.get('source_kind')=='bundle_source' and ck.get('source_schema')=='bind-bundle-v1','E_PIN','actual ordinary source root')
        return b,ck,origins

    def prepare(self,s,rev):
        b,ck,origins=self.inspect(s,rev)
        need(ck.get('effect_mask')==129,'E_SCOPE','exact closed local heap/dynamic effect only')
        tr=command(self.core,b,rev,'translate');ir=tr['ir']
        need(len(canon(ir))<=MAX_RESULT and ck['checked_ir_sha256']==tr['checked_ir_sha256']==sha(ir) and ck['resolved_graph_sha256']==tr['resolved_graph_sha256'],'E_PIN','exact checked source/translation identity')
        ic=command(self.core,ir,rev,'check-ir')
        pr=proof.prove(s,b,ir,tr,ic,core_sha=self.core_sha,cases=self.policy.doc['cases'])
        p={'proof':pr,'ir':ir,'transport':b,'check':ck,'translate':tr,'independent':ic,'revision':rev,'source_sha256':sha(s)}
        result_match(ck,p);result_match(ic,p)
        proj={'source_sha256':sha(s),'engine_sha256':self.core_sha,'rows':{},'resolved_graph_sha256':ck['resolved_graph_sha256'],'checked_ir_sha256':sha(ir),'actual_translate_receipt_sha256':sha(tr),'declared_definition_count':sum(v['section']=='defs'for v in origins.values()),'checked_function_count':len(ir['functions']),'transport_source_sha256':sha(b),'port_encoding':direct.ENC}
        return {**p,'projection':proj,'impact':self.policy.impact(proj)}

    def observe(self,s,p,args):
        self.verify_pins();need(sha(s)==p['source_sha256'],'E_PIN','source unchanged')
        check_input(args,p)
        a=command(self.core,p['transport'],p['revision'],'run',args)
        b=command(self.core,p['ir'],p['revision'],'run-ir',args)
        result_match(a,p,running=True);result_match(b,p,running=True)
        need(a['source_sha256']==sha(p['transport']) and a['resolved_graph_sha256']==p['check']['resolved_graph_sha256'] and canon(a['value'])==canon(b['value']) and a['steps']==b['steps'] and a['managed_gc']==b['managed_gc'],'E_GATE','actual source and independently loaded execution differ')
        self.verify_pins()
        return a,b

    def verify(self,s,p):
        self.verify_pins()
        # Fresh trust boundary. No arbitrary caller-supplied proof/receipt.
        actual=self.prepare(s,p['revision'])
        need(canon(actual)==canon(p),'E_PIN','fresh actual preparation differs')
        approval.require_approved(p['impact']);cases=[]
        for c in self.policy.doc['cases']:
            a,b=self.observe(s,actual,c['args'])
            need(canon(a['value'])==canon(c['expected']),'E_VALIDATOR','independent case value differs: '+c['id'])
            cases.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(a['value']),'actual':a,'actual_independent_ir':b})
        return {'mode':'actual_direct_static_port_local_closed_data_vm','status':'tested','program_sha':sha(s),'compat_source_sha256':sha(direct.wire_from_direct(s)[0]),'transport_source_sha256':sha(p['transport']),'spec_sha':self.policy.hash,'pins':self.pins,'checked':p['check'],'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':[],'not_all_inputs_proved':True,'local_closed_data_proof':p['proof'],'independent_check':p['independent']}

class Profile(locked.LockedDirectProfile):
    def __init__(self,policy,core=direct.bn.CORE,core_sha=CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha);self.initial_lock_provenance=None
    def verify_snapshot(self,s):
        super().verify_snapshot(s)
        need(s['engine_pins']==self.engine.pins and s['revision']==1,'E_PIN','exact original local-closed engine, no editor migration')
        p=self.engine.prepare(s['source'],s['revision'])
        need(p['proof']==s['gate']['local_closed_data_proof'] and p['independent']==s['gate']['independent_check'] and p['check']==s['gate']['checked'],'E_PIN','stored local closed proof differs from actuality')
    def plan(self,s,req):
        raise Error('E_EDIT','local closed data project graph editing is not yet admitted; original accepted authority is unchanged')
    def validate(self,*a,**kw):
        raise Error('E_EDIT','local closed data project editing is not admitted')

def query(s,req):
    return locked.query(s,req)

def select(source,provenance,policy_doc,approved_sha,core,core_sha,*,other_scope):
    """Pure roots keep their old route. Actual effect129 must prove before Store."""
    policy=FlatPolicy(policy_doc,approved_sha)
    old=locked.Engine(policy,core,core_sha)
    b=old.lower(source);root,_=eligibility(b);ck=command(old.core,b,1,'check')
    old.verify_pins()
    if ck.get('effect_mask')!=129:return False
    need(not other_scope,'E_TARGET_UNSUPPORTED','no additional authoring/execution/upgrade scope combined with local closed data')
    locked.locks.validate(source,provenance,direct,initial=True)
    e=Engine(policy,core,core_sha);p=e.prepare(source,1);e.verify(source,p)
    return True

def invoke_core(args,program,source,ws,*,read_json,parse,core_default):
    eng=ws.impl.engine
    need(type(eng)is Engine and args.command in ('check','run'),'E_SCOPE','ordinary local data check/run only')
    need((args.core==core_default and args.core_sha256 is None)or(args.core.resolve()==eng.core and args.core_sha256==eng.core_sha),'E_ENGINE','exact accepted local closed core')
    need(not args.root and not args.checked_evidence and not getattr(args,'evidence_dir',None),'E_SCOPE','no alternate checked or evidence input')
    snap=ws.read(program,args.historical);p=eng.prepare(source,program['revision'])
    need(sha(source)==program['source_sha256'] and p['proof']==snap['gate']['local_closed_data_proof'] and p['check']==snap['gate']['checked'] and args.entry in (None,p['proof']['root']),'E_PIN','same accepted root and exact checked proof')
    if args.command=='run':
        need(args.mode=='interpreted' and not args.scheduler and not args.allow_host and not any(getattr(args,k,None)is not None for k in ('directory_path','directory_max_entries','stdlib_input','stdlib_output','stdlib_first','stdlib_second','file_case','listen_max_requests','listen_port','listen_timeout_ms','listen_max_request','listen_max_response','loopback_port','loopback_timeout_ms','loopback_max_response','sqlite_input','sqlite_output','budget','heap_objects','max_frames','quantum','until','max_turns','trace_limit','cells','post','cancel','approved_target','approved_target_sha256','target_case','target_occurrence','branch_evidence','branch_evidence_sha256','causal_evidence','causal_evidence_sha256')) and not getattr(args,'refine_roles',False),'E_SCOPE','fixed bounded local data interpreted run only, no other execution options')
        if args.args_file:
            try:handle=os.open(args.args_file,os.O_PATH|os.O_CLOEXEC|os.O_NOFOLLOW)
            except OSError as exc:raise Error('E_SCOPE','exact bounded regular argument file required')from exc
            try:
                first=os.fstat(handle);need(stat.S_ISREG(first.st_mode) and 0<=first.st_size<=MAX_RESULT,'E_SCOPE','exact bounded regular argument file required')
                fd=os.open('/proc/self/fd/'+str(handle),os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
                try:
                    a=os.fstat(fd)
                    key=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
                    need(key(a)==key(first),'E_SCOPE','argument file identity changed')
                    with os.fdopen(fd,'rb',closefd=False)as f:raw=f.read(MAX_RESULT+1)
                    need(key(os.fstat(fd))==key(a) and len(raw)==a.st_size and b'\0'not in raw,'E_SCOPE','argument file changed or exceeded bounds')
                finally:os.close(fd)
            finally:os.close(handle)
        else:raw=(args.args if args.args is not None else '{}').encode('utf8')
        need(len(raw)<=MAX_RESULT,'E_TYPE','bounded raw closed data arguments')
        data=parse(raw)
        x,independent=eng.observe(source,p,data)
    else:x=p['check'];independent=p['independent']
    return {'ok':True,'program':program,'engine':{'mode':'actual_local_closed_data_vm' if args.command=='run' else 'actual_local_closed_data_check','sha256':eng.core_sha},'core':x,'actual_independent_ir':independent,'local_closed_data_proof':p['proof'],'source_profile':ws.c['edit_profile'],'source_projection':{'authority_source_sha256':sha(source),'transport_source_sha256':sha(p['transport']),'mode':'exact_direct_ordinary_local_closed_data_lowering'}},0

def capabilities(args,w,s,pin,q):
    """Avoid inheriting pure editor claims from parent MRO."""
    import standard_capabilities as c
    import standard_entry as se
    need(type(w.impl.profile)is Profile and s['gate']['local_closed_data_proof']['source_sha256']==pin['source_sha256'],'E_PIN','exact accepted local data descriptor')
    supported={'accepted_source_metadata':(c.READ,'原权威与独立门禁验证读取'),
               'fresh_check':(c.GATE,'实际重新检查原权威和封闭有限可调用目标集'),
               'interpreted_execution':(c.GATE,'单根具体数据，解释运行和独立IR一致；无宿主权限'),
               'native_compile':(c.GATE,'仅现有Linux AMD64已证闭集；须原全部独立门禁、真实原生案例、固定根，不保证任意输入')}
    rows=[]
    for k,label in c.FEATURE_LABELS.items():
        status,note=supported.get(k,(c.ABSENT,'当前精确闭集数据工程未核验该工具范围；不自动迁移。'))
        rows.append({'id':k,'label_zh':label,'status':status,'note_zh':note})
    return {'schema':c.SCHEMA,'standard_id':se.STANDARD,'normative_sha256':se.NORMATIVE_SHA256,'standard_note_zh':'仅Bind 0.1，内部工程实现不是新语言版本。','selected_program':pin,'engineering_scope':w.c['edit_profile'],'compatibility_route':'exact_ordinary_local_closed_data_no_migration','capability_query_read_only':True,'engine_pins_sha256':sha(w.impl.engine.pins),'finite_case_count':len(s['gate']['cases']),'authorization_granted':False,'automatic_migration':False,'scope':c.SCOPE,'features':rows}
