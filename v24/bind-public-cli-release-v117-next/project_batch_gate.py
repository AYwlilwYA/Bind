"""Explicit independently checked pure batch Gate candidate.

No implicit replacement of the old engine. Audit mode is read-only and may
reconstruct the old receipt for comparison only; fresh explicit scope adds
driver/adapter pins and uses the original Project authority.
"""
from __future__ import annotations
from pathlib import Path
import copy,hashlib,json,os,sqlite3,stat,subprocess,tempfile,time
from project_policy_transition_review import capture,parse,db_identity
import direct_translation_candidate as direct
direct.mod()
from flat_profile import FlatPolicy,Project,new_project,pin,sha,canon,need,Error,file_sha,approval
import standard_graph_move as graph
from typed_bundle_profile import eligibility,MAX_IR
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
DRIVER_SHA='5907caab71ad222debd12704d1874d90ca7ca71f622f457cacc0a0295ec7720f'
GRAPH_SHA='78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433'
REVIEW_SHA='73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a'
TYPED_SHA='3214767dae7849b7681659bda7ac974a562a55f523d66a630f51f50c33beaf94'
PURE_SHA='8e8d5f959965af26a1fe03d1a9872adaacb769e13717694b40ff5c9093904e86'
SCOPE='bind-standard-explicit-batch-gate-v1'
LOCATOR='bind-explicit-batch-gate-workspace-v1'
RECOVERY='bind-explicit-batch-gate-recovery-v1'
PIN_FIELDS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
LOCATOR_FIELDS={'schema','scope','database','store_id','core_sha256','batch_driver_sha256','batch_adapter_sha256','engine_pins_sha256','policy','approved_spec_sha256','policy_raw_sha256','program'}
def issha(x):return type(x)is str and len(x)==64 and all(c in '0123456789abcdef'for c in x)
def validate_pin(x,actual=None):
 # Same original exact field/canonical type equality; explicit integer
 # revision avoids bool==1 / float==1 ambiguity even before actual read.
 need(type(x)is dict and set(x)==PIN_FIELDS and type(x['store_id'])is str and bool(x['store_id']) and type(x['revision'])is int and x['revision']>0 and issha(x['snapshot_sha256'])and issha(x['source_sha256'])and x['source_schema']=='bind-standard-bundle-v0.1','E_PIN','exact typed ProgramPin required')
 if actual is not None:need(canon(x)==canon(actual),'E_STALE','ProgramPin differs from actual selected snapshot')
 return x
MAX_OUTPUT=16*1024*1024
def digest(b):return hashlib.sha256(b).hexdigest()
def strictpath(p):
 p=Path(p).absolute();need(p.resolve()==p,'E_INPUT','exact local path without symlink required');return p
def check_driver(p):
 p=strictpath(p);need(p.is_file()and stat.S_IMODE(p.stat().st_mode)==0o755 and file_sha(p)==DRIVER_SHA,'E_ENGINE','exact separately pinned pure batch driver required');return p
def pure_source(source):
 need(type(source)is dict and source.get('schema')=='bind-standard-bundle-v0.1' and source.get('types')=={} and source.get('role_scope')==[] and source.get('retired_fields')=={} and not source.get('constraints'),'E_SCOPE','explicit role-free direct ordinary pure batch source only')
 wire,reg,labels=direct.decode(source);direct.restore_with_registry(wire,reg,labels,source['retired_fields'],source)
 return direct.mod().up.lower(wire)
def pure_policy(policy):
 policy.verify();need(policy.doc.get('ordinary_rule_pins')is None,'E_SCOPE','explicit independent finite rules only; no declared runtime constraints')
 cases=policy.doc['cases'];need(0<len(cases)<=256,'E_POLICY','original independent positive policy bound')
 return cases
def canonical_scalar(t):
 if t=='i64':return {'kind':'int','bits':64,'signed':True}
 if t=='bool' or t=={'kind':'bool'}:return {'kind':'bool'}
 if type(t)is dict and set(t)=={'kind','bits','signed'}and t['kind']=='int'and type(t['bits'])is int and t['bits']in (8,16,32,64)and type(t['signed'])is bool:return t
 return None
def value_shape(v,t):
 c=canonical_scalar(t)
 if c=={'kind':'bool'}:return type(v)is bool
 if c and c['kind']=='int':
  if c['bits']==64 and c['signed'] and type(v)is int:return -(1<<63)<=v<(1<<63)
  return type(v)is dict and set(v)=={'type','bits_hex'}and canon(v['type'])==canon(c)and type(v['bits_hex'])is str and len(v['bits_hex'])==c['bits']//4 and all(ch in '0123456789abcdef'for ch in v['bits_hex'])
 if t=='text':return type(v)is str
 if t=='unit':return v is None
 if type(t)is dict:
  if 'list'in t:return type(v)is list
  if 'record'in t:return type(v)is dict and set(v)==set(t['record'])
  if 'map'in t:return type(v)is dict and set(v)=={'entries','type'} and type(v['entries'])is dict
  if 'sum'in t:return type(v)is dict and set(v)=={'case','value'}and type(v['case'])is str and v['case']in t['sum']
 # For admitted Any, generic, other concrete values, actual independent
 # VM type admission and exact independent policy value remain authoritative.
 return True
def validate_batch_envelope(x,*,name,cases,ir,rev,ss,ih,resolved,bh,admission):
 """Validate actual batch receipt; also an isolated mutation-test boundary."""
 need(name in ('source','ir'),'E_INPUT','explicit source or independent IR batch')
 functions={f['id']:f for f in ir['functions']}
 need(len(functions)==len(ir['functions']) and all(c['entry']in functions for c in cases),'E_REFERENCE','policy entry absent from independently linked checked functions')
 required={'ok','status','schema','batch_raw_sha256','case_count','all_cases_returned','business_accepted','authority_created','source_kind','source_sha256','checked_ir_sha256','revision','fresh_vm_per_case','results'}
 need(type(x)is dict and set(x)==required and x['ok']is True and x['status']=='detached_batch_completed'and x['schema']=='bind-pure-case-batch-result-v1'and x['batch_raw_sha256']==bh and type(x['case_count'])is int and x['case_count']==len(cases)and x['business_accepted']is False and x['authority_created']is False and x['fresh_vm_per_case']is True and x['source_kind']==('bundle_source'if name=='source'else 'checked_ir_only')and x['source_sha256']==(ss if name=='source'else None)and x['checked_ir_sha256']==ih and type(x['revision'])is int and x['revision']==rev and type(x['results'])is list and len(x['results'])==len(cases),'E_PIN','exact actual batch envelope differs')
 common={'checked_ir_raw_sha256','checked_ir_serializable','checked_ir_sha256','effect_mask','entry','exits','functions','identity_profile','independent_transport_verified','input_raw_sha256','input_schema','may_pause','mode','ok','ports','requested_mode','requires_atomic','resolved_graph_sha256','returns','returns_canonical_scalar_type','revision','revision_scope','source_kind','source_schema','source_sha256','status','steps','type_params'}
 if name=='source':common.add('admission_profile')
 deny={'profiles':[],'scope':'all_checked_imports_exact_registry_signature','default_deny':True,'input_endpoint_configured':False,'output_endpoint_configured':False,'external_effects_transactional':False}
 seen=set()
 for c,row in zip(cases,x['results']):
  need(type(row)is dict and set(row)=={'id','entry','args_sha256','result'}and row['id']==c['id']and row['id']not in seen and row['entry']==c['entry']and row['args_sha256']==sha(c['args']),'E_PIN','exact ordered unique actual batch cases/args')
  seen.add(row['id']);v=row['result']
  need(type(v)is dict and type(v.get('ok'))is bool and type(v.get('revision'))is int and v['revision']==rev and v.get('source_kind')==x['source_kind']and v.get('source_sha256')==x['source_sha256']and v.get('checked_ir_sha256')==ih and v.get('independent_transport_verified')is True and v.get('checked_ir_serializable')is True and v.get('input_raw_sha256')==(ss if name=='source'else ih)and v.get('resolved_graph_sha256')==(resolved if name=='source'else None)and v.get('entry')==c['entry']and v.get('requested_mode')=='interpreted'and v.get('mode')=='interpreted'and v.get('revision_scope')=='caller_runtime_label_not_store_authority'and type(v.get('effect_mask'))is int and v['effect_mask']==0 and v.get('requires_atomic')is False and v.get('may_pause')is False and type(v.get('steps'))is int and 0<=v['steps']<=15000000,'E_PIN','actual case provenance/checked metadata differs')
  f=functions[c['entry']]
  expected_ports=[]
  for z in f['ports']:
   p={'id':z['id'],'type':z['type']};cs=canonical_scalar(z['type'])
   if cs is not None:p['canonical_scalar_type']=cs
   expected_ports.append(p)
  need(v.get('identity_profile')=='bind-canonical-json-v1'and v.get('input_schema')==('bind-bundle-v1'if name=='source'else ir['schema'])and v.get('source_schema')==('bind-bundle-v1'if name=='source'else None)and v.get('checked_ir_raw_sha256')==(None if name=='source'else ih)and type(v.get('functions'))is int and v['functions']==len(functions)and canon(v.get('returns'))==canon(f['returns'])and canon(v.get('returns_canonical_scalar_type'))==canon(canonical_scalar(f['returns']))and canon(v.get('type_params'))==canon(f['type_params'])and canon(v.get('exits'))==canon(f['exits'])and canon(v.get('ports'))==canon(expected_ports),'E_PIN','actual exact case signature and canonical scalar metadata differs')
  need((name=='source'and v.get('admission_profile')==admission)or(name=='ir'and 'admission_profile'not in v),'E_PIN','exact original independent admission profile differs')
  executed=('host_admission'in v or 'value_encoding'in v)
  if executed:need(canon(v.get('host_admission'))==canon(deny)and v.get('value_encoding')in ('typed_inspection_v1 (Map explicit type/entries; fixed integer explicit bits; heap refs are inspection only)','typed_inspection_v1 (fixed integer explicit bits; heap refs are inspection only)'),'E_SCOPE','actual pure host-deny/value encoding differs')
  optional={'managed_gc'}if executed and 'managed_gc'in v else set()
  if optional:need(type(v['managed_gc'])is dict,'E_ENGINE','exact managed GC report object')
  execution_fields={'host_admission','value_encoding'}if executed else set()
  if v['ok']:
   need(executed and set(v)==common|execution_fields|optional|{'value','reason','peak_frames'}and v.get('status')=='returned'and type(v.get('peak_frames'))is int and 0<v['peak_frames']<=65536 and type(v.get('reason'))is str and v['reason']in f['exits']and value_shape(v['value'],f['returns']),'E_PIN','actual successful case exact keys/status/value/return reason differs')
  else:
   need(set(v)==common|execution_fields|optional|{'code','message','path'}and v.get('status')=='failed'and type(v.get('code'))is str and bool(v['code']) and type(v.get('message'))is str and (v['path']is None or type(v['path'])is str),'E_ENGINE','actual failed case exact receipt differs')
 need(type(x['all_cases_returned'])is bool and x['all_cases_returned']==all(z['result']['ok']for z in x['results']),'E_PIN','actual batch aggregate status differs')
 return x['results']
def compare_batches(source_rows,ir_rows):
 need(len(source_rows)==len(ir_rows),'E_PIN','independent batch length differs')
 equivalent=('ok','status','entry','revision','value','steps','reason','peak_frames','code','message','path','functions','ports','returns','returns_canonical_scalar_type','exits','type_params','effect_mask','may_pause','requires_atomic','host_admission','managed_gc','value_encoding')
 for s,i in zip(source_rows,ir_rows):
  need(all(s[k]==i[k]for k in ('id','entry','args_sha256'))and all((k in s['result'])==(k in i['result'])and canon(s['result'].get(k))==canon(i['result'].get(k))for k in equivalent),'E_PIN','source and independent actual IR case semantics/diagnostics differ')
class AuditEngine(graph.Engine):
    """Use old pins for comparison only. Never attach this to a Project."""
    def __init__(self,policy,core,core_sha,runner):
        self.batch_runner=check_driver(runner);self._batch_replay=None;self.last_batch=None
        super().__init__(policy,core,core_sha)
    def verify_pins(self):
        super().verify_pins();check_driver(self.batch_runner)
    def call(self,source,revision,command,*,entry=None,args=None,require_ok=True):
        state=self._batch_replay
        if command!='run' or state is None:
            return super().call(source,revision,command,entry=entry,args=args,require_ok=require_ok)
        # Same original call admission and per-case exact pin checks; avoid
        # process restart only. Replay must consume the exact ordered policy.
        self.verify_pins();root,origins=eligibility(source)
        need(state['source_sha256']==sha(source)and state['revision']==revision and state['index']<len(state['rows']),'E_PIN','batch replay exact prepared transport/count/revision')
        case,row=state['rows'][state['index']]
        need(entry==case['entry'] and canon(args)==canon(case['args'])and entry in origins and origins[entry]['section']=='defs','E_PIN','batch replay exact declared input identity/order')
        x=copy.deepcopy(row['result']);state['index']+=1
        need(type(x)is dict and type(x.get('ok'))is bool and x.get('source_sha256')==sha(source)and x.get('revision')==revision,'E_PIN','actual batch case source or revision differs')
        self.verify_pins()
        if require_ok and not x['ok']:
            e=Error(x.get('code','E_ADMISSION'),x.get('message','actual bundle admission refused'));e.evidence=x;raise e
        if x['ok']:
            need(x.get('entry')==(entry or root)and x.get('source_kind')=='bundle_source'and x.get('source_schema')=='bind-bundle-v1'and x.get('checked_ir_serializable')is True and x.get('independent_transport_verified')is True,'E_PIN','actual bundle entry/source/independent IR differs')
            need(x.get('effect_mask')==0 and x.get('requires_atomic')is False and x.get('may_pause')is False,'E_SCOPE','pure ordinary bundle root only')
        return x
    def _run_batch(self,source,ir,rev,cases,ss,ih,resolved,admission):
        functions={f['id']:f for f in ir['functions']};need(len(functions)==len(ir['functions']),'E_PIN','exact unique independently checked function IDs')
        manifest={'schema':'bind-pure-case-batch-v1','cases':[{k:c[k]for k in ('id','entry','args')}for c in cases]}
        raw=canon(manifest);bh=digest(raw)
        self.verify_pins()
        with tempfile.TemporaryDirectory(prefix='bind-explicit-pure-batch-')as td:
            td=Path(td);sp=td/'source.json';ip=td/'ir.json';bp=td/'batch.json';sp.write_bytes(canon(source));ip.write_bytes(canon(ir));bp.write_bytes(raw)
            runs={};out={}
            for name,f in [('source',sp),('ir',ip)]:
                self.verify_pins();start=time.perf_counter()
                cmd=[str(self.batch_runner),'run-batch' if name=='source' else 'run-ir-batch',str(f)]
                if name=='source':cmd+=['--expect-source-sha',ss]
                cmd+=['--expect-ir-sha',ih,'--revision',str(rev),'--budget','15000000','--batch-file',str(bp),'--expect-batch-sha',bh]
                try:r=subprocess.run(cmd,capture_output=True,timeout=120)
                except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual pure batch deadline; no publish')from e
                elapsed=time.perf_counter()-start;self.verify_pins()
                need(digest(sp.read_bytes())==ss and digest(ip.read_bytes())==ih and digest(bp.read_bytes())==bh,'E_PIN','actual exact batch inputs changed')
                need(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUTPUT,'E_ENGINE','actual batch protocol failed or exceeded bound')
                x=parse(r.stdout)
                rows=validate_batch_envelope(x,name=name,cases=cases,ir=ir,rev=rev,ss=ss,ih=ih,resolved=resolved,bh=bh,admission=admission)
                out[name]=rows;runs[name]={'actual_seconds':elapsed,'output_sha256':digest(r.stdout),'output_bytes':len(r.stdout),'case_count':len(cases)}
        compare_batches(out['source'],out['ir'])
        return out['source'],{'schema':'bind-explicit-batch-gate-evidence-v1','batch_raw_sha256':bh,'source_transport_sha256':ss,'checked_ir_sha256':ih,'revision':rev,'case_count':len(cases),'runs':runs,'fresh_vm_each_case':True}
    def verify(self,source,p):
        need(self._batch_replay is None,'E_ENGINE','nested or shared batch replay refused');self.last_batch=None
        self.verify_pins();cases=pure_policy(self.policy);b=pure_source(source);root,origins=eligibility(b);rev=p['revision'];ck=p['check']
        need(root in {c['entry']for c in cases}and all(c['entry']in origins and origins[c['entry']]['section']=='defs'for c in cases),'E_POLICY','original policy must execute exact declared root and entries')
        approval.require_approved(p['impact']);ss=sha(b);ih=ck['checked_ir_sha256'];resolved=ck['resolved_graph_sha256']
        need(p['source_sha256']==sha(source)and ck['source_sha256']==ss and ck['revision']==rev and ck['entry']==root and p['projection']['checked_ir_sha256']==ih,'E_PIN','actual original prepared source/IR/policy pin differs')
        # Actual old pinned translator independently checks full graph/IR
        # again; no reused cached descriptor or externally supplied IR.
        start=time.perf_counter();tr=super().call(b,rev,'translate');elapsed=time.perf_counter()-start
        ir=tr['ir'];need(sha(ir)==ih==tr['checked_ir_sha256']and tr['resolved_graph_sha256']==resolved and sha(tr)==p['projection']['actual_translate_receipt_sha256'],'E_PIN','actual original prepared translation receipt differs')
        fields={'entry','functions','imports','schema'}
        need(type(ir.get('schema'))is int and ir['schema']in(1,4,5),'E_SCOPE','exact admitted checked IR schema')
        if ir['schema']==5:fields|={'constraints','atomic_regions','source_schema'}
        need(set(ir)==fields and ir['imports']==[] and (ir['schema']!=5 or (ir['constraints']==[]and ir['atomic_regions']==[]and type(ir['source_schema'])is int and ir['source_schema']in(1,2)))and type(ir['functions'])is list and all(f['id']in origins and f['effect_mask']==0 and f['requires_atomic']is False and f['may_pause']is False for f in ir['functions']),'E_SCOPE','exact whole independently checked pure bundle')
        admission=ck.get('admission_profile');need(admission in ('source_checked_then_independently_verified_ir','source_checked_then_independently_verified_mixed_scalar_ir','source_checked_then_independently_verified_v5')and tr.get('admission_profile')==admission,'E_PIN','original complete independent admission profile')
        need({c['entry']for c in cases}<={f['id']for f in ir['functions']},'E_REFERENCE','policy case entry absent from independently linked checked Program')
        rows,evidence=self._run_batch(b,ir,rev,cases,ss,ih,resolved,admission)
        # The original verify() is the sole receipt assembly and expectation
        # comparator, including required root, old approval impact and error
        # behavior. Override only actual core call transport scoped to this
        # already verified ordered pair of executed batches.
        state={'source_sha256':ss,'revision':rev,'rows':list(zip(cases,rows)),'index':0};self._batch_replay=state
        try:
            gate=super().verify(source,p)
            need(state['index']==len(cases),'E_PIN','original Gate did not consume complete ordered policy')
        finally:self._batch_replay=None
        self.verify_pins();evidence['actual_original_independent_translate_seconds']=elapsed;evidence['actual_gate_sha256']=sha(gate);self.last_batch=evidence
        return gate
class PinnedBatchEngine(AuditEngine):
    """Fresh explicit scope only; its pins are deliberately NOT historical."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.components.update({'explicit_pure_batch_adapter':Path(__file__).resolve(),'explicit_pure_batch_driver':self.batch_runner})
        self.pins.update({q:file_sha(self.components[q])for q in ('explicit_pure_batch_adapter','explicit_pure_batch_driver')});self.verify_pins()
class Profile(graph.Profile):
    def __init__(self,policy,core,core_sha,runner):
        self.policy=policy;self.engine=PinnedBatchEngine(policy,core,core_sha,runner);self.before_initial_publish=None;self.before_initial_snapshot=None
    def initialize(self,s):
        gate,report=super().initialize(s)
        if self.before_initial_publish is not None:self.before_initial_publish()
        return gate,report
    def snapshot(self,source,rev,id,parent,receipt,report):
        s=super().snapshot(source,rev,id,parent,receipt,report)
        if rev==1 and parent is None and self.before_initial_snapshot is not None:self.before_initial_snapshot(s)
        return s
def bootstrap(result):
 root=Path(result['root']).resolve();here=Path(result['current_cli']).resolve().parent
 import project_policy_transition_review as review,typed_bundle_profile,standard_pure_transport
 for mod,name,h in ((graph,'standard_graph_move.py',GRAPH_SHA),(review,'project_policy_transition_review.py',REVIEW_SHA),(typed_bundle_profile,'typed_bundle_profile.py',TYPED_SHA),(standard_pure_transport,'standard_pure_transport.py',PURE_SHA)):
  p=here/name;need(Path(mod.__file__).resolve()==p and p.is_file()and file_sha(p)==h,'E_ENGINE','exact original batch authority dependency differs: '+name)
 core=root/'bind-v37-flow-fix/bind-core-flow-fix';need(core.resolve()==core and core.is_file()and file_sha(core)==CORE_SHA,'E_ENGINE','original checked core exact')
 runner=check_driver(root/'bind-v137-detached-pure-batch/bind-detached-pure-batch')
 return root,core,runner
def audit(a,result,*,Workspace,exact_config):
 root,core,runner=bootstrap(result);w=strictpath(a.workspace);pf=strictpath(a.pin);cfg=exact_config(w)
 need(cfg.get('kind')=='flat'and cfg.get('edit_profile')==graph.PROFILE and cfg.get('core_sha256')==CORE_SHA and not cfg.get('frozen_head_sha256'),'E_SCOPE','read-only audit exact old graph-move scope only')
 pp=cfg['policy'];raw={x:capture(x)for x in (w,pf,pp)};program=validate_pin(parse(raw[pf][0]));need(len(raw)==3,'E_INPUT','distinct old locator/pin/policy');before=db_identity(cfg['database'])
 ws=Workspace(cfg,write=False,local_query_current=True)
 try:
  c=ws.impl.db;v=c.execute('PRAGMA data_version').fetchone()[0];s=ws.read(program,False)
  need(type(ws.impl.profile)is graph.Profile and type(ws.impl.engine)is graph.Engine and s['approved_spec_sha']==ws.impl.policy.hash,'E_SCOPE','actual old exact authority')
  eng=AuditEngine(ws.impl.policy,core,CORE_SHA,runner);need(eng.pins==s['engine_pins'],'E_ENGINE','old original pins preserved for audit only')
  t=time.perf_counter();prepared=eng.prepare(s['source'],s['revision']);preptime=time.perf_counter()-t
  t=time.perf_counter();receipt=eng.verify(s['source'],prepared);runtime=time.perf_counter()-t
  need(canon(receipt)==canon(s['gate']),'E_PIN','actual reconstructed old receipt differs; no adoption')
  need(ws.read(program,False)==s and c.execute('PRAGMA data_version').fetchone()[0]==v and db_identity(cfg['database'])==before and exact_config(w)==cfg and all(capture(x)==r for x,r in raw.items()),'E_STALE','original authority/inputs changed during audit')
  return {'ok':True,'schema':'bind-explicit-batch-gate-audit-v1','program':program,'original_gate_sha256':sha(s['gate']),'actual_reconstructed_gate_sha256':sha(receipt),'exact_full_receipt_equal':True,'old_original_engine_pins_preserved':True,'policy_sha256':s['approved_spec_sha'],'actual_prepare_seconds':preptime,'actual_verify_seconds':runtime,'actual_batch':eng.last_batch,'read_only':True,'old_gate_replaced':False,'authority_write':False,'new_approval_granted':False},0
 finally:ws.close()
def locator_for(db,pp,pr,policy,s,*,recovery=False):
 return {'schema':RECOVERY if recovery else LOCATOR,'scope':SCOPE,'database':str(db),'store_id':s['store_id'],'core_sha256':CORE_SHA,'batch_driver_sha256':DRIVER_SHA,'batch_adapter_sha256':file_sha(Path(__file__).resolve()),'engine_pins_sha256':sha(s['engine_pins']),'policy':str(pp),'approved_spec_sha256':policy.hash,'policy_raw_sha256':digest(pr[0]),'program':validate_pin(pin(s))}
def start(a,result,*,publish_files):
 root,core,runner=bootstrap(result);sp,pp,out=map(strictpath,(a.source,a.policy,a.directory))
 need(out.parent.is_dir()and not os.path.lexists(out)and not out.is_relative_to(root)and sp!=pp and not os.path.samefile(sp,pp),'E_OUTPUT','explicit new independent batch project directory and separately supplied rules required')
 sr,pr=capture(sp),capture(pp);source,doc=parse(sr[0]),parse(pr[0])
 need(digest(sr[0])==a.source_raw_sha256 and digest(pr[0])==a.policy_raw_sha256 and sha(doc)==a.approved_spec_sha256,'E_POLICY','explicit exact independent source and policy approval required')
 pure_source(source);policy=FlatPolicy(doc,a.approved_spec_sha256);pure_policy(policy)
 profile=Profile(policy,core,CORE_SHA,runner)
 def prepublish_input_check():
  need(capture(sp)==sr and capture(pp)==pr,'E_STALE','explicit source/policy changed before original initial publish')
 profile.before_initial_publish=prepublish_input_check;prepublish_input_check()
 out.mkdir(mode=0o700,exist_ok=False);db=out/'program.sqlite';recovery=out/'batch-recovery.json';staged={}
 # This hook is invoked on the exact original Project-created snapshot,
 # after its complete Gate and UUID assignment but BEFORE _insert_initial.
 # A staged locator explicitly represents only a candidate until a real
 # read-only Project.head confirms the matching committed full ProgramPin.
 def stage_recovery(s):
  need(not staged and profile.engine.last_batch is not None and profile.engine.last_batch['actual_gate_sha256']==sha(s['gate'])and s['engine_pins']==profile.engine.pins,'E_PIN','actual initial pinned Gate/snapshot mismatch')
  prepublish_input_check();loc=locator_for(db,pp,pr,policy,s,recovery=True);raw=canon(loc)+b'\n'
  publish_files([(recovery,raw)]);rec=capture(recovery);need(rec[0]==raw,'E_PIN','exact staged recovery locator differs')
  staged.update({'program':loc['program'],'locator':loc,'raw':rec,'gate_sha256':sha(s['gate'])})
  prepublish_input_check();need(capture(recovery)==rec,'E_STALE','staged recovery changed before initial transaction')
 profile.before_initial_snapshot=stage_recovery
 def committed_snapshot():
  if not staged:return None
  p=Project(db,policy,profile,readonly=True,create=False)
  try:
   x=p.head(staged['program']['store_id']);validate_pin(staged['program'],pin(x))
   need(sha(x['gate'])==staged['gate_sha256'],'E_PIN','committed recovery Gate differs')
   return x
  finally:p.close()
 def accepted_recovery(error):
  return {'ok':False,'code':'E_ACCEPTED_LOCATOR_NOT_PUBLISHED','status':'accepted_head_recoverable','error':str(error),'program':staged['program'],'gate_sha256':staged['gate_sha256'],'accepted_head_committed':True,'normal_locator_publication_complete':False,'recovery_locator':str(recovery),'recovery_instruction':'Use project batch-gate-read --locator with the exact staged recovery file and original exact approved policy. It never creates a head or grants approval; if recovery file or policy bytes changed, restore from trusted exact originals before reading. Do not retry initialization on this Store.','new_approval_granted':False,'ordinary_legacy_workspace_route_supported':False},1
 # Original Project init/transaction, complete original Gate, new immutable
 # policy. A failed Gate before stage cannot insert any head. A publication
 # crash/exception AFTER commit is explicitly a recoverable accepted head.
 try:s=new_project(db,policy,profile,source)
 except Exception as e:
  if not staged:raise
  try:x=committed_snapshot()
  except Exception:
   # Cannot establish whether a late I/O failure committed. Do not assume
   # rollback or acceptance; exact staged recovery must check actual head.
   return {'ok':False,'code':'E_BATCH_INITIAL_COMMIT_UNCONFIRMED','error':str(e),'status':'commit_unconfirmed','program_candidate_not_accepted_claim':staged['program'],'recovery_locator':str(recovery),'new_approval_granted':False},1
  return accepted_recovery(e)
 program=validate_pin(pin(s),staged['program'])
 try:
  need(capture(sp)==sr and capture(pp)==pr and capture(recovery)==staged['raw'],'E_STALE','supplied inputs or staged recovery changed after actual commit')
  x=committed_snapshot();need(canon(x)==canon(s),'E_PIN','original Project accepted snapshot differs')
  loc=locator_for(db,pp,pr,policy,s)
  publish_files([(out/'batch-workspace.json',canon(loc)+b'\n'),(out/'pin.json',canon(program)+b'\n')])
 except Exception as e:
  # We KNOW new_project returned the exact accepted immutable head.
  # Output failure cannot roll back this committed SQLite authority.
  return accepted_recovery(e)
 return {'ok':True,'schema':'bind-explicit-batch-gate-start-v1','scope':SCOPE,'program':program,'batch_workspace':str(out/'batch-workspace.json'),'pin':str(out/'pin.json'),'recovery_locator':str(recovery),'actual_gate_sha256':sha(s['gate']),'actual_gate_cases':len(s['gate']['cases']),'actual_batch':profile.engine.last_batch,'new_explicit_store':True,'old_store_migration':False,'ordinary_legacy_workspace_route_supported':False},0
def read(a,result):
 root,core,runner=bootstrap(result);lp=strictpath(a.locator);lr=capture(lp);loc=parse(lr[0])
 need(type(loc)is dict and set(loc)==LOCATOR_FIELDS and loc['schema']in (LOCATOR,RECOVERY)and loc['scope']==SCOPE and loc['core_sha256']==CORE_SHA and loc['batch_driver_sha256']==DRIVER_SHA and loc['batch_adapter_sha256']==file_sha(Path(__file__).resolve())and type(loc['database'])is str and type(loc['policy'])is str and type(loc['store_id'])is str and all(issha(loc[k])for k in ('engine_pins_sha256','approved_spec_sha256','policy_raw_sha256')),'E_PIN','exact explicit batch locator')
 anchored=validate_pin(loc['program']);need(anchored['store_id']==loc['store_id'],'E_PIN','exact locator StoreID')
 pf=strictpath(a.pin)if a.pin is not None else None;pr=capture(pf)if pf is not None else None
 need(pf is not None or loc['schema']==RECOVERY,'E_PIN','exact separate Pin required except anchored recovery locator')
 program=validate_pin(parse(pr[0]),anchored)if pr is not None else anchored
 pp=strictpath(loc['policy']);praw=capture(pp);doc=parse(praw[0]);need(digest(praw[0])==loc['policy_raw_sha256']and sha(doc)==loc['approved_spec_sha256'],'E_POLICY','exact independent policy differs')
 policy=FlatPolicy(doc,loc['approved_spec_sha256']);profile=Profile(policy,core,CORE_SHA,runner);need(sha(profile.engine.pins)==loc['engine_pins_sha256'],'E_ENGINE','exact explicit batch engine pin differs')
 db=strictpath(loc['database']);before=db_identity(db);p=Project(db,policy,profile,readonly=True,create=False)
 try:
  c=p.db;v=c.execute('PRAGMA data_version').fetchone()[0];s=p.head(loc['store_id']);validate_pin(program,pin(s));need(canon(p.head(loc['store_id']))==canon(s),'E_STALE','exact current new batch snapshot differs')
  need(c.execute('PRAGMA data_version').fetchone()[0]==v and db_identity(db)==before and capture(lp)==lr and (pf is None or capture(pf)==pr)and capture(pp)==praw,'E_STALE','explicit batch authority/locator changed')
  return {'ok':True,'schema':'bind-explicit-batch-gate-read-v1','program':program,'stored_gate_sha256':sha(s['gate']),'stored_gate_cases':len(s['gate']['cases']),'read_only':True,'recovery_read':loc['schema']==RECOVERY,'gate_reexecuted':False,'ordinary_run_edit_granted':False},0
 finally:p.close()
