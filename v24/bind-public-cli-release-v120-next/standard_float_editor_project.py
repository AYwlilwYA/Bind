"""Same ordinary pure Float component, fresh exact raw literal editor."""
from pathlib import Path
import copy,re
from flat_profile import FlatProfile,need,sha,canon,at,file_sha,pin
import standard_float_project as f
import standard_direct_large as direct
import standard_locked_project as locked
import standard_locked_import as locks
HERE=Path(__file__).resolve().parent
BUILDER=HERE.parent/'bind-v100-float-editor-runtime/build_revision.py'
FIELD='float_editor_sha256'
OLD='f0ca24b11225c4e5632b19e04d9a80bcf916ad11a39d02c858416a7bea1416d1'
BUILDER_SHA='b123c07cee9c9871bd9cb85dcd34db5ed80f0bce72718027885477e3b24c336f'
NATIVE_SHA='96f638ed8cf84535519c9fa8d4a2d3fbc9447173ecdcaaa452ea6d4c6737cc29'

def literal(n):
    need(type(n)is dict and set(n)=={'op','type','bits_hex'} and n['op']=='const_float','E_TYPE','exact typed Float literal object')
    t=n['type'];need(type(t)is dict and set(t)=={'kind','bits'} and t['kind']=='float' and type(t['bits'])is int and t['bits']in (32,64),'E_TYPE','exact original Float width')
    h=n['bits_hex'];need(type(h)is str and len(h)==t['bits']//4 and re.fullmatch('[0-9a-f]+',h)is not None,'E_TYPE','exact lower-case Float bits; no conversion')
    return t

class Engine(f.Engine):
    def __init__(self,policy,core,core_sha,*,is_locked):
        super().__init__(policy,core,core_sha,is_locked=is_locked)
        need(self.pins['float_project']==OLD and file_sha(BUILDER)==BUILDER_SHA and file_sha(HERE/'standard_float_editor_native.py')==NATIVE_SHA,'E_ENGINE','exact existing Float core/editor revision-native components')
        extra={'float_literal_editor':Path(__file__),'float_revision_builder':BUILDER,'float_revision_native_adapter':HERE/'standard_float_editor_native.py'}
        self.components.update(extra);self.pins.update({k:file_sha(v)for k,v in extra.items()});self.verify_pins()

def exact_delta(old,new,owner,old_lit,new_lit):
    # Whole independent IR exact inverse. Literal-only edit has one actual
    # checked ConstFloat site in the exact owning function; no changed
    # root signature, type, control/flow, PC, imports/guards or callable.
    oldrow={'type':old_lit['type'],'bits_hex':old_lit['bits_hex']}
    newrow={'type':new_lit['type'],'bits_hex':new_lit['bits_hex']}
    need(len(old['functions'])==len(new['functions']),'E_DIFF','same checked function count')
    changed=[]
    for i,(before,after)in enumerate(zip(old['functions'],new['functions'])):
        need(before['id']==after['id'] and len(before['code'])==len(after['code']),'E_DIFF','same checked function identity/code length')
        for j,(x,y)in enumerate(zip(before['code'],after['code'])):
            if canon(x)!=canon(y):
                changed.append((i,j,x,y))
                need(len(changed)==1,'E_DIFF','only one checked Float literal site may change')
    need(len(changed)==1,'E_DIFF','one actual checked literal site required')
    i,j,x,y=changed[0];fn=old['functions'][i]
    need(fn['id']==owner and x['op']=='const_float' and x['literal']==oldrow and y['literal']==newrow,'E_DIFF','actual same owning checked Float site')
    inverse=copy.deepcopy(new);inverse['functions'][i]['code'][j]['literal']=oldrow
    need(canon(inverse)==canon(old),'E_DIFF','whole independently checked IR exact inverse, all other metadata and instructions unchanged')
    return {'owner':owner,'pc':x['pc'],'path':x['path'],'before_ir_sha256':sha(old),'after_ir_sha256':sha(new)}

class EditBase:
    def verify_snapshot(self,s):
        super().verify_snapshot(s)
        need(type(s['revision'])is int and 1<=s['revision']<2**63 and s['engine_pins']==self.engine.pins,'E_PIN','exact Float editor authority')
        p=self.engine.prepare(s['source'],s['revision'])
        need(p['check']==s['gate']['checked'] and p['independent']==s['gate']['independent_check'],'E_PIN','fresh exact stored Float proof')
    def plan(self,s,req):
        direct.bn.exact(req,('op','node_id','old_node_sha','value'));need(req['op']=='standard_replace_leaf_v1','E_EDIT','only same-width exact Float literal edit')
        r=s['relation_report']['identity_registry'];loc=direct.tn.resolve(r,req['node_id']);owner=loc['definition_id'];path=loc['path']
        root=s['source']['entry'];app=root['package']+'@'+root['version']
        need(owner.split('::',1)[0]==app and loc['kind']=='expr','E_SCOPE','only selected application package scalar literal')
        old=direct.canon_node(s,req['node_id']);need(sha(old)==req['old_node_sha'],'E_STALE','exact original Float node bytes')
        x=req['value'];t=literal(old);need(literal(x)==t,'E_TYPE','same exact original Float width')
        need(canon(x)!=canon(old),'E_EDIT','actual raw bit change required')
        if self.engine.is_locked:
            lock=s['relation_report']['library_lock_provenance'];need(app==lock['app']['id']+'@'+lock['app']['version'],'E_SCOPE','locked app owner only');locks.validate(s['source'],lock,direct,initial=s['revision']==1)
        before=self.engine.prepare(s['source'],s['revision'])
        need(before['check']==s['gate']['checked'] and before['independent']==s['gate']['independent_check'],'E_PIN','actual accepted source and independent check')
        need(owner in {z['id']for z in before['ir']['functions']},'E_SCOPE','actual checked owning definition required')
        b=copy.deepcopy(s['source']);at(direct.defs_raw(b)[owner],path[:-1])[path[-1]]=copy.deepcopy(x)
        inv=copy.deepcopy(b);at(direct.defs_raw(inv)[owner],path[:-1])[path[-1]]=copy.deepcopy(old)
        need(canon(inv)==canon(s['source']),'E_DIFF','exact inverse source, all original call/port/other package bytes unchanged')
        reg=copy.deepcopy(r);w,_,_=direct.wire_from_direct(b)
        need(not direct.up.reindex(w,reg) and canon(reg)==canon(r),'E_DIFF','all prior stable NodeIDs maintained without allocation')
        if self.engine.is_locked:locks.validate(b,lock,direct)
        p=self.engine.prepare(b,s['revision']+1)
        delta=exact_delta(before['ir'],p['ir'],owner,old,x)
        change={'operation':'replace_same_width_float_literal','node_id':req['node_id'],'definition_id':owner,'path':path,'type':t,'old_bits_hex':old['bits_hex'],'new_bits_hex':x['bits_hex'],'preserved_node_identity':True,'allocated_node_ids':[],'all_original_port_and_call_edges_unchanged':True,'inverse_source_exact':True,'exact_checked_literal_delta':delta}
        report={'schema':'bind-flat-preview-v1','editor_profile':direct.PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':change,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':reg}
        if self.engine.is_locked:report['library_lock_provenance']=copy.deepcopy(lock)
        report['preview_token']=sha(report);return b,p,report
    def validate(self,old,b,prepared,report):
        need(report['candidate_source_sha256']==sha(b) and report['change']['exact_checked_literal_delta']['after_ir_sha256']==sha(prepared['ir']),'E_PIN','exact re-prepared Float candidate')
        if self.engine.is_locked:locks.validate(b,old['relation_report']['library_lock_provenance'],direct)
        return FlatProfile.validate(self,old,b,prepared,report)

class Profile(EditBase,direct.DirectProfile):
    def __init__(self,policy,core,core_sha):
        self.policy=policy;self.engine=Engine(policy,core,core_sha,is_locked=False)
class LockedProfile(EditBase,locked.LockedDirectProfile):
    def __init__(self,policy,core,core_sha):
        self.policy=policy;self.engine=Engine(policy,core,core_sha,is_locked=True);self.initial_lock_provenance=None

query=f.query
def invoke_core(args,program,source,ws,*,parse,core_default):
    eng=ws.impl.engine
    need(type(eng)is Engine and args.command in ('check','run')and not args.core_explicit and args.core_sha256 is None and not args.root and not args.checked_evidence and not getattr(args,'evidence_dir',None),'E_SCOPE','exact accepted Float check/run without overrides')
    snap=ws.read(program,args.historical);p=eng.prepare(source,program['revision'])
    need(p['check']==snap['gate']['checked'] and p['independent']==snap['gate']['independent_check'] and args.entry in (None,p['root']),'E_PIN','exact accepted Float root/checked IR')
    if args.command=='run':
        need(args.mode=='interpreted' and not args.scheduler and not args.allow_host and not any(getattr(args,k,None)is not None for k in ('directory_path','directory_max_entries','stdlib_input','stdlib_output','stdlib_first','stdlib_second','file_case','listen_max_requests','listen_port','listen_timeout_ms','listen_max_request','listen_max_response','loopback_port','loopback_timeout_ms','loopback_max_response','sqlite_input','sqlite_output','budget','heap_objects','max_frames','quantum','until','max_turns','trace_limit','cells','post','cancel','approved_target','approved_target_sha256','target_case','target_occurrence','branch_evidence','branch_evidence_sha256','causal_evidence','causal_evidence_sha256')) and not getattr(args,'refine_roles',False),'E_SCOPE','bounded pure Float interpreted execution only, no host/grants/other options')
        a,b=eng.observe(source,p,f.get_args(args,parse))
    else:a,b=p['check'],p['independent']
    return {'ok':True,'program':program,'engine':{'mode':'actual_ordinary_pure_float_vm'if args.command=='run'else'actual_ordinary_pure_float_check','sha256':f.CORE_SHA},'core':a,'actual_independent_ir':b,'source_projection':{'authority_source_sha256':sha(source),'transport_source_sha256':sha(p['transport']),'mode':'exact_direct_ordinary_float_lowering'}},0

def capabilities(args,w,s,pin,q):
    import standard_capabilities as c
    result=f.capabilities(args,w,s,pin,q);result['compatibility_route']='exact_ordinary_pure_float_literal_editor_no_migration'
    for row in result['features']:
        if row['id']=='leaf_edit':row.update(status=c.GATE,note_zh='精确原应用Float32/64常量位模式修改；原NodeID/PortID保留，完整原门禁/CAS；不支持其他表达式编辑')
        elif row['id']=='stable_identity_navigation':row.update(status=c.READ,note_zh='实际稳定节点/端口定位，不更改依赖')
        elif row['id']=='native_compile':row.update(status=c.GATE,note_zh='当前已通过原门禁的精确版本，重新执行全部实际原生案例后才发布')
    return result
